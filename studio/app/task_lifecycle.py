"""统一任务生命周期、持久化审批、事务 Outbox 与脱敏审计（schema v16）。

这是 Bot Studio 内部的**编排账本**，不是身份服务器、不是设备授权中心、也不是聊天
中继：它只保存 task_id、能力名、身份引用、状态与结果摘要，绝不保存私钥或聊天正文
（``task_audit`` / ``task_outbox`` 两张表有字段白名单兜底）。

四条不变量：

1. **状态机是唯一写入口**。16 个状态、允许跃迁见 :data:`TASK_TRANSITIONS`；
   终态没有出边；``VALIDATING → QUEUED`` 在 ``approval_required=1`` 时被拒绝
   （``approval_bypassed``），进入 ``APPROVED`` 必须有密码学绑定的有效审批，
   进入 ``DISPATCHING`` 前会**二次复核并消费**审批（``authorize``）。
2. **幂等键全局唯一**。创建绑定 ``idempotency_key``，回调绑定
   ``(task_id, message_id/nonce)``，重复请求返回既有状态且不产生第二个副作用。
3. **事务性 Outbox**。状态变更、Outbox 事件与审计行在同一个 ``BEGIN IMMEDIATE``
   事务里落盘；投递方用 :meth:`EventOutbox.drain` 至少一次重投，消费方按
   ``event_id`` / ``dedupe_key`` 幂等。
4. **审计零明文**。``AuditService`` 只写状态跃迁、身份引用、能力名与稳定原因码；
   请求/结果正文永不进入审计或 Outbox。

两条 PAP 线协议（``pap_node`` / ``pap_suite``）不在这里桥接；本模块的签名是
**内部控制面绑定**（域前缀 ``b"popopx.task-approval.v1\\n"``），与两套信封签名
算法互相独立。
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
import time
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from . import pap_crypto
from .database import Database

# ------------------------------------------------------------------- 状态机
TASK_STATES: Tuple[str, ...] = (
    "CREATED",
    "VALIDATING",
    "PENDING_APPROVAL",
    "APPROVED",
    "REJECTED",
    "QUEUED",
    "DISPATCHING",
    "ACCEPTED",
    "RUNNING",
    "CALLBACK_PENDING",
    "SUCCEEDED",
    "FAILED",
    "CANCEL_REQUESTED",
    "CANCELLED",
    "EXPIRED",
    "REVOKED",
)

TERMINAL_STATES = frozenset(
    {"SUCCEEDED", "FAILED", "REJECTED", "CANCELLED", "EXPIRED", "REVOKED"}
)

#: 允许跃迁。终态一律没有出边——已拒绝/过期/吊销的任务不可能回到执行链。
TASK_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
    "CREATED": ("VALIDATING", "CANCEL_REQUESTED", "EXPIRED"),
    "VALIDATING": ("PENDING_APPROVAL", "QUEUED", "REJECTED", "CANCEL_REQUESTED", "EXPIRED"),
    "PENDING_APPROVAL": ("APPROVED", "REJECTED", "CANCEL_REQUESTED", "EXPIRED", "REVOKED"),
    "APPROVED": ("QUEUED", "CANCEL_REQUESTED", "EXPIRED", "REVOKED"),
    "QUEUED": ("DISPATCHING", "CANCEL_REQUESTED", "EXPIRED", "REVOKED"),
    "DISPATCHING": ("ACCEPTED", "FAILED", "CANCEL_REQUESTED"),
    "ACCEPTED": ("RUNNING", "CALLBACK_PENDING", "FAILED", "CANCEL_REQUESTED"),
    "RUNNING": ("CALLBACK_PENDING", "FAILED", "CANCEL_REQUESTED"),
    "CALLBACK_PENDING": ("SUCCEEDED", "FAILED"),
    "CANCEL_REQUESTED": ("CANCELLED",),
    "SUCCEEDED": (),
    "FAILED": (),
    "REJECTED": (),
    "CANCELLED": (),
    "EXPIRED": (),
    "REVOKED": (),
}

#: 每个状态对应的 Outbox 事件名；``None`` 表示该状态不单独发事件。
EVENT_BY_STATE: Dict[str, Optional[str]] = {
    "CREATED": "task.created",
    "VALIDATING": None,
    "PENDING_APPROVAL": "task.approval_required",
    "APPROVED": "task.approved",
    "REJECTED": "task.rejected",
    "QUEUED": "task.queued",
    "DISPATCHING": "task.dispatched",
    "ACCEPTED": "task.accepted",
    "RUNNING": "task.running",
    "CALLBACK_PENDING": None,
    "SUCCEEDED": "task.succeeded",
    "FAILED": "task.failed",
    "CANCEL_REQUESTED": "task.cancel_requested",
    "CANCELLED": "task.cancelled",
    "EXPIRED": "task.expired",
    "REVOKED": "task.revoked",
}

TASK_CHANNELS = ("node", "suite", "chat", "internal")
SCOPE_FLAGS = ("files", "network", "write")
AUDIT_VERDICTS = (
    "transition",
    "denied",
    "approval_granted",
    "approval_revoked",
    "approval_expired",
    "callback_accepted",
    "callback_duplicate",
    "verify_ok",
    "verify_failed",
    "sweep",
)
APPROVAL_BINDING_DOMAIN = b"popopx.task-approval.v1\n"

_TASK_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$")
_IDEMPOTENCY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$")
_CAPABILITY_RE = re.compile(r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){0,7}$")
_CODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
_DETAIL_LIMIT = 128
_MAX_REQUEST_BYTES = 12 * 1024 * 1024

#: Outbox 事件 payload 的字段白名单——正文/密钥没有入口。
EVENT_PAYLOAD_KEYS = (
    "task_id",
    "channel",
    "capability",
    "status",
    "target",
    "owner",
    "approval_required",
    "scope",
    "expires_at",
    "error_code",
)


class TaskError(RuntimeError):
    """一次生命周期操作的拒绝；``code`` 是稳定原因码。"""

    def __init__(self, code: str, detail: str = "", status_code: int = 409) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


class ApprovalError(TaskError):
    """审批绑定/授权校验的拒绝。"""


def derive_approval_seed(root_seed_b64url: str) -> str:
    """从根种子派生审批专用 Ed25519 种子（域分离，不与两套 PAP 签名共钥）。"""
    raw = pap_crypto.b64url_decode(str(root_seed_b64url or ""))
    if raw is None or len(raw) != 32:
        raise TaskError("seed_invalid", "根种子必须是 32 字节 base64url", status_code=500)
    return pap_crypto.b64url_encode(
        hashlib.sha256(b"popopx.task-approval.seed.v1\n" + raw).digest()
    )


def new_task_id() -> str:
    return "task-" + secrets.token_hex(12)


def new_approval_id() -> str:
    return "apr-" + secrets.token_hex(10)


def _canonical(value: Any) -> bytes:
    """内部绑定用的 canonical JSON；与两套 PAP 线协议的签名域都不同。"""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _json_dump(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _json_load(raw: Any, default: Any) -> Any:
    if raw in (None, ""):
        return default
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return default
    return parsed


def _require_task_id(value: Any) -> str:
    text = str(value or "")
    if not _TASK_ID_RE.match(text) or text in {".", ".."}:
        raise TaskError("task_id_invalid", "task_id 形状不合法", status_code=400)
    return text


def _require_idempotency_key(value: Any) -> str:
    text = str(value or "")
    if not _IDEMPOTENCY_RE.match(text):
        raise TaskError("idempotency_key_invalid", "幂等键必须匹配 [A-Za-z0-9][A-Za-z0-9._:-]{7,127}", 400)
    return text


def _require_capability(value: Any) -> str:
    text = str(value or "").strip().lower()
    if not _CAPABILITY_RE.match(text):
        raise TaskError("capability_invalid", f"能力名不合法：{value!r}", 400)
    return text


def _clean_code(value: Any) -> str:
    text = str(value or "")[:_DETAIL_LIMIT]
    return text if _CODE_RE.match(text) else ""


def scope_targets_sha256(targets: Iterable[Any]) -> str:
    """审批范围指纹：排序后的目标串做 SHA-256；空列表也有确定值。"""
    cleaned = sorted(str(item) for item in (targets or ()))
    return hashlib.sha256(_canonical(cleaned)).hexdigest()


def normalize_scope(scope: Optional[Mapping[str, Any]] = None, targets: Iterable[Any] = ()) -> Dict[str, Any]:
    """归一化权限范围；``targets`` 为空时保留调用方带来的指纹（不再覆盖成空指纹）。"""
    raw = scope if isinstance(scope, Mapping) else {}
    out: Dict[str, Any] = {flag: bool(raw.get(flag, False)) for flag in SCOPE_FLAGS}
    provided = [str(item) for item in (targets or ())]
    carried = str(raw.get("targets_sha256") or "")
    out["targets_sha256"] = scope_targets_sha256(provided) if provided or not carried else carried
    return out


def _task_from_row(row: Any) -> Dict[str, Any]:
    record = dict(row)
    record["approval_required"] = bool(record.get("approval_required"))
    record["request"] = _json_load(record.get("request_json"), {})
    record["scope"] = _json_load(record.get("scope_json"), {})
    raw_result = record.get("result_json") or ""
    record["result"] = _json_load(raw_result, None) if raw_result else None
    return record


def public_view(task: Mapping[str, Any], *, include_request: bool = False) -> Dict[str, Any]:
    """API 视图：默认不带请求正文，只给摘要与顶层键名。"""
    view = {
        key: task.get(key)
        for key in (
            "task_id",
            "idempotency_key",
            "channel",
            "capability",
            "capability_tier",
            "status",
            "approval_required",
            "owner_identity",
            "target",
            "scope",
            "request_sha256",
            "error_code",
            "detail",
            "expires_at",
            "created_at",
            "updated_at",
            "approved_at",
            "dispatched_at",
            "accepted_at",
            "finished_at",
        )
    }
    request = task.get("request") or {}
    view["request_keys"] = sorted(str(key) for key in request) if isinstance(request, Mapping) else []
    if include_request:
        view["request"] = dict(request) if isinstance(request, Mapping) else {}
    view["result"] = task.get("result")
    return view


# ------------------------------------------------------------------ 审计服务
class AuditService:
    """只写状态跃迁与稳定原因码；不接受、也不生成请求/结果正文。"""

    def __init__(self, db: Database, *, clock: Callable[[], float] = time.time) -> None:
        self.db = db
        self.clock = clock

    def record(
        self,
        conn: sqlite3.Connection,
        *,
        task_id: str,
        channel: str = "",
        capability: str = "",
        actor: str = "",
        from_status: str = "",
        to_status: str = "",
        verdict: str = "transition",
        detail_code: str = "",
    ) -> None:
        if verdict not in AUDIT_VERDICTS:
            verdict = "transition"
        conn.execute(
            "INSERT INTO task_audit (task_id, channel, capability, actor, from_status, "
            "to_status, verdict, detail_code, ts) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                str(task_id)[:128],
                str(channel)[:32],
                str(capability)[:96],
                str(actor)[:128],
                str(from_status)[:32],
                str(to_status)[:32],
                verdict,
                _clean_code(detail_code),
                float(self.clock()),
            ),
        )

    def recent(self, *, task_id: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        capped = max(1, min(int(limit), 200))
        with self.db._lock:
            if task_id:
                rows = self.db.conn.execute(
                    "SELECT * FROM task_audit WHERE task_id = ? ORDER BY id DESC LIMIT ?",
                    (str(task_id), capped),
                ).fetchall()
            else:
                rows = self.db.conn.execute(
                    "SELECT * FROM task_audit ORDER BY id DESC LIMIT ?", (capped,)
                ).fetchall()
        return [dict(row) for row in rows]


# ---------------------------------------------------------------- Outbox 服务
class EventOutbox:
    """事务性 Outbox：写入与状态变更同事务；投递为至少一次。"""

    def __init__(
        self,
        db: Database,
        *,
        clock: Callable[[], float] = time.time,
        max_attempts: int = 10,
    ) -> None:
        self.db = db
        self.clock = clock
        self.max_attempts = max(1, int(max_attempts))

    @staticmethod
    def event_payload(task: Mapping[str, Any], *, scope: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        scope_value = scope if scope is not None else task.get("scope")
        payload = {
            "task_id": str(task.get("task_id") or "")[:128],
            "channel": str(task.get("channel") or "")[:32],
            "capability": str(task.get("capability") or "")[:96],
            "status": str(task.get("status") or "")[:32],
            "target": str(task.get("target") or "")[:128],
            "owner": str(task.get("owner_identity") or "")[:128],
            "approval_required": bool(task.get("approval_required")),
            "expires_at": float(task.get("expires_at") or 0),
            "error_code": _clean_code(task.get("error_code")),
        }
        if isinstance(scope_value, Mapping):
            payload["scope"] = {flag: bool(scope_value.get(flag, False)) for flag in SCOPE_FLAGS}
        return {key: value for key, value in payload.items() if key in EVENT_PAYLOAD_KEYS}

    def emit(
        self,
        conn: sqlite3.Connection,
        *,
        task: Mapping[str, Any],
        event_type: str,
        scope: Optional[Mapping[str, Any]] = None,
    ) -> bool:
        """同事务写出一条事件；``(task_id, event_type)`` 已存在时不重复写。"""
        dedupe = f"{task.get('task_id')}:{event_type}"
        cursor = conn.execute(
            "INSERT OR IGNORE INTO task_outbox (task_id, event_type, payload_json, status, "
            "attempts, next_attempt_at, dedupe_key, created_at) "
            "VALUES (?, ?, ?, 'pending', 0, 0, ?, ?)",
            (
                str(task.get("task_id") or ""),
                str(event_type),
                _json_dump(self.event_payload(task, scope=scope)),
                dedupe,
                float(self.clock()),
            ),
        )
        return bool(cursor.rowcount)

    def pending(self, *, limit: int = 50, now: Optional[float] = None) -> List[Dict[str, Any]]:
        moment = self.clock() if now is None else float(now)
        capped = max(1, min(int(limit), 200))
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT * FROM task_outbox WHERE status = 'pending' AND next_attempt_at <= ? "
                "ORDER BY event_id LIMIT ?",
                (moment, capped),
            ).fetchall()
        out = []
        for row in rows:
            record = dict(row)
            record["event"] = _json_load(record.pop("payload_json", "{}"), {})
            out.append(record)
        return out

    def ack(self, event_id: int) -> bool:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "UPDATE task_outbox SET status = 'acked', acked_at = ?, last_error = '' "
                "WHERE event_id = ? AND status = 'pending'",
                (float(self.clock()), int(event_id)),
            )
        return bool(cursor.rowcount)

    def fail(self, event_id: int, error: str) -> Dict[str, Any]:
        moment = float(self.clock())
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT attempts FROM task_outbox WHERE event_id = ?", (int(event_id),)
            ).fetchone()
            if row is None:
                raise TaskError("event_not_found", "Outbox 事件不存在", status_code=404)
            attempts = int(row["attempts"]) + 1
            status = "dead" if attempts >= self.max_attempts else "pending"
            backoff = min(300.0, float(2 ** min(attempts, 9)))
            conn.execute(
                "UPDATE task_outbox SET attempts = ?, status = ?, next_attempt_at = ?, last_error = ? "
                "WHERE event_id = ?",
                (attempts, status, moment + backoff if status == "pending" else 0.0,
                 str(error)[:128], int(event_id)),
            )
        return {"event_id": int(event_id), "attempts": attempts, "status": status}

    def drain(self, sink: Callable[[Mapping[str, Any]], Any], *, limit: int = 50,
              now: Optional[float] = None) -> Dict[str, Any]:
        """把到期事件交给 ``sink``；成功即 ack，异常按指数退避重试。"""
        delivered = 0
        failed = 0
        for row in self.pending(limit=limit, now=now):
            try:
                sink(row)
            except Exception as exc:  # noqa: BLE001 - 投递失败按退避重试，不吞掉事件
                self.fail(int(row["event_id"]), f"{type(exc).__name__}: {exc}")
                failed += 1
            else:
                self.ack(int(row["event_id"]))
                delivered += 1
        return {"delivered": delivered, "failed": failed, "backlog": self.backlog()}

    def backlog(self) -> Dict[str, int]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT status, COUNT(*) AS count FROM task_outbox GROUP BY status"
            ).fetchall()
        counts = {"pending": 0, "acked": 0, "dead": 0}
        for row in rows:
            counts[str(row["status"])] = int(row["count"])
        return counts


# ---------------------------------------------------------------- 审批服务
class ApprovalService:
    """密码学绑定的持久化审批：task + Chat 身份 + 能力 + 范围 + 有效期。

    绑定签名是**内部控制面**的 Ed25519（域前缀与两套 PAP 线协议都不同），
    公钥由服务端种子派生；执行前的 ``authorize`` 会重建声明、重验签名、复核
    撤销/过期/一次性状态与目标指纹，任何一项不通过都 fail closed。
    """

    def __init__(
        self,
        db: Database,
        *,
        seed_provider: Optional[Callable[[], str]] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.db = db
        self.seed_provider = seed_provider
        self.clock = clock

    def _preimage(self, claims: Mapping[str, Any]) -> bytes:
        return APPROVAL_BINDING_DOMAIN + _canonical(dict(claims))

    def _sign(self, claims: Mapping[str, Any]) -> Tuple[str, str]:
        if self.seed_provider is None:
            raise ApprovalError("approval_signing_unavailable", "未配置审批签名种子", status_code=503)
        try:
            seed = str(self.seed_provider() or "")
            public_key = pap_crypto.public_key_b64_from_seed(seed)
        except pap_crypto.PapCryptoError as exc:
            raise ApprovalError("approval_signing_unavailable", str(exc), status_code=503) from None
        preimage = self._preimage(claims)
        return hashlib.sha256(preimage).hexdigest(), pap_crypto.sign_message(seed, preimage) if public_key else ""

    def _claims_from_row(self, row: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "approval_version": 1,
            "task_id": str(row["task_id"]),
            "approver": str(row["approver_identity"]),
            "capability": str(row["capability"]),
            "scope": _json_load(row["scope_json"], {}),
            "one_time": bool(row["one_time"]),
            "revocable": bool(row["revocable"]),
            "granted_at": float(row["granted_at"]),
            "expires_at": float(row["expires_at"]),
        }

    def _verify_binding(self, row: Mapping[str, Any]) -> None:
        claims = self._claims_from_row(row)
        preimage = self._preimage(claims)
        if hashlib.sha256(preimage).hexdigest() != str(row["binding_sha256"]):
            raise ApprovalError("approval_signature_invalid", "审批声明与绑定摘要不一致", status_code=403)
        if self.seed_provider is None:
            raise ApprovalError("approval_signing_unavailable", "未配置审批签名种子", status_code=503)
        try:
            seed = str(self.seed_provider() or "")
            public_key = pap_crypto.public_key_b64_from_seed(seed)
        except pap_crypto.PapCryptoError as exc:
            raise ApprovalError("approval_signing_unavailable", str(exc), status_code=503) from None
        if not pap_crypto.verify_message(public_key, str(row["signature"]), preimage):
            raise ApprovalError("approval_signature_invalid", "审批签名验证失败", status_code=403)

    def grant(
        self,
        task: Mapping[str, Any],
        *,
        approver_identity: str,
        scope: Optional[Mapping[str, Any]] = None,
        targets: Iterable[Any] = (),
        one_time: bool = True,
        revocable: bool = True,
        ttl_seconds: float = 900.0,
        conn: Optional[sqlite3.Connection] = None,
    ) -> Dict[str, Any]:
        """为任务写入一条带签名的审批；返回新审批行。"""
        task_id = str(task.get("task_id") or "")
        approver = str(approver_identity or "").strip()
        if not approver:
            raise ApprovalError("approval_approver_required", "审批人身份不能为空", status_code=400)
        moment = float(self.clock())
        ttl = max(1.0, min(float(ttl_seconds), 86_400.0))
        normalized = normalize_scope(scope, targets)
        claims = {
            "approval_version": 1,
            "task_id": task_id,
            "approver": approver,
            "capability": str(task.get("capability") or ""),
            "scope": normalized,
            "one_time": bool(one_time),
            "revocable": bool(revocable),
            "granted_at": round(moment, 3),
            "expires_at": round(moment + ttl, 3),
        }
        binding, signature = self._sign(claims)
        approval_id = new_approval_id()
        sql = (
            "INSERT INTO task_approvals (approval_id, task_id, approver_identity, capability, "
            "scope_json, one_time, revocable, status, binding_sha256, signature, granted_at, "
            "expires_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'granted', ?, ?, ?, ?)"
        )
        params = (
            approval_id,
            task_id,
            approver[:128],
            str(task.get("capability") or "")[:96],
            _json_dump(normalized),
            1 if one_time else 0,
            1 if revocable else 0,
            binding,
            signature,
            claims["granted_at"],
            claims["expires_at"],
        )
        if conn is not None:
            conn.execute(sql, params)
        else:
            with self.db.transaction() as own:
                own.execute(sql, params)
        return {
            "approval_id": approval_id,
            "task_id": task_id,
            "approver_identity": approver[:128],
            "capability": str(task.get("capability") or ""),
            "scope": normalized,
            "one_time": bool(one_time),
            "revocable": bool(revocable),
            "status": "granted",
            "binding_sha256": binding,
            "signature": signature,
            "granted_at": claims["granted_at"],
            "expires_at": claims["expires_at"],
        }

    def _latest_granted(self, conn: sqlite3.Connection, task_id: str) -> Optional[Dict[str, Any]]:
        # 撤销/过期也要取出来，让 _check_usable 给出具名原因而不是笼统的「没有审批」。
        row = conn.execute(
            "SELECT * FROM task_approvals WHERE task_id = ? "
            "AND status IN ('granted','consumed','revoked','expired') "
            "ORDER BY granted_at DESC, rowid DESC LIMIT 1",
            (task_id,),
        ).fetchone()
        return dict(row) if row is not None else None

    def _check_usable(self, row: Dict[str, Any], *, task: Mapping[str, Any],
                      targets: Optional[Iterable[Any]], moment: float) -> None:
        if str(row["status"]) == "revoked":
            raise ApprovalError("approval_revoked", "审批已撤销", status_code=403)
        self._verify_binding(row)
        if str(row["status"]) == "expired" or float(row["expires_at"]) <= moment:
            raise ApprovalError("approval_expired", "审批已过期", status_code=403)
        if str(row["status"]) == "consumed" and bool(row["one_time"]):
            raise ApprovalError("approval_consumed", "一次性审批已被消费", status_code=409)
        if str(row["capability"]) != str(task.get("capability") or ""):
            raise ApprovalError("approval_capability_mismatch", "审批能力与任务不一致", status_code=409)
        owner = str(task.get("owner_identity") or "")
        if owner and str(row["approver_identity"]) != owner:
            raise ApprovalError("approval_owner_mismatch", "审批人不是任务所有者", status_code=403)
        if targets is not None:
            scope = _json_load(row["scope_json"], {})
            if scope_targets_sha256(targets) != str(scope.get("targets_sha256") or ""):
                raise ApprovalError("approval_scope_mismatch", "执行目标与审批范围不一致", status_code=409)

    def authorize(
        self,
        task: Mapping[str, Any],
        *,
        targets: Optional[Iterable[Any]] = None,
        consume: bool = False,
        conn: Optional[sqlite3.Connection] = None,
    ) -> Dict[str, Any]:
        """执行前复核；``consume=True`` 时把一次性审批标记为已消费。"""
        task_id = str(task.get("task_id") or "")
        moment = float(self.clock())
        if conn is None:
            with self.db.transaction() as own:
                return self.authorize(task, targets=targets, consume=consume, conn=own)
        row = self._latest_granted(conn, task_id)
        if row is None:
            raise ApprovalError("approval_missing", "任务没有已授予的审批", status_code=409)
        # 授权=即将执行：没给目标清单就按空清单比对，宁可拒绝也不跳过范围校验。
        effective_targets = list(targets) if targets is not None else []
        self._check_usable(row, task=task, targets=effective_targets, moment=moment)
        if consume and bool(row["one_time"]) and str(row["status"]) == "granted":
            conn.execute(
                "UPDATE task_approvals SET status = 'consumed', consumed_at = ? WHERE approval_id = ?",
                (moment, str(row["approval_id"])),
            )
        return {
            "approval_id": str(row["approval_id"]),
            "approver_identity": str(row["approver_identity"]),
            "capability": str(row["capability"]),
            "scope": _json_load(row["scope_json"], {}),
            "one_time": bool(row["one_time"]),
            "expires_at": float(row["expires_at"]),
        }

    def valid_for(self, task: Mapping[str, Any]) -> bool:
        """只回答「有没有可用审批」；目标范围留给 :meth:`authorize` 在执行前比对。"""
        with self.db.transaction() as conn:
            row = self._latest_granted(conn, str(task.get("task_id") or ""))
            if row is None:
                return False
            try:
                self._check_usable(row, task=task, targets=None, moment=float(self.clock()))
            except TaskError:
                return False
        return True

    def revoke(self, task_id: str, *, actor: str = "", reason: str = "",
               conn: Optional[sqlite3.Connection] = None) -> int:
        moment = float(self.clock())
        sql = (
            "UPDATE task_approvals SET status = 'revoked', revoked_at = ?, revoke_reason = ? "
            "WHERE task_id = ? AND status IN ('granted','consumed')"
        )
        params = (moment, _clean_code(reason) or "revoked", str(task_id))
        if conn is not None:
            cursor = conn.execute(sql, params)
        else:
            with self.db.transaction() as own:
                cursor = own.execute(sql, params)
        return int(cursor.rowcount)

    def expire_stale(self, *, now: Optional[float] = None,
                     conn: Optional[sqlite3.Connection] = None) -> int:
        moment = self.clock() if now is None else float(now)
        sql = "UPDATE task_approvals SET status = 'expired' WHERE status = 'granted' AND expires_at <= ?"
        if conn is not None:
            cursor = conn.execute(sql, (moment,))
        else:
            with self.db.transaction() as own:
                cursor = own.execute(sql, (moment,))
        return int(cursor.rowcount)

    def for_task(self, task_id: str) -> List[Dict[str, Any]]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT * FROM task_approvals WHERE task_id = ? ORDER BY granted_at DESC, rowid DESC",
                (str(task_id),),
            ).fetchall()
        out = []
        for row in rows:
            record = dict(row)
            record["scope"] = _json_load(record.pop("scope_json", "{}"), {})
            record["one_time"] = bool(record["one_time"])
            record["revocable"] = bool(record["revocable"])
            out.append(record)
        return out


# ------------------------------------------------------------- 任务编排器
class TaskOrchestrator:
    """统一任务状态机 + 审批闸 + Outbox + 审计的单一写入口。"""

    def __init__(
        self,
        db: Database,
        *,
        outbox: Optional[EventOutbox] = None,
        audit: Optional[AuditService] = None,
        approvals: Optional[ApprovalService] = None,
        clock: Callable[[], float] = time.time,
        dispatch_timeout: float = 120.0,
        callback_timeout: float = 3600.0,
    ) -> None:
        self.db = db
        self.clock = clock
        self.outbox = outbox or EventOutbox(db, clock=clock)
        self.audit = audit or AuditService(db, clock=clock)
        self.approvals = approvals or ApprovalService(db, clock=clock)
        self.dispatch_timeout = max(1.0, float(dispatch_timeout))
        self.callback_timeout = max(1.0, float(callback_timeout))

    # ---------------------------------------------------------- 读取
    def get(self, task_id: str) -> Dict[str, Any]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM lifecycle_tasks WHERE task_id = ?", (_require_task_id(task_id),)
            ).fetchone()
        if row is None:
            raise TaskError("task_not_found", "任务不存在", status_code=404)
        return _task_from_row(row)

    def _require(self, conn: sqlite3.Connection, task_id: str) -> Dict[str, Any]:
        row = conn.execute(
            "SELECT * FROM lifecycle_tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if row is None:
            raise TaskError("task_not_found", "任务不存在", status_code=404)
        return _task_from_row(row)

    def list(self, *, status: str = "", channel: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        capped = max(1, min(int(limit), 200))
        clauses = []
        params: List[Any] = []
        if status:
            if status not in TASK_STATES:
                raise TaskError("status_invalid", f"未知状态 {status!r}", status_code=400)
            clauses.append("status = ?")
            params.append(status)
        if channel:
            if channel not in TASK_CHANNELS:
                raise TaskError("channel_invalid", f"未知通道 {channel!r}", status_code=400)
            clauses.append("channel = ?")
            params.append(channel)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(capped)
        with self.db._lock:
            rows = self.db.conn.execute(
                f"SELECT * FROM lifecycle_tasks {where} ORDER BY updated_at DESC LIMIT ?",
                tuple(params),
            ).fetchall()
        return [_task_from_row(row) for row in rows]

    # ---------------------------------------------------------- 创建
    def create(
        self,
        *,
        idempotency_key: str,
        channel: str,
        capability: str,
        request: Optional[Mapping[str, Any]] = None,
        owner_identity: str = "",
        target: str = "",
        approval_required: bool = True,
        capability_tier: str = "",
        expires_in: float = 0.0,
        task_id: Optional[str] = None,
        scope: Optional[Mapping[str, Any]] = None,
        targets: Iterable[Any] = (),
        actor: str = "",
    ) -> Dict[str, Any]:
        """创建任务；同幂等键重复创建返回既有行且不产生第二个副作用。"""
        key = _require_idempotency_key(idempotency_key)
        chan = str(channel or "")
        if chan not in TASK_CHANNELS:
            raise TaskError("channel_invalid", f"未知通道 {channel!r}", status_code=400)
        cap = _require_capability(capability)
        if approval_required and not str(owner_identity or "").strip():
            raise TaskError(
                "owner_identity_required", "需要审批的任务必须绑定 Chat 所有者身份", status_code=400
            )
        payload = dict(request or {})
        try:
            request_text = _json_dump(payload)
        except (TypeError, ValueError) as exc:
            raise TaskError("request_invalid", f"请求无法序列化：{exc}", status_code=400) from None
        if len(request_text.encode("utf-8")) > _MAX_REQUEST_BYTES:
            raise TaskError("request_too_large", "请求超过 12 MiB 上限", status_code=413)
        digest = hashlib.sha256(request_text.encode("utf-8")).hexdigest()
        moment = float(self.clock())
        expires_at = moment + float(expires_in) if float(expires_in or 0) > 0 else 0.0
        default_targets = list(targets) if targets else ([str(target)] if str(target or "") else [])
        requested_scope = normalize_scope(scope, default_targets)
        tid = str(task_id or new_task_id())
        _require_task_id(tid)
        try:
            with self.db.transaction() as conn:
                conn.execute(
                    "INSERT INTO lifecycle_tasks (task_id, idempotency_key, channel, capability, "
                    "capability_tier, status, approval_required, owner_identity, target, scope_json, "
                    "request_json, request_sha256, expires_at, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, 'CREATED', ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        tid, key, chan, cap, str(capability_tier or "")[:32],
                        1 if approval_required else 0,
                        str(owner_identity or "")[:128], str(target or "")[:128],
                        _json_dump(requested_scope), request_text, digest, expires_at, moment, moment,
                    ),
                )
                task = self._require(conn, tid)
                self.audit.record(
                    conn, task_id=tid, channel=chan, capability=cap, actor=actor,
                    to_status="CREATED", verdict="transition",
                )
                self.outbox.emit(conn, task=task, event_type="task.created")
        except sqlite3.IntegrityError:
            existing = self._by_idempotency_key(key)
            if existing is None:
                raise
            if (existing["channel"] != chan or existing["capability"] != cap
                    or existing["request_sha256"] != digest):
                raise TaskError(
                    "idempotency_conflict",
                    "同一幂等键已绑定不同的通道/能力/请求",
                    status_code=409,
                ) from None
            return {"task": existing, "duplicate": True}
        return {"task": self.get(tid), "duplicate": False}

    def _by_idempotency_key(self, key: str) -> Optional[Dict[str, Any]]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM lifecycle_tasks WHERE idempotency_key = ?", (key,)
            ).fetchone()
        return _task_from_row(row) if row is not None else None

    # ---------------------------------------------------------- 状态机
    def _transition_locked(
        self,
        conn: sqlite3.Connection,
        task: Dict[str, Any],
        to_status: str,
        *,
        actor: str = "",
        verdict: str = "transition",
        detail_code: str = "",
        detail: str = "",
        error_code: str = "",
        result: Optional[Mapping[str, Any]] = None,
        targets: Optional[Iterable[Any]] = None,
        scope: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """事务内跃迁；调用方已经持有 ``BEGIN IMMEDIATE``。"""
        if to_status not in TASK_STATES:
            raise TaskError("status_invalid", f"未知状态 {to_status!r}", status_code=400)
        current = str(task["status"])
        if current == to_status:
            return {"task": task, "duplicate": True, "transitioned": False}
        if current in TERMINAL_STATES:
            raise TaskError("terminal_locked", f"{current} 是终态，禁止再跃迁", status_code=409)
        allowed = TASK_TRANSITIONS.get(current, ())
        if to_status not in allowed:
            raise TaskError(
                "invalid_transition",
                f"{current} → {to_status} 不在允许的跃迁表内",
                status_code=409,
            )
        if to_status == "QUEUED" and current == "VALIDATING" and task["approval_required"]:
            raise TaskError("approval_bypassed", "需要审批的任务不能跳过 PENDING_APPROVAL", status_code=409)
        if to_status == "APPROVED":
            approval = self.approvals._latest_granted(conn, str(task["task_id"]))
            if approval is None:
                raise ApprovalError("approval_missing", "进入 APPROVED 前必须有已授予的审批", status_code=409)
            self.approvals._check_usable(
                approval, task=task, targets=None, moment=float(self.clock())
            )
        claim: Optional[Dict[str, Any]] = None
        if to_status == "DISPATCHING" and task["approval_required"]:
            claim = self.approvals.authorize(task, targets=targets, consume=True, conn=conn)
        moment = float(self.clock())
        sets = ["status = ?", "updated_at = ?", "detail = ?"]
        params: List[Any] = [to_status, moment, str(detail or "")[:_DETAIL_LIMIT]]
        if to_status == "APPROVED":
            sets.append("approved_at = ?")
            params.append(moment)
        if to_status == "DISPATCHING":
            sets.append("dispatched_at = ?")
            params.append(moment)
        if to_status == "ACCEPTED":
            sets.append("accepted_at = ?")
            params.append(moment)
        if to_status in TERMINAL_STATES:
            sets.append("finished_at = ?")
            params.append(moment)
        if to_status == "FAILED":
            sets.append("error_code = ?")
            params.append(_clean_code(error_code) or "failed")
        elif error_code:
            sets.append("error_code = ?")
            params.append(_clean_code(error_code))
        if result is not None:
            try:
                result_text = _json_dump(dict(result))
            except (TypeError, ValueError) as exc:
                raise TaskError("result_invalid", f"结果无法序列化：{exc}", status_code=400) from None
            sets.append("result_json = ?")
            params.append(result_text)
        params.extend([str(task["task_id"]), current])
        cursor = conn.execute(
            f"UPDATE lifecycle_tasks SET {', '.join(sets)} WHERE task_id = ? AND status = ?",
            tuple(params),
        )
        if int(cursor.rowcount) != 1:
            fresh = self._require(conn, str(task["task_id"]))
            if fresh["status"] == to_status:
                return {"task": fresh, "duplicate": True, "transitioned": False}
            raise TaskError("transition_race", "状态已被并发修改", status_code=409)
        updated = self._require(conn, str(task["task_id"]))
        self.audit.record(
            conn, task_id=str(task["task_id"]), channel=str(task["channel"]),
            capability=str(task["capability"]), actor=actor,
            from_status=current, to_status=to_status, verdict=verdict,
            detail_code=detail_code or (claim or {}).get("capability", ""),
        )
        event = EVENT_BY_STATE.get(to_status)
        if event:
            merged_scope = scope if scope is not None else (claim or {}).get("scope")
            self.outbox.emit(conn, task=updated, event_type=event, scope=merged_scope)
        return {"task": updated, "duplicate": False, "transitioned": True}

    def transition(
        self,
        task_id: str,
        to_status: str,
        *,
        actor: str = "",
        verdict: str = "transition",
        detail_code: str = "",
        detail: str = "",
        error_code: str = "",
        result: Optional[Mapping[str, Any]] = None,
        targets: Optional[Iterable[Any]] = None,
        scope: Optional[Mapping[str, Any]] = None,
        expect: Optional[str] = None,
    ) -> Dict[str, Any]:
        tid = _require_task_id(task_id)
        with self.db.transaction() as conn:
            task = self._require(conn, tid)
            if expect is not None and str(task["status"]) != str(expect):
                if str(task["status"]) == to_status:
                    return {"task": task, "duplicate": True, "transitioned": False}
                raise TaskError(
                    "unexpected_status",
                    f"期望 {expect}，实际 {task['status']}",
                    status_code=409,
                )
            return self._transition_locked(
                conn, task, to_status,
                actor=actor, verdict=verdict, detail_code=detail_code, detail=detail,
                error_code=error_code, result=result, targets=targets, scope=scope,
            )

    # ---------------------------------------------------------- 审批决策
    def approve(
        self,
        task_id: str,
        *,
        approver_identity: str,
        scope: Optional[Mapping[str, Any]] = None,
        targets: Iterable[Any] = (),
        ttl_seconds: float = 900.0,
        one_time: bool = True,
        actor: str = "",
    ) -> Dict[str, Any]:
        tid = _require_task_id(task_id)
        with self.db.transaction() as conn:
            task = self._require(conn, tid)
            # 身份核对必须先于幂等短路：已批准的任务也不许把「错误身份」回执成成功。
            owner = str(task["owner_identity"] or "")
            approver = str(approver_identity or "").strip()
            if owner and approver and approver != owner:
                raise ApprovalError("approval_owner_mismatch", "审批人不是任务所有者", status_code=403)
            if owner and not approver:
                raise ApprovalError("approval_approver_required", "任务绑定所有者，审批人身份不能为空", status_code=400)
            if task["status"] == "APPROVED":
                return {"task": task, "duplicate": True, "approval": None}
            if task["status"] != "PENDING_APPROVAL":
                raise TaskError(
                    "unexpected_status",
                    f"只有 PENDING_APPROVAL 可批准，当前 {task['status']}",
                    status_code=409,
                )
            effective_scope = scope if scope is not None else (task.get("scope") or {})
            approval = self.approvals.grant(
                task, approver_identity=approver or "operator",
                scope=effective_scope, targets=targets, one_time=one_time,
                ttl_seconds=ttl_seconds, conn=conn,
            )
            self.audit.record(
                conn, task_id=tid, channel=str(task["channel"]), capability=str(task["capability"]),
                actor=actor or approver, from_status=str(task["status"]), to_status="APPROVED",
                verdict="approval_granted", detail_code=approval["approval_id"],
            )
            outcome = self._transition_locked(
                conn, task, "APPROVED", actor=actor or approver,
                detail_code=approval["approval_id"],
            )
        return {**outcome, "approval": approval}

    def reject(
        self,
        task_id: str,
        *,
        approver_identity: str = "",
        reason: str = "",
        actor: str = "",
    ) -> Dict[str, Any]:
        tid = _require_task_id(task_id)
        with self.db.transaction() as conn:
            task = self._require(conn, tid)
            if task["status"] == "REJECTED":
                return {"task": task, "duplicate": True}
            if task["status"] != "PENDING_APPROVAL":
                raise TaskError("unexpected_status", f"当前 {task['status']} 不可拒绝", status_code=409)
            owner = str(task["owner_identity"] or "")
            approver = str(approver_identity or "").strip()
            if owner and approver and approver != owner:
                raise ApprovalError("approval_owner_mismatch", "审批人不是任务所有者", status_code=403)
            return self._transition_locked(
                conn, task, "REJECTED", actor=actor or approver,
                detail_code=_clean_code(reason) or "rejected",
            )

    def revoke(self, task_id: str, *, actor: str = "", reason: str = "") -> Dict[str, Any]:
        tid = _require_task_id(task_id)
        with self.db.transaction() as conn:
            task = self._require(conn, tid)
            if task["status"] == "REVOKED":
                return {"task": task, "duplicate": True}
            if task["status"] not in ("PENDING_APPROVAL", "APPROVED", "QUEUED"):
                raise TaskError(
                    "unexpected_status",
                    f"当前 {task['status']} 不可吊销（只能吊销未派发的任务）",
                    status_code=409,
                )
            self.approvals.revoke(tid, actor=actor, reason=reason, conn=conn)
            self.audit.record(
                conn, task_id=tid, channel=str(task["channel"]), capability=str(task["capability"]),
                actor=actor, from_status=str(task["status"]), to_status="REVOKED",
                verdict="approval_revoked", detail_code=_clean_code(reason) or "revoked",
            )
            return self._transition_locked(
                conn, task, "REVOKED", actor=actor,
                detail_code=_clean_code(reason) or "revoked",
            )

    # ---------------------------------------------------------- 取消
    def cancel(self, task_id: str, *, actor: str = "", reason: str = "") -> Dict[str, Any]:
        tid = _require_task_id(task_id)
        with self.db.transaction() as conn:
            task = self._require(conn, tid)
            if task["status"] in ("CANCEL_REQUESTED", "CANCELLED"):
                return {"task": task, "duplicate": True}
            if task["status"] == "PENDING_APPROVAL":
                # 尚未批准就取消：直接进入 CANCEL_REQUESTED，再由确认收尾。
                return self._transition_locked(
                    conn, task, "CANCEL_REQUESTED", actor=actor,
                    detail_code=_clean_code(reason) or "cancel_requested",
                )
            return self._transition_locked(
                conn, task, "CANCEL_REQUESTED", actor=actor,
                detail_code=_clean_code(reason) or "cancel_requested",
            )

    def confirm_cancel(self, task_id: str, *, actor: str = "", result: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        return self.transition(task_id, "CANCELLED", actor=actor, result=result)

    # ---------------------------------------------------------- 回调
    def record_callback(
        self,
        task_id: str,
        *,
        channel: str,
        dedupe_id: str,
        outcome: str,
        result: Optional[Mapping[str, Any]] = None,
        error_code: str = "",
        actor: str = "",
        detail: str = "",
    ) -> Dict[str, Any]:
        """幂等回调：同一 ``(task_id, dedupe_id)`` 只生效一次，重投返回既有状态。"""
        tid = _require_task_id(task_id)
        if outcome not in ("succeeded", "failed"):
            raise TaskError("callback_outcome_invalid", "outcome 必须是 succeeded/failed", status_code=400)
        dedupe = str(dedupe_id or "")
        if not dedupe or len(dedupe) > 128:
            raise TaskError("callback_dedupe_invalid", "回调去重键必须是 1–128 字符", status_code=400)
        moment = float(self.clock())
        with self.db.transaction() as conn:
            task = self._require(conn, tid)
            existing_terminal = task["status"] in TERMINAL_STATES
            cursor = conn.execute(
                "INSERT OR IGNORE INTO task_callback_seen (task_id, dedupe_id, channel, seen_at) "
                "VALUES (?, ?, ?, ?)",
                (tid, dedupe, str(channel or "")[:32], moment),
            )
            if not cursor.rowcount:
                self.audit.record(
                    conn, task_id=tid, channel=str(task["channel"]), capability=str(task["capability"]),
                    actor=actor, from_status=str(task["status"]), to_status=str(task["status"]),
                    verdict="callback_duplicate", detail_code="duplicate_message",
                )
                return {"task": task, "duplicate": True}
            if existing_terminal:
                self.audit.record(
                    conn, task_id=tid, channel=str(task["channel"]), capability=str(task["capability"]),
                    actor=actor, from_status=str(task["status"]), to_status=str(task["status"]),
                    verdict="denied", detail_code="task_state_conflict",
                )
                raise TaskError("task_state_conflict", "任务已是终态，不能再接收回调", status_code=409)
            if task["status"] not in ("ACCEPTED", "RUNNING", "DISPATCHING"):
                raise TaskError(
                    "unexpected_status",
                    f"{task['status']} 不接受回调",
                    status_code=409,
                )
            if task["status"] == "DISPATCHING":
                task = self._transition_locked(conn, task, "ACCEPTED", actor=actor,
                                               detail_code="receipt_implied")["task"]
            if task["status"] != "CALLBACK_PENDING":
                task = self._transition_locked(conn, task, "CALLBACK_PENDING", actor=actor)[ "task"]
            target = "SUCCEEDED" if outcome == "succeeded" else "FAILED"
            self.audit.record(
                conn, task_id=tid, channel=str(task["channel"]), capability=str(task["capability"]),
                actor=actor, from_status=str(task["status"]), to_status=target,
                verdict="callback_accepted", detail_code=_clean_code(error_code) or outcome,
            )
            outcome_row = self._transition_locked(
                conn, task, target, actor=actor, result=result,
                error_code="" if outcome == "succeeded" else (error_code or "callback_failed"),
                detail=detail,
            )
        return {**outcome_row, "duplicate": False}

    # ---------------------------------------------------------- 巡检
    def sweep(self, *, now: Optional[float] = None) -> Dict[str, Any]:
        """过期审批、逾期任务与卡死派发；返回逐类计数（可重复执行）。"""
        moment = float(self.clock()) if now is None else float(now)
        expired = 0
        timed_out = 0
        approvals_expired = 0
        with self.db.transaction() as conn:
            approvals_expired = self.approvals.expire_stale(now=moment, conn=conn)
            rows = conn.execute(
                "SELECT * FROM lifecycle_tasks WHERE status NOT IN "
                "('SUCCEEDED','FAILED','REJECTED','CANCELLED','EXPIRED','REVOKED')"
            ).fetchall()
            for raw in rows:
                task = _task_from_row(raw)
                status = str(task["status"])
                expires_at = float(task["expires_at"] or 0)
                if expires_at and moment >= expires_at and status in (
                    "CREATED", "VALIDATING", "PENDING_APPROVAL", "APPROVED", "QUEUED"
                ):
                    self.audit.record(
                        conn, task_id=str(task["task_id"]), channel=str(task["channel"]),
                        capability=str(task["capability"]), actor="sweep",
                        from_status=status, to_status="EXPIRED", verdict="sweep",
                        detail_code="expired",
                    )
                    self._transition_locked(conn, task, "EXPIRED", actor="sweep", detail_code="expired")
                    expired += 1
                    continue
                age = moment - float(task["updated_at"] or 0)
                if status == "DISPATCHING" and age > self.dispatch_timeout:
                    self._transition_locked(
                        conn, task, "FAILED", actor="sweep",
                        error_code="dispatch_timeout", detail_code="dispatch_timeout",
                    )
                    timed_out += 1
                elif status in ("ACCEPTED", "RUNNING", "CALLBACK_PENDING") and age > self.callback_timeout:
                    self._transition_locked(
                        conn, task, "FAILED", actor="sweep",
                        error_code="callback_timeout", detail_code="callback_timeout",
                    )
                    timed_out += 1
        return {
            "expired_tasks": expired,
            "timed_out_tasks": timed_out,
            "expired_approvals": approvals_expired,
            "outbox": self.outbox.backlog(),
        }

    # ---------------------------------------------------------- 统计
    def stats(self) -> Dict[str, Any]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT status, COUNT(*) AS count FROM lifecycle_tasks GROUP BY status"
            ).fetchall()
            approvals = self.db.conn.execute(
                "SELECT status, COUNT(*) AS count FROM task_approvals GROUP BY status"
            ).fetchall()
        by_status = {state: 0 for state in TASK_STATES}
        for row in rows:
            by_status[str(row["status"])] = int(row["count"])
        approval_counts = {"granted": 0, "consumed": 0, "revoked": 0, "expired": 0}
        for row in approvals:
            approval_counts[str(row["status"])] = int(row["count"])
        return {
            "tasks": by_status,
            "total": sum(by_status.values()),
            "approvals": approval_counts,
            "outbox": self.outbox.backlog(),
        }

    # ---------------------------------------------------------- 持久化回调去重
    def callback_seen(self, task_id: str) -> List[str]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT dedupe_id FROM task_callback_seen WHERE task_id = ? ORDER BY seen_at",
                (str(task_id),),
            ).fetchall()
        return [str(row["dedupe_id"]) for row in rows]

    def guard_nonce(self, source: str, nonce: str, expires_at: float, *, now: Optional[float] = None) -> None:
        """持久化 nonce 单次消费（重启后仍有效）；过期记录顺手清掉。"""
        moment = float(self.clock()) if now is None else float(now)
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM task_nonces WHERE expires_at < ?", (moment - 60.0,))
            cursor = conn.execute(
                "INSERT OR IGNORE INTO task_nonces (source, nonce, expires_at, seen_at) VALUES (?, ?, ?, ?)",
                (str(source)[:64], str(nonce)[:128], float(expires_at), moment),
            )
            if not cursor.rowcount:
                raise TaskError("replayed_nonce", "该（来源, nonce）已消费", status_code=409)


__all__ = (
    "APPROVAL_BINDING_DOMAIN",
    "AUDIT_VERDICTS",
    "ApprovalError",
    "ApprovalService",
    "AuditService",
    "EVENT_BY_STATE",
    "EventOutbox",
    "SCOPE_FLAGS",
    "TASK_CHANNELS",
    "TASK_STATES",
    "TASK_TRANSITIONS",
    "TERMINAL_STATES",
    "TaskError",
    "TaskOrchestrator",
    "derive_approval_seed",
    "new_approval_id",
    "new_task_id",
    "normalize_scope",
    "public_view",
    "scope_targets_sha256",
)
