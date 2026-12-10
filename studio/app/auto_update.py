"""签名发行资产校验与目录交换式自更新。

信任链（全部失败即中止、旧版本保持原样）：
1. 发布者用 Ed25519 对 ``SHA256SUMS.txt`` 做 detached 签名；
2. ``SHA256SUMS.txt`` 必须恰好列出归档与 ``BUILD-MANIFEST.json``；
3. 归档的 SHA-256 必须等于清单值，``BUILD-MANIFEST.json`` 的
   ``version``/``name`` 必须与 tag、归档内 ``VERSION`` 一致；
4. 归档按流式安全解包（拒绝链接/设备/绝对路径/``..``/setuid、成员与体积有界）。

应用阶段只做两次同文件系统 rename，保留 ``.env``/``.venv``/``var``/``dist``，
并在旁路写阶段标记；重启失败立即反向回滚。任何异常都保留旧目录，绝不半更新。
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Awaitable, Callable, Dict, List, Mapping, Optional, Tuple
from urllib.parse import urlsplit

from . import pap_crypto

RELEASE_REPO = "popopx-chat/popopx-bot-studio"
ALLOWED_HOSTS = (
    "api.github.com",
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
)
MAX_JSON_BYTES = 256 * 1024
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_MEMBERS = 50_000
MAX_EXTRACTED_BYTES = 1024 * 1024 * 1024
MAX_REDIRECTS = 4
PRESERVED_ENTRIES = (".env", ".venv", "var", "dist")
MARKER_SUFFIX = ".update-marker.json"
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class UpdateError(RuntimeError):
    def __init__(self, code: str, detail: str = "", status_code: int = 400) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


# ----------------------------------------------------------------- semver
def parse_version(text: str) -> Tuple[int, int, int, Tuple[Tuple[int, Any], ...]]:
    value = str(text or "").strip().lstrip("v")
    if not VERSION_RE.match(value):
        raise UpdateError("version_invalid", f"不是合法语义版本：{text!r}")
    core, _, build = value.partition("+")
    base, _, pre = core.partition("-")
    major, minor, patch = (int(part) for part in base.split("."))
    identifiers: List[Tuple[int, Any]] = []
    if pre:
        for part in pre.split("."):
            if part.isdigit():
                identifiers.append((0, int(part)))
            else:
                identifiers.append((1, part))
    return major, minor, patch, tuple(identifiers)


def version_key(text: str) -> Tuple[Any, ...]:
    major, minor, patch, pre = parse_version(text)
    # 预发布低于同版号正式版：无 pre 用 (1,) 垫高。
    return (major, minor, patch, (1,) if not pre else (0, pre))


def compare_versions(left: str, right: str) -> int:
    a, b = version_key(left), version_key(right)
    return (a > b) - (a < b)


# ----------------------------------------------------------------- helpers
def sha256_file(path: Path, *, limit: int = MAX_ARCHIVE_BYTES) -> Tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise UpdateError("asset_too_large", f"{path.name} 超过体积上限", status_code=413)
            digest.update(chunk)
    return digest.hexdigest(), total


def parse_sums(text: str, expected_names: Tuple[str, ...]) -> Dict[str, str]:
    entries: Dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            raise UpdateError("sums_invalid", "SHA256SUMS 行格式不合法")
        digest, name = parts[0].lower(), parts[1].lstrip("*")
        if not SHA256_RE.match(digest):
            raise UpdateError("sums_invalid", f"摘要不是 64 位小写十六进制：{name}")
        if "/" in name or "\\" in name or name in {".", ".."}:
            raise UpdateError("sums_invalid", f"清单含路径：{name}")
        if name in entries:
            raise UpdateError("sums_invalid", f"清单重复条目：{name}")
        entries[name] = digest
    if set(entries) != set(expected_names):
        raise UpdateError(
            "sums_incomplete",
            "清单集合必须恰好是 %s，实际 %s" % (", ".join(expected_names), ", ".join(sorted(entries))),
        )
    return entries


def verify_detached(public_keys: List[str], data: bytes, signature_text: str) -> bool:
    try:
        raw = pap_crypto.b64url_decode(str(signature_text or "").strip())
    except Exception:  # noqa: BLE001 - 形状错误一律验签失败
        raw = None
    if raw is None or len(raw) != pap_crypto.PAP_SIGNATURE_BYTES:
        return False
    signature = pap_crypto.b64url_encode(raw)
    return any(pap_crypto.key_shape_ok(key) and pap_crypto.verify_message(key, signature, data) for key in public_keys)


def validate_remote_url(url: str) -> str:
    value = str(url or "").strip()
    if any(char.isspace() or ord(char) < 33 or ord(char) == 127 for char in value):
        raise UpdateError("url_invalid", "URL 含空白或控制字符")
    parts = urlsplit(value)
    if parts.scheme != "https":
        raise UpdateError("url_invalid", "发行资产只允许 https")
    host = (parts.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise UpdateError("url_invalid", f"主机不在白名单：{host or '(空)'}")
    if parts.username or parts.password or parts.fragment:
        raise UpdateError("url_invalid", "URL 不允许 userinfo/fragment")
    try:
        port = parts.port
    except ValueError:
        raise UpdateError("url_invalid", "URL 端口不合法") from None
    if port not in (None, 443):
        raise UpdateError("url_invalid", "发行资产只允许 443")
    return value


# ---------------------------------------------------------------- transport
HttpGet = Callable[[str, Dict[str, str], int], Awaitable[Tuple[int, Dict[str, str], bytes]]]


async def httpx_get(url: str, headers: Dict[str, str], max_bytes: int) -> Tuple[int, Dict[str, str], bytes]:
    import httpx

    async with httpx.AsyncClient(timeout=30.0, trust_env=False, follow_redirects=False) as client:
        response = await client.get(url, headers=headers)
        if 300 <= response.status_code < 400:
            location = response.headers.get("location", "")
            return int(response.status_code), {"location": location}, b""
        if len(response.content) > max_bytes:
            raise UpdateError("response_too_large", "发行接口响应超过上限", status_code=502)
        return int(response.status_code), {key.lower(): value for key, value in response.headers.items()}, response.content


async def fetch_following(get: HttpGet, url: str, *, headers: Optional[Dict[str, str]] = None, max_bytes: int = MAX_JSON_BYTES) -> Tuple[int, bytes]:
    """手动跟随 ≤4 跳，每一跳都过白名单；不解压、不落盘。"""
    current = validate_remote_url(url)
    for _ in range(MAX_REDIRECTS + 1):
        status, response_headers, body = await get(current, dict(headers or {}), max_bytes)
        if 300 <= status < 400:
            location = str(response_headers.get("location") or response_headers.get("Location") or "")
            if not location:
                raise UpdateError("redirect_invalid", "重定向缺少 Location", status_code=502)
            current = validate_remote_url(location)
            continue
        return status, body
    raise UpdateError("redirect_limit", "重定向超过 4 跳", status_code=502)


# --------------------------------------------------------------- structures
@dataclass
class PreparedUpdate:
    version: str
    staged_dir: Path
    archive_sha256: str
    extracted_bytes: int


RestartRunner = Callable[[List[str], Path], Tuple[int, str]]
Downloader = Callable[[str, Path, int], Awaitable[Tuple[int, str]]]


async def httpx_download(url: str, path: Path, max_bytes: int) -> Tuple[int, str]:
    """流式落盘，超限即中止；返回 (status, redirect_location)。"""
    import httpx

    async with httpx.AsyncClient(timeout=60.0, trust_env=False, follow_redirects=False) as client:
        async with client.stream("GET", url, headers={"User-Agent": "popopx-bot-studio-updater/1.0"}) as response:
            if 300 <= response.status_code < 400:
                return int(response.status_code), response.headers.get("location", "")
            if response.status_code != 200:
                return int(response.status_code), ""
            total = 0
            with open(path, "wb") as out:
                async for chunk in response.aiter_bytes(1024 * 1024):
                    total += len(chunk)
                    if total > max_bytes:
                        raise UpdateError("asset_too_large", "归档超过体积上限", status_code=413)
                    out.write(chunk)
            return int(response.status_code), ""


def default_restart_runner(argv: List[str], cwd: Path) -> Tuple[int, str]:
    try:
        completed = subprocess.run(
            list(argv),
            cwd=str(cwd),
            timeout=30,
            capture_output=True,
            text=True,
            env=dict(os.environ, POPOPX_UPDATE_RESTART="1"),
        )
    except subprocess.TimeoutExpired:
        return 124, "重启命令 30 秒未退出"
    except OSError as exc:
        return 127, f"重启命令无法执行：{exc.__class__.__name__}"
    detail = (completed.stdout or "") + (completed.stderr or "")
    return int(completed.returncode), detail[-1024:]


class AutoUpdater:
    def __init__(
        self,
        *,
        current_version: str,
        install_dir: Path,
        data_dir: Path,
        public_keys: List[str],
        repo: str = RELEASE_REPO,
        http_get: Optional[HttpGet] = None,
        download: Optional[Downloader] = None,
        restart_runner: Optional[RestartRunner] = None,
        restart_command: Optional[List[str]] = None,
        clock: Optional[Callable[[], float]] = None,
        enabled: bool = True,
    ) -> None:
        self.current_version = str(current_version)
        self.install_dir = Path(install_dir)
        self.data_dir = Path(data_dir)
        self.public_keys = [key for key in public_keys if key]
        self.repo = repo
        self.http_get: HttpGet = http_get or httpx_get
        self.download: Downloader = download or httpx_download
        self.restart_runner: RestartRunner = restart_runner or default_restart_runner
        self.restart_command = [str(part) for part in (restart_command or [])]
        self._clock = clock or time.time
        self.enabled = bool(enabled)
        self.last_check: Dict[str, Any] = {"state": "never"}

    @classmethod
    def from_settings(cls, settings: Any, **overrides: Any) -> "AutoUpdater":
        from .version import APP_VERSION

        keys = [part.strip() for part in str(getattr(settings, "update_pubkey", "") or "").split(",") if part.strip()]
        install = getattr(settings, "update_install_dir", "") or str(Path(__file__).resolve().parents[2])
        return cls(
            current_version=str(getattr(settings, "version", "") or APP_VERSION),
            install_dir=Path(install),
            data_dir=Path(settings.data_dir),
            public_keys=keys,
            restart_command=list(getattr(settings, "update_restart_command", []) or []),
            enabled=bool(getattr(settings, "update_enabled", False)),
            **overrides,
        )

    def status(self) -> Dict[str, Any]:
        marker = self._read_marker()
        return {
            "ok": True,
            "enabled": self.enabled,
            "current": self.current_version,
            "install_dir": str(self.install_dir),
            "restart_configured": bool(self.restart_command),
            "keys": len(self.public_keys),
            "last_check": dict(self.last_check),
            "pending_marker": marker,
        }

    # ------------------------------------------------------------- network
    def _require_ready(self) -> None:
        if not self.enabled:
            raise UpdateError("update_disabled", "UPDATE_ENABLED=0", status_code=503)
        if not self.public_keys:
            raise UpdateError("update_pubkey_missing", "未配置 UPDATE_PUBKEY", status_code=503)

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

    async def check(self) -> Dict[str, Any]:
        self._require_ready()
        release = await self._release_assets()
        version = str(release["version"])
        assets: Dict[str, str] = release["assets"]
        archive_name = f"popopx-bot-studio-{version}.tar.gz"
        sums_name = "SHA256SUMS.txt"
        sig_name = "SHA256SUMS.txt.sig"
        manifest_name = "BUILD-MANIFEST.json"
        for required in (archive_name, sums_name, sig_name, manifest_name):
            if required not in assets:
                raise UpdateError("asset_missing", f"Release 缺少资产：{required}", status_code=502)
        sums_bytes = await self._fetch_asset(assets, sums_name)
        sig_text = (await self._fetch_asset(assets, sig_name, max_bytes=4096)).decode("ascii", "replace")
        if not verify_detached(self.public_keys, sums_bytes, sig_text):
            raise UpdateError("sums_signature_invalid", "SHA256SUMS.txt 的 detached 签名验证失败", status_code=502)
        sums = parse_sums(sums_bytes.decode("utf-8", "replace"), (archive_name, manifest_name))
        manifest_bytes = await self._fetch_asset(assets, manifest_name)
        if hashlib.sha256(manifest_bytes).hexdigest() != sums[manifest_name]:
            raise UpdateError("manifest_hash_mismatch", "BUILD-MANIFEST.json 摘要与清单不符", status_code=502)
        try:
            manifest = json.loads(manifest_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise UpdateError("manifest_invalid", "BUILD-MANIFEST.json 不是 JSON", status_code=502) from None
        if not isinstance(manifest, Mapping) or manifest.get("schema") != "popopx.release.manifest.v1":
            raise UpdateError("manifest_invalid", "manifest schema 不匹配", status_code=502)
        if str(manifest.get("version")) != version or str(manifest.get("name")) != f"popopx-bot-studio-{version}":
            raise UpdateError("manifest_invalid", "manifest 的 version/name 与 tag 不一致", status_code=502)
        optional_archive_sig = assets.get(archive_name + ".sig", "")
        result = {
            "ok": True,
            "state": "checked",
            "checked_at_ms": int(self._clock() * 1000),
            "current": self.current_version,
            "latest": version,
            "update_available": compare_versions(version, self.current_version) > 0,
            "assets": {
                "archive": archive_name,
                "archive_sha256": sums[archive_name],
                "archive_signature": bool(optional_archive_sig),
                "manifest_verified": True,
                "sums_verified": True,
            },
        }
        self.last_check = dict(result)
        return result

    # ------------------------------------------------------------ download
    async def prepare(self) -> Dict[str, Any]:
        """检查 → 下载到 staging → 验签/摘要/安全解包；失败不触碰运行目录。"""
        self._require_ready()
        release = await self._release_assets()
        version = str(release["version"])
        if compare_versions(version, self.current_version) <= 0:
            return {"ok": True, "state": "up_to_date", "current": self.current_version, "latest": version}
        check = await self.check()
        assets: Dict[str, str] = release["assets"]
        archive_name = f"popopx-bot-studio-{version}.tar.gz"
        sums = parse_sums(
            (await self._fetch_asset(assets, "SHA256SUMS.txt")).decode("utf-8", "replace"),
            (archive_name, "BUILD-MANIFEST.json"),
        )
        archive_sha = sums[archive_name]
        signature_text = ""
        archive_sig_url = assets.get(archive_name + ".sig")
        if archive_sig_url:
            signature_text = (await self._fetch_asset(assets, archive_name + ".sig", max_bytes=4096)).decode("ascii", "replace")
        prepared = await self._download_and_extract(
            assets[archive_name], version, archive_sha, archive_sig_url if archive_sig_url else "", signature_text
        )
        return {
            "ok": True,
            "state": "prepared",
            "check": check,
            "version": prepared.version,
            "staged_dir": str(prepared.staged_dir),
            "archive_sha256": prepared.archive_sha256,
            "extracted_bytes": prepared.extracted_bytes,
        }

    async def _download_and_extract(
        self,
        url: str,
        version: str,
        expected_sha: str,
        archive_sig_url: str,
        archive_sig_text: str,
    ) -> PreparedUpdate:
        parent = self.install_dir.parent
        staging_root = Path(tempfile.mkdtemp(prefix=f".{self.install_dir.name}.staged-", dir=str(parent)))
        try:
            archive_path = staging_root / "release.tar.gz"
            current = validate_remote_url(url)
            hops = 0
            while True:
                status, location = await self.download(current, archive_path, MAX_ARCHIVE_BYTES)
                if 300 <= status < 400:
                    hops += 1
                    if hops > MAX_REDIRECTS:
                        raise UpdateError("redirect_limit", "归档重定向超过 4 跳", status_code=502)
                    current = validate_remote_url(location)
                    continue
                if status != 200:
                    raise UpdateError("asset_fetch_failed", f"归档下载返回 HTTP {status}", status_code=502)
                break
            archive_sha, _ = sha256_file(archive_path)
            if archive_sha != expected_sha:
                raise UpdateError("archive_hash_mismatch", "归档 SHA-256 与签名清单不符", status_code=502)
            if archive_sig_url:
                if not verify_detached(self.public_keys, archive_path.read_bytes(), archive_sig_text):
                    raise UpdateError("archive_signature_invalid", "归档 detached 签名验证失败", status_code=502)
            extracted, extracted_bytes = self._safe_extract(archive_path, version, staging_root)
            return PreparedUpdate(version=version, staged_dir=extracted, archive_sha256=archive_sha, extracted_bytes=extracted_bytes)
        except BaseException:
            shutil.rmtree(staging_root, ignore_errors=True)
            raise

    def _safe_extract(self, archive_path: Path, version: str, staging_root: Path) -> Tuple[Path, int]:
        expected_prefix = f"popopx-bot-studio-{version}"
        target_root = staging_root / "tree"
        target_root.mkdir(mode=0o700)
        members = 0
        total = 0
        try:
            with tarfile.open(archive_path, mode="r|gz") as archive:
                for member in archive:
                    members += 1
                    if members > MAX_MEMBERS:
                        raise UpdateError("archive_invalid", "归档成员数超过上限", status_code=502)
                    name = member.name.replace("\\", "/").lstrip("./")
                    if not name or name.startswith("/"):
                        raise UpdateError("archive_invalid", f"归档条目路径非法：{member.name}")
                    path = PurePosixPath(name)
                    if any(part in {"", ".", ".."} for part in path.parts):
                        raise UpdateError("archive_invalid", f"归档条目含越权段：{member.name}")
                    if path.parts[0] != expected_prefix:
                        raise UpdateError("archive_invalid", f"归档顶层目录不是 {expected_prefix}/")
                    relative = path.parts[1:]
                    if not relative:
                        if not member.isdir():
                            raise UpdateError("archive_invalid", "归档顶层必须是目录")
                        continue
                    if member.issym() or member.islnk():
                        raise UpdateError("archive_invalid", f"归档不允许链接：{member.name}")
                    if not (member.isdir() or member.isfile()):
                        raise UpdateError("archive_invalid", f"归档不允许特殊条目：{member.name}")
                    destination = target_root.joinpath(*relative)
                    resolved_parent = destination.parent.resolve()
                    if target_root.resolve() not in resolved_parent.parents and resolved_parent != target_root.resolve():
                        raise UpdateError("archive_invalid", f"归档条目越出解包目录：{member.name}")
                    if member.isdir():
                        destination.mkdir(mode=0o755, parents=True, exist_ok=True)
                        continue
                    total += int(member.size)
                    if total > MAX_EXTRACTED_BYTES:
                        raise UpdateError("archive_too_large", "解包体积超过 1 GiB", status_code=413)
                    destination.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
                    source = archive.extractfile(member)
                    if source is None:
                        raise UpdateError("archive_invalid", f"无法读取归档条目：{member.name}")
                    with open(destination, "xb") as out:
                        while True:
                            chunk = source.read(1024 * 1024)
                            if not chunk:
                                break
                            out.write(chunk)
                    mode = (member.mode & 0o777) or 0o644
                    os.chmod(destination, mode)
        except tarfile.TarError as exc:
            raise UpdateError("archive_invalid", f"归档无法解包：{exc.__class__.__name__}", status_code=502) from None
        except UpdateError:
            shutil.rmtree(staging_root, ignore_errors=True)
            raise
        version_file = target_root / "VERSION"
        try:
            archived = version_file.read_text(encoding="utf-8").strip()
        except OSError:
            raise UpdateError("archive_invalid", "归档缺少 VERSION", status_code=502) from None
        if archived != version:
            raise UpdateError("archive_invalid", "归档内 VERSION 与 tag 不一致", status_code=502)
        manifest_path = target_root / "BUILD-MANIFEST.json"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise UpdateError("archive_invalid", "归档缺少可解析的 BUILD-MANIFEST.json", status_code=502) from None
        if not isinstance(manifest, Mapping) or str(manifest.get("version")) != version:
            raise UpdateError("archive_invalid", "归档 manifest 的 version 与 tag 不一致", status_code=502)
        return target_root, total

    # --------------------------------------------------------------- apply
    def _marker_path(self) -> Path:
        return self.install_dir.parent / (self.install_dir.name + MARKER_SUFFIX)

    def _read_marker(self) -> Optional[Dict[str, Any]]:
        try:
            data = json.loads(self._marker_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def _write_marker(self, payload: Mapping[str, Any]) -> None:
        path = self._marker_path()
        tmp = path.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, json.dumps(dict(payload), sort_keys=True).encode("utf-8"))
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, path)

    def _clear_marker(self) -> None:
        try:
            self._marker_path().unlink()
        except FileNotFoundError:
            pass

    def apply(self, staged_dir: Path, version: str) -> Dict[str, Any]:
        """原子交换 + 保留目录迁移 + 重启；失败反向回滚。同步实现，由调用方放线程。"""
        if not re.match(r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$", str(version)):
            raise UpdateError("version_invalid", "目标版本形状不合法")
        staged = Path(staged_dir).resolve()
        install = self.install_dir
        if not install.is_absolute():
            raise UpdateError("install_dir_invalid", "UPDATE_INSTALL_DIR 必须是绝对路径")
        if install.is_symlink():
            raise UpdateError("install_dir_invalid", "运行目录不存在或不是普通目录（拒绝符号链接）")
        install = install.resolve()
        if not install.is_dir():
            raise UpdateError("install_dir_invalid", "运行目录不存在或不是普通目录（拒绝符号链接）")
        if (install / ".git").exists():
            raise UpdateError("install_dir_invalid", "运行目录是 git 工作区，拒绝目录交换式更新")
        try:
            self.data_dir.resolve().relative_to(install)
            data_inside = True
        except (ValueError, OSError):
            data_inside = False
        if data_inside:
            relative = self.data_dir.resolve().relative_to(install)
            if not relative.parts or relative.parts[0] not in PRESERVED_ENTRIES:
                raise UpdateError("install_dir_invalid", "数据目录位于运行目录内且不在保留条目下，拒绝更新")
        if not staged.is_dir() or install.parent not in staged.parents:
            raise UpdateError("staged_invalid", "staging 目录必须位于运行目录的同一父级之下")
        if self._read_marker() is not None:
            raise UpdateError("update_pending", "存在未完成的更新标记，先执行恢复", status_code=409)
        if not self.restart_command:
            raise UpdateError("restart_not_configured", "未配置 UPDATE_RESTART_COMMAND，拒绝无重启的交换", status_code=503)

        try:
            staged_version = (staged / "VERSION").read_text(encoding="utf-8").strip()
        except OSError:
            raise UpdateError("staged_invalid", "staging 缺少 VERSION") from None
        if staged_version != version:
            raise UpdateError("staged_invalid", "staging 的 VERSION 与目标版本不一致")
        staged_entries = {entry.name for entry in staged.iterdir()}
        for name in PRESERVED_ENTRIES:
            if name in staged_entries:
                raise UpdateError("staged_invalid", f"新版本不应包含保留条目：{name}")
        current_entries = {entry.name for entry in install.iterdir()}
        unknown = sorted(current_entries - staged_entries - set(PRESERVED_ENTRIES))
        if unknown:
            raise UpdateError("install_dir_invalid", "运行目录含未知顶层条目：%s" % ", ".join(unknown))

        stamp = time.strftime("%Y%m%d%H%M%S", time.gmtime(self._clock()))
        old_dir = install.parent / f"{install.name}.old-{stamp}"
        failed_dir = install.parent / f"{install.name}.failed-{stamp}"
        marker = {
            "version": version,
            "from_version": self.current_version,
            "install_dir": str(install),
            "staged_dir": str(staged),
            "old_dir": str(old_dir),
            "failed_dir": str(failed_dir),
            "phase": "prepared",
            "started_at_ms": int(self._clock() * 1000),
        }
        self._write_marker(marker)

        preserved = [name for name in PRESERVED_ENTRIES if (install / name).exists()]
        try:
            os.rename(install, old_dir)
        except OSError as exc:
            self._clear_marker()
            raise UpdateError("swap_failed", f"旧目录改名失败：{exc.__class__.__name__}", status_code=500) from None
        marker["phase"] = "swapped_old"
        self._write_marker(marker)

        try:
            for name in preserved:
                os.rename(old_dir / name, staged / name)
            marker["phase"] = "preserved_moved"
            self._write_marker(marker)
            os.rename(staged, install)
        except OSError as exc:
            self._rollback_files(install, old_dir, staged, preserved)
            self._clear_marker()
            raise UpdateError("swap_failed", f"交换失败，已回滚：{exc.__class__.__name__}", status_code=500) from None
        marker["phase"] = "installed_new"
        self._write_marker(marker)

        code, detail = self.restart_runner(list(self.restart_command), install)
        if code != 0:
            marker["phase"] = "restart_failed"
            marker["restart_detail"] = detail[:512]
            self._write_marker(marker)
            try:
                os.rename(install, failed_dir)
            except OSError as exc:
                raise UpdateError(
                    "restart_failed",
                    f"新版本重启失败且无法进入回滚（{exc.__class__.__name__}），标记已保留",
                    status_code=500,
                ) from None
            self._rollback_files(install, old_dir, failed_dir, preserved, source_is_new=True)
            marker["phase"] = "rolled_back"
            self._write_marker(marker)
            rollback_code, rollback_detail = self.restart_runner(list(self.restart_command), install)
            marker["rollback_restart_code"] = rollback_code
            marker["rollback_restart_detail"] = rollback_detail[:512]
            self._write_marker(marker)
            raise UpdateError(
                "restart_failed",
                f"新版本重启失败（code={code}），已回滚旧版本"
                + ("" if rollback_code == 0 else "（旧版本重启也未成功）"),
                status_code=500,
            )
        marker["phase"] = "completed"
        marker["completed_at_ms"] = int(self._clock() * 1000)
        self._write_marker(marker)
        shutil.rmtree(old_dir, ignore_errors=True)
        self._clear_marker()
        return {
            "ok": True,
            "state": "applied",
            "from": self.current_version,
            "to": version,
            "restart_code": code,
            "restart_detail": detail[:512],
        }

    def _rollback_files(
        self,
        install: Path,
        old_dir: Path,
        moved_dir: Path,
        preserved: List[str],
        *,
        source_is_new: bool = False,
    ) -> None:
        """把保留条目搬回旧目录并恢复旧目录名；尽力而为但顺序确定。"""
        if source_is_new:
            # 新树（failed_dir）里带着保留条目：搬回 old_dir，再 old_dir → install。
            for name in preserved:
                source = moved_dir / name
                if source.exists() and not (old_dir / name).exists():
                    os.rename(source, old_dir / name)
            if install.exists():
                raise UpdateError("rollback_failed", "回滚前主目录仍存在", status_code=500)
            os.rename(old_dir, install)
            return
        # 交换尚未完成：install 不存在；把已搬入 staged 的保留条目搬回 old，再恢复。
        for name in preserved:
            source = moved_dir / name
            if source.exists() and not (old_dir / name).exists():
                os.rename(source, old_dir / name)
        if not install.exists() and old_dir.exists():
            os.rename(old_dir, install)
        shutil.rmtree(moved_dir, ignore_errors=True)

    def recover_on_start(self) -> Dict[str, Any]:
        marker = self._read_marker()
        if marker is None:
            return {"ok": True, "state": "none"}
        install = Path(str(marker.get("install_dir") or self.install_dir))
        old_dir = Path(str(marker.get("old_dir") or ""))
        staged = Path(str(marker.get("staged_dir") or ""))
        failed = Path(str(marker.get("failed_dir") or ""))
        phase = str(marker.get("phase") or "")
        if phase in {"prepared"}:
            self._clear_marker()
            shutil.rmtree(staged, ignore_errors=True)
            return {"ok": True, "state": "discarded_prepared"}
        if phase in {"swapped_old", "preserved_moved"}:
            if install.exists():
                # staged 已经落到 install（崩溃窗口）；向前完成。
                shutil.rmtree(old_dir, ignore_errors=True)
                self._clear_marker()
                return {"ok": True, "state": "completed_forward"}
            for name in PRESERVED_ENTRIES:
                source = staged / name
                if source.exists() and old_dir.exists() and not (old_dir / name).exists():
                    os.rename(source, old_dir / name)
            if old_dir.exists():
                os.rename(old_dir, install)
            shutil.rmtree(staged, ignore_errors=True)
            self._clear_marker()
            return {"ok": True, "state": "rolled_back"}
        if phase in {"installed_new", "completed", "restart_failed"}:
            if install.exists():
                shutil.rmtree(old_dir, ignore_errors=True)
            elif old_dir.exists():
                for name in PRESERVED_ENTRIES:
                    source = failed / name
                    if source.exists() and not (old_dir / name).exists():
                        os.rename(source, old_dir / name)
                os.rename(old_dir, install)
            else:
                return {"ok": False, "state": "manual_recovery_needed"}
            shutil.rmtree(failed, ignore_errors=True)
            self._clear_marker()
            return {"ok": True, "state": "cleaned"}
        if phase == "rolled_back":
            if install.exists() and failed.exists():
                shutil.rmtree(failed, ignore_errors=True)
            self._clear_marker()
            return {"ok": True, "state": "cleaned_after_rollback"}
        self._clear_marker()
        return {"ok": True, "state": "unknown_phase_discarded"}


__all__ = (
    "ALLOWED_HOSTS",
    "AutoUpdater",
    "MARKER_SUFFIX",
    "PRESERVED_ENTRIES",
    "PreparedUpdate",
    "RELEASE_REPO",
    "UpdateError",
    "compare_versions",
    "default_restart_runner",
    "fetch_following",
    "httpx_get",
    "parse_sums",
    "parse_version",
    "sha256_file",
    "validate_remote_url",
    "verify_detached",
)
