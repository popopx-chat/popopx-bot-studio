"""``capp_t`` 能力范围词表：把委派令牌约束成显式的 ``domain:action:target_pattern``。

与 :mod:`app.capability_dispatcher` 的分工：Dispatcher 回答"这份执行画像允许什么"，
本模块回答"这张令牌/这次会话被委派了多大的范围"。两者是**交集**关系：范围只能收窄，
不能放宽——画像白名单、一次性 ``resource_gate`` 乃至插件优先级都不能把范围外的调用
复活。令牌没有携带 ``capp_t`` 时本模块完全不参与，既有部署行为不变。

语法（逗号分隔，最多 :data:`MAX_GRANTS` 条）::

    file:read:/workspace/*            # 只读工作区
    file:write:/workspace/out/*
    net:https:api.telegram.org        # 只准 https 到该主机
    net:https:*.telegram.org          # 子域通配
    im:send:telegram                  # 只通过 Telegram 外发
    command:exec:git *                # 只准 git 子命令
    calendar:read:*                   # 粗粒度动作：read / write
    plugin:event:*                    # 插件总线
    *:*:*                             # 显式全权（等于不设范围）

主机/平台/路径的匹配一律针对**规范化后的目标**（realpath、小写 host、去端口），
而不是原始字符串；没有具体目标的调用只能匹配 ``*`` 通配。范围里的模式**不写进
审计**：``admin_audit_logs`` 只收能力名与 ``domain:action``。
"""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass
from typing import Any, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit

from .resource_policy import (
    PolicyError,
    canonical_command,
    canonical_domain,
    canonical_path,
)

#: 一条 ``capp_t`` 声明的最大长度与条数；超出的声明按非法处理（fail closed）。
MAX_CAPP_T_CHARS = 2048
MAX_GRANTS = 32
MAX_PATTERN_CHARS = 200

#: 稳定原因码。Dispatcher 只把 ``scope_violation`` 写进决策与审计。
SCOPE_DENY = "scope_violation"

#: 每个域允许的动作。``*`` 表示任意动作。
DOMAIN_ACTIONS: dict[str, Tuple[str, ...]] = {
    "file": ("read", "write"),
    "net": ("http", "https", "*"),
    "im": ("read", "send", "*"),
    "command": ("exec",),
    "plugin": ("event", "hook"),
    "calendar": ("read", "write"),
    "workflow": ("run",),
    "config": ("write",),
    "memory": ("write",),
    "agent": ("dispatch",),
}

#: 能力目录 → ``(域, 动作)``。``network.request`` 的动作在匹配时按目标 URL 的 scheme 取值。
CAPABILITY_SCOPES: dict[str, Tuple[str, str]] = {
    "message.read": ("im", "read"),
    "message.reply": ("im", "send"),
    "message.forward": ("im", "send"),
    "ticket.reply": ("im", "send"),
    "plugin.event": ("plugin", "event"),
    "plugin.hook": ("plugin", "hook"),
    "calendar.read": ("calendar", "read"),
    "calendar.propose": ("calendar", "write"),
    "calendar.reschedule": ("calendar", "write"),
    "calendar.cancel": ("calendar", "write"),
    "file.write": ("file", "write"),
    "workflow.run": ("workflow", "run"),
    "config.write": ("config", "write"),
    "memory.write": ("memory", "write"),
    "file.read": ("file", "read"),
    "command.exec": ("command", "exec"),
    "network.request": ("net", ""),
    "agent.dispatch": ("agent", "dispatch"),
}

#: 目标字符串里能识别出的 IM 平台前缀（``telegram:42`` 的 ``telegram``）。
IM_PLATFORMS = ("telegram", "whatsapp", "wecom", "popopx", "simplex", "sms", "email")

_TOKEN_RE = re.compile(r"^[a-z][a-z0-9]*$")
_FILE_PATTERN_RE = re.compile(r"^/[A-Za-z0-9._~/*@%+= -]*$")
_NET_PATTERN_RE = re.compile(r"^[a-z0-9*][a-z0-9.*_-]*$")
_IM_PATTERN_RE = re.compile(r"^[a-z0-9*_.@-]+$")
_GENERIC_PATTERN_RE = re.compile(r"^[A-Za-z0-9*_.:@/-]+$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


class ScopeError(ValueError):
    """``capp_t`` 语法错误；``code`` 是稳定原因码。"""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = str(code)


@dataclass(frozen=True)
class ScopeGrant:
    domain: str
    action: str
    pattern: str

    def text(self) -> str:
        return f"{self.domain}:{self.action}:{self.pattern}"


@dataclass(frozen=True)
class ScopeDecision:
    allowed: bool
    reason: str
    domain: str = ""
    action: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "reason": self.reason,
            "domain": self.domain,
            "action": self.action,
        }


