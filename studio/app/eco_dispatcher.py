"""EcoDispatcher：把两条 PAP v1 通道收拢为一个可审计的门面。

- Service Suite hub：注册、派发、轮询、回执（``pap_suite``）。
- Mac Node worker：任务派发与回调落盘（``pap_node``）。
两条协议互不兼容，这里不做桥接：调用方显式选择通道。

所有审计只写能力名、task_id 与结果码；payload、token、正文一概不落账。
"""

from __future__ import annotations

import json
import os
import re
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from . import admin_audit
from .pap_node import (
    PapNodeClient,
    PapNodeError,
    validate_callback,
)
from .pap_suite import (
    INBOUND_CAPABILITY,
    PapSuiteClient,
    PapSuiteError,
    normalize_callback_payload,
)

NODE_CALLBACK_PATH = "/api/pap/v1/node/callback"
SUITE_STATUS_RESULT = "bot-studio.status.read"
_TASK_FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class EcoError(RuntimeError):
    def __init__(self, code: str, detail: str = "", status_code: int = 400) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


def _safe_id(task_id: str) -> str:
    value = str(task_id or "")
    if not _TASK_FILE_RE.match(value) or value in {".", ".."}:
        raise EcoError("task_id_invalid", "task_id 形状不合法")
    return value


