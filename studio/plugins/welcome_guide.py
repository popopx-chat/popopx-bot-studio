"""welcome_guide — 官方破冰引导插件（``welcome_guide_bot`` 预设的执行体）。

只做三件事：首次接入推一张三选一卡片、把选项变成一条本地化消息、把过期菜单
如实告诉主人。不调用任何 LLM、不写数据库、不写工作区；「阅后即焚」演示的倒计时
交给客户端（``/_send … ttl=N``），这里不伪造删除回执。

零留存靠两层：本插件自身不落任何正文；``log_retention`` 让网关对该 Bot 的
``message_logs`` 只记长度标记。因此消息正文不会进入 SQLite，也不会进入本插件的
内存（只保存菜单 id、会话引用、语种、过期时间与客户端公钥）。

卡片动作既认旧客户端的 ``::CB::ppxalt_<menu>.<option>``，也认新客户端的
``::POPOPX_AGENT_RCPT::v1::`` Ed25519 签名回执；公钥按菜单 TOFU 钉住，换钥即拒。
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional, Tuple

from app import welcome_guide as wg
from app.agent_task_cards import verify_agent_receipt
from app.bot_supervisor import parse_chat_ref
from app.i18n import normalize_locale
from app.plugin_manager import PASS, PluginContext, PluginResult, StudioPlugin
from app.security.opaque_invite_codec import OpaqueInviteError, encode_invite_link

log = logging.getLogger("popopx.studio.plugin.welcome_guide")

MAX_MENUS = 4096
MAX_WELCOMED = 20000
WELCOMED_TTL = 86400.0


def _clamp_int(value: Any, default: int, minimum: int, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(number, maximum))


class WelcomeGuidePlugin(StudioPlugin):
    """首触卡片 → 三选一 → 邀请码 / 阅后即焚 / 隐私图解。"""

    plugin_id = wg.PLUGIN_ID
    name = "欢迎引导 / Welcome Guide"
    version = "1.0.0"
    description = (
        "POPOPX 官方破冰机器人：首次接入推送 21 语种选择卡片，三条离线演示路径"
        "（专属邀请码、10 秒阅后即焚、无手机号隐私图解），零 LLM Key、零正文落库"
    )
    priority = 20
    scope = "message"
    capabilities = ("message.read", "message.reply")
    #: 启用时该 Bot 的消息正文只记长度标记（网关据此脱敏）。
    log_retention = "zero_retention"
    config_fields = [
        {"key": "enabled", "type": "bool", "label": "启用破冰引导"},
        {"key": "locale", "type": "text", "label": "界面语种（留空跟随 Bot 默认语种）"},
        {"key": "ttl_seconds", "type": "number", "label": "阅后即焚演示时长（5–60 秒）"},
        {"key": "welcome_once", "type": "bool", "label": "每个会话只自动欢迎一次"},
        {"key": "invite_enabled", "type": "bool", "label": "允许生成专属邀请码"},
        {"key": "menu_ttl_seconds", "type": "number", "label": "选择卡片有效期（60–86400 秒）"},
    ]
    default_config = {
        "enabled": False,
        "locale": "",
        "ttl_seconds": wg.BURN_TTL_SECONDS,
        "welcome_once": True,
        "invite_enabled": True,
        "menu_ttl_seconds": wg.DEFAULT_MENU_TTL_SECONDS,
    }

    def __init__(self) -> None:
        super().__init__()
        self._menus: Dict[str, Dict[str, Any]] = {}
        self._welcomed: Dict[Tuple[str, str], float] = {}

    # -------------------------------------------------------------- retention
    def log_retention_for(self, config: Any) -> str:
        return "zero_retention" if bool((config or {}).get("enabled")) else "full"

    # -------------------------------------------------------------- lifecycle
    async def on_load(self, context: PluginContext) -> None:
        log.info("[welcome_guide] 装载：等待首次接入事件")

    async def on_enable(self, context: PluginContext) -> None:
        log.info(
            "[welcome_guide] 启用：语种=%s 阅后即焚=%ss 每会话一次=%s",
            (context.config or {}).get("locale") or "跟随 Bot",
            _clamp_int((context.config or {}).get("ttl_seconds"), wg.BURN_TTL_SECONDS, 5, 60),
            (context.config or {}).get("welcome_once"),
        )

    async def on_disable(self, context: PluginContext) -> None:
        self._reset()

    async def on_unload(self) -> None:
        self._reset()

    def _reset(self) -> None:
        self._menus.clear()
        self._welcomed.clear()

    def health(self) -> Dict[str, Any]:
        base = super().health()
        base["menus"] = len(self._menus)
        base["welcomed"] = len(self._welcomed)
        base["pinned_signers"] = sum(1 for menu in self._menus.values() if menu.get("signer"))
        return base

    # ------------------------------------------------------------------ event
    async def on_event(self, event: Any, context: PluginContext) -> None:
        """``contactConnected``：新联系人建立直连后立刻推菜单（只推一次）。"""
        if str(getattr(event, "event_type", "") or "") != "contactConnected":
            return
        config = context.config or {}
        if not bool(config.get("enabled")):
            return
        bot_id = str(context.bot_id or "")
        chat_ref = str(getattr(event, "chat_ref", "") or "")
        if not bot_id or not chat_ref:
            return
        try:
            chat_type, chat_id = parse_chat_ref(chat_ref)
        except Exception:  # noqa: BLE001 - 非 @N/#N 的引用不是本插件的会话
            return
        if chat_type != "direct":
            return
        if not self._claim_welcome(bot_id, chat_ref, config):
            return
        locale = self._locale(context, bot_id)
        task_id = wg.menu_task_id()
        self._remember_menu(task_id, bot_id, chat_ref, locale, config)
        _, message = wg.welcome_menu(
            task_id=task_id,
            locale=locale,
            bot_name=self._bot_name(context, bot_id),
            ttl_seconds=self._ttl(config),
        )
        try:
            await context.services.send_text(
                bot_id, chat_type, chat_id, message, plugin_id=wg.PLUGIN_ID
            )
        except Exception:
            self._menus.pop(task_id, None)
            self._welcomed.pop((bot_id, chat_ref), None)
            raise

    # ---------------------------------------------------------------- message
    async def on_message(self, event: Any, context: PluginContext) -> PluginResult:
        config = context.config or {}
        if not bool(config.get("enabled")):
            return PASS
        text = str(getattr(event, "text", "") or "")
        chat_ref = str(getattr(event, "chat_ref", "") or "")
        chat_type = str(getattr(event, "chat_type", "") or "direct")
        bot_id = str(getattr(event, "bot_id", "") or context.bot_id or "")
        if not text.strip() or not chat_ref or not bot_id or chat_type == "group":
            return PASS

        receipt = wg.parse_menu_receipt(text)
        if receipt is not None:
            result = await self._handle_receipt(receipt, context, bot_id, chat_ref)
            return result or PASS

        parsed = wg.parse_menu_callback(text)
        if parsed is not None:
            task, option = parsed
            result = await self._handle_choice(task, option, context, bot_id, chat_ref)
            return result or PASS

        # 没有收到 contactConnected（CLI 版本差异、事件丢失）时，用第一条直聊补一张。
        if not self._claim_welcome(bot_id, chat_ref, config):
            return PASS
        locale = self._locale(context, bot_id)
        task_id = wg.menu_task_id()
        self._remember_menu(task_id, bot_id, chat_ref, locale, config)
        _, message = wg.welcome_menu(
            task_id=task_id,
            locale=locale,
            bot_name=self._bot_name(context, bot_id),
            ttl_seconds=self._ttl(config),
        )
        return PluginResult(
            handled=True,
            reply=message,
            status="welcome_guide:welcome",
            metadata={"task": task_id, "locale": locale, "retention": "zero_retention"},
        )

    async def _handle_receipt(
        self,
        receipt: Dict[str, str],
        context: PluginContext,
        bot_id: str,
        chat_ref: str,
    ) -> Optional[PluginResult]:
        task = receipt["task"]
        menu = self._menu_for(task)
        if menu is None:
            # 不存在的任务不回应（避免伪造回执被当成探针），交给 AgentRuntime 审计。
            return None
        if menu["bot_id"] != bot_id or menu["chat_ref"] != chat_ref:
            return None
        if not verify_agent_receipt(receipt):
            return None
        pinned = str(menu.get("signer") or "")
        if pinned and pinned != receipt["key"]:
            return None
        menu["signer"] = receipt["key"]
        return await self._deliver(
            option=receipt["choice"], task=task, menu=menu, context=context,
            bot_id=bot_id, chat_ref=chat_ref,
        )

    async def _handle_choice(
        self,
        task: str,
        option: str,
        context: PluginContext,
        bot_id: str,
        chat_ref: str,
    ) -> Optional[PluginResult]:
        menu = self._menu_for(task)
        if menu is None:
            return PluginResult(
                handled=True,
                reply=wg.menu_expired_text(self._locale(context, bot_id)),
                status="welcome_guide:expired",
                metadata={"task": task},
            )
        if menu["bot_id"] != bot_id or menu["chat_ref"] != chat_ref:
            return None
        return await self._deliver(
            option=option, task=task, menu=menu, context=context,
            bot_id=bot_id, chat_ref=chat_ref,
        )

    async def _deliver(
        self,
        *,
        option: str,
        task: str,
        menu: Dict[str, Any],
        context: PluginContext,
        bot_id: str,
        chat_ref: str,
    ) -> PluginResult:
        try:
            chat_type, chat_id = parse_chat_ref(chat_ref)
        except Exception as exc:  # noqa: BLE001
            self.last_error = f"会话引用非法：{exc}"[:300]
            return PluginResult(
                handled=True,
                status="welcome_guide:bad_ref",
                metadata={"task": task, "option": option},
            )
        locale = str(menu.get("locale") or self._locale(context, bot_id))
        config = context.config or {}
        ttl: Optional[int] = None
        if option == "demo_invite":
            if not bool(config.get("invite_enabled", True)):
                return PluginResult(
                    handled=True,
                    status="welcome_guide:invite_disabled",
                    metadata={"task": task, "option": option, "locale": locale},
                )
            message = wg.invite_message(locale=locale, link=self._invite_link(context, bot_id))
        elif option == "demo_burn":
            ttl = self._ttl(config)
            message = wg.burn_message(locale, ttl)
        else:
            message = wg.privacy_card(locale)
        delivered = await self._send(context, bot_id, chat_type, chat_id, message, ttl=ttl)
        return PluginResult(
            handled=True,
            status=f"welcome_guide:{option}",
            metadata={
                "task": task,
                "option": option,
                "locale": locale,
                "ttl": ttl or 0,
                "delivered": delivered,
            },
        )

    # ----------------------------------------------------------------- helpers
    async def _send(
        self,
        context: PluginContext,
        bot_id: str,
        chat_type: str,
        chat_id: int,
        text: str,
        *,
        ttl: Optional[int] = None,
    ) -> bool:
        try:
            await context.services.send_text(
                bot_id, chat_type, chat_id, text, plugin_id=wg.PLUGIN_ID, ttl=ttl
            )
            return True
        except Exception as exc:  # noqa: BLE001 - 发送失败只影响这一次演示
            self.errors += 1
            self.last_error = f"{type(exc).__name__}: {exc}"[:300]
            log.warning("[welcome_guide] 发送失败：%s", self.last_error)
            return False

    def _invite_link(self, context: PluginContext, bot_id: str) -> str:
        bot = context.db.get_bot(bot_id) if context.db is not None else None
        raw = str((bot or {}).get("permanent_link") or (bot or {}).get("contact_address") or "")
        if not raw:
            return ""
        try:
            return encode_invite_link(raw)
        except (OpaqueInviteError, ValueError):
            return ""

    def _claim_welcome(self, bot_id: str, chat_ref: str, config: Dict[str, Any]) -> bool:
        if not bool(config.get("welcome_once", True)):
            return True
        now = time.time()
        key = (bot_id, chat_ref)
        if self._welcomed.get(key, 0.0) > now:
            return False
        if len(self._welcomed) >= MAX_WELCOMED:
            for old_key, expiry in list(self._welcomed.items()):
                if expiry <= now:
                    self._welcomed.pop(old_key, None)
            if len(self._welcomed) >= MAX_WELCOMED:
                self._welcomed.clear()
        self._welcomed[key] = now + WELCOMED_TTL
        return True

    def _remember_menu(
        self,
        task_id: str,
        bot_id: str,
        chat_ref: str,
        locale: str,
        config: Dict[str, Any],
    ) -> None:
        now = time.time()
        for menu_id, record in list(self._menus.items()):
            if float(record.get("expires_at") or 0.0) <= now:
                self._menus.pop(menu_id, None)
        if len(self._menus) >= MAX_MENUS:
            oldest = min(self._menus, key=lambda item: float(self._menus[item]["expires_at"]))
            self._menus.pop(oldest, None)
        ttl = _clamp_int(config.get("menu_ttl_seconds"), wg.DEFAULT_MENU_TTL_SECONDS, 60, 86400)
        self._menus[task_id] = {
            "bot_id": bot_id,
            "chat_ref": chat_ref,
            "locale": locale,
            "expires_at": now + ttl,
            "signer": "",
        }

    def _menu_for(self, task_id: str) -> Optional[Dict[str, Any]]:
        menu = self._menus.get(task_id)
        if menu is None:
            return None
        if float(menu.get("expires_at") or 0.0) <= time.time():
            self._menus.pop(task_id, None)
            return None
        return menu

    def _ttl(self, config: Dict[str, Any]) -> int:
        return _clamp_int(config.get("ttl_seconds"), wg.BURN_TTL_SECONDS, 5, 60)

    def _locale(self, context: PluginContext, bot_id: str) -> str:
        picked = normalize_locale(str((context.config or {}).get("locale") or ""))
        if picked:
            return picked
        bot = context.db.get_bot(bot_id) if context.db is not None else None
        return normalize_locale(str((bot or {}).get("default_locale") or "")) or "en"

    def _bot_name(self, context: PluginContext, bot_id: str) -> str:
        bot = context.db.get_bot(bot_id) if context.db is not None else None
        name = str((bot or {}).get("display_name") or (bot or {}).get("name") or "").strip()
        return name or "POPOPX Welcome"


__all__ = ["WelcomeGuidePlugin"]
