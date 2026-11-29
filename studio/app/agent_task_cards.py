"""``popopx.agent.task.v1`` 结构化任务卡片：ECO 卡片 + 客户端原生 agent 帧两层同时给。

兼容策略是"一条消息两行"：

* **新客户端**读第二条 ``::POPOPX_AGENT::v1::`` 行，按 ``kind`` 渲染原生进度条、审批面板、
  多选卡与结果摘要，审批按钮发出 ``::POPOPX_AGENT_RCPT::v1::`` Ed25519 签名回执；
* **旧客户端**找不到 agent 行，照旧渲染第一行的 ECO ``card.fields`` / ``card.actions``，
  审批按钮仍走 ``::CB::ppxok|ppxno_<task_id>``。

新客户端必须优先解析 agent 行、旧客户端只认 ECO 行，两边因此共用一条气泡而不是复制两
张卡片。ECO 帧的 8192 字符预算、卡片 id/标题/正文/字段/按钮上限全部复用
:mod:`app.eco_cards` 的实测常量；agent 行有客户端自己的 8192 字符上限，这里不发明新
字段，也不为了塞进扩展对象而放宽协议。
"""

from __future__ import annotations

import base64
import json
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .eco_cards import (
    CALLBACK_ALT,
    CALLBACK_APPROVE,
    CALLBACK_DECLINE,
    EcoCardError,
    EcoLimits,
    build_action,
    build_card,
    callback_for,
    encode_frame,
    new_card_id,
    now_ms,
)

#: 扩展对象里的协议版本号。客户端只认这个值，改形状必须换版本。
TASK_SCHEMA = "popopx.agent.task.v1"

#: 客户端原生 agent 帧：``::POPOPX_AGENT::v1::<canonical json>``。
AGENT_MARKER = "::POPOPX_AGENT::"
AGENT_SCHEMA_VERSION = "v1"
AGENT_MAX_LINE_CHARS = 8192
AGENT_MAX_TITLE_CHARS = 200
AGENT_MAX_DETAIL_CHARS = 500
AGENT_MAX_PERMISSION_CHARS = 120
AGENT_MAX_PERMISSIONS = 12
AGENT_MAX_CHOICE_LABEL_CHARS = 120
AGENT_MAX_RESULT_CHARS = 500

#: 客户端签名的回执帧：``::POPOPX_AGENT_RCPT::v1::<envelope json>``。
AGENT_RECEIPT_MARKER = "::POPOPX_AGENT_RCPT::"
AGENT_RECEIPT_SCHEMA = "popopx.agent.receipt.v1"
AGENT_RECEIPT_MAX_CHARS = 4096
AGENT_RECEIPT_DECISIONS = ("approve", "deny", "choose")

#: 四型卡片。``progress`` 进度、``approval`` 审批、``choice`` 多选、``result`` 结果。
TASK_KINDS = ("progress", "approval", "choice", "result")

CHOICE_MAX_OPTIONS = EcoLimits.max_actions
SUMMARY_MAX_CHARS = 240
SCOPE_MAX_CHARS = 240
QUESTION_MAX_CHARS = 240
LABEL_MAX_CHARS = 80

_AGENT_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def _clip(value: Any, limit: int) -> str:
    return str(value if value is not None else "").strip()[:limit]


