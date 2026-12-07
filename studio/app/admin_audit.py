"""管理操作审计胶水：字段名差异、画像差异与只读导出。

审计账本只回答"谁在什么时候动了哪类东西、动了哪些字段"：动作是
:data:`app.database.ADMIN_AUDIT_ACTIONS` 里的稳定值，``fields`` 只存**字段名**，
``detail`` 只放原因码或目标 id。这里所有函数都不接受、也不生成字段值 —— 密钥与聊天
正文没有入口进入 ``admin_audit_logs``。

写审计永远不能反噬管理操作：:func:`record` 吞掉写入异常，只记一条进程日志。
"""

from __future__ import annotations

import contextvars
import csv
import hashlib
import io
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Mapping, Optional

from .database import ADMIN_AUDIT_ACTIONS, ADMIN_AUDIT_FIELD_RE
from .orchestrator import normalize_profile

AUDIT_CSV_COLUMNS = ("id", "ts", "iso", "action", "bot_id", "target", "fields", "detail", "actor")

#: 当前请求的管理令牌指纹；由 ``require_admin`` 在鉴权成功后设置。
_current_actor: contextvars.ContextVar[str] = contextvars.ContextVar("studio_admin_actor", default="")


def actor_for_token(token: str) -> str:
    """返回令牌的不可逆指纹；空令牌返回空串，明文永不出现在审计里。"""
    text = str(token or "")
    if not text:
        return ""
    return "admin-sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def set_current_actor(actor: str) -> None:
    _current_actor.set(str(actor or "")[:64])


def current_actor() -> str:
    return _current_actor.get()
#: 画像差异只展开到这一层：再深就是具体值，审计不需要。
PROFILE_SECTIONS = ("compute", "privacy", "permissions")
#: 旧字段别名：与 ``allowed_paths`` / ``allowed_domains`` 是同一份数据，不重复记录。
PROFILE_ALIASES = ("files", "network")


def record(
    db: Any,
    action: str,
    *,
    bot_id: str = "",
    target: str = "",
    fields: Iterable[Any] = (),
    detail: str = "",
    actor: Optional[str] = None,
) -> int:
    """写一条审计；失败不影响调用方的管理操作。

    操作者缺省取当前请求的管理令牌指纹；后台任务等无请求上下文时为空。
    """
    try:
        return int(db.record_admin_action(
            action, bot_id=bot_id, target=target, fields=fields, detail=detail,
            actor=current_actor() if actor is None else actor,
        ))
    except Exception:  # noqa: BLE001 - 审计掉线时管理操作仍要完成
        return 0


def valid_action(value: str) -> bool:
    return str(value or "") in ADMIN_AUDIT_ACTIONS


def field_names(mapping: Mapping[str, Any]) -> List[str]:
    """只取顶层键名；用于创建类操作，天然不会带出任何值。"""
    out: List[str] = []
    for key in mapping:
        name = str(key or "")
        if name and ADMIN_AUDIT_FIELD_RE.match(name):
            out.append(name)
    return out


def changed_fields(
    before: Optional[Mapping[str, Any]],
    after: Optional[Mapping[str, Any]],
    *,
    prefix: str = "",
    depth: int = 0,
) -> List[str]:
    """递归比较两份映射，返回发生变化的字段路径。

    只返回**名字**，不返回任何一侧的值。最多展开 ``depth < 2`` 层，避免把
    工作流 graph 的每个节点键都变成审计噪音。
    """
    left = before if isinstance(before, Mapping) else {}
    right = after if isinstance(after, Mapping) else {}
    out: List[str] = []
    for key in sorted(set(left) | set(right)):
        name = f"{prefix}.{key}" if prefix else str(key)
        if key not in left or key not in right:
            out.append(name)
            continue
        old, new = left[key], right[key]
        if isinstance(old, Mapping) and isinstance(new, Mapping) and depth < 2:
            out.extend(changed_fields(old, new, prefix=name, depth=depth + 1))
        elif old != new:
            out.append(name)
    return out


def profile_changes(before: Any, after: Any) -> List[str]:
    """展开 ``execution`` 的差异：键名统一成 ``execution.<section>.<key>``。

    资源白名单（``allowed_paths`` / ``allowed_commands`` / ``allowed_domains``）与
    逐工具能力（``allowed_capabilities`` / ``denied_capabilities``）都在这里显形。
    """
    left = normalize_profile(before if isinstance(before, Mapping) else None)
    right = normalize_profile(after if isinstance(after, Mapping) else None)
    out: List[str] = []
    for section in PROFILE_SECTIONS:
        old_section = left.get(section) or {}
        new_section = right.get(section) or {}
        for key in sorted(set(old_section) | set(new_section)):
            if key in PROFILE_ALIASES:
                continue  # 旧别名与 allowed_* 是同一份列表，只记一次
            if old_section.get(key) != new_section.get(key):
                out.append(f"execution.{section}.{key}")
    return out


def config_changes(
    before: Optional[Mapping[str, Any]],
    after: Optional[Mapping[str, Any]],
) -> Dict[str, List[str]]:
    """把插件配置差异拆成 ``plugin`` 与 ``profile`` 两组字段名。"""
    changes = changed_fields(before, after)
    profile = profile_changes(
        (before or {}).get("execution") if isinstance(before, Mapping) else None,
        (after or {}).get("execution") if isinstance(after, Mapping) else None,
    ) if "execution" in changes else []
    plugin = [name for name in changes if not name.startswith("execution.") and name != "execution"]
    return {"plugin": plugin, "profile": profile}


def _iso(ts: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).isoformat()
    except (TypeError, ValueError, OSError):
        return ""


def export_csv(rows: Iterable[Mapping[str, Any]]) -> str:
    """只读导出。CSV 列与账本同构；``fields`` 用分号连接，绝不包含字段值。"""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(AUDIT_CSV_COLUMNS)
    for row in rows:
        fields = row.get("fields") or []
        writer.writerow([
            row.get("id", ""),
            row.get("ts", ""),
            _iso(row.get("ts")),
            row.get("action", ""),
            row.get("bot_id", ""),
            row.get("target", ""),
            ";".join(str(item) for item in fields),
            row.get("detail", ""),
            row.get("actor", ""),
        ])
    return buffer.getvalue()
