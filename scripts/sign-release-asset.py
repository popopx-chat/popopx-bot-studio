#!/usr/bin/env python3
"""发行资产 Ed25519 签名工具（keygen / sign / verify）。

私钥格式：32 字节种子的 64 位十六进制文本，文件权限 0600；也可用
``POPOPX_RELEASE_SIGNING_KEY`` 以同样的十六进制文本传入（CI 用 Secrets）。
签名输出：base64url 无填充 + 换行，正好 64 原始字节。

用法：
  sign-release-asset.py keygen --out release-signing.key
  sign-release-asset.py pubkey --key release-signing.key
  POPOPX_RELEASE_SIGNING_KEY=<hex> sign-release-asset.py sign --in dist/SHA256SUMS.txt --out dist/SHA256SUMS.txt.sig
  sign-release-asset.py verify --public-key <base64url> --in ... --sig ...
"""

from __future__ import annotations

import argparse
import base64
import os
import secrets
import sys
from pathlib import Path

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
except ImportError:  # pragma: no cover
    print("缺少 cryptography：pip install cryptography", file=sys.stderr)
    raise SystemExit(2)


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def b64url_decode(text: str) -> bytes:
    value = str(text or "").strip()
    if not value or "=" in value:
        raise ValueError("不是无填充 base64url")
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def load_seed(path: str) -> bytes:
    if path:
        text = Path(path).read_text(encoding="utf-8").strip()
    else:
        text = os.environ.get("POPOPX_RELEASE_SIGNING_KEY", "").strip()
    if len(text) != 64 or any(char not in "0123456789abcdefABCDEF" for char in text):
        raise SystemExit("私钥必须是 32 字节种子的 64 位十六进制文本")
    return bytes.fromhex(text)


def public_key_of(seed: bytes) -> str:
    raw = Ed25519PrivateKey.from_private_bytes(seed).public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw
    )
    return b64url(raw)


def cmd_keygen(args: argparse.Namespace) -> int:
    target = Path(args.out)
    if target.exists():
        raise SystemExit(f"拒绝覆盖已存在的私钥：{target}")
    seed = secrets.token_bytes(32)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, seed.hex().encode("ascii") + b"\n")
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(target, 0o600)
    print(f"private_key={target} (0600)")
    print(f"public_key={public_key_of(seed)}")
    return 0


def cmd_pubkey(args: argparse.Namespace) -> int:
    print(public_key_of(load_seed(args.key)))
    return 0


def cmd_sign(args: argparse.Namespace) -> int:
    seed = load_seed(args.key)
    data = Path(args.infile).read_bytes()
    signature = Ed25519PrivateKey.from_private_bytes(seed).sign(data)
    out = Path(args.out)
    if out.exists() and not args.force:
        raise SystemExit(f"拒绝覆盖已存在的签名：{out}（--force 可覆盖）")
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.write(fd, b64url(signature).encode("ascii") + b"\n")
        os.fsync(fd)
    finally:
        os.close(fd)
    print(f"signed={out} bytes={len(data)} public_key={public_key_of(seed)}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    key_raw = b64url_decode(args.public_key)
    if len(key_raw) != 32:
        print("public-key 必须是 32 字节 base64url", file=sys.stderr)
        return 2
    signature = b64url_decode(Path(args.sig).read_text(encoding="ascii"))
    if len(signature) != 64:
        print("签名必须是 64 字节 base64url", file=sys.stderr)
        return 2
    try:
        Ed25519PublicKey.from_public_bytes(key_raw).verify(signature, Path(args.infile).read_bytes())
    except (InvalidSignature, ValueError):
        print("VERIFY FAILED", file=sys.stderr)
        return 1
    print("VERIFY OK")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sign-release-asset.py")
    sub = parser.add_subparsers(dest="command", required=True)

    keygen = sub.add_parser("keygen", help="生成新的 Ed25519 发行私钥")
    keygen.add_argument("--out", required=True, help="私钥落盘路径（拒覆盖，0600）")
    keygen.set_defaults(func=cmd_keygen)

    pubkey = sub.add_parser("pubkey", help="打印私钥对应的发行公钥（base64url）")
    pubkey.add_argument("--key", default="", help="私钥文件；省略则读 POPOPX_RELEASE_SIGNING_KEY")
    pubkey.set_defaults(func=cmd_pubkey)

    sign = sub.add_parser("sign", help="对文件生成 detached 签名")
    sign.add_argument("--key", default="", help="私钥文件；省略则读 POPOPX_RELEASE_SIGNING_KEY")
    sign.add_argument("--in", dest="infile", required=True)
    sign.add_argument("--out", required=True)
    sign.add_argument("--force", action="store_true", help="覆盖已存在的签名文件")
    sign.set_defaults(func=cmd_sign)

    verify = sub.add_parser("verify", help="验证 detached 签名")
    verify.add_argument("--public-key", required=True, help="base64url 32 字节公钥")
    verify.add_argument("--in", dest="infile", required=True)
    verify.add_argument("--sig", required=True)
    verify.set_defaults(func=cmd_verify)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
