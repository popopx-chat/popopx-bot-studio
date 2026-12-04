"""``python3 -m app.selftest_welcome``：``welcome_guide_bot`` 预设与破冰引导的自检。

分组键名 ``presets`` 由编排层注册进 :data:`app.selftest.SELF_TEST_GROUPS`；也可以单独跑。
本仓的用例全部落在 ``app/selftest*.py``（由 ``python3 -m app.main --self-test`` 调度），
所以本组也放这里，而不是另起一套没有调度入口的 pytest 目录。

本组钉住的产品承诺，任何一条退化都应该在这里红掉：

* 预设文件是白名单：``zero_retention`` / ``read_only`` / ``llm:none`` / 回环网络逐字必须
  等于契约值；改一个策略字段、少一个语种、多一个未知键、多一个占位符都必须被拒绝；
* 21 语种文案键集与占位符完全对齐，``en``/``zh-Hans``/``zh-Hant``/``ar``/``ko``/``pt-BR``
  六种重点语言的欢迎语互不相同；
* 三条离线演示走真实插件总线：首触卡片的三个按钮、``::CB::ppxalt_<menu>.<option>``
  回执、``demo_burn`` 的 ``ttl``、``demo_invite`` 的不可逆邀请链接、``demo_privacy``
  的三字段图解卡；全程没有 LLM Key、没有网络；
* 新客户端的 Ed25519 签名回执可用，篡改签名、换钥重签、给陌生任务发回执都不认领；
* ``zero_retention`` 在网关落库层生效：入站/出站 ``message_logs.text`` 只剩长度标记，
  同一个网关上的普通 Bot 仍按原文记录（对照组），证明脱敏是「按 Bot」而不是全局吞掉。
"""

from __future__ import annotations

import base64
import copy
import json
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import presets
from . import welcome_guide as wg
from .agent_task_cards import (
    AGENT_MARKER,
    AGENT_RECEIPT_MARKER,
    AGENT_RECEIPT_SCHEMA,
    AGENT_SCHEMA_VERSION,
    canonical_receipt_body,
)
from .eco_cards import CALLBACK_PREFIX, ECO_MARKER, decode_message
from .gateway import BotGateway
from .i18n import LOCALES
from .main import CoreServices
from .plugin_manager import PluginManager, retention_log_text
from .rule_engine import InboundMessage, RuleEngine
from .router_engine import RouterEngine
from .security.opaque_invite_codec import decode_invite_link
from .selftest import ROOT, Harness, RecordingServices, RecordingSupervisor, SelfTest
from .ws_protocol import CLIWebSocketClient, NormalizedEvent, cmd_send_message

GROUP = "presets"

#: 重点对齐的六种语言；每种欢迎语必须彼此不同，不能靠复制 `en` 混过去。
EMPHASIS = ("en", "zh-Hans", "zh-Hant", "ar", "ko", "pt-BR")
PHONE = "13800000000"
PHONE_OTHER = "13900000000"
INVITE_ADDRESS = "https://smp1.example.invalid/a#contact-key-7f3c9d2e"

_AGENT_LINE = AGENT_MARKER + AGENT_SCHEMA_VERSION + "::"


# ------------------------------------------------------------------ helpers
def _eco_line(message: str) -> str:
    for line in str(message).splitlines():
        if line.startswith(ECO_MARKER):
            return line
    return ""


def _agent_line(message: str) -> str:
    for line in str(message).splitlines():
        if line.startswith(AGENT_MARKER):
            return line
    return ""


def _card(message: str) -> Optional[Dict[str, Any]]:
    decoded = decode_message(_eco_line(message))
    return decoded["frame"] if decoded else None


def _agent(message: str) -> Optional[Dict[str, Any]]:
    line = _agent_line(message)
    if not line.startswith(_AGENT_LINE):
        return None
    try:
        payload = json.loads(line[len(_AGENT_LINE):])
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _handle(
    h: Harness, mgr: PluginManager, bot_id: str, text: str, *,
    chat_ref: str = "@77", chat_type: str = "direct",
) -> Optional[Tuple[str, Any]]:
    """派发一条消息，返回第一个真正接手的 ``(plugin_id, result)``。"""
    event = InboundMessage(
        bot_id=bot_id, text=text, chat_ref=chat_ref, chat_type=chat_type,
        sender="u77", sender_name="新用户",
    )

    async def run() -> Optional[Tuple[str, Any]]:
        for plugin_id, result in await mgr.handle_message(event, bot_id=bot_id):
            if result.handled:
                return plugin_id, result
        return None

    return h.async_run(run)


def _send(h: Harness, mgr: PluginManager, bot_id: str, *, event: str = "contactConnected",
          chat_ref: str = "@77") -> None:
    frame = NormalizedEvent(event_type=event, chat_ref=chat_ref, text="已连接")
    h.async_run(mgr.handle_event, frame, bot_id=bot_id)


