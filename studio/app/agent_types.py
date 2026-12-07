"""Agent 编排层的公共数据类型与 A2A 身份映射（P2-01 拆分）。

``ExecutionProfile`` / ``SlotResult`` / ``Peer`` 与 ``wire_identity`` 只依赖
``orchestrator.normalize_profile`` 和 ``a2a.ID_CHARS``，不触碰运行时状态，因此
从 ``agent_runtime`` 拆出。运行时把全部名字重新导出，旧导入路径不变。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional

from .a2a import ID_CHARS as A2A_ID_CHARS
from .orchestrator import normalize_profile

PEER_REF_MAX = 160

# ------------------------------------------------------------------- 数据结构
@dataclass
class ExecutionProfile:
    """每个 Agent 的执行画像（compute / privacy / permissions）。

    存于插件配置的 ``execution`` 键，**不进** :data:`DEFAULT_CONFIG` —— 它没有可继承的
    默认值，缺省就该是"最保守的默认画像"。字段收敛与上限（``max_runtime_seconds``
    0.5–300、隔离模式枚举、留存模式枚举）统一由
    :func:`app.orchestrator.normalize_profile` 负责，这里只做形状转换，避免两套夹取。
    """

    preferred_node: str = ""
    isolation: str = "process"
    max_runtime_seconds: float = 120.0
    retention_mode: str = "user_owned"
    memory_write_approval: bool = False
    allowed_paths: List[str] = field(default_factory=list)
    allowed_commands: List[str] = field(default_factory=list)
    allowed_domains: List[str] = field(default_factory=list)
    allowed_capabilities: List[str] = field(default_factory=list)
    denied_capabilities: List[str] = field(default_factory=list)
    browser: List[str] = field(default_factory=list)

    @property
    def files(self) -> List[str]:
        """旧字段别名：``files`` 与 ``allowed_paths`` 是同一份列表。"""
        return self.allowed_paths

    @property
    def network(self) -> List[str]:
        """旧字段别名：``network`` 与 ``allowed_domains`` 是同一份列表。"""
        return self.allowed_domains

    @classmethod
    def from_mapping(cls, raw: Optional[Mapping[str, Any]]) -> "ExecutionProfile":
        norm = normalize_profile(raw)
        compute = norm["compute"]
        privacy = norm["privacy"]
        permissions = norm["permissions"]
        return cls(
            preferred_node=str(compute["preferred_node"]),
            isolation=str(compute["isolation"]),
            max_runtime_seconds=float(compute["max_runtime_seconds"]),
            retention_mode=str(privacy["retention_mode"]),
            memory_write_approval=bool(privacy["memory_write_approval"]),
            allowed_paths=list(permissions["allowed_paths"]),
            allowed_commands=list(permissions["allowed_commands"]),
            allowed_domains=list(permissions["allowed_domains"]),
            allowed_capabilities=list(permissions["allowed_capabilities"]),
            denied_capabilities=list(permissions["denied_capabilities"]),
            browser=list(permissions["browser"]),
        )

    def as_mapping(self) -> Dict[str, Any]:
        return {
            "compute": {
                "preferred_node": self.preferred_node,
                "isolation": self.isolation,
                "max_runtime_seconds": self.max_runtime_seconds,
            },
            "privacy": {
                "retention_mode": self.retention_mode,
                "memory_write_approval": self.memory_write_approval,
            },
            "permissions": {
                "files": list(self.allowed_paths),
                "browser": list(self.browser),
                "network": list(self.allowed_domains),
                "allowed_paths": list(self.allowed_paths),
                "allowed_commands": list(self.allowed_commands),
                "allowed_domains": list(self.allowed_domains),
                "allowed_capabilities": list(self.allowed_capabilities),
                "denied_capabilities": list(self.denied_capabilities),
            },
        }


@dataclass
class SlotResult:
    """一次「查空档」的完整结论：时段、来源、是否可信、被规则挡掉了多少。"""

    slots: List[Dict[str, Any]] = field(default_factory=list)
    source: str = "none"
    ok: bool = False
    reason: str = ""
    busy: int = 0
    rejected: int = 0

    def as_dict(self) -> Dict[str, Any]:
        return {
            "slots": [dict(item) for item in self.slots],
            "source": self.source,
            "ok": self.ok,
            "reason": self.reason,
            "busy": self.busy,
            "rejected": self.rejected,
        }


@dataclass
class Peer:
    """一个已配对的对端：A2A 身份、HMAC 密钥、可选的会话引用。

    配对是**显式**的：没有这一行，任何 ``::POPOPX_A2A::`` 帧都只进审计而不进状态机，
    因为对端身份必须由传输层担保，不能由帧内容自证。
    """

    identity: str
    key: str = ""
    label: str = ""
    chat: str = ""

    @property
    def wire(self) -> str:
        """这条配对在 A2A 帧与账本里实际使用的身份（见 :func:`wire_identity`）。"""
        return wire_identity(self.identity)

    def as_dict(self, *, secret: bool = False) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "identity": self.identity,
            "wire_identity": self.wire,
            "label": self.label,
            "chat": self.chat,
            "derived": not self.key,
        }
        if secret:
            data["key"] = self.key
        return data

def wire_identity(value: Any, *, limit: int = PEER_REF_MAX) -> str:
    """把任意对端标识收成 A2A 帧里能用的 opaque token。

    SMP 联系人地址带 ``@``，而 :data:`app.a2a.ID_CHARS` 只接本机 id 那套字符 —— 帧里的
    身份同时是账本主键与密钥派生的一部分，字符集不能在协议侧放宽。所以非法字符在编排层
    做一次确定性映射：合法的原样保留，其余换成 ``ppx-<sha256 前 24 位>``。真实地址仍然
    只留在本机 ``peers.json`` 里，映射后的 token 才是协商双方的共同标识。
    """
    text = str(value if value is not None else "").strip()
    if not text:
        return ""
    if len(text) <= limit and all(ch in A2A_ID_CHARS for ch in text):
        return text
    digest = hashlib.sha256(f"ppx-peer\0{text}".encode("utf-8")).hexdigest()
    return f"ppx-{digest[:24]}"
