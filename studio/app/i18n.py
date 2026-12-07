"""21 语种词条目录与语言回退。

设计要点：

* ``LOCALES`` 的前 18 个标签与 POPOPX iOS 客户端一致，另加 Web 端扩展的
  ``pt-BR`` / ``ko`` / ``ar`` 共 21 个 BCP-47 风格标签；
* ``RTL_LOCALES`` 里只有 ``ar``：页面据此把根节点切到 ``dir="rtl"``，
  其余 20 种语言保持 ``dir="ltr"``；
* 任何缺失词条一律回退到基准 ``en``，因此界面永远不会出现空字符串；
* ``_ADMIN`` / ``_SITE`` / ``_WELCOME`` 是后台、官网、默认欢迎语三套目录，
  ``studio/static/index.html`` 与 ``site/index.html`` 直接内嵌 ``catalog_payload()``
  的同一份 JSON，``--self-test`` 断言两者逐字一致（防止前端漂移）；
* 检测顺序：显式选择（localStorage）→ ``navigator.languages`` →
  ``Accept-Language`` → ``STUDIO_LOCALE`` → ``en``。
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

FALLBACK_LOCALE = "en"
LOCALES: Tuple[str, ...] = (
    "en",
    "zh-Hans",
    "zh-Hant",
    "ja",
    "ar",
    "bg",
    "cs",
    "de",
    "es",
    "fi",
    "fr",
    "hu",
    "it",
    "ko",
    "nl",
    "pl",
    "pt-BR",
    "ru",
    "th",
    "tr",
    "uk",
)

# 只有这份表里的标签会把页面根节点切到 dir="rtl"。
RTL_LOCALES: Tuple[str, ...] = ("ar",)

LOCALE_LABELS: Dict[str, str] = {
    "en": "English",
    "zh-Hans": "简体中文",
    "zh-Hant": "繁體中文",
    "ja": "日本語",
    "ar": "العربية",
    "bg": "Български",
    "cs": "Čeština",
    "de": "Deutsch",
    "es": "Español",
    "fi": "Suomi",
    "fr": "Français",
    "hu": "Magyar",
    "it": "Italiano",
    "ko": "한국어",
    "nl": "Nederlands",
    "pl": "Polski",
    "pt-BR": "Português (Brasil)",
    "ru": "Русский",
    "th": "ไทย",
    "tr": "Türkçe",
    "uk": "Українська",
}

# 客户端/浏览器标签到目录标签的映射（只列目录里没有直接同名的常见写法）。
# 目录只提供巴西葡语，所以 pt / pt-PT 都收敛到 pt-BR；ko-KR、ar-EG 这类
# 带地区的标签由“去掉地区后按主语言匹配”的规则处理。
# 未列出的语言（如 vi、fil、no）不猜测近似语种，直接落到基准 en。
_TAG_ALIASES: Dict[str, str] = {
    "zh": "zh-Hans",
    "zh-cn": "zh-Hans",
    "zh-hans-cn": "zh-Hans",
    "zh-sg": "zh-Hans",
    "zh-tw": "zh-Hant",
    "zh-hk": "zh-Hant",
    "zh-mo": "zh-Hant",
    "zh-hant": "zh-Hant",
    "zh-hant-tw": "zh-Hant",
    "zh-hant-hk": "zh-Hant",
    "pt": "pt-BR",
}

_PLACEHOLDER_RE = re.compile(r"\{([a-z_][a-z0-9_]*)\}")


# ---------------------------------------------------------------------------
# detection helpers
# ---------------------------------------------------------------------------


def normalize_locale(raw: Optional[str]) -> str:
    """Map an arbitrary language tag onto one of :data:`LOCALES`, else ``""``."""
    if not raw:
        return ""
    tag = str(raw).strip().replace("_", "-").lower()
    if not tag:
        return ""
    if tag in {locale.lower() for locale in LOCALES}:
        for locale in LOCALES:
            if locale.lower() == tag:
                return locale
    if tag in _TAG_ALIASES:
        return _TAG_ALIASES[tag]
    base = tag.split("-")[0]
    if base in _TAG_ALIASES:
        return _TAG_ALIASES[base]
    for locale in LOCALES:
        if locale.lower() == base:
            return locale
    return ""


def detect_locale(candidates: Iterable[Any]) -> str:
    """First candidate that maps onto a supported locale, else the fallback."""
    for candidate in candidates:
        if isinstance(candidate, (list, tuple)):
            for item in candidate:
                locale = normalize_locale(str(item).split(";")[0].strip())
                if locale:
                    return locale
            continue
        locale = normalize_locale(str(candidate).split(";")[0].strip())
        if locale:
            return locale
    return FALLBACK_LOCALE


def parse_accept_language(header: str) -> List[str]:
    """``"zh-CN,zh;q=0.9,en;q=0.8"`` -> ordered tag list."""
    tags: List[Tuple[float, int, str]] = []
    for order, raw in enumerate((header or "").split(",")):
        piece = raw.strip()
        if not piece:
            continue
        tag, _, quality = piece.partition(";")
        try:
            weight = float(quality.split("=", 1)[1]) if "=" in quality else 1.0
        except ValueError:
            weight = 0.0
        tags.append((weight, -order, tag.strip()))
    return [tag for _weight, _neg, tag in sorted(tags, reverse=True)]


def placeholders(text: str) -> set:
    return set(_PLACEHOLDER_RE.findall(text or ""))




# P2-01: catalog data moved to ``i18n_catalog``; the underscore aliases keep the
# historical module-level names (and ``CATALOGS`` below) unchanged.
from .i18n_catalog import (
    ADMIN_CATALOG as _ADMIN,
    ADMIN_WORKFLOW_CATALOG as _ADMIN_WORKFLOW,
    SITE_CATALOG as _SITE,
)

# ---------------------------------------------------------------------------
# default welcome templates (per-locale copy for a fresh customer-service bot)
# ---------------------------------------------------------------------------

#: The CLI ``autoReply`` text is a literal, so a greeting may only carry the
#: Bot name: a dangling ``{sender_name}`` would be shown to the customer as-is.
WELCOME_PLACEHOLDERS = ("bot_name",)

_WELCOME: Dict[str, str] = {
    "en": "Welcome to {bot_name}. Tell me what you need and an agent will get back to you shortly.",
    "zh-Hans": "这里是 {bot_name}。请描述您的问题，我们会尽快为您转接人工客服。",
    "zh-Hant": "這裡是 {bot_name}。請描述您的問題，我們會盡快為您轉接人工客服。",
    "ja": "{bot_name} へようこそ。ご用件をお知らせください。担当者から折り返しご連絡します。",
    "ar": "مرحبًا بك في {bot_name}. اكتب ما تحتاجه وسيتواصل معك أحد الوكلاء قريبًا.",
    "bg": "Добре дошъл в {bot_name}. Опиши какво ти трябва и оператор ще се свърже с теб скоро.",
    "cs": "Vítejte v {bot_name}. Napište, co potřebujete, a operátor se brzy ozve.",
    "de": "Willkommen bei {bot_name}. Beschreibe dein Anliegen, unsere Mitarbeitenden melden sich gleich.",
    "es": "Bienvenido a {bot_name}. Cuéntanos qué necesitas y un agente te responderá en breve.",
    "fi": "Tervetuloa keskusteluun botin {bot_name} kanssa. Kerro asiasi, niin asiakaspalvelija vastaa pian.",
    "fr": "Bienvenue dans {bot_name}. Décrivez votre demande, un conseiller vous répondra vite.",
    "hu": "Üdvözlünk a {bot_name} botban! Írd le, mire van szükséged, egy munkatárs hamarosan válaszol.",
    "it": "Benvenuto in {bot_name}. Descrivi la tua richiesta: un operatore ti risponderà a breve.",
    "ko": "{bot_name}에 오신 것을 환영합니다. 필요한 내용을 알려 주시면 상담원이 곧 연락드립니다.",
    "nl": "Welkom bij {bot_name}. Vertel wat je nodig hebt en een medewerker reageert snel.",
    "pl": "Witamy w {bot_name}. Napisz, czego potrzebujesz, a konsultant wkrótce odpowie.",
    "pt-BR": "Bem-vindo ao {bot_name}. Diga o que você precisa e um atendente responderá em breve.",
    "ru": "Добро пожаловать в {bot_name}. Опишите ваш вопрос — оператор скоро ответит.",
    "th": "ยินดีต้อนรับสู่ {bot_name} แจ้งคำถามไว้ที่นี่ ผู้ให้บริการจะตอบกลับโดยเร็ว",
    "tr": "{bot_name} hizmetine hoş geldiniz. İhtiyacınızı yazın, bir temsilci kısa sürede döner.",
    "uk": "Ласкаво просимо до {bot_name}. Опишіть ваше питання — оператор незабаром відповість.",
}


# ---------------------------------------------------------------------------
# accessors
# ---------------------------------------------------------------------------


def _merged(table: Dict[str, Dict[str, str]], locale: str) -> Dict[str, str]:
    base = table[FALLBACK_LOCALE]
    if locale == FALLBACK_LOCALE:
        return dict(base)
    rows = dict(base)
    rows.update(table.get(locale, {}))
    return rows


def t(catalog: str, locale: str, key: str, **values: Any) -> str:
    """Translate *key* from *catalog* ("admin"/"site") and interpolate it."""
    table = CATALOGS[catalog]
    text = table.get(locale, {}).get(key) or table[FALLBACK_LOCALE].get(key) or key
    if values:
        try:
            return text.format(**values)
        except (KeyError, IndexError):
            return text
    return text


def admin_strings(locale: str) -> Dict[str, str]:
    return _merged(_ADMIN, locale)


def site_strings(locale: str) -> Dict[str, str]:
    return _merged(_SITE, locale)


def welcome_template(locale: str) -> str:
    """Default customer-service greeting for *locale* (falls back to ``en``)."""
    return _WELCOME.get(locale) or _WELCOME[FALLBACK_LOCALE]


def fill_placeholders(text: str, *, bot_name: str = "", sender_name: str = "") -> str:
    """Interpolate a greeting for the CLI, which forwards the text verbatim."""
    out = (text or "").replace("{bot_name}", bot_name)
    if sender_name:
        out = out.replace("{sender_name}", sender_name)
    out = re.sub(r"\{[a-z_]+\}", "", out)
    return re.sub(r"\s{2,}", " ", out).strip()


def render_welcome(locale: str, *, bot_name: str = "", sender_name: str = "") -> str:
    """Fill the greeting for the CLI's ``autoReply``, which cannot interpolate."""
    return fill_placeholders(welcome_template(locale), bot_name=bot_name, sender_name=sender_name)


