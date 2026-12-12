"""发布切换控制器：停服 → 备份 → 原子切换 → 启动 → 健康探测 → 失败回滚。

控制器只依赖注入的命令执行器与探测函数，默认实现走本机 subprocess 与
loopback HTTP；自检用注入实现覆盖成功、健康失败与迁移失败三条路径。
"""

from __future__ import annotations

import json
import os
import secrets
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from app.auto_update import UpdateError
from app.database import backup_database, check_integrity, restore_database

from .layout import DeploymentLayout

JOURNAL_SUFFIX = ".update-journal.json"
TERMINAL_PHASES = ("completed", "rolled_back", "failed", "rollback_failed")
PRE_SWITCH_PHASES = ("prepared", "stopping", "stopped", "backup_ready")
CommandRunner = Callable[[Sequence[str], Path], Tuple[int, str]]
HealthProber = Callable[[str, str, float], Tuple[bool, str]]
ResumeHook = Callable[[str], None]


def journal_path_for(install_dir: Path) -> Path:
    install = Path(os.path.abspath(str(install_dir)))
    return install.with_name(install.name + JOURNAL_SUFFIX)


class JournalStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def read(self) -> Optional[Dict[str, Any]]:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return payload if isinstance(payload, dict) else None

    def write(self, payload: Mapping[str, Any]) -> Dict[str, Any]:
        document = dict(payload)
        now = int(time.time() * 1000)
        document.setdefault("created_at_ms", now)
        document["updated_at_ms"] = now
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_name(self.path.name + f".tmp-{secrets.token_hex(4)}")
        data = json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, self.path)
        except BaseException:
            try:
                temp.unlink()
            except OSError:
                pass
            raise
        return document

    def clear(self) -> None:
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


def default_command_runner(argv: Sequence[str], cwd: Path) -> Tuple[int, str]:
    try:
        completed = subprocess.run(
            [str(part) for part in argv],
            cwd=str(cwd),
            timeout=60,
            capture_output=True,
            text=True,
            env=dict(os.environ, POPOPX_UPDATE_ROLLOUT="1"),
        )
    except subprocess.TimeoutExpired:
        return 124, "命令 60 秒未退出"
    except OSError as exc:
        return 127, f"命令无法执行：{exc.__class__.__name__}"
    detail = (completed.stdout or "") + (completed.stderr or "")
    return int(completed.returncode), detail[-2048:]


