"""应用层字段加密：AES-256-GCM，密钥由数据目录里的主密钥派生。

密文封套是 ``enc:v1:<nonce>:<ciphertext>``（两段都是无填充 base64url）。同一主密钥下
每条记录用独立随机 nonce，AAD 绑定字段用途（``popopx.field.v1|<purpose>``）——把
``bots.webhook_secret`` 的密文挪到 ``model_providers.api_key`` 会直接校验失败，而不是
悄悄解出另一个字段的值。

没有封套前缀的值按历史明文原样读回，下一次写入时自动升级为密文；因此旧账本、旧
``im_bridge.json`` 不需要停机重写，也不会因为迁移中断而读不出配置。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
from typing import Any, Dict, Iterable, Optional

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

ENVELOPE_PREFIX = "enc:v1:"
MASK_PREFIX = "****"

_HKDF_SALT = b"popopx.field.v1"
_HKDF_INFO = b"aes-256-gcm"
_LOOKUP_INFO = b"lookup-hmac-sha256"
_AAD_PREFIX = "popopx.field.v1|"
_NONCE_BYTES = 12
_KEY_BYTES = 32

_SECRET_KEY_RE = re.compile(r"(?:^|[._-])(api_?key|token|secret|password|passwd|pwd)$", re.IGNORECASE)
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-+/=]{8,}")
_SK_TOKEN_RE = re.compile(r"\bsk-[A-Za-z0-9_\-]{8,}")
_LONG_HEX_RE = re.compile(r"\b[0-9a-fA-F]{40,}\b")


class FieldCryptoError(RuntimeError):
    """密文损坏、密钥不匹配或主密钥缺失；调用方必须按失败处理，不可回退明文。"""


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def is_encrypted(value: Any) -> bool:
    """只认完整封套，避免把恰好以 ``enc:v1:`` 开头的普通文本误判成密文。"""
    if not isinstance(value, str) or not value.startswith(ENVELOPE_PREFIX):
        return False
    parts = value[len(ENVELOPE_PREFIX):].split(":")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return False
    try:
        return len(_b64decode(parts[0])) == _NONCE_BYTES and len(_b64decode(parts[1])) > 16
    except (ValueError, TypeError):
        return False


def mask_secret(value: Any, *, keep: int = 4) -> str:
    """管理接口统一掩码：``****`` + 末 4 位；密文/短值连末 4 位也不给。"""
    if is_encrypted(value):
        return MASK_PREFIX
    raw = str(value if value is not None else "")
    if not raw:
        return ""
    if len(raw) <= keep:
        return MASK_PREFIX
    return MASK_PREFIX + raw[-keep:]


def redact_text(text: Any, *extra_secrets: Any) -> str:
    """按形状与已知值双重脱敏：Bearer 头、``sk-…``、超长十六进制与调用方给的原文。"""
    body = str(text if text is not None else "")
    for secret in extra_secrets:
        raw = str(secret or "")
        if raw:
            body = body.replace(raw, MASK_PREFIX)
    body = _BEARER_RE.sub("Bearer " + MASK_PREFIX, body)
    body = _SK_TOKEN_RE.sub(MASK_PREFIX, body)
    body = _LONG_HEX_RE.sub(MASK_PREFIX, body)
    return body


def is_secret_key(key: Any) -> bool:
    """字段名像不像凭据；快照/回滚据此决定哪些值必须保持掩码。"""
    return bool(_SECRET_KEY_RE.search(str(key or "")))


def _is_secret_key(key: Any) -> bool:
    return is_secret_key(key)


def redact_tree(value: Any, *, depth: int = 0) -> Any:
    """递归把秘密键的值替换成掩码；用于快照/回放这类要落库的 JSON。"""
    if depth > 12:
        return MASK_PREFIX
    if isinstance(value, dict):
        return {
            str(key): (
                MASK_PREFIX
                if _is_secret_key(key) and value.get(key) not in (None, "")
                else redact_tree(item, depth=depth + 1)
            )
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact_tree(item, depth=depth + 1) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def derive_key(material: Any) -> bytes:
    raw = material.encode("utf-8") if isinstance(material, str) else bytes(material or b"")
    if not raw:
        raise FieldCryptoError("字段加密主密钥为空")
    return HKDF(
        algorithm=hashes.SHA256(),
        length=_KEY_BYTES,
        salt=_HKDF_SALT,
        info=_HKDF_INFO,
    ).derive(raw)


def derive_lookup_key(material: Any) -> bytes:
    """等值查询指纹专用的 HMAC 密钥；与 AES 密钥分开派生，互不暴露。"""
    raw = material.encode("utf-8") if isinstance(material, str) else bytes(material or b"")
    if not raw:
        raise FieldCryptoError("字段加密主密钥为空")
    return HKDF(
        algorithm=hashes.SHA256(),
        length=_KEY_BYTES,
        salt=_HKDF_SALT,
        info=_LOOKUP_INFO,
    ).derive(raw)


class FieldCipher:
    """一把主密钥派生出全部字段密钥；``purpose`` 只参与 AAD，不参与派生。"""

    def __init__(self, master_key: Any) -> None:
        self._aead = AESGCM(derive_key(master_key))
        self._lookup_key = derive_lookup_key(master_key)

    @classmethod
    def from_settings(cls, settings: Any) -> "FieldCipher":
        return cls(settings.ensure_field_secret())

    def fingerprint(self, value: Any, *, purpose: str = "") -> str:
        """确定性、带用途绑定的 HMAC 指纹，仅供等值查询列使用（不可逆推明文）。"""
        raw = str(value if value is not None else "")
        if not raw:
            return ""
        message = str(purpose or "").encode("utf-8") + b"\x00" + raw.encode("utf-8")
        return hmac.new(self._lookup_key, message, hashlib.sha256).hexdigest()

    def encrypt(self, value: Any, *, purpose: str) -> str:
        if value in (None, ""):
            return ""
        if is_encrypted(value):
            return str(value)
        purpose = str(purpose or "").strip()
        if not purpose:
            raise FieldCryptoError("字段加密缺少用途标签")
        nonce = os.urandom(_NONCE_BYTES)
        sealed = self._aead.encrypt(
            nonce, str(value).encode("utf-8"), (_AAD_PREFIX + purpose).encode("utf-8")
        )
        return ENVELOPE_PREFIX + _b64encode(nonce) + ":" + _b64encode(sealed)

    def decrypt(self, value: Any, *, purpose: str) -> str:
        if value in (None, ""):
            return ""
        text = str(value)
        if not is_encrypted(text):
            return text
        purpose = str(purpose or "").strip()
        if not purpose:
            raise FieldCryptoError("字段解密缺少用途标签")
        try:
            nonce, sealed = text[len(ENVELOPE_PREFIX):].split(":", 1)
            plain = self._aead.decrypt(
                _b64decode(nonce),
                _b64decode(sealed),
                (_AAD_PREFIX + purpose).encode("utf-8"),
            )
        except (InvalidTag, ValueError, TypeError) as exc:
            raise FieldCryptoError(f"字段密文校验失败（{purpose}）") from exc
        try:
            return plain.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise FieldCryptoError(f"字段明文不是 UTF-8（{purpose}）") from exc

    def reencrypt(self, value: Any, *, purpose: str) -> str:
        """平文→密文；已是本用途的密文（或空值）原样返回，批量迁移幂等。"""
        if value in (None, ""):
            return ""
        text = str(value)
        if is_encrypted(text):
            self.decrypt(text, purpose=purpose)
            return text
        return self.encrypt(text, purpose=purpose)


def cipher_from_settings(settings: Any) -> Optional[FieldCipher]:
    """``settings`` 缺主密钥能力时返回 ``None``（离线夹具/裸账本兼容）。"""
    ensure = getattr(settings, "ensure_field_secret", None)
    if not callable(ensure):
        return None
    return FieldCipher(ensure())


def seal_mapping(
    cipher: Optional[FieldCipher],
    platform: str,
    values: Dict[str, Any],
    fields: Iterable[str],
) -> Dict[str, Any]:
    """IM 配置文件的写盘投影：只加密 ``fields``，其余键原样保留。"""
    sealed = dict(values)
    if cipher is None:
        return sealed
    for name in fields:
        if name in sealed:
            sealed[name] = cipher.encrypt(sealed[name], purpose=f"im_bridge.{platform}.{name}")
    return sealed


def open_mapping(
    cipher: Optional[FieldCipher],
    platform: str,
    values: Dict[str, Any],
    fields: Iterable[str],
) -> Dict[str, Any]:
    """读盘逆操作；历史明文原样通过，由下一次 ``seal_mapping`` 升级。"""
    opened = dict(values)
    if cipher is None:
        return opened
    for name in fields:
        if name in opened:
            opened[name] = cipher.decrypt(opened[name], purpose=f"im_bridge.{platform}.{name}")
    return opened


__all__ = (
    "ENVELOPE_PREFIX",
    "MASK_PREFIX",
    "FieldCipher",
    "FieldCryptoError",
    "cipher_from_settings",
    "derive_key",
    "is_encrypted",
    "is_secret_key",
    "mask_secret",
    "open_mapping",
    "redact_text",
    "redact_tree",
    "seal_mapping",
)
