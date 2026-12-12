#!/usr/bin/env python3
"""Manual PAP v1 interop probe (not part of the offline CI gate).

Two targets:

  --target suite  register with a Service Suite hub, dispatch the inbound
                  ``bot-studio.status.read`` capability and poll the hub task
                  until the signed callback has been accepted.
  --target node   dispatch a small ``text.summarize`` task to a pinned Mac Node
                  and wait for the summary-only callback record.

Credentials come from the environment and are never printed:

  STUDIO_BASE_URL        default http://127.0.0.1:8090
  STUDIO_ADMIN_TOKEN     admin bearer token (required)

Exit codes: 0 pass, 2 configuration gap, 3 timeout, 4 protocol/verification
failure. Run it only against a staging instance whose peer is really online;
the script cannot substitute for the BLOCKED criteria in docs/PAP-V1.md.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Tuple

SUITE_CAPABILITY = "bot-studio.status.read"
NODE_CAPABILITY = "text.summarize"
NODE_PROBE_TEXT = "PAP interop probe: list the two allowed summary fields."
SUCCESS_STATES = {"succeeded", "success", "completed", "done", "ok"}
TERMINAL_FAILURE_STATES = {"failed", "error", "cancelled", "canceled", "rejected", "expired"}
ALLOWED_NODE_RESULT_KEYS = {"output_sha256", "output_bytes", "output_characters", "fields"}
ALLOWED_NODE_FIELD_KEYS = {
    "model",
    "input_characters",
    "summary_sentences",
    "format",
    "width",
    "height",
    "media_bytes",
}


class ProbeError(Exception):
    def __init__(self, message: str, code: int = 4) -> None:
        super().__init__(message)
        self.code = code


def _base_url(raw: str) -> str:
    base = str(raw or "").strip().rstrip("/")
    parsed = urllib.parse.urlsplit(base)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ProbeError("STUDIO_BASE_URL 必须是 http(s) URL", 2)
    host = parsed.hostname or ""
    loopback = host in ("127.0.0.1", "::1", "localhost")
    if parsed.scheme == "http" and not loopback:
        raise ProbeError("非回环地址必须使用 https", 2)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ProbeError("STUDIO_BASE_URL 不得包含凭据、查询串或片段", 2)
    return base


def _admin_request(
    base: str,
    token: str,
    method: str,
    path: str,
    body: Optional[Dict[str, Any]] = None,
    *,
    timeout: float = 20.0,
) -> Dict[str, Any]:
    data = None
    headers = {"Accept": "application/json", "X-Admin-Token": token}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ProbeError(f"{method} {path} 响应超过 2 MiB")
            payload = json.loads(raw.decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        detail = exc.read(4096).decode("utf-8", "replace")
        raise ProbeError(f"{method} {path} -> HTTP {exc.code}: {detail}") from None
    except urllib.error.URLError as exc:
        raise ProbeError(f"{method} {path} 连接失败: {exc.reason}") from None
    except ValueError as exc:
        raise ProbeError(f"{method} {path} 返回非 JSON: {exc}") from None
    if not isinstance(payload, dict):
        raise ProbeError(f"{method} {path} 返回的不是 JSON 对象")
    return payload


def _require(condition: bool, message: str, code: int = 4) -> None:
    if not condition:
        raise ProbeError(message, code)


def _status(base: str, token: str) -> Dict[str, Any]:
    status = _admin_request(base, token, "GET", "/api/admin/pap/status")
    _require(status.get("ok") is True, "PAP status 未返回 ok=true")
    return status


def _poll(getter, predicate, *, timeout: float, interval: float = 2.0) -> Dict[str, Any]:
    deadline = time.monotonic() + timeout
    last: Dict[str, Any] = {}
    while time.monotonic() < deadline:
        last = getter()
        if predicate(last):
            return last
        time.sleep(interval)
    raise ProbeError(f"等待对端回调超时（{timeout:.0f}s），最后一次响应: {json.dumps(last, ensure_ascii=False)[:2000]}", 3)


def run_suite(base: str, token: str, timeout: float) -> Dict[str, Any]:
    status = _status(base, token)
    suite = status.get("suite") or {}
    _require(bool(status.get("enabled")), "ECO_* 未启用（status.enabled=false）", 2)
    _require(bool(suite.get("configured")), "Service Suite 未配置（suite.configured=false）", 2)
    _require(bool(suite.get("callback_base")), "ECO_CALLBACK_BASE_URL 未配置，hub 无法回调", 2)
    trusted = suite.get("trusted_sources") or []
    if not trusted:
        print("WARN: ECO_TRUSTED_SOURCES 为空；hub 入站信封会以 source_not_trusted 被拒", file=sys.stderr)

    registered = _admin_request(base, token, "POST", "/api/admin/pap/register", {})
    _require(registered.get("ok") is True, "hub 注册未返回 ok=true")

    dispatched = _admin_request(base, token, "POST", "/api/admin/pap/dispatch", {
        "capability": SUITE_CAPABILITY,
        "payload": {},
        "ttl_ms": 60_000,
    })
    _require(dispatched.get("ok") is True, "hub 派发未返回 ok=true")
    task = dispatched.get("task") or {}
    task_id = str(task.get("task_id") or "")
    _require(bool(task_id), "hub 派发响应缺少 task.task_id")

    def fetch() -> Dict[str, Any]:
        return _admin_request(base, token, "GET", f"/api/admin/pap/tasks/{urllib.parse.quote(task_id, safe='')}")

    def terminal(payload: Dict[str, Any]) -> bool:
        current = payload.get("task") or {}
        state = str(current.get("status") or "").lower()
        return state in SUCCESS_STATES or state in TERMINAL_FAILURE_STATES

    final = _poll(fetch, terminal, timeout=timeout)
    current = final.get("task") or {}
    state = str(current.get("status") or "").lower()
    _require(state in SUCCESS_STATES, f"hub 任务最终状态为 {state or 'unknown'}", 4)
    _require(str(current.get("task_id") or task_id) == task_id, "hub 返回了不同的 task_id")
    return {
        "target": "suite",
        "task_id": task_id,
        "state": state,
        "registered_agent": (registered.get("agent") or {}).get("agent_id", ""),
        "callback_base": bool(suite.get("callback_base")),
        "trusted_sources": trusted,
    }


def _validate_node_result(result: Any, text: str) -> Dict[str, Any]:
    _require(isinstance(result, dict), "节点回调 result 不是对象")
    keys = set(result)
    _require(keys <= ALLOWED_NODE_RESULT_KEYS, f"节点回调出现非白名单字段: {sorted(keys - ALLOWED_NODE_RESULT_KEYS)}")
    _require(keys, "节点回调 result 为空")
    fields = result.get("fields")
    if fields is not None:
        _require(isinstance(fields, dict), "result.fields 不是对象")
        field_keys = set(fields)
        _require(field_keys <= ALLOWED_NODE_FIELD_KEYS,
                 f"result.fields 出现非白名单字段: {sorted(field_keys - ALLOWED_NODE_FIELD_KEYS)}")
        for value in fields.values():
            _require(not (isinstance(value, str) and value == text), "回调疑似回传了原始正文")
    raw = json.dumps(result, ensure_ascii=False)
    _require(text not in raw, "回调疑似回传了原始正文")
    return result


def run_node(base: str, token: str, timeout: float) -> Dict[str, Any]:
    status = _status(base, token)
    node = status.get("node") or {}
    _require(bool(status.get("enabled")), "ECO_* 未启用（status.enabled=false）", 2)
    _require(bool(node.get("configured")), "Mac Node 未配置（node.configured=false）", 2)
    _require(bool(node.get("pinned_key")), "ECO_NODE_PUBKEY 未钉扎，回调无法验签", 2)

    dispatched = _admin_request(base, token, "POST", "/api/admin/pap/node/dispatch", {
        "capability": NODE_CAPABILITY,
        "text": NODE_PROBE_TEXT,
        "prompt": "",
        "model": "",
        "media_base64": "",
    })
    _require(dispatched.get("ok") is True, "节点派发未返回 ok=true")
    task_id = str(dispatched.get("task_id") or "")
    _require(bool(task_id), "节点派发响应缺少 task_id")

    def fetch() -> Dict[str, Any]:
        return _admin_request(base, token, "GET", "/api/admin/pap/results?limit=200")

    def matched(payload: Dict[str, Any]) -> bool:
        results = payload.get("results") or []
        return any(str(item.get("task_id") or "") == task_id for item in results if isinstance(item, dict))

    final = _poll(fetch, matched, timeout=timeout)
    record = next(item for item in final.get("results") or [] if str(item.get("task_id") or "") == task_id)
    state = str(record.get("status") or "").lower()
    _require(state in SUCCESS_STATES, f"节点回调最终状态为 {state or 'unknown'}", 4)
    _validate_node_result(record.get("result"), NODE_PROBE_TEXT)
    _require(bool(record.get("message_id")), "节点回调缺少 message_id")
    return {
        "target": "node",
        "task_id": task_id,
        "state": state,
        "message_id": record.get("message_id"),
        "result_keys": sorted((record.get("result") or {})),
        "pinned_key": True,
    }


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Manual PAP v1 interop probe (offline CI must not call this)")
    parser.add_argument("--target", choices=("suite", "node"), required=True)
    parser.add_argument("--timeout", type=float, default=120.0, help="seconds to wait for the peer callback")
    args = parser.parse_args(argv)
    token = os.environ.get("STUDIO_ADMIN_TOKEN", "")
    if not token:
        print("ERROR: STUDIO_ADMIN_TOKEN 未设置", file=sys.stderr)
        return 2
    try:
        base = _base_url(os.environ.get("STUDIO_BASE_URL", "http://127.0.0.1:8090"))
        report = run_suite(base, token, args.timeout) if args.target == "suite" else run_node(base, token, args.timeout)
    except ProbeError as exc:
        print(f"FAIL({exc.code}): {exc}", file=sys.stderr)
        return exc.code
    print(json.dumps({"ok": True, **report}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
