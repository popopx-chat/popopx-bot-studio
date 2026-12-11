"""PAP 生态、统一任务与自更新的 HTTP 面。

管理路由：``/api/admin/pap/*``、``/api/admin/tasks/*``、``/api/admin/nodes/*``、
``/api/admin/services/*``、``/api/admin/self-update/*``（全部要求管理令牌）。
机器路由：``POST /api/pap/v1/bot/tasks``（hub 入站）、``POST /api/pap/v1/node/callback``
（legacy 节点回调）、``POST /api/pap/v1/tasks/node-callback`` 与
``POST /api/pap/v1/tasks/suite-callback``（任务账本回调）——签名自证、限流、
1 MiB 报文上限，不读管理令牌。
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict, Mapping

from fastapi import Depends, Request
from fastapi.responses import JSONResponse

from . import admin_audit, rate_limit
from .auto_update import AutoUpdater, UpdateError
from .chat_task_cards import TaskCardError, TaskChatBridge
from .eco_dispatcher import EcoDispatcher, EcoError
from .mac_node_registry import MacNodeRegistry, NodeRegistryError
from .pap_node import PAYLOAD_FIELDS, PapNodeError
from .pap_suite import PapSuiteError
from .suite_registry import ServiceRegistry, ServiceRegistryError
from .task_lifecycle import TaskError, TaskOrchestrator, public_view

MAX_INBOUND_BYTES = 1024 * 1024


def _error(exc: Any) -> JSONResponse:
    status = int(getattr(exc, "status_code", 400) or 400)
    if status < 400:
        status = 400
    return JSONResponse(
        status_code=status,
        content={"ok": False, "error": str(getattr(exc, "code", "error")), "detail": str(getattr(exc, "detail", ""))},
    )


async def _read_json(request: Request, cap: int = MAX_INBOUND_BYTES) -> Dict[str, Any]:
    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype != "application/json":
        raise EcoError("content_type_invalid", "机器路由只接受 application/json", status_code=415)
    chunks = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > cap:
            raise EcoError("body_too_large", f"报文超过 {cap} 字节", status_code=413)
        chunks.append(chunk)
    try:
        parsed = json.loads(b"".join(chunks).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise EcoError("body_invalid", "报文不是合法 JSON") from None
    if not isinstance(parsed, dict):
        raise EcoError("body_invalid", "报文必须是 JSON 对象")
    return parsed


def _limiter(request: Request, platform: str) -> JSONResponse | None:
    limiter = rate_limit.webhook_limiter()
    host = request.client.host if request.client else "unknown"
    key = rate_limit.webhook_key(platform, "pap", host)
    retry = limiter.check(key)
    if retry:
        return JSONResponse(
            status_code=429,
            content={"ok": False, "error": "rate_limited", "detail": "请求过密"},
            headers={"Retry-After": str(rate_limit.retry_after_for(retry))},
        )
    limiter.record(key)
    return None


def _dispatcher(request: Request) -> EcoDispatcher:
    stack = getattr(request.app.state, "stack", None)
    pap = getattr(stack, "pap", None) if stack is not None else None
    if pap is None:
        raise EcoError("not_available", "PAP 生态调用未装配", status_code=503)
    return pap


def _updater(request: Request) -> AutoUpdater:
    stack = getattr(request.app.state, "stack", None)
    updates = getattr(stack, "updates", None) if stack is not None else None
    if updates is None:
        raise UpdateError("not_available", "自更新未装配", status_code=503)
    return updates


def _tasks(request: Request) -> TaskOrchestrator:
    stack = getattr(request.app.state, "stack", None)
    bus = getattr(stack, "taskbus", None) if stack is not None else None
    if bus is None:
        raise TaskError("not_available", "任务账本未装配", status_code=503)
    return bus


def _nodes(request: Request) -> MacNodeRegistry:
    stack = getattr(request.app.state, "stack", None)
    registry = getattr(stack, "nodes", None) if stack is not None else None
    if registry is None:
        raise TaskError("not_available", "节点注册表未装配", status_code=503)
    return registry


def _services(request: Request) -> ServiceRegistry:
    stack = getattr(request.app.state, "stack", None)
    registry = getattr(stack, "suite_registry", None) if stack is not None else None
    if registry is None:
        raise TaskError("not_available", "服务注册表未装配", status_code=503)
    return registry


def _bridge(request: Request) -> TaskChatBridge:
    stack = getattr(request.app.state, "stack", None)
    bridge = getattr(stack, "chat_tasks", None) if stack is not None else None
    if bridge is None:
        raise TaskError("not_available", "任务卡片桥未装配", status_code=503)
    return bridge


def _bool(body: Mapping[str, Any], key: str, default: bool) -> bool:
    value = body.get(key, default)
    return value if isinstance(value, bool) else default


def _audit_at(request: Request, action: str, *, target: str = "", detail: str = "") -> None:
    stack = getattr(request.app.state, "stack", None)
    db = getattr(stack, "db", None) if stack is not None else None
    if db is not None:
        admin_audit.record(db, action, target=str(target)[:128], detail=str(detail)[:128])


def add_eco_routes(app: Any, require_admin: Any) -> None:
    @app.get("/api/admin/pap/status", include_in_schema=False)
    async def pap_status(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        return _dispatcher(request).status()

    @app.post("/api/admin/pap/register", include_in_schema=False)
    async def pap_register(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            return await _dispatcher(request).register_suite()
        except (EcoError, PapSuiteError) as exc:
            return _error(exc)

    @app.post("/api/admin/pap/dispatch", include_in_schema=False)
    async def pap_dispatch(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            capability = str(body.get("capability") or "")
            payload = body.get("payload")
            ttl_ms = body.get("ttl_ms", 60_000)
            ttl = int(ttl_ms) if isinstance(ttl_ms, int) and not isinstance(ttl_ms, bool) else 60_000
            return await _dispatcher(request).dispatch_suite(capability, payload, ttl_ms=ttl)
        except (EcoError, PapSuiteError) as exc:
            return _error(exc)

    @app.get("/api/admin/pap/tasks/{task_id}", include_in_schema=False)
    async def pap_task(request: Request, task_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            return await _dispatcher(request).suite_task(task_id)
        except (EcoError, PapSuiteError) as exc:
            return _error(exc)

    @app.post("/api/admin/pap/node/dispatch", include_in_schema=False)
    async def pap_node_dispatch(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            return await _dispatcher(request).dispatch_node(
                capability=str(body.get("capability") or ""),
                prompt=str(body.get("prompt") or ""),
                text=str(body.get("text") or ""),
                model=str(body.get("model") or ""),
                media_base64=str(body.get("media_base64") or ""),
                task_id=str(body.get("task_id") or "") or None,
                target_node=str(body.get("target_node") or "") or None,
            )
        except (EcoError, PapNodeError) as exc:
            return _error(exc)

    @app.get("/api/admin/pap/results", include_in_schema=False)
    async def pap_results(request: Request, limit: int = 50, _settings: Any = Depends(require_admin)) -> Any:
        capped = max(1, min(int(limit), 200))
        return {"ok": True, "results": _dispatcher(request).results(limit=capped)}

    @app.post("/api/admin/pap/nodes/discover", include_in_schema=False)
    async def pap_discover(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            return await _dispatcher(request).discover_nodes()
        except EcoError as exc:
            return _error(exc)

    @app.get("/api/admin/self-update/status", include_in_schema=False)
    async def update_status(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        return _updater(request).status()

    @app.post("/api/admin/self-update/check", include_in_schema=False)
    async def update_check(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        updater = _updater(request)
        try:
            result = await updater.check()
        except UpdateError as exc:
            _audit(request, "self_update.check", exc.code)
            return _error(exc)
        _audit(request, "self_update.check", str(result.get("latest") or ""))
        return result

    @app.post("/api/admin/self-update/apply", include_in_schema=False)
    async def update_apply(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        updater = _updater(request)
        try:
            body = await _admin_body(request)
            confirm = str(body.get("confirm") or "")
            if confirm != updater.current_version:
                raise UpdateError(
                    "confirm_mismatch",
                    f"confirm 必须等于当前版本 {updater.current_version}",
                    status_code=409,
                )
            prepared = await updater.prepare()
            if prepared.get("state") == "up_to_date":
                _audit(request, "self_update.check", "up_to_date")
                return prepared
            staged = Path(str(prepared["staged_dir"]))
            result = await asyncio.to_thread(updater.apply, staged, str(prepared["version"]))
        except UpdateError as exc:
            if exc.code in {"restart_failed", "swap_failed", "rollback_failed"}:
                _audit(request, "self_update.rollback", exc.code)
            else:
                _audit(request, "self_update.apply", exc.code)
            return _error(exc)
        _audit(request, "self_update.apply", str(result.get("to") or ""))
        return result

    # ------------------------------------------------------- task lifecycle
    @app.get("/api/admin/tasks", include_in_schema=False)
    async def tasks_list(request: Request, status: str = "", channel: str = "", limit: int = 50,
                         _settings: Any = Depends(require_admin)) -> Any:
        try:
            rows = _tasks(request).list(status=status, channel=channel, limit=limit)
        except TaskError as exc:
            return _error(exc)
        return {"ok": True, "tasks": [public_view(row) for row in rows]}

    @app.get("/api/admin/tasks/stats", include_in_schema=False)
    async def tasks_stats(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        return {"ok": True, **_tasks(request).stats()}

    @app.get("/api/admin/tasks/outbox", include_in_schema=False)
    async def tasks_outbox(request: Request, limit: int = 50, _settings: Any = Depends(require_admin)) -> Any:
        bus = _tasks(request)
        return {"ok": True, "events": bus.outbox.pending(limit=limit), "backlog": bus.outbox.backlog()}

    @app.post("/api/admin/tasks/outbox/drain", include_in_schema=False)
    async def tasks_outbox_drain(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            limit = int(body.get("limit") or 50)
            frames = []

            def sink(event: Mapping[str, Any]) -> None:
                frames.append(_bridge(request).outbox_sink(event))

            outcome = _tasks(request).outbox.drain(sink, limit=limit)
        except TaskError as exc:
            return _error(exc)
        return {"ok": True, **outcome, "frames": frames}

    @app.post("/api/admin/tasks/sweep", include_in_schema=False)
    async def tasks_sweep(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        outcome = _tasks(request).sweep()
        _audit_at(request, "task.sweep", detail=str(outcome.get("expired_tasks", 0)))
        return {"ok": True, **outcome}

    @app.post("/api/admin/tasks", include_in_schema=False)
    async def tasks_create(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            scope = body.get("scope") if isinstance(body.get("scope"), Mapping) else None
            targets = body.get("targets") if isinstance(body.get("targets"), list) else ()
            request_payload = body.get("request") if isinstance(body.get("request"), Mapping) else None
            try:
                expires_in = float(body.get("expires_in") or 0)
            except (TypeError, ValueError):
                raise TaskError("expires_in_invalid", "expires_in 必须是数字", 400) from None
            bus = _tasks(request)
            outcome = bus.create(
                idempotency_key=str(body.get("idempotency_key") or ""),
                channel=str(body.get("channel") or ""),
                capability=str(body.get("capability") or ""),
                request=request_payload,
                owner_identity=str(body.get("owner_identity") or ""),
                target=str(body.get("target") or ""),
                approval_required=_bool(body, "approval_required", True),
                capability_tier=str(body.get("capability_tier") or ""),
                expires_in=expires_in,
                scope=scope,
                targets=targets,
            )
            task_id = str(outcome["task"]["task_id"])
            if not outcome["duplicate"]:
                bus.transition(task_id, "VALIDATING")
                if outcome["task"]["approval_required"]:
                    bus.transition(task_id, "PENDING_APPROVAL")
                else:
                    bus.transition(task_id, "QUEUED")
            fresh = bus.get(task_id)
        except TaskError as exc:
            return _error(exc)
        _audit_at(request, "task.create", target=task_id, detail=str(fresh["channel"]))
        result: Dict[str, Any] = {
            "ok": True,
            "duplicate": bool(outcome["duplicate"]),
            "task": public_view(fresh),
        }
        if fresh["status"] == "PENDING_APPROVAL":
            try:
                result["card"] = _bridge(request).confirmation_for(task_id)
            except TaskCardError as exc:
                result["card_error"] = exc.code
        return result

    @app.get("/api/admin/tasks/{task_id}", include_in_schema=False)
    async def tasks_get(request: Request, task_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            bus = _tasks(request)
            task = bus.get(task_id)
        except TaskError as exc:
            return _error(exc)
        return {
            "ok": True,
            "task": public_view(task),
            "approvals": bus.approvals.for_task(task_id),
            "audit": bus.audit.recent(task_id=task_id, limit=50),
        }

    @app.post("/api/admin/tasks/{task_id}/approve", include_in_schema=False)
    async def tasks_approve(request: Request, task_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            scope = body.get("scope") if isinstance(body.get("scope"), Mapping) else None
            targets = body.get("targets") if isinstance(body.get("targets"), list) else ()
            ttl = body.get("ttl_seconds", 900)
            try:
                ttl_value = float(ttl)
            except (TypeError, ValueError):
                raise TaskError("ttl_invalid", "ttl_seconds 必须是数字", 400) from None
            outcome = _tasks(request).approve(
                task_id,
                approver_identity=str(body.get("approver_identity") or ""),
                scope=scope,
                targets=targets,
                ttl_seconds=ttl_value,
                one_time=_bool(body, "one_time", True),
            )
        except TaskError as exc:
            return _error(exc)
        _audit_at(request, "task.approve", target=task_id, detail=str(outcome["task"]["status"]))
        return {"ok": True, "duplicate": bool(outcome.get("duplicate")), "task": public_view(outcome["task"])}

    @app.post("/api/admin/tasks/{task_id}/reject", include_in_schema=False)
    async def tasks_reject(request: Request, task_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            outcome = _tasks(request).reject(
                task_id,
                approver_identity=str(body.get("approver_identity") or ""),
                reason=str(body.get("reason") or ""),
            )
        except TaskError as exc:
            return _error(exc)
        _audit_at(request, "task.reject", target=task_id)
        return {"ok": True, "duplicate": bool(outcome.get("duplicate")), "task": public_view(outcome["task"])}

    @app.post("/api/admin/tasks/{task_id}/revoke", include_in_schema=False)
    async def tasks_revoke(request: Request, task_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            outcome = _tasks(request).revoke(task_id, reason=str(body.get("reason") or ""))
        except TaskError as exc:
            return _error(exc)
        _audit_at(request, "task.revoke", target=task_id)
        return {"ok": True, "duplicate": bool(outcome.get("duplicate")), "task": public_view(outcome["task"])}

    @app.post("/api/admin/tasks/{task_id}/cancel", include_in_schema=False)
    async def tasks_cancel(request: Request, task_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            outcome = _bridge(request).cancel(
                task_id, actor="admin", reason=str(body.get("reason") or "")
            )
        except TaskCardError as exc:
            return _error(exc)
        except TaskError as exc:
            return _error(exc)
        _audit_at(request, "task.cancel", target=task_id)
        return {"ok": True, "duplicate": bool(outcome.get("duplicate")), "status": outcome["status"], "frame": outcome["message"]}

    @app.post("/api/admin/tasks/{task_id}/confirm-cancel", include_in_schema=False)
    async def tasks_confirm_cancel(request: Request, task_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            outcome = _bridge(request).confirm_cancel(task_id, actor="admin")
        except TaskError as exc:
            return _error(exc)
        _audit_at(request, "task.confirm_cancel", target=task_id)
        return {"ok": True, "duplicate": bool(outcome.get("duplicate")), "status": outcome["status"], "frame": outcome["message"]}

    @app.post("/api/admin/tasks/{task_id}/dispatch", include_in_schema=False)
    async def tasks_dispatch(request: Request, task_id: str, _settings: Any = Depends(require_admin)) -> Any:
        stack = getattr(request.app.state, "stack", None)
        bus = _tasks(request)
        try:
            task = bus.get(task_id)
            channel = str(task["channel"])
            target = str(task["target"])
            if channel not in ("node", "suite"):
                raise TaskError("channel_not_dispatchable", f"{channel} 通道不经适配器派发", 400)
            if not target:
                raise TaskError("target_required", "任务缺少目标节点/服务", 400)
            if channel == "node" and (stack is None or stack.node_adapter is None):
                raise TaskError("not_available", "节点适配器未装配", 503)
            if channel == "suite" and (stack is None or stack.suite_adapter is None):
                raise TaskError("not_available", "Suite 适配器未装配", 503)
            if task["status"] == "APPROVED":
                bus.transition(task_id, "QUEUED")
            elif task["status"] != "QUEUED":
                raise TaskError("unexpected_status", f"当前 {task['status']} 不可派发", 409)
            bus.transition(task_id, "DISPATCHING", targets=[target])
            try:
                if channel == "node":
                    payload = {
                        key: str((task["request"] or {}).get(key) or "")
                        for key in PAYLOAD_FIELDS
                    }
                    receipt = await stack.node_adapter.dispatch(
                        node_id=target, capability=str(task["capability"]),
                        payload=payload, task_id=task_id,
                    )
                else:
                    request_payload = task["request"] or {}
                    receipt = await stack.suite_adapter.dispatch(
                        service_id=target, capability=str(task["capability"]), task_id=task_id,
                        object_refs=request_payload.get("object_refs") or (),
                        params=request_payload.get("params") or {},
                    )
            except (TaskError, NodeRegistryError, ServiceRegistryError) as exc:
                try:
                    bus.transition(task_id, "FAILED", error_code=getattr(exc, "code", "dispatch_failed"))
                except TaskError:
                    pass
                _audit_at(request, "task.dispatch_failed", target=task_id, detail=str(exc.code))
                return _error(exc)
            bus.transition(task_id, "ACCEPTED")
        except TaskError as exc:
            return _error(exc)
        _audit_at(request, "task.dispatch", target=task_id, detail=channel)
        return {"ok": True, "task": public_view(bus.get(task_id)), "receipt": receipt}

    # ------------------------------------------------------- node registry
    @app.get("/api/admin/nodes", include_in_schema=False)
    async def nodes_list(request: Request, status: str = "", limit: int = 50,
                         _settings: Any = Depends(require_admin)) -> Any:
        try:
            rows = _nodes(request).list(status=status, limit=limit)
        except NodeRegistryError as exc:
            return _error(exc)
        return {"ok": True, "nodes": rows}

    @app.post("/api/admin/nodes/register", include_in_schema=False)
    async def nodes_register(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            node = _nodes(request).register_candidate(
                str(body.get("node_id") or ""),
                base_url=str(body.get("base_url") or ""),
                public_key=str(body.get("public_key") or ""),
                note=str(body.get("note") or ""),
            )
        except NodeRegistryError as exc:
            return _error(exc)
        _audit_at(request, "node.register", target=str(node["node_id"]))
        return {"ok": True, "node": node}

    @app.post("/api/admin/nodes/discover", include_in_schema=False)
    async def nodes_discover(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        stack = getattr(request.app.state, "stack", None)
        if stack is None or not bool(getattr(stack.settings, "eco_node_mdns", False)):
            return _error(EcoError("mdns_disabled", "ECO_NODE_MDNS=0，已关闭发现", status_code=503))
        from . import mdns

        try:
            candidates = await asyncio.to_thread(mdns.discover)
        except Exception as exc:  # noqa: BLE001 - mDNS 依赖本机网络栈，失败按 503 上报
            return _error(EcoError("mdns_failed", f"{type(exc).__name__}: {exc}", status_code=503))
        ingested = []
        for item in candidates:
            addresses = list(getattr(item, "addresses", ()) or ())
            if not addresses:
                continue
            host = addresses[0]
            node_id = str(getattr(item, "node_id", "") or getattr(item, "instance", ""))
            try:
                if getattr(item, "public_key", ""):
                    node = _nodes(request).register_candidate(
                        node_id, base_url=f"http://{host}:{int(item.port)}",
                        public_key=str(item.public_key), source="mdns",
                    )
                    ingested.append({"node_id": node["node_id"], "status": node["status"]})
                else:
                    ingested.extend(_nodes(request).ingest_discovery(
                        [{"node_id": node_id, "host": host, "port": int(item.port)}]
                    ))
            except NodeRegistryError as exc:
                ingested.append({"node_id": node_id, "error": exc.code})
        _audit_at(request, "node.discover", detail=str(len(ingested)))
        return {"ok": True, "count": len(ingested), "candidates": ingested,
                "note": "mDNS 只产出候选；信任必须显式给出公钥指纹。"}

    @app.post("/api/admin/nodes/trust", include_in_schema=False)
    async def nodes_trust(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            capabilities = body.get("capabilities") if isinstance(body.get("capabilities"), list) else []
            node = _nodes(request).trust(
                str(body.get("node_id") or ""),
                expected_fingerprint=str(body.get("expected_fingerprint") or ""),
                capabilities=capabilities,
                allow_private=_bool(body, "allow_private", False),
            )
        except NodeRegistryError as exc:
            return _error(exc)
        _audit_at(request, "node.trust", target=str(node["node_id"]))
        return {"ok": True, "node": node}

    @app.post("/api/admin/nodes/{node_id}/heartbeat", include_in_schema=False)
    async def nodes_heartbeat(request: Request, node_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            capabilities = body.get("capabilities") if isinstance(body.get("capabilities"), list) else None
            node = _nodes(request).heartbeat(
                node_id, busy=_bool(body, "busy", False), capabilities=capabilities
            )
        except NodeRegistryError as exc:
            return _error(exc)
        return {"ok": True, "node": node}

    @app.post("/api/admin/nodes/{node_id}/revoke", include_in_schema=False)
    async def nodes_revoke(request: Request, node_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            node = _nodes(request).revoke(node_id, reason=str(body.get("reason") or ""))
        except NodeRegistryError as exc:
            return _error(exc)
        _audit_at(request, "node.revoke", target=node_id)
        return {"ok": True, "node": node}

    # ------------------------------------------------------ service registry
    @app.get("/api/admin/services", include_in_schema=False)
    async def services_list(request: Request, status: str = "", limit: int = 50,
                            _settings: Any = Depends(require_admin)) -> Any:
        try:
            rows = _services(request).list(status=status, limit=limit)
        except ServiceRegistryError as exc:
            return _error(exc)
        return {"ok": True, "services": rows}

    @app.post("/api/admin/services/trust", include_in_schema=False)
    async def services_trust(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            service = _services(request).trust(
                str(body.get("service_id") or ""),
                public_key=str(body.get("public_key") or ""),
                note=str(body.get("note") or ""),
            )
        except ServiceRegistryError as exc:
            return _error(exc)
        _audit_at(request, "service.trust", target=str(service["service_id"]))
        return {"ok": True, "service": service}

    @app.post("/api/admin/services/{service_id}/rotate", include_in_schema=False)
    async def services_rotate(request: Request, service_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            service = _services(request).rotate(
                service_id,
                new_public_key=str(body.get("new_public_key") or ""),
                note=str(body.get("note") or ""),
            )
        except ServiceRegistryError as exc:
            return _error(exc)
        _audit_at(request, "service.rotate", target=service_id)
        return {"ok": True, "service": service}

    @app.post("/api/admin/services/{service_id}/revoke", include_in_schema=False)
    async def services_revoke(request: Request, service_id: str, _settings: Any = Depends(require_admin)) -> Any:
        try:
            body = await _admin_body(request)
            service = _services(request).revoke(service_id, reason=str(body.get("reason") or ""))
        except ServiceRegistryError as exc:
            return _error(exc)
        _audit_at(request, "service.revoke", target=service_id)
        return {"ok": True, "service": service}

    # ------------------------------------------------------- machine routes
    @app.post("/api/pap/v1/bot/tasks", include_in_schema=False)
    async def pap_bot_task(request: Request) -> Any:
        limited = _limiter(request, "pap_bot")
        if limited is not None:
            return limited
        try:
            body = await _read_json(request)
            return await _dispatcher(request).handle_suite_task(body)
        except (EcoError, PapSuiteError) as exc:
            return _error(exc)

    @app.post("/api/pap/v1/node/callback", include_in_schema=False)
    async def pap_node_callback(request: Request) -> Any:
        limited = _limiter(request, "pap_node")
        if limited is not None:
            return limited
        try:
            body = await _read_json(request)
            return _dispatcher(request).record_node_callback(body)
        except (EcoError, PapNodeError) as exc:
            return _error(exc)

    @app.post("/api/pap/v1/tasks/node-callback", include_in_schema=False)
    async def pap_task_node_callback(request: Request) -> Any:
        """worker 投回的任务回调：十二键信封验签后写入统一任务账本（幂等）。"""
        limited = _limiter(request, "pap_task_node")
        if limited is not None:
            return limited
        stack = getattr(request.app.state, "stack", None)
        verifier = getattr(stack, "node_verifier", None) if stack is not None else None
        if verifier is None:
            return _error(EcoError("not_available", "节点回调校验器未装配", status_code=503))
        try:
            body = await _read_json(request)
            node_id = str(body.get("node_id") or "")
            callback = body.get("callback")
            raw_task_id = callback.get("task_id") if isinstance(callback, Mapping) else ""
            bus = _tasks(request)
            task = bus.get(str(raw_task_id or ""))
            if task["channel"] != "node":
                raise TaskError("channel_mismatch", "该任务不走节点通道", 400)
            if str(task["target"]) != node_id:
                raise TaskError("node_mismatch", "回调节点与任务目标不一致", 403)
            envelope = verifier.verify(
                callback,
                expected_task_id=str(task["task_id"]),
                expected_capability=str(task["capability"]),
                node_id=node_id,
            )
            outcome = bus.record_callback(
                str(task["task_id"]),
                channel="node",
                dedupe_id=str(envelope.get("message_id") or ""),
                outcome=str(envelope.get("status") or ""),
                result=envelope.get("result") if isinstance(envelope.get("result"), Mapping) else None,
                error_code=str(envelope.get("error_code") or ""),
                actor=f"node:{node_id}"[:64],
            )
        except (EcoError, TaskError, NodeRegistryError, PapNodeError) as exc:
            return _error(exc)
        _audit_at(request, "task.callback", target=str(task["task_id"]), detail="node")
        return {"ok": True, "duplicate": bool(outcome.get("duplicate")), "task": public_view(outcome["task"])}

    @app.post("/api/pap/v1/tasks/suite-callback", include_in_schema=False)
    async def pap_task_suite_callback(request: Request) -> Any:
        """hub 投回的 ``pap.callback``：九键信封验签 + nonce 单次后写入任务账本。"""
        limited = _limiter(request, "pap_task_suite")
        if limited is not None:
            return limited
        stack = getattr(request.app.state, "stack", None)
        adapter = getattr(stack, "suite_adapter", None) if stack is not None else None
        if adapter is None:
            return _error(EcoError("not_available", "Suite 回调适配器未装配", status_code=503))
        try:
            body = await _read_json(request)
            service_id = str(body.get("service_id") or "")
            verified = adapter.verify_callback(body.get("callback"), service_id=service_id)
            envelope = verified["envelope"]
            callback = verified["callback"]
            bus = _tasks(request)
            task = bus.get(str(envelope["task_id"]))
            if task["channel"] != "suite":
                raise TaskError("channel_mismatch", "该任务不走 Suite 通道", 400)
            if str(task["target"]) != service_id:
                raise TaskError("service_mismatch", "回调服务与任务目标不一致", 403)
            outcome = bus.record_callback(
                str(task["task_id"]),
                channel="suite",
                dedupe_id=str(envelope["nonce"]),
                outcome=str(callback["status"]),
                result=callback.get("result"),
                error_code=str((callback.get("error") or {}).get("code") or ""),
                actor=f"suite:{service_id}"[:64],
            )
        except (EcoError, TaskError, ServiceRegistryError) as exc:
            return _error(exc)
        _audit_at(request, "task.callback", target=str(task["task_id"]), detail="suite")
        return {"ok": True, "duplicate": bool(outcome.get("duplicate")), "task": public_view(outcome["task"])}


async def _admin_body(request: Request) -> Dict[str, Any]:
    raw = await request.body()
    if not raw:
        return {}
    if len(raw) > 2 * 1024 * 1024:
        raise EcoError("body_too_large", "管理报文超过 2 MiB", status_code=413)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise EcoError("body_invalid", "请求体不是合法 JSON") from None
    if not isinstance(parsed, dict):
        raise EcoError("body_invalid", "请求体必须是 JSON 对象")
    return parsed


def _audit(request: Request, action: str, detail: str) -> None:
    stack = getattr(request.app.state, "stack", None)
    db = getattr(stack, "db", None) if stack is not None else None
    if db is not None:
        admin_audit.record(db, action, target="self-update", detail=str(detail)[:128])


__all__ = ["MAX_INBOUND_BYTES", "add_eco_routes"]
