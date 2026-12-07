"""结构化日志：Request/Trace ID、组件字段与统一脱敏。

* 每条日志都带 ``request_id`` / ``trace_id``（contextvars），跨线程/协程传播；
* ``STUDIO_LOG_FORMAT=json`` 时输出单行 JSON，默认 text 便于本地开发；
* 所有消息与字符串型附加字段都过 :func:`app.field_crypto.redact_text`，
  并按调用方提供的已知密钥（如管理令牌）做字面替换——令牌绝不落日志；
* HTTP 中间件只记录 **path**（不含查询串）、状态码与耗时，绝不记录请求头/请求体。
"""

from __future__ import annotations

import contextvars
import json
import logging
import re
import secrets
import time
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, Optional

from .field_crypto import redact_text

_request_id: contextvars.ContextVar[str] = contextvars.ContextVar("studio_request_id", default="")
_trace_id: contextvars.ContextVar[str] = contextvars.ContextVar("studio_trace_id", default="")

_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{8,96}$")

_known_secrets: list[str] = []


def new_request_id() -> str:
    return "req_" + secrets.token_hex(8)


def current_request_id() -> str:
    return _request_id.get()


def current_trace_id() -> str:
    return _trace_id.get()


def bind_request_id(value: str = "") -> contextvars.Token:
    rid = value if value and _REQUEST_ID_RE.match(value) else new_request_id()
    return _request_id.set(rid[:96])


def bind_trace_id(value: str = "") -> contextvars.Token:
    tid = value if value and _REQUEST_ID_RE.match(value) else secrets.token_hex(8)
    return _trace_id.set(tid[:96])


def reset_request_context(request_token: Any = None, trace_token: Any = None) -> None:
    if trace_token is not None:
        _trace_id.reset(trace_token)
    if request_token is not None:
        _request_id.reset(request_token)


def register_known_secrets(values: Iterable[Any]) -> None:
    for value in values:
        text = str(value or "")
        if len(text) >= 6 and text not in _known_secrets:
            _known_secrets.append(text)


def scrub(value: Any) -> str:
    return redact_text(value, *_known_secrets)


class _RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return scrub(super().format(record))


class JsonFormatter(logging.Formatter):
    """单行 JSON；附加字段按白名单抽取，未知字段不进日志。"""

    _FIELDS = (
        "component", "bot_id", "workflow_id", "agent_id", "operation",
        "result", "duration_ms", "method", "path", "status", "client",
    )

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": scrub(record.getMessage()),
            "request_id": current_request_id(),
            "trace_id": current_trace_id(),
        }
        for name in self._FIELDS:
            value = getattr(record, name, None)
            if value in (None, ""):
                continue
            payload[name] = scrub(value) if isinstance(value, str) else value
        if record.exc_info:
            # 异常类型与消息足够定位；堆栈只进 text 模式，避免 JSON 行被撑爆。
            payload["error_type"] = record.exc_info[0].__name__ if record.exc_info[0] else ""
            if not record.exc_text:
                record.exc_text = self.formatException(record.exc_info)
            payload["error"] = scrub(record.exc_text.splitlines()[0] if record.exc_text else "")
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging(*, level: str = "INFO", json_mode: bool = False,
                      secrets: Iterable[Any] = ()) -> None:
    """幂等配置根日志器；保留本地开发可读模式。"""
    register_known_secrets(secrets)
    root = logging.getLogger()
    handler = logging.StreamHandler()
    if json_mode:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(_RedactingFormatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"))
    # 去掉我们上次装的 Handler，保留第三方（uvicorn）自己的配置。
    for existing in list(root.handlers):
        if getattr(existing, "_studio_handler", False):
            root.removeHandler(existing)
    setattr(handler, "_studio_handler", True)
    root.addHandler(handler)
    if root.level == logging.NOTSET or root.level > getattr(logging, level.upper(), logging.INFO):
        root.setLevel(getattr(logging, level.upper(), logging.INFO))


class RequestContextMiddleware:
    """纯 ASGI 中间件：Request ID 注入 + 访问日志（不含查询串与请求头）。

    使用纯 ASGI 而非 ``BaseHTTPMiddleware``，避免在流式响应/SSE 上引入额外缓冲。
    """

    def __init__(self, app: Any, *, component: str = "http") -> None:
        self.app = app
        self.component = component
        self.log = logging.getLogger("popopx.studio.access")

    async def __call__(self, scope: Dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        headers = {key.decode("latin-1").lower(): value.decode("latin-1")
                   for key, value in scope.get("headers", [])}
        rid_token = bind_request_id(headers.get("x-request-id", ""))
        tid_token = bind_trace_id(headers.get("x-trace-id", ""))
        # Starlette 的 Request.state 就挂在 scope["state"] 上：错误处理器据此回填 request_id。
        scope.setdefault("state", {})["request_id"] = current_request_id()
        scope.setdefault("state", {})["trace_id"] = current_trace_id()
        started = time.perf_counter()
        status = {"code": 0}

        async def send_wrapper(message: Dict[str, Any]) -> None:
            if message.get("type") == "http.response.start":
                status["code"] = int(message.get("status", 0))
                raw_headers = list(message.get("headers") or [])
                raw_headers.append((b"x-request-id", current_request_id().encode("latin-1")))
                message = {**message, "headers": raw_headers}
            await send(message)

        path = str(scope.get("path") or "")
        method = str(scope.get("method") or "")
        client = scope.get("client") or ("", 0)
        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
            # 只记录 path：查询串可能含历史 token，绝不能进日志。
            self.log.info(
                "%s %s -> %s", method, path, status["code"] or "ERR",
                extra={
                    "component": self.component, "method": method, "path": path,
                    "status": status["code"], "client": str(client[0] if client else ""),
                    "duration_ms": duration_ms, "operation": "http.request",
                    "result": "ok" if status["code"] and status["code"] < 500 else "error",
                },
            )
            reset_request_context(rid_token, tid_token)


def log_event(component: str, operation: str, *, result: str = "ok",
              level: int = logging.INFO, duration_ms: Optional[float] = None,
              **fields: Any) -> None:
    """业务事件的统一入口；调用方不出现在这里的字段一律不落库。"""
    logging.getLogger(f"popopx.{component}").log(
        level, "%s %s", operation, result,
        extra={"component": component, "operation": operation, "result": result,
               "duration_ms": duration_ms, **fields},
    )


__all__ = (
    "JsonFormatter",
    "RequestContextMiddleware",
    "bind_request_id",
    "bind_trace_id",
    "configure_logging",
    "current_request_id",
    "current_trace_id",
    "log_event",
    "new_request_id",
    "register_known_secrets",
    "scrub",
)
