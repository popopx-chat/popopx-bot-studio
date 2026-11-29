"""``popopx.studio.preset.v1`` 预设模板：加载、严格校验与一次落地。

预设只是一个 JSON 文件：Bot 的默认字段、策略红线、插件配置和 21 语种文案。
校验刻意写成白名单——策略字段必须逐字等于契约值，插件配置不许出现未知键，
文案必须与基准 ``en`` 键集/占位符完全一致。这样「预设」不会变成绕过零留存或
只绑回环红线的后门。

``apply_preset`` 只写账本（bot 行 + 每 Bot 插件配置），不启动 CLI 进程；调用方
（HTTP 层）负责用 ``supervisor.pick_free_port()`` 选端口并在需要时启动。失败时
刚建的行会被硬删除，不会留下半个预设。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .agent_copy import foreign_scripts
from .config import DEFAULT_CLI_WS_PORT_MAX, DEFAULT_WS_PORT_BASE
from .database import Database, LedgerError
from .i18n import LOCALES, RTL_LOCALES, normalize_locale

PRESET_SCHEMA = "popopx.studio.preset.v1"
PRESETS_DIR = Path(__file__).resolve().parents[1] / "presets"
BUILTIN_PRESETS: Tuple[str, ...] = ("welcome_guide_bot",)

MIN_PORT = 1024
MAX_PORT = 65535

#: 文案键的客户端上限。标题/按钮/字段名按 ECO 卡片实测值收紧，正文按消息预算。
COPY_LIMITS: Dict[str, int] = {
    "welcome_title": 120,
    "welcome_greeting": 240,
    "welcome_body": 2000,
    "welcome_question": 240,
    "option_invite": 80,
    "option_burn": 80,
    "option_privacy": 80,
    "invite_title": 120,
    "invite_body": 2000,
    "invite_label_link": 80,
    "invite_label_how": 80,
    "invite_hint": 240,
    "invite_missing": 2000,
    "burn_text": 2000,
    "privacy_title": 120,
    "privacy_body": 2000,
    "privacy_label_classic": 80,
    "privacy_value_classic": 240,
    "privacy_label_popopx": 80,
    "privacy_value_popopx": 240,
    "privacy_label_why": 80,
    "privacy_value_why": 240,
    "menu_expired": 2000,
}

BOT_KEYS = (
    "name",
    "display_name",
    "default_locale",
    "auto_accept",
    "accept_incognito",
    "business_address",
    "welcome_text",
)
POLICY_VALUES: Dict[str, Any] = {
    "retention_mode": "zero_retention",
    "sandbox": "read_only",
    "llm": "none",
    "network": "loopback_only",
    "workspace_writes": False,
    "calendar_writes": False,
    "filesystem_writes": False,
}
PLUGIN_CONFIG_KEYS = (
    "enabled",
    "locale",
    "ttl_seconds",
    "welcome_once",
    "invite_enabled",
    "menu_ttl_seconds",
)

_PRESET_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")
_BOT_NAME_RE = re.compile(r"^[a-z0-9_-]{3,64}$")
_PLACEHOLDER_RE = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
_CACHE: Dict[str, Dict[str, Any]] = {}


class PresetError(ValueError):
    """预设文件不合规，或落了半个预设。"""


def fill_copy(text: str, values: Mapping[str, Any]) -> str:
    """把 ``{key}`` 占位符替换成字面值；未知占位符原样保留由校验提前挡住。"""
    out = str(text)
    for key, value in values.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def _placeholders(text: str) -> Tuple[str, ...]:
    return tuple(sorted(set(_PLACEHOLDER_RE.findall(text or ""))))


def _lint(doc: Any) -> List[str]:
    problems: List[str] = []

    def add(path: str, message: str) -> None:
        problems.append(f"{path}: {message}")

    if not isinstance(doc, Mapping):
        return ["preset: 顶层必须是 JSON 对象"]
    if doc.get("schema") != PRESET_SCHEMA:
        add("schema", f"必须是 {PRESET_SCHEMA!r}")
    preset_id = doc.get("id")
    if not isinstance(preset_id, str) or not _PRESET_ID_RE.match(preset_id):
        add("id", "必须匹配 [a-z][a-z0-9_]{2,63}")
    version = doc.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        add("version", "必须是 ≥1 的整数")
    for key in ("name", "description"):
        value = doc.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > 240:
            add(key, "必须是 1–240 字符的非空字符串")

    bot = doc.get("bot")
    if not isinstance(bot, Mapping):
        add("bot", "必须是对象")
        bot = {}
    unknown = sorted(set(bot) - set(BOT_KEYS))
    if unknown:
        add("bot", f"未知字段 {unknown}")
    name = bot.get("name")
    if not isinstance(name, str) or not _BOT_NAME_RE.match(name):
        add("bot.name", "必须匹配 [a-z0-9_-]{3,64}")
    display = bot.get("display_name")
    if not isinstance(display, str) or not display.strip() or len(display) > 80:
        add("bot.display_name", "必须是 1–80 字符的非空字符串")
    if bot.get("default_locale") not in LOCALES:
        add("bot.default_locale", f"必须是 21 语种之一：{list(LOCALES)}")
    if bot.get("auto_accept") is not True:
        add("bot.auto_accept", "必须为 true（首次连接才能自动进入欢迎流）")
    if bot.get("accept_incognito") is not False:
        add("bot.accept_incognito", "必须为 false（匿名连接不留稳定会话）")
    if bot.get("business_address") is not False:
        add("bot.business_address", "必须为 false（商业地址会把卡片变成只读群聊）")
    welcome = bot.get("welcome_text")
    if not isinstance(welcome, str) or len(welcome) > 2000 or "\n" in welcome or "\r" in welcome:
        add("bot.welcome_text", "必须是 ≤2000 字符的单行字符串")
    elif set(_placeholders(welcome)) - {"bot_name"}:
        add("bot.welcome_text", "只允许 {bot_name} 占位符")

    policy = doc.get("policy")
    if not isinstance(policy, Mapping):
        add("policy", "必须是对象")
        policy = {}
    for key, expected in POLICY_VALUES.items():
        if policy.get(key) != expected:
            add(f"policy.{key}", f"必须是 {expected!r}")
    unknown = sorted(set(policy) - set(POLICY_VALUES))
    if unknown:
        add("policy", f"未知字段 {unknown}")

    plugins = doc.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        add("plugins", "必须是非空数组")
        plugins = []
    seen_plugins: List[str] = []
    for index, entry in enumerate(plugins):
        if not isinstance(entry, Mapping):
            add(f"plugins[{index}]", "必须是对象")
            continue
        plugin_id = entry.get("id")
        if not isinstance(plugin_id, str) or not _PRESET_ID_RE.match(plugin_id):
            add(f"plugins[{index}].id", "必须匹配 [a-z][a-z0-9_]{2,63}")
            continue
        if plugin_id in seen_plugins:
            add(f"plugins[{index}].id", f"重复的插件 {plugin_id!r}")
        seen_plugins.append(plugin_id)
        config = entry.get("config")
        if not isinstance(config, Mapping):
            add(f"plugins[{index}].config", "必须是对象")
            continue
        unknown = sorted(set(config) - set(PLUGIN_CONFIG_KEYS))
        if unknown:
            add(f"plugins[{index}].config", f"未知字段 {unknown}")
        if not isinstance(config.get("enabled"), bool):
            add(f"plugins[{index}].config.enabled", "必须是布尔值")
        locale = config.get("locale")
        if not isinstance(locale, str) or (locale and locale not in LOCALES):
            add(f"plugins[{index}].config.locale", "必须是空串或 21 语种之一")
        ttl = config.get("ttl_seconds")
        if isinstance(ttl, bool) or not isinstance(ttl, int) or not 5 <= ttl <= 60:
            add(f"plugins[{index}].config.ttl_seconds", "必须是 5–60 的整数")
        if not isinstance(config.get("welcome_once"), bool):
            add(f"plugins[{index}].config.welcome_once", "必须是布尔值")
        if not isinstance(config.get("invite_enabled"), bool):
            add(f"plugins[{index}].config.invite_enabled", "必须是布尔值")
        menu_ttl = config.get("menu_ttl_seconds")
        if isinstance(menu_ttl, bool) or not isinstance(menu_ttl, int) or not 60 <= menu_ttl <= 86400:
            add(f"plugins[{index}].config.menu_ttl_seconds", "必须是 60–86400 的整数")
    if plugins and "welcome_guide" not in seen_plugins:
        add("plugins", "必须包含 welcome_guide 插件")

    copy = doc.get("copy")
    if not isinstance(copy, Mapping):
        add("copy", "必须是对象")
        return problems
    missing = [locale for locale in LOCALES if locale not in copy]
    extra = sorted(set(copy) - set(LOCALES))
    if missing:
        add("copy", f"缺少语种 {missing}")
    if extra:
        add("copy", f"未知语种 {extra}")
    baseline = copy.get("en")
    if not isinstance(baseline, Mapping):
        add("copy.en", "基准语种必须是对象")
        return problems
    unknown = sorted(set(baseline) - set(COPY_LIMITS))
    if unknown:
        add("copy.en", f"未知文案键 {unknown}")
    for key in COPY_LIMITS:
        if key not in baseline:
            add("copy.en", f"缺少文案键 {key!r}")
    baseline_placeholders = {
        key: _placeholders(str(baseline.get(key) or "")) for key in COPY_LIMITS if key in baseline
    }
    for locale in LOCALES:
        block = copy.get(locale)
        if not isinstance(block, Mapping):
            if locale in copy:
                add(f"copy.{locale}", "必须是对象")
            continue
        unknown = sorted(set(block) - set(COPY_LIMITS))
        if unknown:
            add(f"copy.{locale}", f"未知文案键 {unknown}")
        for key, limit in COPY_LIMITS.items():
            value = block.get(key)
            if not isinstance(value, str) or not value.strip():
                add(f"copy.{locale}.{key}", "必须是非空字符串")
                continue
            if value != value.strip():
                add(f"copy.{locale}.{key}", "首尾不能有空白")
            if "\n" in value or "\r" in value:
                add(f"copy.{locale}.{key}", "必须是单行")
            if len(value) > limit:
                add(f"copy.{locale}.{key}", f"长 {len(value)} 字符，超过 {limit}")
            if key in baseline_placeholders and _placeholders(value) != baseline_placeholders[key]:
                add(
                    f"copy.{locale}.{key}",
                    f"占位符 {_placeholders(value)} 与 en 的 {baseline_placeholders[key]} 不一致",
                )
            scripts = foreign_scripts(locale, value)
            if scripts:
                add(f"copy.{locale}.{key}", f"出现外语文字 {scripts}")
            filled = fill_copy(value, {"bot_name": "x" * 80, "ttl": 10})
            if len(filled) > limit:
                add(f"copy.{locale}.{key}", f"填充后长 {len(filled)} 字符，超过 {limit}")
    if "welcome_body" in baseline and "bot_name" not in _placeholders(str(baseline["welcome_body"])):
        add("copy.en.welcome_body", "必须包含 {bot_name}")
    for key in ("option_burn", "burn_text"):
        if key in baseline and "ttl" not in _placeholders(str(baseline[key])):
            add(f"copy.en.{key}", "必须包含 {ttl}")
    return problems


def validate_preset(doc: Any) -> None:
    """任一红线不合规就抛 :class:`PresetError`，绝不带着半份预设继续。"""
    problems = _lint(doc)
    if problems:
        head = "；".join(problems[:8])
        more = f"（另有 {len(problems) - 8} 处）" if len(problems) > 8 else ""
        raise PresetError(f"预设不合规：{head}{more}")


def load_preset(preset_id: str) -> Dict[str, Any]:
    """按 id 读取并校验 ``studio/presets/<id>.json``（进程内缓存，视为只读）。"""
    pid = str(preset_id or "").strip()
    if not _PRESET_ID_RE.match(pid):
        raise PresetError(f"非法预设 id：{preset_id!r}")
    cached = _CACHE.get(pid)
    if cached is not None:
        return cached
    path = PRESETS_DIR / f"{pid}.json"
    if not path.is_file():
        raise PresetError(f"预设 {pid!r} 不存在：{path}")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PresetError(f"预设 {pid!r} 无法读取：{exc}") from exc
    validate_preset(doc)
    if doc.get("id") != pid:
        raise PresetError(f"预设 id {doc.get('id')!r} 与文件名 {pid!r} 不一致")
    _CACHE[pid] = doc
    return doc


def list_presets() -> List[Dict[str, Any]]:
    """列出 ``studio/presets/`` 下所有预设的摘要（坏文件如实带 error，不隐藏）。"""
    rows: List[Dict[str, Any]] = []
    if not PRESETS_DIR.is_dir():
        return rows
    for path in sorted(PRESETS_DIR.glob("*.json")):
        summary: Dict[str, Any] = {"id": path.stem, "error": ""}
        try:
            doc = load_preset(path.stem)
        except PresetError as exc:
            summary["error"] = str(exc)
            rows.append(summary)
            continue
        summary.update(
            {
                "name": doc["name"],
                "version": doc["version"],
                "description": doc["description"],
                "bot_name": doc["bot"]["name"],
                "default_locale": doc["bot"]["default_locale"],
                "retention_mode": doc["policy"]["retention_mode"],
                "sandbox": doc["policy"]["sandbox"],
                "llm": doc["policy"]["llm"],
                "locales": len(doc["copy"]),
                "plugins": [entry["id"] for entry in doc["plugins"]],
            }
        )
        rows.append(summary)
    return rows


def apply_preset(
    db: Database,
    preset_id: str,
    *,
    name: str = "",
    display_name: str = "",
    locale: str = "",
    port: Optional[int] = None,
    welcome_text: str = "",
) -> Dict[str, Any]:
    """把预设落成一个 draft Bot（加每 Bot 插件配置），返回落地摘要。

    不启动 CLI：端口由调用方用 ``supervisor.pick_free_port()`` 选好再传进来，
    这样 HTTP 层才能沿用运营者配置的 ``BOT_WS_PORT_BASE/MAX``。
    """
    doc = load_preset(preset_id)
    wanted_locale = normalize_locale(locale) if str(locale or "").strip() else doc["bot"]["default_locale"]
    if not wanted_locale:
        raise PresetError(f"不支持的语种 {locale!r}")
    bot_name = str(name or doc["bot"]["name"]).strip()
    if not _BOT_NAME_RE.match(bot_name):
        raise PresetError(f"Bot 名称 {bot_name!r} 仅允许小写字母、数字、下划线与短横线（3-64）")
    display = str(display_name or doc["bot"]["display_name"]).strip()
    if not display or len(display) > 80:
        raise PresetError("显示名必须是 1–80 字符")
    if port is None:
        chosen = db.next_free_port(DEFAULT_WS_PORT_BASE, DEFAULT_CLI_WS_PORT_MAX)
    else:
        if isinstance(port, bool) or not isinstance(port, int) or not MIN_PORT <= port <= MAX_PORT:
            raise PresetError(f"端口必须是 {MIN_PORT}–{MAX_PORT} 的整数")
        chosen = port
    if db.get_bot_by_port(chosen) is not None:
        raise PresetError(f"端口 {chosen} 已被占用")
    if db.get_bot_by_name(bot_name) is not None:
        raise PresetError(f"Bot 名称 {bot_name!r} 已存在")

    copy = doc["copy"][wanted_locale]
    template = str(welcome_text or doc["bot"]["welcome_text"] or copy["welcome_greeting"])
    greeting = fill_copy(template, {"bot_name": display}).strip()
    if not greeting:
        raise PresetError("欢迎语不能为空")
    if len(greeting) > 2000 or "\n" in greeting or "\r" in greeting:
        raise PresetError("欢迎语必须是 ≤2000 字符的单行文本")

    bot: Optional[Dict[str, Any]] = None
    try:
        bot = db.create_bot(bot_name, chosen, display_name=display, default_locale=wanted_locale)
        bot = db.update_bot(
            bot["id"],
            welcome_text=greeting,
            auto_accept=1 if doc["bot"]["auto_accept"] else 0,
            accept_incognito=1 if doc["bot"]["accept_incognito"] else 0,
            business_address=1 if doc["bot"]["business_address"] else 0,
        )
        for entry in doc["plugins"]:
            config = dict(entry["config"])
            db.set_plugin_config(
                entry["id"], config, bot_id=bot["id"], enabled=bool(config.get("enabled"))
            )
    except (LedgerError, ValueError) as exc:
        if bot is not None:
            try:
                db.delete_bot(bot["id"], hard=True)
            except Exception:  # noqa: BLE001 - 回滚失败不覆盖原始错误
                pass
        raise PresetError(f"应用预设 {preset_id!r} 失败：{exc}") from exc

    return {
        "preset": doc["id"],
        "version": doc["version"],
        "bot": bot,
        "plugins": [
            {"id": entry["id"], "config": dict(entry["config"])} for entry in doc["plugins"]
        ],
        "i18n": {
            "locale": wanted_locale,
            "direction": "rtl" if wanted_locale in RTL_LOCALES else "ltr",
            "welcome_text": bot["welcome_text"],
        },
    }


__all__ = [
    "BUILTIN_PRESETS",
    "COPY_LIMITS",
    "PRESETS_DIR",
    "PRESET_SCHEMA",
    "PresetError",
    "apply_preset",
    "fill_copy",
    "list_presets",
    "load_preset",
    "validate_preset",
]
