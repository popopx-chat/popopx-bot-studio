"""任务确认卡片与 Chat 审批回执桥（E3）。

卡片复用既有的 ``::POPOPX_ECO::`` 服务卡片线格式（``t="sc"``），不发明新帧；
版本信息放在 ``card_id`` 前缀里（``ppxtk1_<digest>``），同一任务永远映射同一张
卡片，状态推送按 ``cardId`` 原位更新。

审批回执走既有的 ``::CB::ppxok_<task_id>`` / ``::CB::ppxno_<task_id>`` 通道：

* **身份**来自聊天会话本身（POPOPX Chat 的端到端通道），本桥只接受调用方已经
  验证过的 ``approver_identity``，再交给 :class:`TaskOrchestrator` 与任务所有者
  做二次比对——身份不对，审批进不了账本；
* **幂等**由 Orchestrator 保证：重复点同一个按钮返回既有状态（``duplicate=True``），
  不会产生第二次副作用；
* **离线补发**走事务 Outbox：状态事件在账本事务里落盘，由 :class:`TaskChatBridge`
  的 sink 格式化成原位更新帧，断线期间积压、恢复后按退避重投。

卡片只包含 task_id、来源、目标、能力、权限范围、风险等级与有效期，不含请求正文。
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Callable, Dict, Mapping, Optional, Tuple

from . import eco_cards
from .task_lifecycle import (
    APPROVAL_BINDING_DOMAIN,
    TaskError,
    TaskOrchestrator,
    public_view,
)

TASK_CARD_SCHEMA = "popopx.taskcard.v1"
TASK_CARD_VERSION = 1
RISK_LEVELS = ("low", "medium", "high")
_TERMINAL_LABELS = {
    "SUCCEEDED": ("已完成", "Succeeded"),
    "FAILED": ("已失败", "Failed"),
    "REJECTED": ("已拒绝", "Rejected"),
    "CANCELLED": ("已取消", "Cancelled"),
    "EXPIRED": ("已过期", "Expired"),
    "REVOKED": ("已吊销", "Revoked"),
    "CANCEL_REQUESTED": ("取消已受理", "Cancellation requested"),
}


class TaskCardError(RuntimeError):
    """卡片构造/回执处理的拒绝。"""

    def __init__(self, code: str, detail: str = "", status_code: int = 409) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


def _is_en(locale: str) -> bool:
    return str(locale or "").lower().startswith("en")


def card_id_for(task_id: str) -> str:
    """同一任务的卡片 id 永远一致（状态推送靠它原位替换）。"""
    digest = hashlib.sha256(str(task_id).encode("utf-8")).hexdigest()[:24]
    return f"ppxtk{TASK_CARD_VERSION}_{digest}"


def task_card_binding(task: Mapping[str, Any]) -> str:
    """卡片展示内容的摘要绑定；用于展示对账，不进入回执（回执只有 task_id）。"""
    scope = task.get("scope") if isinstance(task.get("scope"), Mapping) else {}
    core = {
        "schema": TASK_CARD_SCHEMA,
        "task_id": str(task.get("task_id") or ""),
        "channel": str(task.get("channel") or ""),
        "capability": str(task.get("capability") or ""),
        "target": str(task.get("target") or ""),
        "scope": {flag: bool(scope.get(flag, False)) for flag in ("files", "network", "write")},
        "targets_sha256": str(scope.get("targets_sha256") or ""),
        "owner": str(task.get("owner_identity") or ""),
    }
    canonical = json.dumps(core, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(APPROVAL_BINDING_DOMAIN + canonical.encode("utf-8")).hexdigest()


def risk_level(task: Mapping[str, Any]) -> str:
    scope = task.get("scope") if isinstance(task.get("scope"), Mapping) else {}
    tier = str(task.get("capability_tier") or "").lower()
    if scope.get("write") or scope.get("network") or tier in ("write", "sensitive", "high"):
        return "high"
    if scope.get("files") or tier in ("read", "medium"):
        return "medium"
    return "low"


def scope_summary(task: Mapping[str, Any], *, locale: str = "zh") -> str:
    scope = task.get("scope") if isinstance(task.get("scope"), Mapping) else {}
    en = _is_en(locale)
    labels = []
    if scope.get("files"):
        labels.append("files" if en else "文件")
    if scope.get("network"):
        labels.append("network" if en else "外网")
    if scope.get("write"):
        labels.append("write" if en else "写操作")
    if not labels:
        return "none" if en else "无"
    return " / ".join(labels)


def _expiry_text(task: Mapping[str, Any], *, now: float) -> str:
    expires_at = float(task.get("expires_at") or 0)
    if not expires_at:
        return "-"
    seconds = int(expires_at - now)
    if seconds <= 0:
        return "expired"
    if seconds >= 3600:
        return f"{seconds // 3600}h{(seconds % 3600) // 60:02d}m"
    if seconds >= 60:
        return f"{seconds // 60}m{seconds % 60:02d}s"
    return f"{seconds}s"


_CHANNEL_LABELS = {
    "node": ("Mac Node", "Mac Node"),
    "suite": ("Service Suite", "Service Suite"),
    "chat": ("POPOPX Chat", "POPOPX Chat"),
    "internal": ("本机", "Local"),
}


def _task_fields(task: Mapping[str, Any], *, locale: str, now: float) -> list:
    en = _is_en(locale)
    channel = str(task.get("channel") or "")
    channel_label = _CHANNEL_LABELS.get(channel, (channel, channel))[1 if en else 0]
    owner = str(task.get("owner_identity") or "")
    source = f"{channel_label} · {owner}" if owner else channel_label
    target = str(task.get("target") or "")
    capability = str(task.get("capability") or "")
    tier = str(task.get("capability_tier") or "")
    risk = risk_level(task)
    return [
        {"k": "Task" if en else "任务", "v": str(task.get("task_id") or ""), "mono": True},
        {"k": "Source" if en else "来源", "v": source},
        {"k": "Target" if en else "目标", "v": target or ("local" if en else "本机")},
        {"k": "Capability" if en else "能力", "v": f"{capability} ({tier})" if tier else capability},
        {"k": "Scope" if en else "权限范围", "v": scope_summary(task, locale=locale)},
        {"k": "Risk" if en else "风险等级", "v": risk},
        {"k": "Validity" if en else "授权有效期", "v": _expiry_text(task, now=now)},
    ]


def task_confirmation_card(
    task: Mapping[str, Any],
    *,
    locale: str = "zh",
    title: str = "",
    body: str = "",
    visible_text: str = "",
    approve_label: str = "",
    decline_label: str = "",
    card_ttl_seconds: float = 900.0,
    now: Optional[float] = None,
) -> Tuple[Dict[str, Any], str]:
    """生成待审批卡片与整条消息文本；任务需处于 ``PENDING_APPROVAL``。"""
    moment = float(time.time() if now is None else now)
    if str(task.get("status") or "") != "PENDING_APPROVAL":
        raise TaskCardError(
            "task_not_pending", f"只有 PENDING_APPROVAL 可发确认卡，当前 {task.get('status')}", 409
        )
    en = _is_en(locale)
    task_id = str(task.get("task_id") or "")
    if not task_id:
        raise TaskCardError("task_id_invalid", "任务缺少 task_id", 400)
    expires_at = float(task.get("expires_at") or 0)
    expires_ms = int((expires_at if expires_at > moment else moment + card_ttl_seconds) * 1000)
    actions = [
        {
            "action_id": "approve",
            "title": approve_label or ("Approve" if en else "批准"),
            "kind": "callback",
            "style": "primary",
            "payload": eco_cards.callback_for(eco_cards.CALLBACK_APPROVE, task_id),
        },
        {
            "action_id": "decline",
            "title": decline_label or ("Reject" if en else "拒绝"),
            "kind": "callback",
            "style": "secondary",
            "payload": eco_cards.callback_for(eco_cards.CALLBACK_DECLINE, task_id),
        },
    ]
    card = eco_cards.build_card(
        card_id_for(task_id),
        title or ("Task approval" if en else "任务授权确认"),
        style="security",
        body=body or (
            f"{TASK_CARD_SCHEMA} · {risk_level(task)}"
            if en else f"{TASK_CARD_SCHEMA} · 风险 {risk_level(task)}"
        ),
        fields=_task_fields(task, locale=locale, now=moment),
        actions=actions,
        expires_at_ms=expires_ms,
    )
    message = eco_cards.frame_service_card(
        card, visible_text=visible_text or ("Task %s awaiting approval" % task_id if en else "任务 %s 待授权" % task_id)
    )
    return card, message


def task_status_card(
    task: Mapping[str, Any],
    *,
    locale: str = "zh",
    card_id: str = "",
    now: Optional[float] = None,
) -> str:
    """状态推送：同一张卡片原位更新为当前状态（终态后不再有按钮）。"""
    moment = float(time.time() if now is None else now)
    en = _is_en(locale)
    status = str(task.get("status") or "")
    zh_label, en_label = _TERMINAL_LABELS.get(status, (status, status))
    title = en_label if en else zh_label
    body_parts = [f"{TASK_CARD_SCHEMA} · {status}"]
    error_code = str(task.get("error_code") or "")
    if error_code:
        body_parts.append(("error: " if en else "错误：") + error_code)
    card = eco_cards.build_card(
        card_id or card_id_for(str(task.get("task_id") or "")),
        title,
        style="receipt" if status in _TERMINAL_LABELS else "standard",
        body=" · ".join(body_parts),
        fields=_task_fields(task, locale=locale, now=moment),
        updated_at_ms=eco_cards.now_ms(),
    )
    return eco_cards.frame_service_card(card, update=True)


class TaskChatBridge:
    """审批回执桥与状态推送 sink；不直接联网，发送由调用方完成。"""

    def __init__(
        self,
        orchestrator: TaskOrchestrator,
        *,
        clock: Callable[[], float] = time.time,
        locale: str = "zh",
    ) -> None:
        self.orch = orchestrator
        self.clock = clock
        self.locale = str(locale or "zh")

    # ------------------------------------------------------------ 审批入口
    def handle_approval_callback(self, text: Any, *, approver_identity: str) -> Dict[str, Any]:
        """处理 ``::CB::ppxok/ppxno_<task_id>``；非任务回执原样交还上层。"""
        parsed = eco_cards.parse_callback(text)
        if parsed is None:
            return {"handled": False}
        kind, ref = parsed
        if not ref.startswith("task-"):
            return {"handled": False, "kind": kind, "ref": ref}
        identity = str(approver_identity or "").strip()
        if not identity:
            raise TaskCardError("approver_identity_required", "聊天侧必须先验证审批人身份", 401)
        try:
            if kind == eco_cards.CALLBACK_APPROVE:
                outcome = self.orch.approve(ref, approver_identity=identity)
            elif kind == eco_cards.CALLBACK_DECLINE:
                outcome = self.orch.reject(ref, approver_identity=identity, reason="owner_declined")
            else:
                return {"handled": False, "kind": kind, "ref": ref}
        except TaskError as exc:
            return {
                "handled": True,
                "ok": False,
                "kind": kind,
                "task_id": ref,
                "error": exc.code,
                "detail": exc.detail,
                "status_code": exc.status_code,
            }
        task = outcome["task"]
        return {
            "handled": True,
            "ok": True,
            "kind": kind,
            "task_id": ref,
            "status": task["status"],
            "duplicate": bool(outcome.get("duplicate")),
        }

    def confirmation_for(self, task_id: str, **kwargs: Any) -> Dict[str, Any]:
        task = self.orch.get(task_id)
        card, message = task_confirmation_card(task, locale=self.locale, now=self.clock(), **kwargs)
        return {
            "schema": TASK_CARD_SCHEMA,
            "version": TASK_CARD_VERSION,
            "card_id": str(card["id"]),
            "card": card,
            "message": message,
            "binding": task_card_binding(task),
            "task": public_view(task),
        }

    # ------------------------------------------------------------ 状态推送
    def status_frame(self, task_id: str) -> Dict[str, Any]:
        task = self.orch.get(task_id)
        return {
            "schema": TASK_CARD_SCHEMA,
            "version": TASK_CARD_VERSION,
            "card_id": card_id_for(task_id),
            "message": task_status_card(task, locale=self.locale, now=self.clock()),
            "status": task["status"],
            "task": public_view(task),
        }

    def outbox_sink(self, event: Mapping[str, Any]) -> Dict[str, Any]:
        """Outbox 订阅者：把状态事件转成原位更新帧（不联网，由调用方发送）。"""
        payload = event.get("event") if isinstance(event.get("event"), Mapping) else {}
        task_id = str(payload.get("task_id") or event.get("task_id") or "")
        if not task_id:
            raise TaskCardError("event_malformed", "Outbox 事件缺少 task_id", 400)
        try:
            return self.status_frame(task_id)
        except TaskError as exc:
            if exc.code == "task_not_found":
                return {"schema": TASK_CARD_SCHEMA, "task_id": task_id, "skipped": "task_not_found"}
            raise

    # ------------------------------------------------------------ 取消下发
    def cancel(self, task_id: str, *, actor: str, reason: str = "") -> Dict[str, Any]:
        outcome = self.orch.cancel(task_id, actor=actor, reason=reason)
        return {**outcome, **self.status_frame(task_id)}

    def confirm_cancel(self, task_id: str, *, actor: str) -> Dict[str, Any]:
        outcome = self.orch.confirm_cancel(task_id, actor=actor)
        return {**outcome, **self.status_frame(task_id)}


__all__ = (
    "RISK_LEVELS",
    "TASK_CARD_SCHEMA",
    "TASK_CARD_VERSION",
    "TaskCardError",
    "TaskChatBridge",
    "card_id_for",
    "risk_level",
    "scope_summary",
    "task_card_binding",
    "task_confirmation_card",
    "task_status_card",
)
