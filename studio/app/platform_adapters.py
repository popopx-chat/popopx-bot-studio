"""PAP v1 平台适配器：Chat / Node / Service / External PAP 四条可选通道。

协议版本 ``PAP_PROTOCOL_VERSION`` 与产品版本 ``APP_VERSION`` 解耦：对外只承诺
协议级兼容，不承诺产品版本号一致。四个适配器互相独立，任意组合可分别启用；
没配置、断连或协议不兼容时，``status()`` 如实展示 ``reachable``，本地 Agent
执行完全不受影响（适配器从不参与本地执行路径）。

``status()`` 不建 socket；只有显式调用 ``probe()`` 才会发出一次带超时的只读
探测。探测失败只记录在本适配器上，绝不抛出、绝不阻塞调用方。
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Awaitable, Callable, Dict, Mapping, Optional, Tuple

PAP_PROTOCOL_VERSION = "pap.v1"
PROBE_TIMEOUT_SECONDS = 5.0
REACHABLE_STATES = ("not_configured", "unknown", "ok", "failed", "skipped")


def _host_of(url: str) -> str:
    try:
        from urllib.parse import urlsplit

        return urlsplit(str(url or "")).hostname or ""
    except ValueError:
        return ""


class PlatformAdapter:
    """适配器基类：只读状态 + 一次性探测；永不参与本地执行。"""

    name = "adapter"
    capabilities: Tuple[str, ...] = ()

    def __init__(
        self,
        *,
        enabled: bool = False,
        configured: bool = False,
        detail: str = "",
        probe_fn: Optional[Callable[[], Awaitable[Mapping[str, Any]]]] = None,
        clock: Callable[[], float] = time.time,
        probe_timeout: float = PROBE_TIMEOUT_SECONDS,
    ) -> None:
        self._enabled = bool(enabled)
        self._configured = bool(configured)
        self._detail = str(detail)
        self._probe_fn = probe_fn
        self._clock = clock
        self.probe_timeout = max(0.1, float(probe_timeout))
        self._reachable = "unknown" if configured else "not_configured"
        self._last_error = ""
        self._last_probe_at = 0.0
        self._probe_detail = ""

    # ------------------------------------------------------------- 开关
    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        if not self._enabled:
            self._reachable = "skipped"
            self._probe_detail = "adapter_disabled"

    # ------------------------------------------------------------- 状态
    def status(self) -> Dict[str, Any]:
        if not self._configured:
            reachable = "not_configured"
        elif not self._enabled:
            reachable = "skipped"
        else:
            reachable = self._reachable
        return {
            "name": self.name,
            "enabled": self._enabled,
            "configured": self._configured,
            "reachable": reachable,
            "protocol_version": PAP_PROTOCOL_VERSION,
            "capabilities": list(self.capabilities),
            "detail": self._detail,
            "probe_detail": self._probe_detail,
            "last_error": self._last_error,
            "last_probe_at": self._last_probe_at,
        }

    # ------------------------------------------------------------- 探测
    async def probe(self) -> Dict[str, Any]:
        """带超时的只读探测；任何异常都收敛成状态，不外抛。"""
        if not self._configured:
            self._reachable = "not_configured"
            return self.status()
        if not self._enabled:
            self._reachable = "skipped"
            self._probe_detail = "adapter_disabled"
            return self.status()
        self._last_probe_at = float(self._clock())
        if self._probe_fn is None:
            self._reachable = "unknown"
            self._probe_detail = self._detail or "no_probe_available"
            return self.status()
        try:
            outcome = await asyncio.wait_for(self._probe_fn(), timeout=self.probe_timeout)
        except asyncio.TimeoutError:
            self._reachable = "failed"
            self._last_error = "probe_timeout"
            self._probe_detail = f"probe 超过 {self.probe_timeout:.0f}s"
            return self.status()
        except Exception as exc:  # noqa: BLE001 - 探测失败只记录
            self._reachable = "failed"
            self._last_error = f"{type(exc).__name__}: {str(exc)[:96]}"
            self._probe_detail = "probe_error"
            return self.status()
        data = dict(outcome) if isinstance(outcome, Mapping) else {}
        reachable = str(data.get("reachable") or "ok")
        self._reachable = reachable if reachable in REACHABLE_STATES else "unknown"
        self._probe_detail = str(data.get("detail") or "")[:128]
        self._last_error = ""
        return {**self.status(), "probe": data}

    def describe(self) -> Dict[str, Any]:
        return self.status()


class ChatAdapter(PlatformAdapter):
    """POPOPX Chat 通道：任务卡片与审批交互。

    Chat 的真实送达依赖在线客户端；服务端没有可证的只读探针，因此默认
    ``reachable=unknown``，绝不把「卡片能渲染」当成「客户端在线」。
    """

    name = "chat"
    capabilities = ("task_cards", "approvals", "status_frames")

    def __init__(
        self,
        *,
        bridge: Any = None,
        enabled: bool = False,
        probe_fn: Optional[Callable[[], Awaitable[Mapping[str, Any]]]] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        super().__init__(
            enabled=enabled,
            configured=bridge is not None,
            detail="card delivery requires a live chat client; no server-side probe",
            probe_fn=probe_fn,
            clock=clock,
        )
        self.bridge = bridge


class NodeAdapter(PlatformAdapter):
    """POPOPX Mac Node 通道：派发与回调。

    ``ECO_NODE_URL`` 配好即视为 configured；探测走节点只读
    ``capabilities`` 端点。未钉扎公钥时状态里单独提示（不阻止探测）。
    """

    name = "node"
    capabilities = ("dispatch", "callbacks", "cancel:unsupported")

    def __init__(
        self,
        *,
        settings: Any,
        client_factory: Callable[[], Any],
        enabled: Optional[bool] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.settings = settings
        self._client_factory = client_factory
        node_url = str(getattr(settings, "eco_node_url", "") or "")
        pinned = bool(getattr(settings, "eco_node_pubkey", "") or "")
        configured = bool(node_url)
        detail = "node url configured"
        if configured and not pinned:
            detail = "configured without pinned node key; callbacks cannot be verified"
        super().__init__(
            enabled=configured if enabled is None else enabled,
            configured=configured,
            detail=detail,
            probe_fn=self._probe_capabilities if configured else None,
            clock=clock,
        )
        self.host = _host_of(node_url)
        self.node_id = str(getattr(settings, "eco_node_id", "") or "")

    async def _probe_capabilities(self) -> Mapping[str, Any]:
        client = self._client_factory()
        data = await client.capabilities()
        capabilities: Any = ""
        if isinstance(data, Mapping):
            capabilities = data.get("capabilities") or data.get("tools") or []
        return {
            "reachable": "ok",
            "detail": "node capabilities reachable",
            "protocol_version": PAP_PROTOCOL_VERSION,
            "capabilities": capabilities if isinstance(capabilities, list) else [],
        }

    def status(self) -> Dict[str, Any]:
        return {**super().status(), "host": self.host, "node_id": self.node_id}


class ServiceAdapter(PlatformAdapter):
    """POPOPX Service Suite hub 通道：注册、派发、回执。

    hub 客户端没有无副作用的健康探针；注册本身是写操作，不拿来当探针。
    因此默认 ``reachable=unknown``，只有外部注入 ``probe_fn`` 时才真正探测。
    """

    name = "service"
    capabilities = ("register", "dispatch", "callbacks")

    def __init__(
        self,
        *,
        settings: Any,
        client_factory: Callable[[], Any],
        enabled: Optional[bool] = None,
        probe_fn: Optional[Callable[[], Awaitable[Mapping[str, Any]]]] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.settings = settings
        self._client_factory = client_factory
        suite_url = str(getattr(settings, "eco_suite_url", "") or "")
        super().__init__(
            enabled=bool(suite_url) if enabled is None else enabled,
            configured=bool(suite_url),
            detail="hub registration is a write; no read-only health probe",
            probe_fn=probe_fn,
            clock=clock,
        )
        self.host = _host_of(suite_url)
        self.agent_id = str(getattr(settings, "eco_agent_id", "") or "")

    def status(self) -> Dict[str, Any]:
        return {**super().status(), "host": self.host, "agent_id": self.agent_id}


class ExternalPAPAdapter(PlatformAdapter):
    """第三方 PAP v1 端点：只做只读可达性探测。

    URL 先过 :func:`app.net_guard.check_url`（远端 https、回环默认拒绝）；
    任何 HTTP 状态码都说明端点达得到，连接/超时才记为 failed。
    """

    name = "external_pap"
    capabilities = ("dispatch", "callbacks")

    def __init__(
        self,
        *,
        url: str = "",
        token: str = "",
        enabled: bool = False,
        allow_loopback: bool = False,
        transport: Optional[Callable[[str, Mapping[str, str], float], Awaitable[int]]] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.url = str(url or "").rstrip("/")
        self.token = str(token or "")
        self.allow_loopback = bool(allow_loopback)
        self._transport = transport or _urllib_status_transport
        super().__init__(
            enabled=enabled and bool(self.url),
            configured=bool(self.url),
            detail="external pap probe is read-only (GET)",
            probe_fn=self._probe if self.url else None,
            clock=clock,
        )
        self.host = _host_of(self.url)

    async def _probe(self) -> Mapping[str, Any]:
        from . import net_guard

        net_guard.check_url(self.url, allow_loopback=self.allow_loopback)
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        status_code = await self._transport(self.url, headers, self.probe_timeout)
        return {"reachable": "ok", "detail": f"http {int(status_code)}"}

    def status(self) -> Dict[str, Any]:
        return {**super().status(), "host": self.host}


async def _urllib_status_transport(url: str, headers: Mapping[str, str], timeout: float) -> int:
    import urllib.request

    def _send() -> int:
        request = urllib.request.Request(url, headers=dict(headers), method="GET")
        try:
            with urllib.request.urlopen(request, timeout=float(timeout)) as response:  # noqa: S310 - URL 已过 net_guard
                return int(getattr(response, "status", 0) or 0)
        except urllib.error.HTTPError as exc:  # 4xx/5xx 也证明端点可达
            return int(exc.code)

    return await asyncio.to_thread(_send)


class AdapterHub:
    """四条通道的注册表：独立开关、独立探测、独立状态。"""

    def __init__(self, adapters: Optional[Mapping[str, PlatformAdapter]] = None) -> None:
        self._adapters: Dict[str, PlatformAdapter] = dict(adapters or {})

    def register(self, adapter: PlatformAdapter) -> None:
        self._adapters[str(adapter.name)] = adapter

    def get(self, name: str) -> Optional[PlatformAdapter]:
        return self._adapters.get(str(name))

    def names(self) -> list:
        return sorted(self._adapters)

    def set_enabled(self, name: str, enabled: bool) -> Dict[str, Any]:
        adapter = self._adapters.get(str(name))
        if adapter is None:
            raise KeyError(str(name))
        adapter.set_enabled(enabled)
        return adapter.status()

    def status(self) -> Dict[str, Any]:
        return {
            "protocol_version": PAP_PROTOCOL_VERSION,
            "adapters": {name: adapter.status() for name, adapter in sorted(self._adapters.items())},
            "enabled": [name for name, adapter in sorted(self._adapters.items()) if adapter.enabled],
        }

    async def probe(self, name: str = "") -> Dict[str, Any]:
        if name:
            adapter = self._adapters.get(str(name))
            if adapter is None:
                raise KeyError(str(name))
            return await adapter.probe()
        results = {}
        for key, adapter in sorted(self._adapters.items()):
            results[key] = await adapter.probe()
        return {"protocol_version": PAP_PROTOCOL_VERSION, "probed": results}


def build_adapters(
    settings: Any,
    *,
    bridge: Any = None,
    node_client_factory: Optional[Callable[[], Any]] = None,
    suite_client_factory: Optional[Callable[[], Any]] = None,
    external_url: str = "",
    external_token: str = "",
    external_enabled: bool = False,
    clock: Callable[[], float] = time.time,
) -> AdapterHub:
    hub = AdapterHub()
    hub.register(ChatAdapter(bridge=bridge, enabled=bridge is not None, clock=clock))
    if node_client_factory is not None:
        hub.register(NodeAdapter(settings=settings, client_factory=node_client_factory, clock=clock))
    if suite_client_factory is not None:
        hub.register(ServiceAdapter(settings=settings, client_factory=suite_client_factory, clock=clock))
    hub.register(ExternalPAPAdapter(
        url=external_url, token=external_token, enabled=external_enabled, clock=clock,
    ))
    return hub


__all__ = (
    "AdapterHub",
    "ChatAdapter",
    "ExternalPAPAdapter",
    "NodeAdapter",
    "PAP_PROTOCOL_VERSION",
    "PlatformAdapter",
    "ServiceAdapter",
    "build_adapters",
)