def _keypair():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.generate()
    raw = key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return key, base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _receipt(key, task: str, choice: str, *, at: str = "2026-11-29T10:00:00Z") -> str:
    public = _public_key(key)
    body = {
        "at": at,
        "choice": choice,
        "decision": "choose",
        "key": public,
        "task": task,
    }
    signature = key.sign(canonical_receipt_body(body))
    body["sig"] = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
    return AGENT_RECEIPT_MARKER + AGENT_SCHEMA_VERSION + "::" + json.dumps(
        {"schema": AGENT_RECEIPT_SCHEMA, **body}, separators=(",", ":")
    )


def _public_key(key) -> str:
    from cryptography.hazmat.primitives import serialization

    raw = key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


# --------------------------------------------------------------- 1. preset
def _preset_document(t: SelfTest) -> Dict[str, Any]:
    path = presets.PRESETS_DIR / "welcome_guide_bot.json"
    t.check("预设文件在仓库内", path.is_file(), str(path))
    doc = presets.load_preset("welcome_guide_bot")
    t.eq("预设 schema", doc["schema"], presets.PRESET_SCHEMA)
    t.eq("预设 id", doc["id"], "welcome_guide_bot")
    t.eq("预设版本是正整数", (isinstance(doc["version"], int), doc["version"]), (True, 1))
    t.eq("内置预设清单", presets.BUILTIN_PRESETS, ("welcome_guide_bot",))
    t.eq("策略逐字等于契约", dict(doc["policy"]), presets.POLICY_VALUES)
    t.eq("策略红线：零留存", doc["policy"]["retention_mode"], "zero_retention")
    t.eq("策略红线：离线无 LLM", doc["policy"]["llm"], "none")
    t.eq("策略红线：只读沙盒", doc["policy"]["sandbox"], "read_only")
    t.eq("Bot 默认开自动接受", doc["bot"]["auto_accept"], True)
    t.eq("Bot 不收匿名连接", doc["bot"]["accept_incognito"], False)
    t.eq("Bot 不启用商业地址", doc["bot"]["business_address"], False)
    entry = doc["plugins"][0]
    t.eq("插件 id", entry["id"], wg.PLUGIN_ID)
    t.eq("预设启用插件", entry["config"]["enabled"], True)
    t.eq("预设即开即用：ttl=10", entry["config"]["ttl_seconds"], wg.BURN_TTL_SECONDS)
    t.eq("预设即开即用：菜单 30 分钟", entry["config"]["menu_ttl_seconds"],
         wg.DEFAULT_MENU_TTL_SECONDS)
    t.eq("插件配置键与白名单一致", tuple(sorted(entry["config"])), tuple(sorted(presets.PLUGIN_CONFIG_KEYS)))
    t.eq("预设不含任何 LLM Key 字段",
         [key for key in entry["config"] if "key" in key or "token" in key], [])
    t.eq("文案语种数量", len(doc["copy"]), len(LOCALES))
    t.eq("文案语种集合", set(doc["copy"]), set(LOCALES))
    summaries = [row for row in presets.list_presets() if row["id"] == "welcome_guide_bot"]
    t.eq("预设列表能列出本预设", len(summaries), 1)
    summary = summaries[0] if summaries else {}
    t.eq("列表摘要无错误", summary.get("error"), "")
    t.eq("列表摘要语种数", summary.get("locales"), 21)
    t.eq("列表摘要留存", summary.get("retention_mode"), "zero_retention")
    t.eq("列表摘要插件", summary.get("plugins"), ["welcome_guide"])
    return doc


