"""统一 Agent 执行器接口与六种内置执行器。

执行器只负责「把一份已授权的请求跑完」，不碰任务状态机、不写审计、不决定
审批——那些是 :mod:`app.task_runtime` 的职责。这样同一份执行器既能被本地
独立运行使用，也能被工作流节点、Open API 与 PAP 通道复用。

取消语义是真实资源回收：``start()`` 返回句柄，``cancel()`` 取消内部
asyncio 任务、等待退出并调用执行器登记的清理钩子，回执里说明是否确认。
远端通道（Mac Node / Service Suite）没有对端的取消能力，回执必须如实返回
``supported=False``，绝不伪造成功。
"""

from __future__ import annotations

import asyncio
import inspect
import json
import secrets
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Mapping, Optional, Tuple
from urllib.parse import urlsplit

from . import net_guard


class ExecutorError(RuntimeError):
    """可进审计的执行错误：只带稳定错误码与短说明。"""

    def __init__(self, code: str, detail: str = "", *, retryable: bool = False) -> None:
        self.code = str(code)
        self.detail = str(detail or code)[:256]
        self.retryable = bool(retryable)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


@dataclass
class ExecutionRequest:
    task_id: str
    bot_id: str = ""
    executor_ref: str = ""
    payload: Mapping[str, Any] = field(default_factory=dict)
    timeout_seconds: float = 120.0
    trace_id: str = ""
    correlation_id: str = ""
    permissions: Tuple[str, ...] = ()


@dataclass
class ExecutionHandle:
    handle_ref: str
    task_id: str
    executor_kind: str
    accepted_at: float
    meta: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    status: str
    output: Mapping[str, Any] = field(default_factory=dict)
    error_code: str = ""
    detail: str = ""
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CancelReceipt:
    supported: bool
    confirmed: bool
    detail: str = ""
    cancelled_at: float = 0.0

    def to_body(self) -> Dict[str, Any]:
        return {
            "supported": self.supported,
            "confirmed": self.confirmed,
            "detail": self.detail,
            "cancelled_at": self.cancelled_at,
        }


class AgentExecutor(ABC):
    """所有执行器的共同契约；``kind`` 是稳定字符串，写审计与注册表键。"""

    kind: str = ""
    #: 协议是否真的支持取消。不支持时 TaskRuntime 不把任务推进 CANCEL_REQUESTED，
    #: 免得留下一个永远等不到确认的中间态。
    supports_cancel: bool = True

    @abstractmethod
    def initialize(self) -> None: ...

    @abstractmethod
    def validate(self, request: ExecutionRequest) -> None: ...

    @abstractmethod
    def start(self, request: ExecutionRequest) -> ExecutionHandle: ...

    @abstractmethod
    async def wait(self, handle: ExecutionHandle, *, timeout: Optional[float] = None) -> ExecutionResult: ...

    @abstractmethod
    async def cancel(self, handle: ExecutionHandle) -> CancelReceipt: ...

    @abstractmethod
    def get_status(self, handle: ExecutionHandle) -> str: ...

    @abstractmethod
    def recover(self, handle: ExecutionHandle) -> Dict[str, Any]: ...

    @abstractmethod
    def dispose(self) -> None: ...

    def describe(self) -> Dict[str, Any]:
        return {"kind": self.kind, "class": type(self).__name__}