def is_supported(raw: Optional[str]) -> bool:
    return bool(normalize_locale(raw))


def is_rtl(raw: Optional[str]) -> bool:
    """True when *raw* resolves to a right-to-left locale (only ``ar`` today)."""
    return normalize_locale(raw) in RTL_LOCALES


def language_menu(locale: str = FALLBACK_LOCALE) -> List[Dict[str, str]]:
    return [
        {"locale": code, "label": LOCALE_LABELS[code], "selected": code == locale}
        for code in LOCALES
    ]


def catalog_payload() -> Dict[str, Any]:
    """Everything the two static pages need, in one JSON document."""
    return {
        "fallback": FALLBACK_LOCALE,
        "locales": list(LOCALES),
        "labels": dict(LOCALE_LABELS),
        "rtl": list(RTL_LOCALES),
        "admin": {code: dict(_ADMIN[code]) for code in LOCALES},
        "site": {code: dict(_SITE[code]) for code in LOCALES},
        "welcome": dict(_WELCOME),
    }


# ---------------------------------------------------------------------------
# parity gates used by ``python3 -m app.main --self-test``
# ---------------------------------------------------------------------------


def missing_keys(locale: str, catalog: str = "admin") -> List[str]:
    table = CATALOGS[catalog]
    return sorted(set(table[FALLBACK_LOCALE]) - set(table.get(locale, {})))


