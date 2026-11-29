"""``welcome_guide_bot`` 的卡片、文案与回执解析（纯函数，不碰网络也不落库）。

首次接入时给新联系人一张 ``popopx.agent.task.v1`` 的 ``choice`` 卡：新客户端读
第二行的原生 agent 帧，旧客户端读第一行 ECO 卡片的按钮。两条路径回执不同：

* 旧客户端：``::CB::ppxalt_<menu>.<demo_invite|demo_burn|demo_privacy>``；
* 新客户端：``::POPOPX_AGENT_RCPT::v1::<json>``，``decision=choose``、
  ``choice=<option>``、``task=<menu>``，附带 Ed25519 公钥与签名。

这里只做「形状 → 消息文本」的纯函数；菜单生命周期、签名钉住与发送在
:mod:`plugins.welcome_guide`。所有文案来自 :mod:`app.presets` 的 21 语种表，
占位符 ``{bot_name}`` / ``{ttl}`` 只由本模块填充。
"""

from __future__ import annotations

import secrets
from typing import Any, Dict, Mapping, Optional, Tuple

from . import eco_cards as eco
from . import presets
from .agent_task_cards import (
    is_agent_receipt_text,
    parse_agent_receipt,
    task_choice_card,
)
from .i18n import FALLBACK_LOCALE, normalize_locale

PLUGIN_ID = "welcome_guide"
PRESET_ID = "welcome_guide_bot"

OPTION_IDS: Tuple[str, ...] = ("demo_invite", "demo_burn", "demo_privacy")
BURN_TTL_SECONDS = 10
DEFAULT_MENU_TTL_SECONDS = 1800
MENU_PREFIX = "wg"
CALLBACK_KIND = eco.CALLBACK_ALT


def copy_for(locale: str) -> Mapping[str, str]:
    """取该语种的文案块；未知语种回落 ``en``（不猜测近似语言）。"""
    doc = presets.load_preset(PRESET_ID)
    resolved = normalize_locale(locale) or FALLBACK_LOCALE
    return doc["copy"].get(resolved) or doc["copy"][FALLBACK_LOCALE]


def menu_task_id() -> str:
    return f"{MENU_PREFIX}_{secrets.token_hex(6)}"


def is_menu_task_id(task_id: Any) -> bool:
    text = str(task_id or "")
    return text.startswith(MENU_PREFIX + "_") and 4 <= len(text) <= 64


def menu_task(task_id: str) -> Dict[str, Any]:
    """选择卡对应的任务骨架；不写任务表，只在内存里活到菜单过期。"""
    return {
        "id": task_id,
        "status": "awaiting_user",
        "outcome": "",
        "retention_mode": "zero_retention",
    }


def welcome_menu(
    *, task_id: str, locale: str, bot_name: str, ttl_seconds: int = BURN_TTL_SECONDS
) -> Tuple[Dict[str, Any], str]:
    """首次接入的欢迎选择卡，返回 ``(card, 消息文本)``。"""
    block = copy_for(locale)
    body = presets.fill_copy(block["welcome_body"], {"bot_name": bot_name})
    options = [
        {"id": OPTION_IDS[0], "label": block["option_invite"]},
        {
            "id": OPTION_IDS[1],
            "label": presets.fill_copy(block["option_burn"], {"ttl": int(ttl_seconds)}),
        },
        {"id": OPTION_IDS[2], "label": block["option_privacy"]},
    ]
    return task_choice_card(
        menu_task(task_id),
        title=block["welcome_title"],
        body=body,
        question=block["welcome_question"],
        options=options,
        visible_text=body,
    )


def invite_message(*, locale: str, link: str) -> str:
    """一键邀请码卡片；没有永久地址时如实说明，绝不临时编一个链接。"""
    block = copy_for(locale)
    if not link:
        card = eco.build_card(
            eco.new_card_id("ppxwg"), block["invite_title"], body=block["invite_missing"]
        )
        return eco.frame_service_card(card, visible_text=block["invite_missing"])
    body = block["invite_body"]
    hint = {"k": block["invite_label_how"], "v": block["invite_hint"]}
    if len(link) <= eco.EcoLimits.field_value_chars:
        fields = [{"k": block["invite_label_link"], "v": link, "mono": True}, hint]
        card = eco.build_card(eco.new_card_id("ppxwg"), block["invite_title"], body=body, fields=fields)
        return eco.frame_service_card(card, visible_text=body)
    if len(link) + len(body) <= eco.EcoLimits.card_body_chars:
        card = eco.build_card(
            eco.new_card_id("ppxwg"),
            block["invite_title"],
            body=body + "\n" + link,
            fields=[hint],
        )
        return eco.frame_service_card(card, visible_text=body)
    if len(link) <= eco.EcoLimits.card_body_chars:
        card = eco.build_card(
            eco.new_card_id("ppxwg"), block["invite_title"], body=link, fields=[hint]
        )
        return eco.frame_service_card(card, visible_text=block["invite_title"])
    # 极端长地址塞不进任何卡片字段：宁可退回纯文本，也不截断密钥。
    return link


def burn_message(locale: str, ttl_seconds: int = BURN_TTL_SECONDS) -> str:
    return presets.fill_copy(copy_for(locale)["burn_text"], {"ttl": int(ttl_seconds)})


def privacy_card(locale: str) -> str:
    block = copy_for(locale)
    fields = [
        {"k": block["privacy_label_classic"], "v": block["privacy_value_classic"]},
        {"k": block["privacy_label_popopx"], "v": block["privacy_value_popopx"]},
        {"k": block["privacy_label_why"], "v": block["privacy_value_why"]},
    ]
    card = eco.build_card(
        eco.new_card_id("ppxwg"),
        block["privacy_title"],
        body=block["privacy_body"],
        fields=fields,
    )
    return eco.frame_service_card(card, visible_text=block["privacy_body"])


def menu_expired_text(locale: str) -> str:
    return copy_for(locale)["menu_expired"]


def parse_menu_callback(text: Any) -> Optional[Tuple[str, str]]:
    """``::CB::ppxalt_<menu>.<option>`` → ``(menu, option)``；其它回执返回 ``None``。"""
    parsed = eco.parse_callback(text)
    if not parsed or parsed[0] != CALLBACK_KIND:
        return None
    menu, dot, option = parsed[1].partition(".")
    if not dot or option not in OPTION_IDS or not is_menu_task_id(menu):
        return None
    return menu, option


def parse_menu_receipt(text: Any) -> Optional[Dict[str, str]]:
    """签名回执里 ``choose`` 的是本插件的三个选项之一；其它回执不认领。"""
    if not is_agent_receipt_text(text):
        return None
    receipt = parse_agent_receipt(text)
    if receipt is None or receipt["decision"] != "choose":
        return None
    if receipt["choice"] not in OPTION_IDS or not is_menu_task_id(receipt["task"]):
        return None
    return receipt


__all__ = [
    "BURN_TTL_SECONDS",
    "CALLBACK_KIND",
    "DEFAULT_MENU_TTL_SECONDS",
    "MENU_PREFIX",
    "OPTION_IDS",
    "PLUGIN_ID",
    "PRESET_ID",
    "burn_message",
    "copy_for",
    "invite_message",
    "is_menu_task_id",
    "menu_expired_text",
    "menu_task",
    "menu_task_id",
    "parse_menu_callback",
    "parse_menu_receipt",
    "privacy_card",
    "welcome_menu",
]
