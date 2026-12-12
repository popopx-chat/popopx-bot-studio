"""签名在线更新编排：验签检查、暂存、排空、备份、切换与回滚。"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from app.auto_update import (
    MAX_ARCHIVE_BYTES,
    MAX_JSON_BYTES,
    RELEASE_REPO,
    Downloader,
    HttpGet,
    UpdateError,
    compare_versions,
    httpx_download,
    httpx_get,
    parse_sums,
    safe_extract_archive,
    sha256_file,
    validate_remote_url,
    verify_detached,
    fetch_following,
)
from app import pap_crypto
from app.database import backup_database, check_integrity

from .layout import DeploymentLayout
from .manifest import (
    POLICIES,
    ReleaseManifest,
    manifest_summary,
    parse_release_manifest,
    policy_allows,
    trusted_public_keys,
    verify_release_manifest,
    key_fingerprints,
)
from .rollout import (
    TERMINAL_PHASES,
    JournalStore,
    journal_path_for,
)

RELEASE_MANIFEST_ASSET = "release-manifest.json"
RELEASE_MANIFEST_SIG_ASSET = "release-manifest.json.sig"
SUMS_ASSET = "SHA256SUMS.txt"
SUMS_SIG_ASSET = "SHA256SUMS.txt.sig"
BUILD_MANIFEST_ASSET = "BUILD-MANIFEST.json"
MaxSpawner = Callable[[List[str], Path, Dict[str, str]], Any]


def _split_keys(raw: str) -> List[str]:
    keys = [part.strip() for part in str(raw or "").split(",") if part.strip()]
    for key in keys:
        if not pap_crypto.key_shape_ok(key):
            raise UpdateError("update_pubkey_invalid", "更新公钥不是合法的 Ed25519 32 字节 base64url", status_code=503)
    return list(dict.fromkeys(keys))


class SignedUpdater:
    def __init__(
        self,
        *,
        current_version: str,
        install_dir: Path,
        data_dir: Path,
        db_path: Path,
        public_keys: Sequence[str],
        key_source: str = "env",
        policy: str = "manual",
        repo: str = RELEASE_REPO,
        http_get: Optional[HttpGet] = None,
        download: Optional[Downloader] = None,
        stop_command: Optional[Sequence[str]] = None,
        start_command: Optional[Sequence[str]] = None,
        restart_command: Optional[Sequence[str]] = None,
        health_url: str = "",
        health_timeout: float = 60.0,
        poll_interval: float = 1.0,
        grace_seconds: float = 30.0,
        runner: Optional[Callable[[Sequence[str], Path], Tuple[int, str]]] = None,
        prober: Optional[Callable[[str, str, float], Tuple[bool, str]]] = None,
        clock: Optional[Callable[[], float]] = None,
        spawn: Optional[MaxSpawner] = None,
        resume_url: str = "",
    ) -> None:
        self.current_version = str(current_version)
        self.install_dir = Path(os.path.abspath(str(install_dir)))
        self.data_dir = Path(data_dir)
        self.db_path = Path(db_path)
        self.public_keys = [str(key) for key in public_keys]
        self.key_source = str(key_source)
        self.policy = str(policy or "manual")
        if self.policy not in POLICIES:
            raise UpdateError("update_policy_invalid", f"未知更新策略：{self.policy!r}", status_code=503)
        self.repo = str(repo or RELEASE_REPO)
        self.http_get: HttpGet = http_get or httpx_get
        self.download: Downloader = download or httpx_download
        self.stop_command = [str(part) for part in (stop_command or [])]
        self.start_command = [str(part) for part in (start_command or [])]
        self.restart_command = [str(part) for part in (restart_command or [])]
        self.health_url = str(health_url or "")
        self.health_timeout = float(health_timeout)
        self.poll_interval = float(poll_interval)
        self.grace_seconds = float(grace_seconds)
        self.runner = runner
        self.prober = prober
        self._clock = clock or time.time
        self._spawn = spawn
        self.resume_url = str(resume_url or "")
        self.layout = DeploymentLayout(self.install_dir)
        self.journal = JournalStore(journal_path_for(self.install_dir))
        self.last_check: Dict[str, Any] = {"state": "never"}
        self.last_prepared: Dict[str, Any] = {"state": "never"}
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------- wiring
    @classmethod
    def from_settings(cls, settings: Any, **overrides: Any) -> "SignedUpdater":
        from app.version import APP_VERSION

        raw_key = str(getattr(settings, "studio_update_pubkey", "") or "")
        if raw_key:
            public_keys = _split_keys(raw_key)
            key_source = "env"
        else:
            public_keys, key_source = trusted_public_keys()
        install = (
            getattr(settings, "studio_update_install_dir", "")
            or getattr(settings, "update_install_dir", "")
            or str(Path(__file__).resolve().parents[2])
        )
        policy = str(getattr(settings, "studio_auto_update", "manual") or "manual")
        stop_command = list(getattr(settings, "studio_update_stop_command", []) or [])
        start_command = list(getattr(settings, "studio_update_start_command", []) or [])
        restart_command = list(
            getattr(settings, "studio_update_restart_command", []) or getattr(settings, "update_restart_command", []) or []
        )
        health_url = str(getattr(settings, "studio_update_health_url", "") or "")
        host = str(getattr(settings, "host", "127.0.0.1") or "127.0.0.1")
        probe_host = host if host.strip("[]") in {"127.0.0.1", "::1", "localhost"} else "127.0.0.1"
        port = int(getattr(settings, "port", 8765) or 8765)
        if not health_url:
            health_url = f"http://{probe_host}:{port}/healthz"
        return cls(
            current_version=str(getattr(settings, "version", "") or APP_VERSION),
            install_dir=Path(install),
            data_dir=Path(settings.data_dir),
            db_path=Path(getattr(settings, "db_file", Path(settings.data_dir) / "studio.db")),
            public_keys=public_keys,
            key_source=key_source,
            policy=policy,
            stop_command=stop_command,
            start_command=start_command,
            restart_command=restart_command,
            health_url=health_url,
            health_timeout=float(getattr(settings, "studio_update_health_timeout", 60.0) or 60.0),
            poll_interval=float(getattr(settings, "studio_update_poll_interval", 1.0) or 1.0),
            grace_seconds=float(getattr(settings, "studio_update_grace_seconds", 30.0) or 30.0),
            resume_url=f"http://{probe_host}:{port}/api/admin/ops/update/resume",
            **overrides,
        )

    @property
    def effective_start(self) -> List[str]:
        return list(self.start_command or self.restart_command)

    @property
    def enabled(self) -> bool:
        return bool(self.public_keys)

    def status(self) -> Dict[str, Any]:
        entry = self.journal.read()
        phase = str((entry or {}).get("phase") or "")
        return {
            "ok": True,
            "enabled": self.enabled,
            "current": self.current_version,
            "policy": self.policy,
            "key_source": self.key_source,
            "keys": len(self.public_keys),
            "key_fingerprints": key_fingerprints(self.public_keys),
            "install_dir": str(self.install_dir),
            "layout": self.layout.status(),
            "health_url": self.health_url,
            "commands": {
                "stop": bool(self.stop_command),
                "start": bool(self.effective_start),
                "restart": bool(self.restart_command),
            },
            "ready_to_apply": bool(
                self.enabled
                and self.stop_command
                and self.effective_start
                and self.health_url
                and self.layout.state() in ("real", "managed")
            ),
            "journal": entry,
            "journal_phase": phase,
            "journal_pending": bool(phase and phase not in TERMINAL_PHASES),
            "last_check": dict(self.last_check),
            "last_prepared": dict(self.last_prepared),
        }

    def _require_ready(self) -> None:
        if not self.public_keys:
            raise UpdateError(
                "update_pubkey_missing",
                "未配置内置更新公钥或 POPOPX_STUDIO_UPDATE_PUBKEY",
                status_code=503,
            )

    def preflight(self) -> None:
        self._require_ready()
        state = self.layout.state()
        if state == "missing":
            raise UpdateError("install_dir_missing", f"安装目录不存在：{self.install_dir}", status_code=503)
        if state == "real" and (self.install_dir / ".git").exists():
            raise UpdateError(
                "install_dir_is_repository",
                "安装目录是 git 工作树；在线更新只接管发行包目录",
                status_code=409,
            )
        if not self.stop_command or not self.effective_start:
            raise UpdateError(
                "rollout_commands_missing",
                "在线更新需要 POPOPX_STUDIO_UPDATE_STOP_COMMAND 与 START_COMMAND",
                status_code=409,
            )
        if not self.health_url:
            raise UpdateError("health_url_missing", "未配置健康探测 URL", status_code=409)
        netloc = self.health_url.split("://", 1)[-1].split("/", 1)[0]
        host = netloc.rsplit(":", 1)[0] if ":" in netloc and not netloc.endswith("]") else netloc
        if host.strip("[]") not in {"127.0.0.1", "::1", "localhost"}:
            raise UpdateError("health_url_not_loopback", "健康探测只允许 loopback 地址", status_code=409)

    # ------------------------------------------------------------- network
    async def _release_assets(self) -> Dict[str, Any]:
        url = f"https://api.github.com/repos/{self.repo}/releases/latest"
        status, body = await fetch_following(
            self.http_get,
            url,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "popopx-bot-studio-updater/1.0"},
        )
        if status != 200:
            raise UpdateError("release_lookup_failed", f"GitHub 返回 HTTP {status}", status_code=502)
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise UpdateError("release_lookup_failed", "发行接口返回非 JSON", status_code=502) from None
        tag = str(payload.get("tag_name") or "")
        if not tag.startswith("v"):
            raise UpdateError("release_lookup_failed", "release 缺少合法 tag_name", status_code=502)
        version = tag[1:]
        from app.auto_update import parse_version

        parse_version(version)
        assets: Dict[str, str] = {}
        for asset in payload.get("assets") or []:
            if not isinstance(asset, Mapping):
                continue
            name = str(asset.get("name") or "")
            url_value = str(asset.get("browser_download_url") or "")
            if name and url_value:
                assets[name] = validate_remote_url(url_value)
        return {"version": version, "tag": tag, "assets": assets}

    async def _fetch_asset(self, assets: Mapping[str, str], name: str, *, max_bytes: int = MAX_JSON_BYTES) -> bytes:
        if name not in assets:
            raise UpdateError("asset_missing", f"Release 缺少资产：{name}", status_code=502)
        status, body = await fetch_following(self.http_get, assets[name], max_bytes=max_bytes)
        if status != 200:
            raise UpdateError("asset_fetch_failed", f"{name} 返回 HTTP {status}", status_code=502)
        return body

    async def _inspect(self) -> Tuple[Dict[str, Any], Dict[str, Any], ReleaseManifest, str]:
        self._require_ready()
        release = await self._release_assets()
        version = str(release["version"])
        assets: Mapping[str, str] = release["assets"]
        archive_name = f"popopx-bot-studio-{version}.tar.gz"
        required = (
            archive_name,
            SUMS_ASSET,
            SUMS_SIG_ASSET,
            BUILD_MANIFEST_ASSET,
            RELEASE_MANIFEST_ASSET,
            RELEASE_MANIFEST_SIG_ASSET,
        )
        for name in required:
            if name not in assets:
                raise UpdateError("asset_missing", f"Release 缺少资产：{name}", status_code=502)
        sums_bytes = await self._fetch_asset(assets, SUMS_ASSET)
        sums_sig = (await self._fetch_asset(assets, SUMS_SIG_ASSET, max_bytes=4096)).decode("ascii", "replace")
        if not verify_detached(self.public_keys, sums_bytes, sums_sig):
            raise UpdateError("sums_signature_invalid", "SHA256SUMS.txt 的 Ed25519 签名验证失败", status_code=502)
        sums = parse_sums(sums_bytes.decode("utf-8", "replace"), (archive_name, BUILD_MANIFEST_ASSET))
        manifest_bytes = await self._fetch_asset(assets, RELEASE_MANIFEST_ASSET)
        manifest_sig = (await self._fetch_asset(assets, RELEASE_MANIFEST_SIG_ASSET, max_bytes=4096)).decode("ascii", "replace")
        if not verify_release_manifest(self.public_keys, manifest_bytes, manifest_sig):
            raise UpdateError("release_manifest_signature_invalid", "release-manifest.json 的 Ed25519 签名验证失败", status_code=502)
        manifest = parse_release_manifest(
            manifest_bytes,
            expected_version=version,
            expected_tarball=archive_name,
            current_version=self.current_version,
        )
        if manifest.tarball_sha256 != sums[archive_name]:
            raise UpdateError(
                "release_manifest_mismatch",
                "release-manifest 的 tarball_sha256 与 SHA256SUMS 不一致",
                status_code=502,
            )
        build_bytes = await self._fetch_asset(assets, BUILD_MANIFEST_ASSET)
        if hashlib.sha256(build_bytes).hexdigest() != sums[BUILD_MANIFEST_ASSET]:
            raise UpdateError("manifest_hash_mismatch", "BUILD-MANIFEST.json 摘要与清单不符", status_code=502)
        try:
            build_manifest = json.loads(build_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise UpdateError("manifest_invalid", "BUILD-MANIFEST.json 不是 JSON", status_code=502) from None
        if not isinstance(build_manifest, Mapping) or build_manifest.get("schema") != "popopx.release.manifest.v1":
            raise UpdateError("manifest_invalid", "BUILD-MANIFEST schema 不匹配", status_code=502)
        if (
            str(build_manifest.get("version")) != version
            or str(build_manifest.get("name")) != f"popopx-bot-studio-{version}"
        ):
            raise UpdateError("manifest_invalid", "BUILD-MANIFEST 的 version/name 与 tag 不一致", status_code=502)
        decision = policy_allows(self.policy, self.current_version, manifest)
        result = {
            "ok": True,
            "state": "checked",
            "checked_at_ms": int(self._clock() * 1000),
            "current": self.current_version,
            "latest": version,
            "update_available": compare_versions(version, self.current_version) > 0,
            "policy": self.policy,
            "decision": decision,
            "security": manifest.security,
            "channel": manifest.channel,
            "manifest": manifest_summary(manifest),
            "assets": {
                "archive": archive_name,
                "archive_sha256": sums[archive_name],
                "archive_signature": bool(assets.get(archive_name + ".sig")),
                "manifest_signature": True,
                "sums_signature": True,
                "build_manifest_verified": True,
            },
            "signatures": {
                "algorithm": "Ed25519",
                "keys": key_fingerprints(self.public_keys),
                "key_source": self.key_source,
            },
        }
        self.last_check = dict(result)
        return release, result, manifest, archive_name

    async def check(self) -> Dict[str, Any]:
        try:
            _release, result, _manifest, _archive = await self._inspect()
            return result
        except UpdateError as exc:
            self.last_check = {
                "state": "error",
                "checked_at_ms": int(self._clock() * 1000),
                "error": exc.code,
                "detail": exc.detail,
            }
            raise

    async def prepare(self) -> Dict[str, Any]:
        self.preflight()
        release, check, manifest, archive_name = await self._inspect()
        version = str(release["version"])
        if compare_versions(version, self.current_version) <= 0:
            result = {
                "ok": True,
                "state": "up_to_date",
                "current": self.current_version,
                "latest": version,
                "check": check,
            }
            self.last_prepared = dict(result)
            return result
        assets: Mapping[str, str] = release["assets"]
        self.layout.ensure_dirs()
        staging = Path(tempfile.mkdtemp(prefix=".staging-", dir=str(self.layout.releases_dir)))
        try:
            archive_path = staging / archive_name
            current = validate_remote_url(assets[archive_name])
            hops = 0
            while True:
                status, location = await self.download(current, archive_path, MAX_ARCHIVE_BYTES)
                if 300 <= status < 400:
                    hops += 1
                    if hops > 4:
                        raise UpdateError("redirect_limit", "归档重定向超过 4 跳", status_code=502)
                    current = validate_remote_url(location)
                    continue
                if status != 200:
                    raise UpdateError("asset_fetch_failed", f"归档下载返回 HTTP {status}", status_code=502)
                break
            archive_sha, archive_bytes = sha256_file(archive_path)
            if archive_sha != manifest.tarball_sha256:
                raise UpdateError("archive_hash_mismatch", "归档 SHA-256 与签名清单不符", status_code=502)
            archive_sig_url = assets.get(archive_name + ".sig", "")
            if archive_sig_url:
                archive_sig = (await self._fetch_asset(assets, archive_name + ".sig", max_bytes=4096)).decode("ascii", "replace")
                if not verify_detached(self.public_keys, archive_path.read_bytes(), archive_sig):
                    raise UpdateError("archive_signature_invalid", "归档 detached 签名验证失败", status_code=502)
            extracted, extracted_bytes = safe_extract_archive(archive_path, version, staging)
            staged = self.layout.stage(extracted, version)
            result = {
                "ok": True,
                "state": "prepared",
                "version": version,
                "staged_dir": str(staged),
                "archive_sha256": archive_sha,
                "archive_bytes": archive_bytes,
                "extracted_bytes": extracted_bytes,
                "manifest": manifest_summary(manifest),
                "check": check,
            }
            self.last_prepared = dict(result)
            return result
        finally:
            shutil.rmtree(staging, ignore_errors=True)

    # --------------------------------------------------------------- backup
    def backup_for_update(self, version: str) -> Dict[str, Any]:
        db_after = self.layout.resolve_after_bootstrap(self.db_path)
        backup = db_after.with_name(db_after.name + f".pre-update-{version}.bak")
        if backup.exists():
            integrity = check_integrity(backup)
            if integrity != "ok":
                raise UpdateError("backup_invalid", f"既有备份完整性失败：{integrity[:200]}", status_code=500)
            stat = backup.stat()
            return {"path": str(backup), "reused": True, "bytes": stat.st_size, "integrity": "ok"}
        info = backup_database(db_after, backup)
        os.chmod(backup, 0o600)
        integrity = str(info.get("integrity") or "")
        if integrity != "ok":
            raise UpdateError("backup_invalid", "更新前备份 integrity_check 未通过", status_code=500)
        return {"path": str(backup), "reused": False, "bytes": int(info.get("bytes") or 0), "integrity": integrity}

    # -------------------------------------------------------------- drain
    async def _drain(
        self,
        worker: Any,
        workflows_active: Optional[Callable[[], int]],
        grace: Optional[float],
    ) -> Dict[str, Any]:
        timeout = self.grace_seconds if grace is None else float(grace)
        drain = await worker.enter_drain_mode(timeout=timeout)
        if not drain.get("drained") or int(drain.get("active", 0) or 0) > 0:
            worker.resume_claims()
            raise UpdateError(
                "drain_timeout",
                f"仍有 {int(drain.get('active', 0) or 0)} 个活跃租约，未进入切换",
                status_code=409,
            )
        deadline = time.monotonic() + max(0.0, timeout)
        active_runs = int(workflows_active() if workflows_active else 0)
        while active_runs > 0 and time.monotonic() < deadline:
            await asyncio.sleep(min(0.5, self.poll_interval))
            active_runs = int(workflows_active() if workflows_active else 0)
        if active_runs > 0:
            worker.resume_claims()
            raise UpdateError(
                "workflows_active",
                f"仍有 {active_runs} 个运行中的工作流，拒绝中断",
                status_code=409,
            )
        return {"drain": drain, "active_workflows": active_runs}

    # --------------------------------------------------------------- apply
    def write_prepared_journal(
        self,
        prepared: Mapping[str, Any],
        *,
        trace_id: str,
        actor: str,
        drain: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        payload = self._journal_payload(
            trace_id=trace_id,
            actor=actor,
            version=str(prepared["version"]),
            manifest=prepared.get("manifest") or {},
            archive_sha256=str(prepared.get("archive_sha256") or ""),
            prepared_dir=str(prepared.get("staged_dir") or ""),
        )
        return self.journal.write({**payload, "phase": "prepared", "drain": dict(drain or {})})

    def rollout_controller(self) -> RolloutController:
        from .rollout import _default_resume_hook, default_command_runner, http_health_probe

        entry = self.journal.read() or {}
        if not entry:
            raise UpdateError("journal_missing", "没有可执行的更新 journal", status_code=409)
        token = str(os.environ.get("STUDIO_ADMIN_TOKEN") or "")
        return RolloutController(
            layout=self.layout,
            journal=self.journal,
            db_path=Path(entry.get("db_path") or ""),
            backup_path=Path(entry.get("backup_path") or ""),
            from_version=str(entry.get("from_version") or ""),
            to_version=str(entry.get("to_version") or ""),
            stop_command=list(entry.get("stop_command") or []),
            start_command=list(entry.get("start_command") or []),
            health_url=str(entry.get("health_url") or ""),
            health_timeout=float(entry.get("health_timeout") or self.health_timeout),
            poll_interval=float(entry.get("poll_interval") or self.poll_interval),
            runner=self.runner or default_command_runner,
            prober=self.prober or http_health_probe,
            resume_hook=_default_resume_hook(self.resume_url, token) if self.resume_url else None,
            journal_payload={"trace_id": str(entry.get("trace_id") or ""), "actor": str(entry.get("actor") or "cli")},
        )

    def _spawn_rollout(self, args: List[str], studio_dir: Path, extra_env: Dict[str, str]) -> Any:
        if self._spawn is not None:
            return self._spawn(args, studio_dir, extra_env)
        env = dict(os.environ)
        env.update(extra_env)
        env["PYTHONPATH"] = str(studio_dir) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        return subprocess.Popen(
            [sys.executable, "-m", "updater.rollout", *args],
            cwd=str(studio_dir),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )

    def _journal_payload(
        self,
        *,
        trace_id: str,
        actor: str,
        version: str,
        manifest: Mapping[str, Any],
        archive_sha256: str,
        prepared_dir: str,
    ) -> Dict[str, Any]:
        db_after = self.layout.resolve_after_bootstrap(self.db_path)
        backup_after = db_after.with_name(db_after.name + f".pre-update-{version}.bak")
        return {
            "kind": "signed-online-update",
            "trace_id": trace_id,
            "actor": actor,
            "install_dir": str(self.install_dir),
            "from_version": self.current_version,
            "to_version": version,
            "db_path": str(db_after),
            "backup_path": str(backup_after),
            "stop_command": list(self.stop_command),
            "start_command": self.effective_start,
            "health_url": self.health_url,
            "health_timeout": self.health_timeout,
            "poll_interval": self.poll_interval,
            "resume_url": self.resume_url,
            "archive_sha256": archive_sha256,
            "prepared_dir": prepared_dir,
            "manifest": dict(manifest),
            "policy": self.policy,
        }

    async def apply_from_service(
        self,
        *,
        worker: Any,
        workflows_active: Optional[Callable[[], int]] = None,
        actor: str = "admin",
        trace_id: str = "",
        grace: Optional[float] = None,
    ) -> Dict[str, Any]:
        async with self._lock:
            self.preflight()
            existing = self.journal.read() or {}
            if existing and str(existing.get("phase")) not in TERMINAL_PHASES:
                raise UpdateError(
                    "update_in_progress",
                    f"已有进行中的更新：{existing.get('phase')}",
                    status_code=409,
                )
            trace = str(trace_id or ("upd-" + secrets.token_hex(8)))[:64]
            prepared = await self.prepare()
            if prepared.get("state") == "up_to_date":
                return {**prepared, "trace_id": trace}
            drained = await self._drain(worker, workflows_active, grace)
            payload = self._journal_payload(
                trace_id=trace,
                actor=actor,
                version=str(prepared["version"]),
                manifest=prepared["manifest"],
                archive_sha256=str(prepared["archive_sha256"]),
                prepared_dir=str(prepared["staged_dir"]),
            )
            self.journal.write({**payload, "phase": "prepared", "drain": drained})
            try:
                self._spawn_rollout(
                    ["--journal", str(self.journal.path), "--action", "update", "--delay", "0.75"],
                    Path(__file__).resolve().parents[1],
                    {"STUDIO_ADMIN_TOKEN": os.environ.get("STUDIO_ADMIN_TOKEN", "")},
                )
            except Exception as exc:  # noqa: BLE001 - 启动失败必须恢复认领
                worker.resume_claims()
                self.journal.write({**payload, "phase": "failed", "stage": "spawn", "detail": exc.__class__.__name__})
                raise UpdateError("rollout_spawn_failed", f"无法启动切换进程：{exc.__class__.__name__}", status_code=500) from None
            return {
                "ok": True,
                "state": "scheduled",
                "trace_id": trace,
                "from": self.current_version,
                "to": prepared["version"],
                "journal": str(self.journal.path),
                "drain": drained,
                "prepared": prepared,
            }

    async def rollback_from_service(
        self,
        *,
        worker: Any,
        workflows_active: Optional[Callable[[], int]] = None,
        actor: str = "admin",
        trace_id: str = "",
        grace: Optional[float] = None,
    ) -> Dict[str, Any]:
        async with self._lock:
            self.preflight()
            existing = self.journal.read() or {}
            if not existing.get("from_version"):
                raise UpdateError("rollback_no_journal", "没有可回滚的更新记录", status_code=409)
            target = str(existing.get("from_version"))
            if self.layout.active_version() == target:
                raise UpdateError("already_rolled_back", f"当前已经是 {target}", status_code=409)
            if not self.layout.release_dir(target).is_dir():
                raise UpdateError("rollback_target_missing", f"旧版本目录不存在：{target}", status_code=409)
            trace = str(trace_id or existing.get("trace_id") or ("rbk-" + secrets.token_hex(8)))[:64]
            drained = await self._drain(worker, workflows_active, grace)
            payload = {**existing, "trace_id": trace, "actor": actor, "drain": drained}
            self.journal.write({**payload, "phase": "rollback_scheduled"})
            try:
                self._spawn_rollout(
                    ["--journal", str(self.journal.path), "--action", "rollback", "--delay", "0.75"],
                    Path(__file__).resolve().parents[1],
                    {"STUDIO_ADMIN_TOKEN": os.environ.get("STUDIO_ADMIN_TOKEN", "")},
                )
            except Exception as exc:  # noqa: BLE001
                worker.resume_claims()
                self.journal.write({**payload, "phase": "failed", "stage": "spawn_rollback", "detail": exc.__class__.__name__})
                raise UpdateError("rollout_spawn_failed", f"无法启动回滚进程：{exc.__class__.__name__}", status_code=500) from None
            return {
                "ok": True,
                "state": "rollback_scheduled",
                "trace_id": trace,
                "from": self.layout.active_version(),
                "to": target,
                "journal": str(self.journal.path),
                "drain": drained,
            }

    async def auto_cycle(
        self,
        *,
        worker: Any,
        workflows_active: Optional[Callable[[], int]] = None,
    ) -> Dict[str, Any]:
        if self.policy == "manual":
            return {"ok": True, "state": "manual", "policy": self.policy}
        result = await self.check()
        decision = result.get("decision") or {}
        if not decision.get("allowed"):
            return {"ok": True, "state": "skipped", "reason": decision.get("reason"), "check": result}
        if not self.stop_command or not self.effective_start:
            return {"ok": True, "state": "skipped", "reason": "rollout_commands_missing", "check": result}
        return await self.apply_from_service(worker=worker, workflows_active=workflows_active, actor="auto")

    def journal_summary(self) -> Dict[str, Any]:
        entry = self.journal.read() or {}
        return {
            "path": str(self.journal.path),
            "phase": entry.get("phase", ""),
            "trace_id": entry.get("trace_id", ""),
            "from": entry.get("from_version", ""),
            "to": entry.get("to_version", ""),
            "updated_at_ms": entry.get("updated_at_ms"),
            "pending": bool(entry.get("phase") and entry.get("phase") not in TERMINAL_PHASES),
        }

    def recover_on_start(self) -> Dict[str, Any]:
        summary = self.journal_summary()
        if not summary["pending"]:
            return {"ok": True, "pending": False, "journal": summary}
        return {
            "ok": True,
            "pending": True,
            "warning": "检测到未完成的在线更新，请检查 journal 后执行回滚或补完",
            "journal": summary,
        }
