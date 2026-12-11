"""Service Suite 服务身份注册表与数据最小化适配器（E2）。

与 Mac Node 的身份模型刻意分开：``pap_nodes`` 是**设备**（用户本机），
``pap_services`` 是**服务**（hub 及其密钥），两者都不代表用户身份，也都不
持有审批权——审批永远来自 POPOPX Chat 一侧（见 ``task_lifecycle``）。

数据最小化在这里强制执行：出站到明文 hub 的 payload 只允许
``task_id`` / ``capability`` / 对象引用 / 掩码参数四类字段；出现聊天正文
类键名（message/body/content/text/prompt/chat…）直接拒绝，密钥类键名
一律替换成 ``***``。信封仍是 ``pap_suite`` 的九键 Canonical JSON 签名，
这里不新增任何字段。
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Tuple

from . import pap_crypto, pap_suite
from .database import Database
from .task_lifecycle import TaskError

SERVICE_STATUSES: Tuple[str, ...] = ("trusted", "rotated", "revoked")
SERVICE_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
    "trusted": ("rotated", "revoked"),
    "rotated": ("rotated", "revoked"),
    "revoked": (),
}
SUITE_PAYLOAD_KEYS = ("task_id", "capability", "object_refs", "params_masked")
_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_PARAM_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_SERVICE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,127}$")
#: 键名带这些字样 = 疑似正文，直接拒收（不是掩码，是不让过）。
_BODY_MARKERS = ("message", "body", "content", "text", "prompt", "chat", "conversation")
#: 键名带这些字样 = 敏感值，形状保留、值替换为 ***。
_SECRET_MARKERS = ("token", "secret", "password", "passwd", "key", "credential", "authorization")


class ServiceRegistryError(RuntimeError):
    """服务登记/轮换/校验的拒绝。"""

    def __init__(self, code: str, detail: str = "", status_code: int = 409) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


def _require_service_id(value: Any) -> str:
    text = str(value or "")
    if not _SERVICE_ID_RE.match(text):
        raise ServiceRegistryError(
            "service_id_invalid", "service_id 必须匹配 [A-Za-z0-9][A-Za-z0-9._:-]{2,127}", 400
        )
    return text


def _service_from_row(row: Any) -> Dict[str, Any]:
    return dict(row)


def mask_param(key: str, value: Any) -> Any:
    """标量参数过一遍最小化：正文键拒绝，敏感键掩码，长串截断。"""
    lowered = key.lower()
    if any(marker in lowered for marker in _BODY_MARKERS):
        raise ServiceRegistryError("suite_payload_refused", f"参数键 {key!r} 疑似正文，禁止出站", 400)
    if isinstance(value, bool) or isinstance(value, int):
        return value
    if isinstance(value, str):
        if any(marker in lowered for marker in _SECRET_MARKERS):
            return "***"
        return value[:64]
    raise ServiceRegistryError("suite_payload_refused", f"参数 {key!r} 只接受字符串/整数/布尔", 400)


def sanitize_suite_payload(
    *,
    task_id: str = "",
    capability: str = "",
    object_refs: Iterable[Any] = (),
    params: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """出站 payload 的唯一构造入口；四类字段之外没有入口。"""
    payload: Dict[str, Any] = {}
    if task_id:
        if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$", str(task_id)):
            raise ServiceRegistryError("task_id_invalid", "task_id 形状不合法", 400)
        payload["task_id"] = str(task_id)
    if capability:
        if not re.match(r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){1,7}$", str(capability)):
            raise ServiceRegistryError("capability_invalid", "capability 形状不合法", 400)
        payload["capability"] = str(capability)
    refs: List[str] = []
    for ref in object_refs or ():
        text = str(ref)
        if not _REF_RE.match(text):
            raise ServiceRegistryError("object_ref_invalid", f"对象引用不合法：{text!r}", 400)
        refs.append(text)
    if refs:
        payload["object_refs"] = refs[:32]
    masked: Dict[str, Any] = {}
    for key, value in dict(params or {}).items():
        name = str(key)
        if not _PARAM_KEY_RE.match(name):
            raise ServiceRegistryError("suite_param_invalid", f"参数键不合法：{name!r}", 400)
        masked[name] = mask_param(name, value)
    if masked:
        payload["params_masked"] = masked
    if set(payload) - set(SUITE_PAYLOAD_KEYS):
        raise ServiceRegistryError("suite_payload_refused", "payload 出现四类字段之外的键", 400)
    if len(pap_suite.canonical_json(payload)) > pap_suite.MAX_PAYLOAD_BYTES:
        raise ServiceRegistryError("suite_payload_too_large", "payload 超过 hub 的 64 KiB 上限", 413)
    return payload


class ServiceRegistry:
    """``pap_services``/``pap_service_keys`` 的唯一写入口。"""

    def __init__(self, db: Database, *, clock: Callable[[], float] = time.time) -> None:
        self.db = db
        self.clock = clock

    def get(self, service_id: str) -> Dict[str, Any]:
        sid = _require_service_id(service_id)
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM pap_services WHERE service_id = ?", (sid,)
            ).fetchone()
        if row is None:
            raise ServiceRegistryError("service_not_found", "服务未登记", status_code=404)
        return _service_from_row(row)

    def list(self, *, status: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        capped = max(1, min(int(limit), 200))
        with self.db._lock:
            if status:
                if status not in SERVICE_STATUSES:
                    raise ServiceRegistryError("status_invalid", f"未知状态 {status!r}", 400)
                rows = self.db.conn.execute(
                    "SELECT * FROM pap_services WHERE status = ? ORDER BY updated_at DESC LIMIT ?",
                    (status, capped),
                ).fetchall()
            else:
                rows = self.db.conn.execute(
                    "SELECT * FROM pap_services ORDER BY updated_at DESC LIMIT ?", (capped,)
                ).fetchall()
        return [_service_from_row(row) for row in rows]

    def keys(self, service_id: str) -> List[Dict[str, Any]]:
        sid = _require_service_id(service_id)
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT service_id, public_key, key_fingerprint, status, added_at, retired_at "
                "FROM pap_service_keys WHERE service_id = ? ORDER BY id",
                (sid,),
            ).fetchall()
        return [dict(row) for row in rows]

    def active_keys(self, service_id: str) -> List[str]:
        return [str(row["public_key"]) for row in self.keys(service_id) if row["status"] == "active"]

    def verification_keys(self, service_id: str) -> List[str]:
        """签名验证接受 active + retired：轮换窗口内的在途信封仍可验。"""
        return [str(row["public_key"]) for row in self.keys(service_id)]

    def trust(self, service_id: str, *, public_key: str, note: str = "",
              actor: str = "") -> Dict[str, Any]:
        sid = _require_service_id(service_id)
        if not pap_crypto.key_shape_ok(public_key):
            raise ServiceRegistryError("public_key_invalid", "公钥必须是 32 字节 base64url", 400)
        fingerprint = pap_crypto.fingerprint(public_key)
        moment = float(self.clock())
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM pap_services WHERE service_id = ?", (sid,)
            ).fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO pap_services (service_id, public_key, key_fingerprint, status, "
                    "note, created_at, updated_at) VALUES (?, ?, ?, 'trusted', ?, ?, ?)",
                    (sid, public_key, fingerprint, str(note)[:200], moment, moment),
                )
                conn.execute(
                    "INSERT INTO pap_service_keys (service_id, public_key, key_fingerprint, status, "
                    "added_at) VALUES (?, ?, ?, 'active', ?)",
                    (sid, public_key, fingerprint, moment),
                )
                return self.get(sid)
            if str(row["status"]) == "revoked":
                raise ServiceRegistryError("service_revoked", "服务已吊销，不能重新信任", 410)
            if str(row["public_key"]) == public_key:
                return _service_from_row(row)
            raise ServiceRegistryError(
                "service_key_conflict", "该服务已登记另一把公钥；轮换请用 rotate()", 409
            )

    def rotate(self, service_id: str, *, new_public_key: str, note: str = "") -> Dict[str, Any]:
        """加新钥、退休旧钥；状态记 ``rotated``，派发/验签仍可用。"""
        sid = _require_service_id(service_id)
        if not pap_crypto.key_shape_ok(new_public_key):
            raise ServiceRegistryError("public_key_invalid", "公钥必须是 32 字节 base64url", 400)
        moment = float(self.clock())
        fingerprint = pap_crypto.fingerprint(new_public_key)
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM pap_services WHERE service_id = ?", (sid,)
            ).fetchone()
            if row is None:
                raise ServiceRegistryError("service_not_found", "服务未登记", status_code=404)
            if str(row["status"]) == "revoked":
                raise ServiceRegistryError("service_revoked", "服务已吊销，不能轮换", 410)
            existing = conn.execute(
                "SELECT 1 FROM pap_service_keys WHERE service_id = ? AND public_key = ?",
                (sid, new_public_key),
            ).fetchone()
            if existing is not None:
                raise ServiceRegistryError("service_key_conflict", "新公钥已登记过", 409)
            conn.execute(
                "UPDATE pap_service_keys SET status = 'retired', retired_at = ? "
                "WHERE service_id = ? AND status = 'active'",
                (moment, sid),
            )
            conn.execute(
                "INSERT INTO pap_service_keys (service_id, public_key, key_fingerprint, status, "
                "added_at) VALUES (?, ?, ?, 'active', ?)",
                (sid, new_public_key, fingerprint, moment),
            )
            conn.execute(
                "UPDATE pap_services SET status = 'rotated', public_key = ?, key_fingerprint = ?, "
                "note = ?, updated_at = ? WHERE service_id = ?",
                (new_public_key, fingerprint, str(note or row["note"])[:200], moment, sid),
            )
        return self.get(sid)

    def revoke(self, service_id: str, *, reason: str = "", actor: str = "") -> Dict[str, Any]:
        sid = _require_service_id(service_id)
        moment = float(self.clock())
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM pap_services WHERE service_id = ?", (sid,)
            ).fetchone()
            if row is None:
                raise ServiceRegistryError("service_not_found", "服务未登记", status_code=404)
            if str(row["status"]) == "revoked":
                return _service_from_row(row)
            conn.execute(
                "UPDATE pap_services SET status = 'revoked', note = ?, updated_at = ? WHERE service_id = ?",
                (str(reason or row["note"])[:200], moment, sid),
            )
            conn.execute(
                "UPDATE pap_service_keys SET status = 'retired', retired_at = ? "
                "WHERE service_id = ? AND status = 'active'",
                (moment, sid),
            )
        return self.get(sid)

    def check_dispatch(self, service_id: str, capability: str) -> Dict[str, Any]:
        service = self.get(service_id)
        if service["status"] == "revoked":
            raise ServiceRegistryError("service_revoked", "服务已吊销，禁止派发", 410)
        target = str(capability or "").strip()
        if not re.match(r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){1,7}$", target):
            raise ServiceRegistryError("capability_invalid", f"能力名不合法：{target!r}", 400)
        if target in (pap_suite.INBOUND_CAPABILITY, pap_suite.CALLBACK_CAPABILITY):
            raise ServiceRegistryError("capability_invalid", f"{target} 是本端保留能力，不能外派", 400)
        keys = self.active_keys(service_id)
        if not keys:
            raise ServiceRegistryError("service_key_missing", "服务没有 active 公钥", 409)
        return {"service_id": service["service_id"], "capability": target, "public_keys": keys}


class PAPSuiteAdapter:
    """九键信封的派发与入站校验；payload 只能经 :func:`sanitize_suite_payload`。"""

    def __init__(
        self,
        registry: ServiceRegistry,
        *,
        client_factory: Callable[[], Any],
        nonce_guard: Optional[Callable[..., Any]] = None,
        clock: Callable[[], float] = time.time,
        clock_ms: Optional[Callable[[], int]] = None,
    ) -> None:
        self.registry = registry
        self.client_factory = client_factory
        self.nonce_guard = nonce_guard
        self.clock = clock
        self._clock_ms = clock_ms or (lambda: int(time.time() * 1000))

    def _client(self) -> Any:
        client = self.client_factory()
        if client is None:
            raise ServiceRegistryError("not_configured", "未配置 PAP Suite hub", status_code=503)
        return client

    async def dispatch(
        self,
        *,
        service_id: str,
        capability: str,
        task_id: str,
        object_refs: Iterable[Any] = (),
        params: Optional[Mapping[str, Any]] = None,
        ttl_ms: int = 60_000,
    ) -> Dict[str, Any]:
        decision = self.registry.check_dispatch(service_id, capability)
        payload = sanitize_suite_payload(
            task_id=task_id, capability=decision["capability"],
            object_refs=object_refs, params=params,
        )
        try:
            response = await self._client().dispatch(
                decision["capability"], payload, task_id=task_id, ttl_ms=ttl_ms
            )
        except pap_suite.PapSuiteError as exc:
            raise ServiceRegistryError(exc.code, exc.detail, exc.status_code) from None
        return {
            "task_id": str(response.get("task_id") or task_id),
            "status": str(response.get("status") or "dispatched"),
            "capability": decision["capability"],
        }

    def verify_callback(self, raw: Any, *, service_id: str) -> Dict[str, Any]:
        """hub 投来的 ``pap.callback`` 信封：形状 → 钉扎验签 → 回调载荷归一 → nonce。"""
        service = self.registry.get(service_id)
        if service["status"] == "revoked":
            raise ServiceRegistryError("service_revoked", "服务已吊销，回调被拒", 410)
        try:
            envelope = pap_suite.validate_envelope(raw, now_ms_value=self._clock_ms())
        except pap_suite.PapSuiteError as exc:
            raise ServiceRegistryError(exc.code, exc.detail, exc.status_code) from None
        if envelope["target_capability"] != pap_suite.CALLBACK_CAPABILITY:
            raise ServiceRegistryError(
                "target_capability_invalid",
                f"回调能力必须是 {pap_suite.CALLBACK_CAPABILITY}",
                400,
            )
        keys = self.registry.verification_keys(service_id)
        if not any(pap_suite.verify_signature(envelope, key) for key in keys):
            raise ServiceRegistryError("signature_invalid", "回调签名不匹配任何登记公钥", 401)
        try:
            callback = pap_suite.normalize_callback_payload(envelope["payload"])
        except pap_suite.PapSuiteError as exc:
            raise ServiceRegistryError(exc.code, exc.detail, exc.status_code) from None
        if self.nonce_guard is not None:
            try:
                self.nonce_guard(
                    f"suite-callback:{service_id}",
                    str(envelope["nonce"]),
                    int(envelope["expires_at"]) / 1000.0 + 300.0,
                )
            except TaskError as exc:
                raise ServiceRegistryError("replayed_nonce", exc.detail, 409) from None
        return {"envelope": envelope, "callback": callback}

    def verify_inbound(self, raw: Any, *, service_id: str) -> Dict[str, Any]:
        """hub 投来的信封：形状 → 钉扎验签 → payload 空 → nonce 单次消费。"""
        service = self.registry.get(service_id)
        if service["status"] == "revoked":
            raise ServiceRegistryError("service_revoked", "服务已吊销，入站被拒", 410)
        try:
            envelope = pap_suite.validate_envelope(raw, now_ms_value=self._clock_ms())
        except pap_suite.PapSuiteError as exc:
            raise ServiceRegistryError(exc.code, exc.detail, exc.status_code) from None
        if envelope["target_capability"] != pap_suite.INBOUND_CAPABILITY:
            raise ServiceRegistryError(
                "target_capability_invalid",
                f"本端只接受 {pap_suite.INBOUND_CAPABILITY}",
                400,
            )
        if dict(envelope["payload"] or {}) != {}:
            raise ServiceRegistryError("payload_not_empty", "该能力只接受空 payload", 400)
        keys = self.registry.verification_keys(service_id)
        if not any(pap_suite.verify_signature(envelope, key) for key in keys):
            raise ServiceRegistryError("signature_invalid", "入站签名不匹配任何登记公钥", 401)
        if self.nonce_guard is not None:
            expires_ms = int(envelope["expires_at"])
            try:
                self.nonce_guard(
                    f"suite-inbound:{service_id}",
                    str(envelope["nonce"]),
                    expires_ms / 1000.0 + 300.0,
                )
            except TaskError as exc:
                raise ServiceRegistryError("replayed_nonce", exc.detail, 409) from None
        return envelope


__all__ = (
    "PAPSuiteAdapter",
    "SERVICE_STATUSES",
    "SERVICE_TRANSITIONS",
    "SUITE_PAYLOAD_KEYS",
    "ServiceRegistry",
    "ServiceRegistryError",
    "mask_param",
    "sanitize_suite_payload",
)