class EcoDispatcher:
    """门面本身不建 socket；两个客户端可注入，便于离线自检。"""

    def __init__(
        self,
        settings: Any,
        db: Any,
        *,
        suite: Optional[PapSuiteClient] = None,
        node: Optional[PapNodeClient] = None,
        clock: Optional[Any] = None,
        nonce_guard: Optional[Any] = None,
    ) -> None:
        self.settings = settings
        self.db = db
        self._suite = suite
        self._node = node
        self._clock = clock or (lambda: int(time.time() * 1000))
        self.nonce_guard = nonce_guard
        self._suite_nonce_seen: "OrderedDict[tuple, int]" = OrderedDict()
        self.root = Path(settings.data_dir) / "pap"
        self.pending_dir = self.root / "pending"
        self.results_dir = self.root / "results"

    # ----------------------------------------------------------- plumbing
    def _ensure_dir(self, path: Path) -> Path:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        return path

    def _suite_client(self) -> PapSuiteClient:
        if self._suite is None:
            self._suite = PapSuiteClient.from_settings(self.settings)
        return self._suite

    def _node_client(self) -> PapNodeClient:
        if self._node is None:
            self._node = PapNodeClient.from_settings(self.settings)
        return self._node

    # 供任务生命周期适配器复用同一份延迟构造的客户端（装配期仍不建 socket）。
    def suite_client(self) -> PapSuiteClient:
        return self._suite_client()

    def node_client(self) -> PapNodeClient:
        return self._node_client()

    def _write_json(self, path: Path, payload: Mapping[str, Any]) -> None:
        self._ensure_dir(path.parent)
        tmp = path.with_suffix(path.suffix + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, json.dumps(dict(payload), sort_keys=True, ensure_ascii=False).encode("utf-8"))
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, path)

    def _read_json(self, path: Path) -> Optional[Dict[str, Any]]:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def _audit(self, action: str, *, target: str = "", detail: str = "", fields: Any = ()) -> None:
        admin_audit.record(self.db, action, target=str(target)[:128], fields=fields, detail=str(detail)[:128])

    def _log(self, stage: str, event: str, *, task_id: str = "", detail: str = "", data: Optional[Dict[str, Any]] = None) -> None:
        try:
            self.db.log_negotiation(stage, event, correlation_id=str(task_id)[:128], detail=str(detail)[:128], data=data or {})
        except Exception:  # noqa: BLE001 - 审计掉线不阻断调用
            pass

    # ------------------------------------------------------------ status
    def status(self) -> Dict[str, Any]:
        suite = self._suite
        node = self._node
        return {
            "ok": True,
            "enabled": bool(getattr(self.settings, "eco_enabled", False)),
            "agent_id": str(getattr(self.settings, "eco_agent_id", "")),
            "suite": {
                "configured": bool(suite and suite.configured()),
                "host": _host_of(getattr(self.settings, "eco_suite_url", "")),
                "callback_base": bool(getattr(self.settings, "eco_callback_base_url", "")),
                "trusted_sources": sorted((getattr(self.settings, "eco_trusted_sources", {}) or {}).keys()),
            },
            "node": {
                "configured": bool(getattr(self.settings, "eco_node_url", "")),
                "host": _host_of(getattr(self.settings, "eco_node_url", "")),
                "id": str(getattr(self.settings, "eco_node_id", "")),
                "pinned_key": bool(getattr(self.settings, "eco_node_pubkey", "")),
                "mdns": bool(getattr(self.settings, "eco_node_mdns", False)),
                "allow_private": bool(getattr(self.settings, "eco_node_allow_private", False)),
            },
            "results": len(self._result_files(limit=1000)),
        }

    # -------------------------------------------------------- suite channel
    async def register_suite(self) -> Dict[str, Any]:
        client = self._suite_client()
        try:
            result = await client.register()
        except PapSuiteError as exc:
            self._log("a2a", "pap_register_failed", detail=exc.code)
            raise EcoError(exc.code, exc.detail, exc.status_code) from None
        self._audit("pap.register", target=client.agent_id, detail=client.product)
        self._log("a2a", "pap_registered", detail=client.agent_id)
        return {"ok": True, "agent": result.get("agent", {}), "heartbeat_at_ms": result.get("heartbeat_at_ms")}

    async def dispatch_suite(
        self,
        capability: str,
        payload: Mapping[str, Any],
        *,
        ttl_ms: int = 60_000,
    ) -> Dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise EcoError("payload_not_object", "payload 必须是对象")
        client = self._suite_client()
        try:
            result = await client.dispatch(capability, payload, ttl_ms=ttl_ms)
        except PapSuiteError as exc:
            self._log("a2a", "pap_dispatch_failed", detail=exc.code)
            raise EcoError(exc.code, exc.detail, exc.status_code) from None
        task = result.get("task") if isinstance(result.get("task"), Mapping) else {}
        task_id = str(task.get("task_id") or "")
        self._audit("pap.dispatch", target=capability, detail=task_id, fields=admin_audit.field_names(payload))
        self._log("a2a", "pap_dispatched", task_id=task_id, detail=capability)
        return {"ok": True, "idempotent": bool(result.get("idempotent")), "task": dict(task)}

    async def suite_task(self, task_id: str) -> Dict[str, Any]:
        client = self._suite_client()
        try:
            result = await client.task(_safe_id(task_id))
        except PapSuiteError as exc:
            raise EcoError(exc.code, exc.detail, exc.status_code) from None
        return {"ok": True, "idempotent": bool(result.get("idempotent")), "task": result.get("task", {})}

    def _guard_nonce(self, source: str, nonce: str, expires_ms: int) -> None:
        if self.nonce_guard is not None:
            try:
                self.nonce_guard(source, nonce, int(expires_ms) / 1000.0 + 300.0)
            except Exception as exc:  # noqa: BLE001 - 持久防重放拒绝即拒绝
                code = str(getattr(exc, "code", "") or "replayed_nonce")
                detail = str(getattr(exc, "detail", "") or "nonce 已消费")
                raise EcoError(code, detail, status_code=409) from None
            return
        now = self._clock()
        while self._suite_nonce_seen:
            first_key, first_expiry = next(iter(self._suite_nonce_seen.items()))
            if first_expiry > now:
                break
            self._suite_nonce_seen.popitem(last=False)
        key = (source, nonce)
        if key in self._suite_nonce_seen:
            raise EcoError("replayed_nonce", "该（来源, nonce）已消费", status_code=409)
        self._suite_nonce_seen[key] = max(int(expires_ms), now + 1000)
        while len(self._suite_nonce_seen) > 512:
            self._suite_nonce_seen.popitem(last=False)

    async def handle_suite_task(self, raw: Any) -> Dict[str, Any]:
        """hub 投来的入站任务：验签 → 防重放 → 执行 → 签名回执。"""
        client = self._suite_client()
        try:
            envelope = client.validate_inbound(raw, now_ms_value=self._clock())
        except PapSuiteError as exc:
            self._log("a2a", "pap_inbound_rejected", detail=exc.code)
            raise EcoError(exc.code, exc.detail, exc.status_code) from None
        self._guard_nonce(str(envelope["source_product"]), str(envelope["nonce"]), int(envelope["expires_at"]))
        task_id = str(envelope["task_id"])
        result = {
            "agent_id": str(getattr(self.settings, "eco_agent_id", "")),
            "status": "ok",
            "pap_version": str(envelope["pap_version"]),
        }
        try:
            callback = await client.send_callback(task_id, {"status": "succeeded", "result": result})
        except PapSuiteError as exc:
            self._log("a2a", "pap_callback_failed", task_id=task_id, detail=exc.code)
            raise EcoError("callback_failed", f"{exc.code}: {exc.detail}", status_code=502) from None
        self._log("a2a", "pap_task_completed", task_id=task_id, detail=SUITE_STATUS_RESULT)
        return {
            "ok": True,
            "task_id": task_id,
            "idempotent": bool(callback.get("idempotent")),
            "duplicate": bool(callback.get("duplicate")),
        }

    # --------------------------------------------------------- node channel
    def _node_callback_url(self) -> str:
        base = str(getattr(self.settings, "eco_callback_base_url", "") or "").rstrip("/")
        return base + NODE_CALLBACK_PATH if base else ""

    async def dispatch_node(
        self,
        *,
        capability: str,
        prompt: str = "",
        text: str = "",
        model: str = "",
        media_base64: str = "",
        task_id: Optional[str] = None,
        target_node: Optional[str] = None,
    ) -> Dict[str, Any]:
        callback_url = self._node_callback_url()
        if not callback_url:
            raise EcoError("not_configured", "节点回调需要 ECO_CALLBACK_BASE_URL", status_code=503)
        client = self._node_client()
        payload = {"prompt": prompt, "text": text, "model": model, "media_base64": media_base64}
        try:
            receipt = await client.dispatch_task(
                capability=capability,
                payload=payload,
                target_node=str(target_node or ""),
                callback_url=callback_url,
                task_id=_safe_id(task_id) if task_id else None,
                now=self._clock() / 1000.0,
            )
        except PapNodeError as exc:
            self._log("mac_node", "pap_task_failed", task_id=task_id or "", detail=exc.code)
            raise EcoError(exc.code, exc.detail, exc.status_code) from None
        real_task = str(receipt.get("task_id") or task_id or "")
        if real_task:
            self._write_json(
                self.pending_dir / f"{_safe_id(real_task)}.json",
                {
                    "task_id": real_task,
                    "capability": capability,
                    "target_node": str(target_node or ""),
                    "dispatched_at_ms": self._clock(),
                    "receipt": {key: receipt.get(key) for key in ("status", "error_code", "detail")},
                },
            )
        self._audit("pap.node_dispatch", target=capability, detail=real_task)
        self._log("mac_node", "pap_task_dispatched", task_id=real_task, detail=capability)
        return {"ok": True, "task_id": real_task, "receipt": receipt}

    def record_node_callback(self, raw: Any) -> Dict[str, Any]:
        """worker 的回调：先找 pending 任务，再按钉扎键+时间窗验签，最后落盘。"""
        if not isinstance(raw, Mapping):
            raise EcoError("callback_not_object", "回调必须是对象")
        task_id = str(raw.get("task_id") or "")
        pending = self._read_json(self.pending_dir / f"{_safe_id(task_id)}.json")
        if pending is None:
            raise EcoError("task_not_found", "没有这条任务的派发记录", status_code=404)
        pinned = str(getattr(self.settings, "eco_node_pubkey", "") or "")
        if not pinned:
            raise EcoError("not_configured", "未配置 ECO_NODE_PUBKEY，无法验证回调", status_code=503)
        result_path = self.results_dir / f"{task_id}.json"
        existing = self._read_json(result_path)
        seen = set(existing.get("seen_message_ids", [])) if existing else set()
        try:
            callback = validate_callback(
                raw,
                expected_task_id=task_id,
                expected_capability=str(pending.get("capability") or ""),
                pinned_key=pinned,
                now=self._clock() / 1000.0,
                seen_message_ids=seen,
            )
        except PapNodeError as exc:
            self._log("mac_node", "pap_callback_rejected", task_id=task_id, detail=exc.code)
            raise EcoError(exc.code, exc.detail, exc.status_code) from None
        if existing and existing.get("status") in ("succeeded", "failed") and existing.get("message_id") != callback["message_id"]:
            raise EcoError("task_state_conflict", "该任务已有终态回调", status_code=409)
        record = {
            "task_id": task_id,
            "capability": callback["capability"],
            "status": callback["status"],
            "message_id": callback["message_id"],
            "issued_at": callback["issued_at"],
            "received_at_ms": self._clock(),
            "result": callback.get("result"),
            "error_code": callback.get("error_code"),
            "metrics": callback.get("metrics"),
            "seen_message_ids": sorted(seen | {callback["message_id"]})[-32:],
        }
        self._write_json(result_path, record)
        self._log("mac_node", "pap_callback_received", task_id=task_id, detail=str(callback["status"]))
        return {"ok": True, "task_id": task_id, "duplicate": bool(existing and existing.get("message_id") == callback["message_id"])}

    def results(self, limit: int = 50) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for path in self._result_files(limit=limit):
            data = self._read_json(path)
            if data is not None:
                out.append(data)
        return out

    def _result_files(self, *, limit: int) -> List[Path]:
        if not self.results_dir.exists():
            return []
        files = [path for path in self.results_dir.glob("*.json") if path.is_file()]
        files.sort(key=lambda path: path.stat().st_mtime, reverse=True)
        return files[: max(1, int(limit))]

    async def discover_nodes(self) -> Dict[str, Any]:
        if not bool(getattr(self.settings, "eco_node_mdns", False)):
            raise EcoError("mdns_disabled", "ECO_NODE_MDNS=0，已关闭发现", status_code=503)
        import asyncio

        from . import mdns

        candidates = await asyncio.to_thread(mdns.discover)
        self._audit("pap.discover", detail=str(len(candidates)))
        self._log("mac_node", "pap_discovered", detail=str(len(candidates)))
        return {
            "ok": True,
            "count": len(candidates),
            "nodes": [
                {
                    "instance": item.instance,
                    "node_id": item.node_id,
                    "base_url": item.base_url(),
                    "addresses": list(item.addresses),
                    "port": item.port,
                    "has_pinned_key": bool(item.public_key),
                }
                for item in candidates
            ],
            "note": "发现只给候选；连接前必须在配置里钉扎节点公钥。",
        }


def _host_of(url: str) -> str:
    try:
        from urllib.parse import urlsplit

        return urlsplit(str(url or "")).hostname or ""
    except ValueError:
        return ""


__all__ = (
    "EcoDispatcher",
    "EcoError",
    "NODE_CALLBACK_PATH",
    "SUITE_STATUS_RESULT",
)