class BaseExecutor(AgentExecutor):
    """进程内执行：asyncio 任务 + 句柄表 + 清理钩子。"""

    kind = "base"

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        self.clock = clock
        self.initialized = False
        self._runs: Dict[str, Tuple[ExecutionHandle, asyncio.Task, Optional[Callable[[], Any]]]] = {}
        self._cleanups: Dict[str, Callable[[], Any]] = {}

    def initialize(self) -> None:
        self.initialized = True

    def validate(self, request: ExecutionRequest) -> None:
        if not self.initialized:
            raise ExecutorError("executor_not_initialized", f"{self.kind} 未 initialize()")
        if not str(request.task_id or "").strip():
            raise ExecutorError("task_id_missing", "执行请求缺 task_id")
        if float(request.timeout_seconds or 0) <= 0:
            raise ExecutorError("timeout_invalid", "timeout_seconds 必须为正")

    def start(self, request: ExecutionRequest) -> ExecutionHandle:
        self.validate(request)
        handle = ExecutionHandle(
            handle_ref="h-" + secrets.token_hex(8),
            task_id=request.task_id,
            executor_kind=self.kind,
            accepted_at=float(self.clock()),
        )
        task = asyncio.get_running_loop().create_task(self._drive(request, handle))
        self._runs[handle.handle_ref] = (handle, task, None)
        return handle

    async def _drive(self, request: ExecutionRequest, handle: ExecutionHandle) -> ExecutionResult:
        started = float(self.clock())
        try:
            result = await self._execute(request, handle)
        except asyncio.CancelledError:
            raise
        except ExecutorError as exc:
            result = ExecutionResult(
                status="failed", error_code=exc.code, detail=exc.detail,
                metrics={"duration_ms": round((float(self.clock()) - started) * 1000.0, 3)},
            )
        except Exception as exc:  # noqa: BLE001 - 执行器内部故障只暴露类型名
            result = ExecutionResult(
                status="failed", error_code="executor_crashed",
                detail=type(exc).__name__,
                metrics={"duration_ms": round((float(self.clock()) - started) * 1000.0, 3)},
            )
        result.metrics.setdefault(
            "duration_ms", round((float(self.clock()) - started) * 1000.0, 3)
        )
        return result

    @abstractmethod
    async def _execute(self, request: ExecutionRequest, handle: ExecutionHandle) -> ExecutionResult: ...

    async def wait(self, handle: ExecutionHandle, *, timeout: Optional[float] = None) -> ExecutionResult:
        entry = self._runs.get(handle.handle_ref)
        if entry is None:
            raise ExecutorError("handle_not_found", "执行句柄不存在或已结束")
        _, task, _ = entry
        try:
            if timeout is None:
                return await asyncio.shield(task)
            return await asyncio.wait_for(asyncio.shield(task), float(timeout))
        except asyncio.TimeoutError:
            raise ExecutorError("executor_timeout", "执行超时，已触发取消", retryable=False) from None
        finally:
            if task.done():
                self._runs.pop(handle.handle_ref, None)

    async def cancel(self, handle: ExecutionHandle) -> CancelReceipt:
        entry = self._runs.pop(handle.handle_ref, None)
        cleanup = self._cleanups.pop(handle.handle_ref, None)
        if entry is None:
            return CancelReceipt(False, False, "not_running", float(self.clock()))
        _, task, _ = entry
        if task.done():
            self._run_cleanup(cleanup)
            return CancelReceipt(True, False, "already_finished", float(self.clock()))
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):  # noqa: BLE001 - 取消就是收线
            pass
        self._run_cleanup(cleanup)
        return CancelReceipt(True, True, "cancelled", float(self.clock()))

    @staticmethod
    def _run_cleanup(cleanup: Optional[Callable[[], Any]]) -> None:
        if cleanup is None:
            return
        try:
            value = cleanup()
            if inspect.isawaitable(value):
                asyncio.get_running_loop().create_task(value)
        except Exception:  # noqa: BLE001 - 清理失败不掩盖取消结果
            pass

    def register_cleanup(self, handle_ref: str, cleanup: Callable[[], Any]) -> None:
        self._cleanups[handle_ref] = cleanup

    def get_status(self, handle: ExecutionHandle) -> str:
        entry = self._runs.get(handle.handle_ref)
        if entry is None:
            return "finished"
        task = entry[1]
        return "finished" if task.done() else "running"

    def recover(self, handle: ExecutionHandle) -> Dict[str, Any]:
        # 进程内任务不跨进程存活：重启后唯一诚实的答案就是丢失。
        return {"state": "lost", "detail": "in-process execution does not survive restart"}

    def dispose(self) -> None:
        for handle_ref, (_, task, _) in list(self._runs.items()):
            task.cancel()
            self._run_cleanup(self._cleanups.pop(handle_ref, None))
        self._runs.clear()
        self.initialized = False


