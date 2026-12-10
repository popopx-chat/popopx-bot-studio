"""Service Suite PAP v1 hub 客户端与入站校验。

绑定规范：``popopx-service-suite/docs/PAP-PROTOCOL-V1.md``（分支
``feat/pap-scheduler``）。九键信封、canonical JSON、签名前缀
``b"popopx.pap.v1\\n"``、``/api/v1/pap/{register,dispatch,tasks,callback}``、
``X-Admin-Token``。hub 不做发现、也不做加密：payload 在 hub 是明文，
因此调用方只放引用与短状态，不放密钥或正文。

本模块不建 socket：HTTP 走注入的 ``transport`` seam，自检用假 transport。
真实 transport 不跟随重定向，并把 3xx 当作失败。
"""

from __future__ import annotations

import hashlib
import json
import secrets
import time
from typing import Any, Awaitable, Callable, Dict, Mapping, Optional, Tuple
from urllib.parse import urlsplit

from . import pap_crypto

PAP_VERSION = "1.0"
CALLBACK_CAPABILITY = "pap.callback"
INBOUND_CAPABILITY = "bot-studio.status.read"
INBOUND_PATH = "/api/pap/v1/bot/tasks"
SUITE_PRODUCTS = ("bot-studio", "service-suite", "mac-node", "client")
ENVELOPE_FIELDS = (
    "pap_version",
    "task_id",
    "source_product",
    "target_capability",
    "payload",
    "issued_at",
    "expires_at",
    "nonce",
    "signature",
)
MAX_PAYLOAD_BYTES = 64 * 1024
MAX_ENVELOPE_LIFETIME_MS = 15 * 60 * 1000
MAX_CLOCK_SKEW_MS = 5 * 60 * 1000
MAX_PAYLOAD_DEPTH = 12
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
DEFAULT_TIMEOUT = 8.0

#: 规范 §4.1 的公开测试向量：任何实现都必须在这些字节上一致。
TEST_VECTOR_SEED = "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8"
TEST_VECTOR_PUBLIC_KEY = "A6EHv_POEL4dcN0Y50vAmWfk1jCbpQ1fHdyGZBJVMbg"
TEST_VECTOR_FIELDS: Dict[str, Any] = {
    "pap_version": "1.0",
    "task_id": "pap_vector_0001",
    "source_product": "bot-studio",
    "target_capability": "mac-node.llm.inference",
    "payload": {"max_tokens": 64, "model": "popopx-small", "prompt": "hello"},
    "issued_at": 1793000000000,
    "expires_at": 1793000300000,
    "nonce": "vector_nonce_00000001",
}
TEST_VECTOR_SIGNATURE = (
    "oaCvcRH_qEcvBVaXUDZzs1QyjPReHa5eNRC_ke16p4cE8xBZHsektCGfCQ87YasUGmqr_rFNRbR8-4wcNtmLCA"
)
TEST_VECTOR_PREIMAGE_SHA256 = (
    "3a02c0c3f2c19b89ff2ed820ba244631808b7e36441a8ed19d690a92ad39033c"
)


class PapSuiteError(RuntimeError):
    """一次 PAP hub 调用/校验的拒绝；``code`` 与规范 §9 同名。"""

    def __init__(self, code: str, detail: str = "", status_code: int = 400) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


# ----------------------------------------------------------------- canonical
def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def signing_preimage(envelope: Mapping[str, Any]) -> bytes:
    unsigned = {str(key): value for key, value in envelope.items() if key != "signature"}
    return b"popopx.pap.v1\n" + canonical_json(unsigned)


def envelope_sha256(envelope: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_json(dict(envelope))).hexdigest()


def request_sha256(envelope: Mapping[str, Any]) -> str:
    core = {
        "source_product": envelope.get("source_product"),
        "target_capability": envelope.get("target_capability"),
        "payload": envelope.get("payload"),
    }
    return hashlib.sha256(canonical_json(core)).hexdigest()


def sign_envelope(fields: Mapping[str, Any], seed_b64url: str) -> Dict[str, Any]:
    if "signature" in fields:
        raise PapSuiteError("envelope_signature_present", "签名输入不得已带 signature")
    signed = dict(fields)
    signed["signature"] = pap_crypto.sign_message(seed_b64url, signing_preimage(fields))
    return signed


def verify_signature(envelope: Mapping[str, Any], public_key_b64url: str) -> bool:
    signature = envelope.get("signature")
    if not isinstance(signature, str):
        return False
    return pap_crypto.verify_message(public_key_b64url, signature, signing_preimage(envelope))


