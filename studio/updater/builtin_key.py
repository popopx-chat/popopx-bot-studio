"""内置更新公钥。

发行流水线调用 ``build-release.sh --builtin-pubkey`` 时会把这里改写为实际的
Ed25519 公钥；源码树保持空元组，开发环境用 ``POPOPX_STUDIO_UPDATE_PUBKEY``
覆盖。只放公钥，绝不放入私钥或任何密钥材料。
"""

BUILTIN_UPDATE_PUBKEYS = ()