class LocalExecutor(BaseExecutor):
    """注册在进程内的本地函数/协程；零外部依赖路径的默认执行器。"""

    kind = "local"

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        super().__init__(clock=clock)
        self._functions: Dict[str, Callable[..., Any]] = {}

    def register(self, name: str, function: Callable[..., Any]) -> None:
        key = str(name or "").strip()
        if not key:
            raise ExecutorError("function_name_invalid", "本地函数名不能为空")
        if not callable(function):
            raise ExecutorError("function_not_callable", f"{key} 不是可调用对象")
        self._functions[key] = function

    def names(self) -> list:
        return sorted(self._functions)

    def validate(self, request: ExecutionRequest) -> None:
        super().validate(request)
        name = str(request.executor_ref or request.payload.get("function") or "")
        if name not in self._functions:
            raise ExecutorError("local_function_missing", f"未注册的本地函数：{name!r}")

    async def _execute(self, request: ExecutionRequest, handle: ExecutionHandle) -> ExecutionResult:
        name = str(request.executor_ref or request.payload.get("function") or "")
        function = self._functions[name]
        arguments = request.payload.get("input", request.payload.get("arguments", {}))
        if isinstance(arguments, Mapping):
            value = function(**dict(arguments))
        else:
            value = function(arguments)
        if inspect.isawaitable(value):
            value = await value
        return ExecutionResult(status="succeeded", output={"result": _jsonable(value)})


class PluginExecutor(BaseExecutor):
    """进程内插件入口；与 LocalExecutor 分开，便于按 Bot 隔离授权。"""

    kind = "plugin"

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        super().__init__(clock=clock)
        self._plugins: Dict[str, Callable[..., Any]] = {}

    def register(self, plugin_id: str, function: Callable[..., Any]) -> None:
        key = str(plugin_id or "").strip()
        if not key:
            raise ExecutorError("plugin_id_invalid", "plugin_id 不能为空")
        if not callable(function):
            raise ExecutorError("plugin_not_callable", f"{key} 不是可调用对象")
        self._plugins[key] = function

    def names(self) -> list:
        return sorted(self._plugins)

    def validate(self, request: ExecutionRequest) -> None:
        super().validate(request)
        name = str(request.executor_ref or request.payload.get("plugin") or "")
        if name not in self._plugins:
            raise ExecutorError("plugin_missing", f"未注册的插件：{name!r}")

    async def _execute(self, request: ExecutionRequest, handle: ExecutionHandle) -> ExecutionResult:
        name = str(request.executor_ref or request.payload.get("plugin") or "")
        function = self._plugins[name]
        payload = dict(request.payload.get("input", request.payload))
        value = function(request.bot_id, payload)
        if inspect.isawaitable(value):
            value = await value
        return ExecutionResult(status="succeeded", output={"result": _jsonable(value)})


class ProviderExecutor(BaseExecutor):
    """直连 LLM/AI Provider，不经过 Mac Node。

    ``chat_fn`` 由装配层注入 :class:`app.provider_registry.ProviderRegistry` 的
    ``chat``（或任何同形状可调用对象），因此本模块不 import 具体 Provider。
    """

    kind = "provider"

    def __init__(self, chat_fn: Callable[..., Awaitable[Any]], *, clock: Callable[[], float] = time.time) -> None:
        super().__init__(clock=clock)
        if not callable(chat_fn):
            raise ExecutorError("chat_fn_missing", "ProviderExecutor 需要 chat 可调用对象")
        self._chat = chat_fn

    async def _execute(self, request: ExecutionRequest, handle: ExecutionHandle) -> ExecutionResult:
        messages = request.payload.get("messages")
        if not isinstance(messages, list) or not messages:
            prompt = str(request.payload.get("prompt") or request.payload.get("input") or "")
            messages = [{"role": "user", "content": prompt}]
        reply = await self._chat(
            request.bot_id,
            messages,
            timeout=float(request.timeout_seconds),
            correlation_id=request.correlation_id or request.task_id,
        )
        content = getattr(reply, "content", None)
        if content is None and isinstance(reply, Mapping):
            content = reply.get("content", "")
        return ExecutionResult(
            status="succeeded",
            output={
                "content": str(content or "")[:65536],
                "provider_id": str(getattr(reply, "provider_id", "") or ""),
                "model": str(getattr(reply, "model", "") or ""),
                "latency_ms": float(getattr(reply, "latency_ms", 0.0) or 0.0),
            },
        )


