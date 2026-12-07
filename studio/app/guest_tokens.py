"""访客令牌原语：错误分类表与签名 / 验签 / 指纹。

P2-01 split: 从 ``guest_portal`` 拆出的叶子模块，只依赖标准库。``guest_portal``
把这里的每个名字重新导出（``from .guest_tokens import ...``），因此旧的
``guest_portal.token_signature`` 等导入路径保持不变；错误分类同时定义本地化的
HTTP 状态码语义。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
from typing import Any, Dict, Mapping, Tuple

TOKEN_VERSION = 1
TOKEN_MASK_CHARS = 8
TOKEN_MASK = "…"

#: ``reason`` → HTTP 状态码，路由层一行 ``status = GUEST_ERRORS[exc.reason]`` 即可。
GUEST_ERRORS: Dict[str, int] = {
    "disabled": 404,  # 门户整体关闭：与「不存在」同码，不透露该功能是否存在
    "unknown_token": 404,
    "bad_signature": 403,
    "expired": 410,
    "revoked": 410,
    "exhausted": 410,
    "replayed": 409,
    "rate_limited": 429,
    "malformed": 400,
    "unavailable": 503,
}
REASONS: Tuple[str, ...] = tuple(GUEST_ERRORS)

SIGNATURE_HEX_CHARS = 64
TOKEN_SEGMENT_SEP = "."
TOKEN_PAYLOAD_KEYS: Tuple[str, ...] = ("v", "lid", "iat", "exp", "mus", "dur")
_TOKEN_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_-]{1,512}$")
_SIGNATURE_RE = re.compile(r"^[0-9a-f]{%d}$" % SIGNATURE_HEX_CHARS)
_LINK_ID_RE = re.compile(r"^[A-Za-z0-9_-]{3,64}$")

# 时长上下限同时约束令牌负载与时段校验，随原语一起公开。
MIN_DURATION_MINUTES = 5
MAX_DURATION_MINUTES = 1440

GuestErrorReason = str


class GuestError(RuntimeError):
    """访客链路上唯一的失败类型；``reason`` 决定 HTTP 状态码与页面文案。"""

    def __init__(self, reason: GuestErrorReason, detail: str = "") -> None:
        self.reason = reason if reason in GUEST_ERRORS else "malformed"
        self.detail = str(detail or "")[:400]
        self.http_status = GUEST_ERRORS.get(self.reason, 400)
        super().__init__(f"{self.reason}: {self.detail}" if self.detail else self.reason)


# ------------------------------------------------------------------- 令牌原语


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(segment: str) -> bytes:
    """严格 base64url（无 padding）解码并要求可回编码。

    不检查规范性的话，同一份 JSON 会有多种字节写法，令牌的「指纹」就会随编码方式漂移，
    而且会让同一个链接出现两条可分别计数的字符串。
    """
    if not _TOKEN_SEGMENT_RE.match(segment):
        raise GuestError("malformed", "令牌段含非法字符")
    try:
        raw = base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))
    except Exception as exc:  # noqa: BLE001 - binascii/ValueError 一律折算成 400
        raise GuestError("malformed", f"base64 无法解码：{type(exc).__name__}") from exc
    if _b64url_encode(raw) != segment:
        raise GuestError("malformed", "base64 非规范形式")
    return raw


def _coerce_int(value: Any, name: str, *, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise GuestError("malformed", f"{name} 必须是整数，收到 {value!r}")
    number = float(value)
    if number != int(number) or not minimum <= number <= maximum:
        raise GuestError("malformed", f"{name}={value!r} 超出 {minimum}–{maximum}")
    return int(number)


def normalise_payload(payload: Any) -> Dict[str, Any]:
    """校验并规范化 ``{v,lid,iat,exp,mus,dur}``：键集必须 **恰好** 等于预期。"""
    if not isinstance(payload, Mapping):
        raise GuestError("malformed", "令牌负载必须是 JSON 对象")
    keys = {str(key) for key in payload}
    if keys != set(TOKEN_PAYLOAD_KEYS):
        missing = sorted(set(TOKEN_PAYLOAD_KEYS) - keys)
        extra = sorted(keys - set(TOKEN_PAYLOAD_KEYS))
        raise GuestError("malformed", f"令牌字段不符，缺少 {missing}，多余 {extra}")
    lid = str(payload["lid"] or "")
    if not _LINK_ID_RE.match(lid):
        raise GuestError("malformed", f"链接 id 非法：{lid!r}")
    version = _coerce_int(payload["v"], "v", minimum=0, maximum=255)
    issued = _coerce_int(payload["iat"], "iat", minimum=0, maximum=4102444800)
    expires = _coerce_int(payload["exp"], "exp", minimum=0, maximum=4102444800)
    if expires <= issued:
        raise GuestError("malformed", "exp 必须晚于 iat")
    mus = _coerce_int(payload["mus"], "mus", minimum=1, maximum=1000)
    dur = _coerce_int(payload["dur"], "dur", minimum=MIN_DURATION_MINUTES, maximum=MAX_DURATION_MINUTES)
    return {"v": version, "lid": lid, "iat": issued, "exp": expires, "mus": mus, "dur": dur}


def _canonical_body(payload: Mapping[str, Any]) -> bytes:
    ordered = {key: payload[key] for key in TOKEN_PAYLOAD_KEYS}
    return json.dumps(ordered, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False).encode(
        "utf-8"
    )


def token_signature(secret: str, segment: str) -> str:
    """``hmac-sha256(secret, base64url 段)`` 的小写十六进制。"""
    key = str(secret or "").encode("utf-8")
    if not key:
        raise GuestError("unavailable", "缺少访客签名密钥")
    return hmac.new(key, segment.encode("ascii"), hashlib.sha256).hexdigest()


def sign_token(secret: str, payload: Mapping) -> str:
    """``<base64url(compact json)>.<lowercase hex hmac-sha256>``。

    签名覆盖的是 **传输中的 base64url 段本身**，不是解码后的 JSON：这样验签方不必再规范化
    一遍序列化（任何键序/空白差异都会让合法令牌失效）。
    """
    normalised = normalise_payload(payload)
    segment = _b64url_encode(_canonical_body(normalised))
    return f"{segment}{TOKEN_SEGMENT_SEP}{token_signature(secret, segment)}"


def verify_token(secret: str, token: str) -> Dict[str, Any]:
    """验签并返回规范化负载；顺序是形状 → 签名（常数时间）→ 对象性 → 字段 → 版本。"""
    if not isinstance(token, str) or not token.strip():
        raise GuestError("malformed", "令牌为空")
    segment, _, digest = token.strip().partition(TOKEN_SEGMENT_SEP)
    if token.strip().count(TOKEN_SEGMENT_SEP) != 1:
        raise GuestError("malformed", "令牌必须是 <段>.<签名> 两段")
    if not _SIGNATURE_RE.match(digest):
        raise GuestError("malformed", f"签名必须是 {SIGNATURE_HEX_CHARS} 位小写十六进制")
    body = _b64url_decode(segment)
    try:
        decoded = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise GuestError("malformed", f"令牌 JSON 无法解析：{type(exc).__name__}") from exc
    if not hmac.compare_digest(token_signature(secret, segment), digest):
        raise GuestError("bad_signature", "HMAC 不匹配（密钥不同或字段被改）")
    if not isinstance(decoded, dict):
        raise GuestError("malformed", "令牌负载不是 JSON 对象")
    payload = normalise_payload(decoded)
    if payload["v"] != TOKEN_VERSION:
        raise GuestError("malformed", f"未知令牌版本 {payload['v']}（本版本 {TOKEN_VERSION}）")
    return payload


def token_mask(token: str, chars: int = TOKEN_MASK_CHARS) -> str:
    """对外可显示的令牌指纹：**最多** 只保留 ``TOKEN_MASK_CHARS`` 个字符。

    ``TOKEN_MASK_CHARS`` 是「对外最多露出多少」的红线，不是一个可以调大的显示参数：日志里
    多写几个字符，就等于把这条唯一凭据的前缀送进了可被翻看的文件，所以超范围的值一律收紧。
    """
    text = str(token or "")
    try:
        keep = int(chars)
    except (TypeError, ValueError):
        keep = TOKEN_MASK_CHARS
    keep = max(0, min(keep, TOKEN_MASK_CHARS))
    return (text[:keep] + TOKEN_MASK) if text else ""
