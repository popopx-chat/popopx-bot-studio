"""`release-manifest.json` 的严格解析、Ed25519 验签与更新策略判定。"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from app import pap_crypto
from app.auto_update import (
    SHA256_RE,
    UpdateError,
    compare_versions,
    parse_version,
    verify_detached,
)

RELEASE_SCHEMA = "popopx.studio.release-manifest.v1"
RELEASE_SCHEMA_VERSION = 1
RELEASE_PRODUCT = "popopx-bot-studio"
POLICIES: Tuple[str, ...] = ("manual", "security_only", "auto")
COMMIT_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")
CHANNEL_RE = re.compile(r"^[a-z][a-z0-9._-]{0,31}$")
TARBALL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*-[0-9][0-9A-Za-z.+-]*\.tar\.gz$")


@dataclass(frozen=True)
class ReleaseManifest:
    schema: str
    schema_version: int
    name: str
    version: str
    commit: str
    generated: str
    tests: str
    tarball: str
    tarball_sha256: str
    security: bool
    channel: str
    min_version: str
    raw_sha256: str


def _text(payload: Mapping[str, Any], key: str, *, limit: int = 128) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise UpdateError("release_manifest_invalid", f"release-manifest 字段 {key} 缺失或不是字符串", status_code=502)
    value = value.strip()
    if len(value) > limit or any(ord(char) < 33 or ord(char) == 127 for char in value):
        raise UpdateError("release_manifest_invalid", f"release-manifest 字段 {key} 含非法字符", status_code=502)
    return value


def parse_release_manifest(
    data: bytes,
    *,
    expected_version: Optional[str] = None,
    expected_tarball: Optional[str] = None,
    current_version: Optional[str] = None,
) -> ReleaseManifest:
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise UpdateError("release_manifest_invalid", "release-manifest 为空", status_code=502)
    try:
        payload = json.loads(bytes(data).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise UpdateError("release_manifest_invalid", "release-manifest 不是 JSON", status_code=502) from None
    if not isinstance(payload, Mapping):
        raise UpdateError("release_manifest_invalid", "release-manifest 顶层必须是对象", status_code=502)
    if payload.get("schema") != RELEASE_SCHEMA:
        raise UpdateError("release_manifest_invalid", f"schema 必须是 {RELEASE_SCHEMA}", status_code=502)
    schema_version = payload.get("schema_version")
    if isinstance(schema_version, bool) or not isinstance(schema_version, int) or schema_version != RELEASE_SCHEMA_VERSION:
        raise UpdateError("release_manifest_invalid", "schema_version 必须是 1", status_code=502)
    name = _text(payload, "name", limit=64)
    if name != RELEASE_PRODUCT:
        raise UpdateError("release_manifest_invalid", f"name 必须是 {RELEASE_PRODUCT}", status_code=502)
    version = _text(payload, "version", limit=64).lstrip("v")
    parse_version(version)
    if expected_version is not None and version != str(expected_version).lstrip("v"):
        raise UpdateError(
            "release_manifest_mismatch",
            f"manifest 版本 {version} 与 tag {expected_version} 不一致",
            status_code=502,
        )
    commit = _text(payload, "commit", limit=64)
    if not COMMIT_RE.match(commit):
        raise UpdateError("release_manifest_invalid", "commit 不是 7–64 位十六进制", status_code=502)
    generated = _text(payload, "generated", limit=64)
    tests = _text(payload, "tests", limit=64)
    tarball = _text(payload, "tarball", limit=128)
    if "/" in tarball or "\\" in tarball or tarball in {".", ".."} or not TARBALL_RE.match(tarball):
        raise UpdateError("release_manifest_invalid", f"tarball 名称非法：{tarball}", status_code=502)
    if expected_tarball is not None and tarball != str(expected_tarball):
        raise UpdateError(
            "release_manifest_mismatch",
            f"manifest tarball 为 {tarball}，期望 {expected_tarball}",
            status_code=502,
        )
    tarball_sha256 = _text(payload, "tarball_sha256", limit=64).lower()
    if not SHA256_RE.match(tarball_sha256):
        raise UpdateError("release_manifest_invalid", "tarball_sha256 不是 64 位小写十六进制", status_code=502)
    security = payload.get("security")
    if not isinstance(security, bool):
        raise UpdateError("release_manifest_invalid", "security 必须是布尔值", status_code=502)
    channel = _text(payload, "channel", limit=32)
    if not CHANNEL_RE.match(channel):
        raise UpdateError("release_manifest_invalid", f"channel 非法：{channel}", status_code=502)
    min_version_raw = payload.get("min_version", "")
    if not isinstance(min_version_raw, str):
        raise UpdateError("release_manifest_invalid", "min_version 必须是字符串", status_code=502)
    min_version = min_version_raw.strip().lstrip("v")
    if min_version:
        parse_version(min_version)
        if current_version is not None and compare_versions(str(current_version), min_version) < 0:
            raise UpdateError(
                "updater_too_old",
                f"当前 {current_version} 低于该版本要求的最低 {min_version}",
                status_code=409,
            )
    return ReleaseManifest(
        schema=RELEASE_SCHEMA,
        schema_version=RELEASE_SCHEMA_VERSION,
        name=name,
        version=version,
        commit=commit.lower(),
        generated=generated,
        tests=tests,
        tarball=tarball,
        tarball_sha256=tarball_sha256,
        security=security,
        channel=channel,
        min_version=min_version,
        raw_sha256=hashlib.sha256(bytes(data)).hexdigest(),
    )


def verify_release_manifest(public_keys: Sequence[str], data: bytes, signature_text: str) -> bool:
    return verify_detached(list(public_keys), bytes(data), str(signature_text or ""))


def trusted_public_keys(env: Optional[Mapping[str, str]] = None) -> Tuple[List[str], str]:
    """返回 (公钥列表, 来源)。环境变量优先，否则读发行归档内置公钥。"""
    values = os.environ if env is None else env
    raw = str(values.get("POPOPX_STUDIO_UPDATE_PUBKEY") or values.get("UPDATE_PUBKEY") or "").strip()
    source = "env"
    if not raw:
        from . import builtin_key

        keys = [str(key).strip() for key in getattr(builtin_key, "BUILTIN_UPDATE_PUBKEYS", ()) if str(key).strip()]
        source = "builtin"
    else:
        keys = [part.strip() for part in raw.split(",") if part.strip()]
    if not keys:
        return [], "none"
    for key in keys:
        if not pap_crypto.key_shape_ok(key):
            raise UpdateError("update_pubkey_invalid", "更新公钥不是合法的 Ed25519 32 字节 base64url", status_code=503)
    deduped: List[str] = []
    for key in keys:
        if key not in deduped:
            deduped.append(key)
    return deduped, source


def key_fingerprints(public_keys: Sequence[str]) -> List[str]:
    return [pap_crypto.fingerprint(str(key)) for key in public_keys if pap_crypto.key_shape_ok(str(key))]


def policy_allows(policy: str, current_version: str, manifest: ReleaseManifest) -> Dict[str, Any]:
    value = str(policy or "manual").strip().lower()
    if value not in POLICIES:
        raise UpdateError("update_policy_invalid", f"未知更新策略：{policy!r}", status_code=503)
    result: Dict[str, Any] = {
        "policy": value,
        "current": str(current_version),
        "latest": manifest.version,
        "security": manifest.security,
        "allowed": False,
    }
    if compare_versions(manifest.version, current_version) <= 0:
        result["reason"] = "up_to_date"
        return result
    if value == "manual":
        result["reason"] = "manual"
        return result
    if value == "security_only":
        result["allowed"] = bool(manifest.security)
        result["reason"] = "security_release" if manifest.security else "not_security_release"
        return result
    result["allowed"] = True
    result["reason"] = "auto"
    return result


def manifest_summary(manifest: ReleaseManifest) -> Dict[str, Any]:
    return {
        "schema": manifest.schema,
        "schema_version": manifest.schema_version,
        "name": manifest.name,
        "version": manifest.version,
        "commit": manifest.commit,
        "generated": manifest.generated,
        "tests": manifest.tests,
        "tarball": manifest.tarball,
        "tarball_sha256": manifest.tarball_sha256,
        "security": manifest.security,
        "channel": manifest.channel,
        "min_version": manifest.min_version,
        "sha256": manifest.raw_sha256,
    }