class MCPExecutor(BaseExecutor):
    """标准 MCP ``tools/call``（JSON-RPC 2.0 over HTTP）。

    ``transport`` 可注入以便离线自检；默认实现用 ``urllib`` 在子线程里发请求。
    URL 先过 :func:`app.net_guard.check_url`：远端必须 https，回环放行。
    """

    kind = "mcp"

    def __init__(
        self,
        *,
        transport: Optional[Callable[[str, Mapping[str, str], Mapping[str, Any], float], Awaitable[Any]]] = None,
        allow_loopback: bool = True,
        clock: Callable[[], float] = time.time,
    ) -> None:
        super().__init__(clock=clock)
        self._transport = transport or _urllib_mcp_transport
        self._allow_loopback = bool(allow_loopback)

    def validate(self, request: ExecutionRequest) -> None:
        super().validate(request)
        url = str(request.payload.get("server_url") or request.executor_ref or "")
        try:
            net_guard.check_url(url, allow_loopback=self._allow_loopback)
        except net_guard.EgressBlocked as exc:
            raise ExecutorError("mcp_url_blocked", str(exc)) from None
        if not str(request.payload.get("tool") or "").strip():
            raise ExecutorError("mcp_tool_missing", "MCP 请求缺 tool 名")

    async def _execute(self, request: ExecutionRequest, handle: ExecutionHandle) -> ExecutionResult:
        url = str(request.payload.get("server_url") or request.executor_ref or "")
        body = {
            "jsonrpc": "2.0",
            "id": int(handle.accepted_at * 1000) % 2_000_000_000,
            "method": "tools/call",
            "params": {
                "name": str(request.payload.get("tool") or ""),
                "arguments": dict(request.payload.get("arguments") or {}),
            },
        }
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        response = await self._transport(
            url, headers, body, max(1.0, float(request.timeout_seconds))
        )
        if not isinstance(response, Mapping):
            raise ExecutorError("mcp_bad_response", "MCP 响应不是对象")
        if response.get("error"):
            error = response.get("error") if isinstance(response.get("error"), Mapping) else {}
            raise ExecutorError(
                "mcp_error",
                f"{error.get('code', '')}:{str(error.get('message', ''))[:96]}",
            )
        result = response.get("result")
        if not isinstance(result, Mapping):
            raise ExecutorError("mcp_bad_result", "MCP result 不是对象")
        return ExecutionResult(
            status="succeeded",
            output={"result": _jsonable(result), "is_error": bool(result.get("isError"))},
        )


