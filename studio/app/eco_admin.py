"""PAP 生态与自更新的 HTTP 面。

管理路由：``/api/admin/pap/*``、``/api/admin/self-update/*``（全部要求管理令牌）。
机器路由：``POST /api/pap/v1/bot/tasks``（hub 入站）、``POST /api/pap/v1/node/callback``
（Mac Node 回调）——签名自证、限流、1 MiB 报文上限，不读管理令牌。
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict

from fastapi import Depends, Request
from fastapi.responses import JSONResponse

from . import admin_audit, rate_limit
from .auto_update import AutoUpdater, UpdateError
from .eco_dispatcher import EcoDispatcher, EcoError
from .pap_node import PapNodeError
from .pap_suite import PapSuiteError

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
