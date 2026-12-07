"""统一错误封套与 FastAPI 异常处理器。

对外只暴露稳定结构 ``{"ok": false, "error_code": <int>, "error": <str>,
"description": <str>, "request_id": <str>}``，绝不返回 Python 堆栈或内部路径。
内部日志保留完整异常与 Request ID，便于定位。``HTTPException`` 仍按 FastAPI 的
``detail`` 形状返回（管理路由与既有客户端依赖该形状），只是补上 ``X-Request-ID``。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

log = logging.getLogger("popopx.studio.errors")


class StudioError(Exception):
    """带稳定状态码与错误串的基类；子类只声明类属性。"""

    status_code = 500
    error = "internal"
    description = "服务器内部错误"

    def __init__(self, description: str = "", *, status_code: Optional[int] = None,
                 error: Optional[str] = None, detail: Any = None) -> None:
        super().__init__(description or self.description)
        if description:
            self.description = description
        if status_code is not None:
            self.status_code = status_code
        if error is not None:
            self.error = error
        self.detail = detail


class AuthenticationError(StudioError):
    status_code = 401
    error = "unauthenticated"
    description = "缺少或错误的凭证"


class AuthorizationError(StudioError):
    status_code = 403
    error = "forbidden"
    description = "没有执行该操作的权限"


class ValidationError(StudioError):
    status_code = 400
    error = "validation"
    description = "请求参数不合法"


class ResourceNotFoundError(StudioError):
    status_code = 404
    error = "not_found"
    description = "资源不存在"


class RateLimitError(StudioError):
    status_code = 429
    error = "rate_limited"
    description = "请求过于频繁，请稍后再试"

    def __init__(self, description: str = "", *, retry_after: float = 1.0) -> None:
        super().__init__(description)
        self.retry_after = max(0.0, float(retry_after))


class ToolExecutionError(StudioError):
    status_code = 502
    error = "tool_execution"
    description = "工具执行失败"


class WorkflowExecutionError(StudioError):
    status_code = 400
    error = "workflow_execution"
    description = "工作流执行失败"


class ExternalServiceError(StudioError):
    status_code = 502
    error = "external_service"
    description = "外部服务不可用或返回异常"


class DatabaseError(StudioError):
    status_code = 500
    error = "database"
    description = "数据库操作失败"


def request_id_of(request: Optional[Request]) -> str:
    if request is None:
        return ""
    state = getattr(request, "state", None)
    return str(getattr(state, "request_id", "") or "")


def error_payload(status_code: int, error: str, description: str,
                  request_id: str = "", **extra: Any) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "ok": False,
        "error_code": int(status_code),
        "error": error,
        "description": description,
    }
    if request_id:
        payload["request_id"] = request_id
    payload.update(extra)
    return payload


def install_error_handlers(app: FastAPI) -> None:
    """注册统一处理器；不接管 ``HTTPException`` 以保持既有 ``detail`` 形状。"""

    @app.exception_handler(StudioError)
    async def _studio_error(request: Request, exc: StudioError) -> JSONResponse:
        headers = {}
        if isinstance(exc, RateLimitError):
            headers["Retry-After"] = str(max(1, int(round(exc.retry_after))))
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(
                exc.status_code, exc.error, exc.description,
                request_id_of(request), **({"detail": exc.detail} if exc.detail is not None else {}),
            ),
            headers=headers or None,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # 只给字段路径与原因，不回显原始输入，避免把凭据带进响应/日志。
        problems = [
            {"loc": list(error.get("loc", [])), "msg": str(error.get("msg", ""))[:200]}
            for error in exc.errors()[:8]
        ]
        return JSONResponse(
            status_code=422,
            content=error_payload(
                422, "invalid_request", "请求参数不合法",
                request_id_of(request), problems=problems,
            ),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        rid = request_id_of(request)
        log.exception("未处理异常 rid=%s path=%s type=%s", rid, getattr(request, "url", None) and request.url.path,
                      type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content=error_payload(500, "internal", "服务器内部错误", rid),
        )


__all__ = (
    "AuthenticationError",
    "AuthorizationError",
    "DatabaseError",
    "ExternalServiceError",
    "RateLimitError",
    "ResourceNotFoundError",
    "StudioError",
    "ToolExecutionError",
    "ValidationError",
    "WorkflowExecutionError",
    "error_payload",
    "install_error_handlers",
    "request_id_of",
)