# ----------------------------------------------------------------- validation
def _refuse_json_value(value: Any, path: str, depth: int) -> None:
    if depth > MAX_PAYLOAD_DEPTH:
        raise PapSuiteError("payload_too_deep", f"payload 嵌套超过 {MAX_PAYLOAD_DEPTH} 层：{path}")
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        raise PapSuiteError("payload_float_refused", f"payload 不允许浮点数：{path}")
    if isinstance(value, list):
        for index, item in enumerate(value):
            _refuse_json_value(item, f"{path}[{index}]", depth + 1)
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                raise PapSuiteError("payload_key_invalid", f"payload 对象键必须是字符串：{path}")
            _refuse_json_value(item, f"{path}.{key}", depth + 1)
        return
    raise PapSuiteError("payload_value_invalid", f"{path} 不是 JSON 值")


def _int_field(raw: Mapping[str, Any], name: str) -> int:
    value = raw.get(name)
    if isinstance(value, bool) or not isinstance(value, int):
        raise PapSuiteError("envelope_field_invalid", f"{name} 必须是整数")
    return int(value)


def _regex_error(pattern: str, value: Any, code: str, name: str) -> None:
    import re

    if not isinstance(value, str) or not re.match(pattern, value):
        raise PapSuiteError(code, f"{name} 必须匹配 {pattern}")


def validate_envelope(raw: Any, *, now_ms_value: Optional[int] = None) -> Dict[str, Any]:
    """规范 §3–§5 的逐条校验；返回未修改的 dict。"""
    if not isinstance(raw, Mapping):
        raise PapSuiteError("envelope_not_object", "PAP 信封必须是 JSON 对象")
    keys = set(raw)
    expected = set(ENVELOPE_FIELDS)
    missing = sorted(expected - keys)
    if missing:
        raise PapSuiteError("envelope_field_missing", "缺少字段：%s" % ", ".join(missing))
    unknown = sorted(keys - expected)
    if unknown:
        raise PapSuiteError("envelope_field_unknown", "未知字段：%s" % ", ".join(unknown))
    if raw.get("pap_version") != PAP_VERSION:
        raise PapSuiteError("pap_version_unsupported", f"只接受 PAP {PAP_VERSION}")
    _regex_error(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$", raw.get("task_id"), "task_id_invalid", "task_id")
    if raw.get("source_product") not in SUITE_PRODUCTS:
        raise PapSuiteError("source_product_unknown", "source_product 必须是 §2 的闭集")
    _regex_error(
        r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){1,7}$",
        raw.get("target_capability"),
        "target_capability_invalid",
        "target_capability",
    )
    payload = raw.get("payload")
    if not isinstance(payload, Mapping):
        raise PapSuiteError("payload_not_object", "payload 必须是 JSON 对象")
    _refuse_json_value(payload, "payload", 1)
    if len(canonical_json(payload)) > MAX_PAYLOAD_BYTES:
        raise PapSuiteError("payload_too_large", f"canonical payload 超过 {MAX_PAYLOAD_BYTES} 字节")
    issued_at = _int_field(raw, "issued_at")
    expires_at = _int_field(raw, "expires_at")
    if expires_at <= issued_at or expires_at - issued_at > MAX_ENVELOPE_LIFETIME_MS:
        raise PapSuiteError("envelope_lifetime_invalid", "信封有效期必须在 (0, 15min] 内")
    now = int(time.time() * 1000) if now_ms_value is None else int(now_ms_value)
    if issued_at > now + MAX_CLOCK_SKEW_MS:
        raise PapSuiteError("envelope_issued_in_future", "issued_at 超出允许的 5 分钟时钟偏差")
    if now >= expires_at:
        raise PapSuiteError("envelope_expired", f"信封已于 {expires_at} 过期", status_code=409)
    _regex_error(r"^[A-Za-z0-9_-]{16,64}$", raw.get("nonce"), "nonce_invalid", "nonce")
    signature = raw.get("signature")
    if pap_crypto.b64url_decode(signature) is None or len(pap_crypto.b64url_decode(signature) or b"") != 64:
        raise PapSuiteError("signature_invalid", "signature 必须是 64 字节 base64url")
    return dict(raw)


