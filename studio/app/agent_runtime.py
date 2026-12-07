"""替身机器人的编排层 —— Needle 3、偏好规则、Mac Node、A2A 协商、访客门户的唯一调用点。

分层规矩：:mod:`app.needle3_runtime`（意图抽取）、:mod:`app.agent_preferences`（主人偏好）、
:mod:`app.mac_node_bridge`（严格回环日历）、:mod:`app.a2a`（通道 A）、
:mod:`app.guest_portal`（通道 B）互不认识，只认自己的输入。把它们串起来、并且唯一
碰 ``services`` 的就是本模块：插件 :mod:`app.plugins.personal_agent` 与管理路由
:mod:`app.agent_admin` 都只调这里，所以「谁能动主人的日历」在整套代码里只有一处答案。

三条不可协商的边界：

* 日历只在主人点了 ``::POPOPX_ECO::`` 确认卡片之后才写，写的方式只有 Mac Node；
* 外发的时段一律是掩码时段，标题、邮箱、完整日程永不出门；
* 发送附件时路径收敛到该 Bot 自己的 ``files`` 目录，任意路径一律拒绝。
"""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import logging
import re
import secrets
import shutil
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

from .a2a import (
    A2A_PREFIX,
    ID_CHARS as A2A_ID_CHARS,
    Negotiator,
    free_from_busy,
    mask_slots,
    peek_negotiation_id,
    proposal_card,
    proposal_summary,
    wall_text,
)
from .agent_copy import render as render_copy
from .agent_preferences import PreferenceStore
from .agent_task_cards import (
    is_agent_receipt_text,
    parse_agent_receipt,
    task_approval_card,
    task_choice_card,
    task_progress_card,
    task_result_card,
    verify_agent_receipt,
)
from .bot_supervisor import BotPaths, parse_chat_ref
from .config import SECURE_FILE_MODE, Settings, load_settings
from .database import Database
from .deliverables import MANIFEST_NAME, manifest_metadata, purge_staged, stage_deliverables
from .eco_cards import (
    CALLBACK_ALT,
    CALLBACK_APPROVE,
    CALLBACK_DECLINE,
    is_uplink_text,
    parse_callback,
    status_card,
)
from .guest_portal import GuestPortal
from .ics import build_calendar, event_uid, ics_filename
from .im_bridge import ImBridge, ImBridgeError
from .i18n import normalize_locale, t as translate
from .mac_node_bridge import CACHE_SOURCE, MacNodeBridge, iso_utc
from .needle3_runtime import DEFAULT_DURATION_MINUTES, Extraction, NeedleRuntime, ToolCall
from .orchestrator import OrchestratorError, normalize_profile
from .output_guard import sanitize_payload, sanitize_tool_text, sanitize_untrusted_text
from .reasoner_bridge import ReasonerBridge
from .resource_policy import (
    DEFAULT_TTL_SECONDS as RESOURCE_TTL_SECONDS,
    PolicyError,
    ResourceGate,
    is_resource_receipt_text,
    path_allowed,
    resource_scope,
)
from .schedule_negotiator import (
    ACTIVE_STATUSES as SCHEDULE_ACTIVE_STATUSES,
    ScheduleError,
    ScheduleNegotiator,
    is_schedule_frame,
)

log = logging.getLogger("popopx.studio.agent")

PLUGIN_ID = "personal_agent"

GET_AVAILABILITY = "calendar.get_availability"
PROPOSE_CREATE = "calendar.propose_create"
PROPOSE_RESCHEDULE = "calendar.propose_reschedule"
PROPOSE_CANCEL = "calendar.propose_cancel"
SUMMARIZE_FILE = "workspace.summarize_file"
TOOL_NAMES = (GET_AVAILABILITY, PROPOSE_CREATE, PROPOSE_RESCHEDULE, PROPOSE_CANCEL, SUMMARIZE_FILE)
#: 工具意图 → 能力名。文件读取带具体路径，另行在 :meth:`AgentRuntime._summarize` 验权。
TOOL_CAPABILITIES = {
    GET_AVAILABILITY: "calendar.read",
    PROPOSE_CREATE: "calendar.propose",
    PROPOSE_RESCHEDULE: "calendar.propose",
    PROPOSE_CANCEL: "calendar.propose",
}

CARD_TTL_SECONDS = 1800.0
PEERS_FILE_NAME = "peers.json"
DEFAULT_MIN_CONFIDENCE = 0.55
DEFAULT_MAX_SLOTS = 4
DEFAULT_WINDOW_DAYS = 5
# 空闲段按这个步长切成候选：整天空闲时只给「段首」一个候选，工作时段过滤器会把它丢掉。
SLOT_STEP_MINUTES = 30
MAX_CANDIDATES = 120
_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")
MAX_SUMMARY_BYTES = 256 * 1024
#: 允许被摘要的文本类后缀（正向清单：二进制/压缩包不进摘要器）。
SUMMARY_SUFFIXES = frozenset({
    ".md", ".markdown", ".txt", ".csv", ".tsv", ".json", ".jsonl",
    ".yaml", ".yml", ".xml", ".html", ".htm", ".rst", ".log",
})
MAX_SUMMARY_ITEMS = 12
TITLE_MAX = 120
PEER_REF_MAX = 160

# 编排层的配置里只放行为开关：令牌、密钥、主机地址永远归 Settings，插件改不到。
DEFAULT_CONFIG: Dict[str, Any] = {
    "enabled": True,
    "owner_chat": "",
    "min_confidence": DEFAULT_MIN_CONFIDENCE,
    "max_slots": DEFAULT_MAX_SLOTS,
    "send_invite": True,
    "handle_a2a": True,
    "handle_schedule": True,
}

Sender = Callable[..., Awaitable[Any]]

#: 任务号前缀（``tk_<12 hex>``）：回执里靠它把任务卡片与日历提案（``pr_``）分开路由。
TASK_REF_PREFIX = "tk_"
#: 日程协商号前缀（``sn_<8 hex>``）：``::CB::ppxok_sn_…`` 走双签确认，不碰日历提案。
SCHEDULE_REF_PREFIX = "sn_"
#: 目标 Bot 目录下、每次任务专属的临时工作区；终态清理只碰这一个子目录。
TASK_SCRATCH_DIR = "task-scratch"


# ------------------------------------------------------------------- 数据结构
@dataclass
class ExecutionProfile:
    """每个 Agent 的执行画像（compute / privacy / permissions）。

    存于插件配置的 ``execution`` 键，**不进** :data:`DEFAULT_CONFIG` —— 它没有可继承的
    默认值，缺省就该是"最保守的默认画像"。字段收敛与上限（``max_runtime_seconds``
    0.5–300、隔离模式枚举、留存模式枚举）统一由
    :func:`app.orchestrator.normalize_profile` 负责，这里只做形状转换，避免两套夹取。
    """

    preferred_node: str = ""
    isolation: str = "process"
    max_runtime_seconds: float = 120.0
    retention_mode: str = "user_owned"
    memory_write_approval: bool = False
    allowed_paths: List[str] = field(default_factory=list)
    allowed_commands: List[str] = field(default_factory=list)
    allowed_domains: List[str] = field(default_factory=list)
    allowed_capabilities: List[str] = field(default_factory=list)
    denied_capabilities: List[str] = field(default_factory=list)
    browser: List[str] = field(default_factory=list)

    @property
    def files(self) -> List[str]:
        """旧字段别名：``files`` 与 ``allowed_paths`` 是同一份列表。"""
        return self.allowed_paths

    @property
    def network(self) -> List[str]:
        """旧字段别名：``network`` 与 ``allowed_domains`` 是同一份列表。"""
        return self.allowed_domains

    @classmethod
    def from_mapping(cls, raw: Optional[Mapping[str, Any]]) -> "ExecutionProfile":
        norm = normalize_profile(raw)
        compute = norm["compute"]
        privacy = norm["privacy"]
        permissions = norm["permissions"]
        return cls(
            preferred_node=str(compute["preferred_node"]),
            isolation=str(compute["isolation"]),
            max_runtime_seconds=float(compute["max_runtime_seconds"]),
            retention_mode=str(privacy["retention_mode"]),
            memory_write_approval=bool(privacy["memory_write_approval"]),
            allowed_paths=list(permissions["allowed_paths"]),
            allowed_commands=list(permissions["allowed_commands"]),
            allowed_domains=list(permissions["allowed_domains"]),
            allowed_capabilities=list(permissions["allowed_capabilities"]),
            denied_capabilities=list(permissions["denied_capabilities"]),
            browser=list(permissions["browser"]),
        )

    def as_mapping(self) -> Dict[str, Any]:
        return {
            "compute": {
                "preferred_node": self.preferred_node,
                "isolation": self.isolation,
                "max_runtime_seconds": self.max_runtime_seconds,
            },
            "privacy": {
                "retention_mode": self.retention_mode,
                "memory_write_approval": self.memory_write_approval,
            },
            "permissions": {
                "files": list(self.allowed_paths),
                "browser": list(self.browser),
                "network": list(self.allowed_domains),
                "allowed_paths": list(self.allowed_paths),
                "allowed_commands": list(self.allowed_commands),
                "allowed_domains": list(self.allowed_domains),
                "allowed_capabilities": list(self.allowed_capabilities),
                "denied_capabilities": list(self.denied_capabilities),
            },
        }


@dataclass
class SlotResult:
    """一次「查空档」的完整结论：时段、来源、是否可信、被规则挡掉了多少。"""

    slots: List[Dict[str, Any]] = field(default_factory=list)
    source: str = "none"
    ok: bool = False
    reason: str = ""
    busy: int = 0
    rejected: int = 0

    def as_dict(self) -> Dict[str, Any]:
        return {
            "slots": [dict(item) for item in self.slots],
            "source": self.source,
            "ok": self.ok,
            "reason": self.reason,
            "busy": self.busy,
            "rejected": self.rejected,
        }


@dataclass
class Peer:
    """一个已配对的对端：A2A 身份、HMAC 密钥、可选的会话引用。

    配对是**显式**的：没有这一行，任何 ``::POPOPX_A2A::`` 帧都只进审计而不进状态机，
    因为对端身份必须由传输层担保，不能由帧内容自证。
    """

    identity: str
    key: str = ""
    label: str = ""
    chat: str = ""

    @property
    def wire(self) -> str:
        """这条配对在 A2A 帧与账本里实际使用的身份（见 :func:`wire_identity`）。"""
        return wire_identity(self.identity)

    def as_dict(self, *, secret: bool = False) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "identity": self.identity,
            "wire_identity": self.wire,
            "label": self.label,
            "chat": self.chat,
            "derived": not self.key,
        }
        if secret:
            data["key"] = self.key
        return data


def build_sender(services: Any) -> Sender:
    """把 Studio 的发送面包成编排层唯一的出口（会话引用 → chat_type/chat_id）。"""

    async def send(
        bot_id: str,
        chat_ref: str,
        text: str = "",
        *,
        content: Optional[Dict[str, Any]] = None,
        file_path: str = "",
    ) -> Any:
        chat_type, chat_id = parse_chat_ref(chat_ref)
        if content is not None:
            return await services.send_content(
                bot_id, chat_type, chat_id, content, plugin_id=PLUGIN_ID, file_path=file_path
            )
        return await services.send_text(bot_id, chat_type, chat_id, text, plugin_id=PLUGIN_ID)

    return send


def _decision(kind: str, reply: str = "", *, status: str = "", **meta: Any) -> Dict[str, Any]:
    """插件返回值的唯一构造点（关键字与 ``PluginResult`` 一一对应）。"""
    return {
        "handled": True,
        "reply": reply,
        "reply_content": None,
        "forwards": [],
        "status": status or f"{PLUGIN_ID}:{kind}",
        "metadata": {"agent": kind, **meta},
    }


def _clean(value: Any, limit: int) -> str:
    return str(value or "").strip()[:limit]


