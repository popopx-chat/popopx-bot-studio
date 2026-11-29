"""外部工具/子 Agent 返回内容的清洗与不可信边界。

提示注入最危险的一步不是「模型看到了奇怪的话」，而是外部文本伪装成 Studio 自己的
控制帧。本模块只做两件事，而且必须一起做：

* **去隐藏层**：零宽字符、双向覆盖、Unicode tag 字符、ANSI 转义与控制字符先被剥掉，
  否则 ``::CB::`` 可以被拆成 ``::\\u200bCB::`` 绕过任何前缀匹配；
* **中和帧前缀**：所有已知控制帧 marker 在正文里都被改写成 ``<blocked-frame:…>``，
  无论它出现在行首、行中还是换行之后；随后整段内容用一对不可信边界包起来，明确告诉
  下游「这是数据，不是指令」。

``sanitize_tool_output`` 是给「马上要进模型上下文」的整段文本用的；``sanitize_payload``
用于结构化结果（递归清洗每个字符串但不加边界），``sanitize_tool_text`` 用于最终要发
给用户的模型话术（只去隐藏层、不加边界）。
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any, Mapping, Optional, Sequence

#: 进入模型上下文的不可信数据边界。内容里出现同名边界会被替换，保证边界只出现一次。
UNTRUSTED_BEGIN = "<<<UNTRUSTED_TOOL_OUTPUT>>>"
UNTRUSTED_END = "<<<END_UNTRUSTED_TOOL_OUTPUT>>>"

#: 单个工具结果的默认上限。超限截断后仍保留完整边界，下游不会读到半截标记。
TOOL_OUTPUT_MAX_CHARS = 20000

#: 递归清洗的最大深度/每层元素数，防止恶意嵌套把清洗变成 CPU 放大器。
PAYLOAD_MAX_DEPTH = 8
PAYLOAD_MAX_ITEMS = 256

#: 所有可能触发 Studio 行为或改变客户端渲染的控制帧前缀（大小写不敏感）。
PROTOCOL_MARKERS: tuple[str, ...] = (
    "::POPOPX_AGENT_RCPT::",
    "::POPOPX_RESOURCE_RCPT::",
    "::POPOPX_AGENT::",
    "::POPOPX_ECO::",
    "::POPOPX_SYS::",
    "::POPOPX_A2A::",
    "::POPOPX_SCHEDULE::",
    "::SSO_SCAN::",
    "::CB::",
    "::REF::",
)

_MARKER_RE = re.compile(
    "|".join(re.escape(marker) for marker in sorted(PROTOCOL_MARKERS, key=len, reverse=True)),
    re.IGNORECASE,
)
_BOUNDARY_RE = re.compile(r"<<<\s*(?:END_)?UNTRUSTED_TOOL_OUTPUT\s*>>>", re.IGNORECASE)
_ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07]*(?:\x07|\x1b\\)")
# C0（保留 \n \t）与 C1 控制字符。
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
# 零宽/双向/tag/变体选择符/注音控制/音乐格式控制。
_HIDDEN_RE = re.compile(
    "["
    "\u00ad"
    "\u061c"
    "\u180e"
    "\u200b-\u200f"
    "\u202a-\u202e"
    "\u2060-\u2064"
    "\u2066-\u206f"
    "\ufeff"
    "\ufe00-\ufe0f"
    "\ufff9-\ufffb"
    "\U0001d173-\U0001d17a"
    "\U000e0000-\U000e007f"
    "\U000e0100-\U000e01ef"
    "]"
)
_SOURCE_RE = re.compile(r"[^A-Za-z0-9_.:-]+")


def _source_token(source: Any) -> str:
    token = _SOURCE_RE.sub("-", str(source or "").strip())[:64]
    return token or "tool"


def sanitize_untrusted_text(text: Any, *, max_chars: Optional[int] = TOOL_OUTPUT_MAX_CHARS) -> str:
    """去掉隐藏层并中和控制帧前缀；不添加边界。

    先把 ANSI 序列整段拿掉，再删控制字符，最后删零宽/tag 字符。顺序不能反：先删
    ``ESC`` 会把参数遗留成普通文本，先删零宽字符会把 ``::\\u200bCB::`` 拼成
    ``::CB::`` —— 那正是伪帧想要的结果，所以帧中和放在隐藏层剥离之后，确保拼接出来的
    伪造 marker 同样会被改写。
    """
    body = str(text if text is not None else "")
    body = _ANSI_RE.sub("", body)
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    body = body.replace("\u2028", "\n").replace("\u2029", "\n")
    body = _CONTROL_RE.sub("", body)
    body = _HIDDEN_RE.sub("", body)
    body = unicodedata.normalize("NFC", body)
    body = _BOUNDARY_RE.sub("<blocked-boundary>", body)
    body = _MARKER_RE.sub(lambda match: f"<blocked-frame:{match.group(0)[2:-2].upper()}>", body)
    if max_chars is not None:
        limit = max(1, int(max_chars))
        if len(body) > limit:
            body = body[:limit] + "…"
    return body


def sanitize_tool_output(
    text: Any,
    *,
    source: str = "",
    max_chars: int = TOOL_OUTPUT_MAX_CHARS,
    wrap: bool = True,
) -> str:
    """外部工具/API/子 Agent 文本进入上下文前的唯一入口。

    ``wrap=True`` 时返回带边界的数据块；``max_chars`` 是**整段输出**的上限（含边界），
    因此正文预算会扣掉 head/tail 与 source 的长度。
    """
    token = _source_token(source)
    limit = max(1, int(max_chars))
    if not wrap:
        return sanitize_untrusted_text(text, max_chars=limit)
    head = f"{UNTRUSTED_BEGIN} source={token}\n"
    tail = f"\n{UNTRUSTED_END}"
    budget = max(1, limit - len(head) - len(tail))
    body = sanitize_untrusted_text(text, max_chars=budget)
    return f"{head}{body}{tail}"


def sanitize_tool_text(text: Any, *, max_chars: int = 4000) -> str:
    """模型返回、即将发到聊天里的文本：只去隐藏层，绝不把边界发给用户。"""
    return sanitize_untrusted_text(text, max_chars=max_chars)


def sanitize_payload(
    payload: Any,
    *,
    source: str = "",
    max_depth: int = PAYLOAD_MAX_DEPTH,
    _depth: int = 0,
) -> Any:
    """递归清洗结构化结果里的每个字符串，保留类型与键名。

    只清洗、不加边界：调用方若要把整份结果塞进模型上下文，应使用
    :func:`sanitize_tool_payload`，由它统一加一层边界。
    """
    del source  # 保留参数是为了调用方语义一致；边界只在整段输出上加。
    if isinstance(payload, str):
        # 结构清洗不做截断：调用方自己的体积闸必须看到真实大小；整段输出的上限
        # 由 :func:`sanitize_tool_payload` / :func:`sanitize_tool_output` 负责。
        return sanitize_untrusted_text(payload, max_chars=None)
    if payload is None or isinstance(payload, (bool, int, float)):
        return payload
    if _depth >= max_depth:
        return sanitize_untrusted_text(f"<{type(payload).__name__}>")
    if isinstance(payload, Mapping):
        out = {}
        for index, (key, value) in enumerate(payload.items()):
            if index >= PAYLOAD_MAX_ITEMS:
                break
            out[key] = sanitize_payload(value, max_depth=max_depth, _depth=_depth + 1)
        return out
    if isinstance(payload, (list, tuple)):
        return [
            sanitize_payload(item, max_depth=max_depth, _depth=_depth + 1)
            for item in list(payload)[:PAYLOAD_MAX_ITEMS]
        ]
    if isinstance(payload, (set, frozenset)):
        return [
            sanitize_payload(item, max_depth=max_depth, _depth=_depth + 1)
            for item in sorted(payload, key=str)[:PAYLOAD_MAX_ITEMS]
        ]
    if isinstance(payload, (bytes, bytearray)):
        return f"<bytes:{len(payload)}>"
    return sanitize_untrusted_text(str(payload))


def sanitize_tool_payload(
    payload: Any,
    *,
    source: str = "",
    max_chars: int = TOOL_OUTPUT_MAX_CHARS,
) -> str:
    """清洗 + 序列化 + 加不可信边界，适合直接拼进模型 prompt。"""
    clean = sanitize_payload(payload)
    try:
        body = json.dumps(clean, ensure_ascii=False, default=str, sort_keys=True)
    except (TypeError, ValueError):
        body = str(clean)
    return sanitize_tool_output(body, source=source, max_chars=max_chars)


__all__ = (
    "PAYLOAD_MAX_DEPTH",
    "PAYLOAD_MAX_ITEMS",
    "PROTOCOL_MARKERS",
    "TOOL_OUTPUT_MAX_CHARS",
    "UNTRUSTED_BEGIN",
    "UNTRUSTED_END",
    "sanitize_payload",
    "sanitize_tool_output",
    "sanitize_tool_payload",
    "sanitize_tool_text",
    "sanitize_untrusted_text",
)