def extra_keys(locale: str, catalog: str = "admin") -> List[str]:
    table = CATALOGS[catalog]
    return sorted(set(table.get(locale, {})) - set(table[FALLBACK_LOCALE]))


def placeholder_drift(locale: str, catalog: str = "admin") -> List[Tuple[str, set, set]]:
    """Keys whose ``{tokens}`` differ from the English source string."""
    table = CATALOGS[catalog]
    rows: List[Tuple[str, set, set]] = []
    for key, base in table[FALLBACK_LOCALE].items():
        value = table.get(locale, {}).get(key)
        if value is None:
            continue
        want, got = placeholders(base), placeholders(value)
        if want != got:
            rows.append((key, want, got))
    return rows


def parity_report() -> Dict[str, Any]:
    """Count the gaps: empty ``missing``/``extra``/``drift`` means 100 % aligned."""
    report: Dict[str, Any] = {}
    for catalog, table in CATALOGS.items():
        rows: Dict[str, Dict[str, Any]] = {}
        for locale in LOCALES:
            rows[locale] = {
                "missing": missing_keys(locale, catalog),
                "extra": extra_keys(locale, catalog),
                "drift": placeholder_drift(locale, catalog),
                "aligned": not (
                    missing_keys(locale, catalog)
                    or extra_keys(locale, catalog)
                    or placeholder_drift(locale, catalog)
                ),
            }
        report[catalog] = rows
    return report