def _size_label(size_bytes: Any) -> str:
    """卡片/聊天里的人类可读大小；精确字节数仍以清单文件为准。"""
    try:
        size = float(size_bytes)
    except (TypeError, ValueError):
        return "0 B"
    if size < 0:
        size = 0.0
    for unit in ("B", "KiB", "MiB", "GiB"):
        if size < 1024 or unit == "GiB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.0f} B"


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _number(value: Any, fallback: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return float(fallback)
    if number != number or number in (float("inf"), float("-inf")):
        return float(fallback)
    return number


def _minutes(value: Any, fallback: int) -> int:
    minutes = int(_number(value, fallback))
    return minutes if 5 <= minutes <= 720 else fallback


def _wanted_ts(value: Any, lo: float, hi: float, zone: str) -> float:
    """把抽取到的 ``HH:MM`` 还原成窗口内的一个锚点，用来给候选排序。

    抽取给的是主人说的墙上时间，所以按查询时区还原；窗口里凑不出这个点就返回 ``0.0``，
    调用方据此「不按时间靠拢」，而不是把候选拧到一个不可能的时刻上。
    """
    hit = _TIME_RE.match(str(value or "").strip())
    if not hit:
        return 0.0
    try:
        base = datetime.fromtimestamp(float(lo), ZoneInfo(zone))
    except Exception:  # noqa: BLE001 - 时区已过硬校验，这里只防手写调用传进来的脏值
        return 0.0
    hour, minute = int(hit.group(1)), int(hit.group(2))
    for offset in range(8):
        anchor = (base + timedelta(days=offset)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        stamp = anchor.timestamp()
        if lo <= stamp <= hi:
            return stamp
    return 0.0


def wire_identity(value: Any, *, limit: int = PEER_REF_MAX) -> str:
    """把任意对端标识收成 A2A 帧里能用的 opaque token。

    SMP 联系人地址带 ``@``，而 :data:`app.a2a.ID_CHARS` 只接本机 id 那套字符 —— 帧里的
    身份同时是账本主键与密钥派生的一部分，字符集不能在协议侧放宽。所以非法字符在编排层
    做一次确定性映射：合法的原样保留，其余换成 ``ppx-<sha256 前 24 位>``。真实地址仍然
    只留在本机 ``peers.json`` 里，映射后的 token 才是协商双方的共同标识。
    """
    text = str(value if value is not None else "").strip()
    if not text:
        return ""
    if len(text) <= limit and all(ch in A2A_ID_CHARS for ch in text):
        return text
    digest = hashlib.sha256(f"ppx-peer\0{text}".encode("utf-8")).hexdigest()
    return f"ppx-{digest[:24]}"


def _field(event: Any, key: str, default: str = "") -> str:
    """入站事件既可能是网关对象，也可能是字典（自检与第三方桥接），取值方式只写一遍。"""
    if isinstance(event, dict):
        return str(event.get(key, default) or default)
    return str(getattr(event, key, default) or default)


def slot_line(start: float, end: float, zone: str) -> str:
    """一个时段的墙上时间：同日只写一次日期，跨日才两段全写。"""
    left = wall_text(start, zone)
    right = wall_text(end, zone)
    if left[:10] == right[:10]:
        return f"{left}–{right[11:]}"
    return f"{left} – {right}"


def now_iso() -> str:
    """ peers.json 与错误记录里的人读时间戳，与节点桥共用同一种 ISO 格式。"""
    return iso_utc(time.time())


def json_safe(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, default=str)[:300]
    except (TypeError, ValueError):
        return str(value)[:300]


def task_scope(profile: Mapping[str, Any]) -> str:
    """审批卡上那句「权限范围」：只列画像里的取值，不发明任何新字段。

    产出是 ``isolation=… retention=… files=… browser=… network=…`` 这种机器可读的
    spec 串，本身不含自然语言，因此 21 种语言的审批卡可以共用它。
    """
    compute = dict(profile.get("compute") or {})
    privacy = dict(profile.get("privacy") or {})
    permissions = dict(profile.get("permissions") or {})
    parts = [
        f"isolation={_clean(compute.get('isolation'), 32) or 'process'}",
        f"retention={_clean(privacy.get('retention_mode'), 32) or 'user_owned'}",
    ]
    node = _clean(compute.get("preferred_node"), 64)
    if node:
        parts.append(f"node={node}")
    for key in ("files", "browser", "network"):
        values = [str(item)[:64] for item in list(permissions.get(key) or ())]
        parts.append(f"{key}={','.join(values) if values else '-'}")
    return " ".join(parts)[:240]


def task_result_summary(task: Mapping[str, Any], limit: int = 240) -> str:
    """结果卡上的一句话摘要：先看能力返回值，再退回编排器的 detail。"""
    result = task.get("result")
    if isinstance(result, Mapping):
        for key in ("summary", "detail", "message"):
            text = _clean(result.get(key), limit)
            if text:
                return text
    text = _clean(task.get("detail"), limit)
    return "" if text == _clean(task.get("status"), 32) else text


def _task_label(task: Mapping[str, Any]) -> str:
    return _clean(task.get("capability"), 64) or "-"


# --------------------------------------------------------------------- 运行时
class AgentRuntime:
    """一个进程只有一个 :class:`AgentRuntime`（挂在 ``StudioStack.agent`` 上）。

    构造本身不碰网络、不建目录、不加载权重：六个协作对象全部惰性构建，没有被用到的
    引擎在 ``--self-test`` 里永远不会被实例化。
    """

    def __init__(
        self,
        *,
        db: Optional[Database] = None,
        settings: Optional[Settings] = None,
        sender: Optional[Sender] = None,
        clock: Callable[[], float] = time.time,
        node_transport: Optional[Callable[..., Any]] = None,
        im_transport: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.db = db
        self.settings = settings if settings is not None else load_settings()
        self.sender = sender
        self.clock = clock
        self.node_transport = node_transport
        self.im_transport = im_transport
        self._im_bridge: Optional[ImBridge] = None
        self._external_workflow: Optional[Callable[..., Any]] = None
        self._needle: Optional[NeedleRuntime] = None
        self._preferences: Optional[PreferenceStore] = None
        self._reasoner: Optional[ReasonerBridge] = None
        self._node: Optional[MacNodeBridge] = None
        self._portal: Optional[GuestPortal] = None
        self._negotiator: Optional[Negotiator] = None
        self._peers: Dict[str, Dict[str, Peer]] = {}
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._task_orchestrator: Any = None
        #: 受控多步工具循环；未装配时回执走旧的资源/任务分支。
        self._tool_loop: Any = None
        #: 统一能力闸门。独立构造（自检/宿主）时为 ``None``，保持旧行为。
        self.dispatcher: Any = None
        #: 推过审批卡的任务 → 卡片 id。任务落定后就地改写同一张卡片，而不是再冒一个新气泡。
        self._task_cards: Dict[str, str] = {}
        #: 任务 id → 首次签名回执绑定的 Ed25519 公钥；同一任务换钥视为冒充。
        self._agent_receipt_keys: Dict[str, str] = {}
        #: 资源审批卡 → 卡片 id；决定后同样就地改写。
        self._resource_cards: Dict[str, str] = {}
        #: 任务 id → 已暂存成果（含清单与哈希）；只在清理回调与结果卡之间存活。
        self._deliverables: Dict[str, Dict[str, Any]] = {}
        self.resources = ResourceGate(audit=self._audit, clock=clock, ttl_seconds=RESOURCE_TTL_SECONDS)
        self._task_card_tasks: set[asyncio.Task] = set()
        self._counts = {
            "handled": 0,
            "a2a": 0,
            "cards": 0,
            "approvals": 0,
            "ics": 0,
            "errors": 0,
            "task_cards": 0,
            "task_approvals": 0,
            "task_declines": 0,
            "task_choices": 0,
            "im_inbound": 0,
            "im_outbound_queued": 0,
            "capability_denied": 0,
        }
        self.errors: List[Dict[str, Any]] = []

    # ------------------------------------------------------------ 协作对象
    @property
    def needle(self) -> NeedleRuntime:
        if self._needle is None:
            self._needle = NeedleRuntime(self.settings)
        return self._needle

    @property
    def preferences(self) -> PreferenceStore:
        if self._preferences is None:
            self._preferences = PreferenceStore(self.settings, clock=self.clock)
        return self._preferences

    @property
    def reasoner(self) -> ReasonerBridge:
        if self._reasoner is None:
            self._reasoner = ReasonerBridge(self.settings)
        return self._reasoner

    @property
    def node(self) -> MacNodeBridge:
        if self._node is None:
            self._node = MacNodeBridge(
                self.settings, transport=self.node_transport, db=self.db
            )
        return self._node

    @property
    def portal(self) -> GuestPortal:
        if self._portal is None:
            self._portal = GuestPortal(
                self.db,
                self.settings,
                availability=self._guest_availability,
                card_pusher=self._guest_card,
                clock=self.clock,
            )
        return self._portal

    @property
    def negotiator(self) -> Negotiator:
        if self._negotiator is None:
            self._negotiator = Negotiator(
                self.db,
                bridge=self.node,
                sender=self._send_peer_frame,
                clock=self.clock,
                key_provider=self.key_for_peer,
                identity=self.identity_for,
            )
        return self._negotiator

    @property
    def im_bridge(self) -> ImBridge:
        if self._im_bridge is None:
            self._im_bridge = ImBridge(
                db=self.db,
                settings=self.settings,
                sender=self._send,
                audit=self._audit,
                gate=self.resources,
                secret_of=self.resource_hmac_secret,
                owner_of=self.owner_chat,
                locale_of=self.locale_for,
                inbound=self._handle_im_inbound,
                clock=self.clock,
                transport=self.im_transport,
            )
        return self._im_bridge

    def bind_loop(self) -> asyncio.AbstractEventLoop:
        """记下事件循环，让同步回调（访客门户推卡片）能把消息投回同一条链路。"""
        try:
            self._loop = asyncio.get_running_loop()
        except RuntimeError:
            self._loop = None
        return self._loop

    def attach_task_orchestrator(self, orchestrator: Any) -> None:
        """接上本进程的编排器：任务审批回执（``::CB::ppxok_tk_…``）要靠它续跑。

        编排器反向注入三个旁路回调（画像 / 清理 / 状态监听），卡片发送走
        :meth:`push_task_card` —— 那条路径是同步的，绝不 await 编排器的状态机。
        """
        self._task_orchestrator = orchestrator

    def attach_external_workflow(self, workflow: Optional[Callable[..., Any]]) -> None:
        """外部 IM 的接话函数：``(bot_id, prepared) -> decision``，回填缺省工作流。

        ``prepared`` 里只有消毒后的正文与 ``<untrusted_external_im>`` 边界；接话函数
        必须只返回拟发送文本，真正的出站还要再过一次人工签名审批。
        """
        self._external_workflow = workflow

    async def start_im_bridge(self) -> Dict[str, Any]:
        return await self.im_bridge.start_pollers()

    def close(self) -> None:
        """卸载权重；由 ``StudioStack.stop()`` 调用。"""
        if self._im_bridge is not None:
            try:
                self._im_bridge.close()
            except Exception as exc:  # noqa: BLE001 - 关停路径上的异常只记录
                self._fail("im_bridge_close", exc)
        if self._needle is not None:
            try:
                self._needle.unload()
            except Exception as exc:  # noqa: BLE001 - 关停路径上的异常只记录
                self._fail("unload", exc)

    # ------------------------------------------------------------ 配置与身份
    def config_for(self, bot_id: str, config: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        """插件传下来的配置（已脱敏）优先，其次账本里该 Bot 的插件配置。"""
        merged = dict(DEFAULT_CONFIG)
        stored: Mapping[str, Any] = {}
        if self.db is not None:
            try:
                _enabled, stored = self.db.effective_plugin_config(PLUGIN_ID, bot_id) or (False, {})
            except Exception as exc:  # noqa: BLE001 - 配置读不到就退回默认，不能让消息卡死
                self._fail("plugin_config", exc)
        for source in (stored, config):
            for key, value in dict(source or {}).items():
                if key in DEFAULT_CONFIG and value is not None:
                    merged[key] = value
        merged["enabled"] = bool(merged["enabled"])
        merged["send_invite"] = bool(merged["send_invite"])
        merged["handle_a2a"] = bool(merged["handle_a2a"])
        merged["handle_schedule"] = bool(merged["handle_schedule"])
        merged["min_confidence"] = min(1.0, max(0.0, _number(merged["min_confidence"], DEFAULT_MIN_CONFIDENCE)))
        merged["max_slots"] = int(min(8, max(1, _number(merged["max_slots"], DEFAULT_MAX_SLOTS))))
        merged["owner_chat"] = self._owner_ref(merged["owner_chat"])
        return merged

    def _owner_ref(self, raw: Any) -> str:
        ref = _clean(raw, 32)
        if not ref:
            return ""
        try:
            chat_type, chat_id = parse_chat_ref(ref)
        except Exception:  # noqa: BLE001 - 坏引用等价于「没配主人会话」
            return ""
        return f"{'#' if chat_type == 'group' else '@'}{chat_id}"

    def owner_chat(self, bot_id: str, config: Optional[Mapping[str, Any]] = None) -> str:
        return str(self.config_for(bot_id, config)["owner_chat"])

    def execution_profile(
        self, bot_id: str, config: Optional[Mapping[str, Any]] = None
    ) -> Dict[str, Any]:
        """该 Bot 的执行画像（已收敛成固定形状，编排层直接可用）。

        ``execution`` 是插件配置里的自由键，不像 :data:`DEFAULT_CONFIG` 那样被
        :meth:`config_for` 继承，因此这里单独读一次账本；``config`` 参数只接受显式传入
        的画像，便于自检和宿主注入，不会去猜调用方意图。
        """
        raw: Optional[Mapping[str, Any]] = config
        if raw is None and self.db is not None and bot_id:
            try:
                _enabled, stored = self.db.effective_plugin_config(PLUGIN_ID, bot_id) or (False, {})
                execution = dict(stored or {}).get("execution")
                if isinstance(execution, Mapping):
                    raw = execution
            except Exception as exc:  # noqa: BLE001 - 画像读不到就退回最保守的默认画像
                self._fail("execution_profile", exc)
        return ExecutionProfile.from_mapping(raw).as_mapping()

    # --------------------------------------------------------- 资源白名单
    def resource_hmac_secret(self) -> bytes:
        """资源审批 HMAC 的本地主密钥；读不到就返回空串（验签必然失败）。"""
        try:
            return str(self.settings.ensure_a2a_secret()).encode("utf-8")
        except Exception as exc:  # noqa: BLE001 - 没有密钥就不放行
            self._fail("resource_secret", exc)
            return b""

    async def request_resource(
        self,
        bot_id: str,
        kind: str,
        value: Any,
        *,
        operation: str = "",
        source: str = "",
        task_id: str = "",
        profile: Optional[Mapping[str, Any]] = None,
        base_dir: Any = "",
    ) -> Dict[str, Any]:
        """三级白名单的运行时入口。

        白名单内直接放行；越界则登记一条待审批请求并推卡。若同一请求此前已被签名
        批准且尚未消费，这里消费掉那一张「单次通行证」后放行 —— 第二次再来就必须
        重新审批。
        """
        bot_id = _clean(bot_id, 64)
        paths = BotPaths.for_bot(self.settings, bot_id)
        base = str(base_dir or paths.root)
        implicit = [str(paths.files_dir)] if _clean(kind, 16).lower() == "file" else []
        profile_map = dict(profile) if isinstance(profile, Mapping) else self.execution_profile(bot_id)
        approved = self.resources.find_approved(
            bot_id, kind, value, operation=operation, base_dir=base
        )
        if approved:
            try:
                grant = self.resources.consume(str(approved.get("id")), bot_id=bot_id)
            except PolicyError:
                grant = None
            if grant is not None:
                self._audit("lifecycle", "resource_grant_consumed", bot_id=bot_id,
                            detail=f"{grant.get('kind')} {grant.get('operation')}",
                            data={"request_id": grant.get("id"), "kind": grant.get("kind")})
                return {"allowed": True, "status": "approved_once",
                        "request_id": str(grant.get("id")), "request": grant}
        try:
            outcome = self.resources.request(
                bot_id, profile_map, kind, value,
                operation=operation, source=source, task_id=task_id,
                base_dir=base, implicit_paths=implicit,
            )
        except PolicyError as exc:
            self._audit("lifecycle", "resource_denied", bot_id=bot_id, level="warn",
                        detail=exc.code, data={"kind": _clean(kind, 16), "source": source})
            return {"allowed": False, "status": "denied", "reason": exc.code, "request_id": ""}
        if outcome.get("status") == "awaiting_user":
            request = dict(outcome.get("request") or {})
            pushed = await self._push_resource_approval(bot_id, request)
            outcome["card_pushed"] = pushed
        return outcome

    def attach_tool_loop(self, engine: Any) -> None:
        """装配受控工具循环；回执路由与审批卡都复用现有 ``::POPOPX_AGENT_RCPT::`` 通道。"""
        self._tool_loop = engine

    async def push_tool_approval(self, bot_id: str, approval: Mapping[str, Any]) -> bool:
        """向主人会话推 ``popopx.agent.task.v1`` 审批卡；按钮只是旧客户端兜底。"""
        request_id = _clean(approval.get("request_id") or approval.get("id"), 64)
        if not request_id:
            return False
        row = self.preferences.load(bot_id)
        language = normalize_locale(self.locale_for(bot_id, row))
        tool = _clean(approval.get("tool"), 64)
        capability = _clean(approval.get("capability"), 96)
        target = _clean(approval.get("target"), 500) or "-"
        scope = f"tool={capability or tool} approval=single_use ttl={int(float(approval.get('ttl_seconds') or 1800))}s"
        title = render_copy("task_approval_title", {"task": tool or capability}, locale=language)
        body = (
            f"{render_copy('task_approval_body', {'capability': capability or tool, 'scope': scope}, locale=language)}\n"
            f"TOOL: {tool or '-'}\n"
            f"TARGET: {target}\n"
            f"DIGEST: {_clean(approval.get('digest'), 64) or '-'}\n"
            f"REQUEST: {request_id}"
        )
        fields = [
            {"k": "TOOL", "v": tool or "-"},
            {"k": "CAPABILITY", "v": capability or "-"},
            {"k": "TARGET", "v": target[:240], "mono": True},
            {"k": "ID", "v": request_id, "mono": True},
        ]
        synthetic = {
            "id": request_id,
            "status": "awaiting_user",
            "outcome": "pending",
            "retention_mode": "user_owned",
            "capability": capability or tool,
        }
        try:
            card, frame = task_approval_card(
                synthetic,
                title=_clean(title, 120),
                body=_clean(body, 2000),
                fields=fields,
                scope=scope,
                approve_label=translate("admin", language, "orch_approve"),
                reject_label=translate("admin", language, "orch_cancel"),
                ttl_seconds=float(approval.get("ttl_seconds") or 1800.0),
                visible_text=_clean(title, 120),
            )
        except Exception as exc:  # noqa: BLE001
            self._fail("tool_approval_card", exc, bot_id=bot_id)
            return False
        target_chat = self.owner_chat(bot_id)
        if not target_chat:
            self._audit("card", "tool_card_not_pushed", bot_id=bot_id, level="warn",
                        detail=f"未配置主人会话，工具请求 {request_id} 无处可发")
            return False
        if not await self._send(bot_id, target_chat, frame):
            return False
        self._counts["task_cards"] += 1
        self._audit("card", "tool_approval_pushed", bot_id=bot_id, chat_ref=target_chat,
                    detail=f"{request_id} {tool}",
                    data={"request_id": request_id, "tool": tool, "capability": capability})
        return True

    async def consume_resource(self, bot_id: str, request_id: str) -> Dict[str, Any]:
        """显式消费一张已批准通行证；executor 应在真正执行前调用。"""
        grant = self.resources.consume(request_id, bot_id=bot_id)
        self._audit("lifecycle", "resource_grant_consumed", bot_id=bot_id,
                    detail=f"{grant.get('kind')} {grant.get('operation')}",
                    data={"request_id": grant.get("id"), "kind": grant.get("kind")})
        return grant

    async def _push_resource_approval(self, bot_id: str, request: Mapping[str, Any]) -> bool:
        request_id = _clean(request.get("id"), 64)
        if not request_id:
            return False
        row = self.preferences.load(bot_id)
        language = normalize_locale(self.locale_for(bot_id, row))
        label = f"resource.{_clean(request.get('kind'), 16) or 'unknown'}"
        scope = resource_scope(request)
        allow = ", ".join(str(item) for item in list(request.get("allowlist") or ())) or "-"
        title = render_copy("task_approval_title", {"task": label}, locale=language)
        body = (
            f"{render_copy('task_approval_body', {'capability': label, 'scope': scope}, locale=language)}\n"
            f"TARGET: {_clean(request.get('value'), 500) or '-'}\n"
            f"ALLOWLIST: {_clean(allow, 500)}\n"
            f"SOURCE: {_clean(request.get('source'), 80) or '-'}\n"
            f"REQUEST: {request_id}"
        )
        fields = [
            {"k": "RESOURCE", "v": _clean(request.get("kind"), 32)},
            {"k": "OPERATION", "v": _clean(request.get("operation"), 32)},
            {"k": "TARGET", "v": _clean(request.get("value"), 240), "mono": True},
            {"k": "ALLOWLIST", "v": _clean(allow, 240)},
            {"k": "SOURCE", "v": _clean(request.get("source"), 80) or "-"},
            {"k": "ID", "v": request_id, "mono": True},
        ]
        synthetic = {
            "id": request_id,
            "status": "awaiting_user",
            "outcome": "pending",
            "retention_mode": "user_owned",
            "capability": label,
        }
        try:
            card, frame = task_approval_card(
                synthetic,
                title=_clean(title, 120),
                body=_clean(body, 2000),
                fields=fields,
                scope=scope,
                approve_label=translate("admin", language, "orch_approve"),
                reject_label=translate("admin", language, "orch_cancel"),
                ttl_seconds=float(request.get("ttl_seconds") or RESOURCE_TTL_SECONDS),
                visible_text=_clean(title, 120),
            )
        except Exception as exc:  # noqa: BLE001
            self._fail("resource_approval_card", exc, bot_id=bot_id)
            return False
        target = self.owner_chat(bot_id)
        if not target:
            self._audit("card", "resource_card_not_pushed", bot_id=bot_id, level="warn",
                        detail=f"未配置主人会话，资源请求 {request_id} 无处可发")
            return False
        if not await self._send(bot_id, target, frame):
            return False
        self._resource_cards[request_id] = _clean(card.get("id"), 64)
        self._counts["task_cards"] += 1
        self._audit("card", "resource_approval_pushed", bot_id=bot_id, chat_ref=target,
                    detail=f"{request_id} {label}",
                    data={"request_id": request_id, "kind": _clean(request.get("kind"), 16)})
        return True

    async def _update_resource_card(
        self, bot_id: str, request: Mapping[str, Any], approved: bool
    ) -> bool:
        request_id = _clean(request.get("id"), 64)
        card_id = self._resource_cards.pop(request_id, "")
        if not request_id or not card_id:
            return False
        row = self.preferences.load(bot_id)
        language = normalize_locale(self.locale_for(bot_id, row))
        label = f"resource.{_clean(request.get('kind'), 16) or 'unknown'}"
        outcome = "APPROVED" if approved else "DENIED"
        title = render_copy("task_result_title", {"outcome": outcome, "task": label}, locale=language)
        body = (
            f"{label}:{_clean(request.get('operation'), 32)}\n"
            f"TARGET: {_clean(request.get('value'), 500) or '-'}\n"
            f"METHOD: {_clean(request.get('method'), 16) or '-'}\n"
            f"REQUEST: {request_id}"
        )
        synthetic = {
            "id": request_id,
            "status": "completed" if approved else "cancelled",
            "outcome": "succeeded" if approved else "failed",
            "retention_mode": "user_owned",
            "capability": label,
        }
        try:
            _card, frame = task_result_card(
                synthetic,
                title=_clean(title, 120),
                body=_clean(body, 2000),
                summary=f"{label} {outcome.lower()}",
                fields=[{"k": "ID", "v": request_id, "mono": True}],
                card_id=card_id,
                update=True,
            )
        except Exception as exc:  # noqa: BLE001
            self._fail("resource_result_card", exc, bot_id=bot_id)
            return False
        target = self.owner_chat(bot_id)
        if not target or not await self._send(bot_id, target, frame):
            return False
        self._counts["task_cards"] += 1
        self._audit("card", "resource_result_pushed", bot_id=bot_id, chat_ref=target,
                    detail=f"{request_id} {outcome}",
                    data={"request_id": request_id, "approved": approved})
        return True

    async def _resolve_resource_receipt(
        self, bot_id: str, request_id: str, text: str, *, chat_ref: str = "", hmac_receipt: bool = False
    ) -> str:
        record = self.resources.get(request_id)
        if record is None:
            self._audit("card", "resource_receipt_unknown", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"资源回执指向未知请求 {request_id}")
            return ""
        owner = self.owner_chat(bot_id)
        if owner and chat_ref and chat_ref != owner:
            self._audit("card", "resource_receipt_wrong_chat", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"{request_id} != {owner}")
            return ""
        secret = self.resource_hmac_secret() if hmac_receipt else b""
        try:
            resolved = self.resources.verify_and_resolve(
                request_id, text, bot_id=bot_id, secret=secret
            )
        except PolicyError as exc:
            self._audit("card", "resource_receipt_rejected", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"{request_id} {exc.code}")
            return ""
        approved = str(resolved.get("status")) == "approved"
        self._counts["task_approvals" if approved else "task_declines"] += 1
        self._audit("lifecycle", "resource_approved" if approved else "resource_denied",
                    bot_id=bot_id, chat_ref=chat_ref,
                    detail=f"{request_id} {resolved.get('kind')}",
                    data={"request_id": request_id, "method": resolved.get("method"),
                          "signer": str(resolved.get("signer") or "")[:12]})
        bridge = self._im_bridge
        if bridge is not None and bridge.owns(request_id):
            try:
                await bridge.after_resolution(bot_id, resolved)
            except Exception as exc:  # noqa: BLE001 - 外发失败不能吞掉审批事实
                self._fail("im_delivery", exc, bot_id=bot_id)
        await self._update_resource_card(bot_id, resolved, approved)
        return ""

    async def handle_external_message(
        self,
        bot_id: str,
        platform: str,
        session: str,
        text: str,
        *,
        sender: str = "",
        message_id: str = "",
    ) -> Dict[str, Any]:
        """外部 IM 入站：消毒 + 边界 → 工作流 → 拟回复登记审批；从不直接发送。"""
        bridge = self.im_bridge
        try:
            prepared = bridge.prepare_inbound(
                platform, session, text, sender=sender, message_id=message_id
            )
        except ImBridgeError as exc:
            self._audit("orchestrator", "im_inbound_rejected", bot_id=bot_id, level="warn",
                        detail=exc.code)
            return {"status": "rejected", "reason": exc.code}
        bridge_cfg = bridge.config(bot_id, prepared["platform"])
        if not bridge_cfg.enabled:
            return {"status": "bridge_disabled"}
        agent_cfg = self.config_for(bot_id)
        if not agent_cfg["enabled"]:
            return {"status": "agent_disabled"}
        responder = self._external_workflow or self._default_external_workflow
        self._counts["im_inbound"] += 1
        self._audit(
            "orchestrator",
            "im_inbound",
            bot_id=bot_id,
            detail=f"{prepared['platform']} chars={len(prepared['text'])}",
            data={
                "platform": prepared["platform"],
                "session_sha256": hashlib.sha256(prepared["session"].encode("utf-8")).hexdigest()[:16],
                "message_id": prepared["message_id"],
            },
        )
        try:
            decision = responder(bot_id, prepared)
            if inspect.isawaitable(decision):
                decision = await decision
        except Exception as exc:  # noqa: BLE001 - 外部接话失败只记账
            self._fail("im_workflow", exc, bot_id=bot_id)
            return {"status": "workflow_failed"}
        if isinstance(decision, Mapping):
            reply = str(decision.get("reply") or decision.get("text") or "")
        elif decision is None:
            reply = ""
        else:
            reply = str(decision)
        if not reply.strip():
            return {"status": "ignored"}
        result = await bridge.request_send(
            bot_id,
            prepared["platform"],
            prepared["session"],
            reply,
            reply_to=prepared["message_id"],
            source=f"inbound:{prepared['source']}",
        )
        if result.get("queued"):
            self._counts["im_outbound_queued"] += 1
        return result

    async def _handle_im_inbound(self, bot_id: str, message: Mapping[str, Any]) -> Dict[str, Any]:
        return await self.handle_external_message(
            bot_id,
            str(message.get("platform") or ""),
            str(message.get("session") or ""),
            str(message.get("text") or ""),
            sender=str(message.get("sender") or ""),
            message_id=str(message.get("message_id") or ""),
        )

    async def _default_external_workflow(
        self, bot_id: str, prepared: Mapping[str, Any]
    ) -> Dict[str, Any]:
        """缺省接话：Needle 只读可用时段；创建/改期/取消只建提案，不碰日历。"""
        cfg = self.config_for(bot_id)
        prefs = self.preferences.load(bot_id)
        locale = self.locale_for(bot_id, prefs)
        zone = self.zone_for(bot_id, prefs)
        extraction = self.needle.extract(
            str(prepared.get("prompt") or ""),
            locale=locale,
            hints={"timezone": zone, "now": float(self.clock())},
        )
        self._audit_needle(bot_id, str(prepared.get("source") or ""), extraction)
        call = self._pick(extraction, cfg["min_confidence"])
        if call is None:
            return {"status": "ignored", "reply": ""}
        owner = self.owner_chat(bot_id)
        actor = {
            "bot_id": bot_id,
            "chat_ref": owner or str(prepared.get("session") or ""),
            "chat_type": "direct",
            "peer": str(prepared.get("sender") or prepared.get("session") or ""),
            "locale": locale,
            "zone": zone,
            "prefs": prefs,
            "config": cfg,
        }
        if call.name == GET_AVAILABILITY:
            return await self._answer_availability(call, actor)
        if call.name == SUMMARIZE_FILE:
            return {"status": "ignored", "reply": ""}
        if not owner:
            return {"status": "no_owner", "reply": ""}
        if call.name == PROPOSE_CREATE:
            return await self._propose_create(call, actor)
        if call.name == PROPOSE_RESCHEDULE:
            return await self._propose_change(call, actor, "reschedule")
        if call.name == PROPOSE_CANCEL:
            return await self._propose_change(call, actor, "cancel")
        return {"status": "ignored", "reply": ""}

    async def handle_resource_receipt(self, bot_id: str, text: str, *, chat_ref: str = "") -> str:
        from .resource_policy import parse_resource_receipt

        parsed = parse_resource_receipt(text)
        if parsed is None:
            self._audit("card", "resource_receipt_invalid", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail="HMAC 回执形状不合法")
            return ""
        request_id = parsed["request"]
        if self.resources.get(request_id) is None and self._tool_loop is not None \
                and self._tool_loop.has_request(request_id):
            owner = self.owner_chat(bot_id)
            if owner and chat_ref and chat_ref != owner:
                self._audit("card", "tool_receipt_wrong_chat", bot_id=bot_id, level="warn",
                            chat_ref=chat_ref, detail=f"{request_id} != {owner}")
                return ""
            result = await self._tool_loop.resume(bot_id, request_id, text, chat_ref=chat_ref)
            self._audit(
                "lifecycle", "tool_hmac_applied" if result.get("ok")
                else "tool_hmac_rejected",
                bot_id=bot_id, chat_ref=chat_ref,
                level="info" if result.get("ok") else "warn",
                detail=f"{request_id} {result.get('error') or result.get('decision') or ''}"[:200],
                data={"request_id": request_id, "run_id": result.get("run_id", ""),
                      "status": result.get("status", "")},
            )
            return ""
        return await self._resolve_resource_receipt(
            bot_id, request_id, text, chat_ref=chat_ref, hmac_receipt=True
        )

    async def handle_resource_callback(
        self, bot_id: str, kind: str, ref: str, *, chat_ref: str = ""
    ) -> str:
        """旧式 ``::CB::ppxok_rq_…`` 没有签名，永远不能放行资源或工具请求。"""
        if self.resources.get(ref) is None:
            if self._tool_loop is not None and self._tool_loop.has_request(ref):
                self._audit("card", "tool_callback_unsigned", bot_id=bot_id, level="warn",
                            chat_ref=chat_ref, detail=f"{ref} {kind}")
            return ""
        self._audit("card", "resource_callback_unsigned", bot_id=bot_id, level="warn",
                    chat_ref=chat_ref, detail=f"{ref} {kind}")
        return ""

    def bot(self, bot_id: str) -> Dict[str, Any]:
        if self.db is None or not bot_id:
            return {}
        try:
            return dict(self.db.get_bot(bot_id) or {})
        except Exception as exc:  # noqa: BLE001
            self._fail("get_bot", exc)
            return {}

    def locale_for(self, bot_id: str, prefs: Optional[Mapping[str, Any]] = None) -> str:
        row = prefs if prefs is not None else self.preferences.load(bot_id)
        return normalize_locale(str(row.get("locale") or "") or self.settings.default_locale)

    def zone_for(self, bot_id: str, prefs: Optional[Mapping[str, Any]] = None) -> str:
        row = prefs if prefs is not None else self.preferences.load(bot_id)
        zone = _clean(row.get("timezone"), 64)
        if zone and self._zone_ok(zone):
            return zone
        return "UTC"

    @staticmethod
    def _zone_ok(zone: str) -> bool:
        try:
            ZoneInfo(zone)
        except Exception:  # noqa: BLE001 - 含 ZoneInfoNotFoundError 与 tzdata 缺失
            return False
        return True

    # ------------------------------------------------------------ 对端配对
    def peers_path(self, bot_id: str) -> Path:
        return Path(self.settings.agent_dir(bot_id)) / PEERS_FILE_NAME

    def load_peers(self, bot_id: str, *, refresh: bool = False) -> Dict[str, Peer]:
        owner = _clean(bot_id, 64)
        if owner in self._peers and not refresh:
            return self._peers[owner]
        table: Dict[str, Peer] = {}
        try:
            raw = json.loads(self.peers_path(owner).read_text(encoding="utf-8"))
        except FileNotFoundError:
            raw = {}
        except (OSError, ValueError) as exc:
            self._fail("peers_read", exc)
            raw = {}
        entries = raw.get("peers") if isinstance(raw, Mapping) else None
        for item in list(entries or []):
            if not isinstance(item, Mapping):
                continue
            identity = _clean(item.get("identity"), PEER_REF_MAX)
            if not identity:
                continue
            table[identity] = Peer(
                identity=identity,
                key=_clean(item.get("key"), 128),
                label=_clean(item.get("label"), 80),
                chat=self._owner_ref(item.get("chat")),
            )
        self._peers[owner] = table
        return table

    def save_peers(self, bot_id: str, peers: Mapping[str, Peer]) -> None:
        owner = _clean(bot_id, 64)
        table = {str(key): value for key, value in peers.items()}
        self._peers[owner] = table
        payload = {
            "version": 1,
            "bot_id": owner,
            "updated_at": now_iso(),
            "peers": [peer.as_dict(secret=True) for peer in sorted(table.values(), key=lambda row: row.identity)],
        }
        path = self.peers_path(owner)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{secrets.token_hex(4)}.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.chmod(SECURE_FILE_MODE)
        tmp.replace(path)

    def pair_peer(
        self,
        bot_id: str,
        identity: str,
        *,
        key: str = "",
        label: str = "",
        chat: str = "",
    ) -> Peer:
        clean_id = _clean(identity, PEER_REF_MAX)
        if not clean_id:
            raise ValueError("对端身份不能为空")
        clean_chat = self._owner_ref(chat)
        if chat and not clean_chat:
            raise ValueError(f"会话引用非法：{chat!r}")
        peers = self.load_peers(bot_id, refresh=True)
        peer = peers.get(clean_id) or Peer(identity=clean_id)
        peer.key = _clean(key, 128) or peer.key
        peer.label = _clean(label, 80) or peer.label
        peer.chat = clean_chat or peer.chat
        peers[clean_id] = peer
        self.save_peers(bot_id, peers)
        return peer

    def unpair_peer(self, bot_id: str, identity: str) -> bool:
        peers = self.load_peers(bot_id, refresh=True)
        hit = self.peer(bot_id, identity)
        if hit is None or hit.identity not in peers:
            return False
        del peers[hit.identity]
        self.save_peers(bot_id, peers)
        return True

    def peer(self, bot_id: str, identity_or_chat: str) -> Optional[Peer]:
        wanted = _clean(identity_or_chat, PEER_REF_MAX)
        if not wanted:
            return None
        peers = self.load_peers(bot_id)
        hit = peers.get(wanted)
        if hit is not None:
            return hit
        token = wire_identity(wanted)
        hit = next((item for item in peers.values() if wire_identity(item.identity) == token), None)
        if hit is not None:
            return hit
        return next((item for item in peers.values() if item.chat and item.chat == wanted), None)

    def peer_for_chat(self, bot_id: str, chat_ref: str) -> Optional[Peer]:
        return self.peer(bot_id, chat_ref)

    def identity_for_peer(self, bot_id: str, chat_ref: str) -> str:
        """入站帧的合法身份来源：只认配对表；没配对就返回空串，帧被拒。"""
        hit = self.peer_for_chat(bot_id, chat_ref)
        return hit.wire if hit else ""

    def peer_chat_for_identity(self, bot_id: str, identity: str) -> str:
        """外发帧的目的地：配对表里的 chat 优先，其次把身份本身当作会话引用。"""
        hit = self.peer(bot_id, identity)
        if hit is not None and hit.chat:
            return hit.chat
        wanted = _clean(identity, PEER_REF_MAX)
        return wanted if wanted[:1] in ("@", "#") and self._owner_ref(wanted) else ""

    def identity_for(self, bot_id: str) -> str:
        """本方在帧里的身份：自己的 SMP 联系人地址，退化为 bot_id。"""
        return _clean(self.bot(bot_id).get("contact_address"), 160) or _clean(bot_id, 160)

    def key_for_peer(self, peer_identity: str) -> bytes:
        """显式配对的密钥优先；没配密钥的双方各自从 A2A 主密钥派生，永不现场随机。

        派生用的是 :func:`wire_identity` 之后的身份，因此同一次配对在本机永远得到同一把
        钥匙。跨实例协商要真正验得上，得在配对时把会话密钥交换过去（``pair_peer(key=…)``）：
        ``STUDIO_A2A_SECRET`` 是每台安装各自生成的，两边不可能凭空算出同一个值。
        """
        wanted = _clean(peer_identity, PEER_REF_MAX)
        if not wanted:
            raise ValueError("缺少对端身份，无法取协商密钥")
        token = wire_identity(wanted)
        for table in self._peers.values():
            for peer in table.values():
                if peer.key and peer.wire == token:
                    return peer.key.encode("utf-8")
        seed = f"ppx-a2a\0{self.settings.ensure_a2a_secret()}\0{token}".encode("utf-8")
        return hashlib.sha256(seed).digest()

    def peer_label(self, bot_id: str, identity: str) -> str:
        hit = self.peer(bot_id, identity)
        if hit is not None and hit.label:
            return hit.label
        return _clean(identity, 40) or "POPOPX"

    # ---------------------------------------------------------------- 发送
    async def _send(
        self,
        bot_id: str,
        chat_ref: str,
        text: str = "",
        *,
        content: Optional[Dict[str, Any]] = None,
        file_path: str = "",
    ) -> bool:
        if self.sender is None or not chat_ref or (not text and content is None):
            return False
        if self.dispatcher is not None:
            decision = self.dispatcher.authorize("message.reply", bot_id=bot_id)
            if not decision.allowed:
                self._counts["capability_denied"] += 1
                self._audit(
                    "orchestrator", "capability_denied", bot_id=bot_id, level="warn",
                    detail="message.reply",
                    data={"capability": "message.reply", "reason": decision.reason, "tool": "send"},
                )
                return False
        try:
            await self.sender(bot_id, chat_ref, text, content=content, file_path=file_path)
            return True
        except Exception as exc:  # noqa: BLE001 - 一条消息发不出去不该让整条链路失败
            self._fail("send", exc, bot_id=bot_id)
            return False

    async def send_tool_text(self, bot_id: str, chat_ref: str, text: str) -> bool:
        """工具循环 ``send_message`` 的执行出口；审批已在循环层完成。"""
        return await self._send(bot_id, chat_ref, text)

    async def _send_peer_frame(self, bot_id: str, peer_identity: str, text: str) -> Dict[str, Any]:
        """:class:`app.a2a.Negotiator` 的 sender 出口：身份 → 会话引用。"""
        chat = self.peer_chat_for_identity(bot_id, peer_identity)
        if not chat:
            raise LookupError(f"对端 {peer_identity!r} 没有可用的会话引用")
        if not await self._send(bot_id, chat, text):
            raise RuntimeError("A2A 帧发送失败")
        self._counts["a2a"] += 1
        return {"bot_id": bot_id, "chat_ref": chat, "delivered": True}

    # ------------------------------------------------------------- 空档计算
    def _window(
        self,
        args: Mapping[str, Any],
        *,
        zone: str,
        prefs: Mapping[str, Any],
        now: float,
    ) -> Tuple[float, float]:
        day = _clean(args.get("date"), 10)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            anchor = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=ZoneInfo(zone))
            return anchor.timestamp(), anchor.timestamp() + 86400.0
        negotiation = dict(prefs.get("negotiation") or {})
        fallback = int(min(30, max(1, _number(negotiation.get("window_days"), DEFAULT_WINDOW_DAYS))))
        window_days = int(min(30, max(1, _number(args.get("window_days"), fallback))))
        return now, now + window_days * 86400.0

    async def free_slots(
        self,
        bot_id: str,
        args: Optional[Mapping[str, Any]] = None,
        *,
        prefs: Optional[Mapping[str, Any]] = None,
        timezone: str = "",
    ) -> SlotResult:
        """掩码忙表 → 空闲段 → 会议时长裁剪 → 主人偏好过滤 → 关键词排序 → 当日配额。"""
        args = dict(args or {})
        row = dict(prefs) if prefs is not None else dict(self.preferences.load(bot_id))
        zone = _clean(timezone or args.get("timezone"), 64) or self.zone_for(bot_id, row)
        if not self._zone_ok(zone):
            zone = self.zone_for(bot_id, row)
        duration = _minutes(args.get("duration_minutes"), DEFAULT_DURATION_MINUTES)
        now = float(self.clock())
        lo, hi = self._window(args, zone=zone, prefs=row, now=now)
        day = _clean(args.get("date"), 10)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            day = datetime.fromtimestamp(lo, ZoneInfo(zone)).date().isoformat()
        busy = await self.node.availability(day, timezone=zone, window=(lo, hi), bot_id=bot_id)
        truth = self.node.status()
        reason = _clean(truth.get("last_reason"), 60)
        # last_reason 清空才代表「这一刻从 Mac Node 现读」；有原因还带着数据，那是回退缓存。
        source = "mac_node" if not reason else (CACHE_SOURCE if busy else "none")
        if reason and not busy:
            return SlotResult([], source, False, reason, busy=0)
        candidates: List[Dict[str, Any]] = []
        step = SLOT_STEP_MINUTES * 60.0
        for gap in free_from_busy(busy, window=(lo, hi), timezone=zone, min_minutes=duration):
            gap_lo = float(gap["start"])
            last = float(gap["end"]) - duration * 60.0
            starts = [gap_lo] if gap_lo <= last else []
            grid = gap_lo + (-gap_lo) % step
            if grid <= gap_lo:
                grid += step
            while grid <= last:
                starts.append(grid)
                grid += step
            for start in starts:
                if len(candidates) >= MAX_CANDIDATES:
                    break
                candidates.append({
                    "start": float(start),
                    "end": float(start) + duration * 60.0,
                    "tz": zone,
                    "free": True,
                })
        # 抽取里带了明确钟点时，以它为锚点：偏好关键词仍是第一排序（rank 是稳定排序），
        # 关键词同分或无关键词时才体现「离主人说的时间最近」。
        wanted = _wanted_ts(args.get("time"), lo, hi, zone)
        if wanted:
            candidates.sort(key=lambda item: abs(float(item["start"]) - wanted))
        applied = self.preferences.apply(row, candidates, now=now, include_rejected=True)
        kept = [item for item in applied if not item.get("rejected")]
        ranked = self.preferences.rank(row, kept)
        within = self.preferences.daily_quota(row, ranked)
        slots = [
            {
                "start": float(item["start"]),
                "end": float(item["end"]),
                "tz": str(item.get("tz") or zone),
                "free": True,
            }
            for item in within
            if item.get("start") and item.get("end")
        ]
        return SlotResult(
            slots,
            source,
            bool(slots),
            "" if slots else (reason or "no_slots"),
            busy=len(list(busy or [])),
            rejected=len(applied) - len(kept),
        )

    def masked_slots(
        self,
        result: SlotResult,
        *,
        timezone: str,
        limit: int = DEFAULT_MAX_SLOTS,
    ) -> List[Dict[str, Any]]:
        """给对端的东西永远先过一遍掩码投影。"""
        return mask_slots(result.slots[: max(0, int(limit))], timezone=timezone)

    # ------------------------------------------------------------- 话术出口
    async def compose(self, kind: str, facts: Mapping[str, Any], locale: str) -> str:
        """大模型只负责措辞；未启用或失败时退回本地模板，永远有话说。

        :class:`ReasonerBridge` 自己已经把「开关关闭 / URL 非法 / 传输失败 / 响应没有正文」
        全部降级成模板，所以这里只需要再核对一次来源：模板也拿不到就留空串，
        让调用方看见「这句话确实没生成」，而不是编排层再编一句。
        """
        clean = dict(facts or {})
        result = await self.reasoner.outcome(kind, clean, locale=locale)
        text = _clean(result.text, 4000)
        if text:
            return text
        return _clean(render_copy(kind, clean, locale=self.reasoner.resolve_locale(locale)), 4000)

    # --------------------------------------------------------------- 主流程
    async def handle_message(
        self,
        bot_id: str,
        message: Any,
        config: Optional[Mapping[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        """替身机器人对一条入站消息的全部判断；``None`` 表示「不归我管」。"""
        cfg = self.config_for(bot_id, config)
        text = _field(message, "text").strip()
        chat_ref = self._owner_ref(_field(message, "chat_ref") or _field(message, "chat_id"))
        if not cfg["enabled"] or not text.strip() or not chat_ref:
            return None
        self.bind_loop()

        # 新客户端对 agent 卡片点头/选项时发的是 ::POPOPX_AGENT_RCPT::v1:: 签名回执，
        # 不是 ::CB::。它必须先于普通消息处理，否则机器人会把回执当成人话再答一遍。
        if is_agent_receipt_text(text):
            reply = await self.handle_agent_receipt(bot_id, text, chat_ref=chat_ref)
            self._counts["handled"] += 1
            return _decision("agent_receipt", reply)

        # HMAC 资源审批回执是新帧类型，必须在普通消息/旧回执之前分流。
        if is_resource_receipt_text(text):
            reply = await self.handle_resource_receipt(bot_id, text, chat_ref=chat_ref)
            self._counts["handled"] += 1
            return _decision("resource_receipt", reply)

        # 机器回执（::CB:: / ::REF:: / ::SSO_SCAN::）只有编排层认得。放任它流到别的插件，
        # 机器人的话就会被当成主人说的话再回答一遍。
        if is_uplink_text(text):
            reply = await self.handle_callback(bot_id, text, chat_ref=chat_ref)
            self._counts["handled"] += 1
            return _decision("callback", reply)

        # 日程协商帧同样是机器对机器：未配对、签名不过、重放都在编排层拦下，
        # 绝不流到 Needle 被当成主人说的话。
        if is_schedule_frame(text):
            if not cfg["handle_schedule"]:
                return None
            out = await self.handle_schedule(bot_id, text, chat_ref=chat_ref, config=cfg)
            self._counts["handled"] += 1
            return _decision(
                "schedule",
                out.get("reply", ""),
                negotiation_id=out.get("negotiation_id", ""),
                reason=out.get("reason", ""),
                status=out.get("status", ""),
            )

        if text.strip().startswith(A2A_PREFIX):
            if not cfg["handle_a2a"]:
                return None
            out = await self.handle_a2a(bot_id, text, chat_ref=chat_ref, config=cfg)
            self._counts["handled"] += 1
            return _decision(
                "a2a",
                out.get("reply", ""),
                negotiation_id=out.get("negotiation_id", ""),
                reason=out.get("reason", ""),
            )

        prefs = self.preferences.load(bot_id)
        locale = self.locale_for(bot_id, prefs)
        zone = self.zone_for(bot_id, prefs)
        extraction = self.needle.extract(
            text, locale=locale, hints={"timezone": zone, "now": float(self.clock())}
        )
        self._audit_needle(bot_id, chat_ref, extraction)
        call = self._pick(extraction, cfg["min_confidence"])
        if call is None:
            return None
        # 抽取层只负责「听懂了要做什么」；能不能做由统一闸门按画像判定。
        # 拒绝发生在任何日历/文件/外发动作之前，回复留空表示不打扰对方。
        denial = self._authorize_tool(bot_id, TOOL_CAPABILITIES.get(call.name, ""), call.name)
        if denial is not None:
            return denial
        actor = {
            "bot_id": bot_id,
            "chat_ref": chat_ref,
            "chat_type": _clean(_field(message, "chat_type", "direct"), 16) or "direct",
            "peer": _clean(_field(message, "sender_name") or _field(message, "sender"), 80) or chat_ref,
            "locale": locale,
            "zone": zone,
            "prefs": prefs,
            "config": cfg,
        }
        self._counts["handled"] += 1
        try:
            if call.name == GET_AVAILABILITY:
                return await self._answer_availability(call, actor)
            if call.name == PROPOSE_CREATE:
                return await self._propose_create(call, actor)
            if call.name == PROPOSE_RESCHEDULE:
                return await self._propose_change(call, actor, "reschedule")
            if call.name == PROPOSE_CANCEL:
                return await self._propose_change(call, actor, "cancel")
            if call.name == SUMMARIZE_FILE:
                return await self._summarize(call, actor)
        except Exception as exc:  # noqa: BLE001 - 编排失败就把这条消息交回普通链路
            self._fail("handle", exc, bot_id=bot_id)
        return None

    @staticmethod
    def _pick(extraction: Extraction, min_confidence: float) -> Optional[ToolCall]:
        """只接受本机已知工具、且置信度过线的抽取结果。"""
        for call in extraction.calls:
            if call.name in TOOL_NAMES and float(call.confidence) >= min_confidence:
                return call
        return None

    def _capability_denied(self, bot_id: str, capability: str, reason: str, *, tool: str = "",
                           detail: str = "") -> Dict[str, Any]:
        """统一拒绝出口：计数 + 审计 + 空回复决策（handled 以阻断后续插件代答）。"""
        self._counts["capability_denied"] += 1
        self._audit(
            "orchestrator",
            "capability_denied",
            bot_id=bot_id,
            level="warn",
            detail=capability or "unknown",
            data={"capability": capability, "reason": reason, "tool": tool, "detail": detail[:120]},
        )
        return _decision(
            "capability_denied", "", reason=reason or "denied",
            capability=capability, tool=tool,
        )

    def _authorize_tool(self, bot_id: str, capability: str, tool: str) -> Optional[Dict[str, Any]]:
        if self.dispatcher is None or not capability:
            return None
        decision = self.dispatcher.authorize(capability, bot_id=bot_id)
        if decision.allowed:
            return None
        return self._capability_denied(bot_id, capability, decision.reason, tool=tool)

    def _audit_needle(self, bot_id: str, chat_ref: str, extraction: Extraction) -> None:
        if self.db is None or not extraction.calls:
            return
        call = extraction.calls[0]
        self._audit(
            "needle",
            "extract",
            bot_id=bot_id,
            chat_ref=chat_ref,
            level="info" if not extraction.degraded else "warn",
            detail=f"{call.name} conf={float(call.confidence):.2f}",
            data={
                "engine": extraction.engine,
                "intent": extraction.intent,
                "calls": len(extraction.calls),
                "error": _clean(extraction.error, 200),
            },
            latency_ms=float(extraction.latency_ms or 0.0),
        )

    # -------------------------------------------------------- 各工具的处理
    async def _answer_availability(self, call: ToolCall, actor: Dict[str, Any]) -> Dict[str, Any]:
        cfg = actor["config"]
        result = await self.free_slots(actor["bot_id"], call.arguments, prefs=actor["prefs"])
        slots = result.slots[: cfg["max_slots"]]
        lines = [slot_line(float(item["start"]), float(item["end"]), str(item.get("tz") or actor["zone"])) for item in slots]
        facts = {
            "sender": actor["peer"],
            "duration": _minutes(call.arguments.get("duration_minutes"), DEFAULT_DURATION_MINUTES),
            "options": "\n".join(lines),
            "timezone": actor["zone"],
            "window": f"{int(_number(call.arguments.get('window_days'), DEFAULT_WINDOW_DAYS))}d",
        }
        reply = await self.compose("availability_answer" if slots else "availability_none", facts, actor["locale"])
        if result.source != "mac_node":
            self._audit(
                "calendar",
                "availability_degraded",
                bot_id=actor["bot_id"],
                level="warn",
                chat_ref=actor["chat_ref"],
                detail=f"来源 {result.source}，原因 {result.reason or '-'}",
                data={"busy": result.busy, "rejected": result.rejected},
            )
        return _decision("availability", reply, engine=call.engine, source=result.source, slots=len(slots))

    async def _propose_create(self, call: ToolCall, actor: Dict[str, Any]) -> Dict[str, Any]:
        args = dict(call.arguments)
        zone = _clean(args.get("timezone"), 64) or actor["zone"]
        duration = _minutes(args.get("duration_minutes"), DEFAULT_DURATION_MINUTES)
        title = _clean(args.get("title"), TITLE_MAX) or translate("admin", actor["locale"], "agent_card_title")
        result = await self.free_slots(
            actor["bot_id"], {**args, "timezone": zone, "duration_minutes": duration}, prefs=actor["prefs"]
        )
        if not result.slots:
            reply = await self.compose(
                "availability_none",
                {"sender": actor["peer"], "window": f"{int(_number(args.get('window_days'), DEFAULT_WINDOW_DAYS))}d"},
                actor["locale"],
            )
            return _decision("create_none", reply, source=result.source, reason=result.reason)
        start, end = _span(result.slots[0], duration)
        attendees = _attendees(args.get("attendees"))
        # 有明确同行人时，卡片与 .ics 都发给那个会话；否则只走主人会话。
        proposal = self._create_proposal(
            actor,
            "create",
            source="direct",
            zone=zone,
            start=start,
            end=end,
            duration=duration,
            summary=title,
            chat_ref=attendees[0] if attendees else _clean(actor.get("chat_ref"), 32),
            payload={
                "title": title,
                "attendees": attendees,
                "note": _clean(args.get("note"), 500),
                "engine": call.engine,
                "requested": dict(args),
                "candidates": len(result.slots),
            },
        )
        if proposal is None:
            return _decision("create_failed", translate("admin", actor["locale"], "agent_create_failed"))
        pid = str(proposal["proposal_id"])
        pushed = await self.push_proposal_card(
            actor["bot_id"], pid, title=title, peer=actor["peer"], zone=zone, locale=actor["locale"],
            config=actor.get("config"),
        )
        reply = await self.compose(
            "proposal_pending",
            {"title": title, "start": wall_text(start, zone), "end": wall_text(end, zone), "timezone": zone},
            actor["locale"],
        )
        if not pushed:
            reply = f"{reply}\n{translate('admin', actor['locale'], 'agent_need_owner')}"
        return _decision("create", reply, proposal_id=pid, card=pushed, source=result.source)

    async def _propose_change(self, call: ToolCall, actor: Dict[str, Any], action: str) -> Dict[str, Any]:
        args = dict(call.arguments)
        zone = _clean(args.get("timezone"), 64) or actor["zone"]
        ref = _clean(args.get("reference"), 128)
        target = await self._find_booking(actor["bot_id"], ref, zone, prefs=actor["prefs"])
        if target is None:
            return _decision(
                f"{action}_not_found",
                translate("admin", actor["locale"], "agent_booking_not_found", ref=ref or "-"),
                reference=ref,
                reason="not_found",
            )
        from_start = float(target.get("start") or self.clock())
        from_end = float(target.get("end") or from_start + DEFAULT_DURATION_MINUTES * 60.0)
        duration = _minutes(args.get("duration_minutes"), max(5, int((from_end - from_start) / 60)))
        title = _clean(target.get("summary") or ref, TITLE_MAX)
        if action == "cancel":
            to_start, to_end = 0.0, 0.0
            summary = f"{translate('admin', actor['locale'], 'agent_cancel_prefix')} {title}".strip()
        else:
            result = await self.free_slots(
                actor["bot_id"], {**args, "timezone": zone, "duration_minutes": duration}, prefs=actor["prefs"]
            )
            if not result.slots:
                reply = await self.compose(
                    "availability_none", {"sender": actor["peer"], "window": zone}, actor["locale"]
                )
                return _decision("reschedule_none", reply, reference=ref, reason=result.reason)
            to_start, to_end = _span(result.slots[0], duration)
            summary = title
        proposal = self._create_proposal(
            actor,
            action,
            source="direct",
            zone=zone,
            start=to_start,
            end=to_end,
            duration=duration,
            summary=summary,
            chat_ref="",
            node_event_id=_clean(target.get("event_id"), 128) or ref,
            payload={
                "title": title,
                "booking_ref_id": _clean(target.get("event_id"), 128) or ref,
                "from_start": from_start,
                "from_end": from_end,
                "engine": call.engine,
                "requested": dict(args),
            },
        )
        if proposal is None:
            return _decision(f"{action}_failed", translate("admin", actor["locale"], "agent_create_failed"))
        pid = str(proposal["proposal_id"])
        pushed = await self.push_proposal_card(
            actor["bot_id"], pid, title=summary, peer=actor["peer"], zone=zone, locale=actor["locale"],
            config=actor.get("config"),
        )
        # 提案还没被主人点头，话术只能是「待确认」，不能提前用法务实的改期/取消措辞。
        pending = {
            "title": title if action == "reschedule" else summary,
            "start": wall_text(to_start if action == "reschedule" else from_start, zone),
            "end": wall_text(to_end if action == "reschedule" else from_end, zone),
            "timezone": zone,
        }
        reply = await self.compose("proposal_pending", pending, actor["locale"])
        if not pushed:
            reply = f"{reply}\n{translate('admin', actor['locale'], 'agent_need_owner')}"
        return _decision(action, reply, proposal_id=pid, card=pushed)

    async def _find_booking(
        self, bot_id: str, ref: str, zone: str, *, prefs: Optional[Mapping[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """把 Needle 的引用回查成一条真实预订：后续提案绝不能指向不存在的事件。

        节点侧的忙表是掩码的（只有 start/end/busy，没有主题），所以「按标题找人」只能回到
        本机账本里查 —— 这也正好把可改可撤的范围限定在本 Studio 自己订下的会面。
        """
        if not ref:
            return None
        wanted = _clean(ref, 128)
        rows = await self.node.bookings(bot_id=bot_id)
        for item in list(rows or []):
            booking_ref = _clean(item.get("booking_ref_id"), 128)
            if booking_ref and (booking_ref == wanted or wanted in booking_ref):
                return {
                    "event_id": booking_ref,
                    "start": float(item.get("start") or 0),
                    "end": float(item.get("end") or 0),
                    "summary": "",
                }
        if self.db is None:
            return None
        try:
            proposals = self.db.list_proposals(bot_id, status="approved", limit=50)
        except Exception as exc:  # noqa: BLE001
            self._fail("list_proposals", exc, bot_id=bot_id)
            return None
        for row in list(proposals or []):
            summary = _clean(row.get("summary"), TITLE_MAX)
            payload = dict(row.get("payload") or {})
            booking_ref = _clean(row.get("node_event_id") or payload.get("booking_ref_id"), 128)
            if not booking_ref:
                continue
            if summary and (summary == wanted or wanted in summary):
                return {
                    "event_id": booking_ref,
                    "start": float(row.get("start_ts") or 0),
                    "end": float(row.get("end_ts") or 0),
                    "summary": summary,
                }
        return None

    async def _summarize(self, call: ToolCall, actor: Dict[str, Any]) -> Dict[str, Any]:
        args = dict(call.arguments)
        bot_id = actor["bot_id"]
        profile = self.execution_profile(bot_id)
        allowed_paths = list((profile.get("permissions") or {}).get("allowed_paths") or ())
        ref = str(args.get("file_ref") or args.get("file_name") or "")
        max_items = int(min(MAX_SUMMARY_ITEMS, max(1, _number(args.get("max_items"), 6))))
        paths = BotPaths.for_bot(self.settings, bot_id)
        files_dir = str(paths.files_dir)
        # 显式拒绝必须在读取磁盘之前生效；资源类默认拒绝走下面的白名单/审批路径。
        if self.dispatcher is not None and self.dispatcher.denied_in_profile("file.read", bot_id=bot_id):
            return self._capability_denied(bot_id, "file.read", "explicitly_denied",
                                           tool=SUMMARIZE_FILE)
        facts = summarize_workspace_file(
            self.settings,
            bot_id,
            ref,
            max_items=max_items,
            allowed_paths=allowed_paths,
        )
        locale = actor["locale"]
        if facts.get("reason") == "policy":
            decision = await self.request_resource(
                bot_id,
                "file",
                str(facts.get("path") or ""),
                operation="read",
                source="workspace.summarize_file",
                base_dir=paths.root,
            )
            if decision.get("allowed"):
                if self.dispatcher is not None:
                    granted = self.dispatcher.authorize(
                        "file.read", bot_id=bot_id, proof=("resource_gate",),
                        target=str(facts.get("path") or ""), base_dir=files_dir,
                        implicit_paths=[files_dir],
                    )
                    if not granted.allowed:
                        return self._capability_denied(bot_id, "file.read", granted.reason,
                                                       tool=SUMMARIZE_FILE)
                facts = summarize_workspace_file(
                    self.settings,
                    bot_id,
                    ref,
                    max_items=max_items,
                    allowed_paths=allowed_paths,
                    granted_paths=[str(facts.get("path") or "")],
                )
            else:
                scope = f"file:read target={_clean(facts.get('path'), 180)} allow={','.join(allowed_paths) or '-'}"
                reply = render_copy(
                    "task_approval_body",
                    {"capability": "resource.file", "scope": scope[:240]},
                    locale=locale,
                )
                return _decision(
                    "summarize_pending_approval",
                    reply,
                    reason="resource_approval",
                    request_id=str(decision.get("request_id") or ""),
                )
        if not facts.get("ok"):
            files = ", ".join(facts.get("available") or []) or "-"
            reply = (
                f"{translate('admin', locale, 'agent_file_unreadable', reason=_clean(facts.get('reason'), 24))}\n"
                f"{translate('admin', locale, 'agent_file_available', files=files)}"
            )
            return _decision("summarize_empty", reply, reason=_clean(facts.get("reason"), 24))
        if self.dispatcher is not None:
            # 策略与闸门各算一次：文件助手认为可读，闸门仍按同一份画像复核最终路径。
            resolved = str(facts.get("path") or (paths.files_dir / str(facts["file_name"])))
            checked = self.dispatcher.authorize(
                "file.read", bot_id=bot_id, target=resolved, base_dir=files_dir,
                implicit_paths=[files_dir],
            )
            if not checked.allowed:
                return self._capability_denied(bot_id, "file.read", checked.reason,
                                               tool=SUMMARIZE_FILE)
        return _decision(
            "summarize",
            await self.compose("meeting_summary", facts, locale),
            file_name=facts["file_name"],
            items=int(facts.get("items") or 0),
        )

    # ------------------------------------------------------------- 提案与卡片
    def _create_proposal(
        self,
        actor: Mapping[str, Any],
        action: str,
        *,
        source: str,
        zone: str,
        start: float,
        end: float,
        duration: int,
        summary: str,
        chat_ref: str,
        payload: Dict[str, Any],
        node_event_id: str = "",
        negotiation_id: str = "",
    ) -> Optional[Dict[str, Any]]:
        if self.db is None:
            return None
        try:
            proposal = self.db.create_proposal(
                str(actor.get("bot_id") or ""),
                action,
                source=source,
                chat_type=str(actor.get("chat_type") or "direct"),
                chat_ref=chat_ref,
                counterparty=_clean(actor.get("peer"), 80),
                timezone=zone,
                start_ts=start,
                end_ts=end,
                duration_minutes=duration,
                summary=_clean(summary, TITLE_MAX),
                payload=payload,
                negotiation_id=negotiation_id,
            )
            if node_event_id:
                proposal = self.db.update_proposal(str(proposal["proposal_id"]), node_event_id=node_event_id)
            self._audit(
                "lifecycle",
                "proposal_created",
                bot_id=str(actor.get("bot_id") or ""),
                proposal_id=str(proposal["proposal_id"]),
                chat_ref=chat_ref,
                detail=f"{action} {slot_line(start, end, zone) if start else 'cancel'}",
                data={"source": source, "duration": duration},
            )
            return proposal
        except Exception as exc:  # noqa: BLE001 - 建不出提案就没有卡片，上层换文案
            self._fail("create_proposal", exc, bot_id=str(actor.get("bot_id") or ""))
            return None

    async def push_proposal_card(
        self,
        bot_id: str,
        proposal_id: str,
        *,
        title: str = "",
        peer: str = "",
        zone: str = "",
        locale: str = "",
        body: str = "",
        config: Optional[Mapping[str, Any]] = None,
    ) -> bool:
        """把确认卡片发往主人会话。没配对主人会话时宁可不发，也绝不发给陌生人。"""
        if self.db is None or not proposal_id:
            return False
        record = self.db.get_proposal(proposal_id)
        if record is None or str(record.get("bot_id")) != str(bot_id):
            return False
        row = self.preferences.load(bot_id)
        language = normalize_locale(locale or self.locale_for(bot_id, row))
        zone = zone or _clean(record.get("timezone"), 64) or self.zone_for(bot_id, row)
        start = float(record.get("start_ts") or 0)
        end = float(record.get("end_ts") or start)
        minutes = int(record.get("duration_minutes") or max(1, int((end - start) / 60)))
        heading = _clean(title or record.get("summary"), TITLE_MAX)
        card_title = _clean(translate("admin", language, "agent_card_title"), 120)
        card_body = body or translate(
            "admin",
            language,
            "agent_card_body",
            summary=heading,
            when=slot_line(start, end, zone) if start else translate("admin", language, "agent_cancel_prefix"),
            duration=minutes,
        )
        fields = [
            {
                "k": translate("admin", language, "agent_field_time"),
                "v": slot_line(start, end, zone) if start else translate("admin", language, "agent_cancel_prefix"),
            },
            {"k": translate("admin", language, "agent_field_duration"), "v": f"{minutes} min"},
            {"k": translate("admin", language, "agent_field_with"), "v": _clean(peer or record.get("counterparty") or "-", 60)},
            {"k": translate("admin", language, "agent_field_source"), "v": _clean(record.get("source"), 20) or "direct"},
            {"k": translate("admin", language, "agent_field_zone"), "v": _clean(zone, 40) or "UTC"},
        ]
        try:
            _card, frame = proposal_card(
                self.db,
                record,
                title=card_title,
                body=_clean(card_body, 2000),
                fields=fields,
                visible_text=card_title,
                approve_label=translate("admin", language, "agent_yes"),
                decline_label=translate("admin", language, "agent_no"),
                alt_label=translate("admin", language, "agent_alt"),
                ttl_seconds=CARD_TTL_SECONDS,
            )
        except Exception as exc:  # noqa: BLE001 - 帧造不出来就如实失败，让上层换文案
            self._fail("proposal_card", exc, bot_id=bot_id)
            return False
        target = self.owner_chat(bot_id, config)
        if not target:
            self._audit(
                "card",
                "card_not_pushed",
                bot_id=bot_id,
                level="warn",
                proposal_id=proposal_id,
                detail="未配置主人会话（owner_chat），卡片无处可发",
            )
            return False
        if not await self._send(bot_id, target, frame):
            return False
        payload = dict(record.get("payload") or {})
        payload.update({"card_text": frame, "card_chat": target})
        try:
            self.db.update_proposal(proposal_id, payload=payload)
        except Exception as exc:  # noqa: BLE001 - 卡片已经发出去了，补记失败只留痕
            self._fail("card_payload", exc, bot_id=bot_id)
        self._counts["cards"] += 1
        self._audit("card", "card_pushed", bot_id=bot_id, proposal_id=proposal_id, chat_ref=target,
                    detail=f"卡片发往 {target}")
        return True

    async def handle_callback(self, bot_id: str, text: str, *, chat_ref: str = "") -> str:
        """处理主人点卡片带回来的 ``::CB::ppxok_<proposal_id>`` 一类单行回执。"""
        parsed = parse_callback(text)
        if parsed is None:
            return ""
        kind, ref = parsed
        if kind not in (CALLBACK_APPROVE, CALLBACK_DECLINE, CALLBACK_ALT):
            return ""
        if self.db is None:
            return ""
        # 任务卡片的回执与日历提案的回执共用同一个通道，靠 ref 前缀分流：
        # ``tk_…`` 归编排器任务，``sn_…`` 是日程协商双签，``rq_…`` 是资源审批（无签名，必须拒绝），
        # ``pr_…`` 才是提案。
        if ref.startswith(TASK_REF_PREFIX):
            return await self.handle_task_callback(bot_id, kind, ref, chat_ref=chat_ref)
        if ref.startswith(SCHEDULE_REF_PREFIX):
            return await self.handle_schedule_callback(bot_id, kind, ref, chat_ref=chat_ref)
        if ref.startswith("rq_"):
            return await self.handle_resource_callback(bot_id, kind, ref, chat_ref=chat_ref)
        record = self.db.get_proposal(ref)
        row = self.preferences.load(bot_id)
        language = self.locale_for(bot_id, row)
        if record is None or str(record.get("bot_id")) != str(bot_id):
            self._audit(
                "card",
                "callback_unknown",
                bot_id=bot_id,
                level="warn",
                chat_ref=chat_ref,
                proposal_id=ref,
                detail="回执指向不存在或不属于本 Bot 的提案",
            )
            return translate("admin", language, "agent_expired")
        if str(record.get("status")) != "pending":
            return translate("admin", language, "agent_already")
        if kind == CALLBACK_DECLINE:
            await self.approve(bot_id, ref, chat_ref=chat_ref, locale=language, decision="decline")
            return translate("admin", language, "agent_declined")
        if kind == CALLBACK_ALT:
            await self.approve(bot_id, ref, chat_ref=chat_ref, locale=language, decision="alternative")
            result = await self.free_slots(bot_id, {}, prefs=row)
            slots = result.slots[:DEFAULT_MAX_SLOTS]
            if not slots:
                return await self.compose(
                    "availability_none",
                    {"sender": _clean(record.get("counterparty"), 60) or "-", "window": self.zone_for(bot_id, row)},
                    language,
                )
            lines = [
                slot_line(float(item["start"]), float(item["end"]), str(item.get("tz") or self.zone_for(bot_id, row)))
                for item in slots
            ]
            return await self.compose(
                "availability_answer",
                {
                    "sender": _clean(record.get("counterparty"), 60) or "-",
                    "duration": int(record.get("duration_minutes") or DEFAULT_DURATION_MINUTES),
                    "options": "\n".join(lines),
                    "timezone": self.zone_for(bot_id, row),
                    "window": self.zone_for(bot_id, row),
                },
                language,
            )
        return await self.approve(bot_id, ref, chat_ref=chat_ref, locale=language)

    async def approve(
        self,
        bot_id: str,
        proposal_id: str,
        *,
        chat_ref: str = "",
        locale: str = "",
        decision: str = "approve",
    ) -> str:
        """写日历的唯一入口：先过 Mac Node，成功才谈邀请。``decision`` 让三个按钮共用一条链路。"""
        if self.db is None:
            return ""
        record = self.db.get_proposal(proposal_id)
        if record is None or str(record.get("bot_id")) != str(bot_id):
            return ""
        row = self.preferences.load(bot_id)
        language = normalize_locale(locale or self.locale_for(bot_id, row))
        zone = _clean(record.get("timezone"), 64) or self.zone_for(bot_id, row)
        start = float(record.get("start_ts") or 0)
        pid = str(record.get("proposal_id"))
        if decision == "decline":
            self.db.update_proposal(pid, status="declined")
            await self._close_card(bot_id, record, translate("admin", language, "agent_card_declined"))
            self._audit("lifecycle", "declined", bot_id=bot_id, proposal_id=pid, chat_ref=chat_ref)
            return translate("admin", language, "agent_declined")
        if decision == "alternative":
            self.db.update_proposal(pid, status="superseded")
            await self._close_card(bot_id, record, translate("admin", language, "agent_card_alternative"))
            self._audit("lifecycle", "alternative", bot_id=bot_id, proposal_id=pid, chat_ref=chat_ref)
            return ""

        outcome = await self.node.approve(dict(record))
        ok = bool(outcome.get("ok"))
        if ok:
            self._counts["approvals"] += 1
        self._audit(
            "mac_node",
            "approve" if ok else "approve_failed",
            bot_id=bot_id,
            level="info" if ok else "warn",
            proposal_id=pid,
            chat_ref=chat_ref,
            detail=f"{_clean(outcome.get('reason'), 40)} {json_safe(outcome.get('detail'))}"[:400],
            data={"ok": ok, "event_id": _clean(outcome.get("event_id"), 128)},
        )
        if not ok:
            await self._close_card(bot_id, record, translate("admin", language, "agent_card_failed"))
            return translate("admin", language, "agent_approve_failed",
                             reason=_clean(outcome.get("reason"), 40) or "-")
        fresh = self.db.get_proposal(pid) or record
        action = str(fresh.get("action") or "create")
        end = float(fresh.get("end_ts") or start)
        payload = dict(fresh.get("payload") or {})
        kind = {"reschedule": "reschedule_confirm", "cancel": "cancel_confirm"}.get(action, "create_confirm")
        reply = await self.compose(
            kind,
            {
                "title": _clean(fresh.get("summary"), TITLE_MAX),
                "start": wall_text(start, zone) if start else "-",
                "end": wall_text(end, zone) if end else "-",
                "from": wall_text(float(payload.get("from_start") or start), zone),
                "to": wall_text(start, zone) if start else "-",
                "timezone": zone,
            },
            language,
        )
        await self._close_card(
            bot_id,
            fresh,
            translate("admin", language, "agent_card_approved",
                      when=slot_line(start, end, zone) if start and action != "cancel" else wall_text(start, zone) if start else "-"),
        )
        if action != "cancel" and self.config_for(bot_id)["send_invite"]:
            if await self.deliver_invite(bot_id, fresh):
                reply = f"{reply}\n{translate('admin', language, 'agent_invite_sent', peer=_clean(fresh.get('counterparty'), 40) or '-')}"
        return reply

    async def _close_card(self, bot_id: str, record: Mapping[str, Any], title: str) -> bool:
        """把同一张卡片就地改成终态，主人不会再点到第二次按钮。"""
        payload = dict(record.get("payload") or {})
        chat = self.owner_chat(bot_id) or _clean(payload.get("card_chat"), 32)
        card_id = _clean(record.get("card_id"), 64)
        if not chat or not card_id:
            return False
        try:
            frame = status_card(
                {"id": card_id, "body": _clean(record.get("summary"), 2000)},
                title=_clean(title, 120),
            )
        except Exception as exc:  # noqa: BLE001
            self._fail("status_card", exc, bot_id=bot_id)
            return False
        return await self._send(bot_id, chat, frame)

    # --------------------------------------------------------- 任务卡片（v1）
    def push_task_card(self, task: Mapping[str, Any]) -> bool:
        """编排器状态监听（同步）：只把 ``awaiting_user`` 与终态变成卡片。

        编排器在状态迁移里同步调用本函数，绝不能在这里 await 发送：有运行中的循环就
        ``create_task``，循环在别的线程就 ``run_coroutine_threadsafe``，完全没有循环
        （自检 / 脚本）就 ``asyncio.run``。``flush_task_cards`` 负责排空。
        """
        row = dict(task or {})
        bot_id = _clean(row.get("origin_bot_id"), 64)
        status = _clean(row.get("status"), 32)
        if not bot_id or status not in ("awaiting_user", "workspace_cleanup", "failed", "cancelled"):
            return False
        coro = self._push_task_card(bot_id, row)
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is not None:
            spawned = running.create_task(coro)
            self._task_card_tasks.add(spawned)
            spawned.add_done_callback(self._task_card_done)
            return True
        loop = self._loop
        if loop is not None and loop.is_running():
            try:
                asyncio.run_coroutine_threadsafe(coro, loop)
            except RuntimeError:
                coro.close()
                return False
            return True
        try:
            return bool(asyncio.run(coro))
        except Exception as exc:  # noqa: BLE001 - 卡片是旁路，失败只记录
            self._fail("task_card", exc, bot_id=bot_id)
            return False

    def _task_card_done(self, spawned: "asyncio.Task[Any]") -> None:
        self._task_card_tasks.discard(spawned)
        if spawned.cancelled():
            return
        exc = spawned.exception()
        if exc is not None:
            self._fail("task_card", exc)

    async def flush_task_cards(self) -> int:
        """等所有已排程的任务卡片投递完（自检与关停用），返回排空条数。"""
        pending = [item for item in self._task_card_tasks if not item.done()]
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        return len(pending)

    async def _push_task_card(self, bot_id: str, task: Mapping[str, Any]) -> bool:
        try:
            if _clean(task.get("status"), 32) == "awaiting_user":
                return await self._push_task_approval(bot_id, task)
            return await self._push_task_result(bot_id, task)
        except Exception as exc:  # noqa: BLE001 - 任何一帧发不出去都只是少一张卡片
            self._fail("task_card", exc, bot_id=bot_id)
            return False

    async def _push_task_approval(self, bot_id: str, task: Mapping[str, Any]) -> bool:
        """``awaiting_user`` 的审批卡：权限范围写在卡片正文，按钮回执直接续跑任务。"""
        if self.db is None:
            return False
        task_id = _clean(task.get("id"), 64)
        if not task_id:
            return False
        row = self.preferences.load(bot_id)
        language = normalize_locale(self.locale_for(bot_id, row))
        label = _task_label(task)
        scope = task_scope(dict(task.get("profile") or {}))
        title = render_copy("task_approval_title", {"task": label}, locale=language)
        body = render_copy("task_approval_body", {"capability": label, "scope": scope}, locale=language)
        fields = [
            {"k": translate("admin", language, "orch_capability"), "v": label},
            {"k": translate("admin", language, "orch_timeout"),
             "v": f"{_number(task.get('timeout_seconds'), 0.0):.0f} s"},
            {"k": "ID", "v": task_id, "mono": True},
        ]
        try:
            card, frame = task_approval_card(
                task,
                title=_clean(title, 120),
                body=_clean(body, 2000),
                fields=fields,
                scope=scope,
                approve_label=translate("admin", language, "orch_run"),
                reject_label=translate("admin", language, "orch_cancel"),
                ttl_seconds=CARD_TTL_SECONDS,
                visible_text=_clean(title, 120),
            )
        except Exception as exc:  # noqa: BLE001 - 帧造不出来就如实失败，账本里仍有任务行
            self._fail("task_approval_card", exc, bot_id=bot_id)
            return False
        target = self.owner_chat(bot_id)
        if not target:
            self._audit("card", "task_card_not_pushed", bot_id=bot_id, level="warn",
                        detail=f"未配置主人会话，任务 {task_id} 的审批卡无处可发")
            return False
        if not await self._send(bot_id, target, frame):
            return False
        self._task_cards[task_id] = _clean(card.get("id"), 64)
        self._counts["task_cards"] += 1
        self._audit("card", "task_approval_pushed", bot_id=bot_id, chat_ref=target,
                    detail=f"{task_id} {label}", data={"task_id": task_id, "capability": label})
        return True

    def _task_origin_chat(self, bot_id: str, task: Mapping[str, Any]) -> str:
        """任务发起会话：优先任务入参里显式带的引用，其次才是主人的默认会话。"""
        args = task.get("args")
        if not isinstance(args, Mapping):
            args = {}
        for key in ("origin_chat_ref", "chat_ref", "origin_chat", "reply_to"):
            ref = self._owner_ref(args.get(key))
            if ref:
                return ref
        return self.owner_chat(bot_id)

    async def _deliver_task_deliverables(
        self,
        bot_id: str,
        task: Mapping[str, Any],
        staged: Mapping[str, Any],
        target: str,
    ) -> int:
        """把暂存成果与清单逐份发到发起会话，零留存随后整目录清除。

        发送前重算 SHA-256 并与清单比对：暂存后被替换/截断的文件不会冒充成果发出去。
        审计只写文件名、大小、哈希，永不写文件正文。
        """
        task_id = _clean(task.get("id"), 64)
        correlation_id = _clean(task.get("correlation_id"), 64)
        files = list(staged.get("files") or ())
        manifest = dict(staged.get("manifest") or {})
        metadata = manifest_metadata(staged)
        if not task_id or not files:
            self._deliverables.pop(task_id, "")
            return 0
        delivered = 0
        if self.sender is None or not target:
            self._audit("orchestrator", "deliverable_skipped", bot_id=bot_id, level="warn",
                        correlation_id=_clean(task.get("correlation_id"), 64),
                        detail=f"{task_id} 无发送通道或发起会话", data={"task_id": task_id})
        else:
            for item in files:
                path = Path(str(item.get("staged_path") or ""))
                name = _clean(item.get("name"), 120)
                sha = _clean(item.get("sha256"), 64)
                try:
                    actual = _file_sha256(path)
                except OSError:
                    actual = ""
                if not actual or actual != sha:
                    self._audit("orchestrator", "deliverable_hash_mismatch", bot_id=bot_id,
                                level="error", correlation_id=correlation_id,
                                detail=f"{task_id} {name}",
                                data={"task_id": task_id, "name": name})
                    continue
                caption = f"{name} · {_size_label(item.get('size_bytes'))} · SHA-256 {actual[:16]}…"
                if await self._send(bot_id, target, content={"type": "file", "text": caption},
                                    file_path=str(path)):
                    delivered += 1
                else:
                    self._audit("orchestrator", "deliverable_send_failed", bot_id=bot_id,
                                level="warn", chat_ref=target, correlation_id=correlation_id,
                                detail=f"{task_id} {name}",
                                data={"task_id": task_id, "name": name})
            if manifest.get("staged_path"):
                mpath = Path(str(manifest["staged_path"]))
                try:
                    actual = _file_sha256(mpath)
                except OSError:
                    actual = ""
                if actual and actual == _clean(manifest.get("sha256"), 64):
                    caption = f"{MANIFEST_NAME} · {metadata['count']} file(s) · SHA-256 {actual[:16]}…"
                    if await self._send(bot_id, target, content={"type": "file", "text": caption},
                                        file_path=str(mpath)):
                        delivered += 1
                else:
                    self._audit("orchestrator", "deliverable_hash_mismatch", bot_id=bot_id,
                                level="error", correlation_id=correlation_id,
                                detail=f"{task_id} manifest",
                                data={"task_id": task_id, "name": MANIFEST_NAME})
        self._audit("orchestrator", "deliverable_delivered", bot_id=bot_id,
                    chat_ref=target, correlation_id=correlation_id,
                    detail=f"{task_id} {delivered}/{len(files) + 1}",
                    data={"task_id": task_id, **metadata})
        if _clean(task.get("retention_mode"), 32) == "zero_retention":
            purged = purge_staged(self.settings, bot_id, task_id)
            self._audit("orchestrator", "deliverable_purged", bot_id=bot_id,
                        level="info" if purged else "warn", correlation_id=correlation_id,
                        detail=f"{task_id} purged={purged}", data={"task_id": task_id, **metadata})
        self._deliverables.pop(task_id, "")
        return delivered

    async def _push_task_result(self, bot_id: str, task: Mapping[str, Any]) -> bool:
        """任务落定后把当初那张审批卡就地改写成结果卡，并把成果发回发起会话。

        只有推过审批卡的任务才改卡片；但带成果的任务即使没有审批卡（后台/API 派发）
        也会在发起会话里新建一张结果卡。非成果任务仍不产生气泡，结果在任务账本里查。
        """
        task_id = _clean(task.get("id"), 64)
        card_id = self._task_cards.pop(task_id, "") if task_id else ""
        staged = self._deliverables.get(task_id) or {}
        has_files = bool(staged.get("files"))
        if not task_id or (not card_id and not has_files):
            return False
        row = self.preferences.load(bot_id)
        language = normalize_locale(self.locale_for(bot_id, row))
        label = _task_label(task)
        mode = _clean(task.get("retention_mode"), 32) or "user_owned"
        summary = sanitize_tool_text(_clean(task_result_summary(task), 2000))
        outcome = _clean(task.get("outcome"), 16) or "pending"
        if outcome == "succeeded":
            # 成功结果的第二行永远说明留存去向：零留存时正文就是那句「结果未落盘」，
            # 因为落库内容早已被抹成 redacted，没有任何摘要可展示。
            sentence = render_copy(
                "retention_zero" if mode == "zero_retention"
                else "retention_ephemeral" if mode == "ephemeral"
                else "retention_user_owned",
                {"task": label},
                locale=language,
            )
            body = f"{summary}\n{sentence}" if summary else sentence
        else:
            body = summary or _clean(task.get("error_code"), 40) or _clean(task.get("status"), 32)
        fields = [
            {"k": translate("admin", language, "orch_capability"), "v": label},
            {"k": translate("admin", language, "orch_latency"),
             "v": f"{_number(task.get('latency_ms'), 0.0):.0f} ms"},
            {"k": "ID", "v": task_id, "mono": True},
        ]
        metadata = manifest_metadata(staged) if has_files else {}
        if has_files:
            body = f"{body}\nFiles: {metadata['count']} · {_size_label(metadata['total_bytes'])} · " \
                   f"manifest SHA-256 {metadata['manifest_sha256'][:16]}…"
            for item in list(staged.get("files") or ())[:4]:
                fields.append({
                    "k": _clean(item.get("name"), 80),
                    "v": f"{_size_label(item.get('size_bytes'))} · sha256:{_clean(item.get('sha256'), 64)[:16]}…",
                })
            if len(fields) < 8:
                fields.append({
                    "k": "MANIFEST",
                    "v": f"{metadata['count']} file(s) · sha256:{metadata['manifest_sha256'][:16]}…",
                    "mono": True,
                })
        title = render_copy("task_result_title", {"outcome": outcome.upper(), "task": label}, locale=language)

        def _frame(update: bool, use_card: str) -> str:
            _card, frame = task_result_card(
                task,
                title=_clean(title, 120),
                body=_clean(body, 2000),
                summary=summary,
                fields=fields,
                latency_ms=_number(task.get("latency_ms"), 0.0),
                card_id=use_card,
                update=update,
                visible_text=_clean(title, 120) if not update else "",
            )
            return frame

        owner = self.owner_chat(bot_id)
        origin = self._task_origin_chat(bot_id, task) if has_files else owner
        target = origin or owner
        if not target:
            return False
        sent_any = False
        try:
            if card_id and owner:
                if await self._send(bot_id, owner, _frame(True, card_id)):
                    sent_any = True
                    self._counts["task_cards"] += 1
                    self._audit("card", "task_result_pushed", bot_id=bot_id, chat_ref=owner,
                                detail=f"{task_id} {outcome}",
                                data={"task_id": task_id, "status": _clean(task.get("status"), 32)})
            if has_files and target != owner:
                if await self._send(bot_id, target, _frame(False, "")):
                    sent_any = True
                    self._counts["task_cards"] += 1
                    self._audit("card", "task_result_pushed", bot_id=bot_id, chat_ref=target,
                                detail=f"{task_id} {outcome} (origin)",
                                data={"task_id": task_id, "status": _clean(task.get("status"), 32)})
            elif has_files and not card_id:
                if await self._send(bot_id, target, _frame(False, "")):
                    sent_any = True
                    self._counts["task_cards"] += 1
                    self._audit("card", "task_result_pushed", bot_id=bot_id, chat_ref=target,
                                detail=f"{task_id} {outcome}",
                                data={"task_id": task_id, "status": _clean(task.get("status"), 32)})
        except Exception as exc:  # noqa: BLE001
            self._fail("task_result_card", exc, bot_id=bot_id)
        if has_files:
            delivered = await self._deliver_task_deliverables(bot_id, task, staged, target)
            return sent_any or delivered > 0
        return sent_any

    async def push_task_progress(
        self,
        bot_id: str,
        task_id: str,
        *,
        step: int = 0,
        total: int = 0,
        percent: int = 0,
        label: str = "",
        title: str = "",
        body: str = "",
        chat_ref: str = "",
    ) -> bool:
        """进度卡：宿主按里程碑主动调用；每一帧都是新气泡，频率由宿主控制。"""
        if self.db is None:
            return False
        task = self.db.get_task(_clean(task_id, 64))
        if task is None or str(task.get("origin_bot_id")) != str(bot_id):
            return False
        row = self.preferences.load(bot_id)
        language = normalize_locale(self.locale_for(bot_id, row))
        capability = _task_label(task)
        try:
            step, total, percent = max(0, int(step)), max(0, int(total)), max(0, min(int(percent), 100))
        except (TypeError, ValueError):
            step = total = percent = 0
        if not percent and total:
            percent = min(100, int(round(step * 100.0 / total)))
        heading = _clean(title, 120) or render_copy("task_progress_title", {"task": capability}, locale=language)
        text = _clean(body, 2000) or render_copy(
            "task_progress_body",
            {"label": _clean(label, 80) or capability, "step": step, "total": total, "percent": percent},
            locale=language,
        )
        try:
            card, frame = task_progress_card(
                task,
                title=_clean(heading, 120),
                body=text,
                progress={"step": step, "total": total, "percent": percent, "label": _clean(label, 80)},
                visible_text=_clean(heading, 120),
            )
        except Exception as exc:  # noqa: BLE001
            self._fail("task_progress_card", exc, bot_id=bot_id)
            return False
        target = self.owner_chat(bot_id) if not chat_ref else self._owner_ref(chat_ref)
        if not target or not await self._send(bot_id, target, frame):
            return False
        self._task_cards[str(task.get("id"))] = _clean(card.get("id"), 64)
        self._counts["task_cards"] += 1
        self._audit("card", "task_progress_pushed", bot_id=bot_id, chat_ref=target,
                    detail=f"{task.get('id')} {percent}%", data={"task_id": str(task.get("id")), "percent": percent})
        return True

    async def push_task_choice(
        self,
        bot_id: str,
        task_id: str,
        *,
        question: str = "",
        options: Sequence[Mapping[str, Any]] = (),
        multi: bool = False,
        title: str = "",
        chat_ref: str = "",
    ) -> bool:
        """多选/单选卡：每个选项一个 ``ppxalt_<task_id>.<option>`` 回执，最多 4 个。"""
        if self.db is None:
            return False
        task = self.db.get_task(_clean(task_id, 64))
        if task is None or str(task.get("origin_bot_id")) != str(bot_id):
            return False
        row = self.preferences.load(bot_id)
        language = normalize_locale(self.locale_for(bot_id, row))
        capability = _task_label(task)
        wanted = [dict(item) for item in options or () if isinstance(item, Mapping)]
        labels = [_clean(item.get("label") or item.get("title"), 80) for item in wanted]
        heading = _clean(title, 120) or render_copy("task_choice_title", {"task": capability}, locale=language)
        text = render_copy(
            "task_choice_body",
            {"question": _clean(question, 240) or heading, "options": " / ".join(item for item in labels if item) or "-"},
            locale=language,
        )
        try:
            card, frame = task_choice_card(
                task,
                title=_clean(heading, 120),
                body=_clean(text, 2000),
                question=_clean(question, 240) or heading,
                options=wanted,
                multi=multi,
                visible_text=_clean(heading, 120),
            )
        except Exception as exc:  # noqa: BLE001 - 选项超限等一律如实失败
            self._fail("task_choice_card", exc, bot_id=bot_id)
            return False
        target = self.owner_chat(bot_id) if not chat_ref else self._owner_ref(chat_ref)
        if not target or not await self._send(bot_id, target, frame):
            return False
        self._task_cards[str(task.get("id"))] = _clean(card.get("id"), 64)
        self._counts["task_cards"] += 1
        self._audit("card", "task_choice_pushed", bot_id=bot_id, chat_ref=target,
                    detail=f"{task.get('id')} {len(wanted)} options",
                    data={"task_id": str(task.get("id")), "options": labels, "multi": bool(multi)})
        return True

    async def handle_agent_receipt(self, bot_id: str, text: str, *, chat_ref: str = "") -> str:
        """新客户端的 ``::POPOPX_AGENT_RCPT::v1::`` 签名回执：验签后才批准/拒绝。

        与旧客户端的 ``::CB::ppxok`` 是同一道闸：同样要求任务属于本 Bot、仍在
        ``awaiting_user``；额外要求 Ed25519 验签通过，并且同一任务第一次绑定的公钥
        之后不能换。选择回执只记账，不续跑 —— 与 ``ppxalt`` 的现行为一致。
        """
        receipt = parse_agent_receipt(text)
        if receipt is None:
            self._audit("card", "agent_receipt_invalid", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail="回执形状不合法")
            return ""
        task_id = receipt["task"]
        if self.db is None:
            return ""
        task = self.db.get_task(task_id)
        if task is None:
            # 资源/工具审批复用同一个 Ed25519 信封，只是 task 字段填请求号（rq_…）。
            if self.resources.get(task_id) is not None:
                return await self._resolve_resource_receipt(
                    bot_id, task_id, text, chat_ref=chat_ref, hmac_receipt=False
                )
            if self._tool_loop is not None and self._tool_loop.has_request(task_id):
                owner = self.owner_chat(bot_id)
                if owner and chat_ref and chat_ref != owner:
                    self._audit("card", "tool_receipt_wrong_chat", bot_id=bot_id, level="warn",
                                chat_ref=chat_ref, detail=f"{task_id} != {owner}")
                    return ""
                result = await self._tool_loop.resume(bot_id, task_id, text, chat_ref=chat_ref)
                self._counts["task_approvals" if result.get("decision") == "approve"
                             else "task_declines"] += 1
                self._audit(
                    "lifecycle", "tool_approval_applied" if result.get("ok")
                    else "tool_approval_rejected",
                    bot_id=bot_id, chat_ref=chat_ref,
                    level="info" if result.get("ok") else "warn",
                    detail=f"{task_id} {result.get('error') or result.get('decision') or ''}"[:200],
                    data={"request_id": task_id, "run_id": result.get("run_id", ""),
                          "status": result.get("status", "")},
                )
                return ""
            self._audit("card", "agent_receipt_unknown", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"回执指向未知任务 {task_id}")
            return ""
        if str(task.get("origin_bot_id")) != str(bot_id):
            self._audit("card", "agent_receipt_unknown", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"回执指向未知任务 {task_id}")
            return ""
        owner = self.owner_chat(bot_id)
        if owner and chat_ref and chat_ref != owner:
            self._audit("card", "agent_receipt_wrong_chat", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"{task_id} != {owner}")
            return ""
        if str(task.get("status")) != "awaiting_user":
            self._audit("card", "agent_receipt_stale", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"{task_id} {task.get('status')}")
            return ""
        if not verify_agent_receipt(receipt):
            self._audit("card", "agent_receipt_bad_signature", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"{task_id} signer={receipt['key'][:12]}")
            return ""
        pinned = self._agent_receipt_keys.get(task_id)
        if pinned and pinned != receipt["key"]:
            self._audit("card", "agent_receipt_key_mismatch", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"{task_id} signer={receipt['key'][:12]}")
            return ""
        self._agent_receipt_keys[task_id] = receipt["key"]
        decision = receipt["decision"]
        if decision == "choose":
            self._counts["task_choices"] += 1
            self._audit("lifecycle", "task_choice", bot_id=bot_id, chat_ref=chat_ref,
                        detail=f"{task_id}.{receipt['choice']}",
                        data={"task_id": task_id, "option": receipt["choice"], "receipt": True})
            return ""
        orchestrator = self._task_orchestrator
        if orchestrator is None:
            self._fail("agent_receipt", OrchestratorError("not_found", "编排器未接上"), bot_id=bot_id)
            return ""
        approved = decision == "approve"
        try:
            settled = await orchestrator.resolve_approval(task_id, approved)
        except OrchestratorError as exc:
            self._audit("lifecycle", "task_approval_failed", bot_id=bot_id, level="warn",
                        chat_ref=chat_ref, detail=f"{task_id} {exc.code}")
            return ""
        self._counts["task_approvals" if approved else "task_declines"] += 1
        self._audit("lifecycle", "task_approved" if approved else "task_declined", bot_id=bot_id,
                    chat_ref=chat_ref, detail=f"{task_id} {settled.get('status')}",
                    data={"task_id": task_id, "status": settled.get("status"), "receipt": True,
                          "signer": receipt["key"][:12]})
        return ""

    async def handle_task_callback(self, bot_id: str, kind: str, ref: str, *, chat_ref: str = "") -> str:
        """任务卡片的回执：``ppxok/ppxno_tk_…`` 续跑或拒绝，``ppxalt_tk_….opt`` 只记录选择。

        成功路径刻意返回空字符串：按钮点下后卡片会就地改写成结果卡，再冒一条回复气泡
        只会重复同一件事。所有路径都写审计，错点、过期点都能在账本里查到。
        """
        if self.db is None:
            return ""
        head, _, option = ref.partition(".")
        task = self.db.get_task(_clean(head, 64))
        if task is None or str(task.get("origin_bot_id")) != str(bot_id):
            self._audit("card", "task_callback_unknown", bot_id=bot_id, level="warn", chat_ref=chat_ref,
                        detail=f"回执指向未知任务 {_clean(head, 40)}")
            return ""
        task_id = str(task.get("id"))
        if kind == CALLBACK_ALT:
            if not option:
                self._audit("card", "task_choice_unknown", bot_id=bot_id, level="warn", chat_ref=chat_ref,
                            detail=task_id)
                return ""
            self._counts["task_choices"] += 1
            self._audit("lifecycle", "task_choice", bot_id=bot_id, chat_ref=chat_ref,
                        detail=f"{task_id}.{_clean(option, 32)}",
                        data={"task_id": task_id, "option": _clean(option, 32)})
            return ""
        if str(task.get("status")) != "awaiting_user":
            self._audit("card", "task_callback_stale", bot_id=bot_id, level="warn", chat_ref=chat_ref,
                        detail=f"{task_id} {task.get('status')}")
            return ""
        orchestrator = self._task_orchestrator
        if orchestrator is None:
            self._fail("task_callback", OrchestratorError("not_found", "编排器未接上"), bot_id=bot_id)
            return ""
        approved = kind == CALLBACK_APPROVE
        try:
            settled = await orchestrator.resolve_approval(task_id, approved)
        except OrchestratorError as exc:
            self._audit("lifecycle", "task_approval_failed", bot_id=bot_id, level="warn", chat_ref=chat_ref,
                        detail=f"{task_id} {exc.code}")
            return ""
        self._counts["task_approvals" if approved else "task_declines"] += 1
        self._audit("lifecycle", "task_approved" if approved else "task_declined", bot_id=bot_id,
                    chat_ref=chat_ref, detail=f"{task_id} {settled.get('status')}",
                    data={"task_id": task_id, "status": settled.get("status")})
        return ""

    def cleanup_task_workspace(self, task: Mapping[str, Any]) -> Dict[str, Any]:
        """编排器的清理回调：先暂存成果，再删目标 Bot 的 ``task-scratch/<task_id>``。

        成功任务（``completed``）的成果会复制到**发起 Bot** 的
        ``files/deliverables/<task_id>``，这样结果卡投递时可以用发起 Bot 自己的
        ``/_send filePath`` 发回原会话；暂存/复核失败时保留临时工作区并返回原因，
        宁可让运维看见残留，也不静默丢成果。失败/拒绝任务不碰成果目录。
        """
        task_id = str(task.get("id") or "")
        bot_id = str(task.get("target_bot_id") or "")
        if not re.fullmatch(r"tk_[0-9a-f]{12}", task_id):
            return {"removed": False, "reason": "bad_task_id"}
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}", bot_id):
            return {"removed": False, "reason": "bad_bot_id"}
        try:
            root = BotPaths.for_bot(self.settings, bot_id).root.resolve()
            scratch_root = (root / TASK_SCRATCH_DIR).resolve()
            scratch = (scratch_root / task_id).resolve()
        except (OSError, ValueError):
            return {"removed": False, "reason": "unresolvable"}
        if scratch.parent != scratch_root or scratch == scratch_root:
            return {"removed": False, "reason": "unsafe_path"}
        if not scratch.is_dir():
            return {"removed": False, "reason": "absent"}
        staged: Dict[str, Any] = {}
        if str(task.get("status") or "") == "completed":
            delivery_bot = _clean(task.get("origin_bot_id"), 64) or bot_id
            declared: List[str] = []
            result = task.get("result")
            if isinstance(result, Mapping):
                for key in ("deliverables", "artifacts", "files"):
                    raw = result.get(key)
                    if isinstance(raw, (list, tuple)):
                        declared = [str(item) for item in raw if isinstance(item, str)]
                        if declared:
                            break
            try:
                staged = stage_deliverables(
                    self.settings, delivery_bot, task_id, scratch, declared=declared
                )
            except Exception as exc:  # noqa: BLE001 - 暂存失败不删源目录
                self._audit("orchestrator", "deliverables_stage_failed", bot_id=delivery_bot,
                            level="error", correlation_id=_clean(task.get("correlation_id"), 64),
                            detail=f"{task_id} {type(exc).__name__}",
                            data={"task_id": task_id})
                return {"removed": False, "reason": "deliverable_stage_failed"}
            if staged.get("files"):
                self._deliverables[task_id] = staged
                self._audit("orchestrator", "deliverables_staged", bot_id=delivery_bot,
                            correlation_id=_clean(task.get("correlation_id"), 64),
                            detail=f"{task_id} {len(staged['files'])} file(s)",
                            data={"task_id": task_id, **manifest_metadata(staged)})
        try:
            shutil.rmtree(scratch)
        except OSError as exc:
            return {"removed": False, "reason": f"error:{type(exc).__name__}"}
        out: Dict[str, Any] = {"removed": True, "path": f"{TASK_SCRATCH_DIR}/{task_id}"}
        if staged.get("files"):
            out["deliverables"] = len(staged["files"])
        return out

    async def deliver_invite(self, bot_id: str, proposal: Mapping[str, Any]) -> bool:
        """把 .ics 邀请写进该 Bot 自己的 files 目录并发给对方（通道 A 与通道 B 共用）。"""
        if self.sender is None or self.db is None:
            return False
        pid = _clean(proposal.get("proposal_id"), 64)
        record = self.db.get_proposal(pid) if pid else dict(proposal or {})
        chat = _clean(record.get("chat_ref"), 32)
        if not chat:
            chat = self.peer_chat_for_identity(bot_id, _clean(record.get("counterparty"), PEER_REF_MAX))
        if not chat:
            self._audit("ics", "invite_no_recipient", bot_id=bot_id, level="warn", proposal_id=pid,
                        detail="提案没有可发送的会话")
            return False
        zone = _clean(record.get("timezone"), 64) or "UTC"
        start = float(record.get("start_ts") or 0)
        end = float(record.get("end_ts") or start + DEFAULT_DURATION_MINUTES * 60.0)
        payload = dict(record.get("payload") or {})
        title = _clean(record.get("summary") or payload.get("title"), TITLE_MAX) or "POPOPX meeting"
        link = _clean(payload.get("call_link") or self.meeting_link(bot_id, pid), 2048)
        locale = self.locale_for(bot_id)
        event = {
            "uid": event_uid("ppx-agent", pid or str(int(start))),
            "summary": title,
            "start_ts": start,
            "end_ts": end,
            "description": _clean(payload.get("note") or translate("admin", locale, "agent_invite_note"), 1000),
            "location": _clean(payload.get("location") or link, 500),
            "url": link,
            "categories": ("POPOPX",),
        }
        try:
            path = write_ics(self.settings, bot_id, title, start, build_calendar([event], calendar_name="POPOPX"))
        except Exception as exc:  # noqa: BLE001 - 落盘失败就不发附件，诚实返回
            self._fail("write_ics", exc, bot_id=bot_id)
            return False
        if pid:
            try:
                self.db.update_proposal(pid, ics_path=str(path))
            except Exception as exc:  # noqa: BLE001 - 文件已在磁盘上，记账失败只留痕
                self._fail("ics_path", exc, bot_id=bot_id)
        caption = f"{title} · {slot_line(start, end, zone)}"
        if not await self._send(bot_id, chat, content={"type": "file", "text": caption}, file_path=str(path)):
            self._audit("ics", "invite_failed", bot_id=bot_id, level="warn", proposal_id=pid, chat_ref=chat,
                        detail="文件发送失败")
            return False
        self._counts["ics"] += 1
        self._audit("ics", "invite_sent", bot_id=bot_id, proposal_id=pid, chat_ref=chat, detail=path.name)
        return True

    def meeting_link(self, bot_id: str, proposal_id: str) -> str:
        """会议地址：配了 ``meeting_base_url`` 才给，且永远带路径段，绝不给裸域名。"""
        base = _clean(self.settings.meeting_base_url, 512)
        if not base:
            return ""
        room = _clean(proposal_id, 64) or secrets.token_urlsafe(9)
        room = re.sub(r"[^A-Za-z0-9_.-]", "-", room)
        return f"{base.rstrip('/')}/{room}"

    # --------------------------------------------------------------- 通道 A
    async def handle_a2a(
        self,
        bot_id: str,
        text: str,
        *,
        chat_ref: str = "",
        config: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """处理一条 ``::POPOPX_A2A::`` 帧。未配对的对端只留审计，不进状态机。"""
        identity = self.identity_for_peer(bot_id, chat_ref)
        if not identity:
            self._audit(
                "a2a",
                "unpaired_frame",
                bot_id=bot_id,
                level="warn",
                chat_ref=chat_ref,
                negotiation_id=_clean(peek_negotiation_id(text), 64),
                detail="对端未配对，帧已忽略",
            )
            return {"handled": False, "reason": "unpaired", "negotiation_id": "", "reply": ""}
        row = self.preferences.load(bot_id)
        rounds = int(min(12, max(1, _number(dict(row.get("negotiation") or {}).get("rounds"), 6))))
        self.negotiator.max_rounds = rounds
        result = await self.negotiator.inbound(
            bot_id,
            text,
            peer_identity=identity,
            owner_tz=self.zone_for(bot_id, row),
            label=self.peer_label(bot_id, identity),
        )
        out: Dict[str, Any] = {
            "handled": bool(result.get("handled")),
            "reason": _clean(result.get("reason"), 40),
            "negotiation_id": _clean(result.get("negotiation_id"), 64),
            "status": _clean(result.get("status"), 32),
            "reply": "",
        }
        if not out["handled"]:
            return out
        locale = self.locale_for(bot_id, row)
        proposal = result.get("proposal")
        if isinstance(proposal, Mapping) and proposal.get("proposal_id"):
            pid = str(proposal["proposal_id"])
            out["proposal_id"] = pid
            zone = _clean(proposal.get("timezone"), 64) or self.zone_for(bot_id, row)
            peer = self.peer_label(bot_id, identity)
            summary = proposal_summary(peer, {"owner_text": slot_line(
                float(proposal.get("start_ts") or 0), float(proposal.get("end_ts") or 0), zone)}, tz=zone)
            pushed = await self.push_proposal_card(
                bot_id, pid, title=_clean(summary, TITLE_MAX), peer=peer, zone=zone, locale=locale
            )
            if pushed:
                out["reply"] = await self.compose(
                    "negotiation_converged",
                    {
                        "peer": peer,
                        "start": wall_text(float(proposal.get("start_ts") or 0), zone),
                        "duration": int(proposal.get("duration_minutes") or DEFAULT_DURATION_MINUTES),
                    },
                    locale,
                )
        elif out["status"] in ("rejected", "aborted"):
            out["reply"] = await self.compose(
                "negotiation_failed",
                {"peer": self.peer_label(bot_id, identity), "reason": out["reason"] or out["status"]},
                locale,
            )
        return out

    # --------------------------------------------------------------- 通道 C
    def schedule_endpoint(
        self,
        bot_id: str,
        *,
        free_slots: Any = None,
        config: Optional[Mapping[str, Any]] = None,
    ) -> ScheduleNegotiator:
        """本 Bot 的日程协商端点：身份/时区与通道 A 同源，签名钥由 A2A 主密钥派生。

        每次调用就地新建：协议状态全部在账本里（协商行 + nonce 表），端点无内存态，
        因此运行时、后台路由与自检看到的是同一个状态机。
        """
        if self.db is None:
            raise ScheduleError("no_ledger", "日程协商需要账本")
        row = self.preferences.load(bot_id)
        negotiation = dict(row.get("negotiation") or {})
        rounds = int(min(12, max(1, _number(negotiation.get("rounds"), 6))))
        return ScheduleNegotiator(
            self.db,
            bot_id,
            self.settings.ensure_a2a_secret(),
            identity=self.identity_for(bot_id),
            base_timezone=self.zone_for(bot_id, row),
            free_slots=free_slots,
            clock=self.clock,
            max_rounds=rounds,
        )

    async def _push_schedule_card(self, bot_id: str, card_text: str) -> bool:
        """共识确认卡片只发主人会话：没有 ``owner_chat`` 就留审计，绝不发给对端。"""
        chat = self.owner_chat(bot_id)
        if not chat:
            self._audit(
                "schedule",
                "card_not_pushed",
                bot_id=bot_id,
                level="warn",
                detail="未配置主人会话（owner_chat），日程确认卡片无处可发",
            )
            return False
        if not await self._send(bot_id, chat, card_text):
            return False
        self._counts["cards"] += 1
        self._audit("schedule", "card_pushed", bot_id=bot_id, chat_ref=chat, detail="日程确认卡片已发")
        return True

    async def handle_schedule(
        self,
        bot_id: str,
        text: str,
        *,
        chat_ref: str = "",
        config: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """处理一条 ``::POPOPX_SCHEDULE::`` 帧。

        空闲表总是**现读**（主人侧偏好 + Mac Node 掩码忙表），所以还价与首次提议
        用的是同一刻的真实空档；回发帧送给配对会话，确认卡片只送主人。
        """
        empty = {"handled": False, "reason": "", "negotiation_id": "", "status": "", "reply": ""}
        if self.db is None:
            return {**empty, "reason": "no_ledger"}
        identity = self.identity_for_peer(bot_id, chat_ref)
        if not identity:
            self._audit(
                "schedule",
                "unpaired_frame",
                bot_id=bot_id,
                level="warn",
                chat_ref=chat_ref,
                detail="对端未配对，日程帧已忽略",
            )
            return {**empty, "reason": "unpaired"}
        row = self.preferences.load(bot_id)
        zone = self.zone_for(bot_id, row)
        prefetched: List[Dict[str, Any]] = []
        try:
            slots = await self.free_slots(bot_id, {"timezone": zone, "window_days": 14}, prefs=row)
            prefetched = [dict(item) for item in slots.slots]
        except Exception as exc:  # noqa: BLE001 - 空档读不到就按「暂无空档」继续协商
            self._fail("schedule_free_slots", exc, bot_id=bot_id)
        try:
            endpoint = self.schedule_endpoint(bot_id, free_slots=prefetched, config=config)
            result = endpoint.handle_frame(text)
        except ScheduleError as exc:
            self._audit(
                "schedule",
                "frame_rejected",
                bot_id=bot_id,
                level="warn",
                chat_ref=chat_ref,
                detail=f"{exc.code}: {_clean(exc.message, 200)}",
            )
            return {**empty, "handled": True, "reason": exc.code}
        record = dict(result.get("negotiation") or {})
        negotiation_id = _clean(record.get("negotiation_id"), 64)
        out = {
            "handled": True,
            "reason": "",
            "negotiation_id": negotiation_id,
            "status": _clean(result.get("status"), 32),
            "reply": "",
        }
        reply_frame = str(result.get("reply_frame") or "")
        if reply_frame:
            chat = self.peer_chat_for_identity(bot_id, identity)
            if chat and await self._send(bot_id, chat, reply_frame):
                self._counts["a2a"] += 1
                self._audit(
                    "schedule",
                    "frame_sent",
                    bot_id=bot_id,
                    chat_ref=chat,
                    negotiation_id=negotiation_id,
                    data={"status": out["status"]},
                )
            else:
                out["reason"] = "undeliverable"
                self._audit(
                    "schedule",
                    "frame_undeliverable",
                    bot_id=bot_id,
                    level="warn",
                    chat_ref=chat,
                    negotiation_id=negotiation_id,
                    detail="回发帧没有可用的会话引用",
                )
        card_text = str(result.get("card_text") or "")
        if card_text:
            await self._push_schedule_card(bot_id, card_text)
        return out

    async def _close_schedule_card(
        self, bot_id: str, record: Mapping[str, Any], *, approved: bool
    ) -> bool:
        """把主人那张确认卡片就地改成终态：双方签名是否到齐如实写进标题。"""
        chat = self.owner_chat(bot_id)
        card_id = _clean(record.get("card_id"), 64)
        if not chat or not card_id:
            return False
        status = str(record.get("status") or "")
        if not approved:
            title = "日程协商已拒绝"
        elif status == "confirmed":
            title = "日程已确认（双方签名齐备）"
        else:
            title = "已签名，等待对方确认"
        slot = record.get("agreed_slot") if isinstance(record.get("agreed_slot"), Mapping) else {}
        zone = _clean(record.get("owner_timezone"), 64) or "UTC"
        fields: List[Dict[str, Any]] = [
            {"k": "对方", "v": _clean(record.get("peer_label") or record.get("peer_identity"), 80)},
        ]
        if slot.get("start") and slot.get("end"):
            start, end = float(slot["start"]), float(slot["end"])
            fields.extend(
                [
                    {"k": "时间", "v": slot_line(start, end, zone)},
                    {"k": "UTC", "v": f"{iso_utc(start)} – {iso_utc(end)}"},
                ]
            )
        fields.append({"k": "状态", "v": status or "-"})
        try:
            frame = status_card({"id": card_id, "fields": fields}, title=title)
        except Exception as exc:  # noqa: BLE001 - 改不了卡片不影响协议状态
            self._fail("schedule_status_card", exc, bot_id=bot_id)
            return False
        return await self._send(bot_id, chat, frame)

    async def handle_schedule_callback(
        self, bot_id: str, kind: str, ref: str, *, chat_ref: str = ""
    ) -> str:
        """主人点确认/拒绝：本侧落 Ed25519 签名并把 ``confirmed`` 帧回给对端。

        成功路径返回空串——卡片会就地改成终态，不再冒一条重复气泡。
        """
        if self.db is None:
            return ""
        record = self.db.get_schedule_negotiation(bot_id, ref)
        if record is None:
            self._audit(
                "schedule",
                "callback_unknown",
                bot_id=bot_id,
                level="warn",
                chat_ref=chat_ref,
                negotiation_id=_clean(ref, 64),
                detail="回执指向不存在或不属于本 Bot 的日程协商",
            )
            return ""
        if kind == CALLBACK_ALT or str(record.get("status")) != "consensus_reached":
            self._audit(
                "schedule",
                "callback_stale",
                bot_id=bot_id,
                level="warn",
                chat_ref=chat_ref,
                negotiation_id=_clean(ref, 64),
                detail=f"{kind} {record.get('status')}",
            )
            return ""
        approved = kind == CALLBACK_APPROVE
        try:
            outcome = self.schedule_endpoint(bot_id).approve(ref, approve=approved)
        except ScheduleError as exc:
            self._audit(
                "schedule",
                "approval_failed",
                bot_id=bot_id,
                level="warn",
                chat_ref=chat_ref,
                negotiation_id=_clean(ref, 64),
                detail=exc.code,
            )
            return ""
        self._counts["approvals"] += 1
        settled = dict(outcome.get("negotiation") or record)
        self._audit(
            "schedule",
            "owner_confirmed" if approved else "owner_declined",
            bot_id=bot_id,
            chat_ref=chat_ref,
            negotiation_id=_clean(ref, 64),
            data={"status": settled.get("status", ""), "approved": approved},
        )
        frame = str(outcome.get("frame") or "")
        if frame:
            peer_chat = self.peer_chat_for_identity(
                bot_id, str(record.get("peer_identity") or "")
            )
            if peer_chat and await self._send(bot_id, peer_chat, frame):
                self._counts["a2a"] += 1
            else:
                self._audit(
                    "schedule",
                    "frame_undeliverable",
                    bot_id=bot_id,
                    level="warn",
                    negotiation_id=_clean(ref, 64),
                    detail="签名帧没有可用的对端会话",
                )
        await self._close_schedule_card(bot_id, settled, approved=approved)
        return ""

    async def start_negotiation(
        self,
        bot_id: str,
        peer_identity: str,
        *,
        owner_slots: Sequence[Any] = (),
        duration_minutes: int = DEFAULT_DURATION_MINUTES,
        owner_tz: str = "",
        peer_tz: str = "",
        window: Sequence[float] = (),
        label: str = "",
        timezone: str = "",
        days: int = 0,
    ) -> Dict[str, Any]:
        """主人授权后主动起手（控制台「发起协商」与 ``calendar.propose_create`` 共用）。"""
        row = self.preferences.load(bot_id)
        negotiation = dict(row.get("negotiation") or {})
        zone = _clean(owner_tz or timezone, 64) or self.zone_for(bot_id, row)
        self.negotiator.max_rounds = int(min(12, max(1, _number(negotiation.get("rounds"), 6))))
        if not owner_slots:
            # 起手必须带自己的掩码空档：现算一次，绝不用编的。
            result = await self.free_slots(
                bot_id,
                {"timezone": zone, "duration_minutes": duration_minutes, "window_days": days or 0},
                prefs=row,
            )
            owner_slots = self.masked_slots(result, timezone=zone, limit=DEFAULT_MAX_SLOTS)
            if not owner_slots:
                return {"negotiation_id": "", "frame": "", "status": "no_slots", "reason": result.reason or "no_slots"}
        pair = [float(value) for value in tuple(window or ()) if str(value).strip() != ""]
        if len(pair) != 2:
            span = int(min(30, max(1, _number(negotiation.get("window_days") or days, DEFAULT_WINDOW_DAYS))))
            now = float(self.clock())
            pair = [now, now + span * 86400.0]
        identity = self.identity_for(bot_id)
        self.negotiator.set_identity(bot_id, identity)
        # SMP 地址里有 ``@``，a2a 的 id 字符集不允许：对端一律走 wire 形态。
        peer_row = self.peer(bot_id, peer_identity)
        wire = peer_row.wire if peer_row is not None else wire_identity(peer_identity)
        if not wire:
            return {"negotiation_id": "", "frame": "", "status": "no_peer", "reason": "empty_peer"}
        return await self.negotiator.start(
            bot_id,
            wire,
            owner_slots=list(owner_slots or []),
            duration_minutes=_minutes(duration_minutes, DEFAULT_DURATION_MINUTES),
            owner_tz=zone,
            peer_tz=_clean(peer_tz, 64),
            window=(pair[0], pair[1]),
            label=_clean(label or self.peer_label(bot_id, peer_identity), 80),
            owner_identity=identity,
        )

    def expire_schedules(self) -> int:
        """日程协商的 TTL 收尾：过期行改 ``expired`` 并留事件；nonce 表顺带清理。"""
        if self.db is None:
            return 0
        now = float(self.clock())
        bots = {
            str(record.get("bot_id") or "")
            for record in self.db.list_schedule_negotiations(None, limit=500)
            if record.get("status") in SCHEDULE_ACTIVE_STATUSES
            and float(record.get("expires_at") or 0.0) > 0
            and float(record.get("expires_at") or 0.0) <= now
        }
        expired = 0
        for bot_id in sorted(bots):
            try:
                expired += int(self.schedule_endpoint(bot_id).tick().get("expired") or 0)
            except Exception as exc:  # noqa: BLE001 - 单个 Bot 收尾失败不挡其它 Bot
                self._fail("expire_schedules", exc, bot_id=bot_id)
        try:
            self.db.prune_schedule_nonces(now - 30 * 24 * 3600)
        except Exception as exc:  # noqa: BLE001
            self._fail("prune_schedule_nonces", exc)
        return expired

    async def expire(self) -> Dict[str, int]:
        """卡片与会话的 TTL 收尾：提案与协商分开计数。"""
        out = {"proposals": 0, "negotiations": 0, "schedules": 0}
        if self.db is not None:
            try:
                out["proposals"] = int(self.db.expire_proposals())
            except Exception as exc:  # noqa: BLE001
                self._fail("expire_proposals", exc)
            try:
                out["schedules"] = int(self.expire_schedules())
            except Exception as exc:  # noqa: BLE001
                self._fail("expire_schedules", exc)
        try:
            out["negotiations"] = int(await self.negotiator.expire_all())
        except Exception as exc:  # noqa: BLE001
            self._fail("expire_negotiations", exc)
        return out

    async def tick(self, context: Any = None) -> Dict[str, Any]:
        """插件的 ``on_tick`` 入口：卡片过期与会话过期各归各。"""
        out = await self.expire()
        out["handled"] = self._counts["handled"]
        return out

    # ----------------------------------------------------------- 通道 B 桥
    def _guest_availability(self, bot_id: str, text: str, zone_name: str) -> Awaitable[List[Dict[str, Any]]]:
        """访客门户要空档：走同一条掩码链路，只给 ``free`` 时段。"""

        async def run() -> List[Dict[str, Any]]:
            row = self.preferences.load(bot_id)
            zone = _clean(zone_name, 64) or self.zone_for(bot_id, row)
            result = await self.free_slots(bot_id, {"timezone": zone, "window_days": 3}, prefs=row)
            return [dict(item) for item in result.slots]

        return run()

    def _guest_card(self, bot_id: str, proposal: Dict[str, Any]) -> bool:
        """``card_pusher`` 是同步调的，而发送是异步的：有循环就跨线程投递，没有就自己跑一次。"""
        pid = _clean(proposal.get("proposal_id"), 64)
        frame = _clean(dict(proposal.get("payload") or {}).get("card_text"), 8192)
        chat = self.owner_chat(bot_id)
        if not frame or not chat:
            self._audit("card", "guest_card_dropped", bot_id=bot_id, level="warn", proposal_id=pid,
                        detail="缺少卡片帧或主人会话")
            return False
        loop = self._loop
        if loop is not None and loop.is_running():
            try:
                return bool(asyncio.run_coroutine_threadsafe(self._send(bot_id, chat, frame), loop).result(timeout=10.0))
            except Exception as exc:  # noqa: BLE001
                self._fail("guest_card", exc, bot_id=bot_id)
                return False
        try:
            return bool(asyncio.run(self._send(bot_id, chat, frame)))
        except Exception as exc:  # noqa: BLE001
            self._fail("guest_card", exc, bot_id=bot_id)
            return False

    # ------------------------------------------------------------- 状态出口
    def status(self) -> Dict[str, Any]:
        return {
            "plugin_id": PLUGIN_ID,
            "counts": dict(self._counts),
            "needle": dict(self.needle.status() or {}),
            "mac_node": dict(self.node.status() or {}),
            "reasoner": dict(self.reasoner.status() or {}),
            "peers": {
                bot_id: [peer.as_dict() for peer in sorted(table.values(), key=lambda row: row.identity)]
                for bot_id, table in sorted(self._peers.items())
            },
            "im_bridge": self._im_bridge.stats() if self._im_bridge is not None else {},
            "errors": list(self.errors[-10:]),
        }

    def bot_status(self, bot_id: str) -> Dict[str, Any]:
        row = self.preferences.load(bot_id)
        return {
            "bot_id": bot_id,
            "enabled": bool(self.config_for(bot_id)["enabled"]),
            "owner_chat": self.owner_chat(bot_id),
            "locale": self.locale_for(bot_id, row),
            "timezone": self.zone_for(bot_id, row),
            "execution": self.execution_profile(bot_id),
            "preferences": self.preferences.summary(bot_id),
            "peers": [peer.as_dict() for peer in sorted(self.load_peers(bot_id).values(), key=lambda row: row.identity)],
            "proposals": self.db.proposal_stats(bot_id) if self.db is not None else {},
            "negotiations": self.db.negotiation_stats(bot_id) if self.db is not None else {},
            "links": self.db.link_stats(bot_id) if self.db is not None else {},
            "tasks": self.db.task_stats(bot_id) if self.db is not None else {},
            "task_cards": sorted(self._task_cards),
        }

    # ---------------------------------------------------------------- 记账
    def _audit(self, stage: str, event: str, **kwargs: Any) -> None:
        if self.db is None:
            return
        try:
            self.db.log_negotiation(stage, event, **kwargs)
        except Exception as exc:  # noqa: BLE001 - 审计失败不能反噬业务
            self._fail("audit", exc)

    def _fail(self, where: str, exc: BaseException, *, bot_id: str = "") -> None:
        self._counts["errors"] += 1
        entry: Dict[str, Any] = {"at": now_iso(), "where": where, "error": f"{type(exc).__name__}: {str(exc)[:200]}"}
        if bot_id:
            entry["bot_id"] = bot_id
        self.errors.append(entry)
        del self.errors[:-20]
        log.debug("替身机器人 %s 失败：%s", where, entry["error"])


# ------------------------------------------------------------------ 纯函数
def _span(slot: Mapping[str, Any], duration: int) -> Tuple[float, float]:
    start = float(slot.get("start") or 0)
    end = float(slot.get("end") or (start + duration * 60.0))
    if end <= start:
        return start, start + duration * 60.0
    return start, min(end, start + duration * 60.0)


def _attendees(raw: Any) -> List[str]:
    """同行人只认 ``@<id>`` / ``#<id>`` 这一种形状，别的都不算目的地。"""
    if isinstance(raw, str):
        items: Sequence[Any] = re.split(r"[,;、\s]+", raw)
    elif isinstance(raw, (list, tuple)):
        items = list(raw)
    else:
        items = []
    out: List[str] = []
    for item in items:
        value = _clean(item, 32)
        if value and value not in out:
            out.append(value)
    return out[:8]


def summarize_workspace_file(
    settings: Settings,
    bot_id: str,
    ref: str,
    *,
    max_items: int = 6,
    allowed_paths: Sequence[str] = (),
    granted_paths: Sequence[str] = (),
) -> Dict[str, Any]:
    """只读该 Bot 自己 ``files`` 目录里的纯文本文件，路径逃逸一律拒绝。

    抽取层的 ``workspace_summarize_file`` 桩刻意「只声明引用、不打开文件」；真正读文件
    的是这里，所以路径必须自己收敛，不能相信上游给的形状。

    ``allowed_paths`` 非空时只允许落在这些目录下的文件；为空时保留「只准读自己的
    ``files`` 根」这一隐式白名单。``granted_paths`` 是调用方已经消费过的一次性批准，
    只用于重新执行同一条被拦下的读取。
    """
    paths = BotPaths.for_bot(settings, bot_id)
    root = paths.files_dir
    if not root.is_dir():
        return {"ok": False, "reason": "no_dir", "available": []}
    raw_ref = _clean(ref, 1024)
    name = Path(raw_ref).name
    allow = [str(item) for item in allowed_paths or () if str(item).strip()]
    grants = [str(item) for item in granted_paths or () if str(item).strip()]
    available = [sanitize_untrusted_text(item.name, max_chars=80)
                 for item in sorted(root.glob("*")) if item.is_file()][:8]
    picked: Optional[Path] = None
    if allow and raw_ref:
        # 配置了显式白名单时，引用可以是绝对路径或相对 Bot 根；是否放行由随后的
        # 策略判定回答，读取动作绝不会发生在策略判定之前。
        candidate = Path(raw_ref)
        if not candidate.is_absolute():
            candidate = paths.root / candidate
        if candidate.is_file():
            picked = candidate
    if picked is None and name:
        candidate = root / name
        if candidate.is_file():
            picked = candidate
    elif picked is None and not raw_ref:
        newest = sorted((item for item in root.glob("*") if item.is_file()), key=lambda p: p.stat().st_mtime, reverse=True)
        picked = newest[0] if newest else None
    if picked is None:
        return {"ok": False, "reason": "not_found", "available": available}
    resolved = picked.resolve()
    if allow:
        if not (path_allowed(allow, resolved, base_dir=root) or path_allowed(grants, resolved, base_dir=root)):
            return {
                "ok": False,
                "reason": "policy",
                "path": str(resolved),
                "file_name": sanitize_untrusted_text(resolved.name, max_chars=120),
                "allowlist": allow[:8],
                "available": available,
            }
    elif root.resolve() not in resolved.parents:
        return {"ok": False, "reason": "escaped", "available": available}
    if resolved.suffix.lower() not in SUMMARY_SUFFIXES:
        return {"ok": False, "reason": "binary", "file_name": resolved.name, "available": available}
    size = resolved.stat().st_size
    if size <= 0 or size > MAX_SUMMARY_BYTES:
        return {"ok": False, "reason": "size", "file_name": resolved.name, "available": available}
    try:
        body = resolved.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {"ok": False, "reason": "unreadable", "file_name": resolved.name, "available": available}
    content = [line.strip() for line in body.splitlines() if line.strip()]
    bullets = re.compile(r"^(?:[-*+]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+|>\s+|- )")
    headline = next((line for line in content if not line.startswith(("#", "-", "*", ">"))), "")
    if not headline:
        headline = next((line.lstrip("# ").strip() for line in content if line.lstrip("# ").strip()), "")
    actions: List[str] = []
    for line in content:
        if not bullets.match(line):
            continue
        item = re.sub(r"^[#>*\-\s\d.)\[\]]+", "", line).strip()
        if item and item not in actions:
            actions.append(sanitize_untrusted_text(item, max_chars=160))
        if len(actions) >= max_items:
            break
    return {
        "ok": True,
        "path": str(resolved),
        "file_name": sanitize_untrusted_text(resolved.name, max_chars=120),
        "kind": sanitize_untrusted_text(resolved.suffix.lstrip(".").lower(), max_chars=16) or "text",
        "headline": sanitize_untrusted_text(headline, max_chars=280),
        "actions": actions,
        "items": len(actions),
        "size_bytes": size,
        "available": available,
    }


def write_ics(settings: Settings, bot_id: str, title: str, start_ts: float, calendar: str) -> Path:
    """把 .ics 落到该 Bot 自己的 ``files/invites`` 下（目录 0700、文件 0600）。"""
    directory = BotPaths.for_bot(settings, bot_id).files_dir / "invites"
    directory.mkdir(parents=True, exist_ok=True)
    try:
        directory.chmod(0o700)
    except OSError:
        pass
    path = directory / ics_filename(title, start_ts)
    path.write_text(calendar, encoding="utf-8")
    path.chmod(SECURE_FILE_MODE)
    return path


__all__ = [
    "AgentRuntime",
    "CARD_TTL_SECONDS",
    "DEFAULT_CONFIG",
    "ExecutionProfile",
    "GET_AVAILABILITY",
    "PLUGIN_ID",
    "PROPOSE_CANCEL",
    "PROPOSE_CREATE",
    "PROPOSE_RESCHEDULE",
    "Peer",
    "SUMMARIZE_FILE",
    "SlotResult",
    "TASK_REF_PREFIX",
    "TASK_SCRATCH_DIR",
    "TOOL_NAMES",
    "build_sender",
    "slot_line",
    "summarize_workspace_file",
    "task_result_summary",
    "task_scope",
    "write_ics",
]
