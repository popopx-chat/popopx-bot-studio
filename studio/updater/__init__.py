"""签名在线更新：release-manifest 验签、双目录布局、排空与回滚。"""

from .manifest import (
    POLICIES,
    RELEASE_PRODUCT,
    RELEASE_SCHEMA,
    ReleaseManifest,
    manifest_summary,
    parse_release_manifest,
    policy_allows,
    trusted_public_keys,
)
from .updater import SignedUpdater

__all__ = [
    "POLICIES",
    "RELEASE_PRODUCT",
    "RELEASE_SCHEMA",
    "ReleaseManifest",
    "SignedUpdater",
    "manifest_summary",
    "parse_release_manifest",
    "policy_allows",
    "trusted_public_keys",
]
