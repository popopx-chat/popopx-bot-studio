"""逐工具能力闸门：插件总线、网关、编排器与 Agent 运行时共用的唯一验权入口。

这个模块存在的理由，是把「模型/插件想做某件事」和「系统允许它做某件事」拆成两步。
调用方先拿到意图（Needle 抽出的工具名、插件声明的能力、编排器命中的授权行），
再连**同一个** :class:`CapabilityDispatcher`；Dispatcher 只回答放行或拒绝，并给出稳定
原因码。执行始终发生在闸门之后，插件不能靠优先级、模型不能靠置信度绕过这里。

能力分层（见 :data:`CAPABILITY_TIERS`）：

* ``communication`` / ``read`` —— 默认放行，只有出现在画像的 ``denied_capabilities``
  里才拒绝。业务上它们是"回一句话、读一眼自己的日历"，收窄到默认拒绝会把所有普通
  对话打断，代价大于收益；
* ``write`` / ``sensitive`` —— 默认拒绝，必须由画像的 ``allowed_capabilities`` 显式
  授权；其中资源类能力（文件/命令/网络）还必须在真正调用时带着**具体目标**再过一次
  三级白名单，或者出示一次性的主人签名放行（``resource_gate``），单凭能力名不能
  跳过 ``allowed_paths`` / ``allowed_commands`` / ``allowed_domains``。

编排器的 ``agent.dispatch`` 另需 ``grant`` 凭证：授权行仍然由
:meth:`app.orchestrator.Orchestrator.dispatch` 在派发前查，本模块只复核"这次跨 Bot
调用已经拿到授权"，不替它发明授权。

``capp_t`` 是更外层的**天花板**：令牌（Bot 行的 ``capability_scope``）或一次工具循环
会话可以携带 :mod:`app.capability_scope` 声明的范围。范围与画像取交集——画像白名单、
``resource_gate`` 一次性签名都只能解除画像拒绝，不能把超出范围的操作复活；违反时
统一返回 ``scope_violation`` 并写一条不含目标值的审计。

拒绝只写能力名、原因码和插件 ID，不写聊天正文、路径或令牌；审计表与消息日志都靠
这个约定保证不泄漏。
"""

from __future__ import annotations

import ipaddress
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from . import admin_audit
from .capability_scope import SCOPE_DENY, CapabilityScopeEnforcer, ScopeError
from .database import Database
from .orchestrator import normalize_profile
from .resource_policy import PolicyError, canonical_domain, check_resource

#: 执行画像从哪个插件的配置读取。和 :mod:`app.agent_runtime` 保持一致。
PROFILE_PLUGIN_ID = "personal_agent"

#: 内置能力目录。未知名字一律拒绝；新增工具必须在这里登记分层，不能靠拼写碰运气。
CAPABILITY_TIERS: Dict[str, str] = {
    # 通信：把已有内容送回去，不触碰外部资源。
    "message.read": "communication",
    "message.reply": "communication",
    "message.forward": "communication",
    "ticket.reply": "communication",
    "plugin.event": "communication",
    "plugin.hook": "communication",
    # 只读：读取 Bot 自己的状态投影。
    "calendar.read": "read",
    # 写：产生持久副作用，默认拒绝。
    "calendar.propose": "write",
    "calendar.reschedule": "write",
    "calendar.cancel": "write",
    "file.write": "write",
    "workflow.run": "write",
    "config.write": "write",
    "memory.write": "write",
    # 敏感：直接接触执行环境或跨 Bot 边界，默认拒绝。
    "file.read": "sensitive",
    "command.exec": "sensitive",
    "network.request": "sensitive",
    "agent.dispatch": "sensitive",
}

#: 默认放行的层。其余层（``write`` / ``sensitive``）默认拒绝。
DEFAULT_ALLOW_TIERS = ("communication", "read")

#: 资源类能力 → (资源种类, 操作)。带目标调用时强制走三级白名单。
RESOURCE_SPECS: Dict[str, Tuple[str, str]] = {
    "file.read": ("file", "read"),
    "file.write": ("file", "write"),
    "command.exec": ("command", "execute"),
    "network.request": ("domain", "connect"),
}

#: 可以解除资源白名单拒绝的一次性凭证名。
RESOURCE_PROOF = "resource_gate"
#: 编排器跨 Bot 派发时出示的授权行凭证名。
GRANT_PROOF = "grant"
#: 插件总线在调用插件前出示的"该插件已启用"凭证名。
PLUGIN_PROOF = "plugin_enabled"

