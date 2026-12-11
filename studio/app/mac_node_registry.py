"""Mac Node 注册表、PAP Node 适配器与回调验证器（E1）。

三条边界，写死在这里而不是写在文档里：

1. **mDNS 只产出候选**。:meth:`MacNodeRegistry.ingest_discovery` 写入的行一律是
   ``DISCOVERED``，永远不会被自动信任；进入 ``TRUSTED`` 必须由操作员显式给出
   **公钥指纹**（:meth:`MacNodeRegistry.trust`），指纹不合就拒绝。
2. **默认拒绝未注册能力**。每个节点在信任时提交能力清单（名字、参数 Schema、
   超时、权限级），派发前 :meth:`check_dispatch` 逐项核对；清单之外的能力一律
   拒绝，节点状态不是 ``READY`` 也拒绝。能力名里出现 shell/exec 一类字样的直接
   在注册期拒收——本端从不拼 shell 命令，能力是闭集。
3. **回调只认钉扎公钥**。:class:`CallbackVerifier` 复用 ``pap_node.validate_callback``
   （闭集字段、±120s 时间窗、result 白名单、签名），再用持久化 nonce 表挡住
   跨重启的 message_id 重放；任何一项失败都 fail closed。

线协议仍然是 ``pap_node`` 的 12 键信封，这里不新增信封、不改签名算法。
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Tuple

from . import pap_crypto, pap_node
from .database import Database
from .task_lifecycle import TaskError

NODE_STATUSES: Tuple[str, ...] = ("DISCOVERED", "TRUSTED", "READY", "BUSY", "OFFLINE", "REVOKED")
NODE_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
    "DISCOVERED": ("TRUSTED", "REVOKED"),
    "TRUSTED": ("READY", "OFFLINE", "REVOKED"),
    "READY": ("BUSY", "OFFLINE", "REVOKED"),
    "BUSY": ("READY", "OFFLINE", "REVOKED"),
    "OFFLINE": ("READY", "REVOKED"),
    "REVOKED": (),
}
CAPABILITY_PERMISSIONS = ("read", "write", "sensitive")
_SHELL_MARKERS = ("shell", "exec", "command", "eval", "system", "spawn", "bash", "zsh", "sh.")
_NODE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,127}$")
_NODE_CAP_RE = re.compile(r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){1,7}$")
_MAX_SCHEMA_BYTES = 16 * 1024


class NodeRegistryError(RuntimeError):
    """节点注册/信任/派发前检查的拒绝。"""

    def __init__(self, code: str, detail: str = "", status_code: int = 409) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


def _json_dump(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _json_load(raw: Any, default: Any) -> Any:
    if raw in (None, ""):
        return default
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default


def _require_node_id(value: Any) -> str:
    text = str(value or "")
    if not _NODE_ID_RE.match(text):
        raise NodeRegistryError("node_id_invalid", "node_id 必须匹配 [A-Za-z0-9][A-Za-z0-9._:-]{2,127}", 400)
    return text


def normalize_capability(spec: Mapping[str, Any]) -> Dict[str, Any]:
    """能力清单条目：名字、输入 Schema、超时、权限级；照抄白名单字段。"""
    name = str(spec.get("name") or "").strip().lower()
    if not _NODE_CAP_RE.match(name):
        raise NodeRegistryError("capability_invalid", f"能力名不合法：{name!r}", 400)
    if any(marker in name for marker in _SHELL_MARKERS):
        raise NodeRegistryError("capability_shell_refused", f"能力名含 shell 执行字样：{name}", 400)
    permission = str(spec.get("permission") or "read").lower()
    if permission not in CAPABILITY_PERMISSIONS:
        raise NodeRegistryError("capability_permission_invalid", f"权限级必须是 {CAPABILITY_PERMISSIONS}", 400)
    try:
        timeout = int(spec.get("timeout_seconds") or 30)
    except (TypeError, ValueError):
        raise NodeRegistryError("capability_timeout_invalid", "timeout_seconds 必须是整数", 400) from None
    if not 1 <= timeout <= 3600:
        raise NodeRegistryError("capability_timeout_invalid", "timeout_seconds 必须在 1–3600 秒", 400)
    schema = spec.get("input_schema")
    if schema is None:
        schema = {"type": "object"}
    if not isinstance(schema, Mapping):
        raise NodeRegistryError("capability_schema_invalid", "input_schema 必须是 JSON 对象", 400)
    if len(_json_dump(dict(schema)).encode("utf-8")) > _MAX_SCHEMA_BYTES:
        raise NodeRegistryError("capability_schema_invalid", "input_schema 超过 16 KiB", 400)
    description = str(spec.get("description") or "")[:200]
    return {
        "name": name,
        "input_schema": dict(schema),
        "timeout_seconds": timeout,
        "permission": permission,
        "description": description,
    }


def normalize_capability_catalog(catalog: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    seen = set()
    for spec in catalog or ():
        if not isinstance(spec, Mapping):
            raise NodeRegistryError("capability_invalid", "能力清单条目必须是对象", 400)
        normalized = normalize_capability(spec)
        if normalized["name"] in seen:
            raise NodeRegistryError("capability_duplicate", f"能力重复：{normalized['name']}", 400)
        seen.add(normalized["name"])
        items.append(normalized)
    return items


def _node_from_row(row: Any) -> Dict[str, Any]:
    record = dict(row)
    record["capabilities"] = _json_load(record.get("capabilities_json"), [])
    return record


def _fingerprint(public_key: str) -> str:
    try:
        return pap_crypto.fingerprint(public_key)
    except pap_crypto.PapCryptoError:
        return ""


class MacNodeRegistry:
    """``pap_nodes`` 表的唯一写入口：候选、信任、心跳与派发前检查。"""

    def __init__(self, db: Database, *, clock: Callable[[], float] = time.time) -> None:
        self.db = db
        self.clock = clock

    # ------------------------------------------------------------- 读取
    def get(self, node_id: str) -> Dict[str, Any]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM pap_nodes WHERE node_id = ?", (_require_node_id(node_id),)
            ).fetchone()
        if row is None:
            raise NodeRegistryError("node_not_found", "节点未注册", status_code=404)
        return _node_from_row(row)

    def list(self, *, status: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        capped = max(1, min(int(limit), 200))
        with self.db._lock:
            if status:
                if status not in NODE_STATUSES:
                    raise NodeRegistryError("status_invalid", f"未知状态 {status!r}", 400)
                rows = self.db.conn.execute(
                    "SELECT * FROM pap_nodes WHERE status = ? ORDER BY updated_at DESC LIMIT ?",
                    (status, capped),
                ).fetchall()
            else:
                rows = self.db.conn.execute(
                    "SELECT * FROM pap_nodes ORDER BY updated_at DESC LIMIT ?", (capped,)
                ).fetchall()
        return [_node_from_row(row) for row in rows]

    # ------------------------------------------------------------- 发现
    def ingest_discovery(self, candidates: Iterable[Mapping[str, Any]], *,
                         actor: str = "") -> List[Dict[str, Any]]:
        """mDNS 候选只落 ``DISCOVERED``；已信任/已吊销的节点绝不因发现而降级。"""
        results: List[Dict[str, Any]] = []
        moment = float(self.clock())
        for candidate in candidates or ():
            if not isinstance(candidate, Mapping):
                raise NodeRegistryError("candidate_invalid", "发现条目必须是对象", 400)
            node_id = _require_node_id(candidate.get("node_id") or candidate.get("name"))
            host = str(candidate.get("host") or candidate.get("address") or "").strip()
            try:
                port = int(candidate.get("port") or 0)
            except (TypeError, ValueError):
                raise NodeRegistryError("candidate_invalid", "发现条目的 port 不是整数", 400) from None
            if not host or not 1 <= port <= 65535:
                raise NodeRegistryError("candidate_invalid", "发现条目缺少 host/port", 400)
            base_url = f"http://{host}:{port}"
            with self.db.transaction() as conn:
                row = conn.execute(
                    "SELECT * FROM pap_nodes WHERE node_id = ?", (node_id,)
                ).fetchone()
                if row is None:
                    conn.execute(
                        "INSERT INTO pap_nodes (node_id, base_url, public_key, key_fingerprint, "
                        "status, capabilities_json, source, note, discovered_at, updated_at) "
                        "VALUES (?, ?, '', '', 'DISCOVERED', '[]', 'mdns', ?, ?, ?)",
                        (node_id, base_url[:256], str(candidate.get("note") or "")[:200],
                         moment, moment),
                    )
                    results.append({"node_id": node_id, "status": "DISCOVERED", "created": True})
                elif str(row["status"]) == "DISCOVERED":
                    conn.execute(
                        "UPDATE pap_nodes SET base_url = ?, updated_at = ? WHERE node_id = ?",
                        (base_url[:256], moment, node_id),
                    )
                    results.append({"node_id": node_id, "status": "DISCOVERED", "created": False})
                else:
                    results.append({"node_id": node_id, "status": str(row["status"]), "ignored": True})
        return results

    def register_candidate(
        self,
        node_id: str,
        *,
        base_url: str,
        public_key: str,
        source: str = "manual",
        note: str = "",
    ) -> Dict[str, Any]:
        """手工登记一个待信任节点；公钥指纹落库，状态仍是 ``DISCOVERED``。"""
        nid = _require_node_id(node_id)
        if not pap_crypto.key_shape_ok(public_key):
            raise NodeRegistryError("public_key_invalid", "公钥必须是 32 字节 base64url", 400)
        moment = float(self.clock())
        fingerprint = pap_crypto.fingerprint(public_key)
        with self.db.transaction() as conn:
            row = conn.execute("SELECT * FROM pap_nodes WHERE node_id = ?", (nid,)).fetchone()
            if row is not None:
                if str(row["status"]) == "REVOKED":
                    raise NodeRegistryError("node_revoked", "节点已吊销，登记新密钥请换 node_id", 410)
                if str(row["public_key"]) and str(row["public_key"]) != public_key:
                    raise NodeRegistryError(
                        "node_key_conflict", "该 node_id 已绑定另一把公钥；轮换请先吊销", 409
                    )
                conn.execute(
                    "UPDATE pap_nodes SET base_url = ?, public_key = ?, key_fingerprint = ?, "
                    "source = ?, note = ?, updated_at = ? WHERE node_id = ?",
                    (str(base_url)[:256], public_key, fingerprint, str(source)[:32],
                     str(note)[:200], moment, nid),
                )
            else:
                conn.execute(
                    "INSERT INTO pap_nodes (node_id, base_url, public_key, key_fingerprint, "
                    "status, capabilities_json, source, note, discovered_at, updated_at) "
                    "VALUES (?, ?, ?, ?, 'DISCOVERED', '[]', ?, ?, ?, ?)",
                    (nid, str(base_url)[:256], public_key, fingerprint,
                     str(source)[:32], str(note)[:200], moment, moment),
                )
        return self.get(nid)

    # ------------------------------------------------------------- 信任
    def trust(
        self,
        node_id: str,
        *,
        expected_fingerprint: str,
        capabilities: Iterable[Mapping[str, Any]] = (),
        allow_private: bool = False,
        actor: str = "",
    ) -> Dict[str, Any]:
        """显式信任：指纹必须与操作员给出的完全一致，地址重过 SSRF 闸。"""
        nid = _require_node_id(node_id)
        node = self.get(nid)
        if node["status"] != "DISCOVERED":
            raise NodeRegistryError(
                "unexpected_status",
                f"只有 DISCOVERED 可被信任，当前 {node['status']}",
            )
        if not str(node["public_key"]):
            raise NodeRegistryError("node_key_missing", "节点没有登记公钥，先 register_candidate", 409)
        fingerprint = _fingerprint(str(node["public_key"]))
        if not expected_fingerprint or str(expected_fingerprint) != fingerprint:
            raise NodeRegistryError("fingerprint_mismatch", "公钥指纹与操作员给出的不一致", 403)
        try:
            pap_node.validate_node_url(
                str(node["base_url"]), allow_private=allow_private, pinned_key=str(node["public_key"])
            )
        except pap_node.PapNodeError as exc:
            raise NodeRegistryError(exc.code, exc.detail, exc.status_code) from None
        catalog = normalize_capability_catalog(capabilities)
        unknown = [item["name"] for item in catalog if item["name"] not in pap_node.NODE_CAPABILITIES]
        if unknown:
            raise NodeRegistryError(
                "capability_unknown", f"PAP Node 只支持 {pap_node.NODE_CAPABILITIES}，收到 {unknown}", 400
            )
        moment = float(self.clock())
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE pap_nodes SET status = 'TRUSTED', capabilities_json = ?, trusted_at = ?, "
                "updated_at = ? WHERE node_id = ? AND status = 'DISCOVERED'",
                (_json_dump(catalog), moment, moment, nid),
            )
        return self.get(nid)

    def heartbeat(self, node_id: str, *, busy: bool = False,
                  capabilities: Optional[Iterable[Mapping[str, Any]]] = None) -> Dict[str, Any]:
        nid = _require_node_id(node_id)
        node = self.get(nid)
        if node["status"] == "REVOKED":
            raise NodeRegistryError("node_revoked", "节点已吊销，心跳被拒", 410)
        if node["status"] == "DISCOVERED":
            raise NodeRegistryError("node_untrusted", "节点尚未被信任", 409)
        target = "BUSY" if busy else "READY"
        moment = float(self.clock())
        with self.db.transaction() as conn:
            if capabilities is not None:
                catalog = normalize_capability_catalog(capabilities)
                conn.execute(
                    "UPDATE pap_nodes SET status = ?, capabilities_json = ?, last_seen_at = ?, "
                    "updated_at = ? WHERE node_id = ?",
                    (target, _json_dump(catalog), moment, moment, nid),
                )
            else:
                conn.execute(
                    "UPDATE pap_nodes SET status = ?, last_seen_at = ?, updated_at = ? WHERE node_id = ?",
                    (target, moment, moment, nid),
                )
        return self.get(nid)

    def mark_offline(self, node_id: str) -> Dict[str, Any]:
        nid = _require_node_id(node_id)
        node = self.get(nid)
        if node["status"] == "REVOKED":
            return node
        moment = float(self.clock())
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE pap_nodes SET status = 'OFFLINE', updated_at = ? WHERE node_id = ? AND status != 'REVOKED'",
                (moment, nid),
            )
        return self.get(nid)

    def revoke(self, node_id: str, *, actor: str = "", reason: str = "") -> Dict[str, Any]:
        nid = _require_node_id(node_id)
        node = self.get(nid)
        if node["status"] == "REVOKED":
            return node
        moment = float(self.clock())
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE pap_nodes SET status = 'REVOKED', note = ?, updated_at = ? WHERE node_id = ?",
                (str(reason or node["note"])[:200], moment, nid),
            )
        return self.get(nid)

    # ------------------------------------------------------------- 派发闸
    def check_dispatch(self, node_id: str, capability: str) -> Dict[str, Any]:
        """默认拒绝：节点必须是 READY，能力必须在信任期登记过的清单里。"""
        node = self.get(node_id)
        if node["status"] == "REVOKED":
            raise NodeRegistryError("node_revoked", "节点已吊销，禁止派发", 410)
        if node["status"] != "READY":
            raise NodeRegistryError("node_not_ready", f"节点状态 {node['status']} 不可派发", 409)
        name = str(capability or "").strip().lower()
        if name not in pap_node.NODE_CAPABILITIES:
            raise NodeRegistryError("capability_unknown", f"PAP Node 不支持 {name!r}", 400)
        catalog = {item["name"]: item for item in node["capabilities"] if isinstance(item, Mapping)}
        if name not in catalog:
            raise NodeRegistryError("capability_not_registered", f"能力 {name} 不在该节点的登记清单", 403)
        spec = catalog[name]
        return {
            "node_id": node["node_id"],
            "capability": name,
            "permission": spec.get("permission", "read"),
            "timeout_seconds": int(spec.get("timeout_seconds", 30)),
            "public_key": node["public_key"],
            "base_url": node["base_url"],
        }

    def touch(self, node_id: str) -> None:
        moment = float(self.clock())
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE pap_nodes SET last_seen_at = ?, updated_at = ? WHERE node_id = ? AND status != 'REVOKED'",
                (moment, moment, str(node_id)),
            )


# ------------------------------------------------------------- 回调验证器
class CallbackVerifier:
    """节点回调的复核漏斗：线协议校验 + 持久化重放闸。"""

    def __init__(
        self,
        registry: MacNodeRegistry,
        *,
        nonce_guard: Optional[Callable[..., Any]] = None,
        clock: Callable[[], float] = time.time,
        replay_window: float = float(pap_node.REPLAY_WINDOW_SECONDS),
    ) -> None:
        self.registry = registry
        self.nonce_guard = nonce_guard
        self.clock = clock
        self.replay_window = float(replay_window)

    def verify(
        self,
        raw: Any,
        *,
        expected_task_id: str,
        expected_capability: str,
        node_id: str,
    ) -> Dict[str, Any]:
        node = self.registry.get(node_id)
        if node["status"] == "REVOKED":
            raise NodeRegistryError("node_revoked", "节点已吊销，回调被拒", 410)
        pinned_key = str(node["public_key"])
        if not pap_crypto.key_shape_ok(pinned_key):
            raise NodeRegistryError("node_key_missing", "节点没有可用钉扎公钥", 409)
        try:
            envelope = pap_node.validate_callback(
                raw,
                expected_task_id=expected_task_id,
                expected_capability=expected_capability,
                pinned_key=pinned_key,
                now=self.clock(),
            )
        except pap_node.PapNodeError as exc:
            raise NodeRegistryError(exc.code, exc.detail, exc.status_code) from None
        if self.nonce_guard is not None:
            issued = pap_node.parse_timestamp(envelope.get("issued_at")) or self.clock()
            try:
                self.nonce_guard(
                    f"node-callback:{node_id}",
                    str(envelope.get("message_id") or ""),
                    issued + 2 * self.replay_window,
                )
            except TaskError as exc:
                raise NodeRegistryError("callback_replayed", exc.detail, 409) from None
        self.registry.touch(node_id)
        return envelope


# ---------------------------------------------------------------- 适配器
class PAPNodeAdapter:
    """把统一任务派发到 Mac Node；信封构造/回执校验全部复用 ``pap_node``。"""

    def __init__(
        self,
        registry: MacNodeRegistry,
        *,
        sender: str,
        seed_provider: Callable[[], str],
        token_provider: Callable[[], str],
        callback_url: str = "",
        allow_private: bool = False,
        transport: Optional[pap_node.Transport] = None,
        clock: Callable[[], float] = time.time,
        timeout: float = pap_node.DEFAULT_TIMEOUT,
    ) -> None:
        self.registry = registry
        self.sender = str(sender or "")
        self.seed_provider = seed_provider
        self.token_provider = token_provider
        self.callback_url = str(callback_url or "")
        self.allow_private = bool(allow_private)
        self.transport = transport
        self.clock = clock
        self.timeout = float(timeout)

    def _client(self, decision: Mapping[str, Any]) -> pap_node.PapNodeClient:
        base_url = str(decision["base_url"])
        try:
            pap_node.validate_node_url(
                base_url, allow_private=self.allow_private, pinned_key=str(decision["public_key"])
            )
        except pap_node.PapNodeError as exc:
            raise NodeRegistryError(exc.code, exc.detail, exc.status_code) from None
        return pap_node.PapNodeClient(
            base_url=base_url,
            token=str(self.token_provider() or ""),
            sender=self.sender,
            seed_b64url=str(self.seed_provider() or ""),
            pinned_key=str(decision["public_key"]),
            allow_private=self.allow_private,
            transport=self.transport,
            timeout=self.timeout,
        )

    async def dispatch(
        self,
        *,
        node_id: str,
        capability: str,
        payload: Mapping[str, Any],
        task_id: str,
    ) -> Dict[str, Any]:
        decision = self.registry.check_dispatch(node_id, capability)
        client = self._client(decision)
        try:
            receipt = await client.dispatch_task(
                capability=capability,
                payload=payload,
                target_node=str(node_id),
                callback_url=self.callback_url or None,
                task_id=str(task_id),
                now=self.clock(),
            )
        except pap_node.PapNodeError as exc:
            raise NodeRegistryError(exc.code, exc.detail, exc.status_code) from None
        self.registry.touch(node_id)
        return {
            "task_id": str(receipt.get("task_id") or ""),
            "status": str(receipt.get("status") or ""),
            "capability": capability,
            "metrics": receipt.get("metrics") if isinstance(receipt.get("metrics"), Mapping) else {},
        }


__all__ = (
    "CAPABILITY_PERMISSIONS",
    "CallbackVerifier",
    "MacNodeRegistry",
    "NODE_STATUSES",
    "NODE_TRANSITIONS",
    "NodeRegistryError",
    "PAPNodeAdapter",
    "normalize_capability",
    "normalize_capability_catalog",
)