def _int(value: Any, *, minimum: int, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return minimum
    return max(minimum, min(number, maximum))


def _option_id(raw: Any, index: int) -> str:
    """选项 id 只能含 ``[A-Za-z0-9_-]``：回执 ref 允许点号，但点号在本协议里当分隔符用。"""
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
    text = "".join(char for char in _clip(raw, 32) if char in allowed)
    return text or f"opt{index + 1}"


def task_payload(task: Mapping[str, Any], kind: str) -> Dict[str, Any]:
    """扩展对象的公共骨架：版本、任务号、存储状态、派生结果与留存模式。"""
    if kind not in TASK_KINDS:
        raise EcoCardError(f"未知任务卡片类型 {kind!r}：{list(TASK_KINDS)}")
    task_id = _clip(task.get("id"), 64)
    if not task_id:
        raise EcoCardError("任务卡片缺少 task_id")
    return {
        "schema": TASK_SCHEMA,
        "task_id": task_id,
        "status": _clip(task.get("status"), 32),
        "outcome": _clip(task.get("outcome"), 16),
        "kind": kind,
        "retention_mode": _clip(task.get("retention_mode"), 32),
    }


def progress_payload(progress: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    source = progress if isinstance(progress, Mapping) else {}
    total = _int(source.get("total"), minimum=0, maximum=10000)
    step = _int(source.get("step"), minimum=0, maximum=10000)
    percent = _int(source.get("percent"), minimum=0, maximum=100)
    if not percent and total > 0:
        percent = min(100, int(round(step * 100.0 / total)))
    return {
        "step": step,
        "total": total,
        "percent": percent,
        "label": _clip(source.get("label"), LABEL_MAX_CHARS),
    }


def result_payload(
    summary: str = "", *, latency_ms: float = 0.0, task: Optional[Mapping[str, Any]] = None
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "summary": _clip(summary, SUMMARY_MAX_CHARS),
        "latency_ms": round(float(latency_ms or 0.0), 3),
    }
    if task is not None:
        payload["outcome"] = _clip(task.get("outcome"), 16)
        payload["retention_mode"] = _clip(task.get("retention_mode"), 32)
    return payload


def _agent_status(status: str, kind: str) -> str:
    """把 Studio 的 11 态任务映射到客户端认的 5 态。

    审批/选择卡停在 ``awaiting_user``，客户端才显示可点的批准/选项；结果卡在
    ``workspace_cleanup`` 仍算完成，因为对用户来说任务已经产出结果。
    """
    value = _clip(status, 32)
    if value == "awaiting_user":
        return "awaiting_approval"
    if value in ("completed", "workspace_cleanup"):
        return "completed"
    if value in ("failed", "refused"):
        return "failed"
    if value == "cancelled":
        return "cancelled"
    if kind == "result":
        return "completed"
    return "running"


def _agent_permissions(scope: str) -> List[str]:
    """审批范围是 ``isolation=… retention=… files=…`` 的 spec 串，拆成客户端列表。

    客户端每个权限项上限 120 字符、最多 12 项；一个 240 字符的整串会被整张卡拒绝。
    """
    items = [token[:AGENT_MAX_PERMISSION_CHARS] for token in _clip(scope, SCOPE_MAX_CHARS).split() if token]
    return items[:AGENT_MAX_PERMISSIONS]


def agent_task_text(card: Mapping[str, Any], extension: Mapping[str, Any]) -> str:
    """把 ECO 卡片映射成客户端 ``popopx.agent.task.v1`` 的一行。

    只映射客户端有语义的字段；缺省字段省略而不是填默认值，跟 Swift 的 canonical body
    一致。返回单行（JSON 内部的换行已被转义），上层把它接在 ECO 帧后面。
    """
    task_id = _clip(extension.get("task_id"), 64)
    if not _AGENT_ID_RE.match(task_id):
        raise EcoCardError(f"agent task id 非法：{task_id!r}")
    kind = _clip(extension.get("kind"), 16)
    if kind not in TASK_KINDS:
        raise EcoCardError(f"未知 agent 卡片类型 {kind!r}")
    title = _clip(card.get("title"), AGENT_MAX_TITLE_CHARS)
    if not title:
        raise EcoCardError("agent 卡片缺少标题")
    payload: Dict[str, Any] = {
        "schema": TASK_SCHEMA,
        "task": task_id,
        "kind": kind,
        "status": _agent_status(str(extension.get("status") or ""), kind),
        "title": title,
    }
    detail = _clip(card.get("body"), AGENT_MAX_DETAIL_CHARS)
    if detail:
        payload["detail"] = detail
    if _clip(extension.get("retention_mode"), 32) == "zero_retention":
        payload["retention"] = "zero"
    if kind == "progress":
        progress = extension.get("progress") if isinstance(extension.get("progress"), Mapping) else {}
        payload["percent"] = str(_int(progress.get("percent"), minimum=0, maximum=100))
    elif kind == "approval":
        approval = extension.get("approval") if isinstance(extension.get("approval"), Mapping) else {}
        permissions = _agent_permissions(str(approval.get("scope") or ""))
        if permissions:
            payload["permissions"] = permissions
    elif kind == "choice":
        choice = extension.get("choice") if isinstance(extension.get("choice"), Mapping) else {}
        options = choice.get("options") if isinstance(choice.get("options"), list) else []
        built = []
        seen = set()
        for raw in options[:CHOICE_MAX_OPTIONS]:
            if not isinstance(raw, Mapping):
                continue
            choice_id = _clip(raw.get("id"), 64)
            label = _clip(raw.get("label"), AGENT_MAX_CHOICE_LABEL_CHARS)
            if not _AGENT_ID_RE.match(choice_id) or not label or choice_id in seen:
                continue
            seen.add(choice_id)
            built.append({"id": choice_id, "label": label})
        if built:
            payload["choices"] = built
    elif kind == "result":
        result = extension.get("result") if isinstance(extension.get("result"), Mapping) else {}
        summary = _clip(result.get("summary"), AGENT_MAX_RESULT_CHARS)
        if summary:
            payload["result"] = summary
    line = AGENT_MARKER + AGENT_SCHEMA_VERSION + "::" + json.dumps(
        payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True
    )
    if len(line) > AGENT_MAX_LINE_CHARS:
        raise EcoCardError(f"agent 行 {len(line)} 字符，超过客户端 {AGENT_MAX_LINE_CHARS} 上限")
    return line


def _frame(
    card: Mapping[str, Any],
    extension: Mapping[str, Any],
    *,
    update: bool = False,
    visible_text: str = "",
) -> str:
    payload: Dict[str, Any] = {"t": "sc", "m": "u" if update else "c", "card": dict(card)}
    payload["task"] = dict(extension)
    # 客户端规定更新帧必须独占整条消息：在旧卡片上改字会留下两条对不上的气泡。
    eco_frame = encode_frame(payload, visible_text=None if update else (visible_text or None))
    # 第二行给新客户端；旧客户端从末尾按空白回找时跳过它，仍解析第一行的 ECO 卡片。
    return eco_frame + "\n" + agent_task_text(card, extension)


def _fields(fields: Optional[Sequence[Mapping[str, Any]]]) -> Optional[List[Dict[str, Any]]]:
    return [dict(field) for field in fields] if fields else None


def task_progress_card(
    task: Mapping[str, Any],
    *,
    title: str,
    body: str = "",
    fields: Optional[Sequence[Mapping[str, Any]]] = None,
    progress: Optional[Mapping[str, Any]] = None,
    card_id: str = "",
    visible_text: str = "",
) -> Tuple[Dict[str, Any], str]:
    """进度卡：``task.progress`` 给客户端画进度条，``fields`` 是给旧客户端的本地化兜底。"""
    extension = task_payload(task, "progress")
    extension["progress"] = progress_payload(progress)
    card = build_card(
        card_id or new_card_id("ppxtk"),
        title,
        style="standard",
        body=body,
        fields=_fields(fields),
    )
    return card, _frame(card, extension, visible_text=visible_text or body)


def task_approval_card(
    task: Mapping[str, Any],
    *,
    title: str,
    body: str = "",
    fields: Optional[Sequence[Mapping[str, Any]]] = None,
    scope: str = "",
    approve_label: str,
    reject_label: str,
    ttl_seconds: float = 1800.0,
    card_id: str = "",
    visible_text: str = "",
) -> Tuple[Dict[str, Any], str]:
    """审批卡：把**权限范围**写进 ``task.approval.scope``，批准按钮才允许续跑。"""
    extension = task_payload(task, "approval")
    task_id = str(extension["task_id"])
    extension["approval"] = {
        "scope": _clip(scope, SCOPE_MAX_CHARS),
        "approve": callback_for(CALLBACK_APPROVE, task_id),
        "reject": callback_for(CALLBACK_DECLINE, task_id),
    }
    ttl = max(30.0, float(ttl_seconds))
    card = build_card(
        card_id or new_card_id("ppxtk"),
        title,
        style="security",
        body=body,
        fields=_fields(fields),
        actions=[
            {
                "action_id": "approve",
                "title": approve_label,
                "kind": "callback",
                "style": "primary",
                "payload": extension["approval"]["approve"],
            },
            {
                "action_id": "reject",
                "title": reject_label,
                "kind": "callback",
                "style": "destructive",
                "payload": extension["approval"]["reject"],
            },
        ],
        expires_at_ms=now_ms() + int(ttl * 1000),
    )
    return card, _frame(card, extension, visible_text=visible_text or body)


def task_choice_card(
    task: Mapping[str, Any],
    *,
    title: str,
    body: str = "",
    question: str = "",
    options: Sequence[Mapping[str, Any]],
    multi: bool = False,
    fields: Optional[Sequence[Mapping[str, Any]]] = None,
    card_id: str = "",
    visible_text: str = "",
) -> Tuple[Dict[str, Any], str]:
    """多选/单选卡：每个选项一个 ``ppxalt_<task_id>.<option>`` 回执，最多 4 个（按钮上限）。"""
    extension = task_payload(task, "choice")
    task_id = str(extension["task_id"])
    wanted = list(options or [])
    if not wanted:
        raise EcoCardError("选择卡至少要一个选项")
    if len(wanted) > CHOICE_MAX_OPTIONS:
        raise EcoCardError(f"选择卡选项 {len(wanted)} 个，超过按钮上限 {CHOICE_MAX_OPTIONS}")
    built: List[Dict[str, str]] = []
    actions: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for index, raw in enumerate(wanted):
        option_id = _option_id(raw.get("id"), index)
        if option_id in seen:
            raise EcoCardError(f"选项 id 重复：{option_id}")
        seen.add(option_id)
        label = _clip(raw.get("label") or raw.get("title"), LABEL_MAX_CHARS)
        if not label:
            raise EcoCardError(f"选项 {option_id} 缺少文案")
        built.append({"id": option_id, "label": label})
        actions.append(
            build_action(
                action_id=option_id,
                title=label,
                kind="callback",
                style="secondary",
                payload=callback_for(CALLBACK_ALT, f"{task_id}.{option_id}"),
            )
        )
    extension["choice"] = {
        "question": _clip(question or body, QUESTION_MAX_CHARS),
        "options": built,
        "multi": bool(multi),
    }
    card = build_card(
        card_id or new_card_id("ppxtk"),
        title,
        style="standard",
        body=body,
        fields=_fields(fields),
        actions=actions,
    )
    return card, _frame(card, extension, visible_text=visible_text or body)


def task_result_card(
    task: Mapping[str, Any],
    *,
    title: str,
    body: str = "",
    summary: str = "",
    fields: Optional[Sequence[Mapping[str, Any]]] = None,
    latency_ms: float = 0.0,
    card_id: str = "",
    update: bool = False,
    visible_text: str = "",
) -> Tuple[Dict[str, Any], str]:
    """结果卡：``task.result`` 带摘要、耗时、结果与留存标签；``update=True`` 就地改写审批卡。"""
    extension = task_payload(task, "result")
    extension["result"] = result_payload(summary, latency_ms=latency_ms, task=task)
    card = build_card(
        card_id or new_card_id("ppxtk"),
        title,
        style="standard",
        body=body,
        fields=_fields(fields),
    )
    return card, _frame(card, extension, update=update, visible_text=visible_text or body)


def is_agent_receipt_text(text: Any) -> bool:
    """渲染抑制/路由用的整行判定：只有以回执 marker 开头的消息才进签名校验。"""
    return isinstance(text, str) and text.strip().startswith(AGENT_RECEIPT_MARKER)


def parse_agent_receipt(text: Any) -> Optional[Dict[str, str]]:
    """解析 ``::POPOPX_AGENT_RCPT::v1::<envelope>``，只做形状校验，不验签。

    与 Swift ``PopopxAgentReceiptWire.parseReceipt`` 逐字段对齐：未知 extra key 忽略，
    ``choose`` 必须带合法 choice，``approve``/``deny`` 必须为空 choice。
    """
    if not isinstance(text, str):
        return None
    trimmed = text.strip()
    if not trimmed.startswith(AGENT_RECEIPT_MARKER) or len(trimmed) > AGENT_RECEIPT_MAX_CHARS:
        return None
    after = trimmed[len(AGENT_RECEIPT_MARKER):]
    prefix = AGENT_SCHEMA_VERSION + "::"
    if not after.startswith(prefix):
        return None
    body = after[len(prefix):]
    if not body:
        return None
    try:
        root = json.loads(body)
    except (TypeError, ValueError):
        return None
    if not isinstance(root, Mapping) or root.get("schema") != AGENT_RECEIPT_SCHEMA:
        return None
    task_id = root.get("task")
    decision = root.get("decision")
    choice = root.get("choice")
    at = root.get("at")
    public_key = root.get("key")
    signature = root.get("sig")
    if not isinstance(task_id, str) or not _AGENT_ID_RE.match(task_id):
        return None
    if decision not in AGENT_RECEIPT_DECISIONS:
        return None
    if not isinstance(choice, str) or not isinstance(at, str) or not (1 <= len(at) <= 40):
        return None
    if decision == "choose":
        if not _AGENT_ID_RE.match(choice):
            return None
    elif choice:
        return None
    if not isinstance(public_key, str) or not public_key or not isinstance(signature, str) or not signature:
        return None
    return {
        "task": task_id,
        "decision": decision,
        "choice": choice,
        "at": at,
        "key": public_key,
        "sig": signature,
    }


def _b64url_decode(value: str) -> Optional[bytes]:
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (TypeError, ValueError):
        return None


def canonical_receipt_body(receipt: Mapping[str, str]) -> bytes:
    """Swift ``PopopxAgentReceiptWire.canonicalBody`` 的同一份字节。

    六个键按固定顺序、无空白；``sig`` 不在签名体内。
    """
    body = {
        "at": receipt["at"],
        "choice": receipt["choice"],
        "decision": receipt["decision"],
        "key": receipt["key"],
        "schema": AGENT_RECEIPT_SCHEMA,
        "task": receipt["task"],
    }
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def verify_agent_receipt(receipt: Mapping[str, str]) -> bool:
    """Ed25519 验签；任何形状/依赖错误一律返回 False（fail closed）。"""
    public_key = _b64url_decode(str(receipt.get("key") or ""))
    signature = _b64url_decode(str(receipt.get("sig") or ""))
    if public_key is None or len(public_key) != 32 or signature is None or len(signature) != 64:
        return False
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        Ed25519PublicKey.from_public_bytes(public_key).verify(
            signature, canonical_receipt_body(receipt)
        )
        return True
    except Exception:  # noqa: BLE001 - 验签失败/依赖缺失都是 False，绝不半信半疑
        return False


__all__ = (
    "AGENT_MARKER",
    "AGENT_RECEIPT_MARKER",
    "AGENT_SCHEMA_VERSION",
    "CHOICE_MAX_OPTIONS",
    "TASK_KINDS",
    "TASK_SCHEMA",
    "agent_task_text",
    "canonical_receipt_body",
    "is_agent_receipt_text",
    "parse_agent_receipt",
    "progress_payload",
    "result_payload",
    "task_approval_card",
    "task_choice_card",
    "task_payload",
    "task_progress_card",
    "task_result_card",
    "verify_agent_receipt",
)