def normalize_callback_payload(payload: Any) -> Dict[str, Any]:
    """规范 §8 的 callback payload：只允许 status/result/error。"""
    if not isinstance(payload, Mapping):
        raise PapSuiteError("callback_payload_invalid", "callback payload 必须是 JSON 对象")
    unknown = sorted(set(payload) - {"status", "result", "error"})
    if unknown:
        raise PapSuiteError("callback_payload_invalid", "未知 callback 字段：%s" % ", ".join(unknown))
    status = payload.get("status")
    if status not in ("succeeded", "failed"):
        raise PapSuiteError("callback_status_invalid", "status 必须是 succeeded 或 failed")
    normalized: Dict[str, Any] = {"status": status}
    if "result" in payload:
        result = payload.get("result")
        if not isinstance(result, Mapping):
            raise PapSuiteError("callback_payload_invalid", "result 必须是 JSON 对象")
        _refuse_json_value(result, "result", 1)
        normalized["result"] = dict(result)
    if "error" in payload:
        error = payload.get("error")
        if not isinstance(error, Mapping):
            raise PapSuiteError("callback_payload_invalid", "error 必须是 JSON 对象")
        if sorted(set(error) - {"code", "detail"}):
            raise PapSuiteError("callback_payload_invalid", "error 只允许 code/detail")
        code = error.get("code")
        detail = error.get("detail", "")
        if not isinstance(code, str) or not 1 <= len(code) <= 64:
            raise PapSuiteError("callback_payload_invalid", "error.code 必须是 1–64 字符")
        if not isinstance(detail, str) or len(detail) > 1024:
            raise PapSuiteError("callback_payload_invalid", "error.detail 最多 1024 字符")
        _refuse_json_value(error, "error", 1)
        normalized["error"] = {"code": code, "detail": detail}
    if status == "failed" and "error" not in normalized:
        raise PapSuiteError("callback_payload_invalid", "failed 回调必须带 error")
    return normalized


def build_envelope(
    *,
    source_product: str,
    target_capability: str,
    payload: Mapping[str, Any],
    seed_b64url: str,
    task_id: Optional[str] = None,
    ttl_ms: int = 60_000,
    now_ms_value: Optional[int] = None,
    nonce: Optional[str] = None,
) -> Dict[str, Any]:
    now = int(time.time() * 1000) if now_ms_value is None else int(now_ms_value)
    ttl = max(1, min(int(ttl_ms), MAX_ENVELOPE_LIFETIME_MS))
    unsigned = {
        "pap_version": PAP_VERSION,
        "task_id": task_id or ("pap-" + secrets.token_hex(12)),
        "source_product": source_product,
        "target_capability": target_capability,
        "payload": dict(payload),
        "issued_at": now,
        "expires_at": now + ttl,
        "nonce": nonce or secrets.token_urlsafe(24),
    }
    # 自证：构造的信封必须先通过同一套校验，避免把坏形状发上线。
    validate_envelope({**unsigned, "signature": pap_crypto.b64url_encode(b"\0" * 64)}, now_ms_value=now)
    return sign_envelope(unsigned, seed_b64url)


# ----------------------------------------------------------------- URL policy
def _private_ip_literal(host: str) -> bool:
    import ipaddress

    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.is_private and not address.is_link_local


def validate_suite_url(
    url: str, *, allow_loopback: bool = True, allow_private_http: bool = False
) -> str:
    """hub 地址：远端必须 https/443，回环允许 http；拒绝 userinfo/fragment。

    ``allow_private_http`` 只给 :func:`validate_callback_base` 用：本端回调基址
    允许私网明文，hub 基址不允许。
    """
    value = str(url or "").strip()
    if not value:
        raise PapSuiteError("bad_url", "hub 地址为空")
    if any(char.isspace() or ord(char) < 33 or ord(char) == 127 for char in value):
        raise PapSuiteError("bad_url", "hub 地址含空白或控制字符")
    parts = urlsplit(value)
    scheme = (parts.scheme or "").lower()
    if scheme not in {"http", "https"}:
        raise PapSuiteError("bad_scheme", "hub 地址只接受 http/https")
    if parts.username or parts.password:
        raise PapSuiteError("bad_url", "hub 地址不允许 userinfo")
    if parts.fragment:
        raise PapSuiteError("bad_url", "hub 地址不允许 fragment")
    host = (parts.hostname or "").strip()
    if not host:
        raise PapSuiteError("bad_url", "hub 地址缺少主机")
    loopback = host.lower() in {"127.0.0.1", "localhost", "::1"} or host.startswith("127.")
    if scheme == "http" and not (loopback and allow_loopback):
        if not (allow_private_http and _private_ip_literal(host)):
            raise PapSuiteError("bad_scheme", "hub 明文 http 只允许回环地址")
    if scheme == "https" and not loopback:
        try:
            port = parts.port
        except ValueError:
            raise PapSuiteError("bad_port", "hub 端口不合法") from None
        if port not in (None, 443):
            raise PapSuiteError("bad_port", "远端 hub 只允许 443 端口")
    return value.rstrip("/")


