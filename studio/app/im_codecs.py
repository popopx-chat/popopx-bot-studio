"""IM 桥接的编解码与清洗原语（P2-01 拆分）。

纯函数 + 标准库（企业微信加解密另需 ``cryptography``），不持有任何状态，也不
导入 ``im_bridge``：凭据掩码、字段清洗、企业微信 AES/SHA1 报文编解码，以及
Telegram / WhatsApp / 企业微信三类入站负载解析都集中在这里。``im_bridge`` 将
全部名字重新导出，旧导入路径与 ``__all__`` 保持不变。
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
import secrets
import struct
from datetime import datetime, timezone
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .output_guard import sanitize_tool_output

PLATFORMS: Tuple[str, ...] = ("telegram", "whatsapp", "wecom")
MAX_INBOUND_CHARS = 4000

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
    # 企业微信回调签名协议规定 SHA1；换成更长摘要会直接验签失败。
    return hashlib.sha1(material.encode("utf-8")).hexdigest()  # nosec B324


def wecom_msg_signature(token: str, timestamp: str, nonce: str, encrypt: str) -> str:
    material = "".join(sorted([str(token), str(timestamp), str(nonce), str(encrypt)]))
    # 同上：协议常量，只用于与微信服务器比对。
    return hashlib.sha1(material.encode("utf-8")).hexdigest()  # nosec B324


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