def _clean_expression(raw: Any) -> str:
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw.strip()
    if isinstance(raw, (list, tuple)):
        return ",".join(str(item).strip() for item in raw if str(item).strip())
    raise ScopeError("bad_type", "capp_t 必须是字符串或字符串列表")


def _validate_pattern(domain: str, pattern: str) -> str:
    if not pattern:
        raise ScopeError("bad_pattern", "目标模式为空")
    if len(pattern) > MAX_PATTERN_CHARS:
        raise ScopeError("bad_pattern", f"目标模式超过 {MAX_PATTERN_CHARS} 字符")
    if "," in pattern or _CONTROL_RE.search(pattern):
        raise ScopeError("bad_pattern", "目标模式含分隔符或控制字符")
    if domain == "file":
        if not pattern.startswith("/"):
            raise ScopeError("bad_pattern", "文件模式必须是绝对路径")
        segments = pattern.split("/")
        if any(segment == ".." for segment in segments):
            raise ScopeError("bad_pattern", "文件模式不允许 ..")
        if not _FILE_PATTERN_RE.match(pattern):
            raise ScopeError("bad_pattern", f"非法文件模式 {pattern!r}")
        return pattern
    if domain == "net":
        if not pattern.startswith("*") and not re.match(r"^[a-z0-9]", pattern):
            raise ScopeError("bad_pattern", "主机模式必须以字母、数字或 * 开头")
        if not _NET_PATTERN_RE.match(pattern):
            raise ScopeError("bad_pattern", f"非法主机模式 {pattern!r}")
        return pattern
    if domain == "im":
        if not _IM_PATTERN_RE.match(pattern):
            raise ScopeError("bad_pattern", f"非法 IM 平台模式 {pattern!r}")
        return pattern
    if domain == "command":
        if any(char in pattern for char in ";&|<>`$\n\r\x00"):
            raise ScopeError("bad_pattern", "命令模式不允许 shell 元字符")
        return pattern
    if not _GENERIC_PATTERN_RE.match(pattern):
        raise ScopeError("bad_pattern", f"非法目标模式 {pattern!r}")
    return pattern


def _parse_grant(text: str) -> ScopeGrant:
    if not text:
        raise ScopeError("empty_grant", "空的范围声明")
    domain, sep, rest = text.partition(":")
    if not sep:
        raise ScopeError("bad_shape", "范围必须是 domain:action:pattern")
    action, sep, pattern = rest.partition(":")
    if not sep:
        raise ScopeError("bad_shape", "范围必须是 domain:action:pattern")
    domain, action = domain.strip().lower(), action.strip().lower()
    pattern = pattern.strip()
    if domain != "*" and not _TOKEN_RE.match(domain):
        raise ScopeError("bad_domain", f"非法域 {domain!r}")
    if action != "*" and not _TOKEN_RE.match(action):
        raise ScopeError("bad_action", f"非法动作 {action!r}")
    if domain not in DOMAIN_ACTIONS and domain != "*":
        raise ScopeError("unknown_domain", f"未知域 {domain!r}")
    if action != "*":
        allowed = DOMAIN_ACTIONS.get(domain)
        if allowed is not None and action not in allowed:
            raise ScopeError("unknown_action", f"域 {domain} 不支持动作 {action!r}")
        if domain == "*" and not any(action in acts for acts in DOMAIN_ACTIONS.values()):
            raise ScopeError("unknown_action", f"未知动作 {action!r}")
    if domain in ("net", "im"):
        pattern = pattern.lower()
    return ScopeGrant(domain=domain, action=action, pattern=_validate_pattern(domain, pattern))