def _preset_rejects(t: SelfTest, doc: Dict[str, Any]) -> None:
    """每一处改动都白名单外：预设不能变成绕过红线的后门。"""

    def bad(mutate: Callable[[Dict[str, Any]], None]) -> Dict[str, Any]:
        clone = copy.deepcopy(doc)
        mutate(clone)
        return clone

    t.raises("改留存模式被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["policy"].update(retention_mode="full")))
    t.raises("改沙盒模式被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["policy"].update(sandbox="read_write")))
    t.raises("开 LLM 被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["policy"].update(llm="openai")))
    t.raises("开非回环网络被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["policy"].update(network="public")))
    t.raises("允许写工作区被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["policy"].update(workspace_writes=True)))
    t.raises("少一个语种被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["copy"].pop("ar")))
    t.raises("多一个未知语种被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["copy"].update(vi=copy.deepcopy(d["copy"]["en"]))))
    t.raises("正文丢占位符被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["copy"]["en"].update(welcome_body="no placeholder here")))
    t.raises("多一个未知占位符被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["copy"]["zh-Hans"].update(welcome_title="{bot_name} {unknown}")))
    t.raises("语种里混入外语被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["copy"]["ru"].update(option_invite=d["copy"]["zh-Hans"]["option_invite"])))
    t.raises("标题超长被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["copy"]["en"].update(welcome_title="x" * 121)))
    t.raises("ttl 越界被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["plugins"][0]["config"].update(ttl_seconds=61)))
    t.raises("插件配置未知键被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["plugins"][0]["config"].update(api_key="sk-nope")))
    t.raises("启用商业地址被拒绝", presets.PresetError, presets.validate_preset,
             bad(lambda d: d["bot"].update(business_address=True)))
    t.raises("预设 id 路径穿越被拒绝", presets.PresetError, presets.load_preset, "../etc/passwd")
    t.raises("不存在的预设被拒绝", presets.PresetError, presets.load_preset, "no_such_preset")


# ------------------------------------------------------------------ 2. copy
def _copy_blocks(t: SelfTest, doc: Dict[str, Any]) -> None:
    baseline = doc["copy"]["en"]
    for locale in LOCALES:
        block = wg.copy_for(locale)
        t.eq(f"{locale} 文案取自预设", dict(block), dict(doc["copy"][locale]))
        missing = [key for key in presets.COPY_LIMITS if key not in block]
        t.eq(f"{locale} 文案键齐备", missing, [])
        leftovers = [
            key for key, value in block.items()
            if re.search(r"\{[a-z_]+\}", presets.fill_copy(
                value, {"bot_name": "x", "ttl": 10}))
        ]
        t.eq(f"{locale} 占位符都能填满", leftovers, [])
    t.eq("未知语种回落 en", dict(wg.copy_for("vi")), dict(baseline))
    t.eq("空语种回落 en", dict(wg.copy_for("")), dict(baseline))
    greetings = {locale: doc["copy"][locale]["welcome_greeting"] for locale in EMPHASIS}
    t.eq("六种重点语言欢迎语互不相同", len(set(greetings.values())), len(EMPHASIS))
    titles = {locale: doc["copy"][locale]["welcome_title"] for locale in EMPHASIS}
    t.eq("六种重点语言标题互不相同", len(set(titles.values())), len(EMPHASIS))
    t.check("中文简体欢迎语含中文", re.search(r"[\u4e00-\u9fff]", greetings["zh-Hans"]) is not None,
            greetings["zh-Hans"])
    t.check("阿拉伯语欢迎语含阿拉伯字母", re.search(r"[\u0600-\u06ff]", greetings["ar"]) is not None,
            greetings["ar"])
    t.check("韩语欢迎语含谚文", re.search(r"[\uac00-\ud7af]", greetings["ko"]) is not None,
            greetings["ko"])
    t.eq("zh-Hans 与 zh-Hant 不是同一句话", greetings["zh-Hans"] != greetings["zh-Hant"], True)


# ------------------------------------------------------------------ 3. cards
def _menus(t: SelfTest) -> None:
    for locale in LOCALES:
        task = wg.menu_task_id()
        t.check(f"{locale} 菜单任务号合法", wg.is_menu_task_id(task), task)
        card, message = wg.welcome_menu(
            task_id=task, locale=locale, bot_name="POPOPX Welcome", ttl_seconds=10
        )
        t.eq(f"{locale} 卡片是新建卡", card.get("v"), "standard")
        t.check(f"{locale} ECO 帧是单 token 无空格", " " not in _eco_line(message),
                _eco_line(message)[:80])
        t.check(f"{locale} agent 帧是单行", "\n" not in _agent_line(message), "")
        frame = _card(message)
        t.check(f"{locale} ECO 帧可解析", frame is not None, message[:80])
        agent = _agent(message)
        t.check(f"{locale} 原生 agent 帧可解析", agent is not None, message[-80:])
        if frame is None or agent is None:
            continue
        t.eq(f"{locale} agent schema", agent.get("schema"), "popopx.agent.task.v1")
        t.eq(f"{locale} agent 任务号一致", agent.get("task"), task)
        t.eq(f"{locale} agent 卡片类型", agent.get("kind"), "choice")
        t.eq(f"{locale} agent 待决策状态", agent.get("status"), "awaiting_approval")
        t.eq(f"{locale} agent 标零留存", agent.get("retention"), "zero")
        choices = agent.get("choices") or []
        t.eq(f"{locale} 三个一键入口", [item.get("id") for item in choices], list(wg.OPTION_IDS))
        actions = (frame.get("card") or {}).get("actions") or []
        t.eq(f"{locale} 三个按钮", len(actions), 3)
        payloads = [str(action.get("payload") or "") for action in actions]
        t.eq(
            f"{locale} 按钮回执是 ppxalt 且指向本菜单",
            [wg.parse_menu_callback(CALLBACK_PREFIX + payload) for payload in payloads],
            [(task, option) for option in wg.OPTION_IDS],
        )
        burn_label = choices[1].get("label", "") if len(choices) > 1 else ""
        t.contains(f"{locale} 阅后即焚按钮写了时长", burn_label, "10")
        body = str((frame.get("card") or {}).get("body") or "")
        t.contains(f"{locale} 正文点了 Bot 名字", body, "POPOPX Welcome")
        t.check(f"{locale} 正文没有残留占位符", "{" not in body, body[:80])


def _option_cards(t: SelfTest) -> None:
    link = wg.invite_message(locale="zh-Hans", link="")
    t.contains("无永久地址时如实说明", link, wg.copy_for("zh-Hans")["invite_missing"])
    t.eq("无永久地址不编造链接", "popopx.chat/i/v1" in link, False)

    privacy = wg.privacy_card("en")
    privacy_card = (_card(privacy) or {}).get("card") or {}
    t.check("隐私卡可解析", bool(privacy_card), privacy[:80])
    fields = privacy_card.get("fields") or []
    t.eq("隐私卡三个对照字段", len(fields), 3)
    t.eq("隐私卡字段名不重复", len({field.get("k") for field in fields}), 3)
    t.contains("隐私卡讲单向队列", json.dumps(fields, ensure_ascii=False), "one-way queue")
    t.eq("隐私卡不带 agent 帧", _agent(privacy), None)

    burn = wg.burn_message("en", 7)
    t.contains("阅后即焚文案填了时长", burn, "7")
    t.contains("阅后即焚文案讲的是消失", burn, "disappears")
    t.eq("过期提示来自文案表", wg.menu_expired_text("ko"), wg.copy_for("ko")["menu_expired"])
    t.ne("过期提示随语种变化", wg.menu_expired_text("ko"), wg.menu_expired_text("en"))


# --------------------------------------------------------------- 4. parsing
def _parsing(t: SelfTest) -> None:
    task = wg.menu_task_id()
    for option in wg.OPTION_IDS:
        token = CALLBACK_PREFIX + f"ppxalt_{task}.{option}"
        t.eq(f"回执 {option} 被认出", wg.parse_menu_callback(token), (task, option))
    t.eq("非 ppxalt 回执不认领",
         wg.parse_menu_callback(CALLBACK_PREFIX + f"ppxok_{task}"), None)
    t.eq("未知选项不认领",
         wg.parse_menu_callback(CALLBACK_PREFIX + f"ppxalt_{task}.demo_evil"), None)
    t.eq("缺选项分隔符不认领",
         wg.parse_menu_callback(CALLBACK_PREFIX + f"ppxalt_{task}"), None)
    t.eq("陌生任务前缀不认领",
         wg.parse_menu_callback(CALLBACK_PREFIX + "ppxalt_evil_123.demo_burn"), None)
    t.eq("普通文本不是回执", wg.parse_menu_callback("你好"), None)
    t.eq("分组消息里的回执不是整行", wg.parse_menu_callback("请点击 " + CALLBACK_PREFIX + "ppxalt_x"), None)
    t.eq("菜单任务号有长度上限", wg.is_menu_task_id("wg_" + "a" * 62), False)

    key, _ = _keypair()
    choose = json.loads(_receipt(key, task, "demo_burn").split("::v1::", 1)[1])
    t.eq("签名回执形状可解析", wg.parse_menu_receipt(_receipt(key, task, "demo_burn")),
         {key_: choose[key_] for key_ in ("task", "decision", "choice", "at", "key", "sig")})
    t.eq("approve 回执不认领", wg.parse_menu_receipt(
        _receipt(key, task, "").replace('"decision":"choose"', '"decision":"approve"')), None)
    t.eq("陌生选项回执不认领", wg.parse_menu_receipt(_receipt(key, task, "demo_evil")), None)
    t.eq("陌生任务回执不认领", wg.parse_menu_receipt(_receipt(key, "task_x", "demo_burn")), None)
    t.eq("普通文本不是签名回执", wg.parse_menu_receipt("::POPOPX_AGENT::v1::{}"), None)


# --------------------------------------------------------------- 5. apply
def _apply_preset(t: SelfTest, h: Harness) -> str:
    db = h.database("wg_apply")
    applied = presets.apply_preset(
        db, "welcome_guide_bot", name="wgtemp", port=5374, locale="ko",
        welcome_text="Hi {bot_name}!",
    )
    bot = applied["bot"]
    t.eq("落地 Bot 名称", bot["name"], "wgtemp")
    t.eq("落地 Bot 显示名", bot["display_name"], "POPOPX Welcome")
    t.eq("落地 Bot 是 draft", bot["status"], "draft")
    t.eq("落地 Bot 语种", bot["default_locale"], "ko")
    t.eq("落地 Bot 欢迎语已填充", bot["welcome_text"], "Hi POPOPX Welcome!")
    t.eq("落地 Bot 自动接受", bot["auto_accept"], 1)
    t.eq("落地 Bot 不收匿名", bot["accept_incognito"], 0)
    t.eq("落地 Bot 非商业地址", bot["business_address"], 0)
    t.eq("落地回执带版本", (applied["preset"], applied["version"]), ("welcome_guide_bot", 1))
    t.eq("落地回执带语向", applied["i18n"], {
        "locale": "ko", "direction": "ltr", "welcome_text": "Hi POPOPX Welcome!",
    })
    row = db.get_plugin_config("welcome_guide", bot_id=bot["id"])
    t.check("插件配置已写入账本", row is not None, "missing")
    t.eq("插件已按预设启用", row["enabled"] if row else None, 1)
    t.eq("插件 ttl 写入账本", row["config"].get("ttl_seconds") if row else None, 10)

    rtl = presets.apply_preset(db, "welcome_guide_bot", name="wgrtl", port=5375, locale="ar")
    t.eq("阿拉伯语 Bot 是 RTL", rtl["i18n"]["direction"], "rtl")
    t.check("阿拉伯语欢迎语是阿拉伯文",
            re.search(r"[\u0600-\u06ff]", rtl["bot"]["welcome_text"]) is not None,
            rtl["bot"]["welcome_text"][:60])

    before = len(db.list_bots())
    t.raises("重名预设被拒绝", presets.PresetError, presets.apply_preset,
             db, "welcome_guide_bot", name="wgtemp", port=5376)
    t.eq("重名失败不留半个 Bot", len(db.list_bots()), before)
    t.raises("占用端口被拒绝", presets.PresetError, presets.apply_preset,
             db, "welcome_guide_bot", name="wgport", port=5374)
    t.raises("非法语种被拒绝", presets.PresetError, presets.apply_preset,
             db, "welcome_guide_bot", name="wglocale", port=5377, locale="vi")
    t.raises("非法名称被拒绝", presets.PresetError, presets.apply_preset,
             db, "welcome_guide_bot", name="BAD NAME", port=5378)
    return bot["id"]


# --------------------------------------------------------------- 6. plugin
def _plugin_run(t: SelfTest, h: Harness) -> None:
    db = h.database("wg_plugin")
    applied = presets.apply_preset(
        db, "welcome_guide_bot", name="wgbot", port=5380, locale="zh-Hans"
    )
    bot = applied["bot"]["id"]
    db.update_bot(bot, permanent_link=INVITE_ADDRESS)
    other = db.create_bot("wgplain", 5381)["id"]
    services = RecordingServices(bots=[bot, other])
    mgr = PluginManager(db, services, plugins_dir=ROOT / "plugins", tick_interval=5.0)
    t.eq("插件装载成功", h.async_run(mgr.load_async).get("welcome_guide"), "ready")
    t.eq("启用前不参与派发", [plugin.plugin_id for plugin in mgr.ordered(bot)], [])
    h.async_run(mgr.update_config, "welcome_guide", {"enabled": True}, bot_id=bot, enabled=True)
    t.eq("启用后参与派发", [plugin.plugin_id for plugin in mgr.ordered(bot)], ["welcome_guide"])

    _send(h, mgr, bot)
    t.eq("首次接入自动推一条卡片", len(services.sends), 1)
    first = services.sends[-1]
    t.eq("欢迎卡片走单聊", (first["chat_type"], first["chat_id"]), ("direct", 77))
    t.eq("欢迎卡片署名插件", first["plugin_id"], "welcome_guide")
    frame, agent = _card(first["text"]), _agent(first["text"])
    t.check("欢迎卡片是原生 choice", agent is not None and agent.get("kind") == "choice",
            str(agent)[:120])
    task = str((agent or {}).get("task") or "")
    t.check("欢迎卡片任务号可回执", wg.is_menu_task_id(task), task)
    t.eq("欢迎卡片零留存标记", (agent or {}).get("retention"), "zero")
    _send(h, mgr, bot)
    t.eq("同一会话不重复欢迎", len(services.sends), 1)

    t.eq("陌生 Bot 的 ppxalt 不认领",
         _handle(h, mgr, other, CALLBACK_PREFIX + f"ppxalt_{task}.demo_burn"), None)

    deliver = _handle(h, mgr, bot, CALLBACK_PREFIX + f"ppxalt_{task}.demo_burn")
    t.check("阅后即焚回执被认领", deliver is not None, "未认领")
    t.eq("阅后即焚状态", deliver[1].status if deliver else "", "welcome_guide:demo_burn")
    sent = services.sends[-1]
    t.eq("阅后即焚带 ttl=10", sent["ttl"], 10)
    t.contains("阅后即焚文案写了 10 秒", sent["text"], "10")

    deliver = _handle(h, mgr, bot, CALLBACK_PREFIX + f"ppxalt_{task}.demo_invite")
    t.eq("邀请码状态", deliver[1].status if deliver else "", "welcome_guide:demo_invite")
    invite = services.sends[-1]
    t.eq("邀请码不是阅后即焚", invite["ttl"], None)
    t.contains("邀请码是不可逆链接", invite["text"], "https://popopx.chat/i/v1/")
    t.eq("邀请链接不含节点域名", "example.invalid" in invite["text"], False)
    t.check("邀请链接可解回永久地址",
            INVITE_ADDRESS in [decode_invite_link(part) for part in
                               re.findall(r"https://popopx\.chat/i/v1/[A-Za-z0-9_-]+", invite["text"])],
            invite["text"][:160])

    deliver = _handle(h, mgr, bot, CALLBACK_PREFIX + f"ppxalt_{task}.demo_privacy")
    t.eq("隐私图解状态", deliver[1].status if deliver else "", "welcome_guide:demo_privacy")
    privacy = services.sends[-1]
    t.eq("隐私图解不带 ttl", privacy["ttl"], None)
    t.eq("隐私图解是三字段卡",
         len(((_card(privacy["text"]) or {}).get("card") or {}).get("fields") or []), 3)

    t.eq("跨会话点按钮不认领",
         _handle(h, mgr, bot, CALLBACK_PREFIX + f"ppxalt_{task}.demo_burn", chat_ref="@78"), None)

    plugin = mgr.get("welcome_guide")
    plugin._menus[task]["expires_at"] = time.time() - 1
    expired = _handle(h, mgr, bot, CALLBACK_PREFIX + f"ppxalt_{task}.demo_burn")
    t.check("过期菜单提示主人重开", expired is not None, "未认领")
    t.eq("过期提示文案", expired[1].reply if expired else "", wg.menu_expired_text("zh-Hans"))
    t.eq("过期菜单不再发送", len(services.sends), 4)

    fallback = _handle(h, mgr, bot, "你好", chat_ref="@90")
    t.check("首条消息兜底欢迎", fallback is not None, "未兜底")
    t.eq("兜底状态", fallback[1].status if fallback else "", "welcome_guide:welcome")
    t.check("兜底卡片也是 choice",
            _agent(fallback[1].reply if fallback else "") is not None, "无 agent 行")

    t.eq("群聊消息不接管", _handle(h, mgr, bot, "你好", chat_ref="#42", chat_type="group"), None)
    t.eq("空白消息不接管", _handle(h, mgr, bot, "   ", chat_ref="@91"), None)


# --------------------------------------------------------------- 7. receipts
def _receipts(t: SelfTest, h: Harness) -> None:
    db = h.database("wg_receipt")
    applied = presets.apply_preset(
        db, "welcome_guide_bot", name="wgreceipt", port=5382, locale="en"
    )
    bot = applied["bot"]["id"]
    services = RecordingServices(bots=[bot])
    mgr = PluginManager(db, services, plugins_dir=ROOT / "plugins", tick_interval=5.0)
    h.async_run(mgr.load_async)
    h.async_run(mgr.update_config, "welcome_guide", {"enabled": True}, bot_id=bot, enabled=True)

    _send(h, mgr, bot, chat_ref="@80")
    menu = str((_agent(services.sends[-1]["text"]) or {}).get("task") or "")

    key, _ = _keypair()
    good = _handle(h, mgr, bot, _receipt(key, menu, "demo_privacy"), chat_ref="@80")
    t.check("合法签名回执被认领", good is not None, "未认领")
    t.eq("签名回执走隐私图解", good[1].status if good else "", "welcome_guide:demo_privacy")
    t.eq("签名回执后公钥已钉住", mgr.get("welcome_guide")._menus[menu]["signer"], _public_key(key))

    tampered = _receipt(key, menu, "demo_burn")
    tampered = tampered[:-4] + ("AAAA" if not tampered.endswith("AAAA") else "BBBB")
    before = len(services.sends)
    t.eq("篡改签名不认领", _handle(h, mgr, bot, tampered, chat_ref="@80"), None)
    t.eq("篡改签名不发送", len(services.sends), before)

    other_key, _ = _keypair()
    t.eq("换钥重签不认领",
         _handle(h, mgr, bot, _receipt(other_key, menu, "demo_burn"), chat_ref="@80"), None)
    t.eq("换钥重签不发送", len(services.sends), before)

    t.eq("陌生任务的签名回执不认领",
         _handle(h, mgr, bot, _receipt(key, "wg_000000000000", "demo_burn"), chat_ref="@80"), None)

    _send(h, mgr, bot, chat_ref="@81")
    menu2 = str((_agent(services.sends[-1]["text"]) or {}).get("task") or "")
    t.eq("其他会话的签名回执不认领",
         _handle(h, mgr, bot, _receipt(key, menu2, "demo_burn"), chat_ref="@82"), None)
    still = _handle(h, mgr, bot, _receipt(key, menu2, "demo_burn"), chat_ref="@81")
    t.check("本会话签名回执仍可用", still is not None, "未认领")


# --------------------------------------------------------------- 8. retention
def _retention(t: SelfTest, h: Harness) -> None:
    t.eq("零留存脱敏只留长度", retention_log_text("手机号 13800000000", "zero_retention"),
         "[zero-retention] body withheld (15 chars)")
    t.eq("全文模式原样返回", retention_log_text("手机号 13800000000", "full"),
         "手机号 13800000000")
    t.eq("全文模式截断到 2000", len(retention_log_text("x" * 2500, "full")), 2000)

    db = h.database("wg_retention")
    applied = presets.apply_preset(
        db, "welcome_guide_bot", name="wgzero", port=5383, locale="zh-Hans"
    )
    bot = applied["bot"]["id"]
    control = db.create_bot("wgcontrol", 5384)["id"]
    services = CoreServices(RecordingSupervisor(), db, None)  # gateway 后装
    mgr = PluginManager(db, services, plugins_dir=ROOT / "plugins", tick_interval=5.0)
    h.async_run(mgr.load_async)
    stub = RecordingSupervisor()
    settings = h.settings()
    gateway = BotGateway(
        settings, db, stub, RuleEngine(db, bot_name="WG"), RouterEngine(db, bot_name="WG"), mgr
    )
    mgr.services = CoreServices(stub, db, gateway)
    h.async_run(mgr.update_config, "welcome_guide", {"enabled": True}, bot_id=bot, enabled=True)

    t.eq("预设 Bot 走零留存", mgr.log_retention(bot), "zero_retention")
    t.eq("普通 Bot 不脱敏", mgr.log_retention(control), "full")

    event = NormalizedEvent(
        event_type="newChatItems", direction="in", chat_type="direct", chat_ref="@95",
        sender="u95", sender_name="陌生人", text=f"我的手机号 {PHONE}", ts=time.time(),
    )
    h.async_run(gateway.process, bot, event)
    rows = db.recent_logs(bot, limit=20)
    t.check("零留存 Bot 已有入库日志", len(rows) >= 1, str(len(rows)))
    bodies = [str(row["text"] or "") for row in rows]
    t.eq("入站正文没有落库", [body for body in bodies if PHONE in body], [])
    t.check("入站正文只剩长度标记",
            all(body.startswith("[zero-retention] body withheld (") for body in bodies if body),
            str(bodies)[:200])
    t.check("长度标记带真实字符数",
            any(f"({len(f'我的手机号 {PHONE}')} chars)" in body for body in bodies),
            str(bodies)[:200])

    other_event = NormalizedEvent(
        event_type="newChatItems", direction="in", chat_type="direct", chat_ref="@96",
        sender="u96", sender_name="对照", text=f"我的手机号 {PHONE_OTHER}", ts=time.time(),
    )
    h.async_run(gateway.process, control, other_event)
    control_bodies = [str(row["text"] or "") for row in db.recent_logs(control, limit=20)]
    t.check("对照 Bot 正文按原文入库",
            any(PHONE_OTHER in body for body in control_bodies), str(control_bodies)[:160])
    t.eq("对照 Bot 不进零留存标记",
         [body for body in control_bodies if body.startswith("[zero-retention]")], [])

    stub.fail = "CLI 掉线"
    failed = h.async_run(
        gateway.process, bot,
        NormalizedEvent(event_type="newChatItems", direction="in", chat_type="direct",
                        chat_ref="@97", sender="u97", text=f"再发一次 {PHONE}", ts=time.time()),
    )
    t.eq("发送失败也不吞消息", failed.status, "plugin_handled")
    error_rows = [row for row in db.recent_logs(bot, limit=10) if row["status"] == "error"]
    t.eq("失败日志同样脱敏",
         [row["text"] for row in error_rows if PHONE in str(row["text"] or "")], [])
    stub.fail = ""

    h.async_run(mgr.set_enabled, "welcome_guide", False)
    t.eq("停用后恢复全文", mgr.log_retention(bot), "full")


# ------------------------------------------------------------------ 9. ttl
def _ttl(t: SelfTest, h: Harness) -> None:
    t.contains("CLI 发送命令带 ttl", cmd_send_message("direct", 7, text="hi", ttl=10),
               " ttl=10 json ")
    t.eq("无 ttl 时不写该参数", "ttl=" in cmd_send_message("direct", 7, text="hi"), False)
    t.eq("ttl=0 视为不阅后即焚", "ttl=" in cmd_send_message("direct", 7, text="hi", ttl=0), False)

    seen: Dict[str, str] = {}

    async def fake_request(cmd: str, *, timeout: Optional[float] = None) -> Dict[str, Any]:
        seen["cmd"] = cmd
        return {"type": "response"}

    client = object.__new__(CLIWebSocketClient)
    client.request = fake_request  # type: ignore[assignment]
    h.async_run(client.send_text, "direct", 7, "hi", ttl=10)
    t.contains("客户端把 ttl 送进命令行", seen.get("cmd", ""), " ttl=10 json ")

    db = h.database("wg_ttl")
    stub = RecordingSupervisor()
    services = CoreServices(stub, db, None)
    h.async_run(services.send_text, "bot_x", "direct", 7, "hi", ttl=10)
    t.eq("服务面把 ttl 交给监督器", stub.sends[-1]["ttl"], 10)
    t.eq("服务面同时落脱敏日志", db.recent_logs("bot_x", limit=1)[0]["text"], "hi")


# ------------------------------------------------------------------ 10. API
def _api(t: SelfTest, h: Harness) -> None:
    from . import open_api as open_api_module

    listeners_before = len(open_api_module._webhook_listeners)
    stack = h.stack(tag="wgapi")
    h.async_run(stack.plugins.load_async)
    client, _ = h.client(stack)
    try:
        _api_flow(t, h, stack, client)
    finally:
        # create_app 每次都会给 Open API 挂一条审计监听器；本组不测 webhook，
        # 用完就摘掉，免得后面的 open_api 组看到「自检遗留监听器」。
        del open_api_module._webhook_listeners[listeners_before:]


def _api_flow(t: SelfTest, h: Harness, stack: Any, client: Any) -> None:
    listing = client.get("/api/admin/presets", headers=h.auth())
    t.eq("预设列表接口状态", listing.status_code, 200)
    payload = listing.json()
    t.eq("预设列表接口 ok", payload.get("ok"), True)
    rows = [row for row in payload.get("presets") or [] if row.get("id") == "welcome_guide_bot"]
    t.eq("接口列出破冰预设", len(rows), 1)
    t.eq("接口摘要语种数", (rows[0] if rows else {}).get("locales"), 21)

    created = client.post(
        "/api/admin/bots",
        headers=h.auth(),
        json={"preset": "welcome_guide_bot", "name": "wgapi", "default_locale": "ko",
              "start": False},
    )
    t.eq("按预设建 Bot 成功", created.status_code, 200)
    data = created.json()
    t.eq("响应标预设", data.get("preset"), "welcome_guide_bot")
    t.eq("响应带版本", data.get("version"), 1)
    t.eq("响应语种", (data.get("i18n") or {}).get("locale"), "ko")
    t.eq("Bot 名称", (data.get("bot") or {}).get("name"), "wgapi")
    t.eq("Bot 仍是 draft", (data.get("bot") or {}).get("status"), "draft")
    bot_id = str((data.get("bot") or {}).get("id") or "")
    t.eq("插件在运行时已启用", stack.plugins.get("welcome_guide").enabled, True)
    t.eq("插件配置按 Bot 落库",
         stack.db.get_plugin_config("welcome_guide", bot_id=bot_id)["enabled"], 1)

    duplicate = client.post(
        "/api/admin/bots", headers=h.auth(),
        json={"preset": "welcome_guide_bot", "name": "wgapi", "start": False},
    )
    t.eq("重名返回 400", duplicate.status_code, 400)
    t.eq("重名错误封套", duplicate.json().get("ok"), False)
    unknown = client.post(
        "/api/admin/bots", headers=h.auth(),
        json={"preset": "no_such_preset", "name": "wgnone", "start": False},
    )
    t.eq("未知预设返回 400", unknown.status_code, 400)
    bad_locale = client.post(
        "/api/admin/bots", headers=h.auth(),
        json={"preset": "welcome_guide_bot", "name": "wgvi", "default_locale": "vi",
              "start": False},
    )
    t.eq("非法语种返回 400", bad_locale.status_code, 400)
    t.eq("非法语种不落 Bot", stack.db.get_bot_by_name("wgvi"), None)


# ------------------------------------------------------------------- group
def group_presets(test: SelfTest, h: Harness) -> None:
    t = test
    doc = _preset_document(t)
    _preset_rejects(t, doc)
    _copy_blocks(t, doc)
    _menus(t)
    _option_cards(t)
    _parsing(t)
    _apply_preset(t, h)
    _plugin_run(t, h)
    _receipts(t, h)
    _retention(t, h)
    _ttl(t, h)
    _api(t, h)


GROUPS: Dict[str, Callable[[SelfTest, Harness], None]] = {
    GROUP: group_presets,
}


def main() -> int:
    """单独跑本组：``python3 -m app.selftest_welcome``。"""
    import sys

    only = [arg for arg in sys.argv[1:] if arg in GROUPS] or list(GROUPS)
    test = SelfTest(only=only)
    harness = Harness(test)
    started = time.time()
    try:
        for name in only:
            before_a, before_f = test.assertions, test.failures
            test.section(name)
            print(f"[group] {name}", flush=True)
            try:
                GROUPS[name](test, harness)
            except Exception as exc:  # noqa: BLE001 - 分组异常必须显式失败，不能吞
                test.failures += 1
                test.problems.append(f"FAIL [{name}] 分组异常 {type(exc).__name__}: {exc}")
                print(f"  FAIL [{name}] 分组异常 {type(exc).__name__}: {exc}", flush=True)
            test.per_group[name] = (test.assertions - before_a, test.failures - before_f)
            print(f"[group] {name}: 断言 {test.per_group[name][0]} 条，失败 {test.per_group[name][1]} 条", flush=True)
    finally:
        harness.close()
    print()
    for name, (count, failed) in test.per_group.items():
        print(f"  {name:22} {count:4} 条  {failed:3} 失败  {'ok' if failed == 0 else 'FAIL'}")
    print(f"合计 {test.assertions} 条断言，{len(only)}/{len(GROUPS)} 组，{test.failures} 条失败，"
          f"用时 {time.time() - started:.1f}s")
    if test.problems:
        print("\n".join(test.problems[:80]))
    return 0 if test.failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