class RemoteNodeExecutor(AgentExecutor):
    """Mac Node worker 通道。

    PAP node 协议既没有取消方法，也没有任务状态查询：派发回执只证明对端
    **接收**了任务，不等于执行成功。因此 ``supports_cancel=False``，且只有
    注入 ``status_fn``（读回调落盘）时才等待真实结果；没有探针时如实返回
    ``remote_result_unverified``，绝不把回执当成功。
    """

    kind = "remote_node"
    supports_cancel = False

    def __init__(
        self,
        dispatch_fn: Callable[..., Awaitable[Any]],
        *,
        status_fn: Optional[Callable[[str], Awaitable[Any]]] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._dispatch = dispatch_fn
        self._status = status_fn
        self.clock = clock
        self.initialized = False
        self._runs: Dict[str, Tuple[ExecutionHandle, asyncio.Task]] = {}
        self._results: Dict[str, ExecutionResult] = {}

    def initialize(self) -> None:
        self.initialized = True

    def validate(self, request: ExecutionRequest) -> None:
        if not self.initialized:
            raise ExecutorError("executor_not_initialized", "remote_node 未 initialize()")
        if not str(request.executor_ref or "").strip():
            raise ExecutorError("node_id_missing", "远端节点执行需要 executor_ref=node_id")
        if not str(request.payload.get("capability") or "").strip():
            raise ExecutorError("capability_missing", "远端节点执行需要 payload.capability")

    def start(self, request: ExecutionRequest) -> ExecutionHandle:
        self.validate(request)
        handle = ExecutionHandle(
            handle_ref="h-" + secrets.token_hex(8),
            task_id=request.task_id,
            executor_kind=self.kind,
            accepted_at=float(self.clock()),
            meta={"node_id": request.executor_ref},
        )
        task = asyncio.get_running_loop().create_task(self._drive(request, handle))
        self._runs[handle.handle_ref] = (handle, task)
        return handle

    async def _drive(self, request: ExecutionRequest, handle: ExecutionHandle) -> ExecutionResult:
        try:
            receipt = await self._dispatch(
                node_id=request.executor_ref,
                capability=str(request.payload.get("capability") or ""),
                payload=dict(request.payload.get("input") or {}),
                task_id=request.task_id,
            )
        except Exception as exc:  # noqa: BLE001 - 只暴露错误码/类型名
            code = str(getattr(exc, "code", "") or type(exc).__name__)
            return ExecutionResult(status="failed", error_code=code, detail=str(getattr(exc, "detail", ""))[:128])
        remote_id = str(
            (receipt or {}).get("task_id") if isinstance(receipt, Mapping) else receipt or ""
        )
        handle.meta["remote_task_id"] = remote_id
        if self._status is None:
            return ExecutionResult(
                status="failed",
                error_code="remote_result_unverified",
                detail="PAP 派发回执只代表接收；没有状态探针时不能判定执行成功",
                output={"receipt": _jsonable(receipt)},
                metrics={"remote_dispatch": True},
            )
        deadline = float(self.clock()) + max(1.0, float(request.timeout_seconds))
        last_error = ""
        while True:
            try:
                state = await self._status(remote_id or request.task_id)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - 探针失败继续重试到截止
                last_error = str(getattr(exc, "code", "") or type(exc).__name__)
                state = None
            if isinstance(state, Mapping):
                status = str(state.get("status") or "").lower()
                if status in ("succeeded", "success", "completed", "ok"):
                    return ExecutionResult(
                        status="succeeded",
                        output={"receipt": _jsonable(receipt), "result": _jsonable(state.get("result"))},
                        metrics={"remote_dispatch": True, "remote_result": True},
                    )
                if status in ("failed", "error", "cancelled", "canceled", "dead"):
                    return ExecutionResult(
                        status="failed",
                        error_code=str(state.get("error_code") or "remote_failed")[:64],
                        detail=str(state.get("detail") or "")[:128],
                        output={"receipt": _jsonable(receipt)},
                    )
            if float(self.clock()) >= deadline:
                return ExecutionResult(
                    status="failed",
                    error_code=last_error or "remote_timeout",
                    detail="远端结果在期限内没有回调",
                    output={"receipt": _jsonable(receipt)},
                )
            await asyncio.sleep(0.5)

    async def wait(self, handle: ExecutionHandle, *, timeout: Optional[float] = None) -> ExecutionResult:
        entry = self._runs.get(handle.handle_ref)
        if entry is None:
            cached = self._results.get(handle.handle_ref)
            if cached is not None:
                return cached
            raise ExecutorError("handle_not_found", "远端执行句柄不存在")
        task = entry[1]
        try:
            result = await asyncio.wait_for(asyncio.shield(task), timeout)
        except asyncio.TimeoutError:
            raise ExecutorError("executor_timeout", "远端派发等待超时", retryable=False) from None
        finally:
            if task.done():
                self._runs.pop(handle.handle_ref, None)
        self._results[handle.handle_ref] = result
        return result

    async def cancel(self, handle: ExecutionHandle) -> CancelReceipt:
        # 协议没有 cancel 方法：不谎报取消成功，也不停止本地等待（对端仍在跑）。
        return CancelReceipt(False, False, "pap_node_lacks_cancel_capability", float(self.clock()))

    def get_status(self, handle: ExecutionHandle) -> str:
        entry = self._runs.get(handle.handle_ref)
        if entry is None:
            return "finished" if handle.handle_ref in self._results else "unknown"
        return "finished" if entry[1].done() else "running"

    def recover(self, handle: ExecutionHandle) -> Dict[str, Any]:
        return {
            "state": "unknown",
            "detail": "remote node execution state cannot be confirmed without a status probe",
            "remote_task_id": handle.meta.get("remote_task_id", ""),
            "has_status_probe": self._status is not None,
        }

    def dispose(self) -> None:
        for _, task in self._runs.values():
            task.cancel()
        self._runs.clear()
        self._results.clear()
        self.initialized = False


class ExternalServiceExecutor(RemoteNodeExecutor):
    """Service Suite hub 通道；同样受限于对端协议能力，取消回执如实声明。"""

    kind = "external_service"

    def validate(self, request: ExecutionRequest) -> None:
        if not self.initialized:
            raise ExecutorError("executor_not_initialized", "external_service 未 initialize()")
        if not str(request.payload.get("capability") or "").strip():
            raise ExecutorError("capability_missing", "服务通道执行需要 payload.capability")

    def recover(self, handle: ExecutionHandle) -> Dict[str, Any]:
        return {
            "state": "unknown",
            "detail": "service suite dispatch receipts are not persisted by the hub",
            "has_status_probe": self._status is not None,
        }


class ExecutorRegistry:
    """按 kind 注册执行器；默认只含本地执行器，外部通道必须显式启用。"""

    def __init__(self) -> None:
        self._executors: Dict[str, AgentExecutor] = {}
        self._enabled: Dict[str, bool] = {}

    def register(self, executor: AgentExecutor, *, enabled: bool = True) -> None:
        kind = str(executor.kind or "")
        if not kind:
            raise ExecutorError("executor_kind_invalid", "执行器必须声明 kind")
        self._executors[kind] = executor
        self._enabled[kind] = bool(enabled)

    def enable(self, kind: str, enabled: bool) -> None:
        if kind not in self._executors:
            raise ExecutorError("executor_unknown", f"未注册执行器 {kind!r}")
        self._enabled[kind] = bool(enabled)

    def get(self, kind: str) -> AgentExecutor:
        executor = self._executors.get(str(kind or ""))
        if executor is None:
            raise ExecutorError("executor_unknown", f"未注册执行器 {kind!r}")
        if not self._enabled.get(str(kind), False):
            raise ExecutorError("executor_disabled", f"执行器 {kind!r} 未启用")
        return executor

    def initialize_all(self) -> None:
        for executor in self._executors.values():
            executor.initialize()

    def dispose_all(self) -> None:
        for executor in self._executors.values():
            executor.dispose()

    def status(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for kind, executor in sorted(self._executors.items()):
            out[kind] = {**executor.describe(), "enabled": bool(self._enabled.get(kind, False))}
        return out

    def kinds(self, *, enabled_only: bool = True) -> list:
        return [
            kind for kind in sorted(self._executors)
            if not enabled_only or self._enabled.get(kind, False)
        ]


def _jsonable(value: Any) -> Any:
    """执行器输出先收敛成可 JSON 的形状；未知对象只留类型名。"""
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        pass
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return f"<{type(value).__name__}>"


async def _urllib_mcp_transport(
    url: str,
    headers: Mapping[str, str],
    body: Mapping[str, Any],
    timeout: float,
) -> Any:
    import urllib.error
    import urllib.request

    data = json.dumps(dict(body), ensure_ascii=False).encode("utf-8")

    def _send() -> Any:
        request = urllib.request.Request(url, data=data, headers=dict(headers), method="POST")
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    try:
        return await asyncio.to_thread(_send)
    except urllib.error.URLError as exc:
        raise ExecutorError("mcp_unreachable", str(exc.reason)[:128], retryable=True) from None
    except (TimeoutError, OSError) as exc:
        raise ExecutorError("mcp_unreachable", type(exc).__name__, retryable=True) from None
    except ValueError as exc:
        raise ExecutorError("mcp_bad_json", str(exc)[:128]) from None


__all__ = (
    "AgentExecutor",
    "BaseExecutor",
    "CancelReceipt",
    "ExecutionHandle",
    "ExecutionRequest",
    "ExecutionResult",
    "ExecutorError",
    "ExecutorRegistry",
    "ExternalServiceExecutor",
    "LocalExecutor",
    "MCPExecutor",
    "PluginExecutor",
    "ProviderExecutor",
    "RemoteNodeExecutor",
)