class CapabilityScopeEnforcer:
    """解析并执行一张 ``capp_t`` 声明；空声明等于不设范围。"""

    def __init__(self, grants: Sequence[ScopeGrant]) -> None:
        self._grants: Tuple[ScopeGrant, ...] = tuple(grants)

    @classmethod
    def parse(cls, raw: Any) -> "CapabilityScopeEnforcer":
        expression = _clean_expression(raw)
        if not expression:
            return cls(())
        if len(expression) > MAX_CAPP_T_CHARS:
            raise ScopeError("too_long", f"capp_t 超过 {MAX_CAPP_T_CHARS} 字符")
        pieces = expression.split(",")
        if len(pieces) > MAX_GRANTS:
            raise ScopeError("too_many", f"capp_t 超过 {MAX_GRANTS} 条声明")
        grants = [_parse_grant(piece.strip()) for piece in pieces]
        return cls(grants)

    def __len__(self) -> int:
        return len(self._grants)

    def __bool__(self) -> bool:
        return bool(self._grants)

    @property
    def grants(self) -> Tuple[ScopeGrant, ...]:
        return self._grants

    def as_list(self) -> List[dict[str, str]]:
        return [
            {"domain": grant.domain, "action": grant.action, "pattern": grant.pattern}
            for grant in self._grants
        ]

    def canonical(self) -> str:
        return ",".join(grant.text() for grant in self._grants)

    def check(self, capability: str, *, target: str = "", base_dir: str = "") -> ScopeDecision:
        """返回这次调用是否落在声明范围内。

        未登记映射的能力一律拒绝：范围是**全量授权清单**，不是增量拒绝清单；
        新能力上线时必须同步补 :data:`CAPABILITY_SCOPES`，否则带范围的令牌无法调用它。
        """
        subject = CAPABILITY_SCOPES.get(str(capability or ""))
        if subject is None:
            return ScopeDecision(False, SCOPE_DENY, "", "")
        domain, action = subject
        raw_target = str(target or "").strip()
        for grant in self._grants:
            if not self._domain_matches(grant.domain, domain):
                continue
            if not self._action_matches(grant.action, action, raw_target, domain):
                continue
            if self._target_matches(grant, domain, raw_target, base_dir):
                return ScopeDecision(True, "in_scope", domain, self._effective_action(domain, action, raw_target))
        return ScopeDecision(False, SCOPE_DENY, domain, self._effective_action(domain, action, raw_target))

    # ------------------------------------------------------------- matching
    @staticmethod
    def _domain_matches(grant_domain: str, domain: str) -> bool:
        return grant_domain == "*" or grant_domain == domain

    @staticmethod
    def _effective_action(domain: str, action: str, target: str) -> str:
        if domain == "net":
            scheme = urlsplit(target).scheme.lower() if "://" in target else ""
            return scheme or action
        return action

    def _action_matches(self, grant_action: str, action: str, target: str, domain: str) -> bool:
        if grant_action == "*":
            return True
        return grant_action == self._effective_action(domain, action, target)

    def _target_matches(self, grant: ScopeGrant, domain: str, target: str, base_dir: str) -> bool:
        if not target:
            return grant.pattern == "*"
        if grant.pattern == "*":
            return True
        try:
            if domain == "file":
                candidate = canonical_path(target, base_dir=base_dir)
                return fnmatch.fnmatchcase(candidate, grant.pattern)
            if domain == "net":
                host = canonical_domain(target)
                return fnmatch.fnmatchcase(host, grant.pattern)
            if domain == "im":
                return any(
                    fnmatch.fnmatchcase(item, grant.pattern)
                    for item in self._im_candidates(target)
                )
            if domain == "command":
                joined = " ".join(canonical_command(target))
                return fnmatch.fnmatchcase(joined, grant.pattern)
        except PolicyError:
            return False
        return fnmatch.fnmatchcase(target, grant.pattern)

    @staticmethod
    def _im_candidates(target: str) -> List[str]:
        text = target.strip().lower()
        candidates = [text]
        head, sep, _rest = text.partition(":")
        if sep and head in IM_PLATFORMS and head not in candidates:
            candidates.append(head)
        return candidates


def parse_capp_t(raw: Any) -> CapabilityScopeEnforcer:
    """便捷入口：等价于 :meth:`CapabilityScopeEnforcer.parse`。"""
    return CapabilityScopeEnforcer.parse(raw)


def grants_of(raw: Any) -> List[dict[str, str]]:
    return parse_capp_t(raw).as_list()


__all__ = (
    "CAPABILITY_SCOPES",
    "CapabilityScopeEnforcer",
    "DOMAIN_ACTIONS",
    "IM_PLATFORMS",
    "MAX_CAPP_T_CHARS",
    "MAX_GRANTS",
    "SCOPE_DENY",
    "ScopeDecision",
    "ScopeError",
    "ScopeGrant",
    "grants_of",
    "parse_capp_t",
)
