"""Mac Node PAP v1 worker 客户端与回执校验。

绑定实现：``popopx-mac-node/Sources/PopopxMacNode/PAP/PAPProtocol.swift``
（分支 ``feat/pap-worker``）。与 Service Suite 的 PAP 是两套互不兼容的线协议：
这里是 ``field=value`` 文本签名体 + 排序键 JSON 载荷摘要（``/`` 转义为 ``\\/``），
信封 12 键；回调只带摘要与计数，永不携带正文。

发现：``ECO_NODE_URL`` 手工配置，或经 ``mdns.py`` 在局域网内发现后仍要求
操作员确认并钉扎公钥。本模块只连接回环地址；私网 IP 还要 ``ECO_NODE_ALLOW_PRIVATE=1``
与已配置的 ``ECO_NODE_PUBKEY``。
"""

from __future__ import annotations

import base64
import hashlib
import ipaddress
import json
import secrets
import time
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, Mapping, Optional, Set, Tuple
from urllib.parse import urlsplit

from . import pap_crypto

NODE_PAP_VERSION = "1.0"
NODE_CAPABILITIES = ("llm.inference", "text.summarize", "media.process")
MAX_PAYLOAD_BYTES = 8_388_608
MAX_TEXT_CHARACTERS = 65_536
REPLAY_WINDOW_SECONDS = 120
MAX_FIELD_CHARS = 80
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
TOKEN_HEADER = "X-PPX-Token"
TASK_PATH = "/api/pap/v1/tasks"
CAPABILITIES_PATH = "/api/pap/v1/capabilities"
STATUS_PATH = "/api/pap/v1/status"
REGISTRATION_PATH = "/api/pap/v1/registration"
DEFAULT_TIMEOUT = 30.0

TASK_FIELDS = (
    "pap_version",
    "message_id",
    "task_id",
    "sender",
    "sender_key",
    "target_node",
    "capability",
    "issued_at",
    "callback_url",
    "payload",
    "payload_sha256",
    "signature",
)
PAYLOAD_FIELDS = ("prompt", "text", "model", "media_base64")
CALLBACK_FIELDS = (
    "pap_version",
    "message_id",
    "task_id",
    "capability",
    "status",
    "sender_node",
    "sender_key",
    "result",
    "error_code",
    "issued_at",
    "metrics",
    "signature",
)
RESULT_FIELDS = ("output_sha256", "output_bytes", "output_characters", "fields")
METRIC_FIELDS = (
    "received_at",
    "started_at",
    "finished_at",
    "queue_ms",
    "execution_ms",
    "total_ms",
)
#: 回调 ``result.fields`` 的允许集：能力描述与计数，绝无正文。
RESULT_FIELD_WHITELIST = (
    "model",
    "input_characters",
    "summary_sentences",
    "format",
    "width",
    "height",
    "media_bytes",
)


class PapNodeError(RuntimeError):
    """一次 Mac Node 调用/校验的拒绝。"""

    def __init__(self, code: str, detail: str = "", status_code: int = 400) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


# ----------------------------------------------------------------- canonical
def canonical_payload(payload: Mapping[str, Any]) -> bytes:
    """Swift ``NodeJSON.encoder()`` 的等价物：排序键、紧凑、``/``→``\\/``。"""
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return text.replace("/", "\\/").encode("utf-8")


def payload_digest(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_payload(payload)).hexdigest()


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")


def signing_body(fields: list) -> str:
    return "\n".join(f"{name}={_escape(value)}" for name, value in fields)


def task_signing_body(envelope: Mapping[str, Any]) -> str:
    return signing_body(
        [
            ("pap-task.v1", str(envelope.get("message_id") or "")),
            ("papVersion", str(envelope.get("pap_version") or "")),
            ("task", str(envelope.get("task_id") or "")),
            ("sender", str(envelope.get("sender") or "")),
            ("senderKey", str(envelope.get("sender_key") or "")),
            ("target", str(envelope.get("target_node") or "")),
            ("capability", str(envelope.get("capability") or "")),
            ("issuedAt", str(envelope.get("issued_at") or "")),
            ("callback", str(envelope.get("callback_url") or "")),
            ("payloadSHA256", str(envelope.get("payload_sha256") or "")),
        ]
    )


