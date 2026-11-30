"""按 ``correlation_id`` 聚合一次会话的回放视图。

回放只读账本里**已经消毒过**的投影，不重放原始消息、不重跑工具、不重新解密任何
凭据：输入摘要 → 模型轮次 → 工具验权决定 → 审批回执状态 → 消毒后的工具输出 →
最终交付物 SHA-256。所有字符串都再过一遍形状脱敏；哈希字段按键名保留原值，避免
``redact_text`` 的「超长十六进制」规则把交付物摘要一起抹掉。

JSON 导出就是本接口本身：``?download=1`` 时加 ``Content-Disposition`` 附件头，
内容与在线视图逐字节相同。密钥、Authorization、``sk-…`` 与密文封套都不会出现。
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from typing import Any, Dict, Iterable, List, Mapping, Optional

from fastapi import Depends, Request
from fastapi.responses import JSONResponse

from .database import Database
from .field_crypto import MASK_PREFIX, is_secret_key, mask_secret, redact_text

REPLAY_SCHEMA = "popopx.session.replay.v1"
MAX_REPLAY_LIMIT = 2000
MAX_TEXT = 4000
_CORRELATION_RE = re.compile(r"^[A-Za-z0-9._:-]{1,96}$")
_DIGEST_KEYS = {
    "digest",
    "sha256",
    "sha256sum",
    "manifest_sha256",
    "final_digest",
    "checksum",
}
_HEX_RE = re.compile(r"^[0-9a-fA-F]{32,128}$")


def _is_digest_key(key: Any) -> bool:
    return str(key or "").strip().lower() in _DIGEST_KEYS


def _safe(value: Any, *, key: str = "", depth: int = 0) -> Any:
    """递归脱敏；``key`` 是摘要键时保留纯十六进制摘要。"""
    if depth > 12:
        return MASK_PREFIX
    if isinstance(value, Mapping):
        out: Dict[str, Any] = {}
        for name, item in value.items():
            label = str(name)
            if is_secret_key(label) and item not in (None, ""):
                out[label] = mask_secret(item) if isinstance(item, str) else MASK_PREFIX
            else:
                out[label] = _safe(item, key=label, depth=depth + 1)
        return out
    if isinstance(value, (list, tuple)):
        return [_safe(item, depth=depth + 1) for item in value]
    if isinstance(value, str):
        text = value
        if _is_digest_key(key) and _HEX_RE.match(text.strip()):
            return text.strip()
        return redact_text(text)
    return value


def _text(value: Any, limit: int = MAX_TEXT) -> str:
    return redact_text(str(value if value is not None else ""))[:limit]


def _digest(value: Any) -> str:
    if isinstance(value, str):
        body = value.encode("utf-8")
    else:
        body = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(body).hexdigest()


def _event_view(event: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "seq": int(event.get("seq") or 0),
        "kind": str(event.get("kind") or ""),
        "tool": str(event.get("tool") or ""),
        "capability": str(event.get("capability") or ""),
        "reason": _text(event.get("reason"), 200),
        "digest": str(event.get("digest") or ""),
        "ts": float(event.get("ts") or 0.0),
        "payload": _safe(event.get("payload") or {}),
    }


def _run_view(
    run: Mapping[str, Any],
    events: Iterable[Mapping[str, Any]],
    *,
    approval: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    views = [_event_view(event) for event in events]
    turns = [view for view in views if view["kind"] == "model"]
    calls = [view for view in views if view["kind"] == "tool_call"]
    decisions = [view for view in views if view["kind"] == "decision"]
    approvals = [view for view in views if view["kind"] == "approval"]
    outputs = [view for view in views if view["kind"] == "tool_result"]
    errors = [view for view in views if view["kind"] == "error"]
    return {
        "run_id": str(run.get("id") or ""),
        "bot_id": str(run.get("bot_id") or ""),
        "status": str(run.get("status") or ""),
        "steps_used": int(run.get("steps_used") or 0),
        "max_steps": int(run.get("max_steps") or 0),
        "provider_id": str(run.get("provider_id") or ""),
        "model": str(run.get("model") or ""),
        "pending_request": str(run.get("pending_request") or ""),
        "final_digest": str(run.get("final_digest") or ""),
        "error": _text(run.get("error"), 200),
        "objective": _text(run.get("objective"), 2000),
        "approval": _safe(dict(approval)) if approval else None,
        "created_at": float(run.get("created_at") or 0.0),
        "updated_at": float(run.get("updated_at") or 0.0),
        "turns": turns,
        "tool_calls": calls,
        "decisions": decisions,
        "approvals": approvals,
        "tool_outputs": outputs,
        "errors": errors,
        "events": views,
    }


def _task_view(task: Mapping[str, Any]) -> Dict[str, Any]:
    args = task.get("args") if isinstance(task.get("args"), Mapping) else {}
    result = task.get("result") if isinstance(task.get("result"), Mapping) else {}
    preview = ""
    if result:
        preview = _text(json.dumps(result, ensure_ascii=False, sort_keys=True, default=str), 600)
    return {
        "task_id": str(task.get("id") or ""),
        "parent_id": str(task.get("parent_id") or ""),
        "origin_bot_id": str(task.get("origin_bot_id") or ""),
        "target_bot_id": str(task.get("target_bot_id") or ""),
        "capability": str(task.get("capability") or ""),
        "status": str(task.get("status") or ""),
        "outcome": str(task.get("outcome") or ""),
        "error_code": _text(task.get("error_code"), 120),
        "detail": _text(task.get("detail"), 600),
        "approval_required": bool(task.get("approval_required")),
        "hops": int(task.get("hops") or 1),
        "created_at": float(task.get("created_at") or 0.0),
        "started_at": float(task.get("started_at") or 0.0),
        "finished_at": float(task.get("finished_at") or 0.0),
        "latency_ms": float(task.get("latency_ms") or 0.0),
        "input": {
            "objective": _text(args.get("objective") or args.get("prompt") or "", 1000),
            "keys": sorted(str(key) for key in args),
            "digest": _digest(args) if args else "",
        },
        "result_preview": preview,
    }


def _audit_view(row: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "id": int(row.get("id") or 0),
        "ts": float(row.get("ts") or 0.0),
        "stage": str(row.get("stage") or ""),
        "event": str(row.get("event") or ""),
        "level": str(row.get("level") or ""),
        "bot_id": str(row.get("bot_id") or ""),
        "proposal_id": str(row.get("proposal_id") or ""),
        "negotiation_id": str(row.get("negotiation_id") or ""),
        "link_id": str(row.get("link_id") or ""),
        "detail": _text(row.get("detail"), 1000),
        "latency_ms": float(row.get("latency_ms") or 0.0),
        "data": _safe(row.get("data") or {}),
    }


def _deliverables_from_audits(audits: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    seen = set()
    for row in audits:
        data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
        task_id = str(data.get("task_id") or "")
        manifest = str(data.get("manifest_sha256") or "")
        if manifest and _HEX_RE.match(manifest) and ("manifest", manifest) not in seen:
            seen.add(("manifest", manifest))
            found.append({
                "source": "manifest",
                "task_id": task_id,
                "name": "MANIFEST",
                "size_bytes": int(data.get("total_bytes") or 0),
                "sha256": manifest,
            })
        for item in data.get("files") or ():
            if not isinstance(item, Mapping):
                continue
            sha = str(item.get("sha256") or "")
            if not _HEX_RE.match(sha) or ("file", sha) in seen:
                continue
            seen.add(("file", sha))
            found.append({
                "source": "file",
                "task_id": task_id,
                "name": _text(item.get("name"), 200),
                "size_bytes": int(item.get("size_bytes") or 0),
                "sha256": sha,
            })
    return found


def build_replay(
    db: Database,
    correlation_id: str,
    *,
    engine: Any = None,
    limit: int = 500,
) -> Optional[Dict[str, Any]]:
    correlation_id = str(correlation_id or "").strip()
    if not correlation_id or not _CORRELATION_RE.match(correlation_id):
        raise ValueError("correlation_id 只接受 1-96 位字母数字与 ._:-")
    limit = max(1, min(int(limit), MAX_REPLAY_LIMIT))
    tasks = db.list_tasks(correlation_id=correlation_id, limit=limit)
    audits = db.audit_replay(correlation_id, limit=limit)
    runs = db.list_tool_loop_runs(correlation_id=correlation_id, limit=limit)
    if not tasks and not audits and not runs:
        return None
    run_views: List[Dict[str, Any]] = []
    for run in runs:
        events = db.list_tool_loop_events(str(run.get("id") or ""))[:limit]
        approval = None
        pending = str(run.get("pending_request") or "")
        if pending and engine is not None:
            record = engine.broker.get(pending)
            if record is not None:
                approval = record.public()
        run_views.append(_run_view(run, events, approval=approval))
    task_views = [_task_view(task) for task in tasks]
    audit_views = [_audit_view(row) for row in audits]
    deliverables = _deliverables_from_audits(audits)
    for view in run_views:
        if view["final_digest"] and view["final_digest"] not in {
            item["sha256"] for item in deliverables
        }:
            deliverables.append({
                "source": "tool_loop",
                "task_id": "",
                "run_id": view["run_id"],
                "name": "final",
                "size_bytes": 0,
                "sha256": view["final_digest"],
            })
    timeline: List[Dict[str, Any]] = []
    for task in task_views:
        timeline.append({
            "ts": task["created_at"], "source": "task", "kind": task["status"],
            "ref": task["task_id"], "label": task["capability"],
        })
    for row in audit_views:
        timeline.append({
            "ts": row["ts"], "source": "audit", "kind": row["event"],
            "ref": row["proposal_id"] or row["negotiation_id"], "label": row["stage"],
        })
    for run in run_views:
        for event in run["events"]:
            timeline.append({
                "ts": event["ts"], "source": "tool_loop", "kind": event["kind"],
                "ref": run["run_id"], "label": event["tool"] or event["reason"],
            })
    timeline.sort(key=lambda item: (float(item.get("ts") or 0.0), item.get("source", "")))
    approvals = [item for run in run_views for item in run["approvals"]]
    denied = sum(1 for run in run_views if run["status"] == "denied")
    denied += sum(1 for item in approvals if item.get("reason") == "deny")
    summary = {
        "tasks": len(task_views),
        "tool_runs": len(run_views),
        "model_turns": sum(len(run["turns"]) for run in run_views),
        "tool_calls": sum(len(run["tool_calls"]) for run in run_views),
        "decisions": sum(len(run["decisions"]) for run in run_views),
        "approvals": len(approvals),
        "denied": denied,
        "tool_outputs": sum(len(run["tool_outputs"]) for run in run_views),
        "deliverables": len(deliverables),
        "audit_events": len(audit_views),
    }
    return {
        "schema": REPLAY_SCHEMA,
        "correlation_id": correlation_id,
        "generated_at": time.time(),
        "summary": summary,
        "tasks": task_views,
        "tool_runs": run_views,
        "audit": audit_views,
        "deliverables": deliverables,
        "timeline": timeline[: limit * 4],
    }


def add_replay_routes(app: Any) -> None:
    from .main import fail, ok, require_admin, stack_of  # noqa: PLC0415

    @app.get("/api/admin/tasks/{correlation_id}/replay")
    async def task_replay(request: Request, correlation_id: str, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        engine = getattr(stack, "tool_loop", None)
        try:
            payload = build_replay(
                stack.db,
                correlation_id,
                engine=engine,
                limit=int(request.query_params.get("limit", "500") or 500),
            )
        except ValueError as exc:
            return fail(400, str(exc))
        if payload is None:
            return fail(404, "没有找到该 correlation_id 的任务、工具循环或审计记录")
        if request.query_params.get("download") in ("1", "true", "yes"):
            return JSONResponse(
                content=payload,
                media_type="application/json",
                headers={
                    "Content-Disposition": (
                        f'attachment; filename="replay-{payload["correlation_id"]}.json"'
                    )
                },
            )
        return ok(payload)


__all__ = ("REPLAY_SCHEMA", "add_replay_routes", "build_replay")
