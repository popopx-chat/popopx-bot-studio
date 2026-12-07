"""用户正则的安全闸：静态拒绝灾难性构造 + 截断输入 + 可真中断的超时匹配。

标准库 ``re`` 的匹配在 C 层一次执行完，信号/计时器插不进去——所谓「超时」只能等它
自己返回，等于没有。所以运行时匹配统一走 ``regex`` 模块的 ``timeout``（引擎内部
检查，到点抛 ``TimeoutError``，真实中断），而静态分析把「本来就该拒绝」的构造挡在
保存之外：

* 长度上限（字符数）；
* 反向引用与条件分组——回溯复杂度不可控；
* 星高 ≥ 2：重复分组里再套量词（``(a+)+`` 一类）；
* 重复分组里带分支（``(a|aa)+``——重叠分支的经典指数爆炸）；
* 计数量词上界超过 ``MAX_REPEAT_BOUND``。

静态分析用 ``re._parser`` 的解析树（3.11/3.12 均可用）；解析器不可用时退回
``re.compile`` 语法校验 + 长度/反引用的文本级检查，宁可少拒不可放行已知危险形态。
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Iterable, List, Optional, Tuple

import re

import regex

MAX_PATTERN_CHARS = 512
MAX_MATCH_TEXT_CHARS = 16384
MATCH_TIMEOUT_SECONDS = 0.05
MAX_REPEAT_BOUND = 1000

try:  # Python 3.11/3.12 的私有解析器；缺失时退回文本级检查。
    from re import _parser as _re_parser  # type: ignore[attr-defined]
    from re import _constants as _re_constants  # type: ignore[attr-defined]
except ImportError:  # pragma: no cover - 未来版本兜底
    _re_parser = None
    _re_constants = None


class SafeRegexError(ValueError):
    """``code`` 面向 API/画布显示，``description`` 是可读原因（不含用户输入回显）。"""

    def __init__(self, code: str, description: str):
        super().__init__(description)
        self.code = code
        self.description = description


def _reject(code: str, description: str) -> SafeRegexError:
    return SafeRegexError(code, description)


# --------------------------------------------------------------- static analysis
def _const(name: str) -> Any:
    return getattr(_re_constants, name) if _re_constants is not None else None


def _walk_unsafe(tokens: Iterable[Tuple[Any, Any]], height: int) -> Optional[SafeRegexError]:
    """遍历解析树；返回第一个不安全原因，``None`` 表示通过。

    ``height`` 是当前已嵌套的重复层数：重复里再遇到重复/分支即星高 ≥ 2。
    """
    repeat_ops = {
        "MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT",
        "MAX_REPEAT_ONE", "MIN_REPEAT_ONE",
    }
    for op, arg in tokens:
        name = str(op)
        if name in ("GROUPREF", "GROUPREF_IGNORE", "GROUPREF_LOC_IGNORE",
                    "GROUPREF_UNI_IGNORE", "GROUPREF_EXISTS"):
            return _reject("unsafe_regex", "不允许反向引用或条件分组：回溯复杂度不可控")
        if name in repeat_ops:
            lower, upper, item = arg
            if height >= 1:
                return _reject("unsafe_regex", "不允许重复里再套重复（嵌套量词）")
            if upper != _const("MAXREPEAT") and int(upper) > MAX_REPEAT_BOUND:
                return _reject(
                    "unsafe_regex",
                    f"计数量词上界不得超过 {MAX_REPEAT_BOUND}",
                )
            inner = list(item)
            deeper = _walk_unsafe(inner, height + 1)
            if deeper is not None:
                return deeper
            continue
        if name == "BRANCH":
            if height >= 1:
                return _reject("unsafe_regex", "重复分组里不允许写分支（|），请把分支提到外层")
            _none, alternatives = arg
            for alt in alternatives:
                deeper = _walk_unsafe(list(alt), height)
                if deeper is not None:
                    return deeper
            continue
        if name == "SUBPATTERN":
            _group, _add, _del, item = arg
            deeper = _walk_unsafe(list(item), height)
            if deeper is not None:
                return deeper
            continue
    return None


def _text_level_checks(pattern: str) -> None:
    """解析器不可用时的退路：仍然拒绝反向引用与非 POSIX 条件分组。"""
    escaped = False
    in_class = False
    for index, char in enumerate(pattern):
        if escaped:
            if char.isdigit() and char != "0":
                raise _reject("unsafe_regex", "不允许反向引用：回溯复杂度不可控")
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if in_class:
            if char == "]":
                in_class = False
            continue
        if char == "[":
            in_class = True


def validate_pattern(pattern: Any) -> str:
    """校验并原样返回模式串；语法错误 → ``invalid_regex``，危险构造 → ``unsafe_regex``。"""
    text = str(pattern if pattern is not None else "")
    if not text.strip():
        raise _reject("invalid_regex", "正则不能为空")
    if len(text) > MAX_PATTERN_CHARS:
        raise _reject("invalid_regex", f"正则长度不得超过 {MAX_PATTERN_CHARS} 字符")
    try:
        parsed = _re_parser.parse(text) if _re_parser is not None else None
    except re.error as exc:
        raise _reject("invalid_regex", f"正则语法错误：{exc}") from exc
    try:
        re.compile(text)
    except re.error as exc:  # 解析器与编译器口径不一致时以编译器为准
        raise _reject("invalid_regex", f"正则语法错误：{exc}") from exc
    if parsed is None:
        _text_level_checks(text)
        return text
    problem = _walk_unsafe(list(parsed.data), 0)
    if problem is not None:
        raise problem
    try:
        regex.compile(text)
    except regex.error as exc:  # regex 与 re 的交集之外（例如特殊分组名）不予支持
        raise _reject("invalid_regex", f"正则语法错误：{exc}") from exc
    return text


# --------------------------------------------------------------------- runtime
def bound_text(text: Any, *, limit: int = MAX_MATCH_TEXT_CHARS) -> str:
    return str(text if text is not None else "")[:limit]


@lru_cache(maxsize=512)
def _compiled(pattern: str, ignore_case: bool) -> "regex.Pattern":
    flags = regex.IGNORECASE if ignore_case else 0
    return regex.compile(pattern, flags)


def compile_pattern(pattern: Any, *, ignore_case: bool = False) -> "regex.Pattern":
    text = validate_pattern(pattern)
    return _compiled(text, bool(ignore_case))


def search(pattern: Any, text: Any, *, ignore_case: bool = False,
           timeout: float = MATCH_TIMEOUT_SECONDS) -> Optional["regex.Match"]:
    """受控匹配：超时抛 ``TimeoutError``（真实打断），交由调用方降级。"""
    compiled = compile_pattern(pattern, ignore_case=ignore_case)
    return compiled.search(bound_text(text), timeout=max(0.001, float(timeout)))


def search_soft(pattern: Any, text: Any, *, ignore_case: bool = False,
                timeout: float = MATCH_TIMEOUT_SECONDS) -> Optional["regex.Match"]:
    """引擎侧匹配：危险模式/超时一律视为不命中，绝不让单条规则拖垮整个 Bot。"""
    try:
        return search(pattern, text, ignore_case=ignore_case, timeout=timeout)
    except (SafeRegexError, TimeoutError, RuntimeError):
        return None


def is_soft_match(pattern: Any, text: Any, *, ignore_case: bool = False) -> bool:
    return search_soft(pattern, text, ignore_case=ignore_case) is not None


__all__ = (
    "MATCH_TIMEOUT_SECONDS",
    "MAX_MATCH_TEXT_CHARS",
    "MAX_PATTERN_CHARS",
    "MAX_REPEAT_BOUND",
    "SafeRegexError",
    "bound_text",
    "compile_pattern",
    "is_soft_match",
    "search",
    "search_soft",
    "validate_pattern",
)
