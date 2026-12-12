"""Operations Center：六个只读面板 + 端到端 trace 查询 + ``/ops`` 页面。

面板只输出聚合计数、状态与标识符；payload、请求正文、Secret 明文、令牌
一概不出现。``trace`` 沿 ``trace_id`` / ``task_id`` / ``correlation_id`` /
``job_id`` / ``run_id`` 把任务、派发作业、事件、工作流运行与节点串成时间线。

``add_ops_routes`` 只注册在管理端：页面外壳不带任何数据，数据接口全部走
``require_admin``。探测适配器是显式动作，不做后台轮询。
"""

from __future__ import annotations

import json
import secrets
import time
from typing import Any, Dict, List, Mapping, Optional

from fastapi import Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse

from . import admin_audit
from .auto_update import UpdateError

PANELS = (
    "bot_fleet",
    "workflow_monitor",
    "task_center",
    "integration_center",
    "security_center",
    "resource_center",
)


def _count(db: Any, sql: str, params: tuple = ()) -> int:
    with db._lock:
        row = db.conn.execute(sql, params).fetchone()
    return int(row[0] if row is not None else 0)


def _rows(db: Any, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
    with db._lock:
        return [dict(row) for row in db.conn.execute(sql, params).fetchall()]


def _active_workflow_runs(db: Any) -> int:
    """未落定的运行（含待审批）都算活跃；查询失败按 1 处理，失败关闭。"""
    try:
        return _count(
            db,
            "SELECT COUNT(*) FROM workflow_run_records "
            "WHERE status IN ('queued','running','awaiting_approval')",
        )
    except Exception:  # noqa: BLE001
        return 1


def _task_summary(task: Mapping[str, Any]) -> Dict[str, Any]:
    """任务摘要：标识符 + 状态，绝不带 request/result 正文。"""
    keys = (
        "task_id", "channel", "capability", "status", "approval_required",
        "owner_identity", "target", "error_code", "expires_at",
        "created_at", "updated_at", "approved_at", "dispatched_at",
        "accepted_at", "finished_at",
    )
    return {key: task.get(key) for key in keys}


class OperationsCenter:
    """把 runtime/worker/workflow/tools/adapters 的只读视图拼成六面板。"""

    def __init__(self, stack: Any) -> None:
        self.stack = stack

    # ------------------------------------------------------------ panels
    def panels(self) -> Dict[str, Any]:
        return {name: self.panel(name) for name in PANELS}

    def panel(self, name: str) -> Dict[str, Any]:
        if name not in PANELS:
            raise KeyError(name)
        method = getattr(self, f"_panel_{name}")
        return method()

    # -------------------------------------------------------- bot fleet
    def _panel_bot_fleet(self) -> Dict[str, Any]:
        db = self.stack.db
        bots = db.list_bots() if hasattr(db, "list_bots") else []
        per_bot: Dict[str, Dict[str, int]] = {}
        for row in _rows(
            db,
            "SELECT bot_id, status, COUNT(*) AS count FROM dispatch_jobs "
            "WHERE bot_id != '' GROUP BY bot_id, status",
        ):
            per_bot.setdefault(str(row["bot_id"]), {})[str(row["status"])] = int(row["count"])
        grants: Dict[str, int] = {}
        for row in _rows(
            db,
            "SELECT bot_id, COUNT(*) AS count FROM bot_tool_grants WHERE enabled = 1 GROUP BY bot_id",
        ):
            grants[str(row["bot_id"])] = int(row["count"])
        def _bot_id(bot: Mapping[str, Any]) -> str:
            return str(bot.get("id") or bot.get("bot_id") or "")

        return {
            "summary": db.bot_summary(),
            "bots": [
                {
                    "bot_id": _bot_id(bot),
                    "name": str(bot.get("name") or ""),
                    "status": str(bot.get("status") or ""),
                    "tool_grants": grants.get(_bot_id(bot), 0),
                    "dispatch_jobs": per_bot.get(_bot_id(bot), {}),
                }
                for bot in bots
            ],
            "isolation": {
                "per_bot_tool_grants": sum(grants.values()),
                "bots_with_grants": len(grants),
                "note": "权限只按 bot_id 精确匹配；没有跨 Bot 的隐式继承。",
            },
        }

    # --------------------------------------------------- workflow monitor
    def _panel_workflow_monitor(self) -> Dict[str, Any]:
        db = self.stack.db
        statuses = {row["status"]: int(row["count"]) for row in _rows(
            db, "SELECT status, COUNT(*) AS count FROM workflow_run_records GROUP BY status"
        )}
        awaiting = [
            {
                "run_id": row["run_id"],
                "workflow_id": row["workflow_id"],
                "version": int(row["version"]),
                "trace_id": row["trace_id"],
                "created_at": row["created_at"],
            }
            for row in _rows(
                db,
                "SELECT run_id, workflow_id, version, trace_id, created_at "
                "FROM workflow_run_records WHERE status = 'awaiting_approval' "
                "ORDER BY updated_at DESC LIMIT 20",
            )
        ]
        recent = []
        workflows = getattr(self.stack, "workflows", None)
        if workflows is not None:
            recent = [
                {
                    "run_id": run["run_id"],
                    "workflow_id": run["workflow_id"],
                    "version": run["version"],
                    "status": run["status"],
                    "trace_id": run["trace_id"],
                    "error_code": run.get("error_code") or "",
                    "created_at": run["created_at"],
                    "updated_at": run.get("updated_at") or 0,
                }
                for run in workflows.runs(limit=20)
            ]
        drafts = _count(db, "SELECT COUNT(*) FROM workflow_drafts")
        published = _count(
            db, "SELECT COUNT(DISTINCT workflow_id) FROM workflow_versions_v2 WHERE status = 'published'"
        )
        return {
            "runs_by_status": statuses,
            "drafts": drafts,
            "published_workflows": published,
            "awaiting_approval": awaiting,
            "recent_runs": recent,
        }

    # -------------------------------------------------------- task center
    def _panel_task_center(self) -> Dict[str, Any]:
        taskbus = getattr(self.stack, "taskbus", None)
        runtime = getattr(self.stack, "task_runtime", None)
        worker = getattr(self.stack, "dispatch_worker", None)
        stats = taskbus.stats() if taskbus is not None else {}
        runtime_stats = runtime.stats() if runtime is not None else {}
        recent = []
        if taskbus is not None:
            recent = [_task_summary(task) for task in taskbus.list(limit=20)]
        dead = runtime.dead_letters(limit=10) if runtime is not None else []
        return {
            "lifecycle": stats,
            "runtime": runtime_stats,
            "worker": worker.status() if worker is not None else {"running": False},
            "recent_tasks": recent,
            "dead_letters": [
                {
                    "job_id": row.get("job_id"),
                    "task_id": row.get("task_id"),
                    "executor_kind": row.get("executor_kind"),
                    "attempts": row.get("attempts"),
                    "max_attempts": row.get("max_attempts"),
                    "last_error": row.get("last_error"),
                    "dead_at": row.get("dead_at"),
                }
                for row in dead
            ],
        }

    # --------------------------------------------------- integration center
    def _panel_integration_center(self) -> Dict[str, Any]:
        hub = getattr(self.stack, "adapters", None)
        pap = getattr(self.stack, "pap", None)
        runtime = getattr(self.stack, "task_runtime", None)
        pap_status: Dict[str, Any] = {}
        if pap is not None:
            try:
                pap_status = pap.status()
            except Exception as exc:  # noqa: BLE001 - 状态面板不能因单通道失败而空白
                pap_status = {"ok": False, "error": type(exc).__name__}
        return {
            "adapters": hub.status() if hub is not None else {"adapters": {}},
            "pap": pap_status,
            "executors": runtime.stats() if runtime is not None else {},
        }

    # ------------------------------------------------------ security center
    def _panel_security_center(self) -> Dict[str, Any]:
        db = self.stack.db
        taskbus = getattr(self.stack, "taskbus", None)
        approvals = {"granted": 0, "consumed": 0, "revoked": 0, "expired": 0}
        if taskbus is not None:
            approvals = dict(taskbus.stats().get("approvals") or approvals)
        audit = [
            {
                "action": row.get("action"),
                "bot_id": row.get("bot_id") or "",
                "target": row.get("target") or "",
                "ts": row.get("ts"),
                "actor": row.get("actor") or "",
            }
            for row in db.list_admin_audit(limit=20)
        ]
        denied = _count(
            db, "SELECT COUNT(*) FROM admin_audit_logs WHERE action LIKE '%.denied' OR action LIKE '%denied%'"
        )
        updater = getattr(self.stack, "signed_updates", None)
        signatures: Dict[str, Any] = {"enabled": False, "keys": 0, "fingerprints": []}
        if updater is not None:
            try:
                status = updater.status()
                signatures = {
                    "enabled": bool(status.get("enabled")),
                    "keys": int(status.get("keys") or 0),
                    "key_source": status.get("key_source") or "none",
                    "fingerprints": list(status.get("key_fingerprints") or []),
                    "policy": status.get("policy") or "manual",
                    "journal_phase": status.get("journal_phase") or "",
                }
            except Exception as exc:  # noqa: BLE001 - 安全面板不能因更新状态异常而空白
                signatures = {"enabled": False, "error": type(exc).__name__}
        return {
            "approvals": approvals,
            "tool_grants": _count(db, "SELECT COUNT(*) FROM bot_tool_grants"),
            "secrets": _count(db, "SELECT COUNT(*) FROM bot_secrets"),
            "nonces": _count(db, "SELECT COUNT(*) FROM task_nonces"),
            "denied_events": denied,
            "signed_update": signatures,
            "recent_audit": audit,
            "note": "审计只记录动作、目标与结果码；无令牌、正文或 Secret 明文。",
        }

    # ------------------------------------------------------ resource center
    def _panel_resource_center(self) -> Dict[str, Any]:
        db = self.stack.db
        now = float(time.time())
        worker = getattr(self.stack, "dispatch_worker", None)
        updater = getattr(self.stack, "signed_updates", None)
        updates: Dict[str, Any] = {"enabled": False}
        if updater is not None:
            try:
                updates = updater.status()
            except Exception as exc:  # noqa: BLE001 - 资源面板不能因更新状态异常而空白
                updates = {"enabled": False, "error": type(exc).__name__}
        return {
            "jobs_by_status": {row["status"]: int(row["count"]) for row in _rows(
                db, "SELECT status, COUNT(*) AS count FROM dispatch_jobs GROUP BY status"
            )},
            "workflow_runs": _count(db, "SELECT COUNT(*) FROM workflow_run_records"),
            "workflow_run_nodes": _count(db, "SELECT COUNT(*) FROM workflow_run_nodes"),
            "tools_registered": _count(db, "SELECT COUNT(*) FROM tool_registry"),
            "usage_counters": _count(db, "SELECT COUNT(*) FROM bot_usage_counters"),
            "rate_hits": _count(db, "SELECT COUNT(*) FROM platform_rate_hits"),
            "guest_sessions_live": _count(
                db, "SELECT COUNT(*) FROM guest_session_bindings WHERE expires_at > ?", (now,)
            ),
            "pap_results": len(getattr(self.stack, "pap", None).results(limit=1000))
            if getattr(self.stack, "pap", None) is not None else 0,
            "worker_drain": worker.drain_status() if worker is not None else {"draining": False},
            "active_workflow_runs": _active_workflow_runs(db),
            "signed_update": updates,
        }

    # ------------------------------------------------------------- trace
    def trace(
        self,
        *,
        trace_id: str = "",
        task_id: str = "",
        correlation_id: str = "",
        job_id: str = "",
        run_id: str = "",
        limit: int = 50,
    ) -> Dict[str, Any]:
        """按任意一个标识符拉取时间线；只返回标识符/状态/时间戳/错误码。"""
        capped = max(1, min(int(limit), 200))
        db = self.stack.db
        tasks: Dict[str, Dict[str, Any]] = {}
        jobs: Dict[str, Dict[str, Any]] = {}
        runs: Dict[str, Dict[str, Any]] = {}

        def add_tasks_from_jobs(rows: List[Dict[str, Any]]) -> None:
            taskbus = getattr(self.stack, "taskbus", None)
            if taskbus is None:
                return
            for row in rows:
                tid = str(row.get("task_id") or "")
                if tid and tid not in tasks:
                    try:
                        tasks[tid] = _task_summary(taskbus.get(tid))
                    except Exception:  # noqa: BLE001 - 已删除/不存在就跳过
                        continue

        if job_id:
            for row in _rows(db, "SELECT * FROM dispatch_jobs WHERE job_id = ? LIMIT ?", (job_id, capped)):
                jobs[str(row["job_id"])] = row
        if task_id:
            for row in _rows(
                db, "SELECT * FROM dispatch_jobs WHERE task_id = ? ORDER BY created_at LIMIT ?",
                (task_id, capped),
            ):
                jobs[str(row["job_id"])] = row
        if trace_id:
            for row in _rows(
                db, "SELECT * FROM dispatch_jobs WHERE trace_id = ? ORDER BY created_at LIMIT ?",
                (trace_id, capped),
            ):
                jobs[str(row["job_id"])] = row
        if correlation_id:
            for row in _rows(
                db, "SELECT * FROM dispatch_jobs WHERE correlation_id = ? ORDER BY created_at LIMIT ?",
                (correlation_id, capped),
            ):
                jobs[str(row["job_id"])] = row
        if task_id:
            add_tasks_from_jobs([{"task_id": task_id}])
        add_tasks_from_jobs(list(jobs.values()))

        run_clauses = []
        run_params: List[Any] = []
        if run_id:
            run_clauses.append("run_id = ?")
            run_params.append(run_id)
        if trace_id:
            run_clauses.append("trace_id = ?")
            run_params.append(trace_id)
        if correlation_id:
            run_clauses.append("correlation_id = ?")
            run_params.append(correlation_id)
        if run_clauses:
            for row in _rows(
                db,
                "SELECT * FROM workflow_run_records WHERE " + " OR ".join(run_clauses)
                + " ORDER BY created_at LIMIT ?",
                tuple(run_params) + (capped,),
            ):
                runs[str(row["run_id"])] = row

        events: List[Dict[str, Any]] = []
        for key in list(jobs)[:capped]:
            events.extend(_rows(
                db,
                "SELECT job_id, task_id, event, detail, actor, ts FROM dispatch_events "
                "WHERE job_id = ? ORDER BY id LIMIT ?",
                (key, capped),
            ))
        nodes: List[Dict[str, Any]] = []
        for key in list(runs)[:capped]:
            nodes.extend(_rows(
                db,
                "SELECT run_id, node_id, attempt, status, executor, error_code, trace_id, "
                "started_at, finished_at FROM workflow_run_nodes WHERE run_id = ? "
                "ORDER BY started_at, node_id, attempt LIMIT ?",
                (key, capped),
            ))
        update_audit: List[Dict[str, Any]] = []
        update_journal: Dict[str, Any] = {}
        updater = getattr(self.stack, "signed_updates", None)
        if trace_id:
            update_audit = _rows(
                db,
                "SELECT action, target, detail, actor, ts FROM admin_audit_logs "
                "WHERE target = ? ORDER BY ts LIMIT ?",
                (("update:" + trace_id)[:64], capped),
            )
            if updater is not None:
                summary = updater.journal_summary()
                if summary.get("trace_id") == trace_id:
                    update_journal = summary

        timeline: List[Dict[str, Any]] = []
        for task in tasks.values():
            timeline.append({
                "kind": "task", "id": task["task_id"], "status": task["status"],
                "ts": task.get("updated_at") or task.get("created_at") or 0, "detail": task.get("error_code") or "",
            })
        for job in jobs.values():
            timeline.append({
                "kind": "dispatch_job", "id": job["job_id"], "task_id": job.get("task_id"),
                "status": job["status"], "ts": job.get("updated_at") or job.get("created_at") or 0,
                "detail": job.get("last_error") or "", "trace_id": job.get("trace_id") or "",
            })
        for event in events:
            timeline.append({
                "kind": "dispatch_event", "id": event.get("job_id"), "event": event.get("event"),
                "status": "", "ts": event.get("ts") or 0, "detail": event.get("detail") or "",
                "actor": event.get("actor") or "",
            })
        for run in runs.values():
            timeline.append({
                "kind": "workflow_run", "id": run["run_id"], "workflow_id": run["workflow_id"],
                "version": run["version"], "status": run["status"],
                "ts": run.get("updated_at") or run.get("created_at") or 0,
                "detail": run.get("error_code") or "", "trace_id": run.get("trace_id") or "",
            })
        for node in nodes:
            timeline.append({
                "kind": "workflow_node", "id": f"{node['run_id']}:{node['node_id']}:{node['attempt']}",
                "status": node["status"], "executor": node.get("executor") or "",
                "ts": node.get("finished_at") or node.get("started_at") or 0,
                "detail": node.get("error_code") or "", "trace_id": node.get("trace_id") or "",
            })
        for row in update_audit:
            timeline.append({
                "kind": "system_update", "id": row.get("target") or "", "event": row.get("action") or "",
                "status": "", "ts": row.get("ts") or 0, "detail": row.get("detail") or "",
                "actor": row.get("actor") or "", "trace_id": trace_id,
            })
        if update_journal:
            timeline.append({
                "kind": "system_update", "id": "journal", "event": update_journal.get("phase") or "",
                "status": update_journal.get("phase") or "",
                "ts": float(update_journal.get("updated_at_ms") or 0) / 1000.0,
                "detail": str(update_journal.get("to") or ""), "actor": "",
                "trace_id": trace_id,
            })
        timeline.sort(key=lambda item: float(item.get("ts") or 0))
        return {
            "query": {
                "trace_id": trace_id, "task_id": task_id, "correlation_id": correlation_id,
                "job_id": job_id, "run_id": run_id,
            },
            "tasks": [_task_summary(task) for task in tasks.values()],
            "jobs": [
                {
                    "job_id": job["job_id"], "task_id": job["task_id"],
                    "executor_kind": job["executor_kind"], "status": job["status"],
                    "attempts": job["attempts"], "max_attempts": job["max_attempts"],
                    "trace_id": job.get("trace_id") or "", "correlation_id": job.get("correlation_id") or "",
                    "last_error": job.get("last_error") or "", "created_at": job.get("created_at"),
                    "updated_at": job.get("updated_at"),
                }
                for job in jobs.values()
            ],
            "events": events,
            "runs": [
                {
                    "run_id": run["run_id"], "workflow_id": run["workflow_id"],
                    "version": run["version"], "status": run["status"],
                    "trace_id": run.get("trace_id") or "", "error_code": run.get("error_code") or "",
                    "created_at": run.get("created_at"), "updated_at": run.get("updated_at"),
                }
                for run in runs.values()
            ],
            "nodes": nodes,
            "updates": {"journal": update_journal, "audit": update_audit},
            "timeline": timeline,
        }

    # ------------------------------------------------------- 适配器动作
    async def probe_adapter(self, name: str) -> Dict[str, Any]:
        hub = getattr(self.stack, "adapters", None)
        if hub is None:
            raise KeyError(name)
        return await hub.probe(name)

    def toggle_adapter(self, name: str, enabled: bool, *, actor: str = "") -> Dict[str, Any]:
        hub = getattr(self.stack, "adapters", None)
        if hub is None:
            raise KeyError(name)
        from . import admin_audit

        status = hub.set_enabled(name, enabled)
        admin_audit.record(
            self.stack.db, "adapter.toggle", target=str(name),
            detail="enabled" if enabled else "disabled", actor=actor,
        )
        return status


# ------------------------------------------------------------------- 页面
def _page_html() -> str:
    panels = json.dumps(list(PANELS))
    panel_labels = json.dumps({
        "bot_fleet": "Bot Fleet",
        "workflow_monitor": "Workflow Monitor",
        "task_center": "Task Center",
        "integration_center": "Integration Center",
        "security_center": "Security Center",
        "resource_center": "Resource Center",
    }, ensure_ascii=False)
    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Operations Center · POPOPX Bot Studio</title>
<style>
:root { color-scheme: dark; --bg:#0b0d12; --card:#141822; --line:#232a38; --fg:#e7ebf3; --dim:#8b95a7; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; }
* { box-sizing: border-box; }
body { margin:0; font:14px/1.5 -apple-system, "SF Pro Text", "PingFang SC", sans-serif; background:var(--bg); color:var(--fg); }
header { display:flex; gap:12px; align-items:center; padding:14px 20px; border-bottom:1px solid var(--line); position:sticky; top:0; background:var(--bg); }
header h1 { font-size:16px; margin:0; font-weight:600; letter-spacing:.2px; }
header input { flex:0 0 280px; padding:7px 10px; border-radius:8px; border:1px solid var(--line); background:var(--card); color:var(--fg); }
header input:focus { outline:1px solid #3b82f6; }
main { padding:16px 20px 40px; display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:14px; }
section { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px; min-width:0; }
section h2 { font-size:13px; text-transform:uppercase; letter-spacing:.08em; color:var(--dim); margin:0 0 10px; }
pre { margin:0; font:12px/1.45 ui-monospace, "SF Mono", Menlo, monospace; white-space:pre-wrap; word-break:break-word; color:#c7d2e5; max-height:340px; overflow:auto; }
.badge { display:inline-block; padding:1px 8px; border-radius:999px; font-size:11px; border:1px solid var(--line); color:var(--dim); margin-left:8px; }
.badge.ok { color:var(--ok); border-color:var(--ok); }
.badge.bad { color:var(--bad); border-color:var(--bad); }
.trace { grid-column:1 / -1; }
.trace .row { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px; }
.trace input { padding:6px 9px; border-radius:8px; border:1px solid var(--line); background:var(--bg); color:var(--fg); width:200px; }
.trace button { padding:6px 14px; border-radius:8px; border:1px solid #3b82f6; background:#1d4ed8; color:#fff; cursor:pointer; }
.hint { color:var(--dim); font-size:12px; }
</style></head>
<body>
<header>
  <h1>Operations Center</h1>
  <input id="token" type="password" placeholder="STUDIO_ADMIN_TOKEN（仅存 sessionStorage）" autocomplete="off">
  <span id="state" class="badge">未连接</span>
  <span class="hint">只读聚合 · 无正文/密钥</span>
</header>
<main id="panels"></main>
<main><section class="trace"><h2>Trace</h2>
  <div class="row">
    <input id="trace_id" placeholder="trace_id">
    <input id="task_id" placeholder="task_id">
    <input id="job_id" placeholder="job_id">
    <input id="run_id" placeholder="run_id">
    <input id="correlation_id" placeholder="correlation_id">
    <button id="trace-go">查询时间线</button>
  </div>
  <pre id="trace-out">任意一个标识符即可串联任务、派发、事件与工作流。</pre>
</section></main>
<script>
const PANELS = __PANELS__;
const LABELS = __LABELS__;
const token = document.getElementById('token');
token.value = sessionStorage.getItem('opsToken') || '';
token.addEventListener('change', () => { sessionStorage.setItem('opsToken', token.value); refresh(); });
const state = document.getElementById('state');
function esc(value) { return String(value ?? ''); }
function badge(reachable) {
  const cls = reachable === 'ok' ? 'ok' : (reachable === 'failed' ? 'bad' : '');
  return '<span class="badge ' + cls + '">' + esc(reachable) + '</span>';
}
async function api(path) {
  const headers = { 'X-Studio-Token': token.value };
  const response = await fetch(path, { headers });
  if (!response.ok) throw new Error('HTTP ' + response.status);
  return response.json();
}
function renderIntegration(panel) {
  const lines = [];
  const hub = panel.adapters || {};
  lines.push('protocol ' + esc(hub.protocol_version || '-'));
  for (const [name, item] of Object.entries(hub.adapters || {})) {
    lines.push(name + '  enabled=' + esc(item.enabled) + '  configured=' + esc(item.configured) + '  reachable=' + esc(item.reachable) + '  proto=' + esc(item.protocol_version));
  }
  lines.push('');
  const pap = panel.pap || {};
  lines.push('pap enabled=' + esc(pap.enabled) + ' suite=' + esc(pap.suite && pap.suite.configured) + ' node=' + esc(pap.node && pap.node.configured));
  return lines.join('\\n');
}
async function refresh() {
  if (!token.value) { state.textContent = '需要令牌'; state.className = 'badge'; return; }
  try {
    const data = await api('/api/admin/ops/panels');
    state.textContent = '已连接'; state.className = 'badge ok';
    const host = document.getElementById('panels');
    host.innerHTML = '';
    for (const name of PANELS) {
      const section = document.createElement('section');
      section.innerHTML = '<h2>' + esc(LABELS[name] || name) + badge(name === 'integration_center' ? ((data[name].adapters || {}).adapters ? 'ok' : 'unknown') : 'ok') + '</h2>';
      const pre = document.createElement('pre');
      pre.textContent = name === 'integration_center' ? renderIntegration(data[name]) : JSON.stringify(data[name], null, 2);
      section.appendChild(pre);
      host.appendChild(section);
    }
  } catch (error) {
    state.textContent = String(error.message || error); state.className = 'badge bad';
  }
}
document.getElementById('trace-go').addEventListener('click', async () => {
  const params = new URLSearchParams();
  for (const key of ['trace_id','task_id','job_id','run_id','correlation_id']) {
    const value = document.getElementById(key).value.trim();
    if (value) params.set(key, value);
  }
  try {
    const data = await api('/api/admin/ops/trace?' + params.toString());
    document.getElementById('trace-out').textContent = JSON.stringify(data.timeline, null, 2);
  } catch (error) {
    document.getElementById('trace-out').textContent = String(error.message || error);
  }
});
refresh();
</script>
</body></html>""".replace("__PANELS__", panels).replace("__LABELS__", panel_labels)


# ------------------------------------------------------------------- 路由
def add_ops_routes(app: Any, require_admin: Any) -> None:
    def _center(request: Request) -> OperationsCenter:
        center = getattr(request.app.state.stack, "ops", None)
        if center is None:
            center = OperationsCenter(request.app.state.stack)
        return center

    def _updater(request: Request) -> Any:
        return getattr(request.app.state.stack, "signed_updates", None)

    def _worker(request: Request) -> Any:
        return getattr(request.app.state.stack, "dispatch_worker", None)

    async def _body(request: Request) -> Dict[str, Any]:
        try:
            payload = await request.json()
        except Exception:  # noqa: BLE001 - 非法 JSON 按空体处理
            return {}
        return dict(payload) if isinstance(payload, Mapping) else {}

    def _trace_id(value: Any = "") -> str:
        candidate = str(value or "").strip()
        if candidate and all(char.isalnum() or char in "-_.:" for char in candidate):
            return candidate[:48]
        return "upd-" + secrets.token_hex(8)

    def _audit(request: Request, action: str, trace: str, detail: str) -> None:
        admin_audit.record(
            request.app.state.stack.db,
            action,
            target=("update:" + trace)[:64],
            detail=str(detail)[:512],
            actor=str(getattr(request.state, "actor", "") or ""),
        )

    @app.get("/ops", include_in_schema=False)
    async def ops_page() -> Any:
        return HTMLResponse(_page_html())

    @app.get("/api/admin/ops/panels", include_in_schema=False)
    async def ops_panels(request: Request, panel: str = "", _settings: Any = Depends(require_admin)) -> Any:
        center = _center(request)
        try:
            if panel:
                return {"ok": True, "panel": panel, "data": center.panel(panel)}
            return {"ok": True, "panels": center.panels()}
        except KeyError:
            return JSONResponse({"ok": False, "error": "panel_unknown", "detail": panel}, status_code=404)

    @app.get("/api/admin/ops/trace", include_in_schema=False)
    async def ops_trace(
        request: Request,
        trace_id: str = "",
        task_id: str = "",
        correlation_id: str = "",
        job_id: str = "",
        run_id: str = "",
        limit: int = 50,
        _settings: Any = Depends(require_admin),
    ) -> Any:
        if not any((trace_id, task_id, correlation_id, job_id, run_id)):
            return JSONResponse(
                {"ok": False, "error": "identifier_required", "detail": "至少给一个标识符"},
                status_code=400,
            )
        return {
            "ok": True,
            "trace": _center(request).trace(
                trace_id=trace_id, task_id=task_id, correlation_id=correlation_id,
                job_id=job_id, run_id=run_id, limit=limit,
            ),
        }

    @app.get("/api/admin/ops/adapters", include_in_schema=False)
    async def ops_adapters(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        hub = getattr(request.app.state.stack, "adapters", None)
        return {"ok": True, "hub": hub.status() if hub is not None else {"adapters": {}}}

    @app.post("/api/admin/ops/adapters/probe", include_in_schema=False)
    async def ops_probe(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await request.json()
        except Exception:  # noqa: BLE001 - 非法 JSON 按空体处理
            body = {}
        name = str((body or {}).get("name") or "") if isinstance(body, Mapping) else ""
        try:
            return {"ok": True, "result": await _center(request).probe_adapter(name)}
        except KeyError:
            return JSONResponse({"ok": False, "error": "adapter_unknown", "detail": name}, status_code=404)

    @app.post("/api/admin/ops/adapters/toggle", include_in_schema=False)
    async def ops_toggle(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await request.json()
        except Exception:  # noqa: BLE001
            body = {}
        if not isinstance(body, Mapping):
            body = {}
        name = str(body.get("name") or "")
        enabled = bool(body.get("enabled"))
        actor = str(getattr(request.state, "actor", "") or "")
        try:
            return {"ok": True, "adapter": _center(request).toggle_adapter(name, enabled, actor=actor)}
        except KeyError:
            return JSONResponse({"ok": False, "error": "adapter_unknown", "detail": name}, status_code=404)

    # --------------------------------------------------------- 签名在线更新
    @app.get("/api/admin/ops/update/status", include_in_schema=False)
    async def ops_update_status(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        updater = _updater(request)
        if updater is None:
            return JSONResponse(
                {"ok": False, "error": "signed_update_unavailable", "detail": "签名更新组件未装配"},
                status_code=503,
            )
        worker = _worker(request)
        data = updater.status()
        data["worker_drain"] = worker.drain_status() if worker is not None else {"draining": False}
        data["active_workflow_runs"] = _active_workflow_runs(request.app.state.stack.db)
        return {"ok": True, "update": data}

    @app.post("/api/admin/ops/update/check", include_in_schema=False)
    async def ops_update_check(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        updater = _updater(request)
        if updater is None:
            return JSONResponse(
                {"ok": False, "error": "signed_update_unavailable", "detail": "签名更新组件未装配"},
                status_code=503,
            )
        body = await _body(request)
        trace = _trace_id(body.get("trace_id"))
        try:
            result = await updater.check()
        except UpdateError as exc:
            _audit(request, "self_update.check", trace, f"error={exc.code}")
            return JSONResponse({**exc.to_body(), "trace_id": trace}, status_code=exc.status_code)
        _audit(
            request,
            "self_update.check",
            trace,
            f"latest={result.get('latest')} decision={((result.get('decision') or {}).get('reason'))}",
        )
        return {"ok": True, "trace_id": trace, "check": result}

    @app.post("/api/admin/ops/update/drain", include_in_schema=False)
    async def ops_update_drain(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        worker = _worker(request)
        if worker is None:
            return JSONResponse(
                {"ok": False, "error": "dispatch_worker_unavailable", "detail": "派发 Worker 未装配"},
                status_code=503,
            )
        body = await _body(request)
        trace = _trace_id(body.get("trace_id"))
        try:
            timeout = float(body.get("timeout", getattr(_settings, "studio_update_grace_seconds", 30.0)))
        except (TypeError, ValueError):
            return JSONResponse({"ok": False, "error": "timeout_invalid", "detail": "timeout 必须是数字"}, status_code=400)
        if not 0.0 <= timeout <= 600.0:
            return JSONResponse({"ok": False, "error": "timeout_invalid", "detail": "timeout 超出 0–600 秒"}, status_code=400)
        result = await worker.enter_drain_mode(timeout=timeout)
        _audit(request, "self_update.drain", trace, f"drained={result.get('drained')} active={result.get('active')}")
        return {"ok": True, "trace_id": trace, "drain": result}

    @app.post("/api/admin/ops/update/resume", include_in_schema=False)
    async def ops_update_resume(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        worker = _worker(request)
        if worker is None:
            return JSONResponse(
                {"ok": False, "error": "dispatch_worker_unavailable", "detail": "派发 Worker 未装配"},
                status_code=503,
            )
        body = await _body(request)
        trace = _trace_id(body.get("trace_id"))
        result = worker.resume_claims()
        _audit(request, "self_update.resume", trace, f"reason={str(body.get('reason') or 'manual')[:80]}")
        return {"ok": True, "trace_id": trace, "drain": result}

    @app.post("/api/admin/ops/update/apply", include_in_schema=False)
    async def ops_update_apply(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        updater = _updater(request)
        worker = _worker(request)
        if updater is None or worker is None:
            return JSONResponse(
                {"ok": False, "error": "signed_update_unavailable", "detail": "签名更新组件未装配"},
                status_code=503,
            )
        body = await _body(request)
        trace = _trace_id(body.get("trace_id"))
        confirm = str(body.get("confirm") or "")
        if confirm != updater.current_version:
            return JSONResponse(
                {
                    "ok": False,
                    "error": "confirm_version_mismatch",
                    "detail": f"confirm 必须等于当前版本 {updater.current_version}",
                    "trace_id": trace,
                },
                status_code=409,
            )
        grace = body.get("grace")
        if grace is not None:
            try:
                grace = float(grace)
            except (TypeError, ValueError):
                return JSONResponse({"ok": False, "error": "grace_invalid", "detail": "grace 必须是数字"}, status_code=400)
        try:
            result = await updater.apply_from_service(
                worker=worker,
                workflows_active=lambda: _active_workflow_runs(request.app.state.stack.db),
                actor=str(getattr(request.state, "actor", "") or "admin"),
                trace_id=trace,
                grace=grace,
            )
        except UpdateError as exc:
            _audit(request, "self_update.apply", trace, f"error={exc.code}")
            return JSONResponse({**exc.to_body(), "trace_id": trace}, status_code=exc.status_code)
        _audit(
            request,
            "self_update.apply",
            trace,
            f"state={result.get('state')} to={result.get('to') or (result.get('prepared') or {}).get('version')}",
        )
        return {"ok": True, "trace_id": trace, "result": result}

    @app.post("/api/admin/ops/update/rollback", include_in_schema=False)
    async def ops_update_rollback(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        updater = _updater(request)
        worker = _worker(request)
        if updater is None or worker is None:
            return JSONResponse(
                {"ok": False, "error": "signed_update_unavailable", "detail": "签名更新组件未装配"},
                status_code=503,
            )
        body = await _body(request)
        trace = _trace_id(body.get("trace_id"))
        confirm = str(body.get("confirm") or "")
        if confirm != updater.current_version:
            return JSONResponse(
                {
                    "ok": False,
                    "error": "confirm_version_mismatch",
                    "detail": f"confirm 必须等于当前版本 {updater.current_version}",
                    "trace_id": trace,
                },
                status_code=409,
            )
        journal = updater.journal.read() or {}
        target = str(body.get("to") or journal.get("from_version") or "")
        if target and target != str(journal.get("from_version") or ""):
            return JSONResponse(
                {"ok": False, "error": "rollback_target_mismatch", "detail": f"只能回滚到 {journal.get('from_version')}", "trace_id": trace},
                status_code=409,
            )
        try:
            result = await updater.rollback_from_service(
                worker=worker,
                workflows_active=lambda: _active_workflow_runs(request.app.state.stack.db),
                actor=str(getattr(request.state, "actor", "") or "admin"),
                trace_id=trace,
            )
        except UpdateError as exc:
            _audit(request, "self_update.rollback", trace, f"error={exc.code}")
            return JSONResponse({**exc.to_body(), "trace_id": trace}, status_code=exc.status_code)
        _audit(request, "self_update.rollback", trace, f"state={result.get('state')} to={result.get('to')}")
        return {"ok": True, "trace_id": trace, "result": result}


__all__ = (
    "OperationsCenter",
    "PANELS",
    "add_ops_routes",
)
