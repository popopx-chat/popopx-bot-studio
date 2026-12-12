"""控制台工作流画布与日程协商的管理路由。

全部挂在 ``STUDIO_ADMIN_TOKEN`` 之后，只绑定 ``127.0.0.1:8090``；路由层只做取参、
调用 :mod:`app.workflows` / :mod:`app.schedule_negotiator` 与转 HTTP，不复制任何校验或
执行逻辑。运行时白名单只用工作流记录里的 ``ExecutionProfile``：运行请求不允许携带画像
覆盖，否则任何人都能通过一次 POST 绕过默认拒绝策略。
"""

from __future__ import annotations

import hashlib
import logging
import re
import time
from typing import Any, Dict, List, Mapping, Optional

from fastapi import Depends, FastAPI, HTTPException, Request

from . import admin_audit
from .database import (
    Database,
    LedgerError,
    WORKFLOW_RUN_STATUSES,
    new_workflow_run_id,
)
from .schedule_negotiator import (
    ScheduleError,
    ScheduleNegotiator,
    is_schedule_frame,
)
from .workflows import (
    WORKFLOW_SCHEMA,
    WorkflowEngine,
    WorkflowError,
    default_template,
    export_workflow,
    import_workflow,
    list_workflow_templates,
    load_workflow_template,
    normalize_graph,
    public_graph,
    run_summary,
    validate_workflow,
)

ADMIN_PREFIX = "/api/admin"
TERMINAL_RUN_STATUSES = ("succeeded", "failed", "cancelled")
MAX_RUN_LIST = 200
IDEMPOTENCY_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{8,128}$")
log = logging.getLogger("popopx.studio.workflow")


def _idempotent_run_id(workflow_id: str, key: str) -> str:
    digest = hashlib.sha256(f"{workflow_id}|{key}".encode("utf-8")).hexdigest()[:16]
    return f"wr_{digest}"


def _clean(value: Any, limit: int = 128) -> str:
    return str(value if value is not None else "").strip()[:limit]