CAPABILITY_RE = re.compile(r"^[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*$")
CAPABILITY_MAX = 96
#: ``recent`` 只留最近这么多条，避免长跑进程里无限增长。
RECENT_MAX = 64

#: 稳定拒绝原因码。自检和审计只认这些字符串。
DENY_UNKNOWN = "unknown_capability"
DENY_DENIED_LIST = "explicitly_denied"
DENY_RESOURCE = "resource_not_allowed"
DENY_TARGET_REQUIRED = "resource_target_required"
DENY_NOT_GRANTED = "capability_not_allowed"


def normalize_capability(value: Any) -> str:
    """把外部传入的能力名收敛成小写点分串；不合法返回空串（调用方按未知拒绝）。"""
    if not isinstance(value, str):
        return ""
    text = value.strip().lower()
    if not text or len(text) > CAPABILITY_MAX:
        return ""
    if text == "*":
        return text
    if text.endswith(".*"):
        return text if CAPABILITY_RE.match(text[:-2]) else ""
    return text if CAPABILITY_RE.match(text) else ""


def capability_matches(capability: str, entries: Iterable[Any]) -> bool:
    """判断能力是否命中清单项：支持精确名、``*``、以及 ``prefix.*`` 形式。

    只把结尾的 ``.*`` 当通配；``file*`` 不是通配，避免"看起来像前缀授权"的歧义。
    """
    for raw in entries or ():
        entry = normalize_capability(raw)
        if not entry:
            continue
        if entry == "*":
            return True
        if entry == capability:
            return True
        if entry.endswith(".*") and capability.startswith(entry[:-1]):
            return True
    return False


def tier_of(capability: str) -> str:
    return CAPABILITY_TIERS.get(capability, "")


def is_loopback_target(value: str) -> bool:
    """回环端点不是"出网"：请求离不开本机，和默认只绑 ``127.0.0.1`` 的控制台同级。

    内网/公网域名仍必须写进画像的 ``allowed_domains``，或拿到一次性放行。
    """
    try:
        host = canonical_domain(value)
    except PolicyError:
        return False
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@dataclass
class CapabilityDecision:
    """一次验权的结果。``as_dict`` 去掉画像，便于写日志与返回 API。"""

    allowed: bool
    capability: str
    tier: str = ""
    reason: str = ""
    detail: str = ""
    proof: str = ""
    bot_id: str = ""
    target: str = ""
    profile: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "capability": self.capability,
            "tier": self.tier,
            "reason": self.reason,
            "detail": self.detail,
            "proof": self.proof,
        }


