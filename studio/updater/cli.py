"""``popopx-studio update`` 命令行：status / check / apply / rollback / resume。"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Sequence, Tuple

from app.auto_update import UpdateError
from app.config import ConfigError, load_settings

from .updater import SignedUpdater


def _json_print(payload: Any) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))


def _probe_host(host: str) -> str:
    value = str(host or "127.0.0.1").strip("[]")
    return value if value in {"127.0.0.1", "::1", "localhost"} else "127.0.0.1"


def _service_call(
    settings: Any,
    path: str,
    payload: Optional[Dict[str, Any]] = None,
    *,
    method: str = "POST",
    timeout: float = 30.0,
) -> Tuple[int, Dict[str, Any]]:
    url = f"http://{_probe_host(settings.host)}:{int(settings.port)}{path}"
    data = json.dumps(payload or {}).encode("utf-8") if method == "POST" else None
    headers = {"Content-Type": "application/json", "X-Studio-Token": str(settings.admin_token or "")}
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(262144)
            return int(response.status), json.loads(body.decode("utf-8")) if body else {}
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
        except Exception:  # noqa: BLE001 - 错误体不可解析时保留状态码
            body = {}
        return int(exc.code), body if isinstance(body, dict) else {}
    except (urllib.error.URLError, OSError, ValueError):
        return 0, {"ok": False, "error": "service_unreachable"}


def _trace(value: str = "") -> str:
    candidate = str(value or "").strip()
    if candidate and all(char.isalnum() or char in "-_.:" for char in candidate):
        return candidate[:48]
    return "upd-" + secrets.token_hex(8)


def _updater() -> SignedUpdater:
    return SignedUpdater.from_settings(load_settings())


def _cmd_status(args: argparse.Namespace) -> int:
    updater = _updater()
    data = updater.status()
    if args.json:
        _json_print(data)
    else:
        print(f"current={data['current']} policy={data['policy']} keys={data['keys']} ({data['key_source']})")
        print(f"install={data['install_dir']} layout={data['layout']['state']} active={data['layout']['active'] or '-'}")
        print(f"ready_to_apply={data['ready_to_apply']} journal={data['journal_phase'] or '-'}")
        for fingerprint in data["key_fingerprints"]:
            print(f"  key {fingerprint}")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    updater = _updater()
    try:
        result = asyncio.run(updater.check())
    except UpdateError as exc:
        _json_print({"ok": False, "error": exc.code, "detail": exc.detail})
        return 2
    if args.json:
        _json_print(result)
    else:
        print(f"current={result['current']} latest={result['latest']} available={result['update_available']}")
        print(f"policy={result['policy']} decision={result['decision']['reason']} allowed={result['decision']['allowed']}")
        print(f"security={result['security']} channel={result['channel']} archive={result['assets']['archive']}")
        print(f"manifest_sha256={result['manifest']['sha256']}")
    return 0


def _drain(settings: Any, trace: str, timeout: float) -> Dict[str, Any]:
    code, body = _service_call(
        settings,
        "/api/admin/ops/update/drain",
        {"timeout": timeout, "trace_id": trace},
        timeout=timeout + 15.0,
    )
    if code == 0:
        return {"skipped": True, "reason": "service_unreachable"}
    if code != 200 or not body.get("ok"):
        raise UpdateError(
            "drain_failed",
            f"排空请求失败（HTTP {code}）：{body.get('error') or body.get('detail') or 'unknown'}",
            status_code=409,
        )
    drain = dict(body.get("drain") or {})
    if not drain.get("drained"):
        raise UpdateError(
            "drain_timeout",
            f"仍有 {drain.get('active', 0)} 个活跃租约，未切换",
            status_code=409,
        )
    status_code, status_body = _service_call(settings, "/api/admin/ops/update/status", method="GET")
    active_runs = int(((status_body.get("update") or {}).get("active_workflow_runs") or 0)) if status_code == 200 else 0
    if active_runs > 0:
        _service_call(settings, "/api/admin/ops/update/resume", {"reason": "workflows_active", "trace_id": trace})
        raise UpdateError("workflows_active", f"仍有 {active_runs} 个运行中的工作流", status_code=409)
    return drain


def _cmd_apply(args: argparse.Namespace) -> int:
    if not args.yes:
        print("apply 需要 --yes 明确确认", file=sys.stderr)
        return 2
    settings = load_settings()
    updater = SignedUpdater.from_settings(settings)
    trace = _trace(args.trace_id)
    try:
        updater.preflight()
        if args.offline:
            drain: Dict[str, Any] = {"skipped": True, "reason": "offline_flag"}
        else:
            drain = _drain(settings, trace, float(args.timeout))
        prepared = asyncio.run(updater.prepare())
        if prepared.get("state") == "up_to_date":
            _json_print({"ok": True, "state": "up_to_date", "current": updater.current_version, "trace_id": trace})
            return 0
        updater.write_prepared_journal(prepared, trace_id=trace, actor="cli", drain=drain)
        result = updater.rollout_controller().run()
    except UpdateError as exc:
        _json_print({"ok": False, "error": exc.code, "detail": exc.detail, "trace_id": trace})
        return 2
    except (ConfigError, OSError) as exc:
        _json_print({"ok": False, "error": "apply_failed", "detail": str(exc), "trace_id": trace})
        return 2
    _json_print({**result, "trace_id": trace})
    return 0


def _cmd_rollback(args: argparse.Namespace) -> int:
    if not args.yes:
        print("rollback 需要 --yes 明确确认", file=sys.stderr)
        return 2
    updater = _updater()
    try:
        result = updater.rollout_controller().rollback(args.reason)
    except UpdateError as exc:
        _json_print({"ok": False, "error": exc.code, "detail": exc.detail, "journal": str(updater.journal.path)})
        return 2
    _json_print(result)
    return 0


def _cmd_resume(args: argparse.Namespace) -> int:
    settings = load_settings()
    code, body = _service_call(
        settings,
        "/api/admin/ops/update/resume",
        {"reason": args.reason, "trace_id": _trace()},
    )
    if code == 0:
        _json_print({"ok": True, "state": "service_unreachable", "detail": "服务未运行，无需恢复认领"})
        return 0
    _json_print(body)
    return 0 if code == 200 and body.get("ok") else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="popopx-studio", description="POPOPX Bot Studio 管理命令")
    parser.add_argument("--version", action="store_true", help="显示版本")
    sub = parser.add_subparsers(dest="command")
    update = sub.add_parser("update", help="签名在线更新")
    actions = update.add_subparsers(dest="action", required=True)

    status = actions.add_parser("status", help="显示当前版本、更新策略与布局状态")
    status.add_argument("--json", action="store_true")
    status.set_defaults(handler=_cmd_status)

    check = actions.add_parser("check", help="检查签名发行并输出策略判定")
    check.add_argument("--json", action="store_true")
    check.set_defaults(handler=_cmd_check)

    apply = actions.add_parser("apply", help="排空、备份并原子切换到新版本")
    apply.add_argument("--yes", action="store_true", help="确认执行")
    apply.add_argument("--offline", action="store_true", help="服务已停止，跳过排空请求")
    apply.add_argument("--timeout", type=float, default=30.0, help="排空宽限秒数")
    apply.add_argument("--trace-id", default="")
    apply.set_defaults(handler=_cmd_apply)

    rollback = actions.add_parser("rollback", help="从 journal 回滚到旧版本并恢复数据库")
    rollback.add_argument("--yes", action="store_true", help="确认执行")
    rollback.add_argument("--reason", default="manual")
    rollback.set_defaults(handler=_cmd_rollback)

    resume = actions.add_parser("resume", help="恢复 Worker 认领")
    resume.add_argument("--reason", default="manual")
    resume.set_defaults(handler=_cmd_resume)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if getattr(args, "version", False):
        from app.version import APP_VERSION

        print(APP_VERSION)
        return 0
    if not hasattr(args, "handler"):
        parser.print_help()
        return 2
    try:
        return int(args.handler(args))
    except ConfigError as exc:
        _json_print({"ok": False, "error": "config_invalid", "detail": str(exc)})
        return 2
    except UpdateError as exc:
        _json_print({"ok": False, "error": exc.code, "detail": exc.detail})
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