def http_health_probe(url: str, expected_version: str, timeout: float = 3.0) -> Tuple[bool, str]:
    parts = urllib.parse.urlsplit(str(url))
    if parts.scheme not in ("http", "https") or (parts.hostname or "") not in {"127.0.0.1", "::1", "localhost"}:
        return False, "health_url_not_loopback"
    request = urllib.request.Request(url, headers={"User-Agent": "popopx-bot-studio-updater/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=max(0.1, float(timeout))) as response:
            status = int(response.status)
            body = response.read(65536)
    except urllib.error.HTTPError as exc:
        return False, f"http_{exc.code}"
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return False, f"unreachable:{exc.__class__.__name__}"
    if status != 200:
        return False, f"http_{status}"
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return False, "health_not_json"
    if not isinstance(payload, Mapping) or payload.get("ok") is not True:
        return False, "health_not_ok"
    version = str(payload.get("version") or "")
    if version != str(expected_version):
        return False, f"version_mismatch:{version or '(empty)'}"
    return True, "ok"


def _default_resume_hook(url: str, token: str = "") -> ResumeHook:
    def hook(reason: str) -> None:
        if not url:
            return
        data = json.dumps({"reason": reason}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if token:
            headers["X-Admin-Token"] = token
        request = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=5.0):
                return
        except (urllib.error.URLError, OSError):
            return

    return hook


@dataclass
class RolloutController:
    layout: DeploymentLayout
    journal: JournalStore
    db_path: Path
    backup_path: Path
    from_version: str
    to_version: str
    stop_command: Sequence[str]
    start_command: Sequence[str]
    health_url: str
    health_timeout: float = 60.0
    poll_interval: float = 1.0
    runner: CommandRunner = default_command_runner
    prober: HealthProber = http_health_probe
    resume_hook: Optional[ResumeHook] = None
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    journal_payload: Dict[str, Any] = field(default_factory=dict)

    def _write(self, phase: str, **extra: Any) -> Dict[str, Any]:
        payload = dict(self.journal.read() or {})
        payload.update(self.journal_payload)
        payload.update(
            {
                "phase": phase,
                "from_version": self.from_version,
                "to_version": self.to_version,
                "db_path": str(self.db_path),
                "backup_path": str(self.backup_path),
                "active_version": self.layout.active_version(),
            }
        )
        payload.update(extra)
        return self.journal.write(payload)

    def _resume(self, reason: str) -> None:
        if self.resume_hook is None:
            return
        try:
            self.resume_hook(reason)
        except Exception:  # noqa: BLE001 - 恢复钩子失败不掩盖主因
            pass

    def _run(self, argv: Sequence[str], label: str) -> Tuple[int, str]:
        if not argv:
            return 127, f"{label}_command_missing"
        try:
            return self.runner(list(argv), self.layout.install_dir)
        except Exception as exc:  # noqa: BLE001 - 注入执行器异常收敛为失败码
            return 127, f"{label}_runner_error:{exc.__class__.__name__}"

    def _ensure_backup(self) -> Dict[str, Any]:
        if self.backup_path.exists():
            integrity = check_integrity(self.backup_path)
            if integrity != "ok":
                raise UpdateError("backup_invalid", f"既有备份完整性失败：{integrity[:200]}", status_code=500)
            stat = self.backup_path.stat()
            return {"path": str(self.backup_path), "reused": True, "bytes": stat.st_size, "integrity": "ok"}
        info = backup_database(self.db_path, self.backup_path)
        os.chmod(self.backup_path, 0o600)
        integrity = str(info.get("integrity") or "")
        if integrity != "ok":
            raise UpdateError("backup_invalid", "新备份 integrity_check 未通过", status_code=500)
        return {"path": str(self.backup_path), "reused": False, "bytes": int(info.get("bytes") or 0), "integrity": integrity}

    def _probe(self, version: str) -> Tuple[bool, str]:
        deadline = self.clock() + max(1.0, float(self.health_timeout))
        detail = "not_probed"
        while True:
            try:
                ok, detail = self.prober(self.health_url, version, 3.0)
            except Exception as exc:  # noqa: BLE001 - 探测异常视为未通过
                ok, detail = False, f"prober_error:{exc.__class__.__name__}"
            if ok:
                return True, detail
            if self.clock() >= deadline:
                return False, detail
            self.sleep(max(0.05, float(self.poll_interval)))

    def run(self) -> Dict[str, Any]:
        if not self.stop_command or not self.start_command:
            raise UpdateError("rollout_commands_missing", "在线更新需要 stop/start 命令", status_code=409)
        self._write("stopping")
        code, detail = self._run(self.stop_command, "stop")
        if code != 0:
            self._write("failed", stage="stop", exit_code=code, detail=detail)
            self._resume("stop_failed")
            raise UpdateError("update_stop_failed", f"停服命令失败（{code}）：{detail}", status_code=500)
        self._write("stopped")
        try:
            boot = self.layout.bootstrap(self.from_version)
            self._write("bootstrapped", bootstrap=boot)
        except UpdateError as exc:
            self._write("failed", stage="bootstrap", error=exc.code, detail=exc.detail)
            self._restart_old("bootstrap_failed")
            raise
        try:
            self.layout.ensure_shared_links(self.to_version)
            backup = self._ensure_backup()
        except Exception as exc:  # noqa: BLE001 - 备份失败不切版本
            code_name = getattr(exc, "code", exc.__class__.__name__)
            detail_text = getattr(exc, "detail", str(exc))
            self._write("failed", stage="backup", error=str(code_name), detail=str(detail_text)[:512])
            self._restart_old("backup_failed")
            raise UpdateError(
                "update_backup_failed",
                f"更新前备份失败：{detail_text}"[:512],
                status_code=500,
            ) from None
        self._write("backup_ready", backup=backup)
        try:
            switch = self.layout.activate(self.to_version)
            self._write("switched", switch=switch, backup=backup)
        except UpdateError as exc:
            self._write("failed", stage="switch", error=exc.code, detail=exc.detail)
            self._restart_old("switch_failed")
            raise
        code, detail = self._run(self.start_command, "start")
        self._write("started", exit_code=code, detail=detail)
        if code != 0:
            return self._rollback("start_failed", start_detail=detail)
        ok, health_detail = self._probe(self.to_version)
        if not ok:
            return self._rollback("health_failed", health_detail=health_detail)
        document = self._write("completed", health=health_detail, backup=backup)
        self.layout.cleanup(keep=(self.to_version, self.from_version))
        return {
            "ok": True,
            "state": "completed",
            "from": self.from_version,
            "to": self.to_version,
            "active": self.layout.active_version(),
            "backup": backup,
            "journal": document,
        }

    def _restart_old(self, reason: str) -> None:
        """在尚未切换或切换前失败时，确保旧版本重新运行。"""
        try:
            if self.layout.state() == "managed":
                self.layout.activate(self.from_version)
            code, detail = self._run(self.start_command, "start_old")
            self._write("failed", stage=reason, restart_exit=code, restart_detail=detail)
        finally:
            self._resume(reason)

    def _rollback(self, reason: str, **extra: Any) -> Dict[str, Any]:
        self._write("rollback_started", reason=reason, **extra)
        stop_code, stop_detail = self._run(self.stop_command, "stop_new")
        restored: Dict[str, Any] = {"restored": False}
        if self.backup_path.exists():
            try:
                restored = dict(restore_database(self.backup_path, self.db_path))
                restored["restored"] = True
            except Exception as exc:  # noqa: BLE001 - 记录后继续切回旧版本
                restored = {"restored": False, "error": f"{exc.__class__.__name__}: {exc}"}
                self._write("db_restore_failed", detail=str(restored["error"])[:512])
        try:
            switch = self.layout.rollback_to(self.from_version)
        except UpdateError as exc:
            self._write(
                "rollback_failed",
                reason=reason,
                stop_exit=stop_code,
                stop_detail=stop_detail,
                switch_error=exc.code,
                restore=restored,
            )
            raise UpdateError(
                "update_rollback_failed",
                f"回滚切换失败：{exc.detail}",
                status_code=500,
            ) from None
        start_code, start_detail = self._run(self.start_command, "start_old")
        ok, health_detail = self._probe(self.from_version)
        phase = "rolled_back" if ok and start_code == 0 else "rollback_unhealthy"
        document = self._write(
            phase,
            reason=reason,
            stop_exit=stop_code,
            stop_detail=stop_detail,
            switch=switch,
            restore=restored,
            start_exit=start_code,
            start_detail=start_detail,
            healthy=ok,
            health=health_detail,
        )
        raise UpdateError(
            "health_probe_failed",
            f"新版本判定失败（{reason}），已回滚到 {self.from_version}；"
            f"旧版本健康={ok} 数据库恢复={restored.get('restored')}",
            status_code=502,
        )

    def rollback(self, reason: str = "manual") -> Dict[str, Any]:
        """从当前版本手动回滚到 journal 记录的 from_version。"""
        if self.layout.active_version() != self.from_version and not self.layout.release_dir(self.from_version).is_dir():
            raise UpdateError("rollback_target_missing", f"旧版本目录不存在：{self.from_version}", status_code=409)
        try:
            self._rollback(reason)
        except UpdateError as exc:
            journal = self.journal.read() or {}
            if journal.get("phase") in ("rolled_back", "rollback_unhealthy") or exc.code == "health_probe_failed":
                return {
                    "ok": True,
                    "state": "rolled_back",
                    "reason": reason,
                    "journal": journal,
                }
            raise
        raise UpdateError("rollback_unexpected", "回滚流程异常结束", status_code=500)


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="updater.rollout", description="执行一次发布切换或回滚")
    parser.add_argument("--journal", required=True, help="journal 路径")
    parser.add_argument("--action", choices=("update", "rollback"), default="update")
    parser.add_argument("--delay", type=float, default=0.0, help="启动前等待秒数，给 HTTP 响应留出落地时间")
    parser.add_argument("--reason", default="manual")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.delay > 0:
        time.sleep(min(10.0, args.delay))
    journal = JournalStore(Path(args.journal))
    payload = journal.read() or {}
    layout = DeploymentLayout(Path(payload.get("install_dir") or "."))
    resume_url = str(payload.get("resume_url") or "")
    token = str(os.environ.get("STUDIO_ADMIN_TOKEN") or "")
    controller = RolloutController(
        layout=layout,
        journal=journal,
        db_path=Path(payload.get("db_path") or ""),
        backup_path=Path(payload.get("backup_path") or ""),
        from_version=str(payload.get("from_version") or ""),
        to_version=str(payload.get("to_version") or ""),
        stop_command=list(payload.get("stop_command") or []),
        start_command=list(payload.get("start_command") or []),
        health_url=str(payload.get("health_url") or ""),
        health_timeout=float(payload.get("health_timeout") or 60.0),
        poll_interval=float(payload.get("poll_interval") or 1.0),
        resume_hook=_default_resume_hook(resume_url, token) if resume_url else None,
        journal_payload={"trace_id": payload.get("trace_id") or "", "actor": payload.get("actor") or "rollout"},
    )
    try:
        if args.action == "rollback":
            result = controller.rollback(args.reason)
        else:
            result = controller.run()
    except UpdateError as exc:
        print(json.dumps({"ok": False, "error": exc.code, "detail": exc.detail, "journal": str(journal.path)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