def assert_catalogs() -> List[str]:
    """Return human-readable violations; an empty list means the catalogs are clean."""
    problems: List[str] = []
    if len(LOCALES) != 21:
        problems.append(f"LOCALES \u5e94\u4e3a 21 \u4e2a\uff0c\u5f53\u524d {len(LOCALES)}")
    if not set(RTL_LOCALES) <= set(LOCALES):
        problems.append("RTL_LOCALES \u5b58\u5728\u4e0d\u5728 LOCALES \u4e2d\u7684\u8bed\u79cd")
    if FALLBACK_LOCALE not in LOCALES:
        problems.append("FALLBACK_LOCALE \u4e0d\u5728 LOCALES \u4e2d")
    for catalog_name, table in CATALOGS.items():
        for locale in LOCALES:
            if locale not in table:
                problems.append(f"{catalog_name}: \u7f3a\u5c11\u8bed\u79cd {locale}")
                continue
            for key in missing_keys(locale, catalog_name):
                problems.append(f"{catalog_name}/{locale}: \u7f3a\u5931\u8bcd\u6761 {key}")
            for key in extra_keys(locale, catalog_name):
                problems.append(f"{catalog_name}/{locale}: \u591a\u4f59\u8bcd\u6761 {key}")
            for key, want, got in placeholder_drift(locale, catalog_name):
                problems.append(
                    f"{catalog_name}/{locale}: \u5360\u4f4d\u7b26\u4e0d\u4e00\u81f4 {key} "
                    f"\u671f\u671b {sorted(want)} \u5b9e\u9645 {sorted(got)}"
                )
        for locale, text in _WELCOME.items():
            if locale not in LOCALES:
                problems.append(f"welcome: \u672a\u77e5\u8bed\u79cd {locale}")
            if placeholders(text) != set(WELCOME_PLACEHOLDERS):
                problems.append(
                    f"welcome/{locale}: \u5360\u4f4d\u7b26 {sorted(placeholders(text))} "
                    f"\u2260 {sorted(WELCOME_PLACEHOLDERS)}"
                )
    for locale in LOCALES:
        if locale not in _WELCOME:
            problems.append(f"welcome: \u7f3a\u5c11\u8bed\u79cd {locale}")
    return problems


CATALOGS: Dict[str, Dict[str, Dict[str, str]]] = {"admin": _ADMIN, "site": _SITE}

__all__ = [
    "LOCALES",
    "LOCALE_LABELS",
    "RTL_LOCALES",
    "FALLBACK_LOCALE",
    "WELCOME_PLACEHOLDERS",
    "normalize_locale",
    "detect_locale",
    "parse_accept_language",
    "placeholders",
    "t",
    "admin_strings",
    "site_strings",
    "welcome_template",
    "fill_placeholders",
    "render_welcome",
    "is_supported",
    "is_rtl",
    "language_menu",
    "catalog_payload",
    "missing_keys",
    "extra_keys",
    "placeholder_drift",
    "parity_report",
    "assert_catalogs",
    "CATALOGS",
]
