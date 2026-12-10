"""PAP v1 的 Ed25519 与 base64url 原语，两个客户端共用。

规则来自 service-suite 的 `docs/PAP-PROTOCOL-V1.md` §4 与 mac-node 的
`MeshCrypto`：公钥 32 原始字节、签名 64 原始字节、base64url 无填充。
依赖缺失或形状不符一律抛 :class:`PapCryptoError`（fail closed）。
"""

from __future__ import annotations

import base64
import binascii
import hashlib
from typing import Optional

PAP_PUBLIC_KEY_BYTES = 32
PAP_SIGNATURE_BYTES = 64


class PapCryptoError(ValueError):
    """密钥/签名形状或算法不可用。调用方映射成协议层的拒绝码。"""


def b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def b64url_decode(text: object) -> Optional[bytes]:
    """严格的 base64url 解码：只接受无 ``=`` 的 urlsafe 字符集。"""
    value = str(text if text is not None else "")
    if not value or "=" in value:
        return None
    if any(char not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" for char in value):
        return None
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (binascii.Error, ValueError):
        return None


def _ed25519():
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PrivateKey,
            Ed25519PublicKey,
        )
    except ImportError as exc:  # pragma: no cover - 依赖是固定依赖
        raise PapCryptoError("缺少 cryptography 依赖，PAP 签名不可用") from exc
    return Ed25519PrivateKey, Ed25519PublicKey, InvalidSignature


def private_key_from_seed(seed_b64url: str):
    raw = b64url_decode(seed_b64url)
    if raw is None or len(raw) != PAP_PUBLIC_KEY_BYTES:
        raise PapCryptoError("PAP 私钥种子必须是 32 字节 base64url")
    Ed25519PrivateKey, _, _ = _ed25519()
    return Ed25519PrivateKey.from_private_bytes(raw)


def public_key_b64_from_seed(seed_b64url: str) -> str:
    from cryptography.hazmat.primitives import serialization

    private = private_key_from_seed(seed_b64url)
    raw = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return b64url_encode(raw)


def sign_message(seed_b64url: str, message: bytes) -> str:
    return b64url_encode(private_key_from_seed(seed_b64url).sign(message))


def verify_message(public_key_b64url: str, signature_b64url: str, message: bytes) -> bool:
    """任何形状/算法错误都返回 False；验签失败一律不信。"""
    key_raw = b64url_decode(public_key_b64url)
    signature_raw = b64url_decode(signature_b64url)
    if key_raw is None or len(key_raw) != PAP_PUBLIC_KEY_BYTES:
        return False
    if signature_raw is None or len(signature_raw) != PAP_SIGNATURE_BYTES:
        return False
    _, Ed25519PublicKey, InvalidSignature = _ed25519()
    try:
        Ed25519PublicKey.from_public_bytes(key_raw).verify(signature_raw, message)
        return True
    except (InvalidSignature, ValueError):
        return False


def key_shape_ok(public_key_b64url: str) -> bool:
    raw = b64url_decode(public_key_b64url)
    return raw is not None and len(raw) == PAP_PUBLIC_KEY_BYTES


def fingerprint(public_key_b64url: str) -> str:
    """``sha256:<32 hex>``：与 hub 的登记视图同一算法，从不暴露密钥本身。"""
    raw = b64url_decode(public_key_b64url)
    if raw is None:
        return ""
    return "sha256:" + hashlib.sha256(raw).hexdigest()[:32]


__all__ = (
    "PAP_PUBLIC_KEY_BYTES",
    "PAP_SIGNATURE_BYTES",
    "PapCryptoError",
    "b64url_decode",
    "b64url_encode",
    "fingerprint",
    "key_shape_ok",
    "private_key_from_seed",
    "public_key_b64_from_seed",
    "sign_message",
    "verify_message",
)
