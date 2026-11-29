"""``popopx.schedule.negotiate.v1``：双人日程协商的开放、可验签状态机。

两端（手机、Mac Node、另一个 Studio Bot）交换的是**自包含的控制帧**：

``::POPOPX_SCHEDULE::v1::<b64url(envelope)>.<b64url(ed25519(signature)>>``

信封固定九个字段（``schema/kind/neg/from/round/at/nonce/key/body``），签名覆盖除签名本身
外的全部字节。隐私边界不是「约定不发正文」，而是三层结构闸：

1. 出站 ``body`` 由本模块从零构造，时段投影只产出 ``{start,end,tz}``；
2. 入站信封与 body 的键集合是**白名单**，多一个键（``title``/``attendees``/``notes``…）
   直接按 ``leaky_field`` 拒收，绝不会先存进账本再"以后清洗"；
3. 时段本身只接受 epoch 秒与 IANA 时区标签，日历正文没有任何代码路径可以进入帧。

状态机（双方各自在 ``schedule_negotiations`` 行上推进）：

``propose_slots → counter_slots → consensus_reached → confirmed / declined``

``consensus_reached`` 时双方各收到一张 ``::POPOPX_ECO::`` 确认卡片；只有**两侧都签名**的
``confirmed`` 帧都到齐，状态才落 ``confirmed``。协商阶段一个日历字节都不会写，写日历仍由
既有的提案/审批链路负责。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import re
import secrets
import time
from datetime import datetime, timezone as dt_timezone
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .database import Database, LedgerError
from .eco_cards import build_card, callback_for, frame_service_card, new_card_id

SCHEDULE_MARKER = "::POPOPX_SCHEDULE::"
SCHEDULE_SCHEMA = "popopx.schedule.negotiate.v1"
SCHEDULE_KINDS = (
    "propose_slots",
    "counter_slots",
    "consensus_reached",
    "confirmed",
    "declined",
)
ACTIVE_STATUSES = ("propose_slots", "counter_slots", "consensus_reached")
TERMINAL_STATUSES = ("confirmed", "declined", "expired")
COUNTER_REASONS = ("no_overlap", "prefer_other", "window")
DECLINE_REASONS = ("owner_declined", "peer_declined", "no_overlap", "round_limit", "expired")

MAX_SLOTS = 8
MIN_DURATION_MINUTES = 5
MAX_DURATION_MINUTES = 480
MAX_ROUNDS = 4
MAX_WINDOW_SECONDS = 90 * 24 * 3600
MAX_FRAME_CHARS = 8192
MAX_CLOCK_SKEW_SECONDS = 900.0
DEFAULT_TTL_SECONDS = 7 * 24 * 3600.0

ENVELOPE_KEYS = frozenset(
    {"schema", "kind", "neg", "from", "round", "at", "nonce", "key", "body"}
)
BODY_KEYS = {
    "propose_slots": frozenset({"timezone", "duration_minutes", "slots", "window"}),
    "counter_slots": frozenset({"timezone", "slots", "reason"}),
    "consensus_reached": frozenset({"timezone", "slot", "digest"}),
    "confirmed": frozenset({"slot", "digest"}),
    "declined": frozenset({"reason"}),
}
SLOT_KEYS = frozenset({"start", "end", "tz"})
WINDOW_KEYS = frozenset({"start", "end"})

#: 任何日历正文/参与者/联系方式字段都不得出现在帧里。白名单已经挡住未知键；这份清单是
#: 第二道可读证据，并覆盖嵌套结构里的同名键。
FORBIDDEN_KEYS = frozenset(
    {
        "alarm",
        "attendee",
        "attendees",
        "calendar",
        "categories",
        "comment",
        "content",
        "description",
        "details",
        "email",
        "event",
        "exdate",
        "file",
        "filename",
        "location",
        "meeting",
        "message",
        "name",
        "note",
        "notes",
        "organizer",
        "path",
        "phone",
        "rrule",
        "rsvp",
        "subject",
        "summary",
        "text",
        "title",
        "uid",
        "url",
    }
)

_NEG_RE = re.compile(r"^[a-z0-9_-]{3,64}$")
_LOCAL_ID_RE = _NEG_RE
_IDENTITY_RE = re.compile(r"^[A-Za-z0-9_.:@+\-]{1,128}$")
_TZ_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_+\-/]{0,63}$")
_NONCE_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


class ScheduleError(RuntimeError):
    """协议/状态/隐私错误；``code`` 是稳定错误码，message 可安全回显。"""

    def __init__(self, code: str, message: str, *, detail: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail

    def as_dict(self) -> Dict[str, Any]:
        return {"code": self.code, "message": self.message, "detail": self.detail}


# ------------------------------------------------------------------- encoding
def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(text: Any) -> Optional[bytes]:
    try:
        return base64.urlsafe_b64decode(str(text or "") + "=" * (-len(str(text or "")) % 4))
    except (TypeError, ValueError):
        return None


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ScheduleError("unserializable", f"帧内容不可序列化：{exc}") from exc


def _clean_identity(value: Any) -> str:
    text = str(value or "").strip()
    if not _IDENTITY_RE.match(text):
        raise ScheduleError("bad_identity", f"身份标识非法：{text!r}")
    return text


def _clean_neg(value: Any) -> str:
    text = str(value or "").strip()
    if not _NEG_RE.match(text):
        raise ScheduleError("bad_neg", f"协商号非法：{text!r}")
    return text


def _timezone(label: Any, *, default: str = "UTC") -> str:
    text = str(label or "").strip() or default
    if not _TZ_RE.match(text):
        raise ScheduleError("bad_timezone", f"时区标签非法：{text!r}")
    try:
        ZoneInfo(text)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ScheduleError("bad_timezone", f"未知时区 {text!r}") from exc
    return text


def _epoch(value: Any) -> int:
    if isinstance(value, bool):
        raise ScheduleError("bad_slot", "时间戳不能是布尔值")
    if isinstance(value, (int, float)):
        seconds = float(value)
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            raise ScheduleError("bad_slot", "时间戳为空")
        try:
            seconds = float(text)
        except ValueError:
            try:
                moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ScheduleError("bad_slot", f"时间戳格式无法识别：{text!r}") from exc
            if moment.tzinfo is None:
                raise ScheduleError("bad_slot", "ISO 时间必须带时区")
            seconds = moment.timestamp()
    else:
        raise ScheduleError("bad_slot", f"时间戳类型非法：{type(value).__name__}")
    if not math.isfinite(seconds) or seconds < 0 or seconds > 4102444800:
        raise ScheduleError("bad_slot", "时间戳超出合理范围")
    return int(round(seconds))


def _guard_privacy(value: Any, *, depth: int = 0) -> None:
    if depth > 8:
        raise ScheduleError("leaky_field", "帧结构嵌套过深")
    if isinstance(value, Mapping):
        for key, child in value.items():
            if str(key).strip().lower() in FORBIDDEN_KEYS:
                raise ScheduleError("leaky_field", f"帧内出现禁止字段 {key!r}")
            _guard_privacy(child, depth=depth + 1)
    elif isinstance(value, (list, tuple)):
        for child in value:
            _guard_privacy(child, depth=depth + 1)


def _strict_keys(value: Mapping[str, Any], allowed: Iterable[str], label: str) -> None:
    unknown = sorted(set(value) - set(allowed))
    if unknown:
        raise ScheduleError("leaky_field", f"{label}包含未授权字段：{unknown}")


def project_slots(slots: Iterable[Any], *, timezone: str) -> List[Dict[str, Any]]:
    """把任意来源的空闲时段投影成 ``[{start,end,tz}]``（白名单投影，只此三键）。

    输入里的 ``title``/``attendees``/``location`` 没有代码路径进入输出。忙段（``busy``
    为真、``free`` 为假）直接丢弃；重叠/相接的时段合并，最多 ``MAX_SLOTS`` 段。
    """
    zone = _timezone(timezone)
    picked: List[Tuple[int, int]] = []
    for raw in slots or ():
        if isinstance(raw, Mapping):
            if raw.get("busy") is True or raw.get("free") is False:
                continue
            start_value, end_value = raw.get("start"), raw.get("end")
        elif isinstance(raw, (tuple, list)) and len(raw) == 2:
            start_value, end_value = raw
        else:
            continue
        try:
            start = _epoch(start_value)
            end = _epoch(end_value)
        except ScheduleError:
            continue
        if end > start:
            picked.append((start, end))
    picked.sort()
    merged: List[List[int]] = []
    for start, end in picked:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [{"start": start, "end": end, "tz": zone} for start, end in merged[:MAX_SLOTS]]


def _slot(raw: Any) -> Dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise ScheduleError("bad_slot", "时段必须是对象")
    _strict_keys(raw, SLOT_KEYS, "时段")
    start = _epoch(raw.get("start"))
    end = _epoch(raw.get("end"))
    if end <= start:
        raise ScheduleError("bad_slot", "时段结束必须晚于开始")
    zone = _timezone(raw.get("tz"))
    return {"start": start, "end": end, "tz": zone}


def _slots(raw: Any, *, label: str) -> List[Dict[str, Any]]:
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)) or not raw:
        raise ScheduleError("bad_slot", f"{label}至少需要一个时段")
    if len(raw) > MAX_SLOTS:
        raise ScheduleError("bad_slot", f"{label}最多 {MAX_SLOTS} 段")
    projected = [_slot(item) for item in raw]
    projected.sort(key=lambda item: (item["start"], item["end"]))
    for previous, current in zip(projected, projected[1:]):
        if current["start"] < previous["end"]:
            raise ScheduleError("bad_slot", f"{label}存在重叠时段")
    return projected


def _duration(value: Any) -> int:
    if isinstance(value, bool):
        raise ScheduleError("bad_duration", "时长不能是布尔值")
    try:
        minutes = int(value)
    except (TypeError, ValueError) as exc:
        raise ScheduleError("bad_duration", f"时长非法：{value!r}") from exc
    if not MIN_DURATION_MINUTES <= minutes <= MAX_DURATION_MINUTES:
        raise ScheduleError(
            "bad_duration",
            f"时长必须在 {MIN_DURATION_MINUTES}–{MAX_DURATION_MINUTES} 分钟",
        )
    return minutes


def _window(raw: Any) -> Optional[Dict[str, int]]:
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise ScheduleError("bad_window", "window 必须是对象")
    _strict_keys(raw, WINDOW_KEYS, "协商窗口")
    start = _epoch(raw.get("start"))
    end = _epoch(raw.get("end"))
    if end <= start:
        raise ScheduleError("bad_window", "窗口结束必须晚于开始")
    if end - start > MAX_WINDOW_SECONDS:
        raise ScheduleError("bad_window", "协商窗口超过 90 天")
    return {"start": start, "end": end}


def _merge_ranges(ranges: Iterable[Tuple[int, int]]) -> List[Tuple[int, int]]:
    ordered = sorted(ranges)
    merged: List[List[int]] = []
    for start, end in ordered:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def _overlaps(
    owner_slots: Sequence[Mapping[str, Any]],
    peer_slots: Sequence[Mapping[str, Any]],
    *,
    duration_minutes: int,
    window: Optional[Mapping[str, int]] = None,
) -> List[Dict[str, int]]:
    left = _merge_ranges((int(s["start"]), int(s["end"])) for s in owner_slots)
    right = _merge_ranges((int(s["start"]), int(s["end"])) for s in peer_slots)
    result: List[Tuple[int, int]] = []
    i = j = 0
    while i < len(left) and j < len(right):
        start = max(left[i][0], right[j][0])
        end = min(left[i][1], right[j][1])
        if start < end:
            result.append((start, end))
        if left[i][1] <= right[j][1]:
            i += 1
        else:
            j += 1
    if window:
        lo, hi = int(window["start"]), int(window["end"])
        result = [(max(a, lo), min(b, hi)) for a, b in result if min(b, hi) > max(a, lo)]
    need = duration_minutes * 60
    return [{"start": a, "end": b} for a, b in _merge_ranges(result) if b - a >= need]


def consensus_digest(negotiation_id: str, round_number: int, slot: Mapping[str, Any]) -> str:
    body = {
        "neg": negotiation_id,
        "round": int(round_number),
        "slot": {"start": int(slot["start"]), "end": int(slot["end"]), "tz": str(slot["tz"])},
    }
    return hashlib.sha256(_canonical(body)).hexdigest()


def canonical_envelope(envelope: Mapping[str, Any]) -> bytes:
    """签名体：九个信封字段按固定排序、无空白；签名本身不在其中。"""
    body = {
        "at": envelope["at"],
        "body": envelope["body"],
        "from": envelope["from"],
        "key": envelope["key"],
        "kind": envelope["kind"],
        "neg": envelope["neg"],
        "nonce": envelope["nonce"],
        "round": envelope["round"],
        "schema": envelope["schema"],
    }
    return _canonical(body)


def _signing_key(secret: str, identity: str):
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except Exception as exc:  # noqa: BLE001 - 依赖缺失必须 fail closed
        raise ScheduleError("crypto_unavailable", "缺少 Ed25519 依赖，拒绝启用日程协商") from exc
    if not secret:
        raise ScheduleError("crypto_unavailable", "日程协商签名密钥为空")
    seed = hmac.new(
        secret.encode("utf-8"),
        b"popopx.schedule.negotiate.v1/signing/" + identity.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    return Ed25519PrivateKey.from_private_bytes(seed)


def public_key_for(secret: str, identity: str) -> str:
    """由本机 A2A 主密钥确定性派生每个 Bot 的 Ed25519 公钥（b64url）。"""
    try:
        from cryptography.hazmat.primitives import serialization

        private = _signing_key(secret, identity)
        raw = private.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
    except ScheduleError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ScheduleError("crypto_unavailable", f"无法派生签名公钥：{exc}") from exc
    return _b64url(raw)


def is_schedule_frame(text: Any) -> bool:
    return isinstance(text, str) and text.strip().startswith(SCHEDULE_MARKER + "v1::")


def _normalize_body(kind: str, raw: Any) -> Dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise ScheduleError("bad_frame", "body 必须是对象")
    _strict_keys(raw, BODY_KEYS[kind], f"{kind} body")
    _guard_privacy(raw)
    if kind == "propose_slots":
        zone = _timezone(raw.get("timezone"))
        duration = _duration(raw.get("duration_minutes"))
        slots = _slots(raw.get("slots"), label="候选时段")
        body: Dict[str, Any] = {
            "timezone": zone,
            "duration_minutes": duration,
            "slots": slots,
        }
        window = _window(raw.get("window"))
        if window:
            body["window"] = window
        return body
    if kind == "counter_slots":
        zone = _timezone(raw.get("timezone"))
        slots = _slots(raw.get("slots"), label="还价时段")
        reason = str(raw.get("reason") or "no_overlap")
        if reason not in COUNTER_REASONS:
            raise ScheduleError("bad_reason", f"还价原因非法：{reason!r}")
        return {"timezone": zone, "slots": slots, "reason": reason}
    if kind == "consensus_reached":
        zone = _timezone(raw.get("timezone"))
        slot = _slot(raw.get("slot"))
        digest = str(raw.get("digest") or "")
        if not _DIGEST_RE.match(digest):
            raise ScheduleError("bad_digest", "共识摘要必须是 64 位小写十六进制")
        return {"timezone": zone, "slot": slot, "digest": digest}
    if kind == "confirmed":
        slot = _slot(raw.get("slot"))
        digest = str(raw.get("digest") or "")
        if not _DIGEST_RE.match(digest):
            raise ScheduleError("bad_digest", "确认摘要必须是 64 位小写十六进制")
        return {"slot": slot, "digest": digest}
    reason = str(raw.get("reason") or "peer_declined")
    if reason not in DECLINE_REASONS:
        raise ScheduleError("bad_reason", f"拒绝原因非法：{reason!r}")
    return {"reason": reason}


def parse_frame(text: Any, *, now: Optional[float] = None) -> Dict[str, Any]:
    """解析 + 形状校验（不验签）。返回的 ``sig`` 是 base64url 签名原文。"""
    if not isinstance(text, str):
        raise ScheduleError("bad_frame", "帧必须是字符串")
    trimmed = text.strip()
    prefix = SCHEDULE_MARKER + "v1::"
    if not trimmed.startswith(prefix):
        raise ScheduleError("bad_frame", f"帧前缀必须是 {prefix}")
    if len(trimmed) > MAX_FRAME_CHARS:
        raise ScheduleError("bad_frame", "帧超过长度上限")
    token = trimmed[len(prefix):]
    if not token or any(char.isspace() for char in token):
        raise ScheduleError("bad_frame", "帧必须是单个 token")
    parts = token.split(".")
    if len(parts) != 2:
        raise ScheduleError("bad_frame", "帧必须由负载与签名两段组成")
    payload_raw = _b64url_decode(parts[0])
    signature_raw = _b64url_decode(parts[1])
    if payload_raw is None or signature_raw is None or len(signature_raw) != 64:
        raise ScheduleError("bad_frame", "帧的 base64url 或签名长度非法")
    try:
        envelope = json.loads(payload_raw.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        raise ScheduleError("bad_frame", f"帧负载不是合法 JSON：{exc}") from exc
    if not isinstance(envelope, Mapping):
        raise ScheduleError("bad_frame", "帧负载必须是对象")
    _strict_keys(envelope, ENVELOPE_KEYS, "信封")
    _guard_privacy(envelope)
    if envelope.get("schema") != SCHEDULE_SCHEMA:
        raise ScheduleError("bad_schema", f"schema 必须是 {SCHEDULE_SCHEMA}")
    kind = str(envelope.get("kind") or "")
    if kind not in SCHEDULE_KINDS:
        raise ScheduleError("bad_kind", f"未知帧类型 {kind!r}")
    negotiation_id = _clean_neg(envelope.get("neg"))
    sender = _clean_identity(envelope.get("from"))
    round_number = envelope.get("round")
    if isinstance(round_number, bool) or not isinstance(round_number, int) or not 1 <= round_number <= 64:
        raise ScheduleError("bad_round", "round 必须是 1–64 的整数")
    at = str(envelope.get("at") or "")
    try:
        moment = datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ScheduleError("bad_at", f"at 不是 ISO 时间：{at!r}") from exc
    if moment.tzinfo is None:
        raise ScheduleError("bad_at", "at 必须带时区")
    reference = time.time() if now is None else float(now)
    if abs(reference - moment.timestamp()) > MAX_CLOCK_SKEW_SECONDS:
        raise ScheduleError("stale_frame", "帧时间超出允许的时钟偏差")
    nonce = str(envelope.get("nonce") or "")
    if not _NONCE_RE.match(nonce):
        raise ScheduleError("bad_nonce", "nonce 形状非法")
    key = str(envelope.get("key") or "")
    key_raw = _b64url_decode(key)
    if key_raw is None or len(key_raw) != 32:
        raise ScheduleError("bad_key", "公钥必须是 32 字节 Ed25519 公钥")
    body = _normalize_body(kind, envelope.get("body"))
    return {
        "schema": SCHEDULE_SCHEMA,
        "kind": kind,
        "neg": negotiation_id,
        "from": sender,
        "round": round_number,
        "at": at,
        "nonce": nonce,
        "key": key,
        "body": body,
        "sig": _b64url(signature_raw),
    }


def verify_frame(envelope: Mapping[str, Any]) -> bool:
    """Ed25519 验签；任何依赖/形状错误都返回 ``False``（fail closed）。"""
    key_raw = _b64url_decode(envelope.get("key"))
    signature_raw = _b64url_decode(envelope.get("sig"))
    if key_raw is None or len(key_raw) != 32 or signature_raw is None or len(signature_raw) != 64:
        return False
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        Ed25519PublicKey.from_public_bytes(key_raw).verify(
            signature_raw, canonical_envelope(envelope)
        )
        return True
    except Exception:  # noqa: BLE001 - 验签失败一律不信
        return False


def _iso_now(moment: float) -> str:
    return (
        datetime.fromtimestamp(float(moment), dt_timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _display(ts: int, zone: str, *, utc: bool = False) -> str:
    if utc:
        moment = datetime.fromtimestamp(int(ts), dt_timezone.utc)
        return moment.strftime("%Y-%m-%d %H:%M") + " UTC"
    try:
        moment = datetime.fromtimestamp(int(ts), ZoneInfo(zone))
    except (ZoneInfoNotFoundError, ValueError):
        moment = datetime.fromtimestamp(int(ts), dt_timezone.utc)
    return moment.strftime("%Y-%m-%d %H:%M")


class ScheduleNegotiator:
    """一个 Bot 的日程协商端点；每次入站帧返回要回发的帧，不自己碰网络。

    ``free_slots`` 是主人的空闲来源（可调用对象或序列），入站 ``propose_slots`` 与每次
    还价都会重新投影它——冲突重算永远基于最新空闲表，而不是上一帧的缓存。
    """

    def __init__(
        self,
        db: Database,
        bot_id: str,
        secret: str,
        *,
        identity: str = "",
        base_timezone: str = "UTC",
        free_slots: Optional[Callable[[], Iterable[Any]] | Iterable[Any]] = None,
        clock: Callable[[], float] = time.time,
        max_rounds: int = MAX_ROUNDS,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
    ) -> None:
        if not _LOCAL_ID_RE.match(str(bot_id or "")):
            raise ScheduleError("bad_identity", f"bot_id 非法：{bot_id!r}")
        self.db = db
        self.bot_id = bot_id
        self.identity = _clean_identity(identity or bot_id)
        self.owner_timezone = _timezone(base_timezone, default="UTC")
        self.free_slots = free_slots
        self.clock = clock
        self.max_rounds = max(2, min(int(max_rounds), 8))
        self.ttl_seconds = max(300.0, float(ttl_seconds))
        self._private = _signing_key(secret, self.identity)
        self.public_key = public_key_for(secret, self.identity)

    # ------------------------------------------------------------------ frames
    def _build_frame(
        self, kind: str, negotiation_id: str, round_number: int, body: Mapping[str, Any]
    ) -> Tuple[str, Dict[str, Any]]:
        envelope = {
            "schema": SCHEDULE_SCHEMA,
            "kind": kind,
            "neg": negotiation_id,
            "from": self.identity,
            "round": int(round_number),
            "at": _iso_now(self.clock()),
            "nonce": _b64url(secrets.token_bytes(18)),
            "key": self.public_key,
            "body": dict(body),
        }
        _guard_privacy(envelope)
        try:
            signature = self._private.sign(canonical_envelope(envelope))
        except Exception as exc:  # noqa: BLE001
            raise ScheduleError("sign_failed", f"签名失败：{exc}") from exc
        payload = _b64url(_canonical(envelope))
        sig = _b64url(signature)
        frame = f"{SCHEDULE_MARKER}v1::{payload}.{sig}"
        if len(frame) > MAX_FRAME_CHARS:
            raise ScheduleError("frame_too_large", "帧超过长度上限")
        signed = dict(envelope)
        signed["sig"] = sig
        return frame, signed

    # ------------------------------------------------------------------ public
    def start(
        self,
        peer_identity: str,
        slots: Iterable[Any],
        *,
        timezone: str = "",
        duration_minutes: int = 30,
        window: Optional[Mapping[str, Any]] = None,
        peer_label: str = "",
        expires_at: float = 0.0,
    ) -> Dict[str, Any]:
        """主人侧发起协商：投影空闲时段、落一条 ``propose_slots`` 并产出待发帧。"""
        peer = _clean_identity(peer_identity)
        if peer == self.identity:
            raise ScheduleError("self_frame", "不能与自己协商")
        zone = _timezone(timezone or self.owner_timezone, default="UTC")
        duration = _duration(duration_minutes)
        projected = project_slots(slots, timezone=zone)
        if not projected:
            raise ScheduleError("no_slots", "没有可用于协商的空闲时段")
        if self.db.find_open_schedule(self.bot_id, peer) is not None:
            raise ScheduleError("bad_state", "与该对端已有进行中的协商")
        window_body = _window(window) or {
            "start": projected[0]["start"],
            "end": projected[-1]["end"],
        }
        record = self.db.create_schedule_negotiation(
            self.bot_id,
            peer,
            peer_label=str(peer_label or "")[:80],
            status="propose_slots",
            initiator="owner",
            owner_timezone=zone,
            peer_timezone=zone,
            window_start=window_body["start"],
            window_end=window_body["end"],
            duration_minutes=duration,
            owner_slots=projected,
            expires_at=float(expires_at) or self.clock() + self.ttl_seconds,
        )
        record = self.db.update_schedule_negotiation(
            self.bot_id, record["negotiation_id"], owner_key=self.public_key
        )
        self._event(record, "propose_created", data={"slots": len(projected), "round": 1})
        frame, _signed = self._build_frame(
            "propose_slots",
            record["negotiation_id"],
            1,
            {
                "timezone": zone,
                "duration_minutes": duration,
                "slots": projected,
                "window": window_body,
            },
        )
        return {"negotiation": record, "frame": frame, "card": None, "card_text": ""}

    def handle_frame(self, text: Any) -> Dict[str, Any]:
        """处理一条入站帧，返回 ``{negotiation, reply_frame, card, card_text}``。"""
        envelope = parse_frame(text, now=self.clock())
        if not verify_frame(envelope):
            raise ScheduleError("bad_signature", "帧签名校验失败")
        if envelope["from"] == self.identity:
            raise ScheduleError("self_frame", "拒绝处理自己签出的帧")
        if not self.db.remember_schedule_nonce(
            envelope["nonce"], envelope["neg"], bot_id=self.bot_id
        ):
            raise ScheduleError("replay", "帧 nonce 已使用过")
        kind = envelope["kind"]
        if kind == "propose_slots":
            return self._on_propose(envelope)
        record = self._load_for_peer(envelope)
        if kind == "counter_slots":
            return self._on_counter(record, envelope)
        if kind == "consensus_reached":
            return self._on_consensus(record, envelope)
        if kind == "confirmed":
            return self._on_confirmed(record, envelope)
        return self._on_declined(record, envelope)

    def approve(self, negotiation_id: str, *, approve: bool = True) -> Dict[str, Any]:
        """主人确认/拒绝共识。确认只落本侧签名；两侧都签名后才算 ``confirmed``。"""
        record = self.db.get_schedule_negotiation(self.bot_id, _clean_neg(negotiation_id))
        if record is None:
            raise ScheduleError("not_found", "协商不存在")
        if record["status"] != "consensus_reached":
            raise ScheduleError("bad_state", f"协商状态 {record['status']} 不能审批")
        if not approve:
            frame, _signed = self._build_frame(
                "declined",
                record["negotiation_id"],
                int(record["round"]),
                {"reason": "owner_declined"},
            )
            updated = self.db.update_schedule_negotiation(
                self.bot_id,
                record["negotiation_id"],
                status="declined",
                last_error="owner_declined",
            )
            self._event(updated, "declined", level="warn", data={"reason": "owner_declined"})
            return {"negotiation": updated, "frame": frame, "status": "declined"}
        if record["owner_sig"]:
            self._event(record, "approve_duplicate")
            return {"negotiation": record, "frame": "", "status": record["status"]}
        slot = record["agreed_slot"] or {}
        digest = str(record["consensus_digest"] or "")
        frame, signed = self._build_frame(
            "confirmed",
            record["negotiation_id"],
            int(record["round"]),
            {"slot": slot, "digest": digest},
        )
        status = "confirmed" if record["peer_sig"] else "consensus_reached"
        updated = self.db.update_schedule_negotiation(
            self.bot_id,
            record["negotiation_id"],
            owner_sig=signed["sig"],
            owner_signed_at=self.clock(),
            status=status,
        )
        self._event(
            updated,
            "confirmed" if status == "confirmed" else "owner_confirmed",
            data={"round": int(updated["round"])},
        )
        return {"negotiation": updated, "frame": frame, "status": status}

    def decline(self, negotiation_id: str, *, reason: str = "owner_declined") -> Dict[str, Any]:
        if reason not in DECLINE_REASONS:
            raise ScheduleError("bad_reason", f"拒绝原因非法：{reason!r}")
        record = self.db.get_schedule_negotiation(self.bot_id, _clean_neg(negotiation_id))
        if record is None:
            raise ScheduleError("not_found", "协商不存在")
        if record["status"] in TERMINAL_STATUSES:
            raise ScheduleError("bad_state", f"协商已经结束（{record['status']}）")
        frame, _signed = self._build_frame(
            "declined", record["negotiation_id"], int(record["round"]), {"reason": reason}
        )
        updated = self.db.update_schedule_negotiation(
            self.bot_id, record["negotiation_id"], status="declined", last_error=reason
        )
        self._event(updated, "declined", level="warn", data={"reason": reason})
        return {"negotiation": updated, "frame": frame, "status": "declined"}

    def tick(self) -> Dict[str, Any]:
        """TTL 收尾：过期协商置 ``expired``；顺带清理 30 天前的 nonce。"""
        now = self.clock()
        expired: List[str] = []
        for record in self.db.list_schedule_negotiations(self.bot_id, limit=500):
            if record["status"] not in ACTIVE_STATUSES:
                continue
            if record["expires_at"] and float(record["expires_at"]) <= now:
                updated = self.db.update_schedule_negotiation(
                    self.bot_id, record["negotiation_id"], status="expired"
                )
                self._event(updated, "expired", level="warn")
                expired.append(record["negotiation_id"])
        pruned = self.db.prune_schedule_nonces(now - 30 * 24 * 3600)
        return {"expired": len(expired), "ids": expired, "nonces_pruned": pruned}

    # ------------------------------------------------------------------ inbound
    def _load_for_peer(self, envelope: Mapping[str, Any]) -> Dict[str, Any]:
        record = self.db.get_schedule_negotiation(self.bot_id, envelope["neg"])
        if record is None:
            raise ScheduleError("not_found", "协商不存在")
        if record["peer_identity"] != envelope["from"]:
            raise ScheduleError("peer_mismatch", "帧来源与协商对端不一致")
        if record["status"] in TERMINAL_STATUSES:
            raise ScheduleError("bad_state", f"协商已经结束（{record['status']}）")
        if record["expires_at"] and float(record["expires_at"]) <= self.clock():
            self.db.update_schedule_negotiation(
                self.bot_id, record["negotiation_id"], status="expired"
            )
            raise ScheduleError("expired", "协商已过期")
        if record["peer_key"] and record["peer_key"] != envelope["key"]:
            raise ScheduleError("key_mismatch", "对端公钥与首次记录不一致")
        if not record["peer_key"]:
            record = self.db.update_schedule_negotiation(
                self.bot_id, record["negotiation_id"], peer_key=envelope["key"]
            )
        return record

    def _owner_slots(self, timezone: str) -> List[Dict[str, Any]]:
        source = self.free_slots() if callable(self.free_slots) else self.free_slots
        if source is None:
            return []
        if hasattr(source, "__await__"):
            raise ScheduleError("free_slots_must_be_sync", "free_slots 必须是同步来源")
        return project_slots(source, timezone=timezone)

    def _on_propose(self, envelope: Mapping[str, Any]) -> Dict[str, Any]:
        body = envelope["body"]
        if self.db.get_schedule_negotiation(self.bot_id, envelope["neg"]) is not None:
            raise ScheduleError("bad_state", "协商号已存在")
        if self.db.find_open_schedule(self.bot_id, envelope["from"]) is not None:
            raise ScheduleError("bad_state", "与该对端已有进行中的协商")
        peer_slots = body["slots"]
        peer_zone = body["timezone"]
        duration = int(body["duration_minutes"])
        window_body = body.get("window") or {
            "start": peer_slots[0]["start"],
            "end": peer_slots[-1]["end"],
        }
        own = self._owner_slots(self.owner_timezone)
        record = self.db.create_schedule_negotiation(
            self.bot_id,
            envelope["from"],
            negotiation_id=envelope["neg"],
            status="propose_slots",
            initiator="peer",
            owner_timezone=self.owner_timezone,
            peer_timezone=peer_zone,
            window_start=window_body["start"],
            window_end=window_body["end"],
            duration_minutes=duration,
            owner_slots=own,
            peer_slots=peer_slots,
            expires_at=self.clock() + self.ttl_seconds,
        )
        record = self.db.update_schedule_negotiation(
            self.bot_id,
            record["negotiation_id"],
            owner_key=self.public_key,
            peer_key=envelope["key"],
        )
        self._event(record, "propose_received", data={"slots": len(peer_slots), "round": 1})
        overlap = _overlaps(
            own, peer_slots, duration_minutes=duration, window=window_body
        )
        if overlap:
            slot = {
                "start": overlap[0]["start"],
                "end": overlap[0]["start"] + duration * 60,
                "tz": self.owner_timezone,
            }
            digest = consensus_digest(record["negotiation_id"], envelope["round"], slot)
            updated = self.db.update_schedule_negotiation(
                self.bot_id,
                record["negotiation_id"],
                status="consensus_reached",
                round=envelope["round"],
                agreed_slot=slot,
                consensus_digest=digest,
            )
            card, card_text = self._approval_card(updated)
            self._event(updated, "consensus_reached", data={"round": envelope["round"]})
            reply, _signed = self._build_frame(
                "consensus_reached",
                updated["negotiation_id"],
                int(updated["round"]),
                {"timezone": self.owner_timezone, "slot": slot, "digest": digest},
            )
            return self._result(updated, reply, card, card_text)
        if own and envelope["round"] < self.max_rounds:
            round_number = envelope["round"] + 1
            updated = self.db.update_schedule_negotiation(
                self.bot_id, record["negotiation_id"], status="counter_slots", round=round_number
            )
            reply, _signed = self._build_frame(
                "counter_slots",
                updated["negotiation_id"],
                round_number,
                {"timezone": self.owner_timezone, "slots": own, "reason": "no_overlap"},
            )
            self._event(updated, "counter_sent", data={"round": round_number, "slots": len(own)})
            return self._result(updated, reply, None, "")
        updated = self.db.update_schedule_negotiation(
            self.bot_id,
            record["negotiation_id"],
            status="declined",
            last_error="no_overlap",
        )
        reply, _signed = self._build_frame(
            "declined",
            updated["negotiation_id"],
            int(updated["round"]),
            {"reason": "no_overlap"},
        )
        self._event(updated, "declined", level="warn", data={"reason": "no_overlap"})
        return self._result(updated, reply, None, "")

    def _on_counter(self, record: Mapping[str, Any], envelope: Mapping[str, Any]) -> Dict[str, Any]:
        if record["status"] not in ("propose_slots", "counter_slots"):
            raise ScheduleError("bad_state", f"状态 {record['status']} 不接受还价")
        body = envelope["body"]
        peer_slots = body["slots"]
        duration = int(record["duration_minutes"])
        window = {
            "start": int(record["window_start"]),
            "end": int(record["window_end"]),
        } if record["window_end"] > record["window_start"] else None
        round_number = max(int(record["round"]) + 1, int(envelope["round"]))
        base = self.db.update_schedule_negotiation(
            self.bot_id,
            record["negotiation_id"],
            peer_slots=peer_slots,
            peer_timezone=body["timezone"],
            round=round_number,
        )
        self._event(
            base,
            "counter_received",
            data={"round": round_number, "slots": len(peer_slots)},
        )
        own = list(base["owner_slots"] or [])
        overlap = _overlaps(own, peer_slots, duration_minutes=duration, window=window)
        if overlap:
            slot = {
                "start": overlap[0]["start"],
                "end": overlap[0]["start"] + duration * 60,
                "tz": base["owner_timezone"],
            }
            digest = consensus_digest(base["negotiation_id"], round_number, slot)
            updated = self.db.update_schedule_negotiation(
                self.bot_id,
                base["negotiation_id"],
                status="consensus_reached",
                agreed_slot=slot,
                consensus_digest=digest,
            )
            card, card_text = self._approval_card(updated)
            self._event(updated, "consensus_reached", data={"round": round_number})
            reply, _signed = self._build_frame(
                "consensus_reached",
                updated["negotiation_id"],
                round_number,
                {"timezone": updated["owner_timezone"], "slot": slot, "digest": digest},
            )
            return self._result(updated, reply, card, card_text)
        if round_number >= self.max_rounds:
            updated = self.db.update_schedule_negotiation(
                self.bot_id,
                base["negotiation_id"],
                status="declined",
                last_error="round_limit",
            )
            reply, _signed = self._build_frame(
                "declined",
                updated["negotiation_id"],
                round_number,
                {"reason": "round_limit"},
            )
            self._event(updated, "declined", level="warn", data={"reason": "round_limit"})
            return self._result(updated, reply, None, "")
        fresh = self._owner_slots(base["owner_timezone"]) or own
        if not fresh:
            updated = self.db.update_schedule_negotiation(
                self.bot_id,
                base["negotiation_id"],
                status="declined",
                last_error="no_overlap",
            )
            reply, _signed = self._build_frame(
                "declined", updated["negotiation_id"], round_number, {"reason": "no_overlap"}
            )
            self._event(updated, "declined", level="warn", data={"reason": "no_overlap"})
            return self._result(updated, reply, None, "")
        updated = self.db.update_schedule_negotiation(
            self.bot_id,
            base["negotiation_id"],
            status="counter_slots",
            owner_slots=fresh,
        )
        reply, _signed = self._build_frame(
            "counter_slots",
            updated["negotiation_id"],
            round_number,
            {"timezone": updated["owner_timezone"], "slots": fresh, "reason": "no_overlap"},
        )
        self._event(updated, "counter_sent", data={"round": round_number, "slots": len(fresh)})
        return self._result(updated, reply, None, "")

    def _on_consensus(self, record: Mapping[str, Any], envelope: Mapping[str, Any]) -> Dict[str, Any]:
        if record["status"] not in ("propose_slots", "counter_slots"):
            raise ScheduleError("bad_state", f"状态 {record['status']} 不接受共识帧")
        body = envelope["body"]
        slot = body["slot"]
        round_number = int(envelope["round"])
        expected = consensus_digest(record["negotiation_id"], round_number, slot)
        if expected != body["digest"]:
            raise ScheduleError("bad_digest", "共识摘要不匹配")
        if not _contains(record["owner_slots"], slot):
            raise ScheduleError("bad_slot", "共识时段不在主人空闲范围内")
        if record["peer_slots"] and not _contains(record["peer_slots"], slot):
            raise ScheduleError("bad_slot", "共识时段不在对端候选范围内")
        updated = self.db.update_schedule_negotiation(
            self.bot_id,
            record["negotiation_id"],
            status="consensus_reached",
            round=round_number,
            peer_timezone=body["timezone"],
            agreed_slot=slot,
            consensus_digest=expected,
        )
        card, card_text = self._approval_card(updated)
        self._event(updated, "consensus_reached", data={"round": round_number})
        return self._result(updated, None, card, card_text)

    def _on_confirmed(self, record: Mapping[str, Any], envelope: Mapping[str, Any]) -> Dict[str, Any]:
        if record["status"] not in ("consensus_reached", "confirmed"):
            raise ScheduleError("bad_state", f"状态 {record['status']} 不接受确认帧")
        body = envelope["body"]
        slot = body["slot"]
        if slot != record["agreed_slot"]:
            raise ScheduleError("bad_digest", "确认时段与共识不一致")
        if body["digest"] != record["consensus_digest"]:
            raise ScheduleError("bad_digest", "确认摘要与共识不一致")
        status = "confirmed" if record["owner_sig"] else "consensus_reached"
        updated = self.db.update_schedule_negotiation(
            self.bot_id,
            record["negotiation_id"],
            peer_sig=envelope["sig"],
            peer_signed_at=self.clock(),
            status=status,
        )
        self._event(
            updated,
            "confirmed" if status == "confirmed" else "peer_confirmed",
            data={"round": int(updated["round"])},
        )
        return self._result(updated, None, None, "")

    def _on_declined(self, record: Mapping[str, Any], envelope: Mapping[str, Any]) -> Dict[str, Any]:
        reason = envelope["body"]["reason"]
        updated = self.db.update_schedule_negotiation(
            self.bot_id, record["negotiation_id"], status="declined", last_error=reason
        )
        self._event(updated, "declined", level="warn", data={"reason": reason})
        return self._result(updated, None, None, "")

    # ------------------------------------------------------------------ cards
    def _approval_card(self, record: Mapping[str, Any]) -> Tuple[Dict[str, Any], str]:
        slot = record.get("agreed_slot") or {}
        if not slot:
            raise ScheduleError("bad_state", "没有共识时段，无法生成确认卡片")
        zone = str(record.get("owner_timezone") or "UTC")
        start, end = int(slot["start"]), int(slot["end"])
        card_id = str(record.get("card_id") or "") or new_card_id("ppxsn")
        duration = int(record.get("duration_minutes") or max(1, (end - start) // 60))
        expires_at = float(record.get("expires_at") or 0.0)
        expires_ms = int(expires_at * 1000) if expires_at > 0 else None
        card = build_card(
            card_id,
            "日程共识待确认",
            style="standard",
            body="双方候选时间已收敛。确认后仍需对方签名，全部到齐才会更新为已确认。",
            fields=[
                {"k": "对方", "v": str(record.get("peer_label") or record.get("peer_identity") or "")[:80]},
                {"k": "时间", "v": f"{_display(start, zone)}（{zone}）"},
                {"k": "UTC", "v": _display(start, zone, utc=True)},
                {"k": "时长", "v": f"{duration} 分钟"},
                {"k": "状态", "v": "等待双方确认"},
            ],
            actions=[
                {
                    "action_id": "approve",
                    "title": "确认时间",
                    "kind": "callback",
                    "style": "primary",
                    "payload": callback_for("ppxok", record["negotiation_id"]),
                },
                {
                    "action_id": "decline",
                    "title": "拒绝",
                    "kind": "callback",
                    "style": "secondary",
                    "payload": callback_for("ppxno", record["negotiation_id"]),
                },
            ],
            expires_at_ms=expires_ms,
        )
        text = frame_service_card(
            card,
            visible_text=(
                f"与 {str(record.get('peer_label') or record.get('peer_identity') or '')[:40]} 的日程共识："
                f"{_display(start, zone)}（{zone}），请确认。"
            ),
        )
        if not record.get("card_id"):
            self.db.update_schedule_negotiation(
                self.bot_id, record["negotiation_id"], card_id=card_id
            )
        return card, text

    # ------------------------------------------------------------------ helpers
    def _event(
        self,
        record: Mapping[str, Any],
        event: str,
        *,
        level: str = "info",
        data: Optional[Mapping[str, Any]] = None,
    ) -> None:
        try:
            self.db.add_schedule_event(
                str(record.get("negotiation_id") or ""),
                event,
                bot_id=str(record.get("bot_id") or self.bot_id),
                level=level,
                data=dict(data or {}),
            )
        except LedgerError:
            # 审计写失败不改变协议状态：状态机已经在账本里，事件只是旁路证据。
            pass

    @staticmethod
    def _result(
        record: Mapping[str, Any],
        reply: Optional[str],
        card: Optional[Mapping[str, Any]],
        card_text: str,
    ) -> Dict[str, Any]:
        return {
            "negotiation": dict(record),
            "reply_frame": reply or "",
            "card": dict(card) if card else None,
            "card_text": card_text or "",
            "status": record.get("status", ""),
        }


def _contains(slots: Sequence[Mapping[str, Any]], slot: Mapping[str, Any]) -> bool:
    start, end = int(slot["start"]), int(slot["end"])
    return any(int(item["start"]) <= start and end <= int(item["end"]) for item in slots or ())


__all__ = (
    "ACTIVE_STATUSES",
    "DECLINE_REASONS",
    "DEFAULT_TTL_SECONDS",
    "ENVELOPE_KEYS",
    "FORBIDDEN_KEYS",
    "MAX_ROUNDS",
    "MAX_SLOTS",
    "SCHEDULE_KINDS",
    "SCHEDULE_MARKER",
    "SCHEDULE_SCHEMA",
    "ScheduleError",
    "ScheduleNegotiator",
    "canonical_envelope",
    "consensus_digest",
    "is_schedule_frame",
    "parse_frame",
    "project_slots",
    "public_key_for",
    "verify_frame",
)
