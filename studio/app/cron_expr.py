"""Cron 表达式严格校验与下次点火计算（5 段、Vixie 语义、IANA 时区）。

* 只接受 5 段：``分 时 日 月 周``；缺段/多段/宏（``@daily``）一律拒绝，错误码稳定；
* 每段只接受 ``*`` / 数字 / 范围 / 步长 / 列表；名字（``JAN``、``MON``）明确不支持；
* 范围：分 0-59、时 0-23、日 1-31、月 1-12、周 0-7（0 与 7 都是周日）；
* 时区必须是 ``zoneinfo`` 能加载的 IANA 名称（区分大小写）；
* 点火的日语义按 Vixie cron：日与周**同时受限**时取并集（任一命中即点火），
  只受限一个时按受限的那个判断；
* 夏令时：跳变产生的「不存在的本地时间」直接跳过；回拨产生的「重复本地时间」
  只在第一次出现时点火一次，不会双发。
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Dict, FrozenSet, Iterable, Optional, Set, Tuple

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

MAX_CRON_CHARS = 64
MAX_HORIZON_DAYS = 400

_FIELD_NAMES = ("minute", "hour", "day", "month", "weekday")
_FIELD_RANGES = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))
_UNSUPPORTED_PREFIXES = ("@",)


class CronError(ValueError):
    """``code`` 面向 API 与画布显示；``description`` 不含用户输入的整段回显。"""

    def __init__(self, code: str, description: str):
        super().__init__(description)
        self.code = code
        self.description = description


def _fail(code: str, description: str) -> CronError:
    return CronError(code, description)


def _int_in(token: str, low: int, high: int, label: str) -> int:
    if not token.isdigit():
        raise _fail("bad_field", f"{label}字段只接受数字、范围、步长与列表，不接受 {token[:8]!r} 这类写法")
    value = int(token)
    if not low <= value <= high:
        raise _fail("bad_field", f"{label}字段 {value} 超出范围 {low}-{high}")
    return value


def _parse_field(text: str, index: int) -> Set[int]:
    label = _FIELD_NAMES[index]
    low, high = _FIELD_RANGES[index]
    values: Set[int] = set()
    for part in text.split(","):
        if not part:
            raise _fail("bad_field", f"{label}字段列表里有空项")
        step = 1
        base = part
        if "/" in part:
            base, _, step_text = part.partition("/")
            if step_text.count("/") or not step_text.isdigit() or int(step_text) <= 0:
                raise _fail("bad_step", f"{label}字段的步长必须是正整数")
            step = int(step_text)
        if base == "*":
            lo, hi = low, high
        elif "-" in base:
            left, _, right = base.partition("-")
            if "-" in right or not left or not right:
                raise _fail("bad_field", f"{label}字段范围写法有误")
            lo = _int_in(left, low, high, label)
            hi = _int_in(right, low, high, label)
            if lo > hi:
                raise _fail("bad_field", f"{label}字段范围起点大于终点")
        else:
            value = _int_in(base, low, high, label)
            if step != 1:
                raise _fail("bad_step", f"{label}字段的步长只能跟在 * 或范围之后")
            values.add(value)
            continue
        for value in range(lo, hi + 1, step):
            values.add(value)
    if index == 4:  # 周日 0/7 等价；统一成 0
        values = {0 if value == 7 else value for value in values}
    return values


def _is_full(values: FrozenSet[int], index: int) -> bool:
    low, high = _FIELD_RANGES[index]
    expected = set(range(low, high + 1))
    if index == 4:
        expected.discard(7)
    return values == frozenset(expected)


def validate_timezone(name: str) -> str:
    text = str(name or "").strip()
    if not text:
        return "UTC"
    if len(text) > 64 or "/" not in text and text != "UTC":
        # 纯缩写（CST、PST）语义模糊，明确拒绝；UTC 由 tzdata 提供。
        raise _fail("bad_timezone", "时区必须是 IANA 名称（例如 Asia/Shanghai、America/New_York）")
    try:
        ZoneInfo(text)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise _fail("bad_timezone", f"未知时区 {text[:32]!r}：必须是 zoneinfo 可加载的 IANA 名称") from exc
    return text


class CronExpression:
    """解析后的 5 段表达式；构造经由 :func:`parse_cron`。"""

    __slots__ = ("source", "minutes", "hours", "days", "months", "weekdays", "_dom_restricted", "_dow_restricted")

    def __init__(self, source: str, fields: Tuple[Set[int], ...]):
        self.source = source
        self.minutes, self.hours, self.days, self.months, self.weekdays = (
            frozenset(item) for item in fields
        )
        self._dom_restricted = not _is_full(self.days, 2)
        self._dow_restricted = not _is_full(self.weekdays, 4)

    def _day_matches(self, day: date) -> bool:
        dom_ok = day.day in self.days
        dow_ok = (day.isoweekday() % 7) in self.weekdays
        if self._dom_restricted and self._dow_restricted:
            return dom_ok or dow_ok
        if self._dom_restricted:
            return dom_ok
        if self._dow_restricted:
            return dow_ok
        return True

    def matches(self, moment: datetime) -> bool:
        """按 ``moment`` 自带时区的墙上时间判断（秒不参与）。"""
        if moment.month not in self.months or not self._day_matches(moment.date()):
            return False
        return moment.hour in self.hours and moment.minute in self.minutes

    def next_fire(self, after: datetime, tz: str = "UTC") -> Optional[datetime]:
        """严格晚于 ``after`` 的下一个点火时刻（返回 UTC）。

        夏令时策略见模块文档：不存在的本地时间跳过，重复的本地时间只取第一次。
        """
        zone = ZoneInfo(validate_timezone(tz))
        base = (after.astimezone(zone) if after.tzinfo else after.replace(tzinfo=timezone.utc).astimezone(zone))
        start = base.replace(second=0, microsecond=0) + timedelta(minutes=1)
        day = start.date()
        for _ in range(MAX_HORIZON_DAYS + 1):
            if day.month in self.months and self._day_matches(day):
                for hour in sorted(self.hours):
                    for minute in sorted(self.minutes):
                        candidate = datetime(day.year, day.month, day.day, hour, minute, tzinfo=zone)
                        instant = candidate.astimezone(timezone.utc)
                        # 不存在的本地时间（春季前跳）：aware 相等比较的是 UTC 瞬间，
                        # 必须按墙上时间（naive）比对，否则 02:30 与折返后的 03:30 会「相等」。
                        roundtrip = instant.astimezone(zone)
                        if roundtrip.replace(tzinfo=None) != candidate.replace(tzinfo=None):
                            continue
                        # 重复的本地时间（秋季回拨）：只构造 fold=0 的第一次出现，天然不双发。
                        if after.tzinfo is None:
                            if instant.replace(tzinfo=None) > after:
                                return instant.replace(tzinfo=None)
                        elif instant > after:
                            return instant
            day += timedelta(days=1)
        return None


def parse_cron(value: object) -> CronExpression:
    text = " ".join(str(value if value is not None else "").split())
    if not text:
        raise _fail("bad_field_count", "cron 表达式不能为空")
    if len(text) > MAX_CRON_CHARS:
        raise _fail("bad_field_count", f"cron 表达式不得超过 {MAX_CRON_CHARS} 字符")
    if any(text.startswith(prefix) for prefix in _UNSUPPORTED_PREFIXES):
        raise _fail("unsupported", "不支持 @daily/@reboot 等宏，请写标准 5 段表达式")
    fields = text.split(" ")
    if len(fields) != 5:
        raise _fail(
            "bad_field_count",
            f"cron 必须是 5 段（分 时 日 月 周），实际是 {len(fields)} 段",
        )
    parsed = tuple(_parse_field(field, index) for index, field in enumerate(fields))
    if not parsed[0] or not parsed[1] or not parsed[2] or not parsed[3] or not parsed[4]:
        raise _fail("bad_field", "cron 字段展开后为空")
    return CronExpression(text, parsed)


__all__ = ("CronError", "CronExpression", "MAX_CRON_CHARS", "parse_cron", "validate_timezone")
