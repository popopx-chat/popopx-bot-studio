"""Agent 配置版本快照与一键回滚。

快照只回答一个问题：**这台 Bot 的行为配置在某一刻是什么**。因此它收录 System
Prompt、回复/路由规则、工具画像（``ExecutionProfile``）、模型主备绑定与工作流，
并把内容哈希成 SHA-256。快照不收回滚历史、不收回话记录，也绝不收 Bot 令牌、
Webhook Secret 或任何插件配置里的 API Key —— 秘密键在落库前统一替换成 ``****``。

回滚按「快照有就恢复、快照掩掉的秘密保留现值」的规则合并插件配置：把 ``****`` 写回
真实配置等于把密钥清空，这比拒绝回滚更糟。多出来的工作流只停用不删除，避免为了
「精确复原」而抹掉运行历史。
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List, Mapping, Optional, Sequence

from fastapi import Depends, HTTPException, Request

from . import admin_audit
from .database import Database, LedgerError
from .field_crypto import is_secret_key, redact_tree
from .orchestrator import normalize_profile

SNAPSHOT_SCHEMA = "popopx.agent.version.v1"
MASK = "****"
PROMPT_PLUGINS = ("personal_agent", "llm_bridge")
BOT_SNAPSHOT_FIELDS = (
    "display_name",
    "default_locale",
    "welcome_text",
    "smp_servers",
    "webhook_url",
    "auto_accept",
    "accept_incognito",
    "business_address",
    "contact_address",
    "permanent_link",
)


class VersionError(RuntimeError):
    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = str(code)
        self.message = str(message or code)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def snapshot_digest(snapshot: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical(snapshot).encode("utf-8")).hexdigest()


def _merge_secrets(snapshot_value: Any, current_value: Any) -> Any:
    """``****`` 表示「快照里没有真实值」，恢复时必须沿用当前值。"""
    if snapshot_value == MASK:
        return current_value
    if isinstance(snapshot_value, Mapping):
        current = current_value if isinstance(current_value, Mapping) else {}
        restored: Dict[str, Any] = {}
        for key, value in snapshot_value.items():
            restored[str(key)] = _merge_secrets(value, current.get(key))
        for key, value in current.items():
            if str(key) not in restored and is_secret_key(key):
                restored[str(key)] = value
        return restored
    if isinstance(snapshot_value, list):
        return list(snapshot_value)
    return snapshot_value


class AgentVersioner:
    """快照器本身无状态；所有数据都在 ``agent_versions`` 表里。"""

    def __init__(self, db: Database, *, providers: Any = None) -> None:
        self.db = db
        self.providers = providers

    # -------------------------------------------------------------- collect
    def collect(self, bot_id: str) -> Dict[str, Any]:
        bot = self.db.get_bot(bot_id)
        if bot is None:
            raise VersionError("not_found", f"Bot {bot_id} 不存在")
        plugin_rows = self.db.list_plugin_configs(bot_id)
        prompt: Dict[str, str] = {}
        for row in plugin_rows:
            plugin_id = str(row.get("plugin_id") or "")
            if plugin_id in PROMPT_PLUGINS:
                config = row.get("config") if isinstance(row.get("config"), Mapping) else {}
                prompt[plugin_id] = str(config.get("system_prompt") or "")
        _enabled, effective = self.db.effective_plugin_config("personal_agent", bot_id)
        execution = effective.get("execution") if isinstance(effective.get("execution"), Mapping) else {}
        snapshot = {
            "schema": SNAPSHOT_SCHEMA,
            "bot": {field: bot.get(field) for field in ("id", "name", "port") + BOT_SNAPSHOT_FIELDS},
            "system_prompt": prompt,
            "plugin_configs": [
                {
                    "plugin_id": str(row.get("plugin_id") or ""),
                    "enabled": bool(row.get("enabled")),
                    "config": redact_tree(row.get("config") or {}),
                }
                for row in plugin_rows
                if str(row.get("plugin_id") or "")
            ],
            "reply_rules": [
                {
                    "name": str(rule.get("name") or ""),
                    "trigger_type": str(rule.get("trigger_type") or ""),
                    "pattern": str(rule.get("pattern") or ""),
                    "reply_text": str(rule.get("reply_text") or ""),
                    "cooldown_seconds": int(rule.get("cooldown_seconds") or 0),
                    "enabled": bool(rule.get("enabled")),
                    "priority": int(rule.get("priority") or 100),
                }
                for rule in self.db.list_reply_rules(bot_id)
            ],
            "routing_rules": [
                {
                    "name": str(rule.get("name") or ""),
                    "source_type": str(rule.get("source_type") or "any"),
                    "source_ref": str(rule.get("source_ref") or ""),
                    "keyword_mode": str(rule.get("keyword_mode") or "any"),
                    "keywords": list(rule.get("keywords") or []),
                    "target_type": str(rule.get("target_type") or "group"),
                    "target_ref": str(rule.get("target_ref") or ""),
                    "template": str(rule.get("template") or ""),
                    "quote_reply": bool(rule.get("quote_reply")),
                    "cooldown_seconds": int(rule.get("cooldown_seconds") or 0),
                    "enabled": bool(rule.get("enabled")),
                }
                for rule in self.db.list_routing_rules(bot_id)
            ],
            "execution_profile": normalize_profile(execution),
            "model_binding": {
                "primary_id": str(self.db.get_model_binding(bot_id).get("primary_id") or ""),
                "fallback_id": str(self.db.get_model_binding(bot_id).get("fallback_id") or ""),
            },
            "workflows": [
                {
                    "workflow_id": str(row.get("workflow_id") or ""),
                    "name": str(row.get("name") or ""),
                    "description": str(row.get("description") or ""),
                    "schema_version": str(row.get("schema_version") or "popopx.workflow.v1"),
                    "graph": row.get("graph") or {},
                    "profile": row.get("profile") or {},
                    "enabled": bool(row.get("enabled")),
                }
                for row in self.db.list_workflows(bot_id, limit=200)
            ],
        }
        return snapshot

    def snapshot(self, bot_id: str, *, note: str = "") -> Dict[str, Any]:
        snapshot = self.collect(bot_id)
        return self.db.add_agent_version(
            bot_id, snapshot_digest(snapshot), snapshot, note=note
        )

    def snapshot_safely(self, bot_id: str, *, note: str = "") -> Optional[Dict[str, Any]]:
        """管理路由的旁路：快照失败绝不回滚已提交的配置变更。"""
        try:
            return self.snapshot(bot_id, note=note)
        except Exception:  # noqa: BLE001 - 版本账本掉线不改变业务结果
            return None

    # --------------------------------------------------------------- read
    def list(self, bot_id: str, *, limit: int = 100) -> List[Dict[str, Any]]:
        if self.db.get_bot(bot_id) is None:
            raise VersionError("not_found", f"Bot {bot_id} 不存在")
        return self.db.list_agent_versions(bot_id, limit=limit)

    # ------------------------------------------------------------- rollback
    def rollback(self, bot_id: str, version: int, *, note: str = "") -> Dict[str, Any]:
        record = self.db.get_agent_version(bot_id, int(version))
        if record is None:
            raise VersionError("not_found", f"Bot {bot_id} 没有版本 {version}")
        snapshot = record.get("snapshot") if isinstance(record.get("snapshot"), Mapping) else {}
        if snapshot.get("schema") != SNAPSHOT_SCHEMA:
            raise VersionError("bad_snapshot", "版本快照 schema 不受支持")
        restored: Dict[str, Any] = {}
        skipped: List[str] = []
        bot_fields = snapshot.get("bot") if isinstance(snapshot.get("bot"), Mapping) else {}
        updates = {
            field: bot_fields[field]
            for field in BOT_SNAPSHOT_FIELDS
            if field in bot_fields and bot_fields[field] is not None
        }
        if updates:
            self.db.update_bot(bot_id, **updates)
            restored["bot_fields"] = sorted(updates)

        rules = snapshot.get("reply_rules") if isinstance(snapshot.get("reply_rules"), list) else []
        for row in self.db.list_reply_rules(bot_id):
            self.db.delete_reply_rule(int(row["id"]))
        for rule in rules:
            try:
                self.db.upsert_reply_rule(
                    bot_id,
                    name=str(rule.get("name") or ""),
                    trigger_type=str(rule.get("trigger_type") or "default"),
                    pattern=str(rule.get("pattern") or ""),
                    reply_text=str(rule.get("reply_text") or ""),
                    cooldown_seconds=int(rule.get("cooldown_seconds") or 0),
                    enabled=bool(rule.get("enabled", True)),
                    priority=int(rule.get("priority") or 100),
                )
            except LedgerError:
                skipped.append("reply_rule")
        restored["reply_rules"] = len(self.db.list_reply_rules(bot_id))

        routes = snapshot.get("routing_rules") if isinstance(snapshot.get("routing_rules"), list) else []
        for row in self.db.list_routing_rules(bot_id):
            self.db.delete_routing_rule(int(row["id"]))
        for rule in routes:
            try:
                self.db.upsert_routing_rule(
                    bot_id,
                    name=str(rule.get("name") or ""),
                    source_type=str(rule.get("source_type") or "any"),
                    source_ref=str(rule.get("source_ref") or ""),
                    keyword_mode=str(rule.get("keyword_mode") or "any"),
                    keywords=list(rule.get("keywords") or []),
                    target_type=str(rule.get("target_type") or "group"),
                    target_ref=str(rule.get("target_ref") or ""),
                    template=str(rule.get("template") or ""),
                    quote_reply=bool(rule.get("quote_reply")),
                    cooldown_seconds=int(rule.get("cooldown_seconds") or 0),
                    enabled=bool(rule.get("enabled", True)),
                )
            except LedgerError:
                skipped.append("routing_rule")
        restored["routing_rules"] = len(self.db.list_routing_rules(bot_id))

        plugin_configs = snapshot.get("plugin_configs") if isinstance(snapshot.get("plugin_configs"), list) else []
        for item in plugin_configs:
            plugin_id = str(item.get("plugin_id") or "")
            if not plugin_id:
                continue
            current = self.db.get_plugin_config(plugin_id, bot_id=bot_id)
            current_config = dict((current or {}).get("config") or {})
            merged = _merge_secrets(item.get("config") or {}, current_config)
            if not isinstance(merged, dict):
                skipped.append(f"plugin:{plugin_id}")
                continue
            self.db.set_plugin_config(
                plugin_id,
                merged,
                bot_id=bot_id,
                enabled=bool(item.get("enabled")),
            )
        restored["plugin_configs"] = len(plugin_configs)
        restored["execution_profile"] = bool(snapshot.get("execution_profile"))

        binding = snapshot.get("model_binding") if isinstance(snapshot.get("model_binding"), Mapping) else {}
        primary_id = str(binding.get("primary_id") or "")
        fallback_id = str(binding.get("fallback_id") or "")
        missing = [
            identifier
            for identifier in (primary_id, fallback_id)
            if identifier and self.db.get_provider(identifier) is None
        ]
        if missing:
            skipped.append("model_binding")
        else:
            try:
                self.db.set_model_binding(
                    bot_id, primary_id=primary_id, fallback_id=fallback_id
                )
                restored["model_binding"] = {"primary_id": primary_id, "fallback_id": fallback_id}
            except LedgerError:
                skipped.append("model_binding")

        workflows = snapshot.get("workflows") if isinstance(snapshot.get("workflows"), list) else []
        wanted_ids = {str(item.get("workflow_id") or "") for item in workflows}
        recreated = updated = 0
        for item in workflows:
            workflow_id = str(item.get("workflow_id") or "")
            if not workflow_id:
                continue
            existing = self.db.get_workflow(workflow_id)
            fields = {
                "name": str(item.get("name") or "")[:120] or workflow_id,
                "description": str(item.get("description") or "")[:2000],
                "graph": item.get("graph") or {},
                "profile": item.get("profile") or {},
                "enabled": bool(item.get("enabled", True)),
            }
            try:
                if existing is None or str(existing.get("bot_id") or "") != str(bot_id):
                    self.db.create_workflow(
                        bot_id,
                        fields["name"],
                        workflow_id=workflow_id,
                        description=fields["description"],
                        schema_version=str(item.get("schema_version") or "popopx.workflow.v1"),
                        graph=fields["graph"],
                        profile=fields["profile"],
                        enabled=fields["enabled"],
                    )
                    recreated += 1
                else:
                    self.db.update_workflow(workflow_id, **fields)
                    updated += 1
            except LedgerError:
                skipped.append(f"workflow:{workflow_id}")
        disabled = 0
        for row in self.db.list_workflows(bot_id, limit=500):
            identifier = str(row.get("workflow_id") or "")
            if identifier and identifier not in wanted_ids and row.get("enabled"):
                self.db.update_workflow(identifier, enabled=False)
                disabled += 1
        restored["workflows"] = {
            "updated": updated,
            "recreated": recreated,
            "disabled": disabled,
            "skipped": [item for item in skipped if item.startswith("workflow:")],
        }

        new_version = self.snapshot_safely(
            bot_id, note=f"rollback->v{version}" + (f" {note}".rstrip() if note else "")
        )
        try:
            admin_audit.record(
                self.db,
                "agent.version.rollback",
                bot_id=bot_id,
                target=f"v{int(version)}",
                fields=(
                    "bot_fields",
                    "reply_rules",
                    "routing_rules",
                    "plugin_configs",
                    "execution_profile",
                    "model_binding",
                    "workflows",
                ),
                detail=f"v{int(version)}",
            )
        except Exception:  # noqa: BLE001 - 审计是旁路
            pass
        return {
            "bot_id": bot_id,
            "restored_from": int(version),
            "new_version": int(new_version["version"]) if new_version else 0,
            "digest": str(record.get("digest") or ""),
            "restored": restored,
            "skipped": skipped,
            "at": time.time(),
        }


def add_version_routes(app: Any) -> None:
    from .main import body_of, fail, ok, require_admin, stack_of  # noqa: PLC0415

    def versioner(request: Request) -> AgentVersioner:
        found = getattr(stack_of(request), "versions", None)
        if found is None:
            raise HTTPException(
                status_code=503,
                detail={"ok": False, "error_code": 503, "description": "版本账本未装配"},
            )
        return found

    def bot_or_404(request: Request, bot_id: str) -> Dict[str, Any]:
        bot = stack_of(request).db.get_bot(bot_id)
        if bot is None:
            raise HTTPException(
                status_code=404,
                detail={"ok": False, "error_code": 404, "description": "Bot 不存在"},
            )
        return bot

    @app.get("/api/admin/bots/{bot_id}/versions")
    async def versions_list(request: Request, bot_id: str, _=Depends(require_admin)) -> Any:
        bot_or_404(request, bot_id)
        try:
            records = versioner(request).list(bot_id)
        except VersionError as exc:
            return fail(404, exc.message, error=exc.code)
        return ok({
            "bot_id": bot_id,
            "versions": records,
            "total": len(records),
            "latest": records[0]["version"] if records else 0,
        })

    @app.post("/api/admin/bots/{bot_id}/versions")
    async def versions_create(request: Request, bot_id: str, _=Depends(require_admin)) -> Any:
        bot_or_404(request, bot_id)
        body = await body_of(request)
        note = str(body.get("note") or "manual")
        record = versioner(request).snapshot(bot_id, note=note)
        return ok({"version": record})

    @app.post("/api/admin/bots/{bot_id}/versions/{version}/rollback")
    async def versions_rollback(
        request: Request, bot_id: str, version: int, _=Depends(require_admin)
    ) -> Any:
        bot_or_404(request, bot_id)
        body = await body_of(request)
        try:
            result = versioner(request).rollback(
                bot_id, version, note=str(body.get("note") or "")
            )
        except VersionError as exc:
            return fail(404 if exc.code == "not_found" else 400, exc.message, error=exc.code)
        except LedgerError as exc:
            return fail(400, str(exc), error="ledger")
        return ok(result)


__all__ = (
    "AgentVersioner",
    "BOT_SNAPSHOT_FIELDS",
    "SNAPSHOT_SCHEMA",
    "VersionError",
    "add_version_routes",
    "snapshot_digest",
)
