"""统一工具注册表 + 按 Bot 隔离的授权、配额、Secret Vault 与签名回执。

关键约束：

* **默认拒绝**：没有注册、没给这个 Bot 授权、授权被停用、请求了工具未声明的
  权限，任何一项都直接拒绝；不存在「按名字猜权限」或跨 Bot 继承。
* **持久化**：配额计数在 ``bot_usage_counters``，限流命中在
  ``platform_rate_hits``；读写失败按拒绝处理（fail closed）。
* **Secret Vault**：密文用 ``FieldCipher`` 封装，AAD 绑定
  ``bot-secret:<bot_id>:<name>``，因此 A Bot 的密文即使被搬到 B Bot 行也解不开。
* **回执**：Ed25519 签名覆盖 ``popopx.tool-receipt.v1`` 域内的规范 JSON；
  回执只含 id、结果码与时间，不含参数或凭据。
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from . import admin_audit, pap_crypto
from .database import Database
from .field_crypto import FieldCryptoError
from .persistent_state import PersistentStateError, RateHitStore

TOOL_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*(\.[a-z][a-z0-9_-]*){0,3}$")
TOOL_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,63}$")
RISK_LEVELS = ("low", "medium", "high", "critical")
EXECUTION_TARGETS = (
    "local", "provider", "mcp", "plugin", "remote_node", "external_service", "builtin_starter",
)
KNOWN_PERMISSIONS = (
    "file.read", "file.write", "network", "command.exec",
    "message.send", "secret.read", "model.invoke", "tool.invoke",
)
RECEIPT_DOMAIN = b"popopx.tool-receipt.v1\n"


class ToolError(RuntimeError):
    def __init__(self, code: str, detail: str = "", status_code: int = 403) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _json_load(text: Any, default: Any) -> Any:
    try:
        value = json.loads(str(text or ""))
    except (TypeError, ValueError):
        return default
    return value


def _tool_from_row(row: Any) -> Dict[str, Any]:
    record = dict(row)
    record["input_schema"] = _json_load(record.pop("input_schema_json", "{}"), {})
    record["output_schema"] = _json_load(record.pop("output_schema_json", "{}"), {})
    record["permissions"] = _json_load(record.pop("permissions_json", "[]"), [])
    record["enabled"] = bool(record["enabled"])
    return record


def _grant_from_row(row: Any) -> Dict[str, Any]:
    record = dict(row)
    record["permissions"] = _json_load(record.pop("permissions_json", "[]"), [])
    record["quota"] = _json_load(record.pop("quota_json", "{}"), {})
    record["enabled"] = bool(record["enabled"])
    return record


class ToolRegistry:
    """``tool_registry`` / ``bot_tool_grants`` / ``bot_secrets`` 的唯一写入口。"""

    def __init__(
        self,
        db: Database,
        *,
        cipher: Optional[Any] = None,
        clock: Any = time.time,
    ) -> None:
        self.db = db
        self.cipher = cipher
        self.clock = clock
        self.rate_store = RateHitStore(db, clock=clock)

    # ------------------------------------------------------------- 工具
    def register(self, tool: Mapping[str, Any], *, actor: str = "") -> Dict[str, Any]:
        spec = dict(tool)
        tool_id = str(spec.get("tool_id") or "")
        if not TOOL_ID_RE.match(tool_id):
            raise ToolError("tool_id_invalid", "tool_id 必须是小写点分标识", 400)
        name = str(spec.get("name") or tool_id)
        if not TOOL_NAME_RE.match(name):
            raise ToolError("tool_name_invalid", "name 形状不合法", 400)
        permissions = self._permissions(spec.get("permissions", []))
        risk = str(spec.get("risk_level") or "low")
        if risk not in RISK_LEVELS:
            raise ToolError("risk_level_invalid", f"未知风险级别 {risk!r}", 400)
        target = str(spec.get("execution_target") or "local")
        if target not in EXECUTION_TARGETS:
            raise ToolError("execution_target_invalid", f"未知执行目标 {target!r}", 400)
        timeout = float(spec.get("timeout_seconds") or 30.0)
        if timeout <= 0 or timeout > 3600:
            raise ToolError("timeout_invalid", "timeout_seconds 必须在 (0, 3600]", 400)
        input_schema = spec.get("input_schema") or {}
        output_schema = spec.get("output_schema") or {}
        for label, schema in (("input_schema", input_schema), ("output_schema", output_schema)):
            if not isinstance(schema, Mapping):
                raise ToolError("schema_invalid", f"{label} 必须是对象", 400)
        moment = float(self.clock())
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO tool_registry (tool_id, name, description, input_schema_json, "
                "output_schema_json, provider, execution_target, permissions_json, timeout_seconds, "
                "risk_level, version, enabled, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(tool_id) DO UPDATE SET name = excluded.name, "
                "description = excluded.description, input_schema_json = excluded.input_schema_json, "
                "output_schema_json = excluded.output_schema_json, provider = excluded.provider, "
                "execution_target = excluded.execution_target, "
                "permissions_json = excluded.permissions_json, "
                "timeout_seconds = excluded.timeout_seconds, risk_level = excluded.risk_level, "
                "version = excluded.version, enabled = excluded.enabled, updated_at = excluded.updated_at",
                (
                    tool_id, name, str(spec.get("description") or "")[:500],
                    _json_dump(dict(input_schema)), _json_dump(dict(output_schema)),
                    str(spec.get("provider") or "local")[:64], target,
                    _json_dump(permissions), timeout, risk,
                    str(spec.get("version") or "1.0.0")[:32],
                    1 if spec.get("enabled", True) else 0, moment, moment,
                ),
            )
        admin_audit.record(
            self.db, "tool.register", target=tool_id,
            fields=("name", "permissions", "risk_level", "execution_target"), actor=actor,
        )
        return self.get(tool_id)

    def get(self, tool_id: str) -> Dict[str, Any]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM tool_registry WHERE tool_id = ?", (str(tool_id),)
            ).fetchone()
        if row is None:
            raise ToolError("tool_not_found", "工具未注册", 404)
        return _tool_from_row(row)

    def list(self, *, enabled_only: bool = False, limit: int = 200) -> List[Dict[str, Any]]:
        capped = max(1, min(int(limit), 500))
        with self.db._lock:
            if enabled_only:
                rows = self.db.conn.execute(
                    "SELECT * FROM tool_registry WHERE enabled = 1 ORDER BY tool_id LIMIT ?",
                    (capped,),
                ).fetchall()
            else:
                rows = self.db.conn.execute(
                    "SELECT * FROM tool_registry ORDER BY tool_id LIMIT ?", (capped,)
                ).fetchall()
        return [_tool_from_row(row) for row in rows]

    def set_enabled(self, tool_id: str, enabled: bool, *, actor: str = "") -> Dict[str, Any]:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "UPDATE tool_registry SET enabled = ?, updated_at = ? WHERE tool_id = ?",
                (1 if enabled else 0, float(self.clock()), str(tool_id)),
            )
        if not cursor.rowcount:
            raise ToolError("tool_not_found", "工具未注册", 404)
        admin_audit.record(self.db, "tool.toggle", target=str(tool_id), detail=str(bool(enabled)), actor=actor)
        return self.get(tool_id)

    # ------------------------------------------------------------- 授权
    def grant(
        self,
        bot_id: str,
        tool_id: str,
        *,
        permissions: Optional[Iterable[Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        enabled: bool = True,
        actor: str = "",
    ) -> Dict[str, Any]:
        tool = self.get(tool_id)
        bot = self.db.get_bot(str(bot_id))
        if bot is None:
            raise ToolError("bot_not_found", "Bot 不存在", 404)
        requested = self._permissions(permissions if permissions is not None else tool["permissions"])
        extra = set(requested) - set(tool["permissions"])
        if extra:
            raise ToolError("permission_not_declared", f"工具未声明权限：{sorted(extra)}", 400)
        quota_doc = dict(quota or {})
        for key in ("max_calls", "window_seconds"):
            if key in quota_doc:
                try:
                    quota_doc[key] = int(quota_doc[key])
                except (TypeError, ValueError):
                    raise ToolError("quota_invalid", f"{key} 必须是整数", 400) from None
                if quota_doc[key] <= 0:
                    raise ToolError("quota_invalid", f"{key} 必须为正", 400)
        moment = float(self.clock())
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO bot_tool_grants (bot_id, tool_id, enabled, permissions_json, "
                "quota_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(bot_id, tool_id) DO UPDATE SET enabled = excluded.enabled, "
                "permissions_json = excluded.permissions_json, quota_json = excluded.quota_json, "
                "updated_at = excluded.updated_at",
                (
                    str(bot_id), str(tool_id), 1 if enabled else 0,
                    _json_dump(requested), _json_dump(quota_doc), moment, moment,
                ),
            )
        admin_audit.record(
            self.db, "tool.grant", bot_id=str(bot_id), target=str(tool_id),
            fields=("permissions", "quota", "enabled"), actor=actor,
        )
        return self.grant_of(str(bot_id), str(tool_id)) or {}

    def revoke_grant(self, bot_id: str, tool_id: str, *, actor: str = "") -> bool:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM bot_tool_grants WHERE bot_id = ? AND tool_id = ?",
                (str(bot_id), str(tool_id)),
            )
        admin_audit.record(
            self.db, "tool.revoke", bot_id=str(bot_id), target=str(tool_id), actor=actor
        )
        return bool(cursor.rowcount)

    def grant_of(self, bot_id: str, tool_id: str) -> Optional[Dict[str, Any]]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM bot_tool_grants WHERE bot_id = ? AND tool_id = ?",
                (str(bot_id), str(tool_id)),
            ).fetchone()
        return _grant_from_row(row) if row is not None else None

    def grants(self, bot_id: str) -> List[Dict[str, Any]]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT * FROM bot_tool_grants WHERE bot_id = ? ORDER BY tool_id",
                (str(bot_id),),
            ).fetchall()
        return [_grant_from_row(row) for row in rows]

    def authorize(
        self,
        bot_id: str,
        tool_id: str,
        *,
        permissions: Iterable[Any] = (),
        target: str = "",
        consume: bool = False,
    ) -> Dict[str, Any]:
        """逐次验权；``consume=True`` 时同事务扣减配额并记一次限流命中。"""
        bot = self.db.get_bot(str(bot_id))
        if bot is None:
            raise ToolError("bot_not_found", "Bot 不存在", 404)
        tool = self.get(tool_id)
        if not tool["enabled"]:
            raise ToolError("tool_disabled", "工具已停用", 409)
        grant = self.grant_of(str(bot_id), str(tool_id))
        if grant is None or not grant["enabled"]:
            raise ToolError("tool_not_granted", "该 Bot 未被授权使用此工具", 403)
        requested = set(self._permissions(permissions))
        if not requested:
            requested = set(grant["permissions"])
        undeclared = requested - set(tool["permissions"])
        if undeclared:
            raise ToolError("permission_not_declared", f"工具未声明权限：{sorted(undeclared)}", 403)
        missing = requested - set(grant["permissions"])
        if missing:
            raise ToolError("permission_not_granted", f"授权缺少权限：{sorted(missing)}", 403)
        policy = self.policy(str(bot_id))
        if "file.read" in requested or "file.write" in requested:
            self._check_file_scope(policy, target)
        if "network" in requested:
            self._check_domain_scope(policy, target)
        remaining = None
        quota = grant.get("quota") or {}
        if consume and quota.get("max_calls"):
            remaining = self.consume_quota(
                str(bot_id), f"tool:{tool_id}", int(quota["max_calls"]),
                int(quota.get("window_seconds") or 3600),
            )
        if consume and not self._rate_allow(str(bot_id), str(tool_id), policy):
            raise ToolError("tool_rate_limited", "该 Bot 的工具调用频率超限", 429)
        return {
            "allowed": True,
            "bot_id": str(bot_id),
            "tool_id": str(tool_id),
            "permissions": sorted(requested),
            "risk_level": tool["risk_level"],
            "execution_target": tool["execution_target"],
            "remaining": remaining,
        }

    def _rate_allow(self, bot_id: str, tool_id: str, policy: Mapping[str, Any]) -> bool:
        limits = policy.get("rate_limit") if isinstance(policy.get("rate_limit"), Mapping) else {}
        window = int(limits.get("window_seconds") or 60)
        hits = int(limits.get("hits") or 120)
        try:
            stamps = self.rate_store.recent(
                f"tool:{bot_id}:{tool_id}", "invoke",
                since=float(self.clock()) - window, now=float(self.clock()),
            )
            if len(stamps) >= hits:
                return False
            self.rate_store.record(f"tool:{bot_id}:{tool_id}", "invoke", ts=float(self.clock()))
            return True
        except PersistentStateError:
            return False

    @staticmethod
    def _check_file_scope(policy: Mapping[str, Any], target: str) -> None:
        roots = [str(item) for item in policy.get("file_roots") or []]
        if not roots or not str(target or "").strip():
            raise ToolError("file_scope_denied", "Bot 未配置文件根或请求缺目标路径", 403)
        try:
            resolved = Path(str(target)).expanduser().resolve(strict=False)
        except OSError:
            raise ToolError("file_scope_denied", "目标路径无法解析", 403) from None
        for root in roots:
            try:
                base = Path(root).expanduser().resolve(strict=False)
            except OSError:
                continue
            if resolved == base or base in resolved.parents:
                return
        raise ToolError("file_scope_denied", "目标路径不在 Bot 的文件范围内", 403)

    @staticmethod
    def _check_domain_scope(policy: Mapping[str, Any], target: str) -> None:
        domains = [str(item).lower().lstrip(".") for item in policy.get("allowed_domains") or []]
        host = str(target or "").strip().lower()
        if not host or not domains:
            raise ToolError("domain_scope_denied", "Bot 未配置允许域名或请求缺目标域名", 403)
        if not any(host == item or host.endswith("." + item) for item in domains):
            raise ToolError("domain_scope_denied", "目标域名不在 Bot 的白名单内", 403)

    # ------------------------------------------------------------- 策略
    def set_policy(
        self,
        bot_id: str,
        *,
        file_roots: Iterable[Any] = (),
        allowed_domains: Iterable[Any] = (),
        rate_limit: Optional[Mapping[str, Any]] = None,
        resource_quota: Optional[Mapping[str, Any]] = None,
        actor: str = "",
    ) -> Dict[str, Any]:
        if self.db.get_bot(str(bot_id)) is None:
            raise ToolError("bot_not_found", "Bot 不存在", 404)
        roots = []
        for item in file_roots:
            text = str(item or "").strip()
            if not text:
                continue
            roots.append(str(Path(text).expanduser().resolve(strict=False)))
        domains = sorted({str(item).strip().lower().lstrip(".") for item in allowed_domains if str(item).strip()})
        moment = float(self.clock())
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO bot_runtime_policies (bot_id, file_roots_json, allowed_domains_json, "
                "rate_limit_json, resource_quota_json, updated_at) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(bot_id) DO UPDATE SET file_roots_json = excluded.file_roots_json, "
                "allowed_domains_json = excluded.allowed_domains_json, "
                "rate_limit_json = excluded.rate_limit_json, "
                "resource_quota_json = excluded.resource_quota_json, updated_at = excluded.updated_at",
                (
                    str(bot_id), _json_dump(roots), _json_dump(domains),
                    _json_dump(dict(rate_limit or {})), _json_dump(dict(resource_quota or {})), moment,
                ),
            )
        admin_audit.record(
            self.db, "tool.policy", bot_id=str(bot_id),
            fields=("file_roots", "allowed_domains", "rate_limit", "resource_quota"), actor=actor,
        )
        return self.policy(str(bot_id))

    def policy(self, bot_id: str) -> Dict[str, Any]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM bot_runtime_policies WHERE bot_id = ?", (str(bot_id),)
            ).fetchone()
        if row is None:
            return {"bot_id": str(bot_id), "file_roots": [], "allowed_domains": [],
                    "rate_limit": {}, "resource_quota": {}}
        return {
            "bot_id": str(row["bot_id"]),
            "file_roots": _json_load(row["file_roots_json"], []),
            "allowed_domains": _json_load(row["allowed_domains_json"], []),
            "rate_limit": _json_load(row["rate_limit_json"], {}),
            "resource_quota": _json_load(row["resource_quota_json"], {}),
        }

    def consume_quota(self, bot_id: str, scope: str, limit: int, window_seconds: int) -> int:
        cap = max(1, int(limit))
        width = max(1, int(window_seconds))
        moment = float(self.clock())
        window_start = moment - (moment % width)
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT used FROM bot_usage_counters WHERE bot_id = ? AND scope = ? "
                "AND window_start = ?",
                (str(bot_id), str(scope), window_start),
            ).fetchone()
            used = int(row["used"]) if row is not None else 0
            if used >= cap:
                raise ToolError("quota_exceeded", f"{scope} 配额已用尽（{used}/{cap}）", 429)
            if row is None:
                conn.execute(
                    "INSERT INTO bot_usage_counters (bot_id, scope, window_start, used) "
                    "VALUES (?, ?, ?, 1)",
                    (str(bot_id), str(scope), window_start),
                )
            else:
                conn.execute(
                    "UPDATE bot_usage_counters SET used = used + 1 "
                    "WHERE bot_id = ? AND scope = ? AND window_start = ?",
                    (str(bot_id), str(scope), window_start),
                )
        return cap - used - 1

    # ------------------------------------------------------------- Vault
    def put_secret(
        self, bot_id: str, name: str, value: str, *, note: str = "", actor: str = ""
    ) -> Dict[str, Any]:
        if self.cipher is None:
            raise ToolError("vault_unavailable", "字段密钥未配置，Secret Vault 不可用", 503)
        if self.db.get_bot(str(bot_id)) is None:
            raise ToolError("bot_not_found", "Bot 不存在", 404)
        if not TOOL_NAME_RE.match(str(name or "")):
            raise ToolError("secret_name_invalid", "secret 名称不合法", 400)
        text = str(value or "")
        if not text or "\n" in text or "\r" in text:
            raise ToolError("secret_value_invalid", "secret 值不能为空或包含换行", 400)
        purpose = self._secret_purpose(bot_id, name)
        try:
            ciphertext = self.cipher.encrypt(text, purpose=purpose)
        except FieldCryptoError as exc:
            raise ToolError("vault_unavailable", str(exc)[:96], 503) from None
        moment = float(self.clock())
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO bot_secrets (bot_id, secret_name, ciphertext, note, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(bot_id, secret_name) DO UPDATE SET "
                "ciphertext = excluded.ciphertext, note = excluded.note, updated_at = excluded.updated_at",
                (str(bot_id), str(name), ciphertext, str(note)[:200], moment, moment),
            )
        admin_audit.record(
            self.db, "secret.put", bot_id=str(bot_id), target=str(name),
            fields=("secret_name", "note"), actor=actor,
        )
        return {"bot_id": str(bot_id), "secret_name": str(name), "updated_at": moment}

    def get_secret(self, bot_id: str, name: str) -> str:
        if self.cipher is None:
            raise ToolError("vault_unavailable", "字段密钥未配置，Secret Vault 不可用", 503)
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT ciphertext FROM bot_secrets WHERE bot_id = ? AND secret_name = ?",
                (str(bot_id), str(name)),
            ).fetchone()
        if row is None:
            raise ToolError("secret_not_found", "secret 不存在", 404)
        try:
            return str(self.cipher.decrypt(
                str(row["ciphertext"]), purpose=self._secret_purpose(bot_id, name)
            ))
        except FieldCryptoError as exc:
            raise ToolError("secret_unavailable", "secret 解密失败", 503) from None

    def list_secrets(self, bot_id: str) -> List[Dict[str, Any]]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT secret_name, note, created_at, updated_at FROM bot_secrets "
                "WHERE bot_id = ? ORDER BY secret_name",
                (str(bot_id),),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_secret(self, bot_id: str, name: str, *, actor: str = "") -> bool:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM bot_secrets WHERE bot_id = ? AND secret_name = ?",
                (str(bot_id), str(name)),
            )
        admin_audit.record(
            self.db, "secret.delete", bot_id=str(bot_id), target=str(name), actor=actor
        )
        return bool(cursor.rowcount)

    def resolve_secret_refs(self, bot_id: str, refs: Iterable[Any]) -> Dict[str, str]:
        out: Dict[str, str] = {}
        for ref in refs:
            text = str(ref or "")
            if not text.startswith("vault://"):
                raise ToolError("secret_ref_invalid", "只接受 vault://<name> 引用", 400)
            name = text[len("vault://"):]
            out[name] = self.get_secret(str(bot_id), name)
        return out

    @staticmethod
    def _secret_purpose(bot_id: str, name: str) -> str:
        return f"bot-secret:{bot_id}:{name}"

    # ------------------------------------------------------------- 回执
    def signed_receipt(
        self,
        *,
        seed_b64url: str,
        bot_id: str,
        tool_id: str,
        task_id: str,
        outcome: str,
        detail: str = "",
        at: Optional[float] = None,
    ) -> Dict[str, Any]:
        moment = float(at if at is not None else self.clock())
        claims = {
            "receipt_version": 1,
            "bot_id": str(bot_id)[:128],
            "tool_id": str(tool_id)[:96],
            "task_id": str(task_id)[:128],
            "outcome": str(outcome)[:32],
            "detail": str(detail)[:128],
            "issued_at": round(moment, 3),
        }
        message = RECEIPT_DOMAIN + _json_dump(claims).encode("utf-8")
        try:
            signature = pap_crypto.sign_message(seed_b64url, message)
            public_key = pap_crypto.public_key_b64_from_seed(seed_b64url)
        except Exception as exc:  # noqa: BLE001
            raise ToolError("receipt_signing_failed", type(exc).__name__, 503) from None
        return {
            "claims": claims,
            "signature": signature,
            "public_key": public_key,
            "key_fingerprint": pap_crypto.fingerprint(public_key),
        }

    @staticmethod
    def verify_receipt(receipt: Mapping[str, Any]) -> bool:
        claims = receipt.get("claims")
        if not isinstance(claims, Mapping):
            return False
        message = RECEIPT_DOMAIN + _json_dump(dict(claims)).encode("utf-8")
        return pap_crypto.verify_message(
            str(receipt.get("public_key") or ""),
            str(receipt.get("signature") or ""),
            message,
        )

    def _permissions(self, values: Iterable[Any]) -> List[str]:
        out: List[str] = []
        for item in values or ():
            text = str(item or "")
            if text not in KNOWN_PERMISSIONS:
                raise ToolError("permission_unknown", f"未知权限 {text!r}", 400)
            if text not in out:
                out.append(text)
        return sorted(out)


__all__ = (
    "EXECUTION_TARGETS",
    "KNOWN_PERMISSIONS",
    "RECEIPT_DOMAIN",
    "RISK_LEVELS",
    "ToolError",
    "ToolRegistry",
)
