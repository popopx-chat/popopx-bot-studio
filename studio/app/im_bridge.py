"""外部 IM 官方桥接：Telegram Bot API / WhatsApp Cloud API / 企业微信。

三条硬边界，全部在进程内完成，不新增监听端口：

* **只说出站官方域名**：Telegram ``api.telegram.org``、WhatsApp
  ``graph.facebook.com``、企业微信 ``qyapi.weixin.qq.com``。HTTPS + 443、
  无 userinfo、无 fragment、无反斜杠；URL 由本模块拼，配置里没有自由 URL 字段。
* **入站先消毒再进工作流**：文本先过 ``output_guard.sanitize_tool_output``
  （零宽/ANSI/伪造控制帧），再包进 ``<untrusted_external_im source=…>``；
  Bot 工作流拿到的只有边界内的消毒文本。
* **出站单次人工审批**：每次发送都登记进 ``ResourceGate``（空白名单 → 待批），
  给主人推 ``popopx.agent.task.v1`` 审批卡；只有 Ed25519 或 HMAC 一次性签名
  回执能放行一次。``::CB::ppxok_rq_…`` 这类无签名点击永远不放行。

凭据只落 ``<agent_dir>/im_bridge.json``（0600），管理员接口与审计日志里
一律 ``****`` + 末 4 位，零明文回显。
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import hmac
import json
import os
import re
import secrets
import struct
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable, Deque, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit

from fastapi import Request

from .agent_task_cards import task_approval_card
from .agent_copy import render as render_copy
from .field_crypto import (
    FieldCipher,
    FieldCryptoError,
    cipher_from_settings,
    open_mapping,
    seal_mapping,
)
from .i18n import normalize_locale
from .i18n import t as translate
from .output_guard import sanitize_tool_output
from .resource_policy import DEFAULT_TTL_SECONDS, PolicyError, ResourceGate, build_hmac_receipt

PLATFORMS: Tuple[str, ...] = ("telegram", "whatsapp", "wecom")
OFFICIAL_HOSTS: Dict[str, str] = {
    "telegram": "api.telegram.org",
    "whatsapp": "graph.facebook.com",
    "wecom": "qyapi.weixin.qq.com",
}
OFFICIAL_PORTS = (None, 443)
WHATSAPP_VERSION = "v21.0"

CONFIG_FILE_NAME = "im_bridge.json"
CONFIG_SCHEMA_VERSION = 1
MAX_TEXT_CHARS = 1200
MAX_INBOUND_CHARS = 4000
MAX_WEBHOOK_BYTES = 64 * 1024
MAX_OUTBOX = 512
SEEN_LIMIT = 1024
WEBHOOK_SKEW_SECONDS = 900.0
CARD_TTL_SECONDS = 1800.0
MAX_FIELDS = 8

TELEGRAM_TEXT_MAX = 4096
WHATSAPP_TEXT_MAX = 4096
WECOM_TEXT_BYTES_MAX = 2048

DEFAULT_MODES: Dict[str, str] = {"telegram": "webhook", "whatsapp": "webhook", "wecom": "app"}
ALLOWED_MODES: Dict[str, Tuple[str, ...]] = {
    "telegram": ("webhook", "polling"),
    "whatsapp": ("webhook",),
    "wecom": ("app", "kf"),
}

SECRET_FIELDS: Tuple[str, ...] = (
    "token",
    "app_secret",
    "verify_token",
    "encoding_aes_key",
    "webhook_secret",
)
CONFIG_FIELDS: Tuple[str, ...] = (
    "platform",
    "enabled",
    "mode",
    "token",
    "app_secret",
    "verify_token",
    "encoding_aes_key",
    "webhook_secret",
    "account",
    "phone_number_id",
    "corp_id",
    "agent_id",
    "open_kfid",
    "timeout_seconds",
)
UPDATABLE_FIELDS: Tuple[str, ...] = tuple(name for name in CONFIG_FIELDS if name != "platform")

_SOURCE_TOKEN_RE = re.compile(r"[^A-Za-z0-9_.:-]+")
_EXTERNAL_BOUNDARY_RE = re.compile(r"<\s*/?\s*untrusted_external_im\b[^>]*>", re.IGNORECASE)
_TELEGRAM_TOKEN_RE = re.compile(r"^\d{5,12}:[A-Za-z0-9_-]{20,}$")
_WECOM_KEY_RE = re.compile(r"^[A-Za-z0-9+/]{43}$")
_HEX32_RE = re.compile(r"^[0-9a-fA-F]{32}$")
_DIGITS_RE = re.compile(r"^\d+$")
_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,40}$")

_MASKED_SECRET_RE = re.compile(r"^\*{4}[A-Za-z0-9_\-+/=]{0,8}$")


class ImBridgeError(ValueError):
    """桥接错误：``code`` 可进审计，``message`` 不含任何凭据。"""

    def __init__(self, code: str, message: str = "", *, http_status: int = 400) -> None:
        super().__init__(message or code)
        self.code = str(code)
        self.message = str(message or code)
        self.http_status = int(http_status)


# --------------------------------------------------------------- credentials
def mask_credential(value: Any) -> str:
    """只留末 4 位；长度 ≤ 4 时连末 4 位也不给。"""
    text = str(value if value is not None else "")
    if not text:
        return ""
    if len(text) <= 4:
        return "****"
    return "****" + text[-4:]


def is_masked_secret(value: Any) -> bool:
    """管理员把掩码原样回传时视为「不修改」。"""
    return bool(_MASKED_SECRET_RE.match(str(value if value is not None else "").strip()))


def _merge_masked(existing: Any, incoming: Any) -> str:
    if incoming is None:
        return str(existing or "")
    text = str(incoming).strip()
    if is_masked_secret(text):
        return str(existing or "")
    return text


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


# ------------------------------------------------------------------- helpers
def _platform(value: Any) -> str:
    platform = str(value or "").strip().lower()
    if platform not in PLATFORMS:
        raise ImBridgeError("bad_platform", "未知平台", http_status=404)
    return platform


def _clip_text(value: Any, limit: int) -> str:
    text = str(value if value is not None else "")
    return text if len(text) <= limit else text[: max(0, limit - 1)] + "…"


def _safe_name(value: Any) -> str:
    text = str(value or "")
    return text if _SAFE_NAME_RE.match(text) else "?"


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value if value is not None else "").strip().lower()
    if text in ("1", "true", "yes", "on"):
        return True
    if text in ("0", "false", "no", "off", ""):
        return False
    raise ImBridgeError("bad_config", "enabled 必须是布尔值")


def _as_float(value: Any, default: float) -> float:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ImBridgeError("bad_config", "timeout_seconds 必须是数字") from exc


def _clean_session(platform: str, value: Any) -> str:
    text = str(value if value is not None else "").strip()
    if not text or len(text) > 128:
        raise ImBridgeError("bad_session", "外部会话 ID 为空或过长")
    if platform == "whatsapp":
        if not re.fullmatch(r"\d{5,20}", text):
            raise ImBridgeError("bad_session", "WhatsApp 会话 ID 必须是数字手机号")
        return text
    if platform == "telegram":
        if re.fullmatch(r"-?\d{1,20}", text):
            return text
        if re.fullmatch(r"@[A-Za-z0-9_]{5,32}", text):
            return text
        raise ImBridgeError("bad_session", "Telegram 会话 ID 不合法")
    if not re.fullmatch(r"[A-Za-z0-9_.@-]{1,128}", text):
        raise ImBridgeError("bad_session", "企业微信会话 ID 不合法")
    return text


def _clean_sender(value: Any) -> str:
    text = str(value if value is not None else "").strip()
    if not text:
        return ""
    if len(text) > 128 or not re.fullmatch(r"[A-Za-z0-9_.@:-]{1,128}", text):
        raise ImBridgeError("bad_session", "发送者 ID 不合法")
    return text


def _clean_message_id(value: Any) -> str:
    text = str(value if value is not None else "").strip()
    if not text:
        return ""
    if len(text) > 200 or not re.fullmatch(r"[A-Za-z0-9_.:+/=-]{1,200}", text):
        raise ImBridgeError("bad_payload", "消息 ID 不合法")
    return text


def _clean_chat_type(value: Any) -> str:
    text = str(value if value is not None else "").strip().lower()
    return text if re.fullmatch(r"[a-z]{1,16}", text) else ""


def _clean_text(value: Any, *, limit: int) -> str:
    text = str(value if value is not None else "")
    if len(text) > limit:
        raise ImBridgeError("too_long", f"文本超过 {limit} 字符")
    if not text.strip():
        raise ImBridgeError("empty", "空文本")
    return text


def _session_digest(value: Any) -> str:
    return hashlib.sha256(str(value or "").encode("utf-8")).hexdigest()[:16]


# --------------------------------------------------------------- official URL
def assert_official_url(platform: str, url: Any) -> str:
    """解析并强校验官方地址；返回 host。任何歧义都直接拒绝。"""
    platform = _platform(platform)
    text = str(url or "")
    if not text or len(text) > 2048:
        raise ImBridgeError("bad_endpoint", "官方地址为空或过长")
    if "\\" in text:
        raise ImBridgeError("bad_endpoint", "官方地址不得含反斜杠")
    try:
        parts = urlsplit(text)
    except ValueError as exc:
        raise ImBridgeError("bad_endpoint", "官方地址无法解析") from exc
    if parts.scheme != "https":
        raise ImBridgeError("bad_endpoint", "官方地址必须使用 HTTPS")
    if parts.username or parts.password:
        raise ImBridgeError("bad_endpoint", "官方地址不得含 userinfo")
    try:
        port = parts.port
    except ValueError as exc:
        raise ImBridgeError("bad_endpoint", "官方地址端口不合法") from exc
    if port not in OFFICIAL_PORTS:
        raise ImBridgeError("bad_endpoint", "官方地址端口必须是 443")
    if parts.fragment:
        raise ImBridgeError("bad_endpoint", "官方地址不得含 fragment")
    if parts.hostname != OFFICIAL_HOSTS[platform]:
        raise ImBridgeError("bad_endpoint", "不是官方域名")
    query = parse_qsl(parts.query, keep_blank_values=True)
    if len({key for key, _ in query}) != len(query):
        raise ImBridgeError("bad_endpoint", "官方地址查询参数重复")
    path = parts.path
    if platform == "telegram":
        match = re.fullmatch(r"/bot(\d{5,12}:[A-Za-z0-9_-]{20,})/(sendMessage|getUpdates)", path)
        if match is None:
            raise ImBridgeError("bad_endpoint", "不是 Telegram 官方方法路径")
        allowed = {"sendMessage": set(), "getUpdates": {"timeout", "offset", "limit"}}[match.group(2)]
    elif platform == "whatsapp":
        if re.fullmatch(r"/v\d{1,2}\.\d{1,2}/\d{5,32}/messages", path) is None:
            raise ImBridgeError("bad_endpoint", "不是 WhatsApp 官方消息路径")
        allowed = set()
    else:
        allowed_map = {
            "/cgi-bin/gettoken": {"corpid", "corpsecret"},
            "/cgi-bin/message/send": {"access_token"},
            "/cgi-bin/kf/send_msg": {"access_token"},
            "/cgi-bin/kf/sync_msg": {"access_token"},
        }
        if path not in allowed_map:
            raise ImBridgeError("bad_endpoint", "不是企业微信官方方法路径")
        allowed = allowed_map[path]
    for key, value in query:
        if key not in allowed:
            raise ImBridgeError("bad_endpoint", f"官方地址不允许查询参数 {_safe_name(key)}")
        if key in ("corpid", "corpsecret", "access_token") and not value:
            raise ImBridgeError("bad_endpoint", "官方地址缺少必填查询参数")
    return str(parts.hostname)


def telegram_send_url(cfg: "BridgeConfig") -> str:
    return f"https://{OFFICIAL_HOSTS['telegram']}/bot{cfg.token}/sendMessage"


def telegram_updates_url(cfg: "BridgeConfig", *, offset: str = "", timeout: int = 25, limit: int = 100) -> str:
    query: Dict[str, str] = {"timeout": str(int(timeout)), "limit": str(int(limit))}
    if offset:
        query["offset"] = str(offset)
    url = f"https://{OFFICIAL_HOSTS['telegram']}/bot{cfg.token}/getUpdates?{urlencode(query)}"
    assert_official_url("telegram", url)
    return url


def whatsapp_send_url(cfg: "BridgeConfig") -> str:
    return f"https://{OFFICIAL_HOSTS['whatsapp']}/{WHATSAPP_VERSION}/{cfg.phone_number_id}/messages"


def wecom_send_url(mode: str, access_token: str) -> str:
    method = "message/send" if mode == "app" else "kf/send_msg"
    url = f"https://{OFFICIAL_HOSTS['wecom']}/cgi-bin/{method}?{urlencode({'access_token': access_token})}"
    assert_official_url("wecom", url)
    return url


def wecom_gettoken_url(corp_id: str, corp_secret: str) -> str:
    url = f"https://{OFFICIAL_HOSTS['wecom']}/cgi-bin/gettoken?{urlencode({'corpid': corp_id, 'corpsecret': corp_secret})}"
    assert_official_url("wecom", url)
    return url


def wecom_sync_url(access_token: str) -> str:
    url = f"https://{OFFICIAL_HOSTS['wecom']}/cgi-bin/kf/sync_msg?{urlencode({'access_token': access_token})}"
    assert_official_url("wecom", url)
    return url


# ------------------------------------------------------------------- config
@dataclass
class BridgeConfig:
    platform: str
    enabled: bool = False
    mode: str = ""
    token: str = ""
    app_secret: str = ""
    verify_token: str = ""
    encoding_aes_key: str = ""
    webhook_secret: str = ""
    account: str = ""
    phone_number_id: str = ""
    corp_id: str = ""
    agent_id: str = ""
    open_kfid: str = ""
    timeout_seconds: float = 15.0

    def __post_init__(self) -> None:
        self.platform = _platform(self.platform)
        self.mode = str(self.mode or DEFAULT_MODES[self.platform]).strip().lower()
        self.enabled = _as_bool(self.enabled)
        self.timeout_seconds = min(60.0, max(1.0, _as_float(self.timeout_seconds, 15.0)))
        for name in ("token", "app_secret", "verify_token", "encoding_aes_key", "webhook_secret",
                     "account", "phone_number_id", "corp_id", "agent_id", "open_kfid"):
            setattr(self, name, str(getattr(self, name) or "").strip())

    @classmethod
    def from_mapping(cls, platform: str, data: Optional[Mapping[str, Any]]) -> "BridgeConfig":
        source = data if isinstance(data, Mapping) else {}
        values: Dict[str, Any] = {"platform": platform}
        for name in UPDATABLE_FIELDS:
            if name in source:
                values[name] = source.get(name)
        return cls(**values)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "platform": self.platform,
            "enabled": bool(self.enabled),
            "mode": self.mode,
            "token": self.token,
            "app_secret": self.app_secret,
            "verify_token": self.verify_token,
            "encoding_aes_key": self.encoding_aes_key,
            "webhook_secret": self.webhook_secret,
            "account": self.account,
            "phone_number_id": self.phone_number_id,
            "corp_id": self.corp_id,
            "agent_id": self.agent_id,
            "open_kfid": self.open_kfid,
            "timeout_seconds": float(self.timeout_seconds),
        }

    def readiness(self) -> Tuple[bool, List[str]]:
        missing: List[str] = []
        platform = self.platform
        if self.mode not in ALLOWED_MODES[platform]:
            missing.append("mode")
        required: List[str] = []
        if platform == "telegram":
            required.append("token")
            if self.mode == "webhook":
                required.append("webhook_secret")
        elif platform == "whatsapp":
            required.extend(("token", "app_secret", "verify_token", "phone_number_id"))
        else:
            required.extend(("token", "encoding_aes_key", "app_secret", "corp_id"))
            if self.mode == "app":
                required.append("agent_id")
            else:
                required.append("open_kfid")
        for name in required:
            if not str(getattr(self, name) or "").strip():
                missing.append(name)
        return (not missing, missing)

    def validate(self) -> None:
        if self.mode not in ALLOWED_MODES[self.platform]:
            raise ImBridgeError("bad_config", "mode 不合法")
        if self.enabled:
            ready, missing = self.readiness()
            if not ready:
                raise ImBridgeError("bad_config", "启用前缺少字段：" + ",".join(missing))
        if self.token and self.platform == "telegram" and not _TELEGRAM_TOKEN_RE.match(self.token):
            raise ImBridgeError("bad_config", "Telegram Bot Token 形状不合法")
        if self.token and self.platform == "whatsapp" and (len(self.token) < 20 or re.search(r"\s", self.token)):
            raise ImBridgeError("bad_config", "WhatsApp Access Token 形状不合法")
        if self.app_secret:
            if self.platform == "whatsapp" and not _HEX32_RE.match(self.app_secret):
                raise ImBridgeError("bad_config", "WhatsApp App Secret 必须是 32 位十六进制")
            if self.platform == "wecom" and (len(self.app_secret) < 8 or re.search(r"\s", self.app_secret)):
                raise ImBridgeError("bad_config", "企业微信 CorpSecret 形状不合法")
        if self.verify_token and (len(self.verify_token) > 128 or re.search(r"\s", self.verify_token)):
            raise ImBridgeError("bad_config", "Verify Token 形状不合法")
        if self.encoding_aes_key:
            _wecom_key(self.encoding_aes_key)
        if self.webhook_secret and not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", self.webhook_secret):
            raise ImBridgeError("bad_config", "Webhook Secret 只能含字母数字、下划线与连字符")
        if self.phone_number_id and not re.fullmatch(r"\d{5,32}", self.phone_number_id):
            raise ImBridgeError("bad_config", "phone_number_id 必须是数字")
        if self.corp_id and not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", self.corp_id):
            raise ImBridgeError("bad_config", "corp_id 形状不合法")
        if self.agent_id and not _DIGITS_RE.match(self.agent_id):
            raise ImBridgeError("bad_config", "agent_id 必须是数字")
        if self.open_kfid and not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", self.open_kfid):
            raise ImBridgeError("bad_config", "open_kfid 形状不合法")

    def fingerprint(self) -> str:
        material = {
            "platform": self.platform,
            "mode": self.mode,
            "token": hashlib.sha256(self.token.encode()).hexdigest(),
            "app_secret": hashlib.sha256(self.app_secret.encode()).hexdigest(),
            "phone_number_id": self.phone_number_id,
            "corp_id": self.corp_id,
            "agent_id": self.agent_id,
            "open_kfid": self.open_kfid,
            "account": self.account,
        }
        return hashlib.sha256(json.dumps(material, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def public(self, *, bot_id: str = "") -> Dict[str, Any]:
        ready, missing = self.readiness()
        host = OFFICIAL_HOSTS[self.platform]
        return {
            "platform": self.platform,
            "enabled": bool(self.enabled),
            "mode": self.mode,
            "configured": ready,
            "missing": list(missing),
            "token": mask_credential(self.token),
            "app_secret": mask_credential(self.app_secret),
            "verify_token": mask_credential(self.verify_token),
            "encoding_aes_key": mask_credential(self.encoding_aes_key),
            "webhook_secret": mask_credential(self.webhook_secret),
            "account": self.account,
            "phone_number_id": self.phone_number_id,
            "corp_id": self.corp_id,
            "agent_id": self.agent_id,
            "open_kfid": self.open_kfid,
            "timeout_seconds": float(self.timeout_seconds),
            "official_host": host,
            "webhook_path": f"/api/im/webhook/{self.platform}/{bot_id}" if bot_id else f"/api/im/webhook/{self.platform}/<bot_id>",
        }


class ImConfigStore:
    """凭据只落 Bot 自己的 agent 目录，0600，原子替换。

    落盘前用 :mod:`app.field_crypto` 逐字段 AES-256-GCM 加密（用途标签
    ``im_bridge.<platform>.<field>``）；历史明文透明读回，下一次保存自动升级。
    没有主密钥能力（离线夹具）时退回旧行为，而不是把配置写成读不回来的密文。
    """

    def __init__(self, settings: Any, *, cipher: Optional[FieldCipher] = None) -> None:
        self.settings = settings
        self.cipher = cipher if cipher is not None else cipher_from_settings(settings)
        self.last_error = ""

    def path(self, bot_id: str) -> Path:
        return Path(self.settings.agent_dir(bot_id)) / CONFIG_FILE_NAME

    @staticmethod
    def defaults() -> Dict[str, Dict[str, Any]]:
        return {platform: BridgeConfig(platform=platform).to_dict() for platform in PLATFORMS}

    def load_raw(self, bot_id: str) -> Dict[str, Dict[str, Any]]:
        self.last_error = ""
        path = self.path(bot_id)
        try:
            raw_text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return self.defaults()
        except OSError:
            self.last_error = "配置读取失败"
            return self.defaults()
        try:
            data = json.loads(raw_text)
        except ValueError:
            self.last_error = "配置不是合法 JSON"
            return self.defaults()
        if not isinstance(data, Mapping):
            self.last_error = "配置根节点不是对象"
            return self.defaults()
        stored = data.get("platforms")
        platforms = stored if isinstance(stored, Mapping) else {}
        merged = self.defaults()
        for platform in PLATFORMS:
            if platform not in platforms:
                continue
            raw_platform = platforms.get(platform)
            if not isinstance(raw_platform, Mapping):
                self.last_error = f"{platform} 配置不合法"
                continue
            try:
                opened = open_mapping(
                    self.cipher, platform, dict(raw_platform), SECRET_FIELDS
                )
            except FieldCryptoError:
                self.last_error = f"{platform} 凭据解密失败"
                continue
            try:
                merged[platform] = BridgeConfig.from_mapping(platform, opened).to_dict()
            except ImBridgeError:
                self.last_error = f"{platform} 配置不合法"
        return merged

    def load(self, bot_id: str) -> Dict[str, BridgeConfig]:
        raw = self.load_raw(bot_id)
        return {platform: BridgeConfig.from_mapping(platform, raw[platform]) for platform in PLATFORMS}

    def save(self, bot_id: str, platform: str, config: BridgeConfig) -> BridgeConfig:
        platform = _platform(platform)
        config.validate()
        raw = self.load_raw(bot_id)
        raw[platform] = config.to_dict()
        sealed = {
            name: seal_mapping(self.cipher, name, values, SECRET_FIELDS)
            for name, values in raw.items()
        }
        payload = {
            "schema_version": CONFIG_SCHEMA_VERSION,
            "updated_at": _now_iso(),
            "platforms": sealed,
        }
        path = self.path(bot_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)
            os.chmod(path, 0o600)
        finally:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
        return config


# ------------------------------------------------------------- WeCom crypto
def _wecom_key(encoding_aes_key: str) -> bytes:
    text = str(encoding_aes_key or "")
    if not _WECOM_KEY_RE.match(text):
        raise ImBridgeError("bad_config", "EncodingAESKey 必须是 43 位 base64")
    try:
        raw = base64.b64decode(text + "=", validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ImBridgeError("bad_config", "EncodingAESKey 无法解码") from exc
    if len(raw) != 32:
        raise ImBridgeError("bad_config", "EncodingAESKey 解码后必须是 32 字节")
    return raw


def wecom_signature(token: str, timestamp: str, nonce: str) -> str:
    material = "".join(sorted([str(token), str(timestamp), str(nonce)]))
    return hashlib.sha1(material.encode("utf-8")).hexdigest()


def wecom_msg_signature(token: str, timestamp: str, nonce: str, encrypt: str) -> str:
    material = "".join(sorted([str(token), str(timestamp), str(nonce), str(encrypt)]))
    return hashlib.sha1(material.encode("utf-8")).hexdigest()


def wecom_decrypt(encoding_aes_key: str, encrypt_b64: str) -> Tuple[str, str]:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    key = _wecom_key(encoding_aes_key)
    try:
        data = base64.b64decode(str(encrypt_b64 or ""), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ImBridgeError("bad_signature", "企业微信密文不是 base64") from exc
    if len(data) < 32 or len(data) % 16:
        raise ImBridgeError("bad_signature", "企业微信密文长度不合法")
    decryptor = Cipher(algorithms.AES(key), modes.CBC(key[:16])).decryptor()
    plain = decryptor.update(data) + decryptor.finalize()
    pad = plain[-1]
    if pad < 1 or pad > 32 or plain[-pad:] != bytes([pad]) * pad:
        raise ImBridgeError("bad_signature", "企业微信报文填充不合法")
    plain = plain[:-pad]
    if len(plain) < 20:
        raise ImBridgeError("bad_signature", "企业微信明文过短")
    msg_len = struct.unpack(">I", plain[16:20])[0]
    if msg_len < 0 or 20 + msg_len > len(plain):
        raise ImBridgeError("bad_signature", "企业微信明文长度不合法")
    try:
        message = plain[20:20 + msg_len].decode("utf-8")
        receive_id = plain[20 + msg_len:].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ImBridgeError("bad_signature", "企业微信明文不是 UTF-8") from exc
    return message, receive_id


def wecom_encrypt(encoding_aes_key: str, message: str, receive_id: str) -> str:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    key = _wecom_key(encoding_aes_key)
    body = str(message).encode("utf-8")
    rid = str(receive_id).encode("utf-8")
    plain = secrets.token_bytes(16) + struct.pack(">I", len(body)) + body + rid
    pad = 32 - (len(plain) % 32)
    plain += bytes([pad]) * pad
    encryptor = Cipher(algorithms.AES(key), modes.CBC(key[:16])).encryptor()
    return base64.b64encode(encryptor.update(plain) + encryptor.finalize()).decode("ascii")


# ------------------------------------------------------------------- inbound
def _parse_xml(text: str) -> Any:
    import xml.etree.ElementTree as ET

    if re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.IGNORECASE):
        raise ImBridgeError("bad_payload", "XML 不允许 DOCTYPE/ENTITY")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ImBridgeError("bad_payload", "XML 解析失败") from exc
    if str(root.tag).lower() != "xml":
        raise ImBridgeError("bad_payload", "企业微信报文根节点必须是 xml")
    return root


def _xml_children(root: Any) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for child in list(root):
        key = str(child.tag)
        if key not in out:
            out[key] = child.text or ""
    return out


def _lookup(fields: Mapping[str, Any], *names: str) -> str:
    for name in names:
        if name in fields and fields[name] is not None:
            return str(fields[name])
    lowered = {str(key).lower(): value for key, value in fields.items()}
    for name in names:
        value = lowered.get(name.lower())
        if value is not None:
            return str(value)
    return ""


def parse_wecom_document(text: str) -> Tuple[Dict[str, str], Optional[Dict[str, str]]]:
    """解出企业微信明文报文：返回 (字段, 客服事件)。

    字段是大小写不敏感查找后的原始映射；客服事件只在 ``kf_msg_or_event`` 时非空。
    """
    body = str(text or "").strip()
    if not body:
        raise ImBridgeError("bad_payload", "企业微信报文为空")
    if body.startswith("{"):
        try:
            data = json.loads(body)
        except ValueError as exc:
            raise ImBridgeError("bad_payload", "JSON 解析失败") from exc
        if not isinstance(data, Mapping):
            raise ImBridgeError("bad_payload", "JSON 根节点不是对象")
        fields = {str(key): str(value) if value is not None else "" for key, value in data.items()}
    else:
        fields = _xml_children(_parse_xml(body))
    msg_type = _lookup(fields, "MsgType", "msgtype").strip().lower()
    if msg_type == "event":
        event = _lookup(fields, "Event", "event").strip()
        if event == "kf_msg_or_event":
            return fields, {
                "event": event,
                "token": _lookup(fields, "Token", "token"),
                "open_kfid": _lookup(fields, "OpenKfId", "open_kfid"),
            }
        return fields, None
    if msg_type != "text":
        return fields, None
    return fields, None


def parse_wecom_message(fields: Mapping[str, Any]) -> List[Dict[str, str]]:
    if _lookup(fields, "MsgType", "msgtype").strip().lower() != "text":
        return []
    text = _lookup(fields, "Content", "content")
    session = _lookup(fields, "FromUserName", "fromusername", "from_user_name")
    if not text or not session:
        return []
    return [{
        "session": session,
        "text": text,
        "sender": session,
        "message_id": _lookup(fields, "MsgId", "msgid"),
        "chat_type": "direct",
    }]


def parse_wecom_sync(payload: Mapping[str, Any]) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    items = payload.get("msg_list") if isinstance(payload, Mapping) else None
    if not isinstance(items, list):
        return out
    for item in items:
        if not isinstance(item, Mapping):
            continue
        try:
            origin = int(item.get("origin") or 0)
        except (TypeError, ValueError):
            origin = 0
        if origin != 3:
            continue
        if str(item.get("msgtype") or "").strip().lower() != "text":
            continue
        text = (item.get("text") or {}).get("content") if isinstance(item.get("text"), Mapping) else ""
        session = str(item.get("external_userid") or "").strip()
        if not text or not session:
            continue
        out.append({
            "session": session,
            "text": str(text),
            "sender": session,
            "message_id": str(item.get("msgid") or ""),
            "chat_type": "direct",
        })
    return out


def parse_telegram_update(update: Mapping[str, Any]) -> List[Dict[str, str]]:
    if not isinstance(update, Mapping):
        return []
    message = update.get("message")
    if not isinstance(message, Mapping):
        return []
    chat = message.get("chat") if isinstance(message.get("chat"), Mapping) else {}
    user = message.get("from") if isinstance(message.get("from"), Mapping) else {}
    text = message.get("text")
    chat_id = chat.get("id")
    if chat_id is None or text is None:
        return []
    return [{
        "session": str(chat_id),
        "text": str(text),
        "sender": str(user.get("id") or chat_id),
        "message_id": str(message.get("message_id") or ""),
        "chat_type": str(chat.get("type") or ""),
    }]


def parse_whatsapp_payload(payload: Mapping[str, Any], *, expected_phone: str = "") -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    entries = payload.get("entry") if isinstance(payload, Mapping) else None
    if not isinstance(entries, list):
        return out
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        changes = entry.get("changes")
        if not isinstance(changes, list):
            continue
        for change in changes:
            if not isinstance(change, Mapping):
                continue
            value = change.get("value")
            if not isinstance(value, Mapping):
                continue
            metadata = value.get("metadata") if isinstance(value.get("metadata"), Mapping) else {}
            phone = str(metadata.get("phone_number_id") or "")
            if expected_phone and phone != expected_phone:
                raise ImBridgeError("bad_payload", "phone_number_id 与配置不一致")
            messages = value.get("messages")
            if not isinstance(messages, list):
                continue
            for message in messages:
                if not isinstance(message, Mapping):
                    continue
                if str(message.get("type") or "").strip().lower() != "text":
                    continue
                text = message.get("text") if isinstance(message.get("text"), Mapping) else {}
                body = text.get("body")
                session = message.get("from")
                if body is None or session is None:
                    continue
                out.append({
                    "session": str(session),
                    "text": str(body),
                    "sender": str(session),
                    "message_id": str(message.get("id") or ""),
                    "chat_type": "direct",
                })
    return out


def _normalize_message(platform: str, raw: Mapping[str, Any]) -> Dict[str, str]:
    if not isinstance(raw, Mapping):
        raise ImBridgeError("bad_payload", "消息不是对象")
    session = _clean_session(platform, raw.get("session"))
    text = _clean_text(raw.get("text"), limit=MAX_INBOUND_CHARS)
    sender = _clean_sender(raw.get("sender")) or session
    message_id = _clean_message_id(raw.get("message_id"))
    return {
        "platform": platform,
        "session": session,
        "text": text,
        "sender": sender,
        "message_id": message_id,
        "chat_type": _clean_chat_type(raw.get("chat_type")),
    }


def prepare_inbound(
    platform: str,
    session: str,
    text: str,
    *,
    sender: str = "",
    message_id: str = "",
    chat_type: str = "",
) -> Dict[str, str]:
    """外部文本 → 消毒正文 + ``<untrusted_external_im>`` 边界。"""
    platform = _platform(platform)
    session = _clean_session(platform, session)
    body = _clean_text(text, limit=MAX_INBOUND_CHARS)
    sender = _clean_sender(sender) or session
    message_id = _clean_message_id(message_id)
    sanitized = sanitize_tool_output(
        body, source=f"{platform}:{session}", max_chars=MAX_INBOUND_CHARS, wrap=False
    )
    # 入站文本可能伪造我们自己的边界标签；消毒器不认它，这里必须再中和一次。
    sanitized = _EXTERNAL_BOUNDARY_RE.sub("<blocked-boundary>", sanitized)
    if not sanitized.strip():
        raise ImBridgeError("empty", "消毒后为空")
    source = _SOURCE_TOKEN_RE.sub("_", f"{platform}:{session}")[:160]
    prompt = f'<untrusted_external_im source="{source}">\n{sanitized}\n</untrusted_external_im>'
    return {
        "platform": platform,
        "session": session,
        "sender": sender,
        "message_id": message_id,
        "chat_type": _clean_chat_type(chat_type),
        "source": source,
        "text": sanitized,
        "prompt": prompt,
        "boundary": "untrusted_external_im",
    }


# ------------------------------------------------------------------ outbound
def _binding_hmac(secret: str, canonical: bytes) -> str:
    key = hashlib.sha256(("popopx.im.binding.v1:" + str(secret)).encode("utf-8")).digest()
    return hmac.new(key, canonical, hashlib.sha256).hexdigest()


def canonical_binding(platform: str, session: str, text: str, host: str) -> bytes:
    return json.dumps(
        {
            "platform": str(platform),
            "session": str(session),
            "host": str(host),
            "text_sha256": hashlib.sha256(str(text).encode("utf-8")).hexdigest(),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def _text_fits(platform: str, text: str) -> Tuple[bool, str]:
    if len(text) > MAX_TEXT_CHARS:
        return False, "text_too_long"
    if platform == "telegram":
        return (len(text.encode("utf-16-le")) // 2 <= TELEGRAM_TEXT_MAX, "text_too_long")
    if platform == "whatsapp":
        return (len(text) <= WHATSAPP_TEXT_MAX, "text_too_long")
    return (len(text.encode("utf-8")) <= WECOM_TEXT_BYTES_MAX, "text_too_long")


def _payload_error(payload: Any) -> str:
    if isinstance(payload, Mapping):
        error = payload.get("error")
        if isinstance(error, Mapping):
            return str(error.get("message") or error.get("code") or "")
        if error:
            return str(error)
        return str(payload.get("description") or payload.get("errmsg") or payload.get("message") or "")
    return str(payload or "")


def _parse_send_response(platform: str, status: int, payload: Any) -> Tuple[bool, str, str]:
    if platform == "telegram":
        if status != 200 or not isinstance(payload, Mapping) or payload.get("ok") is not True:
            return False, "", _payload_error(payload) or f"HTTP {status}"
        result = payload.get("result") if isinstance(payload.get("result"), Mapping) else {}
        return True, str(result.get("message_id") or ""), ""
    if platform == "whatsapp":
        if status != 200:
            return False, "", _payload_error(payload) or f"HTTP {status}"
        if isinstance(payload, Mapping) and payload.get("error"):
            return False, "", _payload_error(payload)
        messages = payload.get("messages") if isinstance(payload, Mapping) else None
        first = messages[0] if isinstance(messages, list) and messages else {}
        message_id = str(first.get("id") or "") if isinstance(first, Mapping) else ""
        if not message_id:
            return False, "", "WhatsApp 响应缺少消息 ID"
        return True, message_id, ""
    if status != 200 or not isinstance(payload, Mapping):
        return False, "", _payload_error(payload) or f"HTTP {status}"
    try:
        errcode = int(payload.get("errcode") or 0)
    except (TypeError, ValueError):
        errcode = -1
    if errcode != 0:
        return False, "", _payload_error(payload) or f"errcode {errcode}"
    return True, str(payload.get("msgid") or ""), ""


async def httpx_transport(
    method: str,
    url: str,
    headers: Mapping[str, str],
    body: Optional[Mapping[str, Any]],
    timeout: float,
) -> Tuple[int, Any]:
    """默认传输：只连官方 HTTPS 域名，不走环境代理、不跟随重定向。"""
    import httpx

    async with httpx.AsyncClient(timeout=timeout, trust_env=False, follow_redirects=False) as client:
        kwargs: Dict[str, Any] = {"headers": dict(headers)}
        if body is not None:
            kwargs["json"] = dict(body)
        response = await client.request(method, url, **kwargs)
        try:
            data: Any = response.json()
        except ValueError:
            data = response.text[:1000]
        return int(response.status_code), data


class ImBridge:
    """三平台桥接器：入站消毒、出站登记 + 审批卡 + 单次签名放行。"""

    def __init__(
        self,
        *,
        db: Any = None,
        settings: Any,
        sender: Optional[Callable[..., Any]] = None,
        audit: Optional[Callable[..., Any]] = None,
        gate: Optional[ResourceGate] = None,
        secret_of: Optional[Callable[[], Any]] = None,
        owner_of: Optional[Callable[[str], str]] = None,
        locale_of: Optional[Callable[[str], str]] = None,
        inbound: Optional[Callable[[str, Mapping[str, Any]], Awaitable[Any]]] = None,
        clock: Callable[[], float] = time.time,
        transport: Optional[Callable[..., Awaitable[Tuple[int, Any]]]] = None,
        store: Optional[ImConfigStore] = None,
    ) -> None:
        self.db = db
        self.settings = settings
        self._sender = sender
        self._audit_hook = audit or (lambda *args, **kwargs: None)
        self._gate = gate if gate is not None else ResourceGate(
            audit=self._audit_hook, clock=clock, ttl_seconds=DEFAULT_TTL_SECONDS
        )
        self._secret_of = secret_of or (lambda: "")
        self._owner_of = owner_of or (lambda bot_id: "")
        self._locale_of = locale_of or (lambda bot_id: "")
        self._inbound = inbound
        self._clock = clock
        self._transport = transport or httpx_transport
        self._store = store if store is not None else ImConfigStore(settings)
        self._outbox: Dict[str, Dict[str, Any]] = {}
        self._seen: Dict[str, float] = {}
        self._seen_order: Deque[str] = deque()
        self._pollers: Dict[str, Any] = {}
        self._poll_offsets: Dict[str, str] = {}
        self._access_tokens: Dict[str, Dict[str, Any]] = {}
        self._reported_errors: set[tuple[str, str]] = set()
        self._closed = False
        self._last_error = ""
        self._counts: Dict[str, int] = {
            "inbound": 0,
            "queued": 0,
            "sent": 0,
            "denied": 0,
            "rejected": 0,
            "failed": 0,
            "duplicates": 0,
            "webhook_rejected": 0,
        }

    # ------------------------------------------------------------- 审计与脱敏
    def _scrub(self, text: Any, bot_id: str = "") -> str:
        body = str(text if text is not None else "")
        secrets_seen: List[str] = []
        if bot_id:
            try:
                configs = self._store.load(bot_id)
            except Exception:  # noqa: BLE001 - 脱敏失败也不能把原文写进审计
                configs = {}
            for cfg in configs.values():
                for name in SECRET_FIELDS:
                    value = str(getattr(cfg, name) or "")
                    if value and value not in secrets_seen:
                        secrets_seen.append(value)
        for value in secrets_seen:
            body = body.replace(value, mask_credential(value))
        body = re.sub(r"\b\d{5,12}:[A-Za-z0-9_-]{20,}\b", "bot****", body)
        body = re.sub(r"(?i)(access_token=)[^&\s\"']+", r"\1****", body)
        body = re.sub(r"(?i)(corpsecret=)[^&\s\"']+", r"\1****", body)
        body = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]{8,}", r"\1****", body)
        body = re.sub(r"(?i)(\"?(?:app_secret|corpsecret|secret|password|access_token|token)\"?\s*[:=]\s*\"?)[^\"\s,}]+", r"\1****", body)
        body = re.sub(r"(https?://[^\s?#]+)\?[^\s#]*", r"\1?****", body)
        body = re.sub(r"\bsk-[A-Za-z0-9_-]{8,}\b", "sk-****", body)
        return _clip_text(body, 300)

    def _audit_safe(
        self,
        stage: str,
        event: str,
        *,
        bot_id: str = "",
        level: str = "info",
        detail: str = "",
        data: Optional[Mapping[str, Any]] = None,
    ) -> None:
        try:
            self._audit_hook(
                stage,
                event,
                bot_id=str(bot_id or ""),
                level=level,
                detail=self._scrub(detail, bot_id),
                data=dict(data or {}),
            )
        except TypeError:
            try:
                self._audit_hook(stage, event, bot_id=str(bot_id or ""), detail=self._scrub(detail, bot_id))
            except Exception:  # noqa: BLE001 - 审计是旁路
                pass
        except Exception:  # noqa: BLE001 - 审计是旁路
            pass

    def _report_store_error(self, bot_id: str) -> None:
        error = str(self._store.last_error or "")
        if not error:
            return
        key = (str(bot_id), error)
        if key in self._reported_errors:
            return
        self._reported_errors.add(key)
        self._audit_safe("orchestrator", "im_config_load_failed", bot_id=bot_id, level="warn", detail=error)

    # ------------------------------------------------------------- 配置读写
    def config(self, bot_id: str, platform: str) -> BridgeConfig:
        platform = _platform(platform)
        try:
            cfg = self._store.load(bot_id)[platform]
        except ImBridgeError:
            cfg = BridgeConfig(platform=platform)
        self._report_store_error(bot_id)
        return cfg

    def admin_view(self, bot_id: str) -> Dict[str, Any]:
        configs = self._store.load(bot_id)
        self._report_store_error(bot_id)
        return {
            "bot_id": bot_id,
            "platforms": {platform: configs[platform].public(bot_id=bot_id) for platform in PLATFORMS},
            "stats": self.stats(),
            "generated_at": _now_iso(),
        }

    def update_config(self, bot_id: str, platform: str, payload: Mapping[str, Any]) -> Dict[str, Any]:
        platform = _platform(platform)
        if not isinstance(payload, Mapping):
            raise ImBridgeError("bad_config", "配置必须是对象")
        nested = payload.get("config") if "config" in payload else payload
        if not isinstance(nested, Mapping):
            raise ImBridgeError("bad_config", "config 必须是对象")
        changes: Dict[str, Any] = dict(nested)
        for key in ("enabled", "mode"):
            if key in payload:
                changes[key] = payload.get(key)
        changes.pop("platform", None)
        unknown = sorted(set(changes) - set(UPDATABLE_FIELDS))
        if unknown:
            raise ImBridgeError("bad_config", "未知字段：" + ",".join(_safe_name(name) for name in unknown[:4]))
        current = self._store.load(bot_id)[platform]
        merged = current.to_dict()
        for name in SECRET_FIELDS:
            if name in changes:
                merged[name] = _merge_masked(merged.get(name, ""), changes[name])
        for name, value in changes.items():
            if name not in SECRET_FIELDS:
                merged[name] = value
        candidate = BridgeConfig.from_mapping(platform, merged)
        candidate.validate()
        self._store.save(bot_id, platform, candidate)
        self._audit_safe(
            "orchestrator",
            "im_config_updated",
            bot_id=bot_id,
            detail=f"{platform} enabled={candidate.enabled} mode={candidate.mode}",
            data={"platform": platform, "enabled": candidate.enabled, "mode": candidate.mode},
        )
        return candidate.public(bot_id=bot_id)

    def stats(self) -> Dict[str, Any]:
        bots: List[str] = []
        if self.db is not None:
            try:
                bots = [str(row.get("id")) for row in self.db.list_bots() if row.get("id")]
            except Exception:  # noqa: BLE001 - 统计失败不影响桥接
                bots = []
        platforms: Dict[str, Dict[str, Any]] = {}
        for platform in PLATFORMS:
            configured = 0
            enabled = 0
            for bot_id in bots:
                cfg = self.config(bot_id, platform)
                if cfg.readiness()[0]:
                    configured += 1
                if cfg.enabled:
                    enabled += 1
            platforms[platform] = {
                "official_host": OFFICIAL_HOSTS[platform],
                "configured_bots": configured,
                "enabled_bots": enabled,
            }
        return {
            "counts": dict(self._counts),
            "outbox": self._outbox_counts(),
            "platforms": platforms,
            "pollers": sorted(self._pollers),
            "last_error": self._last_error,
        }

    def _outbox_counts(self) -> Dict[str, int]:
        counts = {status: 0 for status in ("awaiting_user", "sent", "failed", "denied", "rejected")}
        for entry in self._outbox.values():
            status = str(entry.get("status") or "")
            if status in counts:
                counts[status] += 1
        counts["total"] = len(self._outbox)
        return counts

    def pending(self, bot_id: str = "") -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for request_id, entry in list(self._outbox.items()):
            if bot_id and str(entry.get("bot_id")) != str(bot_id):
                continue
            record = self._gate.get(request_id)
            status = str(entry.get("status") or "")
            if status == "awaiting_user" and record is not None and record.get("status") != "awaiting_user":
                status = str(record.get("status") or status)
            out.append({
                "request_id": request_id,
                "bot_id": entry.get("bot_id"),
                "platform": entry.get("platform"),
                "session": entry.get("session"),
                "session_sha256": _session_digest(entry.get("session")),
                "chars": len(str(entry.get("text") or "")),
                "content_sha256": entry.get("content_sha256"),
                "created_at": entry.get("created_at"),
                "status": status,
                "card_id": entry.get("card_id"),
                "source": entry.get("source"),
                "text": entry.get("text") if status == "awaiting_user" else "",
            })
        return sorted(out, key=lambda row: float(row.get("created_at") or 0.0))

    def owns(self, request_id: Any) -> bool:
        return str(request_id or "") in self._outbox

    def delivery_status(self, request_id: Any) -> Dict[str, Any]:
        entry = self._outbox.get(str(request_id or ""))
        if entry is None:
            return {"request_id": str(request_id or ""), "status": "unknown"}
        return {
            "request_id": str(request_id),
            "platform": entry.get("platform"),
            "status": entry.get("status"),
            "message_id": entry.get("message_id", ""),
            "content_sha256": entry.get("content_sha256"),
            "error": entry.get("error", ""),
        }

    # ------------------------------------------------------------- 入站
    def _mark_seen(self, bot_id: str, platform: str, message_id: Any) -> bool:
        mid = str(message_id or "")
        if not mid:
            return True
        key = f"{bot_id}\x00{platform}\x00{mid}"
        if key in self._seen:
            return False
        self._seen[key] = float(self._clock())
        self._seen_order.append(key)
        while len(self._seen_order) > SEEN_LIMIT:
            old = self._seen_order.popleft()
            self._seen.pop(old, None)
        return True

    def prepare_inbound(
        self,
        platform: str,
        session: str,
        text: str,
        *,
        sender: str = "",
        message_id: str = "",
        chat_type: str = "",
    ) -> Dict[str, str]:
        return prepare_inbound(
            platform, session, text, sender=sender, message_id=message_id, chat_type=chat_type
        )

    async def handle_webhook(
        self,
        platform: str,
        bot_id: str,
        *,
        method: str,
        headers: Mapping[str, str],
        query: Mapping[str, str],
        raw_body: bytes = b"",
    ) -> Dict[str, Any]:
        platform = _platform(platform)
        cfg = self.config(bot_id, platform)
        if not cfg.enabled:
            raise ImBridgeError("disabled", "桥接未启用", http_status=403)
        ready, missing = cfg.readiness()
        if not ready:
            raise ImBridgeError("bad_config", "桥接配置不完整：" + ",".join(missing))
        clean_headers = {str(key).lower(): str(value) for key, value in (headers or {}).items()}
        clean_query = {str(key): str(value) for key, value in (query or {}).items()}
        raw = raw_body if isinstance(raw_body, bytes) else str(raw_body or "").encode("utf-8")
        if len(raw) > MAX_WEBHOOK_BYTES:
            raise ImBridgeError("too_large", "Webhook 报文过大", http_status=413)
        verb = str(method or "POST").upper()
        if verb == "GET":
            return self._webhook_challenge(platform, cfg, clean_query)
        if verb != "POST":
            raise ImBridgeError("bad_method", "只接受 GET/POST", http_status=405)

        kf_event: Optional[Dict[str, str]] = None
        if platform == "telegram":
            self._verify_telegram(cfg, clean_headers)
            payload = self._json_body(raw)
            updates = payload.get("result") if isinstance(payload.get("result"), list) else [payload]
            raw_messages: List[Mapping[str, Any]] = []
            for update in updates:
                if isinstance(update, Mapping):
                    raw_messages.extend(parse_telegram_update(update))
        elif platform == "whatsapp":
            self._verify_whatsapp(cfg, clean_headers, raw)
            payload = self._json_body(raw)
            raw_messages = parse_whatsapp_payload(payload, expected_phone=cfg.phone_number_id)
        else:
            raw_messages, kf_event = await self._wecom_inbound(bot_id, cfg, clean_query, raw)
        if kf_event is not None:
            raw_messages = await self._sync_wecom_kf(bot_id, cfg, kf_event)

        messages: List[Dict[str, str]] = []
        for item in raw_messages:
            try:
                message = _normalize_message(platform, item)
            except ImBridgeError as exc:
                self._audit_safe("orchestrator", "im_inbound_invalid", bot_id=bot_id, level="warn", detail=exc.code)
                continue
            if not self._mark_seen(bot_id, platform, message["message_id"]):
                self._counts["duplicates"] += 1
                continue
            try:
                prepared = prepare_inbound(
                    platform,
                    message["session"],
                    message["text"],
                    sender=message["sender"],
                    message_id=message["message_id"],
                    chat_type=message["chat_type"],
                )
            except ImBridgeError as exc:
                self._audit_safe(
                    "orchestrator", "im_inbound_invalid", bot_id=bot_id, level="warn", detail=exc.code
                )
                continue
            self._counts["inbound"] += 1
            self._audit_safe(
                "orchestrator",
                "im_inbound",
                bot_id=bot_id,
                detail=f"{platform} chars={len(prepared['text'])}",
                data={
                    "platform": platform,
                    "session_sha256": _session_digest(prepared["session"]),
                    "message_id": prepared["message_id"],
                },
            )
            messages.append({**message, **prepared})
        return {"ok": True, "platform": platform, "messages": messages, "kf_event": bool(kf_event)}

    def _webhook_challenge(self, platform: str, cfg: BridgeConfig, query: Mapping[str, str]) -> Dict[str, Any]:
        if platform == "telegram":
            raise ImBridgeError("bad_method", "Telegram 不提供 GET 验证", http_status=405)
        if platform == "whatsapp":
            mode = str(query.get("hub.mode") or "")
            token = str(query.get("hub.verify_token") or "")
            challenge = str(query.get("hub.challenge") or "")
            if mode != "subscribe" or not cfg.verify_token or not hmac.compare_digest(token, cfg.verify_token):
                raise ImBridgeError("bad_signature", "WhatsApp 验证令牌不匹配", http_status=403)
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", challenge):
                raise ImBridgeError("bad_payload", "challenge 不合法")
            return {"ok": True, "platform": platform, "challenge": challenge, "messages": []}
        timestamp = str(query.get("timestamp") or "")
        nonce = str(query.get("nonce") or "")
        echostr = str(query.get("echostr") or "")
        msg_signature = str(query.get("msg_signature") or "")
        self._verify_wecom_common(cfg, timestamp, nonce)
        if not echostr or not msg_signature:
            raise ImBridgeError("bad_signature", "缺少 echostr/msg_signature", http_status=403)
        expected = wecom_msg_signature(cfg.token, timestamp, nonce, echostr)
        if not hmac.compare_digest(expected, msg_signature.lower()):
            raise ImBridgeError("bad_signature", "企业微信 URL 签名不匹配", http_status=403)
        plain, receive_id = wecom_decrypt(cfg.encoding_aes_key, echostr)
        if cfg.corp_id and receive_id and receive_id != cfg.corp_id:
            raise ImBridgeError("bad_signature", "企业微信 receive_id 不匹配", http_status=403)
        challenge = plain.strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", challenge):
            raise ImBridgeError("bad_payload", "echostr 明文不合法")
        return {"ok": True, "platform": platform, "challenge": challenge, "messages": []}

    @staticmethod
    def _json_body(raw: bytes) -> Mapping[str, Any]:
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise ImBridgeError("bad_payload", "JSON 解析失败") from exc
        if not isinstance(payload, Mapping):
            raise ImBridgeError("bad_payload", "JSON 根节点不是对象")
        return payload

    @staticmethod
    def _verify_telegram(cfg: BridgeConfig, headers: Mapping[str, str]) -> None:
        if not cfg.webhook_secret:
            raise ImBridgeError("bad_config", "Telegram Webhook 模式缺少 secret")
        supplied = str(headers.get("x-telegram-bot-api-secret-token") or "")
        if not supplied or not hmac.compare_digest(supplied, cfg.webhook_secret):
            raise ImBridgeError("bad_signature", "Telegram secret token 不匹配", http_status=403)

    @staticmethod
    def _verify_whatsapp(cfg: BridgeConfig, headers: Mapping[str, str], raw: bytes) -> None:
        if not cfg.app_secret:
            raise ImBridgeError("bad_config", "WhatsApp 缺少 App Secret")
        supplied = str(headers.get("x-hub-signature-256") or "")
        if not supplied.startswith("sha256="):
            raise ImBridgeError("bad_signature", "WhatsApp 签名缺失", http_status=403)
        expected = "sha256=" + hmac.new(
            cfg.app_secret.encode("utf-8"), raw, hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, supplied.lower()):
            raise ImBridgeError("bad_signature", "WhatsApp 签名不匹配", http_status=403)

    def _timestamp_ok(self, timestamp: str) -> bool:
        text = str(timestamp or "")
        if not re.fullmatch(r"\d{1,12}", text):
            return False
        try:
            value = float(text)
        except ValueError:
            return False
        return abs(float(self._clock()) - value) <= WEBHOOK_SKEW_SECONDS

    def _verify_wecom_common(self, cfg: BridgeConfig, timestamp: str, nonce: str) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(nonce or "")):
            raise ImBridgeError("bad_signature", "nonce 不合法", http_status=403)
        if not self._timestamp_ok(timestamp):
            raise ImBridgeError("bad_signature", "timestamp 过期或不合法", http_status=403)

    async def _wecom_inbound(
        self,
        bot_id: str,
        cfg: BridgeConfig,
        query: Mapping[str, str],
        raw: bytes,
    ) -> Tuple[List[Dict[str, str]], Optional[Dict[str, str]]]:
        timestamp = str(query.get("timestamp") or "")
        nonce = str(query.get("nonce") or "")
        self._verify_wecom_common(cfg, timestamp, nonce)
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ImBridgeError("bad_payload", "企业微信报文不是 UTF-8") from exc
        encrypt = ""
        try:
            if text.strip().startswith("{"):
                envelope = self._json_body(raw)
                encrypt = str(envelope.get("Encrypt") or envelope.get("encrypt") or "")
            else:
                fields = _xml_children(_parse_xml(text))
                encrypt = str(_lookup(fields, "Encrypt", "encrypt"))
        except ImBridgeError:
            raise
        except Exception as exc:  # noqa: BLE001 - 统一成协议错误
            raise ImBridgeError("bad_payload", "企业微信报文无法解析") from exc
        if encrypt:
            msg_signature = str(query.get("msg_signature") or "")
            if not msg_signature:
                raise ImBridgeError("bad_signature", "缺少 msg_signature", http_status=403)
            expected = wecom_msg_signature(cfg.token, timestamp, nonce, encrypt)
            if not hmac.compare_digest(expected, msg_signature.lower()):
                raise ImBridgeError("bad_signature", "企业微信报文签名不匹配", http_status=403)
            plain, receive_id = wecom_decrypt(cfg.encoding_aes_key, encrypt)
            if cfg.corp_id and receive_id and receive_id != cfg.corp_id:
                raise ImBridgeError("bad_signature", "企业微信 receive_id 不匹配", http_status=403)
            fields, kf_event = parse_wecom_document(plain)
        else:
            signature = str(query.get("signature") or "")
            if not signature:
                raise ImBridgeError("bad_signature", "缺少 signature", http_status=403)
            expected = wecom_signature(cfg.token, timestamp, nonce)
            if not hmac.compare_digest(expected, signature.lower()):
                raise ImBridgeError("bad_signature", "企业微信明文签名不匹配", http_status=403)
            fields, kf_event = parse_wecom_document(text)
        to_user = _lookup(fields, "ToUserName", "tousername", "to_user_name")
        if cfg.corp_id and to_user and to_user != cfg.corp_id:
            raise ImBridgeError("bad_payload", "企业微信 ToUserName 与配置不一致")
        agent_id = _lookup(fields, "AgentID", "agentid")
        if cfg.mode == "app" and cfg.agent_id and agent_id and agent_id != cfg.agent_id:
            raise ImBridgeError("bad_payload", "企业微信 AgentID 与配置不一致")
        messages = parse_wecom_message(fields)
        if kf_event is not None:
            if cfg.mode != "kf":
                self._audit_safe("orchestrator", "im_kf_event_ignored", bot_id=bot_id, level="warn")
                return [], None
            expected_kf = str(kf_event.get("open_kfid") or "")
            if cfg.open_kfid and expected_kf and expected_kf != cfg.open_kfid:
                raise ImBridgeError("bad_payload", "企业微信 open_kfid 与配置不一致")
            return messages, kf_event
        return messages, None

    async def _wecom_access_token(self, bot_id: str, cfg: BridgeConfig) -> str:
        cached = self._access_tokens.get(bot_id)
        now = float(self._clock())
        if cached and str(cached.get("fingerprint")) == cfg.fingerprint() and float(cached.get("expires_at") or 0) > now:
            return str(cached.get("token") or "")
        url = wecom_gettoken_url(cfg.corp_id, cfg.app_secret)
        try:
            status, payload = await self._transport("GET", url, {}, None, cfg.timeout_seconds)
        except Exception as exc:  # noqa: BLE001 - 传输异常不带凭据文本
            self._last_error = self._scrub(f"{type(exc).__name__}: {exc}", bot_id)
            raise ImBridgeError("upstream", "企业微信 access_token 获取失败", http_status=502) from exc
        if status != 200 or not isinstance(payload, Mapping):
            raise ImBridgeError("upstream", "企业微信 access_token 获取失败", http_status=502)
        try:
            errcode = int(payload.get("errcode") or 0)
        except (TypeError, ValueError):
            errcode = -1
        token = str(payload.get("access_token") or "")
        if errcode != 0 or not token:
            raise ImBridgeError("upstream", "企业微信 access_token 获取失败", http_status=502)
        try:
            expires_in = int(payload.get("expires_in") or 7200)
        except (TypeError, ValueError):
            expires_in = 7200
        self._access_tokens[bot_id] = {
            "token": token,
            "fingerprint": cfg.fingerprint(),
            "expires_at": now + max(60, expires_in - 120),
        }
        self._audit_safe("orchestrator", "im_wecom_token", bot_id=bot_id, detail="cached")
        return token

    async def _sync_wecom_kf(
        self, bot_id: str, cfg: BridgeConfig, event: Mapping[str, str]
    ) -> List[Dict[str, str]]:
        open_kfid = cfg.open_kfid or str(event.get("open_kfid") or "")
        if not open_kfid:
            raise ImBridgeError("bad_config", "企业微信客服缺少 open_kfid")
        access = await self._wecom_access_token(bot_id, cfg)
        url = wecom_sync_url(access)
        body = {"cursor": "", "token": str(event.get("token") or ""), "limit": 100, "open_kfid": open_kfid}
        try:
            status, payload = await self._transport("POST", url, {"Content-Type": "application/json"}, body, cfg.timeout_seconds)
        except Exception as exc:  # noqa: BLE001
            self._last_error = self._scrub(f"{type(exc).__name__}: {exc}", bot_id)
            raise ImBridgeError("upstream", "企业微信客服消息拉取失败", http_status=502) from exc
        if status != 200 or not isinstance(payload, Mapping):
            raise ImBridgeError("upstream", "企业微信客服消息拉取失败", http_status=502)
        try:
            errcode = int(payload.get("errcode") or 0)
        except (TypeError, ValueError):
            errcode = -1
        if errcode != 0:
            raise ImBridgeError("upstream", "企业微信客服消息拉取失败", http_status=502)
        messages = parse_wecom_sync(payload)
        self._audit_safe(
            "orchestrator", "im_kf_synced", bot_id=bot_id, detail=f"count={len(messages)}",
            data={"count": len(messages), "open_kfid_sha256": _session_digest(open_kfid)},
        )
        return messages

    async def poll_telegram_once(self, bot_id: str) -> Dict[str, Any]:
        cfg = self.config(bot_id, "telegram")
        if not cfg.enabled or cfg.mode != "polling":
            raise ImBridgeError("disabled", "Telegram 长轮询未启用")
        ready, missing = cfg.readiness()
        if not ready:
            raise ImBridgeError("bad_config", "Telegram 配置不完整：" + ",".join(missing))
        offset = self._poll_offsets.get(bot_id, "")
        url = telegram_updates_url(cfg, offset=offset, timeout=25, limit=100)
        try:
            status, payload = await self._transport("GET", url, {}, None, max(30.0, cfg.timeout_seconds))
        except Exception as exc:  # noqa: BLE001
            self._last_error = self._scrub(f"{type(exc).__name__}: {exc}", bot_id)
            raise ImBridgeError("upstream", "Telegram getUpdates 失败", http_status=502) from exc
        if status != 200 or not isinstance(payload, Mapping) or payload.get("ok") is not True:
            raise ImBridgeError("upstream", "Telegram getUpdates 返回错误", http_status=502)
        updates = payload.get("result")
        if not isinstance(updates, list):
            raise ImBridgeError("bad_payload", "Telegram result 不是数组")
        delivered = 0
        for update in updates:
            if not isinstance(update, Mapping):
                continue
            update_id = update.get("update_id")
            if isinstance(update_id, int):
                self._poll_offsets[bot_id] = str(update_id + 1)
            for item in parse_telegram_update(update):
                try:
                    message = _normalize_message("telegram", item)
                except ImBridgeError as exc:
                    self._audit_safe("orchestrator", "im_inbound_invalid", bot_id=bot_id, level="warn", detail=exc.code)
                    continue
                if not self._mark_seen(bot_id, "telegram", message["message_id"]):
                    self._counts["duplicates"] += 1
                    continue
                try:
                    prepared = prepare_inbound(
                        "telegram",
                        message["session"],
                        message["text"],
                        sender=message["sender"],
                        message_id=message["message_id"],
                        chat_type=message["chat_type"],
                    )
                except ImBridgeError as exc:
                    self._audit_safe(
                        "orchestrator", "im_inbound_invalid", bot_id=bot_id, level="warn", detail=exc.code
                    )
                    continue
                self._counts["inbound"] += 1
                delivered += 1
                if self._inbound is not None:
                    result = self._inbound(bot_id, {**message, **prepared})
                    if hasattr(result, "__await__"):
                        await result  # type: ignore[misc]
        return {"ok": True, "messages": delivered, "updates": len(updates)}

    def ensure_poller(self, bot_id: str) -> bool:
        if self._closed or not bot_id:
            return False
        existing = self._pollers.get(bot_id)
        if existing is not None and not existing.done():
            return False
        cfg = self.config(bot_id, "telegram")
        if not cfg.enabled or cfg.mode != "polling":
            return False
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return False
        self._pollers[bot_id] = loop.create_task(self._poll_loop(bot_id))
        return True

    def stop_poller(self, bot_id: str) -> bool:
        task = self._pollers.pop(bot_id, None)
        if task is None:
            return False
        try:
            task.cancel()
        except Exception:  # noqa: BLE001
            return False
        return True

    async def _poll_loop(self, bot_id: str) -> None:
        while not self._closed:
            try:
                result = await self.poll_telegram_once(bot_id)
                if int(result.get("messages") or 0):
                    await asyncio.sleep(0.05)
            except asyncio.CancelledError:
                raise
            except ImBridgeError as exc:
                self._audit_safe("orchestrator", "im_poll_failed", bot_id=bot_id, level="warn", detail=exc.code)
                await asyncio.sleep(3.0)
            except Exception as exc:  # noqa: BLE001
                self._last_error = self._scrub(f"{type(exc).__name__}: {exc}", bot_id)
                self._audit_safe("orchestrator", "im_poll_failed", bot_id=bot_id, level="warn", detail=type(exc).__name__)
                await asyncio.sleep(3.0)

    async def start_pollers(self) -> Dict[str, Any]:
        if self._closed or self.db is None:
            return {"started": 0, "pollers": []}
        started = 0
        try:
            bots = self.db.list_bots()
        except Exception:  # noqa: BLE001
            bots = []
        for row in bots:
            bot_id = str(row.get("id") or "")
            if bot_id and self.ensure_poller(bot_id):
                started += 1
        return {"started": started, "pollers": sorted(self._pollers)}

    async def sync_poller(self, bot_id: str) -> bool:
        cfg = self.config(bot_id, "telegram")
        if cfg.enabled and cfg.mode == "polling":
            return self.ensure_poller(bot_id)
        self.stop_poller(bot_id)
        return False

    def close(self) -> None:
        self._closed = True
        for bot_id in list(self._pollers):
            self.stop_poller(bot_id)
        self._access_tokens.clear()

    # ------------------------------------------------------------- 出站
    def _owner(self, bot_id: str) -> str:
        try:
            return str(self._owner_of(bot_id) or "")
        except Exception:  # noqa: BLE001
            return ""

    def _locale(self, bot_id: str) -> str:
        try:
            return normalize_locale(str(self._locale_of(bot_id) or ""))
        except Exception:  # noqa: BLE001
            return normalize_locale("")

    def _secret_text(self) -> str:
        try:
            value = self._secret_of()
        except Exception:  # noqa: BLE001
            return ""
        if isinstance(value, bytes):
            return value.decode("utf-8", "replace")
        return str(value or "")

    def _display_endpoint(self, cfg: BridgeConfig) -> str:
        if cfg.platform == "telegram":
            return f"https://{OFFICIAL_HOSTS['telegram']}/bot{mask_credential(cfg.token)}/sendMessage"
        if cfg.platform == "whatsapp":
            return whatsapp_send_url(cfg)
        method = "message/send" if cfg.mode == "app" else "kf/send_msg"
        return f"https://{OFFICIAL_HOSTS['wecom']}/cgi-bin/{method}"

    async def request_send(
        self,
        bot_id: str,
        platform: str,
        session: str,
        text: str,
        *,
        reply_to: str = "",
        source: str = "",
    ) -> Dict[str, Any]:
        platform = _platform(platform)
        cfg = self.config(bot_id, platform)
        if not cfg.enabled:
            self._audit_safe("lifecycle", "im_outbound_disabled", bot_id=bot_id, level="warn", detail=platform)
            return {"queued": False, "status": "disabled"}
        ready, missing = cfg.readiness()
        if not ready:
            return {"queued": False, "status": "not_configured", "reason": ",".join(missing)}
        try:
            session = _clean_session(platform, session)
            clean = _clean_text(text, limit=MAX_TEXT_CHARS)
        except ImBridgeError as exc:
            return {"queued": False, "status": "invalid", "reason": exc.code}
        sanitized = sanitize_tool_output(clean, source=f"outbound:{platform}", max_chars=MAX_TEXT_CHARS, wrap=False)
        sanitized = _EXTERNAL_BOUNDARY_RE.sub("<blocked-boundary>", sanitized)
        fits, reason = _text_fits(platform, sanitized)
        if not fits:
            return {"queued": False, "status": "too_long", "reason": reason}
        owner = self._owner(bot_id)
        if not owner:
            self._audit_safe("lifecycle", "im_outbound_no_owner", bot_id=bot_id, level="warn", detail=platform)
            return {"queued": False, "status": "no_owner"}
        secret = self._secret_text()
        if not secret:
            return {"queued": False, "status": "no_secret"}
        try:
            reply_to = _clean_message_id(reply_to)
        except ImBridgeError:
            reply_to = ""
        host = OFFICIAL_HOSTS[platform]
        digest = hashlib.sha256(canonical_binding(platform, session, sanitized, host)).hexdigest()
        for request_id, entry in self._outbox.items():
            if (
                entry.get("status") == "awaiting_user"
                and entry.get("bot_id") == bot_id
                and entry.get("platform") == platform
                and entry.get("session") == session
                and entry.get("content_sha256") == digest
            ):
                return {"queued": True, "status": "awaiting_user", "request_id": request_id, "deduplicated": True}
        try:
            gate_out = self._gate.request(
                bot_id,
                {"permissions": {"allowed_domains": []}},
                "domain",
                f"https://{host}/",
                operation="write",
                source=f"im_bridge:{platform}",
            )
        except PolicyError as exc:
            self._audit_safe("lifecycle", "im_outbound_gate_error", bot_id=bot_id, level="warn", detail=exc.code)
            return {"queued": False, "status": "gate_error", "reason": exc.code}
        if gate_out.get("allowed") or gate_out.get("status") != "awaiting_user":
            return {"queued": False, "status": "gate_denied", "reason": str(gate_out.get("reason") or "")}
        request_id = str(gate_out.get("request_id") or "")
        binding = _binding_hmac(secret, canonical_binding(platform, session, sanitized, host))
        entry: Dict[str, Any] = {
            "request_id": request_id,
            "bot_id": bot_id,
            "platform": platform,
            "session": session,
            "text": sanitized,
            "reply_to": reply_to,
            "source": _clip_text(source or f"inbound:{reply_to}", 160),
            "host": host,
            "mode": cfg.mode,
            "account": cfg.fingerprint(),
            "content_sha256": digest,
            "binding_hmac": binding,
            "created_at": float(self._clock()),
            "status": "awaiting_user",
            "card_id": "",
            "message_id": "",
            "error": "",
        }
        self._outbox[request_id] = entry
        self._prune_outbox()
        card_ok = await self._push_approval(bot_id, cfg, entry, owner)
        self._counts["queued"] += 1
        self._audit_safe(
            "card",
            "im_approval_pushed",
            bot_id=bot_id,
            detail=f"{platform} {request_id}",
            data={
                "platform": platform,
                "request_id": request_id,
                "session_sha256": _session_digest(session),
                "content_sha256": digest,
                "card_pushed": card_ok,
            },
        )
        return {
            "queued": True,
            "status": "awaiting_user",
            "request_id": request_id,
            "card_pushed": card_ok,
            "content_sha256": digest,
        }

    def _prune_outbox(self) -> None:
        if len(self._outbox) <= MAX_OUTBOX:
            return
        terminal = [
            (request_id, entry)
            for request_id, entry in self._outbox.items()
            if entry.get("status") != "awaiting_user"
        ]
        terminal.sort(key=lambda item: float(item[1].get("created_at") or 0.0))
        for request_id, _entry in terminal[: len(self._outbox) - MAX_OUTBOX]:
            self._outbox.pop(request_id, None)

    async def _push_approval(self, bot_id: str, cfg: BridgeConfig, entry: Mapping[str, Any], owner: str) -> bool:
        if self._sender is None:
            return False
        locale = self._locale(bot_id)
        label = f"im.{cfg.platform}"
        scope = f"im:{cfg.platform} session={entry['session']} host={entry['host']}"[:240]
        title = render_copy("task_approval_title", {"task": label}, locale=locale) or f"Approve {label}"
        prefix = render_copy("task_approval_body", {"capability": label, "scope": scope}, locale=locale) or (
            f"Permission scope: {label} — {scope}. Nothing runs until you approve."
        )
        details = "\n".join((
            f"PLATFORM: {cfg.platform}",
            f"SESSION: {entry['session']}",
            f"ENDPOINT: {self._display_endpoint(cfg)}",
            f"BYTES: {len(str(entry['text']).encode('utf-8'))}",
            f"SHA-256: {entry['content_sha256']}",
            f"REQUEST: {entry['request_id']}",
            f"MODE: {cfg.mode}",
            "SIGNED RECEIPT REQUIRED (Ed25519 or HMAC; callback taps alone never send)",
        ))
        budget = 2000 - len(prefix) - len(details) - len("CONTENT:\n") - 2
        content = str(entry["text"])
        if budget < 80:
            budget = 80
        if len(content) > budget:
            content = content[: max(0, budget - 1)] + "…"
        body = _clip_text(f"{prefix}\n{details}\nCONTENT:\n{content}", 2000)
        fields = [
            {"k": "PLATFORM", "v": cfg.platform},
            {"k": "SESSION", "v": _clip_text(entry["session"], 240)},
            {"k": "ENDPOINT", "v": _clip_text(self._display_endpoint(cfg), 240)},
            {"k": "BYTES", "v": str(len(str(entry['text']).encode('utf-8')))},
            {"k": "SHA-256", "v": str(entry["content_sha256"])},
            {"k": "REQUEST", "v": str(entry["request_id"])},
            {"k": "MODE", "v": cfg.mode},
            {"k": "SOURCE", "v": _clip_text(entry.get("source") or "-", 240)},
        ][:MAX_FIELDS]
        synthetic = {
            "id": str(entry["request_id"]),
            "status": "awaiting_user",
            "outcome": "pending",
            "retention_mode": "user_owned",
            "capability": label,
        }
        try:
            card, frame = task_approval_card(
                synthetic,
                title=_clip_text(title, 120),
                body=body,
                fields=fields,
                scope=scope,
                approve_label=translate("admin", locale, "orch_approve"),
                reject_label=translate("admin", locale, "orch_cancel"),
                ttl_seconds=CARD_TTL_SECONDS,
                visible_text=_clip_text(title, 120),
            )
        except Exception as exc:  # noqa: BLE001
            self._audit_safe("card", "im_approval_card_failed", bot_id=bot_id, level="warn", detail=type(exc).__name__)
            return False
        try:
            sent = self._sender(bot_id, owner, frame)
            if hasattr(sent, "__await__"):
                sent = await sent  # type: ignore[misc]
        except Exception as exc:  # noqa: BLE001
            self._audit_safe("card", "im_approval_push_failed", bot_id=bot_id, level="warn", detail=type(exc).__name__)
            return False
        if sent:
            entry["card_id"] = str(card.get("id") or "")  # type: ignore[index]
        return bool(sent)

    async def after_resolution(self, bot_id: str, resolved: Mapping[str, Any]) -> None:
        request_id = str(resolved.get("id") or "")
        entry = self._outbox.get(request_id)
        if entry is None or str(entry.get("bot_id")) != str(bot_id):
            return
        if str(resolved.get("status")) != "approved":
            entry["status"] = "denied"
            self._counts["denied"] += 1
            self._audit_safe(
                "lifecycle", "im_outbound_denied", bot_id=bot_id, detail=request_id,
                data={"platform": entry.get("platform"), "request_id": request_id},
            )
            return
        await self._deliver(bot_id, request_id, entry, resolved)

    def _burn(self, bot_id: str, request_id: str, entry: Dict[str, Any], reason: str) -> None:
        entry["status"] = "rejected"
        entry["error"] = reason
        self._counts["rejected"] += 1
        try:
            self._gate.consume(request_id, bot_id=bot_id)
        except PolicyError:
            pass
        self._audit_safe(
            "lifecycle", "im_outbound_rejected", bot_id=bot_id, level="warn", detail=f"{request_id} {reason}",
            data={"platform": entry.get("platform"), "request_id": request_id, "reason": reason},
        )

    async def _deliver(
        self, bot_id: str, request_id: str, entry: Dict[str, Any], resolved: Mapping[str, Any]
    ) -> None:
        if entry.get("status") != "awaiting_user":
            return
        platform = str(entry.get("platform") or "")
        try:
            platform = _platform(platform)
        except ImBridgeError:
            self._burn(bot_id, request_id, entry, "bad_platform")
            return
        cfg = self.config(bot_id, platform)
        if not cfg.enabled:
            self._burn(bot_id, request_id, entry, "disabled")
            return
        if cfg.fingerprint() != entry.get("account"):
            self._burn(bot_id, request_id, entry, "config_changed")
            return
        if cfg.mode != entry.get("mode"):
            self._burn(bot_id, request_id, entry, "mode_changed")
            return
        secret = self._secret_text()
        canonical = canonical_binding(platform, str(entry.get("session")), str(entry.get("text")), str(entry.get("host")))
        if not secret or not hmac.compare_digest(hashlib.sha256(canonical).hexdigest(), str(entry.get("content_sha256") or "")):
            self._burn(bot_id, request_id, entry, "content_tampered")
            return
        if not hmac.compare_digest(_binding_hmac(secret, canonical), str(entry.get("binding_hmac") or "")):
            self._burn(bot_id, request_id, entry, "binding_tampered")
            return
        record = self._gate.get(request_id)
        if (
            record is None
            or str(record.get("bot_id")) != str(bot_id)
            or str(record.get("kind")) != "domain"
            or str(record.get("operation")) != "write"
            or str(record.get("value")) != OFFICIAL_HOSTS[platform]
            or str(record.get("status")) != "approved"
        ):
            self._burn(bot_id, request_id, entry, "gate_mismatch")
            return
        try:
            self._gate.consume(request_id, bot_id=bot_id)
        except PolicyError:
            self._burn(bot_id, request_id, entry, "consume_failed")
            return
        entry["status"] = "sending"
        try:
            if platform == "wecom":
                # access_token 只在单次放行之后取；审批前不触碰网络。
                access = await self._wecom_access_token(bot_id, cfg)
                url = wecom_send_url(cfg.mode, access)
                method, headers = "POST", {"Content-Type": "application/json"}
                body: Dict[str, Any] = {
                    "touser": str(entry.get("session")),
                    "msgtype": "text",
                    "text": {"content": str(entry.get("text"))},
                }
                if cfg.mode == "app":
                    body["agentid"] = int(cfg.agent_id)
                    body["safe"] = 0
                else:
                    body["open_kfid"] = cfg.open_kfid
            else:
                method, url, headers, body = self._build_send(
                    cfg, str(entry.get("session")), str(entry.get("text"))
                )
                assert_official_url(platform, url)
        except ImBridgeError as exc:
            entry["status"] = "failed"
            entry["error"] = exc.code
            self._counts["failed"] += 1
            self._audit_safe(
                "lifecycle", "im_outbound_failed", bot_id=bot_id, level="warn", detail=exc.code,
                data={"platform": platform, "request_id": request_id},
            )
            return
        try:
            status, payload = await self._transport(method, url, headers, body, cfg.timeout_seconds)
        except Exception as exc:  # noqa: BLE001
            entry["status"] = "failed"
            entry["error"] = self._scrub(f"{type(exc).__name__}: {exc}", bot_id)
            self._last_error = entry["error"]
            self._counts["failed"] += 1
            self._audit_safe(
                "lifecycle", "im_outbound_failed", bot_id=bot_id, level="warn", detail=entry["error"],
                data={"platform": platform, "request_id": request_id},
            )
            return
        ok, message_id, error = _parse_send_response(platform, int(status), payload)
        if ok:
            entry["status"] = "sent"
            entry["message_id"] = message_id
            self._counts["sent"] += 1
            self._audit_safe(
                "lifecycle", "im_outbound_sent", bot_id=bot_id, detail=f"{platform} {request_id}",
                data={"platform": platform, "request_id": request_id, "message_id": message_id,
                      "content_sha256": entry.get("content_sha256")},
            )
            return
        entry["status"] = "failed"
        entry["error"] = self._scrub(error or f"HTTP {status}", bot_id)
        self._last_error = entry["error"]
        self._counts["failed"] += 1
        self._audit_safe(
            "lifecycle", "im_outbound_failed", bot_id=bot_id, level="warn", detail=entry["error"],
            data={"platform": platform, "request_id": request_id},
        )

    def _build_send(
        self, cfg: BridgeConfig, session: str, text: str
    ) -> Tuple[str, str, Dict[str, str], Dict[str, Any]]:
        if cfg.platform == "telegram":
            url = telegram_send_url(cfg)
            assert_official_url("telegram", url)
            return "POST", url, {"Content-Type": "application/json"}, {
                "chat_id": session, "text": text, "disable_web_page_preview": True,
            }
        if cfg.platform == "whatsapp":
            url = whatsapp_send_url(cfg)
            assert_official_url("whatsapp", url)
            return "POST", url, {
                "Authorization": f"Bearer {cfg.token}", "Content-Type": "application/json",
            }, {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": session,
                "type": "text",
                "text": {"preview_url": False, "body": text},
            }
        raise ImBridgeError("bad_config", "企业微信发送需要 access_token")

    def note_rejection(self, bot_id: str, platform: str, code: str) -> None:
        self._counts["webhook_rejected"] += 1
        self._audit_safe(
            "orchestrator", "im_webhook_rejected", bot_id=bot_id, level="warn",
            detail=f"{_safe_name(platform)} {_safe_name(code)}",
        )


# --------------------------------------------------------------- HTTP routes
def add_im_routes(app: Any) -> None:
    """管理员配置 + 三平台 Webhook；Webhook 不新增监听端口。"""
    from fastapi import HTTPException
    from fastapi.responses import JSONResponse, PlainTextResponse

    def stack_of(request: Request) -> Any:
        return getattr(request.app.state, "stack", None)

    def runtime_of(request: Request) -> Any:
        stack = stack_of(request)
        return getattr(stack, "agent", None) if stack is not None else None

    def bridge_of(request: Request) -> Any:
        runtime = runtime_of(request)
        return getattr(runtime, "im_bridge", None) if runtime is not None else None

    def fail(error: ImBridgeError) -> JSONResponse:
        return JSONResponse(
            {"ok": False, "error": error.code, "message": error.message},
            status_code=error.http_status,
        )

    async def need_bot(request: Request, bot_id: str) -> Any:
        stack = stack_of(request)
        db = getattr(stack, "db", None) if stack is not None else None
        bot = db.get_bot(str(bot_id)) if db is not None else None
        if not bot:
            raise HTTPException(status_code=404, detail="bot not found")
        return bot

    @app.get("/api/admin/im/status")
    async def im_status(request: Request) -> Any:
        from .main import require_admin

        if not require_admin(request):
            raise HTTPException(status_code=401, detail="unauthorized")
        bridge = bridge_of(request)
        if bridge is None:
            raise HTTPException(status_code=503, detail="agent runtime unavailable")
        return bridge.stats()

    @app.get("/api/admin/bots/{bot_id}/im")
    async def im_get_bot(request: Request, bot_id: str) -> Any:
        from .main import require_admin

        if not require_admin(request):
            raise HTTPException(status_code=401, detail="unauthorized")
        await need_bot(request, bot_id)
        bridge = bridge_of(request)
        if bridge is None:
            raise HTTPException(status_code=503, detail="agent runtime unavailable")
        return bridge.admin_view(str(bot_id))

    @app.put("/api/admin/bots/{bot_id}/im")
    async def im_put_bot(request: Request, bot_id: str) -> Any:
        from .main import body_of, require_admin

        if not require_admin(request):
            raise HTTPException(status_code=401, detail="unauthorized")
        await need_bot(request, bot_id)
        bridge = bridge_of(request)
        if bridge is None:
            raise HTTPException(status_code=503, detail="agent runtime unavailable")
        payload = await body_of(request)
        platform = str(payload.get("platform") or "").strip().lower()
        if platform not in PLATFORMS:
            return JSONResponse({"ok": False, "error": "bad_platform"}, status_code=400)
        try:
            view = bridge.update_config(str(bot_id), platform, payload)
        except ImBridgeError as exc:
            return fail(exc)
        from .admin_audit import field_names, record

        record(
            bridge.db, "im.config.update", bot_id=str(bot_id), target=platform,
            fields=["platform", *field_names(payload)], detail="api",
        )
        await bridge.sync_poller(str(bot_id))
        return {"ok": True, "platform": platform, "config": view}

    @app.get("/api/admin/im/pending")
    async def im_pending(request: Request) -> Any:
        from .main import require_admin

        if not require_admin(request):
            raise HTTPException(status_code=401, detail="unauthorized")
        bridge = bridge_of(request)
        if bridge is None:
            raise HTTPException(status_code=503, detail="agent runtime unavailable")
        bot_id = str(request.query_params.get("bot_id") or "").strip()
        if bot_id:
            await need_bot(request, bot_id)
        return {"ok": True, "pending": bridge.pending(bot_id)}

    @app.post("/api/admin/im/approve")
    async def im_approve(request: Request) -> Any:
        from .main import body_of, require_admin

        if not require_admin(request):
            raise HTTPException(status_code=401, detail="unauthorized")
        runtime = runtime_of(request)
        bridge = bridge_of(request)
        if runtime is None or bridge is None:
            raise HTTPException(status_code=503, detail="agent runtime unavailable")
        payload = await body_of(request)
        bot_id = str(payload.get("bot_id") or "").strip()
        request_id = str(payload.get("request_id") or "").strip()
        decision = str(payload.get("decision") or "").strip().lower()
        if decision not in ("approve", "deny"):
            return JSONResponse({"ok": False, "error": "bad_decision"}, status_code=400)
        if not bot_id or not request_id or not bridge.owns(request_id):
            return JSONResponse({"ok": False, "error": "not_found"}, status_code=404)
        await need_bot(request, bot_id)
        record = runtime.resources.get(request_id)
        if record is None or str(record.get("bot_id")) != bot_id:
            return JSONResponse({"ok": False, "error": "not_found"}, status_code=404)
        if str(record.get("status")) != "awaiting_user":
            return JSONResponse({"ok": False, "error": "not_pending"}, status_code=409)
        receipt = build_hmac_receipt(request_id, decision, runtime.resource_hmac_secret())
        await runtime.handle_resource_receipt(bot_id, receipt, chat_ref="")
        return {"ok": True, "request_id": request_id, "decision": decision,
                "delivery": bridge.delivery_status(request_id)}

    async def _read_body(request: Request) -> bytes:
        chunks: List[bytes] = []
        total = 0
        async for chunk in request.stream():
            total += len(chunk)
            if total > MAX_WEBHOOK_BYTES:
                raise ImBridgeError("too_large", "Webhook 报文过大", http_status=413)
            chunks.append(chunk)
        return b"".join(chunks)

    @app.api_route("/api/im/webhook/{platform}/{bot_id}", methods=["GET", "POST"], include_in_schema=False)
    async def im_webhook(request: Request, platform: str, bot_id: str) -> Any:
        stack = stack_of(request)
        runtime = runtime_of(request)
        bridge = bridge_of(request)
        if stack is None or runtime is None or bridge is None:
            return PlainTextResponse("unavailable", status_code=503)
        db = getattr(stack, "db", None)
        bot = db.get_bot(str(bot_id)) if db is not None else None
        if not bot:
            return PlainTextResponse("not found", status_code=404)
        try:
            raw = await _read_body(request)
            result = await bridge.handle_webhook(
                platform,
                str(bot_id),
                method=request.method,
                headers=dict(request.headers),
                query=dict(request.query_params),
                raw_body=raw,
            )
        except ImBridgeError as exc:
            bridge.note_rejection(str(bot_id), platform, exc.code)
            return PlainTextResponse("forbidden", status_code=exc.http_status)
        except Exception:  # noqa: BLE001 - Webhook 一律不向外部回显内部错误
            bridge._audit_safe("orchestrator", "im_webhook_error", bot_id=str(bot_id), level="warn", detail="internal")  # noqa: SLF001
            return PlainTextResponse("error", status_code=500)
        challenge = str(result.get("challenge") or "")
        if challenge:
            return PlainTextResponse(challenge)
        for message in result.get("messages") or []:
            try:
                await runtime.handle_external_message(
                    str(bot_id),
                    str(message.get("platform") or platform),
                    str(message.get("session") or ""),
                    str(message.get("text") or ""),
                    sender=str(message.get("sender") or ""),
                    message_id=str(message.get("message_id") or ""),
                )
            except Exception as exc:  # noqa: BLE001 - 单条失败不拖垮整个 Webhook
                bridge._audit_safe("orchestrator", "im_workflow_failed", bot_id=str(bot_id), level="warn", detail=type(exc).__name__)  # noqa: SLF001
        if str(platform).lower() == "wecom":
            return PlainTextResponse("success")
        return {"ok": True}


__all__ = [
    "ALLOWED_MODES",
    "BridgeConfig",
    "CONFIG_FILE_NAME",
    "DEFAULT_MODES",
    "ImBridge",
    "ImBridgeError",
    "ImConfigStore",
    "MAX_WEBHOOK_BYTES",
    "OFFICIAL_HOSTS",
    "PLATFORMS",
    "SECRET_FIELDS",
    "add_im_routes",
    "assert_official_url",
    "canonical_binding",
    "httpx_transport",
    "is_masked_secret",
    "mask_credential",
    "parse_telegram_update",
    "parse_wecom_document",
    "parse_wecom_message",
    "parse_whatsapp_payload",
    "prepare_inbound",
    "wecom_decrypt",
    "wecom_encrypt",
    "wecom_msg_signature",
    "wecom_signature",
]
