"""文件 / 命令 / 网络三级资源白名单与单次签名放行。

策略只回答两个问题：**这份执行画像允许什么**，以及**一次越界请求是否已拿到主人的
单次签名授权**。默认拒绝：任何一类白名单为空就不放行（文件例外——调用方可以传入
Bot 自己的 ``files`` 目录作为隐式根，等价于「只准碰自己的工作区」）。

批准回执必须验签，且只放行一次：

* Ed25519：复用客户端的 ``::POPOPX_AGENT_RCPT::v1::`` 信封（``task`` 字段填请求号），
  TOFU 绑定首次签名公钥；
* HMAC：``::POPOPX_RESOURCE_RCPT::v1::`` 信封，密钥由私钥派生成，给没有 Ed25519
  客户端的本地运维面使用。

``::CB::ppxok_<请求号>`` 这类旧式无签名回调**不会**放行资源请求：本模块不存在无签名
的批准入口。
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import shlex
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence
from urllib.parse import urlsplit

from .agent_task_cards import AGENT_RECEIPT_MARKER, parse_agent_receipt, verify_agent_receipt

RESOURCE_KINDS = ("file", "command", "domain")
FILE_OPERATIONS = ("read", "write")
COMMAND_OPERATIONS = ("execute",)
DOMAIN_OPERATIONS = ("connect", "read", "write")

DEFAULT_TTL_SECONDS = 1800.0
MAX_PENDING_PER_BOT = 16
MAX_RECORDS = 256

RESOURCE_RECEIPT_MARKER = "::POPOPX_RESOURCE_RCPT::"
RESOURCE_RECEIPT_SCHEMA = "popopx.resource.receipt.v1"
RESOURCE_RECEIPT_MAX_CHARS = 4096
RESOURCE_RECEIPT_DECISIONS = ("approve", "deny")

_REQUEST_ID_RE = re.compile(r"^rq_[0-9a-f]{12}$")
_SHELL_META = frozenset(";&|<>`$\n\r\0")
_HOST_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


class PolicyError(Exception):
    """策略层拒绝；``code`` 是稳定的机器可读原因。"""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


@dataclass
class PolicyDecision:
    allowed: bool
    reason: str
    kind: str
    operation: str
    value: str
    allowlist: List[str] = field(default_factory=list)
    matched: str = ""
    raw: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "reason": self.reason,
            "kind": self.kind,
            "operation": self.operation,
            "value": self.value,
            "allowlist": list(self.allowlist),
            "matched": self.matched,
        }


def _clean(value: Any, limit: int = 200) -> str:
    return str(value if value is not None else "").strip()[:limit]


def _permissions(profile: Optional[Mapping[str, Any]]) -> Mapping[str, Any]:
    source = profile if isinstance(profile, Mapping) else {}
    permissions = source.get("permissions")
    return permissions if isinstance(permissions, Mapping) else {}


def _first_list(permissions: Mapping[str, Any], keys: Sequence[str]) -> List[str]:
    """按别名顺序取第一个**存在**的列表；显式空列表就是「全拒」，不回退。"""
    for key in keys:
        if key not in permissions:
            continue
        raw = permissions.get(key)
        if not isinstance(raw, (list, tuple)):
            return []
        out: List[str] = []
        for item in raw:
            text = _clean(item, 512)
            if text and text not in out:
                out.append(text)
        return out
    return []


def allowlist_for(profile: Optional[Mapping[str, Any]], kind: str) -> List[str]:
    permissions = _permissions(profile)
    if kind == "file":
        return _first_list(permissions, ("allowed_paths", "files"))
    if kind == "command":
        return _first_list(permissions, ("allowed_commands", "commands"))
    if kind == "domain":
        return _first_list(permissions, ("allowed_domains", "network"))
    return []


def default_operation(kind: str) -> str:
    return {"file": "read", "command": "execute", "domain": "connect"}.get(kind, "")


# ------------------------------------------------------------------ path
def canonical_path(value: Any, *, base_dir: Any = "") -> str:
    """把候选路径收敛成绝对 realpath；相对路径必须给基准目录。"""
    text = _clean(value, 4096)
    if not text or "\x00" in text:
        raise PolicyError("bad_path", "空路径或含 NUL")
    if text.startswith("~"):
        text = os.path.expanduser(text)
    path = Path(text)
    if not path.is_absolute():
        base = _clean(base_dir, 4096)
        if not base:
            raise PolicyError("bad_path", "相对路径缺少基准目录")
        path = Path(base) / path
    try:
        return str(path.resolve(strict=False))
    except (OSError, RuntimeError) as exc:
        raise PolicyError("bad_path", f"{type(exc).__name__}: {exc}") from exc


def path_allowed(allowlist: Iterable[str], candidate: Any, *, base_dir: Any = "") -> bool:
    """候选路径等于或位于任一允许目录之下才算放行；软链接在 resolve 后判定。"""
    try:
        target = canonical_path(candidate, base_dir=base_dir)
    except PolicyError:
        return False
    for entry in allowlist:
        try:
            root = canonical_path(entry, base_dir=base_dir)
        except PolicyError:
            continue
        try:
            if os.path.commonpath([target, root]) == root:
                return True
        except ValueError:
            continue
    return False


# --------------------------------------------------------------- command
def canonical_command(value: Any) -> List[str]:
    """命令按 token 解析；出现 shell 元字符直接拒绝，避免前缀匹配被 ``;`` 绕过。"""
    text = _clean(value, 2048)
    if not text:
        raise PolicyError("bad_command", "空命令")
    for char in text:
        if char in _SHELL_META:
            raise PolicyError("bad_command", f"命令含 shell 元字符 {char!r}")
    try:
        tokens = shlex.split(text, posix=True)
    except ValueError as exc:
        raise PolicyError("bad_command", f"引号不匹配: {exc}") from exc
    if not tokens:
        raise PolicyError("bad_command", "命令没有 token")
    return tokens


def command_allowed(allowlist: Iterable[str], candidate: Any) -> bool:
    try:
        tokens = canonical_command(candidate)
    except PolicyError:
        return False
    for entry in allowlist:
        try:
            prefix = canonical_command(entry)
        except PolicyError:
            continue
        if len(prefix) <= len(tokens) and tokens[: len(prefix)] == prefix:
            return True
    return False


# ---------------------------------------------------------------- domain
def canonical_domain(value: Any) -> str:
    """域名 / host:port / http(s) URL 统一成小写 host；不接受 userinfo 与其它 scheme。"""
    text = _clean(value, 2048)
    if not text:
        raise PolicyError("bad_domain", "空域名")
    if "://" in text:
        parsed = urlsplit(text)
        if parsed.scheme.lower() not in ("http", "https"):
            raise PolicyError("bad_domain", f"不支持的 scheme {parsed.scheme!r}")
        if parsed.username or parsed.password:
            raise PolicyError("bad_domain", "URL 不允许 userinfo")
        host = parsed.hostname or ""
    elif text.startswith("["):
        end = text.find("]")
        if end <= 1:
            raise PolicyError("bad_domain", "IPv6 方括号不完整")
        host = text[1:end]
    elif text.count(":") == 1:
        host, _, port = text.partition(":")
        if port and not port.isdigit():
            raise PolicyError("bad_domain", f"非法端口 {port!r}")
    else:
        host = text
    host = host.strip().lower().rstrip(".")
    if not host:
        raise PolicyError("bad_domain", "缺少主机名")
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise PolicyError("bad_domain", "IDNA 编码失败") from exc
    if len(host) > 253:
        raise PolicyError("bad_domain", "主机名超过 253 字符")
    labels = host.split(".")
    if not all(_HOST_LABEL_RE.match(label) for label in labels):
        raise PolicyError("bad_domain", f"非法主机名 {host!r}")
    return host


def _domain_entry(entry: Any) -> str:
    text = _clean(entry, 512).lower().rstrip(".")
    if text.startswith("*."):
        return "*." + canonical_domain(text[2:])
    if text.startswith("."):
        return "." + canonical_domain(text[1:])
    return canonical_domain(text)


def domain_allowed(allowlist: Iterable[str], candidate: Any) -> bool:
    try:
        host = canonical_domain(candidate)
    except PolicyError:
        return False
    for entry in allowlist:
        try:
            rule = _domain_entry(entry)
        except PolicyError:
            continue
        if rule.startswith("*."):
            apex = rule[2:]
            if host != apex and host.endswith("." + apex):
                return True
        elif rule.startswith("."):
            apex = rule[1:]
            if host == apex or host.endswith(rule):
                return True
        elif host == rule:
            return True
    return False


# ---------------------------------------------------------------- decision
def check_resource(
    profile: Optional[Mapping[str, Any]],
    kind: str,
    value: Any,
    *,
    operation: str = "",
    base_dir: Any = "",
    implicit_paths: Sequence[str] = (),
) -> PolicyDecision:
    """纯策略判断；不产生请求、不写审计、不碰磁盘。"""
    kind = _clean(kind, 16).lower()
    if kind not in RESOURCE_KINDS:
        return PolicyDecision(False, "unknown_kind", kind or "-", _clean(operation, 16), _clean(value, 512))
    op = _clean(operation, 16).lower() or default_operation(kind)
    allowed_ops = {
        "file": FILE_OPERATIONS,
        "command": COMMAND_OPERATIONS,
        "domain": DOMAIN_OPERATIONS,
    }[kind]
    if op not in allowed_ops:
        return PolicyDecision(False, "bad_operation", kind, op, _clean(value, 512))
    allow = allowlist_for(profile, kind)
    if kind == "file":
        if not allow:
            allow = [_clean(item, 512) for item in implicit_paths if _clean(item, 512)]
        try:
            target = canonical_path(value, base_dir=base_dir)
        except PolicyError as exc:
            return PolicyDecision(False, exc.code, kind, op, _clean(value, 512), allow, raw=_clean(value, 2048))
        if not allow:
            return PolicyDecision(False, "empty_allowlist", kind, op, target, allow, raw=_clean(value, 2048))
        for entry in allow:
            if path_allowed([entry], target, base_dir=base_dir):
                return PolicyDecision(True, "allowlisted", kind, op, target, allow, entry, _clean(value, 2048))
        return PolicyDecision(False, "path_not_allowed", kind, op, target, allow, raw=_clean(value, 2048))
    if kind == "command":
        raw = _clean(value, 2048)
        try:
            canonical_command(raw)
        except PolicyError as exc:
            return PolicyDecision(False, exc.code, kind, op, raw, allow, raw=raw)
        if not allow:
            return PolicyDecision(False, "empty_allowlist", kind, op, raw, allow, raw=raw)
        for entry in allow:
            if command_allowed([entry], raw):
                return PolicyDecision(True, "allowlisted", kind, op, raw, allow, entry, raw=raw)
        return PolicyDecision(False, "command_not_allowed", kind, op, raw, allow, raw=raw)
    raw = _clean(value, 2048)
    try:
        host = canonical_domain(raw)
    except PolicyError as exc:
        return PolicyDecision(False, exc.code, kind, op, raw, allow, raw=raw)
    if not allow:
        return PolicyDecision(False, "empty_allowlist", kind, op, host, allow, raw=raw)
    for entry in allow:
        if domain_allowed([entry], host):
            return PolicyDecision(True, "allowlisted", kind, op, host, allow, entry, raw=raw)
    return PolicyDecision(False, "domain_not_allowed", kind, op, host, allow, raw=raw)


# ------------------------------------------------------------- HMAC receipt
def resource_receipt_key(secret: str | bytes | None) -> bytes:
    """把本地 A2A 主密钥派生成专用的资源审批密钥，不直接复用原密钥。"""
    raw = secret.encode("utf-8") if isinstance(secret, str) else bytes(secret or b"")
    if not raw:
        raise PolicyError("bad_secret", "HMAC 审批密钥为空")
    return hmac.new(raw, b"popopx.resource.approval.v1", hashlib.sha256).digest()


def canonical_resource_receipt_body(receipt: Mapping[str, str]) -> bytes:
    body = {
        "at": receipt["at"],
        "decision": receipt["decision"],
        "request": receipt["request"],
        "schema": RESOURCE_RECEIPT_SCHEMA,
    }
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def is_resource_receipt_text(text: Any) -> bool:
    return isinstance(text, str) and text.strip().startswith(RESOURCE_RECEIPT_MARKER)


def parse_resource_receipt(text: Any) -> Optional[Dict[str, str]]:
    """只做形状校验，不验签；失败返回 ``None``。"""
    if not isinstance(text, str):
        return None
    trimmed = text.strip()
    if not trimmed.startswith(RESOURCE_RECEIPT_MARKER) or len(trimmed) > RESOURCE_RECEIPT_MAX_CHARS:
        return None
    after = trimmed[len(RESOURCE_RECEIPT_MARKER):]
    if not after.startswith("v1::"):
        return None
    try:
        root = json.loads(after[4:])
    except (TypeError, ValueError):
        return None
    if not isinstance(root, Mapping) or root.get("schema") != RESOURCE_RECEIPT_SCHEMA:
        return None
    request_id = root.get("request")
    decision = root.get("decision")
    at = root.get("at")
    signature = root.get("sig")
    if not isinstance(request_id, str) or not _REQUEST_ID_RE.match(request_id):
        return None
    if decision not in RESOURCE_RECEIPT_DECISIONS:
        return None
    if not isinstance(at, str) or not 1 <= len(at) <= 40:
        return None
    if not isinstance(signature, str) or not re.fullmatch(r"[0-9a-f]{64}", signature):
        return None
    return {"request": request_id, "decision": decision, "at": at, "sig": signature}


def verify_resource_hmac(receipt: Mapping[str, str], secret: str | bytes | None) -> bool:
    try:
        key = resource_receipt_key(secret)
    except PolicyError:
        return False
    expected = hmac.new(key, canonical_resource_receipt_body(receipt), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, str(receipt.get("sig") or ""))


def build_hmac_receipt(
    request_id: str,
    decision: str,
    secret: str | bytes | None,
    *,
    at: str = "",
) -> str:
    """本地运维面生成 HMAC 批准/拒绝回执；测试也用它构造真实签名帧。"""
    if not _REQUEST_ID_RE.match(str(request_id or "")):
        raise PolicyError("bad_receipt", f"非法请求号 {request_id!r}")
    if decision not in RESOURCE_RECEIPT_DECISIONS:
        raise PolicyError("bad_receipt", f"非法决定 {decision!r}")
    moment = at or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    body = {"request": request_id, "decision": decision, "at": moment}
    signature = hmac.new(
        resource_receipt_key(secret), canonical_resource_receipt_body(body), hashlib.sha256
    ).hexdigest()
    return RESOURCE_RECEIPT_MARKER + "v1::" + json.dumps(
        {**body, "schema": RESOURCE_RECEIPT_SCHEMA, "sig": signature},
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )


# -------------------------------------------------------------- request gate
def _public(record: Mapping[str, Any]) -> Dict[str, Any]:
    out = dict(record)
    out["allowlist"] = list(record.get("allowlist") or [])
    return out


def resource_scope(record: Mapping[str, Any]) -> str:
    allow = ", ".join(str(item) for item in list(record.get("allowlist") or ())) or "-"
    return (
        f"{record.get('kind')}:{record.get('operation')} target={record.get('value')} allow={allow}"
    )[:240]


class ResourceGate:
    """进程内待审批登记表；批准绑定签名，消费一次即失效。"""

    def __init__(
        self,
        *,
        audit: Optional[Any] = None,
        clock: Any = time.time,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        max_pending_per_bot: int = MAX_PENDING_PER_BOT,
    ) -> None:
        self._audit_hook = audit
        self.clock = clock
        self.ttl_seconds = max(30.0, float(ttl_seconds))
        self.max_pending_per_bot = max(1, int(max_pending_per_bot))
        self._records: Dict[str, Dict[str, Any]] = {}

    # ------------------------------------------------------------- plumbing
    def _audit(self, event: str, *, level: str = "info", record: Optional[Mapping[str, Any]] = None,
               detail: str = "", extra: Optional[Mapping[str, Any]] = None) -> None:
        hook = self._audit_hook
        if hook is None:
            return
        row = record or {}
        data = {
            "kind": row.get("kind", ""),
            "operation": row.get("operation", ""),
            "resource_sha256": hashlib.sha256(str(row.get("value") or "").encode("utf-8")).hexdigest()[:16],
            "request_id": row.get("id", ""),
            "source": row.get("source", ""),
        }
        if extra:
            data.update(dict(extra))
        try:
            hook("orchestrator", event, bot_id=str(row.get("bot_id") or ""), level=level,
                 detail=detail[:180], data=data)
        except Exception:  # noqa: BLE001 - 审计是旁路
            pass

    def _expired(self, record: Mapping[str, Any], now: float) -> bool:
        return float(record.get("expires_at") or 0.0) <= now

    def _expire(self, record: Dict[str, Any], now: float) -> None:
        if record.get("status") in ("awaiting_user", "approved") and self._expired(record, now):
            record["status"] = "expired"
            record["resolved_at"] = now
            self._audit("resource_expired", level="warn", record=record, detail="ttl")

    def _prune(self, now: float) -> None:
        if len(self._records) <= MAX_RECORDS:
            return
        cutoff = now - self.ttl_seconds * 4
        for key, record in list(self._records.items()):
            if record.get("status") in ("consumed", "denied", "expired") and float(record.get("created_at") or 0) < cutoff:
                self._records.pop(key, None)
        while len(self._records) > MAX_RECORDS:
            oldest = min(self._records.values(), key=lambda row: float(row.get("created_at") or 0))
            if oldest.get("status") == "awaiting_user":
                break
            self._records.pop(str(oldest.get("id")), None)

    def _pending_count(self, bot_id: str) -> int:
        return sum(
            1 for row in self._records.values()
            if row.get("bot_id") == bot_id and row.get("status") == "awaiting_user"
        )

    def _require(self, request_id: Any, *, bot_id: str = "") -> Dict[str, Any]:
        wanted = _clean(request_id, 64)
        record = self._records.get(wanted)
        if record is None:
            raise PolicyError("not_found", wanted)
        if bot_id and str(record.get("bot_id")) != str(bot_id):
            raise PolicyError("forbidden", "请求不属于该 Bot")
        now = float(self.clock())
        self._expire(record, now)
        return record

    # ------------------------------------------------------------- public API
    def sweep(self) -> int:
        now = float(self.clock())
        expired = 0
        for record in self._records.values():
            before = record.get("status")
            self._expire(record, now)
            if before != record.get("status"):
                expired += 1
        self._prune(now)
        return expired

    def status(self) -> Dict[str, int]:
        counts = {status: 0 for status in ("awaiting_user", "approved", "denied", "consumed", "expired")}
        for record in self._records.values():
            status = str(record.get("status") or "")
            if status in counts:
                counts[status] += 1
        counts["total"] = len(self._records)
        return counts

    def get(self, request_id: Any) -> Optional[Dict[str, Any]]:
        record = self._records.get(_clean(request_id, 64))
        if record is None:
            return None
        self._expire(record, float(self.clock()))
        return _public(record)

    def pending(self, bot_id: str = "") -> List[Dict[str, Any]]:
        now = float(self.clock())
        out: List[Dict[str, Any]] = []
        for record in self._records.values():
            self._expire(record, now)
            if record.get("status") != "awaiting_user":
                continue
            if bot_id and record.get("bot_id") != bot_id:
                continue
            out.append(_public(record))
        return sorted(out, key=lambda row: float(row.get("created_at") or 0))

    def request(
        self,
        bot_id: str,
        profile: Optional[Mapping[str, Any]],
        kind: str,
        value: Any,
        *,
        operation: str = "",
        source: str = "",
        task_id: str = "",
        base_dir: Any = "",
        implicit_paths: Sequence[str] = (),
    ) -> Dict[str, Any]:
        """白名单内直接放行；越界则登记一条待主人签名的请求。"""
        bot_id = _clean(bot_id, 64)
        if not bot_id:
            raise PolicyError("bad_bot", "缺少 Bot id")
        decision = check_resource(
            profile, kind, value, operation=operation, base_dir=base_dir, implicit_paths=implicit_paths
        )
        if decision.allowed:
            self._audit("resource_allowed", record={
                "bot_id": bot_id, "kind": decision.kind, "operation": decision.operation,
                "value": decision.value, "source": source,
            }, detail=decision.matched or "allowlisted")
            return {"allowed": True, "status": "allowed", "request_id": "", "decision": decision.as_dict()}
        if decision.reason in ("unknown_kind", "bad_operation", "bad_path", "bad_command", "bad_domain"):
            self._audit("resource_denied", level="warn", record={
                "bot_id": bot_id, "kind": decision.kind, "operation": decision.operation,
                "value": decision.raw or decision.value, "source": source,
            }, detail=decision.reason)
            return {"allowed": False, "status": "denied", "request_id": "",
                    "reason": decision.reason, "decision": decision.as_dict()}
        now = float(self.clock())
        self.sweep()
        if self._pending_count(bot_id) >= self.max_pending_per_bot:
            raise PolicyError("too_many_pending", f"{bot_id} 待审批请求已达上限")
        request_id = "rq_" + secrets.token_hex(6)
        while request_id in self._records:
            request_id = "rq_" + secrets.token_hex(6)
        record = {
            "id": request_id,
            "bot_id": bot_id,
            "task_id": _clean(task_id, 64),
            "kind": decision.kind,
            "operation": decision.operation,
            "value": decision.value,
            "raw": decision.raw or decision.value,
            "allowlist": list(decision.allowlist),
            "source": _clean(source, 80),
            "status": "awaiting_user",
            "reason": decision.reason,
            "created_at": now,
            "expires_at": now + self.ttl_seconds,
            "ttl_seconds": self.ttl_seconds,
            "signer": "",
            "method": "",
            "resolved_at": 0.0,
            "consumed_at": 0.0,
        }
        self._records[request_id] = record
        self._audit("resource_request", level="warn", record=record, detail=decision.reason)
        return {"allowed": False, "status": "awaiting_user", "request_id": request_id,
                "request": _public(record), "decision": decision.as_dict()}

    def find_approved(
        self,
        bot_id: str,
        kind: str,
        value: Any,
        *,
        operation: str = "",
        base_dir: Any = "",
    ) -> Optional[Dict[str, Any]]:
        # 用与 request 相同的规范化规则；策略白名单不参与这次查找。
        if kind == "file":
            try:
                canonical = canonical_path(value, base_dir=base_dir)
            except PolicyError:
                return None
        elif kind == "command":
            try:
                canonical = " ".join(canonical_command(value))
            except PolicyError:
                return None
        elif kind == "domain":
            try:
                canonical = canonical_domain(value)
            except PolicyError:
                return None
        else:
            return None
        wanted_op = _clean(operation, 16).lower() or default_operation(kind)
        now = float(self.clock())
        for record in self._records.values():
            self._expire(record, now)
            if record.get("bot_id") != bot_id or record.get("status") != "approved":
                continue
            if record.get("kind") != kind or record.get("operation") != wanted_op:
                continue
            stored = str(record.get("value") or "")
            if kind == "command":
                try:
                    same = " ".join(canonical_command(stored)) == canonical
                except PolicyError:
                    same = False
            else:
                same = stored == canonical
            if same:
                return _public(record)
        return None

    def consume(self, request_id: Any, *, bot_id: str = "") -> Dict[str, Any]:
        """消费一次批准；第二次调用必然失败。"""
        record = self._require(request_id, bot_id=bot_id)
        if record.get("status") == "expired":
            raise PolicyError("expired", str(record.get("id")))
        if record.get("status") != "approved":
            raise PolicyError("not_approved", f"状态 {record.get('status')}")
        record["status"] = "consumed"
        record["consumed_at"] = float(self.clock())
        self._audit("resource_consumed", record=record, detail=str(record.get("method") or ""))
        return _public(record)

    def verify_and_resolve(
        self,
        request_id: Any,
        receipt_text: Any,
        *,
        bot_id: str = "",
        secret: str | bytes | None = None,
    ) -> Dict[str, Any]:
        """验签并落定一条待审批请求；同一份回执不能放行第二次。"""
        record = self._require(request_id, bot_id=bot_id)
        if record.get("status") == "expired":
            raise PolicyError("expired", str(record.get("id")))
        if record.get("status") != "awaiting_user":
            raise PolicyError("not_pending", f"状态 {record.get('status')}")
        text = receipt_text.strip() if isinstance(receipt_text, str) else ""
        if is_resource_receipt_text(text):
            parsed = parse_resource_receipt(text)
            if parsed is None:
                raise PolicyError("bad_receipt", "HMAC 回执形状不合法")
            if parsed["request"] != record.get("id"):
                raise PolicyError("bad_receipt", "回执请求号不匹配")
            if not verify_resource_hmac(parsed, secret):
                self._audit("resource_bad_signature", level="warn", record=record, detail="hmac")
                raise PolicyError("bad_signature", "HMAC 验签失败")
            signer = "hmac-sha256"
            method = "hmac"
            decision = parsed["decision"]
            at = parsed["at"]
        elif text.startswith(AGENT_RECEIPT_MARKER):
            parsed = parse_agent_receipt(text)
            if parsed is None:
                raise PolicyError("bad_receipt", "Ed25519 回执形状不合法")
            if parsed["task"] != record.get("id"):
                raise PolicyError("bad_receipt", "回执请求号不匹配")
            if not verify_agent_receipt(parsed):
                self._audit("resource_bad_signature", level="warn", record=record,
                            detail=f"ed25519:{parsed['key'][:12]}")
                raise PolicyError("bad_signature", "Ed25519 验签失败")
            if parsed["decision"] not in RESOURCE_RECEIPT_DECISIONS:
                raise PolicyError("bad_decision", f"{parsed['decision']} 不是资源审批决定")
            signer = parsed["key"]
            method = "ed25519"
            decision = parsed["decision"]
            at = parsed["at"]
        else:
            raise PolicyError("bad_receipt", "资源审批只接受签名回执")
        pinned = str(record.get("signer") or "")
        if pinned and pinned != signer:
            raise PolicyError("signer_mismatch", "回执公钥与首次绑定不一致")
        now = float(self.clock())
        record["signer"] = signer
        record["method"] = method
        record["resolved_at"] = now
        record["receipt_at"] = at[:40]
        record["status"] = "approved" if decision == "approve" else "denied"
        self._audit(
            "resource_approved" if decision == "approve" else "resource_denied",
            level="info" if decision == "approve" else "warn",
            record=record,
            detail=f"{method}:{signer[:12]}",
        )
        return _public(record)


__all__ = (
    "COMMAND_OPERATIONS",
    "DEFAULT_TTL_SECONDS",
    "DOMAIN_OPERATIONS",
    "FILE_OPERATIONS",
    "PolicyDecision",
    "PolicyError",
    "RESOURCE_KINDS",
    "RESOURCE_RECEIPT_MARKER",
    "RESOURCE_RECEIPT_SCHEMA",
    "ResourceGate",
    "allowlist_for",
    "build_hmac_receipt",
    "canonical_command",
    "canonical_domain",
    "canonical_path",
    "canonical_resource_receipt_body",
    "check_resource",
    "command_allowed",
    "default_operation",
    "domain_allowed",
    "is_resource_receipt_text",
    "parse_resource_receipt",
    "path_allowed",
    "resource_receipt_key",
    "resource_scope",
    "verify_resource_hmac",
)
