"""POPOPX Bot Studio — FastAPI 网关、Web 管理后台与自检入口。

启动方式::

    python3 -m app.main                 # 按 .env / 环境变量启动，只绑 127.0.0.1
    python3 -m app.main --self-test     # 全量自检门禁，退出码 0 表示全绿
    python3 -m app.main --check         # 只检查配置与依赖，不监听端口

组件装配顺序固定为：``Settings`` -> ``Database`` -> ``BotSupervisor`` ->
``RuleEngine`` / ``RouterEngine`` -> ``PluginManager`` -> ``BotGateway``。
``BotGateway`` 是插件总线、Open API 与管理后台共用的唯一事件管线。
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hmac
import json
import logging
import os
import secrets
import sys
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, List, Mapping, Optional, Tuple
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from .bot_supervisor import (
    BotSupervisor,
    BotSupervisorError,
    QRCapacityError,
    build_cli_argv,
    effective_smp_servers,
    render_wrapper_script,
)
from . import admin_audit
from . import open_api
from .capability_dispatcher import CapabilityDispatcher
from .capability_scope import CapabilityScopeEnforcer, ScopeError
from .config import DEFAULT_HOST, DEFAULT_PORT, Settings, is_loopback_host, load_settings
from .database import (
    ADMIN_AUDIT_ACTIONS,
    Database,
    LedgerError,
    backup_database,
    connect,
    prune_backups,
    restore_database,
)
from .errors import AuthorizationError, RateLimitError, install_error_handlers
from .logging_utils import (
    RequestContextMiddleware,
    configure_logging,
    log_event,
    register_known_secrets,
    scrub,
)
from .db_schema import SCHEMA_VERSION
from .net_guard import EgressBlocked, WEBHOOK_PORTS, check_url
from .security.opaque_invite_codec import OpaqueInviteError
from .gateway import BotGateway
from .i18n import (
    FALLBACK_LOCALE,
    LOCALE_LABELS,
    LOCALES,
    admin_strings,
    assert_catalogs,
    catalog_payload,
    normalize_locale,
    parse_accept_language,
    parity_report,
    render_welcome,
    site_strings,
    welcome_template,
)
from .open_api import router as open_api_router
from .orchestrator import Orchestrator
from .orchestrator_local import attach_local_capabilities
from .plugin_manager import PluginError, PluginManager, retention_log_text
from . import presets
from . import rate_limit
from . import safe_fs
from .presets import PresetError
from .runtime_lock import RuntimeLock, RuntimeLockError
from .router_engine import RouterEngine
from .rule_engine import InboundMessage, RuleEngine
from . import agent_admin
from . import im_bridge
from . import workflow_admin
from .agent_runtime import AgentRuntime, PLUGIN_ID as AGENT_PLUGIN_ID, build_sender
from .agent_versioning import AgentVersioner, add_version_routes
from .auto_update import AutoUpdater, UpdateError
from .bootstrap import prepare_zero_config
from .builtin_starter import BuiltinStarterExecutor
from .quickstart import add_quickstart_routes
from . import setup_wizard
from .setup_wizard import add_setup_routes
from updater.updater import SignedUpdater
from .chat_task_cards import TaskChatBridge
from .eco_admin import add_eco_routes
from .eco_dispatcher import EcoDispatcher
from .field_crypto import FieldCryptoError, cipher_from_settings
from .mac_node_registry import CallbackVerifier, MacNodeRegistry, PAPNodeAdapter
from .suite_registry import PAPSuiteAdapter, ServiceRegistry
from .task_lifecycle import ApprovalService, TaskOrchestrator, derive_approval_seed
from .executors import (
    ExecutionRequest,
    ExecutorRegistry,
    ExternalServiceExecutor,
    LocalExecutor,
    MCPExecutor,
    PluginExecutor,
    ProviderExecutor,
    RemoteNodeExecutor,
)
from .operations_center import OperationsCenter, add_ops_routes
from .platform_adapters import build_adapters
from .task_runtime import TaskDispatchWorker, TaskRuntime
from .tool_registry import ToolRegistry
from .workflow_runtime import WorkflowRuntime
from .provider_registry import ProviderRegistry, add_provider_routes
from .session_replay import add_replay_routes
from .tool_loop import ToolLoopEngine
from .version import APP_VERSION
from .ws_protocol import CLICommandError, WebSocketProtocolError

APP_NAME = "popopx-bot-studio"
API_PREFIX = "/api/admin"
HOOK_PREFIX = "/api/v1/hooks"
OPEN_API_PREFIX = "/api/v1"
SEND_ERRORS = (
    BotSupervisorError,
    WebSocketProtocolError,
    CLICommandError,
    LedgerError,
    PluginError,
    OSError,
    asyncio.TimeoutError,
)
STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
SITE_DIR = Path(__file__).resolve().parents[2] / "site"
CATALOG_MARKER = "__I18N_CATALOG_JSON__"
TOKEN_COOKIE = "studio_token"
CSRF_COOKIE = "studio_csrf"
CSRF_HEADER = "x-csrf-token"
COOKIE_SESSION_MAX_AGE = 8 * 3600
#: 会改变服务端状态的 HTTP 方法；Cookie 认证下必须先过 CSRF 校验。
STATE_CHANGING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
#: 明确来源的凭证（请求头/Bearer）免 CSRF：浏览器无法跨站伪造自定义头。
HEADER_AUTH_SOURCES = frozenset({"header", "bearer"})


# --------------------------------------------------------------------------- ref
def ref_for(chat_type: str, chat_id: Any) -> str:
    """``("group", 42)`` -> ``"#42"``; mirrors the CLI's own reference syntax.

    Plugins see ``chat_ref`` on every inbound event, so an already-formed
    ``"#42"`` is accepted too: the pair is re-validated, never trusted blindly.
    """
    mapping = {"direct": "@", "group": "#", "local": "*"}
    prefix = mapping.get(chat_type)
    if prefix is None:
        raise ValueError(f"非法 chatType {chat_type!r}")
    raw = str(chat_id).strip()
    if raw[:1] in mapping.values():
        if mapping[chat_type] != raw[0] or not raw[1:].isdigit():
            raise ValueError(f"chatType {chat_type!r} 与会话引用 {chat_id!r} 不一致")
        return f"{raw[0]}{int(raw[1:])}"
    if not raw.isdigit():
        raise ValueError(f"非法 chatId {chat_id!r}")
    return f"{prefix}{int(raw)}"


class CoreServices:
    """The only surface a plugin may reach, implemented on top of the gateway.

    Plugins never learn that a CLI exists: they see ``send_text`` /
    ``send_content`` and the ledger, which keeps third-party code honest about
    the loopback-only invariant.
    """

    def __init__(self, supervisor: BotSupervisor, database: Database, gateway: BotGateway):
        self.supervisor = supervisor
        self.db = database
        self.gateway = gateway

    async def send_text(
        self,
        bot_id: str,
        chat_type: str,
        chat_id: int,
        text: str,
        *,
        quoted_item_id: Optional[int] = None,
        plugin_id: str = "",
        ttl: Optional[int] = None,
    ) -> Dict[str, Any]:
        ref = ref_for(chat_type, chat_id)
        try:
            result = await self.supervisor.send_text(
                bot_id, ref, text, quoted_item_id=quoted_item_id, ttl=ttl
            )
        except SEND_ERRORS as exc:
            self.db.log_message(
                bot_id, "out", chat_type=chat_type, chat_ref=ref, text=self._log_text(bot_id, text),
                plugin_id=plugin_id, status="error", error=f"{type(exc).__name__}: {exc}",
            )
            raise
        self.db.log_message(
            bot_id, "out", chat_type=chat_type, chat_ref=ref, text=self._log_text(bot_id, text),
            plugin_id=plugin_id, status="ok",
        )
        return result

    async def send_content(
        self,
        bot_id: str,
        chat_type: str,
        chat_id: int,
        content: Dict[str, Any],
        *,
        plugin_id: str = "",
        file_path: str = "",
    ) -> Dict[str, Any]:
        ref = ref_for(chat_type, chat_id)
        note = self._log_text(
            bot_id,
            str(content.get("text", "")) or (f"file={Path(str(file_path)).name}" if file_path else ""),
        )
        try:
            result = await self.supervisor.send_content(bot_id, ref, content, file_path=file_path)
        except SEND_ERRORS as exc:
            self.db.log_message(
                bot_id, "out", chat_type=chat_type, chat_ref=ref,
                text=note, plugin_id=plugin_id,
                status="error", error=f"{type(exc).__name__}: {exc}",
            )
            raise
        self.db.log_message(
            bot_id, "out", chat_type=chat_type, chat_ref=ref,
            text=note, plugin_id=plugin_id, status="ok",
        )
        return result

    def _log_text(self, bot_id: str, text: str) -> str:
        retention = "full"
        if self.gateway is not None and self.gateway.plugins is not None:
            retention = self.gateway.plugins.log_retention(bot_id)
        return retention_log_text(text, retention)

    def log_message(self, bot_id: str, direction: str, **kwargs: Any) -> int:
        return self.db.log_message(bot_id, direction, **kwargs)

    def clients(self) -> List[str]:
        return sorted(self.supervisor.clients)


@dataclass
class StudioStack:
    """Everything the HTTP layer needs, assembled once per process."""

    settings: Settings
    db: Database
    supervisor: BotSupervisor
    rules: RuleEngine
    router: RouterEngine
    plugins: PluginManager
    gateway: BotGateway
    services: CoreServices
    booted: Dict[str, Any] = field(default_factory=dict)
    agent: Optional[AgentRuntime] = None
    orchestrator: Optional[Orchestrator] = None
    dispatcher: Optional[CapabilityDispatcher] = None
    providers: Optional[ProviderRegistry] = None
    versions: Optional[AgentVersioner] = None
    tool_loop: Optional[ToolLoopEngine] = None
    pap: Optional[EcoDispatcher] = None
    updates: Optional[AutoUpdater] = None
    signed_updates: Optional[SignedUpdater] = None
    update_cycle: Optional[asyncio.Task] = None
    taskbus: Optional[TaskOrchestrator] = None
    nodes: Optional[MacNodeRegistry] = None
    suite_registry: Optional[ServiceRegistry] = None
    node_verifier: Optional[CallbackVerifier] = None
    node_adapter: Optional[PAPNodeAdapter] = None
    suite_adapter: Optional[PAPSuiteAdapter] = None
    chat_tasks: Optional[TaskChatBridge] = None
    executors: Optional[ExecutorRegistry] = None
    task_runtime: Optional[TaskRuntime] = None
    dispatch_worker: Optional[TaskDispatchWorker] = None
    workflows: Optional[WorkflowRuntime] = None
    tools: Optional[ToolRegistry] = None
    adapters: Optional[Any] = None
    ops: Optional[OperationsCenter] = None

    async def start(self, *, spawn: bool = True) -> Dict[str, Any]:
        self._recover_update()
        await self.plugins.load_async()
        self.attach_agent()
        await self.plugins.start()
        if self.dispatch_worker is not None:
            try:
                await self.dispatch_worker.start()
            except Exception as exc:  # noqa: BLE001 - 派发 Worker 起不来不能拖垮控制台
                self.settings.startup_warnings.append(f"任务派发 Worker 启动失败：{type(exc).__name__}")
        if spawn:
            self.booted = await self.supervisor.boot()
        if self.agent is not None:
            try:
                await self.agent.start_im_bridge()
            except Exception as exc:  # noqa: BLE001 - 桥接失败不能拖垮控制台
                self.settings.startup_warnings.append(f"IM 桥接轮询启动失败：{type(exc).__name__}")
        interval = int(self.settings.update_check_interval_hours)
        if (
            self.signed_updates is not None
            and interval > 0
            and str(self.settings.studio_auto_update or "manual") != "manual"
        ):
            self.update_cycle = asyncio.create_task(self._signed_update_cycle())
        elif self.updates is not None and self.updates.enabled and interval > 0:
            self.update_cycle = asyncio.create_task(self._update_cycle())
        return self.booted

    def _recover_update(self) -> None:
        if self.updates is not None:
            try:
                outcome = self.updates.recover_on_start()
            except Exception as exc:  # noqa: BLE001 - 恢复失败只报警，不拖垮启动
                self.settings.startup_warnings.append(f"自更新恢复失败：{type(exc).__name__}")
            else:
                state = str(outcome.get("state") or "")
                if state not in {"none", ""}:
                    self.settings.startup_warnings.append(f"自更新恢复：{state}")
        if self.signed_updates is not None:
            try:
                outcome = self.signed_updates.recover_on_start()
            except Exception as exc:  # noqa: BLE001 - 恢复失败只报警
                self.settings.startup_warnings.append(f"签名在线更新恢复失败：{type(exc).__name__}")
            else:
                if outcome.get("pending"):
                    self.settings.startup_warnings.append(str(outcome.get("warning") or "存在未完成的签名在线更新"))

    async def _update_cycle(self) -> None:
        hours = max(1, int(self.settings.update_check_interval_hours))
        while True:
            try:
                if self.updates is not None:
                    await self.updates.check()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - 周期检查失败不退出循环
                if self.updates is not None:
                    self.updates.last_check = {"state": "error", "error": type(exc).__name__}
            await asyncio.sleep(hours * 3600.0)

    def _active_workflow_runs(self) -> int:
        try:
            with self.db._lock:
                row = self.db.conn.execute(
                    "SELECT COUNT(*) FROM workflow_run_records "
                    "WHERE status IN ('queued','running','awaiting_approval')"
                ).fetchone()
            return int(row[0] if row is not None else 0)
        except Exception:  # noqa: BLE001 - 查询失败按活跃处理，失败关闭
            return 1

    async def _signed_update_cycle(self) -> None:
        hours = max(1, int(self.settings.update_check_interval_hours))
        while True:
            try:
                if self.signed_updates is not None:
                    await self.signed_updates.auto_cycle(
                        worker=self.dispatch_worker,
                        workflows_active=self._active_workflow_runs,
                    )
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - 周期更新失败不退出循环
                if self.signed_updates is not None:
                    self.signed_updates.last_check = {"state": "error", "error": type(exc).__name__}
            await asyncio.sleep(hours * 3600.0)

    def attach_agent(self) -> None:
        """把共享运行时交给替身机器人插件（插件自己拿不到 ``Settings``）。"""
        if self.agent is None:
            return
        plugin = self.plugins.get(AGENT_PLUGIN_ID)
        attach = getattr(plugin, "attach", None)
        if callable(attach):
            attach(self.agent)

    async def stop(self) -> None:
        if self.dispatch_worker is not None:
            try:
                await self.dispatch_worker.stop()
            except Exception:  # noqa: BLE001 - 停机顺序尽力而为
                pass
        if self.executors is not None:
            try:
                self.executors.dispose_all()
            except Exception:  # noqa: BLE001
                pass
        if self.update_cycle is not None:
            self.update_cycle.cancel()
            try:
                await self.update_cycle
            except asyncio.CancelledError:
                pass
            self.update_cycle = None
        await self.plugins.stop()
        if self.agent is not None:
            self.agent.close()
        await self.supervisor.shutdown()
        self.db.close()

    def overview(self, *, trend_days: int = 7) -> Dict[str, Any]:
        summary = self.db.bot_summary()
        runtime = self.supervisor.status()
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "bots": summary,
            "running": summary.get("running", 0),
            "runtime": runtime,
            "messages": self.db.message_stats(),
            "trend": self.db.message_trend(days=trend_days),
            "routing": self.router.stats(),
            "plugins": self.plugins.health(),
            "capabilities": self.dispatcher.health() if self.dispatcher is not None else {},
            "gateway": self.gateway.snapshot(),
            "agent": self.agent.status() if self.agent is not None else {},
            "locale": self.settings.default_locale,
            "locales": list(LOCALES),
            "host": self.settings.host,
            "port": self.settings.port,
            "loopback_only": is_loopback_host(self.settings.host),
            "cli_binary": str(self.settings.cli_bin_path),
            "cli_present": self.settings.cli_bin_path.exists(),
            "warnings": list(self.settings.startup_warnings),
            "gateway_errors": list(self.gateway.errors[-20:]),
        }


def build_stack(
    settings: Optional[Settings] = None,
    *,
    db: Optional[Database] = None,
    plugins_dir: Optional[Path | str] = None,
    tick_interval: float = 60.0,
) -> StudioStack:
    """Wire the components without touching the network or spawning processes."""
    conf = settings if settings is not None else load_settings()
    conf.ensure_directories()
    ledger = db if db is not None else connect(conf.db_file)
    cipher = cipher_from_settings(conf)
    if cipher is not None:
        try:
            ledger.attach_field_cipher(cipher)
        except FieldCryptoError as exc:
            conf.startup_warnings.append(f"字段加密不可用：{exc}")
    rules = RuleEngine(ledger, bot_name=APP_NAME)
    router = RouterEngine(ledger, bot_name=APP_NAME)
    supervisor = BotSupervisor(conf, ledger)
    plugins = PluginManager(
        ledger,
        _LateServices(),
        plugins_dir=Path(plugins_dir) if plugins_dir else None,
        tick_interval=tick_interval,
    )
    gateway = BotGateway(conf, ledger, supervisor, rules, router, plugins)
    services = CoreServices(supervisor, ledger, gateway)
    plugins.services = services
    supervisor.on_event = gateway.handle_event
    agent = AgentRuntime(db=ledger, settings=conf, sender=build_sender(services))
    stack = StudioStack(conf, ledger, supervisor, rules, router, plugins, gateway, services,
                        agent=agent)
    # 统一能力闸门：插件总线、网关发送、编排器与 Agent 工具调用共用同一实例，
    # 画像只从账本的 personal_agent.execution 读，调用方传不进来。
    dispatcher = CapabilityDispatcher(ledger, profile_provider=agent.execution_profile)
    plugins.dispatcher = dispatcher
    gateway.dispatcher = dispatcher
    agent.dispatcher = dispatcher
    stack.dispatcher = dispatcher
    orchestrator = attach_local_capabilities(Orchestrator(ledger), stack=stack)
    orchestrator.dispatcher = dispatcher
    # 三个回调都是旁路：画像决定超时/留存/隔离，清理在终态删任务临时目录，状态监听
    # 只负责把「等审批 / 已落定」变成主人会话里的卡片。任何一个失败都不改状态机结果。
    orchestrator.attach_hooks(
        profile_provider=agent.execution_profile,
        cleanup=agent.cleanup_task_workspace,
        state=agent.push_task_card,
    )
    agent.attach_task_orchestrator(orchestrator)
    stack.orchestrator = orchestrator
    providers = ProviderRegistry(ledger, settings=conf)
    versions = AgentVersioner(ledger, providers=providers)
    tool_loop = ToolLoopEngine(
        ledger,
        providers=providers,
        dispatcher=dispatcher,
        settings=conf,
        push=agent.push_tool_approval,
        send=agent.send_tool_text,
    )
    agent.attach_tool_loop(tool_loop)
    stack.providers = providers
    stack.versions = versions
    stack.tool_loop = tool_loop
    # 生态调用与自更新：两者都只在被调用时构造客户端，装配阶段不建 socket、不读密钥。
    stack.pap = EcoDispatcher(conf, ledger)
    stack.updates = AutoUpdater.from_settings(conf)
    # 签名在线更新与旧版 AutoUpdater 并存：只读同一发行源，但切换走双目录布局。
    stack.signed_updates = SignedUpdater.from_settings(conf)
    # 统一任务生命周期：审批签名钥由根种子派生（域分离），装配期不读密钥文件。
    taskbus = TaskOrchestrator(
        ledger,
        approvals=ApprovalService(
            ledger, seed_provider=lambda: derive_approval_seed(conf.ensure_eco_secret())
        ),
    )
    nodes = MacNodeRegistry(ledger)
    suite_registry = ServiceRegistry(ledger)
    node_verifier = CallbackVerifier(nodes, nonce_guard=taskbus.guard_nonce)
    callback_base = str(conf.eco_callback_base_url or "").rstrip("/")
    node_adapter = PAPNodeAdapter(
        nodes,
        sender=str(conf.eco_agent_id or ""),
        seed_provider=conf.ensure_eco_secret,
        token_provider=lambda: str(conf.eco_node_token or ""),
        callback_url=callback_base + "/api/pap/v1/tasks/node-callback" if callback_base else "",
        allow_private=bool(conf.eco_node_allow_private),
    )
    suite_adapter = PAPSuiteAdapter(
        suite_registry,
        client_factory=lambda: stack.pap.suite_client() if stack.pap is not None else None,
        nonce_guard=taskbus.guard_nonce,
    )
    stack.taskbus = taskbus
    stack.nodes = nodes
    stack.suite_registry = suite_registry
    stack.node_verifier = node_verifier
    stack.node_adapter = node_adapter
    stack.suite_adapter = suite_adapter
    stack.chat_tasks = TaskChatBridge(taskbus, locale=str(conf.default_locale or "zh"))

    # ------------------------------------------- 独立开放平台：执行器与运行时
    # 本地路径（local/provider/mcp/plugin）零外部模块依赖；远端两通道只在
    # 配好 URL+token 时启用，且派发回执只算「接收」，不算执行成功。
    executors = ExecutorRegistry()

    local_executor = LocalExecutor()

    def _local_health(**_: Any) -> Dict[str, Any]:
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "loopback_only": is_loopback_host(conf.host),
        }

    local_executor.register("studio.local.health", _local_health)
    executors.register(local_executor)
    executors.register(ProviderExecutor(providers.chat))
    executors.register(MCPExecutor(allow_loopback=True))
    executors.register(PluginExecutor())
    # 开箱即用：零外部模型/CLI 的内置回答执行器（seed_templates 模板绑定驱动）。
    executors.register(BuiltinStarterExecutor(ledger))

    async def _dispatch_node(
        *, node_id: str, capability: str, payload: Mapping[str, Any], task_id: str
    ) -> Dict[str, Any]:
        if stack.pap is None:
            raise RuntimeError("pap_not_assembled")
        result = await stack.pap.dispatch_node(
            capability=capability,
            prompt=str(payload.get("prompt") or ""),
            text=str(payload.get("text") or ""),
            model=str(payload.get("model") or ""),
            media_base64=str(payload.get("media_base64") or ""),
            task_id=task_id or None,
            target_node=node_id,
        )
        return {
            "task_id": str(result.get("task_id") or task_id),
            "status": "accepted",
            "receipt": result.get("receipt") or {},
        }

    async def _node_status(task_id: str) -> Dict[str, Any]:
        if stack.pap is None:
            return {"status": "pending"}
        records = await asyncio.to_thread(lambda: stack.pap.results(limit=1000))
        for record in records:
            if str(record.get("task_id") or "") == str(task_id):
                return {
                    "status": str(record.get("status") or ""),
                    "result": record.get("result"),
                    "error_code": record.get("error_code") or "",
                }
        return {"status": "pending"}

    async def _dispatch_suite(
        *, node_id: str, capability: str, payload: Mapping[str, Any], task_id: str
    ) -> Dict[str, Any]:
        if stack.pap is None:
            raise RuntimeError("pap_not_assembled")
        result = await stack.pap.dispatch_suite(
            capability, payload, ttl_ms=int(payload.get("ttl_ms") or 60_000)
        )
        task = result.get("task") if isinstance(result.get("task"), Mapping) else {}
        return {
            "task_id": str(task.get("task_id") or task_id),
            "status": "accepted",
            "receipt": dict(task),
        }

    async def _suite_status(task_id: str) -> Dict[str, Any]:
        if stack.pap is None:
            return {"status": "pending"}
        result = await stack.pap.suite_task(task_id)
        task = result.get("task") if isinstance(result.get("task"), Mapping) else {}
        return {
            "status": str(task.get("status") or "pending"),
            "result": task.get("result"),
            "error_code": task.get("error_code") or "",
        }

    executors.register(
        RemoteNodeExecutor(_dispatch_node, status_fn=_node_status),
        enabled=bool(conf.eco_node_url and conf.eco_node_token),
    )
    executors.register(
        ExternalServiceExecutor(_dispatch_suite, status_fn=_suite_status),
        enabled=bool(conf.eco_suite_url and conf.eco_suite_token),
    )

    task_runtime = TaskRuntime(ledger, taskbus=taskbus, executors=executors)
    dispatch_worker = TaskDispatchWorker(task_runtime)
    workflows = WorkflowRuntime(
        ledger, taskbus=taskbus, task_runtime=task_runtime, worker=dispatch_worker
    )
    tools = ToolRegistry(ledger, cipher=cipher)
    workflows.tool_registry = tools
    # 入站 hub 任务的 nonce 防重放落库：重启后仍然有效，重复投递恒 409。
    stack.pap.nonce_guard = taskbus.guard_nonce

    external_url = str(os.environ.get("ECO_EXTERNAL_PAP_URL", "")).strip()
    adapters = build_adapters(
        conf,
        bridge=stack.chat_tasks,
        node_client_factory=stack.pap.node_client,
        suite_client_factory=stack.pap.suite_client,
        external_url=external_url,
        external_token=str(os.environ.get("ECO_EXTERNAL_PAP_TOKEN", "")),
        external_enabled=bool(external_url),
    )
    stack.executors = executors
    stack.task_runtime = task_runtime
    stack.dispatch_worker = dispatch_worker
    stack.workflows = workflows
    stack.tools = tools
    stack.adapters = adapters
    stack.ops = OperationsCenter(stack)
    return stack


def snapshot_agent_version(stack: StudioStack, bot_id: str, note: str) -> None:
    """配置写入后的旁路快照；版本账本失败不能改变已经提交的业务结果。"""
    versioner = getattr(stack, "versions", None)
    if versioner is None or not bot_id:
        return
    versioner.snapshot_safely(bot_id, note=note)


class _LateServices:
    """Placeholder so ``PluginManager`` can be constructed before the gateway."""

    async def send_text(self, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise PluginError("服务尚未装配完成")

    async def send_content(self, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise PluginError("服务尚未装配完成")

    def log_message(self, *args: Any, **kwargs: Any) -> int:
        raise PluginError("服务尚未装配完成")

    def clients(self) -> List[str]:
        return []


# ----------------------------------------------------------------------- auth
def request_token(request: Request, settings: Optional[Settings] = None) -> str:
    """按固定优先级取凭证，并把来源写进 ``request.state.auth_source``。

    查询串 ``?token=`` 默认 **不** 参与认证（P0-01）：只有显式打开
    ``STUDIO_ALLOW_QUERY_TOKEN=1`` 的历史兼容模式才接受，且提示弃用。
    """
    header = request.headers.get("x-studio-token", "")
    if header:
        request.state.auth_source = "header"
        return header.strip()
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        request.state.auth_source = "bearer"
        return auth[7:].strip()
    if settings is not None and settings.allow_query_token:
        query = request.query_params.get("token", "")
        if query:
            request.state.auth_source = "query"
            return query.strip()
    cookie = request.cookies.get(TOKEN_COOKIE, "")
    request.state.auth_source = "cookie" if cookie else ""
    return cookie.strip()


def _host_matches(candidate: str, host_header: str) -> bool:
    """``Origin``/``Referer`` 的 netloc 必须与本次请求的 Host 完全一致。"""
    target = str(candidate or "").strip()
    host = str(host_header or "").strip().lower()
    if not target or not host:
        return False
    if target.lower() == "null":
        return False
    try:
        netloc = urlsplit(target).netloc.lower()
    except ValueError:
        return False
    return bool(netloc) and hmac.compare_digest(netloc.encode(), host.encode())


def csrf_problem(request: Request) -> str:
    """Cookie 认证的状态修改请求必须同源且携带双重提交 CSRF Token。

    返回空串表示通过；否则返回面向操作者的拒绝原因（不含任何凭证）。
    """
    if request.method.upper() not in STATE_CHANGING_METHODS:
        return ""
    origin = request.headers.get("origin", "")
    referer = request.headers.get("referer", "")
    host = request.headers.get("host", "")
    if origin:
        if not _host_matches(origin, host):
            return "Origin 与请求 Host 不一致，已拒绝跨站状态修改"
    elif referer:
        if not _host_matches(referer, host):
            return "Referer 与请求 Host 不一致，已拒绝跨站状态修改"
    else:
        return "缺少 Origin/Referer，已拒绝无法确认同源的状态修改"
    cookie_token = request.cookies.get(CSRF_COOKIE, "")
    header_token = request.headers.get(CSRF_HEADER, "")
    if not cookie_token or not header_token:
        return "缺少 CSRF Token（需要 studio_csrf Cookie 与 X-CSRF-Token 双重提交）"
    if not hmac.compare_digest(cookie_token.encode(), header_token.encode()):
        return "CSRF Token 不匹配"
    return ""


_TOKEN_FILE_CACHE: Dict[str, Any] = {}


def live_admin_token(settings: Settings) -> str:
    """解析当前管理员令牌；零配置来源以 ``admin.token`` 文件为准。

    ``prepare_zero_config`` 启动时已把文件里的令牌读进 ``settings``；``/setup``
    向导在同一进程内原子改写文件后，下一次请求按 mtime 重读即可生效，无需
    重启。显式配置来源（进程环境 / studio.env / 仓库 .env）不参与文件解析，
    保持原有优先级。
    """
    if settings.admin_token_source:
        return settings.admin_token
    path = settings.admin_token_file
    try:
        info = path.stat()
    except OSError:
        return settings.admin_token
    key = str(path)
    if _TOKEN_FILE_CACHE.get("path") == key and _TOKEN_FILE_CACHE.get("mtime") == info.st_mtime_ns:
        return str(_TOKEN_FILE_CACHE.get("value") or "")
    try:
        value = path.read_text(encoding="utf-8").strip()
    except OSError:
        return settings.admin_token
    _TOKEN_FILE_CACHE.update({"path": key, "mtime": info.st_mtime_ns, "value": value})
    return value


def token_ok(request: Request, settings: Settings) -> bool:
    expected = live_admin_token(settings)
    if not expected:
        return False
    supplied = request_token(request, settings)
    if not supplied:
        return False
    return hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8"))


async def require_admin(request: Request) -> Settings:
    # 必须 async：操作者指纹走 contextvars，同步依赖会被 FastAPI 丢进线程池，
    # 在其中设置的上下文变量无法传回端点所在的请求任务。
    settings: Settings = request.app.state.stack.settings
    limiter = rate_limit.auth_limiter()
    host = request.client.host if request.client else "unknown"
    key = rate_limit.auth_key("admin", host)
    retry = limiter.check(key)
    if retry:
        raise RateLimitError(
            "认证失败次数过多，请稍后再试",
            retry_after=rate_limit.retry_after_for(retry),
        )
    if not token_ok(request, settings):
        limiter.record(key)
        log_event(
            "security", "admin.auth_failure", result="denied", level=logging.WARNING,
            client=host, method=request.method, path=request.url.path,
            status=401,
        )
        raise HTTPException(
            status_code=401,
            detail={"ok": False, "error_code": 401, "description": "缺少或错误的 STUDIO_ADMIN_TOKEN"},
            headers={"WWW-Authenticate": "X-Studio-Token"},
        )
    limiter.clear(key)
    actor = admin_audit.actor_for_token(request_token(request, settings))
    request.state.actor = actor
    admin_audit.set_current_actor(actor)
    if getattr(request.state, "auth_source", "") == "cookie":
        problem = csrf_problem(request)
        if problem:
            raise AuthorizationError(problem, error="csrf_failed")
    return settings


def stack_of(request: Request) -> StudioStack:
    return request.app.state.stack


class SecurityHeadersMiddleware:
    """给所有 HTTP 响应补最小安全头；不引入 CORS（默认即同源）。"""

    _HEADERS = (
        (b"x-content-type-options", b"nosniff"),
        (b"x-frame-options", b"DENY"),
        (b"referrer-policy", b"no-referrer"),
    )

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: Dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message: Dict[str, Any]) -> None:
            if message.get("type") == "http.response.start":
                headers = list(message.get("headers") or [])
                existing = {key.lower() for key, _value in headers}
                headers.extend((key, value) for key, value in self._HEADERS if key not in existing)
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_wrapper)


class LegacyQueryTokenMiddleware:
    """``STUDIO_ALLOW_QUERY_TOKEN=1`` 时给查询串认证打弃用标记（不回显令牌）。"""

    def __init__(self, app: Any, *, settings: Settings) -> None:
        self.app = app
        self.settings = settings

    def _uses_query_token(self, scope: Dict[str, Any]) -> bool:
        if not self.settings.allow_query_token or scope.get("type") != "http":
            return False
        headers = {key.decode("latin-1").lower(): value.decode("latin-1")
                   for key, value in scope.get("headers", [])}
        if headers.get("x-studio-token") or headers.get("authorization", "").lower().startswith("bearer "):
            return False
        query = bytes(scope.get("query_string") or b"").decode("latin-1")
        return any(pair.split("=", 1)[0] == "token" for pair in query.split("&") if pair)

    async def __call__(self, scope: Dict[str, Any], receive: Any, send: Any) -> None:
        if not self._uses_query_token(scope):
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message: Dict[str, Any]) -> None:
            if message.get("type") == "http.response.start":
                headers = list(message.get("headers") or [])
                headers.append((b"deprecation", b"true"))
                headers.append((
                    b"warning",
                    b'299 - "URL query token authentication is deprecated; use X-Studio-Token"',
                ))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_wrapper)


async def body_of(request: Request) -> Dict[str, Any]:
    """Accept JSON or form-encoded bodies; an empty body is ``{}``."""
    raw = await request.body()
    if not raw:
        return {}
    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype in {"application/x-www-form-urlencoded", "multipart/form-data"}:
        form = await request.form()
        return {key: value for key, value in form.items()}
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail={"ok": False, "description": f"请求体不是合法 JSON：{exc}"})
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=400, detail={"ok": False, "description": "请求体必须是 JSON 对象"})
    return parsed


def ok(payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("ok", True)
    return data


def fail(status: int, description: str, **extra: Any) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"ok": False, "error_code": status, "description": description, **extra},
    )


def client_locale(request: Request, settings: Settings) -> str:
    """Resolve the language for server-rendered strings for this request."""
    forced = normalize_locale(request.query_params.get("locale", ""))
    if forced:
        return forced
    header = request.headers.get("accept-language", "")
    if header:
        matched = next((loc for loc in map(normalize_locale, parse_accept_language(header)) if loc), "")
        if matched:
            return matched
    return settings.default_locale or FALLBACK_LOCALE


def render_page(page: Path) -> Response:
    """Serve one zero-build page with the i18n catalog spliced into its marker.

    The file on disk stays a template, so the repo ships no generated blob and
    the same HTML degrades to its English source text when opened directly.
    """
    html = page.read_text(encoding="utf-8")
    payload = json.dumps(catalog_payload(), ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")
    if CATALOG_MARKER in html:
        html = html.replace(CATALOG_MARKER, payload)
    return Response(html, media_type="text/html; charset=utf-8")


# ------------------------------------------------------------------- lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    stack: StudioStack = app.state.stack
    state = getattr(app.state, "runtime", None)
    if state is None or not state.get("managed"):
        yield
        return
    await stack.start(spawn=bool(state.get("spawn", True)))
    try:
        yield
    finally:
        await stack.stop()


def create_app(
    settings: Optional[Settings] = None,
    *,
    stack: Optional[StudioStack] = None,
    managed: bool = True,
    spawn: bool = True,
) -> FastAPI:
    """Build the FastAPI application.

    ``managed=False`` keeps startup/shutdown inert, which is what the self-test
    and the Open API tests need: the real app boots external CLI processes.
    """
    built = stack if stack is not None else build_stack(settings)
    app = FastAPI(
        title="POPOPX Bot Studio",
        version=APP_VERSION,
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.stack = built
    app.state.runtime = {"managed": managed, "spawn": spawn}
    rate_limit.configure(
        auth_limit=built.settings.auth_failure_limit,
        auth_window=float(built.settings.auth_failure_window),
        webhook_limit=built.settings.webhook_rate_limit,
        webhook_window=float(built.settings.webhook_rate_window),
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(LegacyQueryTokenMiddleware, settings=built.settings)
    app.add_middleware(RequestContextMiddleware, component="http")
    install_error_handlers(app)
    _register_routes(app)
    _mount_open_api(app, built)
    return app


def _mount_open_api(app: FastAPI, built: StudioStack) -> None:
    """Hand the developer API its live collaborators and audit webhook changes."""
    open_api.configure(
        settings=built.settings,
        database=built.db,
        gateway=built.gateway,
        supervisor=built.supervisor,
    )

    async def audit(bot: Dict[str, Any], url: str, secret: str) -> None:
        built.db.log_message(
            str(bot.get("id") or ""), "out",
            text=f"webhook={'cleared' if not url else url}",
            status="ok", plugin_id="open_api",
        )

    open_api.register_webhook_listener(audit)
    app.include_router(open_api_router, prefix=OPEN_API_PREFIX)


def _register_routes(app: FastAPI) -> None:
    # ------------------------------------------------------------- public
    @app.get("/api/i18n", include_in_schema=False)
    async def api_i18n(request: Request) -> Dict[str, Any]:
        locale = client_locale(request, request.app.state.stack.settings)
        return ok({
            "locale": locale,
            "fallback": FALLBACK_LOCALE,
            "locales": list(LOCALES),
            "labels": LOCALE_LABELS,
            "admin": admin_strings(locale),
            "site": site_strings(locale),
            "welcome": welcome_template(locale),
        })

    @app.get("/api/i18n/payload", include_in_schema=False)
    async def api_i18n_payload() -> Dict[str, Any]:
        return ok(catalog_payload())

    def _health_payload(stack: Any) -> Dict[str, Any]:
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "locale": stack.settings.default_locale,
            "bots": len(stack.supervisor.clients),
            "updates": len(stack.gateway.updates),
            "loopback_only": is_loopback_host(stack.settings.host),
        }

    @app.get("/healthz")
    async def healthz(request: Request) -> Dict[str, Any]:
        return ok(_health_payload(stack_of(request)))

    @app.get("/api/health")
    async def api_health(request: Request) -> Dict[str, Any]:
        return ok(_health_payload(stack_of(request)))

    @app.get("/health")
    async def health(request: Request) -> Dict[str, Any]:
        """存活探针别名；保持与 ``/healthz`` 相同的最小载荷。"""
        return ok(_health_payload(stack_of(request)))

    @app.get("/ready")
    async def ready(request: Request) -> Any:
        """就绪探针：只把「能否正确服务请求」所必需的依赖算作失败。

        SQLite 不可读、schema 版本落后都返回 503；CLI 缺失、外部 Provider
        不可达等可选依赖只作为信息字段，绝不让整个实例被判定为未就绪。
        """
        stack = stack_of(request)
        settings = stack.settings
        checks: Dict[str, Any] = {
            "data_dir": "ok" if settings.data_dir.is_dir() else "missing",
            "cli": "present" if settings.cli_bin_path.exists() else "missing",
            "bots": len(stack.supervisor.clients),
            "updates": len(stack.gateway.updates),
        }
        problems: List[str] = []
        if checks["data_dir"] != "ok":
            problems.append("data_dir")
        try:
            current = int(stack.db.schema_version())
            checks["database"] = "ok"
            checks["schema_version"] = current
            if current != SCHEMA_VERSION:
                checks["schema"] = "mismatch"
                problems.append("schema")
            else:
                checks["schema"] = "ok"
        except Exception as exc:  # noqa: BLE001 - 探针必须回答而不抛出
            checks["database"] = "error"
            checks["schema"] = "unknown"
            problems.append("database")
            log_event(
                "security", "readiness.database_unavailable", result="error",
                level=logging.ERROR, client="probe", method=request.method,
                path=request.url.path, status=503,
                message_hint=type(exc).__name__,
            )
        if problems:
            return JSONResponse(
                status_code=503,
                content={
                    "ok": False,
                    "ready": False,
                    "error_code": 503,
                    "description": "服务未就绪：" + ", ".join(problems),
                    "checks": checks,
                },
            )
        return ok({"ready": True, "checks": checks})

    @app.get("/", include_in_schema=False)
    async def index() -> Response:
        page = STATIC_DIR / "index.html"
        if not page.is_file():
            raise HTTPException(status_code=404, detail="管理后台尚未构建，请检查 studio/static/index.html")
        return render_page(page)

    @app.get("/site", include_in_schema=False)
    @app.get("/site/index.html", include_in_schema=False)
    async def site_index() -> Response:
        page = SITE_DIR / "index.html"
        if not page.is_file():
            raise HTTPException(status_code=404, detail="产品官网尚未构建")
        return render_page(page)

    if STATIC_DIR.is_dir():
        from fastapi.staticfiles import StaticFiles

        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    # 通道 B 的访客页与控制台的替身机器人面板（见 agent_admin 的模块文档）
    agent_admin.add_book_routes(app)
    agent_admin.add_admin_routes(app)
    # 可视化工作流画布与双人日程协商的管理路由
    workflow_admin.add_workflow_routes(app)
    # 外部 IM 官方桥接：管理员配置 + 三平台 Webhook（不新增监听端口）
    im_bridge.add_im_routes(app)
    # PAP v1 生态调用（hub 入站 / Mac Node 回调）与签名自更新管理面
    add_eco_routes(app, require_admin)
    # 开箱即用：模板目录、3 步向导建 Bot、连接 URI/二维码与 Live Playground
    add_quickstart_routes(app, require_admin)
    # 浏览器初始化向导 /setup：未初始化时可用，完成后永久锁定（403/302）
    add_setup_routes(app)
    # Operations Center：六只读面板、trace 时间线与可选适配器探测
    add_ops_routes(app, require_admin)
    # 多 Provider 注册、Agent 版本账本与会话回放（全部只读/管理面，只在回环暴露）
    add_provider_routes(app)
    add_version_routes(app)
    add_replay_routes(app)

    # ------------------------------------------------------------- session
    @app.get(f"{API_PREFIX}/session")
    async def admin_session(request: Request, _=Depends(require_admin)) -> Dict[str, Any]:
        stack = stack_of(request)
        locale = client_locale(request, stack.settings)
        source = str(getattr(request.state, "auth_source", ""))
        return ok({
            "authenticated": True,
            "auth_source": source,
            "csrf_required": source == "cookie",
            "locale": locale,
            "locales": list(LOCALES),
            "labels": LOCALE_LABELS,
            "strings": admin_strings(locale),
            "catalog_problems": assert_catalogs(),
            "version": APP_VERSION,
        })

    def _cookie_secure(request: Request) -> bool:
        forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        return request.url.scheme == "https" or forwarded == "https"

    @app.post(f"{API_PREFIX}/session/cookie")
    async def admin_session_cookie(request: Request, _=Depends(require_admin)) -> JSONResponse:
        """把当前请求头凭证换成 HttpOnly 会话 Cookie + 双重提交 CSRF Token。"""
        settings = stack_of(request).settings
        token = request_token(request, settings)
        csrf = secrets.token_urlsafe(24)
        secure = _cookie_secure(request)
        response = JSONResponse(ok({
            "csrf_token": csrf,
            "expires_in": COOKIE_SESSION_MAX_AGE,
            "secure": secure,
            "same_site": "strict",
        }))
        response.set_cookie(
            TOKEN_COOKIE, token, max_age=COOKIE_SESSION_MAX_AGE, path="/",
            httponly=True, samesite="strict", secure=secure,
        )
        log_event(
            "security", "admin.session_cookie_issued", client=request.client.host if request.client else "",
            method=request.method, path=request.url.path, status=200,
        )
        # 双重提交用的 CSRF Cookie 不是凭证，必须允许同源 JS 读取后放进请求头。
        response.set_cookie(
            CSRF_COOKIE, csrf, max_age=COOKIE_SESSION_MAX_AGE, path="/",
            httponly=False, samesite="strict", secure=secure,
        )
        return response

    @app.delete(f"{API_PREFIX}/session/cookie")
    async def admin_session_logout(request: Request, _=Depends(require_admin)) -> JSONResponse:
        response = JSONResponse(ok({"logged_out": True}))
        response.delete_cookie(TOKEN_COOKIE, path="/")
        response.delete_cookie(CSRF_COOKIE, path="/")
        return response

    @app.get(f"{API_PREFIX}/overview")
    async def admin_overview(request: Request, _=Depends(require_admin)) -> Dict[str, Any]:
        return ok(stack_of(request).overview())

    @app.post(f"{API_PREFIX}/tool-runs/{{run_id}}/cancel")
    async def admin_tool_run_cancel(
        run_id: str, request: Request, _=Depends(require_admin)
    ) -> JSONResponse:
        """协作式取消工具循环：置 cancelled，下一次轮询/续跑即停止执行。"""
        engine = getattr(stack_of(request), "tool_loop", None)
        if engine is None:
            raise HTTPException(
                status_code=503,
                detail={"ok": False, "error_code": 503, "description": "工具循环引擎未装配"},
            )
        result = engine.cancel(run_id, by="admin")
        if not result.get("ok"):
            return fail(404, "工具循环不存在", reason="not_found")
        admin_audit.record(
            stack_of(request).db, "tool.cancel", target=run_id, detail="api",
        )
        return ok(result)

    @app.get(f"{API_PREFIX}/status")
    async def admin_status(request: Request, _=Depends(require_admin)) -> Dict[str, Any]:
        stack = stack_of(request)
        dispatcher = getattr(stack, "dispatcher", None)
        return ok({
            "app": APP_NAME,
            "version": APP_VERSION,
            "python": sys.version.split()[0],
            "schema_version": stack.db.schema_version(),
            "loopback_only": is_loopback_host(stack.settings.host),
            "bots": len(stack.supervisor.clients),
            "capabilities": dispatcher.health() if dispatcher is not None else {},
        })

    # ---------------------------------------------------------------- bots
    @app.get(f"{API_PREFIX}/bots")
    async def bots_list(request: Request, _=Depends(require_admin)) -> Dict[str, Any]:
        stack = stack_of(request)
        bots = stack.db.list_bots()
        for row in bots:
            try:
                row["invite_link"] = stack.supervisor.invite_link(row)
            except OpaqueInviteError:
                row["invite_link"] = ""
        return ok({"bots": bots, "runtime": stack.supervisor.status()})

    @app.get(f"{API_PREFIX}/presets")
    async def presets_list(request: Request, _=Depends(require_admin)) -> Dict[str, Any]:
        return ok({"presets": presets.list_presets()})

    @app.post(f"{API_PREFIX}/bots")
    async def bots_create(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        payload = await body_of(request)
        preset_id = str(payload.get("preset") or "").strip()
        name = str(payload.get("name") or "").strip()
        if not name and not preset_id:
            return fail(400, "name 不能为空")
        wanted = normalize_locale(str(payload.get("default_locale") or ""))
        if payload.get("default_locale") and not wanted:
            return fail(400, f"不支持的语种 {payload['default_locale']!r}")
        if preset_id:
            try:
                port = await stack.supervisor.pick_free_port()
                applied = presets.apply_preset(
                    stack.db,
                    preset_id,
                    name=name,
                    display_name=str(payload.get("display_name") or ""),
                    locale=wanted,
                    port=port,
                    welcome_text=str(payload.get("welcome_text") or ""),
                )
            except PresetError as exc:
                return fail(400, str(exc))
            bot_id = str(applied["bot"]["id"])
            admin_audit.record(
                stack.db, "bot.create", bot_id=bot_id, target=preset_id,
                fields=["preset", *admin_audit.field_names(payload)], detail="preset",
            )
            for entry in applied["plugins"]:
                try:
                    await stack.plugins.update_config(
                        entry["id"], entry["config"], bot_id=bot_id, enabled=True
                    )
                except PluginError as exc:
                    return fail(500, f"预设已创建，但插件 {entry['id']} 启用失败：{exc}")
            snapshot_agent_version(stack, bot_id, "bot.create:preset")
            if bool(payload.get("start", True)):
                try:
                    await stack.supervisor.start_bot(bot_id)
                except SEND_ERRORS as exc:
                    return fail(502, f"预设已创建，但启动失败：{type(exc).__name__}: {exc}")
            return ok(
                {
                    "bot": stack.supervisor.detail(bot_id),
                    "preset": applied["preset"],
                    "version": applied["version"],
                    "plugins": applied["plugins"],
                    "i18n": applied["i18n"],
                }
            )
        try:
            bot = await stack.supervisor.create_bot(
                name,
                display_name=str(payload.get("display_name") or name),
                welcome_text=str(payload.get("welcome_text") or ""),
                auto_accept=bool(payload.get("auto_accept", True)),
                accept_incognito=bool(payload.get("accept_incognito", False)),
                business_address=bool(payload.get("business_address", False)),
                smp_servers=str(payload.get("smp_servers") or ""),
                default_locale=wanted,
                start=bool(payload.get("start", True)),
            )
        except SEND_ERRORS as exc:
            return fail(502, f"创建 Bot 失败：{type(exc).__name__}: {exc}")
        admin_audit.record(
            stack.db, "bot.create", bot_id=str(bot.get("id") or ""), target=str(bot.get("id") or ""),
            fields=admin_audit.field_names(payload), detail="direct",
        )
        snapshot_agent_version(stack, str(bot.get("id") or ""), "bot.create")
        return ok({"bot": bot, "i18n": {"welcome": bot.get("welcome_text", ""), "locale": bot.get("default_locale", "")}})

    @app.get(f"{API_PREFIX}/bots/{{bot_id}}")
    async def bot_detail(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        try:
            detail = stack.supervisor.detail(bot_id)
        except BotSupervisorError as exc:
            return fail(404, str(exc))
        return ok({"bot": detail})

    @app.patch(f"{API_PREFIX}/bots/{{bot_id}}")
    async def bot_update(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        existing = stack.db.get_bot(bot_id)
        if existing is None:
            return fail(404, f"Bot {bot_id} 不存在")
        payload = await body_of(request)
        allowed = {
            "display_name", "welcome_text", "auto_accept", "accept_incognito",
            "business_address", "default_locale", "smp_servers", "webhook_url",
        }
        fields = {key: value for key, value in payload.items() if key in allowed}
        if not fields:
            return fail(400, f"没有可更新字段，允许：{sorted(allowed)}")
        if "default_locale" in fields:
            normalized = normalize_locale(str(fields["default_locale"] or ""))
            if str(fields["default_locale"] or "") and not normalized:
                return fail(400, f"不支持的语种 {fields['default_locale']!r}")
            fields["default_locale"] = normalized
        if "webhook_url" in fields:
            try:
                fields["webhook_url"] = safe_webhook_url(str(fields["webhook_url"] or ""))
            except ValueError as exc:
                return fail(400, str(exc))
        changed = sorted(key for key, value in fields.items() if existing.get(key) != value)
        receipt: Optional[Dict[str, Any]] = None
        if {"welcome_text", "auto_accept", "accept_incognito", "business_address"} & set(fields):
            greeting = {key: fields.pop(key) for key in
                        ("welcome_text", "auto_accept", "accept_incognito", "business_address") if key in fields}
            try:
                receipt = await stack.supervisor.update_greeting(bot_id, **greeting)
            except SEND_ERRORS as exc:
                return fail(502, f"更新 Bot 失败：{type(exc).__name__}: {exc}")
        bot = stack.db.get_bot(bot_id)
        if fields:
            try:
                bot = stack.db.update_bot(bot_id, **fields)
            except LedgerError as exc:
                return fail(400, str(exc))
        if changed:
            admin_audit.record(
                stack.db, "bot.update", bot_id=bot_id, target=bot_id,
                fields=changed, detail="api",
            )
            snapshot_agent_version(stack, bot_id, "bot.update")
        out: Dict[str, Any] = {"bot": bot}
        if receipt is not None:
            out["greeting"] = receipt
        return ok(out)

    @app.delete(f"{API_PREFIX}/bots/{{bot_id}}")
    async def bot_delete(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        if stack.db.get_bot(bot_id, include_deleted=True) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        purge = (request.query_params.get("purge", "1") != "0")
        try:
            result = await stack.supervisor.remove_bot(bot_id, purge_files=purge)
        except SEND_ERRORS as exc:
            return fail(502, f"删除 Bot 失败：{type(exc).__name__}: {exc}")
        admin_audit.record(
            stack.db, "bot.delete", bot_id=bot_id, target=bot_id,
            detail="purge" if purge else "soft",
        )
        return ok({"removed": bot_id, "purged": purge, "detail": result})

    # ------------------------------------------------------- token lifecycle
    @app.get(f"{API_PREFIX}/tokens/{{bot_id}}")
    async def token_status(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        try:
            return ok(stack_of(request).db.bot_token_status(bot_id))
        except LedgerError as exc:
            return fail(404, str(exc))

    @app.post(f"{API_PREFIX}/tokens/{{bot_id}}/rotate")
    async def token_rotate(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        try:
            rotated = stack.db.rotate_bot_token(bot_id)
        except LedgerError as exc:
            return fail(404, str(exc))
        audit_id = admin_audit.record(
            stack.db, "token.rotate", bot_id=bot_id, target=bot_id,
            fields=("bot_token",), detail="rotated",
        )
        # 新明文只在这里出现一次；列表/审计/日志都只有掩码与字段名。
        return ok({**rotated, "audit_id": audit_id})

    @app.post(f"{API_PREFIX}/tokens/{{bot_id}}/revoke")
    async def token_revoke(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        try:
            revoked = stack.db.revoke_bot_token(bot_id)
        except LedgerError as exc:
            return fail(404, str(exc))
        audit_id = admin_audit.record(
            stack.db, "token.revoke", bot_id=bot_id, target=bot_id,
            fields=("bot_token",), detail="revoked",
        )
        return ok({**revoked, "audit_id": audit_id})

    # ---------------------------------------------------- capp_t scope
    @app.get(f"{API_PREFIX}/bots/{{bot_id}}/scope")
    async def bot_scope_status(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        bot = stack.db.get_bot(bot_id)
        if bot is None:
            return fail(404, f"Bot {bot_id} 不存在")
        raw = str(bot.get("capability_scope") or "")
        grants: List[Dict[str, str]] = []
        problem = ""
        try:
            grants = CapabilityScopeEnforcer.parse(raw).as_list()
        except ScopeError as exc:
            problem = exc.code
        return ok({
            "bot_id": bot_id,
            "capp_t": raw,
            "scoped": bool(raw),
            "grants": grants,
            "error": problem,
        })

    @app.put(f"{API_PREFIX}/bots/{{bot_id}}/scope")
    async def bot_scope_update(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        if stack.db.get_bot(bot_id) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        payload = await body_of(request)
        if "capp_t" not in payload and "capability_scope" not in payload:
            return fail(400, "缺少 capp_t")
        raw = payload.get("capp_t", payload.get("capability_scope"))
        try:
            result = stack.db.set_bot_capability_scope(bot_id, raw)
        except LedgerError as exc:
            return fail(400, str(exc))
        audit_id = admin_audit.record(
            stack.db, "token.scope.update", bot_id=bot_id, target=bot_id,
            fields=("capability_scope",), detail="scoped" if result["scoped"] else "cleared",
        )
        return ok({**result, "audit_id": audit_id})

    # ----------------------------------------------------------- admin audit
    @app.get(f"{API_PREFIX}/audit-logs")
    async def audit_logs(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        bot_id = request.query_params.get("bot_id") or None
        action = request.query_params.get("action") or None
        if action is not None and not admin_audit.valid_action(action):
            return fail(400, f"未知审计动作 {action!r}")
        try:
            limit = int(request.query_params.get("limit", "200") or 200)
            offset = int(request.query_params.get("offset", "0") or 0)
        except ValueError:
            return fail(400, "limit/offset 必须是整数")
        rows = stack.db.list_admin_audit(
            bot_id=bot_id, action=action, limit=max(1, min(limit, 1000)), offset=max(0, offset)
        )
        return ok({
            "logs": rows,
            "total": stack.db.admin_audit_count(bot_id=bot_id, action=action),
            "actions": list(ADMIN_AUDIT_ACTIONS),
        })

    @app.get(f"{API_PREFIX}/audit-logs/export")
    async def audit_export(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        bot_id = request.query_params.get("bot_id") or None
        action = request.query_params.get("action") or None
        if action is not None and not admin_audit.valid_action(action):
            return fail(400, f"未知审计动作 {action!r}")
        fmt = str(request.query_params.get("format") or "csv").strip().lower()
        rows: List[Dict[str, Any]] = []
        offset = 0
        while True:
            page = stack.db.list_admin_audit(
                bot_id=bot_id, action=action, limit=1000, offset=offset
            )
            rows.extend(page)
            if len(page) < 1000:
                break
            offset += 1000
        if fmt == "json":
            return ok({"logs": rows, "total": len(rows)})
        if fmt != "csv":
            return fail(400, "format 只支持 csv 或 json")
        return Response(
            content=admin_audit.export_csv(rows),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="admin-audit.csv"'},
        )

    for verb, action in (("start", "start_bot"), ("stop", "stop_bot"), ("restart", "restart_bot")):
        _lifecycle_route(app, API_PREFIX, verb, action)

    @app.get(f"{API_PREFIX}/bots/{{bot_id}}/qrcode")
    async def bot_qrcode(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        # 与 /qr.png 同一条判据：Bot 不存在是 404，存在但还没地址才是 409，
        # 控制台据此决定抽屉里写"没有地址"还是写"取不到"。
        if stack.db.get_bot(bot_id) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        try:
            return ok(stack.supervisor.bot_qr(bot_id, save=False))
        except BotSupervisorError as exc:
            return fail(409, str(exc))

    @app.get(f"{API_PREFIX}/bots/{{bot_id}}/qr.png")
    async def bot_qr_png(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        bot = stack.db.get_bot(bot_id)
        if bot is None:
            return fail(404, f"Bot {bot_id} 不存在")
        link = str(bot.get("permanent_link") or bot.get("contact_address") or "")
        if not link:
            return fail(409, "该 Bot 还没有永久联系地址")
        raw_mode = str(request.query_params.get("raw") or "").lower() in {"1", "true", "yes", "on"}
        if not raw_mode:
            try:
                link = stack.supervisor.invite_link(bot)
            except OpaqueInviteError as exc:
                return fail(409, f"邀请链接隐私封装失败：{exc}")
        try:
            # ``box`` 来自查询串：非数字不是 500 的理由，超大值更不该让调用方一句话
            # 就把管理端口拖去渲一张吃满内存的图。1–32 覆盖控制台的 4 与 8。
            box = int(request.query_params.get("box", "8"))
        except (TypeError, ValueError):
            box = 8
        try:
            png = stack.supervisor.qr_png(link, box_size=max(1, min(box, 32)))
        except QRCapacityError as exc:
            # 地址有效、只是画不出图：409 让控制台走降级抽屉，500 只会把原因埋进日志。
            return fail(409, f"二维码容量不足：{exc}")
        except (ValueError, OSError) as exc:
            return fail(500, f"二维码生成失败：{exc}")
        return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})

    @app.post(f"{API_PREFIX}/bots/{{bot_id}}/send")
    async def bot_send(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        payload = await body_of(request)
        ref = str(payload.get("chat_ref") or payload.get("to") or "")
        text = str(payload.get("text") or "")
        if not ref or not text:
            return fail(400, "chat_ref 与 text 均为必填")
        delivered = await stack.gateway.deliver(bot_id, ref, text)
        if not delivered:
            return fail(502, f"发送到 {ref} 失败，请查看最近日志")
        return ok({"delivered": True, "chat_ref": ref})

    @app.get(f"{API_PREFIX}/bots/{{bot_id}}/contacts")
    async def bot_contacts(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        try:
            return ok({"contacts": await stack.supervisor.list_contacts(bot_id)})
        except SEND_ERRORS as exc:
            return fail(502, f"读取联系人失败：{type(exc).__name__}: {exc}")

    @app.get(f"{API_PREFIX}/bots/{{bot_id}}/groups")
    async def bot_groups(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        try:
            return ok({"groups": await stack.supervisor.list_groups(bot_id)})
        except SEND_ERRORS as exc:
            return fail(502, f"读取群组失败：{type(exc).__name__}: {exc}")

    @app.post(f"{API_PREFIX}/bots/{{bot_id}}/groups")
    async def bot_group_create(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        payload = await body_of(request)
        name = str(payload.get("name") or "").strip()
        if not name:
            return fail(400, "name 不能为空")
        try:
            if str(payload.get("link_role") or ""):
                raw_gid = str(payload.get("group_id") or "").strip()
                if not raw_gid.isdigit():
                    return fail(400, "生成群链接需要数字 group_id")
                return ok(await stack.supervisor.create_group_link(bot_id, int(raw_gid), str(payload["link_role"])))
            return ok(await stack.supervisor.create_group(bot_id, name))
        except (*SEND_ERRORS, ValueError) as exc:
            return fail(502, f"创建群组/短链失败：{type(exc).__name__}: {exc}")

    # -------------------------------------------------------- reply rules
    @app.get(f"{API_PREFIX}/bots/{{bot_id}}/rules")
    async def rules_list(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        if stack.db.get_bot(bot_id) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        return ok({"rules": stack.db.list_reply_rules(bot_id), "commands": stack.rules.command_names()})

    @app.post(f"{API_PREFIX}/bots/{{bot_id}}/rules")
    async def rules_upsert(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        if stack.db.get_bot(bot_id) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        payload = await body_of(request)
        try:
            rule = stack.db.upsert_reply_rule(
                bot_id,
                rule_id=payload.get("rule_id"),
                name=str(payload.get("name") or ""),
                trigger_type=str(payload.get("trigger_type") or ""),
                pattern=str(payload.get("pattern") or ""),
                reply_text=str(payload.get("reply_text") or payload.get("reply") or ""),
                cooldown_seconds=int(payload.get("cooldown_seconds") or 0),
                enabled=bool(payload.get("enabled", True)),
                priority=int(payload.get("priority", 100)),
            )
        except (LedgerError, ValueError) as exc:
            return fail(400, str(exc))
        stack.rules.invalidate_cache()
        snapshot_agent_version(stack, bot_id, "reply_rule.upsert")
        return ok({"rule": rule})

    @app.delete(f"{API_PREFIX}/rules/{{rule_id}}")
    async def rules_delete(rule_id: int, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        existing = stack.db.get_reply_rule(rule_id)
        if not stack.db.delete_reply_rule(rule_id):
            return fail(404, f"规则 {rule_id} 不存在")
        stack.rules.invalidate_cache()
        if existing is not None:
            snapshot_agent_version(stack, str(existing.get("bot_id") or ""), "reply_rule.delete")
        return ok({"deleted": rule_id})

    @app.post(f"{API_PREFIX}/rules/preview")
    async def rules_preview(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        payload = await body_of(request)
        bot_id = str(payload.get("bot_id") or "")
        text = str(payload.get("text") or "")
        if not bot_id or not text:
            return fail(400, "bot_id 与 text 均为必填")
        if stack.db.get_bot(bot_id) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        decision = stack.rules.preview(bot_id, text, sender=str(payload.get("sender") or "preview"))
        return ok({
            "matched": decision.matched,
            "will_send": decision.should_send,
            "rule_id": decision.rule_id,
            "trigger_type": decision.trigger_type,
            "reply": decision.reply,
            "status": decision.status,
            "suppressed_by": decision.suppressed_by,
            "context": decision.context,
        })

    # ------------------------------------------------------ routing rules
    @app.get(f"{API_PREFIX}/bots/{{bot_id}}/routing")
    async def routing_list(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        if stack.db.get_bot(bot_id) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        return ok({
            "rules": stack.db.list_routing_rules(bot_id),
            "known_groups": stack.router.known_groups(bot_id),
            "tickets": stack.router.tickets.open_tickets(bot_id),
        })

    @app.post(f"{API_PREFIX}/bots/{{bot_id}}/routing")
    async def routing_upsert(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        if stack.db.get_bot(bot_id) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        payload = await body_of(request)
        try:
            rule = stack.db.upsert_routing_rule(
                bot_id,
                rule_id=payload.get("rule_id"),
                name=str(payload.get("name") or ""),
                source_type=str(payload.get("source_type") or "any"),
                source_ref=str(payload.get("source_ref") or ""),
                keyword_mode=str(payload.get("keyword_mode") or "any"),
                keywords=_keywords(payload.get("keywords")),
                target_type=str(payload.get("target_type") or "group"),
                target_ref=str(payload.get("target_ref") or ""),
                template=str(payload.get("template") or ""),
                quote_reply=bool(payload.get("quote_reply", True)),
                cooldown_seconds=int(payload.get("cooldown_seconds") or 0),
                enabled=bool(payload.get("enabled", True)),
            )
        except (LedgerError, ValueError) as exc:
            return fail(400, str(exc))
        stack.router.invalidate_cache()
        snapshot_agent_version(stack, bot_id, "routing_rule.upsert")
        return ok({"rule": rule})

    @app.delete(f"{API_PREFIX}/routing/{{rule_id}}")
    async def routing_delete(rule_id: int, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        existing = stack.db.get_routing_rule(rule_id)
        if not stack.db.delete_routing_rule(rule_id):
            return fail(404, f"路由规则 {rule_id} 不存在")
        stack.router.invalidate_cache()
        if existing is not None:
            snapshot_agent_version(stack, str(existing.get("bot_id") or ""), "routing_rule.delete")
        return ok({"deleted": rule_id})

    @app.post(f"{API_PREFIX}/routing/preview")
    async def routing_preview(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        payload = await body_of(request)
        bot_id = str(payload.get("bot_id") or "")
        if not bot_id:
            return fail(400, "bot_id 必填")
        chat_type = str(payload.get("chat_type") or "direct")
        try:
            ref = str(payload.get("chat_ref") or "") or ref_for(chat_type, payload.get("chat_id") or 1)
            message = InboundMessage(
                bot_id=bot_id,
                text=str(payload.get("text") or ""),
                chat_type=chat_type,
                chat_ref=ref,
                sender=str(payload.get("sender") or "preview"),
                sender_name=str(payload.get("sender_name") or "Preview"),
            )
        except ValueError as exc:
            return fail(400, str(exc))
        decision = stack.router.plan(message)
        return ok({
            "forwarded": decision.forwarded,
            "status": decision.status,
            "matched_rules": decision.matched_rules,
            "plans": [plan.as_dict() for plan in decision.plans],
            "reply_to_sender": decision.reply_to_sender,
        })

    # ------------------------------------------------------------ plugins
    @app.get(f"{API_PREFIX}/plugins")
    async def plugins_list(request: Request, _=Depends(require_admin)) -> Any:
        return ok(stack_of(request).plugins.health())

    @app.patch(f"{API_PREFIX}/plugins/{{plugin_id}}")
    async def plugins_update(plugin_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        payload = await body_of(request)
        bot_id = str(payload.get("bot_id") or "")
        before_row = stack.db.get_plugin_config(plugin_id, bot_id=bot_id)
        before = dict(before_row["config"]) if before_row else {}
        before_enabled = bool(before_row["enabled"]) if before_row else None
        try:
            if "enabled" in payload and "config" not in payload:
                health = await stack.plugins.set_enabled(plugin_id, bool(payload["enabled"]), bot_id=bot_id)
            else:
                health = await stack.plugins.update_config(
                    plugin_id, dict(payload.get("config") or {}), bot_id=bot_id,
                    enabled=payload.get("enabled"),
                )
        except PluginError as exc:
            return fail(400, str(exc))
        after_row = stack.db.get_plugin_config(plugin_id, bot_id=bot_id)
        after = dict(after_row["config"]) if after_row else {}
        after_enabled = bool(after_row["enabled"]) if after_row else None
        diff = admin_audit.config_changes(before, after)
        plugin_fields = list(diff["plugin"])
        if "enabled" in payload and before_enabled != after_enabled:
            plugin_fields.append("enabled")
        if plugin_fields:
            admin_audit.record(
                stack.db, "plugin.config.update", bot_id=bot_id, target=plugin_id,
                fields=plugin_fields, detail="api",
            )
        if diff["profile"]:
            admin_audit.record(
                stack.db, "execution_profile.update", bot_id=bot_id, target=plugin_id,
                fields=diff["profile"], detail="api",
            )
        if bot_id and (plugin_fields or diff["profile"]):
            snapshot_agent_version(stack, bot_id, f"plugin.{plugin_id}.update")
        return ok({"plugin": health})

    # ------------------------------------------------------ logs & updates
    @app.get(f"{API_PREFIX}/logs")
    async def logs_list(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        bot_id = request.query_params.get("bot_id") or None
        limit = int(request.query_params.get("limit", "50") or 50)
        return ok({
            "logs": stack.db.recent_logs(bot_id, limit=max(1, min(limit, 500))),
            "stats": stack.db.message_stats(bot_id),
        })

    @app.get(f"{API_PREFIX}/updates")
    async def updates_list(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        bot_id = request.query_params.get("bot_id", "")
        offset = int(request.query_params.get("offset", "0") or 0)
        limit = int(request.query_params.get("limit", "50") or 50)
        updates = stack.gateway.get_updates(bot_id, offset=offset, limit=max(1, min(limit, 500)))
        return ok({"updates": updates, "buffered": len(stack.gateway.updates)})

    # ------------------------------------------------------------ backups
    @app.post(f"{API_PREFIX}/backup/export")
    async def backup_export(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        payload = await body_of(request)
        bot_id = str(payload.get("bot_id") or "")
        if not bot_id:
            return fail(400, "bot_id 必填")
        try:
            info = await stack.supervisor.export_bundle(
                bot_id,
                passphrase=str(payload.get("passphrase") or ""),
                dest=payload.get("dest") or None,
            )
        except SEND_ERRORS as exc:
            return fail(502, f"冷备导出失败：{type(exc).__name__}: {exc}")
        if payload.get("inline"):
            path = Path(info["file"])
            info = {**info, "base64": base64.b64encode(path.read_bytes()).decode("ascii")}
        return ok({"bundle": info})

    @app.post(f"{API_PREFIX}/backup/import")
    async def backup_import(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        payload = await body_of(request)
        bundle = str(payload.get("bundle") or payload.get("file") or "")
        blob = payload.get("base64") or ""
        if blob:
            target = stack.settings.backups_dir / f"restore-{int(time.time())}.pbsb"
            target.write_bytes(base64.b64decode(blob))
            bundle = str(target)
        if not bundle:
            return fail(400, "bundle 或 base64 必填其一")
        try:
            info = await stack.supervisor.import_bundle(
                bundle,
                passphrase=str(payload.get("passphrase") or ""),
                bot_id=payload.get("bot_id") or None,
                name=str(payload.get("name") or ""),
                start=bool(payload.get("start", False)),
            )
        except SEND_ERRORS as exc:
            return fail(502, f"冷备还原失败：{type(exc).__name__}: {exc}")
        return ok({"bot": info})

    @app.get(f"{API_PREFIX}/backups")
    async def backups_list(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        # 旁车 .json 只存校验元数据，不是可还原的备份
        items = sorted(
            path
            for pattern in ("*.botbundle", "*.botbundleenc", "*.pbsb")
            for path in stack.settings.backups_dir.glob(pattern)
        )
        return ok({
            "backups": [
                {
                    "file": str(path),
                    "bytes": path.stat().st_size,
                    "mtime": path.stat().st_mtime,
                    "encrypted": path.name.endswith(".botbundleenc"),
                }
                for path in items
            ]
        })

    # -------------------------------------------------------------- hooks
    @app.post(HOOK_PREFIX + "/{bot_id}/{secret}")
    async def inbound_hook(bot_id: str, secret: str, request: Request) -> Any:
        """Alert ingestion; the shared secret is the only credential here."""
        stack = stack_of(request)
        if stack.db.get_bot(bot_id) is None:
            return fail(404, f"Bot {bot_id} 不存在")
        payload = await body_of(request)
        result = await stack.plugins.handle_hook(bot_id, secret, payload)
        if result.get("status") in {"no_plugin", "unauthorized", "error"}:
            return fail(401 if result.get("status") == "unauthorized" else 404,
                        "该 bot 没有启用中的入站 Webhook 插件或密钥不匹配", **{"result": result})
        return ok({"result": result})

    # ---------------------------------------------------------- diagnostics
    @app.get(f"{API_PREFIX}/config")
    async def config_view(request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        settings = stack.settings
        bots = stack.db.list_bots()
        bot = bots[0] if bots else None
        argv: List[str] = []
        wrapper = ""
        if bot is not None:
            paths = stack.supervisor.paths_for(bot["id"])
            argv = build_cli_argv(
                stack.supervisor.cli_binary or settings.cli_bin_path,
                int(bot["port"]),
                paths,
                smp_servers=effective_smp_servers(bot, settings),
            )
            wrapper = render_wrapper_script(argv, bot_id=bot["id"], paths=paths)
        return ok({
            "host": settings.host,
            "port": settings.port,
            "data_dir": str(settings.data_dir),
            "db_file": str(settings.db_file),
            "state_file": str(settings.state_file),
            "bots_dir": str(settings.bots_dir),
            "backups_dir": str(settings.backups_dir),
            "cli_bin_path": str(settings.cli_bin_path),
            "cli_present": settings.cli_bin_path.exists(),
            "ws_port_base": settings.ws_port_base,
            "ws_port_max": settings.ws_port_max,
            "smp_servers": effective_smp_servers(bot, settings) if bot else [],
            "default_locale": settings.default_locale,
            "allow_lan": settings.allow_lan,
            "loopback_only": is_loopback_host(settings.host),
            "token_configured": bool(settings.admin_token),
            "token_masked": _mask(settings.admin_token),
            "warnings": settings.startup_warnings,
            "permission_warnings": settings.security_warnings(),
            "example_argv": argv,
            "wrapper_preview": wrapper,
        })

    @app.get(f"{API_PREFIX}/i18n/parity")
    async def i18n_parity(request: Request, _=Depends(require_admin)) -> Any:
        return ok({"locales": list(LOCALES), "problems": assert_catalogs(), "parity": parity_report()})


def _lifecycle_route(app: FastAPI, prefix: str, verb: str, action: str) -> None:
    """Expose ``start``/``stop``/``restart`` without closing over the loop var."""

    async def endpoint(bot_id: str, request: Request, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        method: Callable[[str], Awaitable[Dict[str, Any]]] = getattr(stack.supervisor, action)
        try:
            result = await method(bot_id)
        except SEND_ERRORS as exc:
            return fail(502, f"{verb} 失败：{type(exc).__name__}: {exc}")
        return ok({verb: True, "bot": result})

    app.add_api_route(
        f"{prefix}/bots/{{bot_id}}/{verb}",
        endpoint,
        methods=["POST"],
        name=f"bot_{verb}",
        description=f"对受管 Bot 执行 {verb}",
    )


def safe_webhook_url(url: str) -> str:
    """Outbound webhooks may only be https or loopback http (net_guard policy)."""
    cleaned = (url or "").strip()
    if not cleaned:
        return ""
    try:
        check_url(cleaned, schemes=("http", "https"), ports=WEBHOOK_PORTS, allow_loopback=True)
    except EgressBlocked as exc:
        raise ValueError(f"webhook_url 不可用：{exc.description}") from exc
    return cleaned


def _keywords(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [item.strip() for item in value.replace("|", ",").split(",") if item.strip()]
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    raise ValueError("keywords 必须是字符串或字符串数组")


def _mask(secret: str) -> str:
    """固定掩码：只回答「是否已配置」，不泄露任何前缀/后缀/长度。"""
    return "********" if secret else ""


# ------------------------------------------------------------------------ CLI
def _bootstrap_env(args: argparse.Namespace) -> Settings:
    if getattr(args, "env_file", ""):
        os.environ["STUDIO_ENV_FILE"] = str(Path(args.env_file).expanduser())
    if getattr(args, "data_dir", ""):
        os.environ["STUDIO_DATA_DIR"] = str(Path(args.data_dir).expanduser())
    if getattr(args, "port", None):
        os.environ["STUDIO_PORT"] = str(args.port)
    if getattr(args, "host", ""):
        os.environ["STUDIO_HOST"] = str(args.host)
    if getattr(args, "token", ""):
        os.environ["STUDIO_ADMIN_TOKEN"] = str(args.token)
    return load_settings()


def cmd_check(settings: Settings) -> int:
    """Report configuration and dependency health without binding a socket."""
    import importlib

    report = {
        "app": APP_NAME,
        "version": APP_VERSION,
        "python": sys.version.split()[0],
        "settings": {
            "host": settings.host,
            "port": settings.port,
            "data_dir": str(settings.data_dir),
            "cli_bin_path": str(settings.cli_bin_path),
            "default_locale": settings.default_locale,
            "token_configured": bool(settings.admin_token),
        },
        "loopback_only": is_loopback_host(settings.host),
        "dependencies": {},
        "catalog": {"locales": len(LOCALES), "problems": assert_catalogs()},
        "warnings": settings.startup_warnings,
    }
    for module in ("fastapi", "uvicorn", "pydantic", "websockets", "httpx", "qrcode", "cryptography"):
        try:
            imported = importlib.import_module(module)
            report["dependencies"][module] = getattr(imported, "__version__", "ok")
        except ImportError as exc:
            report["dependencies"][module] = f"缺失：{exc}"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    missing = [name for name, value in report["dependencies"].items() if str(value).startswith("缺失")]
    return 1 if missing or report["catalog"]["problems"] else 0


def cmd_serve(settings: Settings, *, reload: bool = False) -> int:
    import uvicorn

    if not is_loopback_host(settings.host) and not settings.allow_lan:
        print(f"拒绝启动：{settings.host} 非回环地址（如需对外暴露请显式 STUDIO_ALLOW_LAN=1）", file=sys.stderr)
        return 78
    try:
        runtime_lock = RuntimeLock(settings.data_dir, purpose="serve").acquire()
    except RuntimeLockError as exc:
        print(f"拒绝启动：{exc}", file=sys.stderr)
        return 75
    try:
        # 零配置引导：数据目录 / 0600 密钥 / SQLite 迁移 / 一次性管理员令牌。
        # 必须在 configure_logging 之前完成，新生成的令牌同时进入脱敏登记。
        zero = prepare_zero_config(settings)
        configure_logging(
            level="INFO",
            json_mode=str(settings.log_format or "").lower() == "json",
            secrets=[
                settings.admin_token,
                settings.reasoner_api_key,
                settings.mac_node_token,
                str(zero.get("token") or ""),
            ],
        )
        if not safe_fs.SAFE_WALK:
            print(
                "[warn] 当前平台不支持 dir_fd + O_NOFOLLOW，文件工具降级为打开后同一性校验",
                file=sys.stderr,
            )
        for warning in settings.startup_warnings:
            print(f"[warn] {warning}", file=sys.stderr)
        keys = ", ".join(zero.get("keys_ready") or []) or "不生成（严格模式）"
        print(
            f"[info] 数据目录 {zero['data_dir']}（schema v{zero['schema_version']}；密钥：{keys}）"
        )
        print(f"[info] 控制台地址 http://{settings.host}:{settings.port}/")
        if not setup_wizard.is_completed(settings):
            print(
                f"[info] 初始化向导 http://{settings.host}:{settings.port}/setup"
                "（浏览器完成初始化后永久锁定）"
            )
        if zero.get("token_created"):
            print(
                f"[info] 首次启动：管理员令牌（仅本次打印，已保存到 "
                f"{settings.admin_token_file}，权限 0600）：{zero['token']}"
            )
        elif zero.get("admin_token_source") == "file":
            print(f"[info] 管理员令牌读取自 {settings.admin_token_file}（权限 0600）")
        # stdout 被重定向/被 docker 接管时是块缓冲：一次性令牌必须在进程存活期间
        # 对 `> log` 与 `docker compose logs` 可见，因此显式冲掉缓冲区。
        sys.stdout.flush()
        app = create_app(settings)
        uvicorn.run(app, host=settings.host, port=settings.port, log_level="info", reload=False)
        return 0
    finally:
        runtime_lock.release()


def cmd_self_test(settings: Optional[Settings] = None, *, groups: Optional[List[str]] = None) -> int:
    from .selftest import SELF_TEST_GROUPS, SelfTest

    unknown = [name for name in (groups or []) if name not in SELF_TEST_GROUPS]
    if unknown:
        print(f"未知自检分组 {unknown}，可选：{list(SELF_TEST_GROUPS)}", file=sys.stderr)
        return 2
    selected = [name for name in SELF_TEST_GROUPS if not groups or name in groups]
    test = SelfTest(settings=settings, only=selected)
    total = test.run_all()
    print(f"自检分组 {len(selected)}/{len(SELF_TEST_GROUPS)} 组，断言 {total} 条，失败 {test.failures} 条")
    return 0 if test.ok else 1


def cmd_backup(settings: Settings, destination: str = "", keep: int = -1) -> int:
    """离线/在线安全备份 CLI：一致性快照 + 完整性校验 + 0600 + 保留策略。"""
    settings.ensure_directories()
    target = Path(destination).expanduser() if destination else (
        settings.backups_dir
        / f"backup-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}.db"
    )
    try:
        info = backup_database(settings.db_file, target)
    except (LedgerError, OSError) as exc:
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    retention_keep = settings.backup_keep if keep < 0 else keep
    pruned = prune_backups(target.parent, retention_keep)
    print(json.dumps({"ok": True, "backup": info, "retention": {"keep": retention_keep, **pruned}}, ensure_ascii=False, indent=2))
    return 0 if not pruned["failed"] else 1


def cmd_restore(settings: Settings, source: str) -> int:
    """恢复前校验 + 失败回滚；要求目标服务已停止（覆盖 WAL 前先清旁车文件）。"""
    try:
        runtime_lock = RuntimeLock(settings.data_dir, purpose="restore").acquire()
    except RuntimeLockError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    try:
        info = restore_database(Path(source).expanduser(), settings.db_file)
    except (LedgerError, OSError) as exc:
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    finally:
        runtime_lock.release()
    print(json.dumps({"ok": True, "restore": info}, ensure_ascii=False, indent=2))
    return 0


def cmd_update_check(settings: Settings) -> int:
    """只检查最新发行版并验证签名（不下载归档、不改运行目录）。"""
    updater = AutoUpdater.from_settings(settings)
    try:
        result = asyncio.run(updater.check())
    except UpdateError as exc:
        print(json.dumps(exc.to_body(), ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_update_apply(settings: Settings, *, confirmed: bool) -> int:
    """下载→验签→安全解包→原子交换→重启；失败自动回滚并保留旧版本。"""
    if not confirmed:
        print("--update-apply 会替换运行目录并重启服务，必须同时给出 --yes", file=sys.stderr)
        return 2
    updater = AutoUpdater.from_settings(settings)
    try:
        prepared = asyncio.run(updater.prepare())
        if prepared.get("state") == "up_to_date":
            print(json.dumps(prepared, ensure_ascii=False, indent=2))
            return 0
        result = updater.apply(Path(str(prepared["staged_dir"])), str(prepared["version"]))
    except UpdateError as exc:
        print(json.dumps(exc.to_body(), ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python3 -m app.main", description="POPOPX Bot Studio")
    parser.add_argument("--self-test", action="store_true", help="运行全量自检门禁（默认不启动服务）")
    parser.add_argument("--group", action="append", dest="groups", metavar="NAME", help="只运行指定自检分组，可重复")
    parser.add_argument("--check", action="store_true", help="只校验配置、权限与依赖")
    parser.add_argument("--serve", action="store_true", help="启动 Web 服务（默认行为）")
    parser.add_argument(
        "--backup", nargs="?", const="", default=None, metavar="PATH",
        help="备份 SQLite 账本；省略 PATH 时写入 <data_dir>/backups/backup-<时间戳>.db",
    )
    parser.add_argument(
        "--backup-keep", type=int, default=-1, metavar="N",
        help="备份后只保留最新 N 份 CLI 备份（默认读取 STUDIO_BACKUP_KEEP，0 停用清理）",
    )
    parser.add_argument("--restore", default="", metavar="PATH", help="从备份文件恢复 SQLite 账本（需先停止服务）")
    parser.add_argument("--update-check", action="store_true", help="检查 GitHub 最新发行版并验证签名（只读，不下载归档）")
    parser.add_argument("--update-apply", action="store_true", help="下载并应用签名更新（原子交换 + 重启；失败自动回滚）")
    parser.add_argument("--yes", action="store_true", help="确认执行 --update-apply")
    parser.add_argument("--host", default="", help="监听地址，默认 127.0.0.1")
    parser.add_argument("--port", type=int, default=0, help="监听端口，默认 8090")
    parser.add_argument("--data-dir", default="", help="覆盖 STUDIO_DATA_DIR")
    parser.add_argument("--env-file", default="", help="指定 .env 路径")
    parser.add_argument("--token", default="", help="临时覆盖 STUDIO_ADMIN_TOKEN")
    parser.add_argument("--version", action="store_true", help="打印版本")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.version:
        print(f"{APP_NAME} {APP_VERSION}")
        return 0
    settings = _bootstrap_env(args)
    actions = [args.self_test, args.check, bool(args.restore), args.backup is not None,
               args.update_check, args.update_apply]
    if sum(actions) > 1:
        print("--self-test / --check / --backup / --restore / --update-check / --update-apply 一次只能运行一个", file=sys.stderr)
        return 2
    if args.backup is not None:
        return cmd_backup(settings, args.backup, args.backup_keep)
    if args.restore:
        return cmd_restore(settings, args.restore)
    if args.update_check:
        return cmd_update_check(settings)
    if args.update_apply:
        return cmd_update_apply(settings, confirmed=bool(args.yes))
    if args.self_test:
        return cmd_self_test(settings, groups=args.groups)
    if args.check:
        return cmd_check(settings)
    return cmd_serve(settings)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