class CapabilityDispatcher:
    """Bot 能力闸门。所有 ``authorize`` 调用共享同一份画像解析与计数。"""

    def __init__(
        self,
        db: Optional[Database] = None,
        *,
        clock=time.time,
        profile_provider=None,
    ) -> None:
        self.db = db
        self.clock = clock
        self._profile_provider = profile_provider
        self.allowed = 0
        self.denied = 0
        self.recent: List[Dict[str, Any]] = []
        self._scope_cache: Dict[str, Any] = {}

    # ------------------------------------------------------------- 画像
    def profile_for(self, bot_id: str) -> Dict[str, Any]:
        raw: Any = None
        provider = self._profile_provider
        if provider is not None and bot_id:
            try:
                raw = provider(bot_id)
            except Exception:
                raw = None
        if raw is None and self.db is not None and bot_id:
            try:
                _enabled, stored = self.db.effective_plugin_config(PROFILE_PLUGIN_ID, bot_id)
                raw = (stored or {}).get("execution")
            except Exception:
                raw = None
        if isinstance(raw, Mapping) and "permissions" not in raw and "execution" in raw:
            nested = raw.get("execution")
            raw = nested if isinstance(nested, Mapping) else None
        return normalize_profile(raw if isinstance(raw, Mapping) else None)

    # ------------------------------------------------------------- 验权
    def authorize(
        self,
        capability: Any,
        *,
        bot_id: str,
        target: str = "",
        base_dir: str = "",
        implicit_paths: Sequence[str] = (),
        proof: Sequence[str] = (),
        profile: Optional[Mapping[str, Any]] = None,
        subject: str = "",
        capp_t: Any = None,
    ) -> CapabilityDecision:
        """对一次工具调用验权。``profile`` 传入时直接使用，否则按 Bot 解析。

        ``capp_t`` 为 ``None`` 时只采用 Bot 行上绑定的范围；显式传入（字符串、
        字符串列表或 :class:`CapabilityScopeEnforcer`）时与会话范围取交集。
        """
        cap = normalize_capability(capability)
        proofs = tuple(str(item) for item in (proof or ()) if item)
        prof = normalize_profile(profile) if isinstance(profile, Mapping) else self.profile_for(bot_id)
        decision = self._decide(
            cap, bot_id=bot_id, target=target, base_dir=base_dir,
            implicit_paths=implicit_paths, proofs=proofs, prof=prof,
        )
        if decision.allowed:
            scopes, invalid = self._scopes_for(bot_id, capp_t)
            if invalid:
                self._scope_deny(decision, f"invalid:{invalid}")
            else:
                for enforcer in scopes:
                    outcome = enforcer.check(cap, target=decision.target, base_dir=base_dir)
                    if not outcome.allowed:
                        self._scope_deny(
                            decision,
                            f"{outcome.domain}:{outcome.action}" if outcome.domain else "unmapped",
                        )
                        break
        return self._remember(decision, subject)

    def _decide(
        self,
        cap: str,
        *,
        bot_id: str,
        target: str,
        base_dir: str,
        implicit_paths: Sequence[str],
        proofs: Sequence[str],
        prof: Mapping[str, Any],
    ) -> CapabilityDecision:
        decision = CapabilityDecision(
            allowed=False,
            capability=cap,
            tier=tier_of(cap),
            bot_id=bot_id,
            target=target if isinstance(target, str) else "",
            profile=dict(prof),
        )
        if not cap or not decision.tier:
            decision.reason = DENY_UNKNOWN
            return decision

        permissions = prof.get("permissions") or {}
        if capability_matches(cap, permissions.get("denied_capabilities") or ()):
            decision.reason = DENY_DENIED_LIST
            return decision

        spec = RESOURCE_SPECS.get(cap)
        if spec is not None:
            return self._authorize_resource(decision, spec, permissions, target, base_dir,
                                            implicit_paths, proofs)

        if capability_matches(cap, permissions.get("allowed_capabilities") or ()):
            decision.allowed = True
            decision.reason = "profile_capability"
            return decision
        if cap == "agent.dispatch" and GRANT_PROOF in proofs:
            decision.allowed = True
            decision.reason = "agent_grant"
            return decision
        if decision.tier in DEFAULT_ALLOW_TIERS:
            decision.allowed = True
            decision.reason = "plugin_enabled" if PLUGIN_PROOF in proofs else "default_tier"
            return decision
        # 非资源类写能力（日历提案、工作流、外发……）没有路径/域名可查，
        # 唯一能解除默认拒绝的就是主人对**这一次**调用的签名放行；
        # 未知能力与画像显式拒绝在上面已经先行返回，签名不能把它们复活。
        if RESOURCE_PROOF in proofs:
            decision.allowed = True
            decision.reason = "owner_approval"
            decision.proof = RESOURCE_PROOF
            return decision

        decision.reason = DENY_NOT_GRANTED
        return decision

    def _authorize_resource(
        self,
        decision: CapabilityDecision,
        spec: Tuple[str, str],
        permissions: Mapping[str, Any],
        target: str,
        base_dir: str,
        implicit_paths: Sequence[str],
        proofs: Sequence[str],
    ) -> CapabilityDecision:
        kind, operation = spec
        if isinstance(target, str) and target.strip():
            if kind == "domain" and is_loopback_target(target):
                decision.allowed = True
                decision.reason = "loopback"
                return decision
            outcome = check_resource(
                decision.profile,
                kind,
                target,
                operation=operation,
                base_dir=base_dir,
                implicit_paths=implicit_paths,
            )
            if outcome.allowed:
                decision.allowed = True
                decision.reason = "allowlisted"
                decision.detail = outcome.reason
                return decision
            if RESOURCE_PROOF in proofs:
                decision.allowed = True
                decision.reason = "owner_approval"
                decision.proof = RESOURCE_PROOF
                decision.detail = outcome.reason
                return decision
            decision.reason = DENY_RESOURCE
            decision.detail = outcome.reason
            return decision

        # 声明层（插件声明自己会用某类工具）没有具体目标：只认画像里显式列出的能力名，
        # 真正的路径/命令/域名仍要在调用点带 target 再过一次。
        if capability_matches(decision.capability, permissions.get("allowed_capabilities") or ()):
            decision.allowed = True
            decision.reason = "profile_capability"
            return decision
        if RESOURCE_PROOF in proofs:
            decision.allowed = True
            decision.reason = "owner_approval"
            decision.proof = RESOURCE_PROOF
            return decision
        decision.reason = DENY_TARGET_REQUIRED
        return decision

    # ------------------------------------------------------------- 范围
    def _scopes_for(self, bot_id: str, capp_t: Any) -> Tuple[List[CapabilityScopeEnforcer], str]:
        """返回本次调用必须同时满足的范围集合，以及首个非法声明的原因码。

        非法声明一律 fail closed（``invalid:<code>``），而不是当作没设范围——
        写坏一个字符就静默放宽权限是最危险的退化方式。
        """
        raws: List[Any] = []
        if self.db is not None and bot_id:
            try:
                stored = self.db.bot_capability_scope(bot_id)
            except Exception:  # noqa: BLE001 - 账本掉线按无范围继续画像判定
                stored = ""
            if stored:
                raws.append(stored)
        if capp_t is not None:
            raws.append(capp_t)
        enforcers: List[CapabilityScopeEnforcer] = []
        invalid = ""
        for raw in raws:
            if isinstance(raw, CapabilityScopeEnforcer):
                if raw:
                    enforcers.append(raw)
                continue
            try:
                text = raw if isinstance(raw, str) else (
                    ",".join(str(item) for item in raw) if isinstance(raw, (list, tuple)) else str(raw)
                )
            except Exception:  # noqa: BLE001
                invalid = invalid or "bad_type"
                continue
            text = text.strip()
            if not text:
                continue
            cached = self._scope_cache.get(text)
            if cached is None:
                try:
                    cached = CapabilityScopeEnforcer.parse(text)
                except ScopeError as exc:
                    cached = f"!{exc.code}"
                if len(self._scope_cache) >= 64:
                    self._scope_cache.clear()
                self._scope_cache[text] = cached
            if isinstance(cached, str):
                invalid = invalid or cached[1:]
                continue
            enforcers.append(cached)
        return enforcers, invalid

    def _scope_deny(self, decision: CapabilityDecision, detail: str) -> None:
        decision.allowed = False
        decision.reason = SCOPE_DENY
        decision.proof = ""
        decision.detail = detail[:64]
        if self.db is None:
            return
        try:
            admin_audit.record(
                self.db,
                "capability.scope_violation",
                bot_id=decision.bot_id,
                target=decision.capability,
                fields=("capability",),
                detail=detail[:120],
            )
        except Exception:  # noqa: BLE001 - 审计掉线不能放行调用
            pass

    def denied_in_profile(self, capability: Any, *, bot_id: str,
                          profile: Optional[Mapping[str, Any]] = None) -> bool:
        cap = normalize_capability(capability)
        if not cap:
            return False
        prof = normalize_profile(profile) if isinstance(profile, Mapping) else self.profile_for(bot_id)
        return capability_matches(cap, (prof.get("permissions") or {}).get("denied_capabilities") or ())

    # ------------------------------------------------------------- 插件
    def authorize_plugin(
        self,
        plugin: Any,
        *,
        bot_id: str,
        proof: Sequence[str] = (PLUGIN_PROOF,),
    ) -> Tuple[bool, List[CapabilityDecision]]:
        """校验插件声明的全部能力。空声明表示只做总线内通信，直接放行。"""
        declared = tuple(getattr(plugin, "capabilities", ()) or ())
        plugin_id = str(getattr(plugin, "plugin_id", "") or "")
        if not declared:
            return True, []
        decisions = [
            self.authorize(cap, bot_id=bot_id, proof=proof, subject=plugin_id)
            for cap in declared
        ]
        denied = [item for item in decisions if not item.allowed]
        return (not denied), decisions

    # ------------------------------------------------------------- 计数
    def _remember(self, decision: CapabilityDecision, subject: str) -> CapabilityDecision:
        if decision.allowed:
            self.allowed += 1
        else:
            self.denied += 1
        if not decision.allowed:
            entry = {
                "ts": self.clock(),
                "bot_id": decision.bot_id,
                "capability": decision.capability,
                "tier": decision.tier,
                "reason": decision.reason,
                "detail": decision.detail,
            }
            if subject:
                entry["subject"] = subject
            self.recent.append(entry)
            if len(self.recent) > RECENT_MAX:
                del self.recent[: len(self.recent) - RECENT_MAX]
        return decision

    def health(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "denied": self.denied,
            "recent_denials": [dict(item) for item in self.recent[-10:]],
            "capabilities": len(CAPABILITY_TIERS),
            "default_deny_tiers": [tier for tier in ("write", "sensitive") if tier not in DEFAULT_ALLOW_TIERS],
        }

    def reset_counters(self) -> None:
        self.allowed = 0
        self.denied = 0
        self.recent = []