def callback_signing_body(envelope: Mapping[str, Any]) -> str:
    result = envelope.get("result") if isinstance(envelope.get("result"), Mapping) else {}
    metrics = envelope.get("metrics") if isinstance(envelope.get("metrics"), Mapping) else {}
    return signing_body(
        [
            ("pap-callback.v1", str(envelope.get("message_id") or "")),
            ("papVersion", str(envelope.get("pap_version") or "")),
            ("task", str(envelope.get("task_id") or "")),
            ("capability", str(envelope.get("capability") or "")),
            ("status", str(envelope.get("status") or "")),
            ("sender", str(envelope.get("sender_node") or "")),
            ("senderKey", str(envelope.get("sender_key") or "")),
            ("resultSHA256", str(result.get("output_sha256") or "")),
            ("error", str(envelope.get("error_code") or "")),
            ("issuedAt", str(envelope.get("issued_at") or "")),
            ("queueMs", str(metrics.get("queue_ms", ""))),
            ("executionMs", str(metrics.get("execution_ms", ""))),
            ("totalMs", str(metrics.get("total_ms", ""))),
        ]
    )


def iso_timestamp(now: Optional[float] = None) -> str:
    moment = datetime.fromtimestamp(time.time() if now is None else now, tz=timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_timestamp(text: object) -> Optional[float]:
    value = str(text or "")
    if len(value) != 20:
        return None
    try:
        moment = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return moment.timestamp()


# --------------------------------------------------------------- URL policy
def validate_node_url(url: str, *, allow_private: bool = False, pinned_key: str = "") -> str:
    """节点地址：回环默认；私网 IP 需显式放行且已钉扎公钥。"""
    value = str(url or "").strip()
    if not value:
        raise PapNodeError("bad_url", "节点地址为空", status_code=503)
    if any(char.isspace() or ord(char) < 33 or ord(char) == 127 for char in value):
        raise PapNodeError("bad_url", "节点地址含空白或控制字符")
    parts = urlsplit(value)
    scheme = (parts.scheme or "").lower()
    if scheme not in {"http", "https"}:
        raise PapNodeError("bad_scheme", "节点地址只接受 http/https")
    if parts.username or parts.password:
        raise PapNodeError("bad_url", "节点地址不允许 userinfo")
    if parts.fragment or parts.query:
        raise PapNodeError("bad_url", "节点地址不允许 fragment/query")
    host = (parts.hostname or "").strip().lower()
    if not host:
        raise PapNodeError("bad_url", "节点地址缺少主机")
    loopback = host in {"localhost", "::1"} or host.startswith("127.")
    if not loopback:
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            raise PapNodeError("bad_url", "节点主机必须是回环或私网 IP 字面量") from None
        if address.is_link_local or address.is_multicast or address.is_unspecified:
            raise PapNodeError("bad_url", "拒绝 link-local/multicast/unspecified 节点地址")
        if not allow_private:
            raise PapNodeError("bad_url", "连接私网节点需要 ECO_NODE_ALLOW_PRIVATE=1", status_code=503)
        if not address.is_private:
            raise PapNodeError("bad_url", "节点只允许回环或私网地址")
        if not pap_crypto.key_shape_ok(pinned_key):
            raise PapNodeError("bad_url", "连接私网节点必须先配置 ECO_NODE_PUBKEY", status_code=503)
    if scheme == "http" and not (loopback or (allow_private and pinned_key)):
        raise PapNodeError("bad_scheme", "节点明文 http 只允许回环或已钉扎私网")
    return value.rstrip("/")


def validate_callback_url(url: str) -> str:
    """节点侧回调地址规则：https，或回环 http（与 worker 完全一致）。"""
    value = str(url or "").strip()
    if not value:
        raise PapNodeError("callback_refused", "callback_url 为空")
    parts = urlsplit(value)
    scheme = (parts.scheme or "").lower()
    host = (parts.hostname or "").lower()
    if scheme == "https" and host:
        return value
    if scheme == "http" and host in {"127.0.0.1", "localhost", "::1"}:
        return value
    raise PapNodeError("callback_refused", "callback_url 必须为 https（回环 http 除外）")


# ------------------------------------------------------------- build/verify
def build_task_envelope(
    *,
    sender: str,
    seed_b64url: str,
    capability: str,
    payload: Mapping[str, Any],
    target_node: str = "",
    callback_url: Optional[str] = None,
    task_id: Optional[str] = None,
    message_id: Optional[str] = None,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """构造并签名一个任务信封；所有字段先按 worker 的口径自检。"""
    for label, value in (("sender", sender), ("task_id", task_id or "pap-task-x"), ("target_node", target_node)):
        if value and len(str(value)) > MAX_FIELD_CHARS:
            raise PapNodeError("malformed_field", f"{label} 超过 {MAX_FIELD_CHARS} 字符")
    if not str(sender or "").strip():
        raise PapNodeError("malformed_field", "sender 不能为空")
    if capability not in NODE_CAPABILITIES:
        raise PapNodeError("unknown_capability", f"未知能力：{capability}")
    if set(payload) != set(PAYLOAD_FIELDS):
        raise PapNodeError("invalid_payload", "payload 必须且只能包含 prompt/text/model/media_base64")
    for key in ("prompt", "text", "model", "media_base64"):
        if not isinstance(payload.get(key), str):
            raise PapNodeError("invalid_payload", f"payload.{key} 必须是字符串")
    for key in ("prompt", "text"):
        if len(payload[key]) > MAX_TEXT_CHARACTERS:
            raise PapNodeError("payload_too_large", f"payload.{key} 超过 {MAX_TEXT_CHARACTERS} 字符")
    digest = payload_digest(payload)
    raw_size = len(canonical_payload(payload))
    if raw_size > MAX_PAYLOAD_BYTES:
        raise PapNodeError("payload_too_large", f"canonical payload 超过 {MAX_PAYLOAD_BYTES} 字节")
    callback = validate_callback_url(callback_url) if callback_url else ""
    public_key = pap_crypto.public_key_b64_from_seed(seed_b64url)
    unsigned = {
        "pap_version": NODE_PAP_VERSION,
        "message_id": message_id or ("pap-msg-" + secrets.token_hex(16)),
        "task_id": task_id or ("pap-task-" + secrets.token_hex(16)),
        "sender": str(sender),
        "sender_key": public_key,
        "target_node": str(target_node or ""),
        "capability": capability,
        "issued_at": iso_timestamp(now),
        "callback_url": callback or None,
        "payload": {key: payload[key] for key in PAYLOAD_FIELDS},
        "payload_sha256": digest,
    }
    signature = pap_crypto.sign_message(seed_b64url, task_signing_body(unsigned).encode("utf-8"))
    return {**unsigned, "signature": signature}


def verify_task_signature(envelope: Mapping[str, Any]) -> bool:
    key = envelope.get("sender_key")
    signature = envelope.get("signature")
    if not isinstance(key, str) or not isinstance(signature, str):
        return False
    return pap_crypto.verify_message(key, signature, task_signing_body(envelope).encode("utf-8"))


def validate_callback(
    raw: Any,
    *,
    expected_task_id: str,
    expected_capability: str,
    pinned_key: str,
    now: Optional[float] = None,
    seen_message_ids: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """校验 worker 的回调：闭集、钉扎、时间窗、result 白名单、正文零出现。"""
    if not isinstance(raw, Mapping):
        raise PapNodeError("callback_not_object", "回调必须是 JSON 对象")
    keys = set(raw)
    expected = set(CALLBACK_FIELDS)
    missing = sorted(expected - keys)
    if missing:
        raise PapNodeError("callback_field_missing", "缺少字段：%s" % ", ".join(missing))
    unknown = sorted(keys - expected)
    if unknown:
        raise PapNodeError("callback_field_unknown", "未知字段：%s" % ", ".join(unknown))
    if raw.get("pap_version") != NODE_PAP_VERSION:
        raise PapNodeError("callback_version_unsupported", "回调 pap_version 不是 1.0")
    if str(raw.get("task_id") or "") != expected_task_id:
        raise PapNodeError("callback_task_mismatch", "回调 task_id 与本端派发的任务不一致")
    if raw.get("capability") != expected_capability:
        raise PapNodeError("callback_capability_mismatch", "回调 capability 与派发不一致")
    message_id = raw.get("message_id")
    if not isinstance(message_id, str) or not message_id or len(message_id) > MAX_FIELD_CHARS:
        raise PapNodeError("callback_field_invalid", "message_id 必须是 1–80 字符")
    if seen_message_ids is not None and message_id in seen_message_ids:
        raise PapNodeError("callback_replayed", "该回调 message_id 已处理过", status_code=409)
    if not isinstance(raw.get("sender_key"), str) or raw.get("sender_key") != pinned_key:
        raise PapNodeError("callback_key_mismatch", "回调签名键与钉扎公钥不一致", status_code=403)
    timestamp = parse_timestamp(raw.get("issued_at"))
    if timestamp is None:
        raise PapNodeError("callback_field_invalid", "issued_at 必须是 ISO-8601 UTC 整秒")
    current = time.time() if now is None else float(now)
    if abs(current - timestamp) > REPLAY_WINDOW_SECONDS:
        raise PapNodeError("callback_outside_window", "回调超出 ±120 秒时间窗", status_code=403)
    status = raw.get("status")
    if status not in ("succeeded", "failed"):
        raise PapNodeError("callback_field_invalid", "status 必须是 succeeded 或 failed")
    result = raw.get("result")
    error_code = raw.get("error_code")
    if status == "failed":
        if not isinstance(error_code, str) or not error_code:
            raise PapNodeError("callback_field_invalid", "failed 回调必须带 error_code")
        if result is not None:
            raise PapNodeError("callback_field_invalid", "failed 回调不带 result")
    else:
        if error_code not in (None, ""):
            raise PapNodeError("callback_field_invalid", "succeeded 回调不带 error_code")
        if not isinstance(result, Mapping):
            raise PapNodeError("callback_field_invalid", "succeeded 回调必须带 result")
    if isinstance(result, Mapping):
        if set(result) != set(RESULT_FIELDS):
            raise PapNodeError("callback_field_invalid", "result 必须且只能包含 output_sha256/output_bytes/output_characters/fields")
        output_sha = result.get("output_sha256")
        if not isinstance(output_sha, str) or len(output_sha) != 64 or any(c not in "0123456789abcdef" for c in output_sha):
            raise PapNodeError("callback_field_invalid", "output_sha256 必须是 64 位小写十六进制")
        for key in ("output_bytes", "output_characters"):
            value = result.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise PapNodeError("callback_field_invalid", f"{key} 必须是非负整数")
        fields = result.get("fields")
        if not isinstance(fields, Mapping):
            raise PapNodeError("callback_field_invalid", "result.fields 必须是对象")
        for key, value in fields.items():
            if key not in RESULT_FIELD_WHITELIST:
                raise PapNodeError("callback_field_unknown", f"result.fields.{key} 不在允许集")
            if isinstance(value, bool) or not isinstance(value, (str, int)):
                raise PapNodeError("callback_field_invalid", f"result.fields.{key} 必须是字符串或整数")
            if isinstance(value, str) and len(value) > 128:
                raise PapNodeError("callback_field_invalid", f"result.fields.{key} 超过 128 字符")
        if len(fields) > len(RESULT_FIELD_WHITELIST):
            raise PapNodeError("callback_field_invalid", "result.fields 条目过多")
    metrics = raw.get("metrics")
    if not isinstance(metrics, Mapping) or set(metrics) != set(METRIC_FIELDS):
        raise PapNodeError("callback_field_invalid", "metrics 字段集不匹配")
    for key in ("received_at", "started_at", "finished_at"):
        if parse_timestamp(metrics.get(key)) is None:
            raise PapNodeError("callback_field_invalid", f"metrics.{key} 不是 ISO-8601 UTC 整秒")
    for key in ("queue_ms", "execution_ms", "total_ms"):
        value = metrics.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise PapNodeError("callback_field_invalid", f"metrics.{key} 必须是非负整数")
    signature = raw.get("signature")
    if not isinstance(signature, str) or not pap_crypto.verify_message(
        pinned_key, signature, callback_signing_body(raw).encode("utf-8")
    ):
        raise PapNodeError("callback_signature_invalid", "回调签名验证失败", status_code=403)
    return dict(raw)


# ----------------------------------------------------------------- transport
Transport = Callable[
    [str, str, Dict[str, str], Optional[bytes], float],
    Awaitable[Tuple[int, bytes]],
]


async def httpx_transport(
    method: str,
    url: str,
    headers: Dict[str, str],
    body: Optional[bytes],
    timeout: float,
) -> Tuple[int, bytes]:
    import httpx

    async with httpx.AsyncClient(timeout=timeout, trust_env=False, follow_redirects=False) as client:
        response = await client.request(method, url, headers=headers, content=body)
        if 300 <= response.status_code < 400:
            raise PapNodeError("redirect_blocked", "节点返回重定向，拒绝跟随", status_code=502)
        data = response.content
        if len(data) > MAX_RESPONSE_BYTES:
            raise PapNodeError("response_too_large", "节点响应超过 2 MiB", status_code=502)
        return int(response.status_code), data


class PapNodeClient:
    """派发任务到 Mac Node；``transport`` 让自检完全不建 socket。"""

    def __init__(
        self,
        *,
        base_url: str,
        token: str,
        sender: str,
        seed_b64url: str,
        pinned_key: str = "",
        allow_private: bool = False,
        transport: Optional[Transport] = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self.base_url = validate_node_url(base_url, allow_private=allow_private, pinned_key=pinned_key) if base_url else ""
        self.token = str(token or "")
        self.sender = str(sender or "")
        self.seed = str(seed_b64url or "")
        self.public_key = pap_crypto.public_key_b64_from_seed(self.seed)
        self.pinned_key = str(pinned_key or "")
        self.transport: Transport = transport or httpx_transport
        self.timeout = float(timeout)

    @classmethod
    def from_settings(cls, settings: Any, **overrides: Any) -> "PapNodeClient":
        return cls(
            base_url=settings.eco_node_url,
            token=settings.eco_node_token,
            sender=settings.eco_agent_id,
            seed_b64url=settings.ensure_eco_secret(),
            pinned_key=settings.eco_node_pubkey,
            allow_private=settings.eco_node_allow_private,
            **overrides,
        )

    def configured(self) -> bool:
        return bool(self.base_url and self.token)

    def _headers(self) -> Dict[str, str]:
        if not self.token:
            raise PapNodeError("token_missing", "未配置 ECO_NODE_TOKEN", status_code=503)
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            TOKEN_HEADER: self.token,
        }

    async def _json(self, method: str, path: str, payload: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        if not self.base_url:
            raise PapNodeError("not_configured", "未配置 ECO_NODE_URL", status_code=503)
        body = None if payload is None else json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        status, raw = await self.transport(method, self.base_url + path, self._headers(), body, self.timeout)
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise PapNodeError("bad_response", f"节点返回非 JSON（HTTP {status}）", status_code=502) from None
        if not isinstance(parsed, dict):
            raise PapNodeError("bad_response", "节点返回的不是 JSON 对象", status_code=502)
        if status < 200 or status >= 300:
            raise PapNodeError(
                str(parsed.get("error") or "http_%d" % status),
                str(parsed.get("detail") or parsed.get("message") or ""),
                status_code=status,
            )
        return parsed

    async def capabilities(self) -> Dict[str, Any]:
        return await self._json("GET", CAPABILITIES_PATH)

    async def status(self) -> Dict[str, Any]:
        return await self._json("GET", STATUS_PATH)

    async def dispatch_task(
        self,
        *,
        capability: str,
        payload: Mapping[str, Any],
        target_node: str = "",
        callback_url: Optional[str] = None,
        task_id: Optional[str] = None,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        envelope = build_task_envelope(
            sender=self.sender,
            seed_b64url=self.seed,
            capability=capability,
            payload=payload,
            target_node=target_node,
            callback_url=callback_url,
            task_id=task_id,
            now=now,
        )
        receipt = await self._json("POST", TASK_PATH, envelope)
        if receipt.get("pap_version") != NODE_PAP_VERSION:
            raise PapNodeError("bad_receipt", "回执 pap_version 不匹配", status_code=502)
        if str(receipt.get("task_id") or "") != envelope["task_id"]:
            raise PapNodeError("bad_receipt", "回执 task_id 不匹配", status_code=502)
        if receipt.get("status") not in ("succeeded", "failed"):
            raise PapNodeError("bad_receipt", "回执 status 不合法", status_code=502)
        return receipt

    async def register(self, registry_url: str) -> Dict[str, Any]:
        return await self._json("POST", REGISTRATION_PATH, {"registry_url": registry_url})


__all__ = (
    "CALLBACK_FIELDS",
    "MAX_PAYLOAD_BYTES",
    "NODE_CAPABILITIES",
    "NODE_PAP_VERSION",
    "PapNodeClient",
    "PapNodeError",
    "RESULT_FIELD_WHITELIST",
    "build_task_envelope",
    "callback_signing_body",
    "canonical_payload",
    "iso_timestamp",
    "parse_timestamp",
    "payload_digest",
    "task_signing_body",
    "validate_callback",
    "validate_callback_url",
    "validate_node_url",
    "verify_task_signature",
)