def add_workflow_routes(app: FastAPI) -> None:
    from .main import (  # noqa: PLC0415 - 与 main 互相引用，装配期才取辅助函数
        body_of,
        fail,
        ok,
        require_admin,
        stack_of,
    )

    def ledger(request: Request) -> Database:
        return stack_of(request).db

    def need_bot(request: Request, bot_id: Any) -> str:
        clean = _clean(bot_id, 64)
        if not clean:
            raise HTTPException(
                status_code=400,
                detail={"ok": False, "error_code": 400, "description": "缺少 bot_id"},
            )
        if stack_of(request).db.get_bot(clean) is None:
            raise HTTPException(
                status_code=404,
                detail={"ok": False, "error_code": 404, "description": f"Bot {clean} 不存在"},
            )
        return clean

    def snapshot_version(request: Request, bot_id: Any, note: str) -> None:
        versioner = getattr(stack_of(request), "versions", None)
        owner = _clean(bot_id, 64)
        if versioner is not None and owner:
            versioner.snapshot_safely(owner, note=note)

    def workflow_or_404(request: Request, workflow_id: str) -> Dict[str, Any]:
        record = ledger(request).get_workflow(workflow_id)
        if record is None:
            raise HTTPException(
                status_code=404,
                detail={"ok": False, "error_code": 404, "description": f"工作流 {workflow_id} 不存在"},
            )
        return record

    def validation_of(record: Mapping[str, Any], graph: Any = None, profile: Any = None) -> Dict[str, Any]:
        return validate_workflow(
            record.get("graph") if graph is None else graph,
            record.get("profile") if profile is None else profile,
            schema_version=str(record.get("schema_version") or WORKFLOW_SCHEMA),
        )

    def bad_workflow(exc: WorkflowError, report: Optional[Mapping[str, Any]] = None):
        return fail(
            400,
            exc.message,
            reason=exc.code,
            node_id=exc.node_id,
            detail=exc.detail,
            validation=dict(report or {}),
        )

    def bad_schedule(exc: ScheduleError):
        return fail(400, exc.message, reason=exc.code, detail=exc.detail)

    def persist_run(
        request: Request,
        record: Mapping[str, Any],
        result: Mapping[str, Any],
        *,
        run_id: str = "",
    ) -> Dict[str, Any]:
        db = ledger(request)
        summary = run_summary(result)
        status = str(result.get("status") or "failed")
        if status not in WORKFLOW_RUN_STATUSES:
            status = "failed"
        error_code = str((result.get("error") or {}).get("code") or "")
        awaiting = str(result.get("awaiting_node") or "")
        trace = list(result.get("trace") or [])
        finished = time.time() if status in TERMINAL_RUN_STATUSES else 0.0
        if not run_id:
            return db.create_workflow_run(
                record["workflow_id"],
                record["bot_id"],
                status=status,
                awaiting_node=awaiting,
                trace=trace,
                output=summary,
                error=error_code,
            )
        return db.update_workflow_run(
            run_id,
            status=status,
            awaiting_node=awaiting,
            trace=trace,
            output=summary,
            error=error_code,
            finished_at=finished,
        )

    def run_payload(record: Mapping[str, Any], run: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "run": run,
            "workflow_id": record.get("workflow_id", ""),
            "bot_id": record.get("bot_id", ""),
            "status": run.get("status", ""),
            "awaiting_node": run.get("awaiting_node", ""),
            "deliverable": (run.get("output") or {}).get("deliverable") or {},
            "error": run.get("error", ""),
        }

    def run_is_cancelled(db: Database, run_id: str) -> bool:
        try:
            row = db.get_workflow_run(run_id)
        except LedgerError:
            return False
        return bool(row) and str(row.get("status") or "") == "cancelled"

    # ------------------------------------------------------------- templates
    @app.get(f"{ADMIN_PREFIX}/workflows/template")
    async def workflow_template(request: Request, _=Depends(require_admin)) -> Dict[str, Any]:
        template = default_template()
        return ok(
            {
                "template": template,
                "validation": validate_workflow(template["graph"], template["profile"]),
            }
        )

    @app.get(f"{ADMIN_PREFIX}/workflows/templates")
    async def workflow_templates(request: Request, _=Depends(require_admin)) -> Any:
        try:
            templates = list_workflow_templates()
        except WorkflowError as exc:
            return bad_workflow(exc)
        return ok({"templates": templates, "count": len(templates), "schema": WORKFLOW_SCHEMA})

    @app.get(f"{ADMIN_PREFIX}/workflows/templates/{{template_id}}")
    async def workflow_template_get(
        template_id: str, request: Request, _=Depends(require_admin)
    ) -> Any:
        try:
            template = load_workflow_template(template_id)
        except WorkflowError as exc:
            if exc.code == "template_missing":
                raise HTTPException(
                    status_code=404,
                    detail={"ok": False, "error_code": 404, "description": f"工作流模板 {template_id} 不存在"},
                ) from None
            return bad_workflow(exc)
        return ok({"template": template, "validation": template["validation"]})

    @app.post(f"{ADMIN_PREFIX}/workflows/import")
    async def workflow_import(request: Request, _=Depends(require_admin)) -> Any:
        payload = await body_of(request)
        bot_id = need_bot(request, payload.get("bot_id"))
        try:
            imported = import_workflow(payload.get("template") or payload)
        except WorkflowError as exc:
            return bad_workflow(exc)
        report = validate_workflow(imported["graph"], imported["profile"])
        record = ledger(request).create_workflow(
            bot_id,
            imported["name"],
            description=imported["description"],
            schema_version=imported["schema_version"],
            graph=imported["graph"],
            profile=imported["profile"],
            enabled=bool(payload.get("enabled", True)),
        )
        admin_audit.record(
            ledger(request), "workflow.import", bot_id=bot_id,
            target=str(record.get("workflow_id") or ""),
            fields=["name", "graph", "profile", "enabled"],
            detail="api",
        )
        snapshot_version(request, bot_id, "workflow.import")
        return ok({"workflow": record, "validation": report})

    # ----------------------------------------------------------------- CRUD
    @app.get(f"{ADMIN_PREFIX}/workflows")
    async def workflows_list(
        request: Request, bot_id: str = "", _=Depends(require_admin)
    ) -> Dict[str, Any]:
        owner = _clean(bot_id, 64) or None
        rows = ledger(request).list_workflows(owner)
        return ok(
            {
                "workflows": rows,
                "count": len(rows),
                "schema": WORKFLOW_SCHEMA,
                "template": default_template(),
            }
        )

    @app.post(f"{ADMIN_PREFIX}/workflows")
    async def workflows_create(request: Request, _=Depends(require_admin)) -> Any:
        payload = await body_of(request)
        bot_id = need_bot(request, payload.get("bot_id"))
        name = _clean(payload.get("name"), 120)
        if not name:
            return fail(400, "name 不能为空")
        profile = payload.get("profile") or {}
        report = validate_workflow(payload.get("graph"), profile)
        if not report["valid"]:
            error = report["errors"][0]
            return fail(
                400,
                error["message"],
                reason=error["code"],
                node_id=error.get("node_id", ""),
                validation=report,
            )
        canonical = normalize_graph(payload.get("graph"))
        record = ledger(request).create_workflow(
            bot_id,
            name,
            description=_clean(payload.get("description"), 2000),
            graph=public_graph(canonical),
            profile=profile,
            enabled=bool(payload.get("enabled", True)),
        )
        admin_audit.record(
            ledger(request), "workflow.create", bot_id=bot_id,
            target=str(record.get("workflow_id") or ""),
            fields=["name", "graph", "profile", "enabled"],
            detail="api",
        )
        snapshot_version(request, bot_id, "workflow.create")
        return ok({"workflow": record, "validation": report})

    @app.get(f"{ADMIN_PREFIX}/workflows/runs/{{run_id}}")
    async def workflow_run_get(run_id: str, request: Request, _=Depends(require_admin)) -> Any:
        run = ledger(request).get_workflow_run(run_id)
        if run is None:
            raise HTTPException(
                status_code=404,
                detail={"ok": False, "error_code": 404, "description": f"运行 {run_id} 不存在"},
            )
        return ok({"run": run})

    @app.get(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}")
    async def workflow_get(workflow_id: str, request: Request, _=Depends(require_admin)) -> Any:
        record = workflow_or_404(request, workflow_id)
        return ok(
            {
                "workflow": record,
                "validation": validation_of(record),
                "runs": ledger(request).list_workflow_runs(workflow_id, limit=20),
            }
        )

    @app.post(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}")
    async def workflow_update(workflow_id: str, request: Request, _=Depends(require_admin)) -> Any:
        record = workflow_or_404(request, workflow_id)
        payload = await body_of(request)
        graph = payload.get("graph", record.get("graph"))
        profile = payload.get("profile", record.get("profile"))
        report = validate_workflow(graph, profile)
        if not report["valid"]:
            error = report["errors"][0]
            return fail(
                400,
                error["message"],
                reason=error["code"],
                node_id=error.get("node_id", ""),
                validation=report,
            )
        canonical = normalize_graph(graph)
        fields: Dict[str, Any] = {
            "graph": public_graph(canonical),
            "profile": profile,
        }
        if "name" in payload:
            name = _clean(payload.get("name"), 120)
            if not name:
                return fail(400, "name 不能为空")
            fields["name"] = name
        if "description" in payload:
            fields["description"] = _clean(payload.get("description"), 2000)
        if "enabled" in payload:
            fields["enabled"] = bool(payload.get("enabled"))
        updated = ledger(request).update_workflow(workflow_id, **fields)
        # 只记字段路径（含 profile 下的资源白名单键名），不记图节点参数与画像值。
        watched = ("name", "description", "graph", "profile", "enabled")
        changed = admin_audit.changed_fields(
            {key: record.get(key) for key in watched},
            {key: updated.get(key) for key in watched},
        )
        if changed:
            admin_audit.record(
                ledger(request), "workflow.update",
                bot_id=str(record.get("bot_id") or ""), target=workflow_id,
                fields=changed, detail="api",
            )
            snapshot_version(request, record.get("bot_id"), "workflow.update")
        return ok({"workflow": updated, "validation": report})

    @app.delete(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}")
    async def workflow_delete(workflow_id: str, request: Request, _=Depends(require_admin)) -> Any:
        record = workflow_or_404(request, workflow_id)
        if not ledger(request).delete_workflow(workflow_id):
            return fail(404, f"工作流 {workflow_id} 不存在")
        admin_audit.record(
            ledger(request), "workflow.delete",
            bot_id=str(record.get("bot_id") or ""), target=workflow_id,
            detail="api",
        )
        snapshot_version(request, record.get("bot_id"), "workflow.delete")
        return ok({"deleted": workflow_id})

    @app.post(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}/validate")
    async def workflow_validate(workflow_id: str, request: Request, _=Depends(require_admin)) -> Any:
        record = workflow_or_404(request, workflow_id)
        payload = await body_of(request)
        report = validation_of(record, payload.get("graph"), payload.get("profile"))
        return ok({"validation": report})

    @app.get(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}/export")
    async def workflow_export(workflow_id: str, request: Request, _=Depends(require_admin)) -> Any:
        record = workflow_or_404(request, workflow_id)
        return ok({"template": export_workflow(record)})

    # --------------------------------------------------------------- execution
    @app.post(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}/run")
    async def workflow_run(workflow_id: str, request: Request, _=Depends(require_admin)) -> Any:
        record = workflow_or_404(request, workflow_id)
        if not record.get("enabled"):
            return fail(400, "工作流已停用，不能执行", reason="workflow_disabled")
        report = validation_of(record)
        if not report["valid"]:
            error = report["errors"][0]
            return fail(
                400,
                error["message"],
                reason=error["code"],
                node_id=error.get("node_id", ""),
                validation=report,
            )
        if not report["runnable"]:
            return fail(
                403,
                "工具节点的资源未获 ExecutionProfile 白名单放行（默认拒绝）",
                reason="policy_denied",
                validation=report,
            )
        payload = await body_of(request)
        inputs = payload.get("inputs")
        if not isinstance(inputs, Mapping):
            inputs = {}
        for key in ("message", "trigger", "expert_outputs", "tool_outputs"):
            if key in payload and key not in inputs:
                inputs = dict(inputs)
                inputs[key] = payload[key]
        idem_key = _clean(request.headers.get("idempotency-key"), 128)
        if idem_key and not IDEMPOTENCY_KEY_RE.match(idem_key):
            return fail(
                400,
                "Idempotency-Key 只能包含字母、数字、下划线与短横线（8-128 字符）",
                reason="bad_idempotency_key",
            )
        db = ledger(request)
        if idem_key:
            run_id = _idempotent_run_id(workflow_id, idem_key)
            try:
                db.create_workflow_run(
                    workflow_id, str(record["bot_id"]), run_id=run_id, status="running"
                )
            except LedgerError:
                existing = db.get_workflow_run(run_id)
                if existing is None:
                    raise
                return ok({**run_payload(record, existing), "idempotent": True})
        else:
            run_id = new_workflow_run_id()
            db.create_workflow_run(
                workflow_id, str(record["bot_id"]), run_id=run_id, status="running"
            )
        engine = WorkflowEngine(cancel_check=lambda: run_is_cancelled(db, run_id))
        try:
            result = await engine.execute(
                record["graph"], profile=record["profile"], inputs=inputs,
                workflow_id=workflow_id, run_id=run_id,
            )
        except WorkflowError as exc:
            try:
                db.update_workflow_run(
                    run_id, status="failed", error=str(exc.code)[:2000], finished_at=time.time()
                )
            except LedgerError:
                log.warning("workflow run %s 失败状态落库失败", run_id, exc_info=True)
            return bad_workflow(exc)
        run = persist_run(request, record, result, run_id=run_id)
        return ok({**run_payload(record, run), "idempotent": False})

    @app.get(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}/runs")
    async def workflow_runs(workflow_id: str, request: Request, _=Depends(require_admin)) -> Any:
        workflow_or_404(request, workflow_id)
        runs = ledger(request).list_workflow_runs(workflow_id, limit=MAX_RUN_LIST)
        return ok({"runs": runs, "count": len(runs)})

    @app.get(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}/runs/{{run_id}}")
    async def workflow_run_get(
        workflow_id: str, run_id: str, request: Request, _=Depends(require_admin)
    ) -> Any:
        record = workflow_or_404(request, workflow_id)
        run = ledger(request).get_workflow_run(run_id)
        if run is None or run.get("workflow_id") != workflow_id:
            return fail(404, f"运行 {run_id} 不存在")
        return ok(run_payload(record, run))

    @app.post(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}/runs/{{run_id}}/cancel")
    async def workflow_run_cancel(
        workflow_id: str, run_id: str, request: Request, _=Depends(require_admin)
    ) -> Any:
        """协作式取消：运行中的引擎在下一个节点边界停止，已完成的节点保留。"""
        record = workflow_or_404(request, workflow_id)
        db = ledger(request)
        run = db.get_workflow_run(run_id)
        if run is None or run.get("workflow_id") != workflow_id:
            return fail(404, f"运行 {run_id} 不存在")
        status = str(run.get("status") or "")
        if status in TERMINAL_RUN_STATUSES:
            return ok({"run": run, "cancelled": False, "status": status})
        updated = db.update_workflow_run(
            run_id, status="cancelled", error="cancelled_by_user", finished_at=time.time()
        )
        admin_audit.record(
            db, "workflow.cancel", bot_id=str(record.get("bot_id") or ""),
            target=run_id, detail="api",
        )
        return ok({"run": updated, "cancelled": True, "status": "cancelled"})

    @app.post(f"{ADMIN_PREFIX}/workflows/{{workflow_id}}/runs/{{run_id}}/decision")
    async def workflow_run_decision(
        workflow_id: str, run_id: str, request: Request, _=Depends(require_admin)
    ) -> Any:
        record = workflow_or_404(request, workflow_id)
        run = ledger(request).get_workflow_run(run_id)
        if run is None or run.get("workflow_id") != workflow_id:
            return fail(404, f"运行 {run_id} 不存在")
        if run.get("status") != "awaiting_user":
            return fail(409, f"运行 {run_id} 状态为 {run.get('status')}，不需要审批", reason="bad_state")
        payload = await body_of(request)
        if "approve" not in payload or not isinstance(payload.get("approve"), bool):
            return fail(400, "approve 必须是布尔值", reason="bad_decision")
        output = run.get("output") or {}
        state = output.get("state") if isinstance(output.get("state"), Mapping) else {}
        db = ledger(request)
        approved = bool(payload["approve"])
        admin_audit.record(
            db, "workflow.approval", bot_id=str(record.get("bot_id") or ""),
            target=run_id, detail="admin:approve" if approved else "admin:deny",
        )
        engine = WorkflowEngine(cancel_check=lambda: run_is_cancelled(db, run_id))
        try:
            result = await engine.execute(
                record["graph"],
                profile=record["profile"],
                inputs={},
                workflow_id=workflow_id,
                run_id=run_id,
                resume_state={"nodes": state, "digest": output.get("digest", "")},
                resume_from=run.get("awaiting_node", ""),
                approval_decision=bool(payload["approve"]),
            )
        except WorkflowError as exc:
            status = 409 if exc.code in ("workflow_changed", "bad_resume") else 400
            return fail(status, exc.message, reason=exc.code, detail=exc.detail)
        updated = persist_run(request, record, result, run_id=run_id)
        return ok(run_payload(record, updated))

    # ----------------------------------------------------------- schedule api
    def negotiator_for(
        request: Request, bot_id: str, free_slots: Any = None
    ) -> ScheduleNegotiator:
        stack = stack_of(request)
        settings = stack.settings
        try:
            secret = settings.ensure_a2a_secret()
        except (OSError, LedgerError) as exc:
            raise HTTPException(
                status_code=503,
                detail={"ok": False, "error_code": 503, "description": f"A2A 签名密钥不可用：{exc}"},
            ) from exc
        # 身份/时区必须与运行时同源：两边各自从 bot_id 猜一个，会让首帧声明的 ``from``
        # 与对端记下的身份对不上，后续 ``confirmed`` 帧会以 peer_mismatch 被拒。
        agent = getattr(stack, "agent", None)
        identity = agent.identity_for(bot_id) if agent is not None else ""
        zone = agent.zone_for(bot_id) if agent is not None else ""
        try:
            return ScheduleNegotiator(
                stack.db,
                bot_id,
                secret,
                identity=identity or bot_id,
                base_timezone=zone or "UTC",
                free_slots=free_slots,
            )
        except ScheduleError as exc:
            raise HTTPException(
                status_code=503,
                detail={"ok": False, "error_code": 503, "description": exc.message},
            ) from exc

    @app.get(f"{ADMIN_PREFIX}/schedule")
    async def schedule_list(
        request: Request, bot_id: str = "", status: str = "", limit: int = 50, _=Depends(require_admin)
    ) -> Any:
        rows = ledger(request).list_schedule_negotiations(
            _clean(bot_id, 64) or None, status=_clean(status, 32) or None, limit=limit
        )
        return ok({"negotiations": rows, "count": len(rows)})

    @app.post(f"{ADMIN_PREFIX}/schedule")
    async def schedule_start(request: Request, _=Depends(require_admin)) -> Any:
        payload = await body_of(request)
        bot_id = need_bot(request, payload.get("bot_id"))
        peer = _clean(payload.get("peer_identity"), 128)
        if not peer:
            return fail(400, "缺少 peer_identity", reason="bad_identity")
        negotiator = negotiator_for(request, bot_id)
        slots = payload.get("slots") or []
        if not slots:
            # 没带时段就用运行时现读的空闲表起手：这条路径与对端入站共用同一种投影，
            # 调用方不需要自己复制「忙表 → 空闲 → 时长裁剪」的逻辑。
            agent = getattr(stack_of(request), "agent", None)
            if agent is not None:
                try:
                    fetched = await agent.free_slots(
                        bot_id,
                        {
                            "timezone": _clean(payload.get("timezone"), 64) or agent.zone_for(bot_id),
                            "window_days": 14,
                        },
                    )
                    slots = [dict(item) for item in fetched.slots]
                except Exception:  # noqa: BLE001 - 空档读不到就让协议层报 no_slots
                    slots = []
        try:
            result = negotiator.start(
                peer,
                slots,
                timezone=_clean(payload.get("timezone"), 64),
                duration_minutes=payload.get("duration_minutes", 30),
                window=payload.get("window"),
                peer_label=_clean(payload.get("peer_label"), 80),
            )
        except ScheduleError as exc:
            return bad_schedule(exc)
        return ok({"negotiation": result["negotiation"], "frame": result["frame"]})

    @app.get(f"{ADMIN_PREFIX}/schedule/{{negotiation_id}}")
    async def schedule_get(
        negotiation_id: str, request: Request, bot_id: str = "", _=Depends(require_admin)
    ) -> Any:
        owner = need_bot(request, bot_id)
        record = ledger(request).get_schedule_negotiation(owner, negotiation_id)
        if record is None:
            return fail(404, f"协商 {negotiation_id} 不存在")
        events = ledger(request).list_schedule_events(negotiation_id, bot_id=owner)
        return ok({"negotiation": record, "events": events})

    @app.post(f"{ADMIN_PREFIX}/schedule/{{negotiation_id}}/approve")
    async def schedule_approve(negotiation_id: str, request: Request, _=Depends(require_admin)) -> Any:
        payload = await body_of(request)
        bot_id = need_bot(request, payload.get("bot_id"))
        approve = payload.get("approve", True)
        if not isinstance(approve, bool):
            return fail(400, "approve 必须是布尔值", reason="bad_decision")
        negotiator = negotiator_for(request, bot_id)
        try:
            result = negotiator.approve(negotiation_id, approve=approve)
        except ScheduleError as exc:
            return bad_schedule(exc)
        return ok(
            {
                "negotiation": result["negotiation"],
                "frame": result["frame"],
                "status": result["status"],
            }
        )

    @app.post(f"{ADMIN_PREFIX}/schedule/{{negotiation_id}}/decline")
    async def schedule_decline(negotiation_id: str, request: Request, _=Depends(require_admin)) -> Any:
        payload = await body_of(request)
        bot_id = need_bot(request, payload.get("bot_id"))
        negotiator = negotiator_for(request, bot_id)
        try:
            result = negotiator.decline(
                negotiation_id, reason=_clean(payload.get("reason"), 32) or "owner_declined"
            )
        except ScheduleError as exc:
            return bad_schedule(exc)
        return ok(
            {
                "negotiation": result["negotiation"],
                "frame": result["frame"],
                "status": result["status"],
            }
        )

    @app.post(f"{ADMIN_PREFIX}/schedule/{{negotiation_id}}/handle")
    async def schedule_handle(negotiation_id: str, request: Request, _=Depends(require_admin)) -> Any:
        payload = await body_of(request)
        bot_id = need_bot(request, payload.get("bot_id"))
        frame = payload.get("frame")
        if not isinstance(frame, str) or not is_schedule_frame(frame):
            return fail(400, "frame 不是目录协议帧", reason="bad_frame")
        negotiator = negotiator_for(request, bot_id, payload.get("free_slots"))
        try:
            result = negotiator.handle_frame(frame)
        except ScheduleError as exc:
            return bad_schedule(exc)
        return ok(
            {
                "negotiation": result["negotiation"],
                "reply_frame": result["reply_frame"],
                "card": result["card"],
                "card_text": result["card_text"],
                "status": result["status"],
            }
        )

    @app.post(f"{ADMIN_PREFIX}/schedule/tick")
    async def schedule_tick(request: Request, _=Depends(require_admin)) -> Any:
        payload = await body_of(request)
        bots: List[str] = []
        if payload.get("bot_id"):
            bots = [need_bot(request, payload.get("bot_id"))]
        else:
            bots = [row["id"] for row in ledger(request).list_bots() if row.get("status") != "deleted"]
        expired: List[str] = []
        pruned = 0
        for bot_id in bots:
            result = negotiator_for(request, bot_id).tick()
            expired.extend(result["ids"])
            pruned += int(result["nonces_pruned"])
        return ok({"expired": expired, "nonces_pruned": pruned})