def validate_callback_base(url: str) -> str:
    """本机对外回调基地址：https 或回环/私有网段 http。"""
    parts = urlsplit(str(url or "").strip())
    if (parts.scheme or "").lower() == "http":
        host = (parts.hostname or "").strip().lower()
        if host not in {"127.0.0.1", "localhost", "::1"} and not _private_ip_literal(host):
            raise PapSuiteError("bad_url", "明文 http 回调只允许回环或私有网段 IP")
    return validate_suite_url(url, allow_private_http=True)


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
    """真实 transport：不跟随重定向，响应有界。"""
    import httpx

    async with httpx.AsyncClient(timeout=timeout, trust_env=False, follow_redirects=False) as client:
        response = await client.request(method, url, headers=headers, content=body)
        if 300 <= response.status_code < 400:
            raise PapSuiteError("redirect_blocked", "hub 返回重定向，拒绝跟随", status_code=502)
        data = response.content
        if len(data) > MAX_RESPONSE_BYTES:
            raise PapSuiteError("response_too_large", "hub 响应超过 2 MiB", status_code=502)
        return int(response.status_code), data


class PapSuiteClient:
    """hub 的注册/派发/轮询/回调客户端。``transport`` 让自检完全不建 socket。"""

    def __init__(
        self,
        *,
        base_url: str,
        admin_token: str,
        agent_id: str,
        seed_b64url: str,
        callback_base_url: str,
        trusted_sources: Optional[Mapping[str, str]] = None,
        product: str = "bot-studio",
        transport: Optional[Transport] = None,
        clock_ms: Optional[Callable[[], int]] = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self.base_url = validate_suite_url(base_url)
        self.admin_token = str(admin_token or "")
        self.agent_id = str(agent_id or "")
        self.seed = str(seed_b64url or "")
        self.public_key = pap_crypto.public_key_b64_from_seed(self.seed)
        self.callback_base_url = validate_callback_base(callback_base_url) if callback_base_url else ""
        self.trusted_sources = {str(k): str(v) for k, v in dict(trusted_sources or {}).items()}
        self.product = str(product)
        self.transport: Transport = transport or httpx_transport
        self._clock_ms = clock_ms or (lambda: int(time.time() * 1000))
        self.timeout = float(timeout)

    @classmethod
    def from_settings(cls, settings: Any, **overrides: Any) -> "PapSuiteClient":
        seed = settings.ensure_eco_secret()
        return cls(
            base_url=settings.eco_suite_url,
            admin_token=settings.eco_suite_token,
            agent_id=settings.eco_agent_id,
            seed_b64url=seed,
            callback_base_url=settings.eco_callback_base_url,
            trusted_sources=settings.eco_trusted_sources,
            **overrides,
        )

    def configured(self) -> bool:
        return bool(self.base_url and self.admin_token)

    def _headers(self, *, admin: bool) -> Dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if admin:
            if not self.admin_token:
                raise PapSuiteError("admin_token_missing", "未配置 ECO_SUITE_TOKEN", status_code=503)
            headers["X-Admin-Token"] = self.admin_token
        return headers

    async def _json(
        self,
        method: str,
        path: str,
        payload: Optional[Mapping[str, Any]] = None,
        *,
        admin: bool = True,
    ) -> Dict[str, Any]:
        if not self.base_url:
            raise PapSuiteError("not_configured", "未配置 ECO_SUITE_URL", status_code=503)
        url = self.base_url + path
        body = None if payload is None else canonical_json(payload)
        status, raw = await self.transport(method, url, self._headers(admin=admin), body, self.timeout)
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise PapSuiteError("bad_response", f"hub 返回非 JSON（HTTP {status}）", status_code=502) from None
        if not isinstance(parsed, dict):
            raise PapSuiteError("bad_response", "hub 返回的不是 JSON 对象", status_code=502)
        if status < 200 or status >= 300 or parsed.get("ok") is False:
            code = str(parsed.get("error") or "http_%d" % status)
            detail = str(parsed.get("detail") or "")
            raise PapSuiteError(code, detail, status_code=status)
        return parsed

    # ------------------------------------------------------------- hub calls
    async def register(self) -> Dict[str, Any]:
        reason = ""
        if not self.callback_base_url:
            reason = "未配置 ECO_CALLBACK_BASE_URL"
        elif not self.admin_token:
            reason = "未配置 ECO_SUITE_TOKEN"
        elif not self.agent_id:
            reason = "ECO_AGENT_ID 为空"
        if reason:
            raise PapSuiteError("not_configured", reason, status_code=503)
        body = {
            "agent_id": self.agent_id,
            "product": self.product,
            "public_key": self.public_key,
            "capabilities": [INBOUND_CAPABILITY],
            "endpoint": self.callback_base_url + INBOUND_PATH,
        }
        return await self._json("POST", "/api/v1/pap/register", body)

    async def dispatch(
        self,
        capability: str,
        payload: Mapping[str, Any],
        *,
        task_id: Optional[str] = None,
        ttl_ms: int = 60_000,
    ) -> Dict[str, Any]:
        envelope = build_envelope(
            source_product=self.product,
            target_capability=capability,
            payload=payload,
            seed_b64url=self.seed,
            task_id=task_id,
            ttl_ms=ttl_ms,
            now_ms_value=self._clock_ms(),
        )
        return await self._json("POST", "/api/v1/pap/dispatch", envelope)

    async def task(self, task_id: str) -> Dict[str, Any]:
        if not str(task_id or "").strip():
            raise PapSuiteError("task_id_invalid", "task_id 为空")
        return await self._json("GET", "/api/v1/pap/tasks/" + str(task_id))

    async def send_callback(self, task_id: str, payload: Mapping[str, Any]) -> Dict[str, Any]:
        normalized = normalize_callback_payload(payload)
        envelope = build_envelope(
            source_product=self.product,
            target_capability=CALLBACK_CAPABILITY,
            payload=normalized,
            seed_b64url=self.seed,
            task_id=str(task_id),
            ttl_ms=300_000,
            now_ms_value=self._clock_ms(),
        )
        return await self._json("POST", "/api/v1/pap/callback", envelope)

    # --------------------------------------------------------- inbound check
    def validate_inbound(self, raw: Any, *, now_ms_value: Optional[int] = None) -> Dict[str, Any]:
        """hub 投来的任务信封：形状、可信来源、签名、能力、空 payload。"""
        now = self._clock_ms() if now_ms_value is None else int(now_ms_value)
        envelope = validate_envelope(raw, now_ms_value=now)
        if envelope["target_capability"] != INBOUND_CAPABILITY:
            raise PapSuiteError(
                "target_capability_invalid",
                f"本端只接受 {INBOUND_CAPABILITY}，收到 {envelope['target_capability']}",
            )
        source = str(envelope["source_product"])
        trusted_key = self.trusted_sources.get(source, "")
        if not trusted_key:
            raise PapSuiteError("source_not_trusted", f"{source} 不在 ECO_TRUSTED_SOURCES", status_code=401)
        if not verify_signature(envelope, trusted_key):
            raise PapSuiteError("signature_invalid", f"{source} 的签名不匹配钉扎公钥", status_code=401)
        if dict(envelope["payload"] or {}) != {}:
            raise PapSuiteError("payload_not_empty", f"{INBOUND_CAPABILITY} 只接受空 payload")
        return envelope


__all__ = (
    "CALLBACK_CAPABILITY",
    "ENVELOPE_FIELDS",
    "INBOUND_CAPABILITY",
    "INBOUND_PATH",
    "MAX_PAYLOAD_BYTES",
    "PAP_VERSION",
    "PapSuiteClient",
    "PapSuiteError",
    "TEST_VECTOR_FIELDS",
    "TEST_VECTOR_PREIMAGE_SHA256",
    "TEST_VECTOR_PUBLIC_KEY",
    "TEST_VECTOR_SEED",
    "TEST_VECTOR_SIGNATURE",
    "build_envelope",
    "canonical_json",
    "envelope_sha256",
    "httpx_transport",
    "normalize_callback_payload",
    "request_sha256",
    "sign_envelope",
    "signing_preimage",
    "validate_callback_base",
    "validate_envelope",
    "validate_suite_url",
    "verify_signature",
)
