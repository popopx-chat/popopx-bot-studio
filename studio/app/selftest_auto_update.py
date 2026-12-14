"""``python3 -m app.selftest_auto_update``：签名发行与自更新的离线自检（分组键 ``auto_update``）。

信任链的每一环都在这里按失败面打靶，全部走注入替身（不建 socket、不联网）：

* **语义版本与清单**：``parse_version``/``compare_versions`` 的预发布/构建元数据语义，
  ``parse_sums`` 的重复、路径、集合不完整；
* **签名**：Ed25519 detached 验签、密钥轮换（多公钥任一通过）、篡改与畸形签名；
* **URL**：发行资产 https + 主机白名单 + 禁 userinfo/fragment/非 443，手动跟随
  ≤4 跳且每一跳重新过白名单；
* **安全解包**：绝对路径、``..``、符号/硬链接、设备、错误顶层、VERSION 与 manifest
  对不上、垃圾 gzip 全部拒绝；setuid 位被剥离；
* **检查/准备**：tag 形状、资产缺失、摘要不符、schema/version 不符、可选归档签名；
  失败一律清理 staging，绝不触碰运行目录；
* **目录交换**：两次 rename、保留条目迁移、标记 0600、重启失败反向回滚、
  ``recover_on_start`` 的每个阶段（含崩溃窗口前滚与人工恢复态）；
* **签名脚本**：``keygen``/``pubkey``/``sign``/``verify`` 子进程实测（0600、拒覆盖、
  环境变量种子、篡改与错误公钥）。

真实 GitHub Releases、真实重启进程不在这里声称：全部是替身与临时目录。
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, Iterator, List, Optional, Tuple

from . import auto_update as au
from . import pap_crypto
from .selftest import Harness, SelfTest

NOW_S = 1_800_000_000.0  # 2027-01-15T08:00:00Z
NOW_MS = 1_800_000_000_000
SEED = pap_crypto.b64url_encode(bytes(range(32)))
PUB = pap_crypto.public_key_b64_from_seed(SEED)
OTHER_SEED = pap_crypto.b64url_encode(bytes(range(32, 64)))
OTHER_PUB = pap_crypto.public_key_b64_from_seed(OTHER_SEED)
REPO_ROOT = Path(__file__).resolve().parents[2]
SIGN_SCRIPT = REPO_ROOT / "scripts" / "sign-release-asset.py"
ASSET_BASE = f"https://github.com/{au.RELEASE_REPO}/releases/download"
API_URL = f"https://api.github.com/repos/{au.RELEASE_REPO}/releases/latest"


# ------------------------------------------------------------------ helpers
def _err(
    t: SelfTest,
    label: str,
    want: str,
    fn: Callable[..., Any],
    *args: Any,
    **kwargs: Any,
) -> bool:
    try:
        result = fn(*args, **kwargs)
    except au.UpdateError as exc:
        return t.check(label, exc.code == want, f"got={exc.code!r} want={want!r}")
    except Exception as exc:  # noqa: BLE001 - 错误类型也是被测对象
        return t.check(label, False, f"意外异常 {type(exc).__name__}: {exc}")
    return t.check(label, False, f"期望 {want!r}，实际未抛错（返回 {result!r}）")


async def _aerr(t: SelfTest, label: str, want: str, awaitable: Awaitable[Any]) -> bool:
    try:
        result = await awaitable
    except au.UpdateError as exc:
        return t.check(label, exc.code == want, f"got={exc.code!r} want={want!r}")
    except Exception as exc:  # noqa: BLE001
        return t.check(label, False, f"意外异常 {type(exc).__name__}: {exc}")
    return t.check(label, False, f"期望 {want!r}，实际未抛错（返回 {result!r}）")


def _run_err(t: SelfTest, label: str, want: str, awaitable: Awaitable[Any]) -> bool:
    return asyncio.run(_aerr(t, label, want, awaitable))


def _tar_bytes(entries: List[Dict[str, Any]]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for entry in entries:
            info = tarfile.TarInfo(str(entry["name"]))
            kind = str(entry.get("kind", "file"))
            info.mode = int(entry.get("mode", 0o644))
            if kind == "dir":
                info.type = tarfile.DIRTYPE
                archive.addfile(info)
            elif kind == "sym":
                info.type = tarfile.SYMTYPE
                info.linkname = str(entry.get("linkname", ""))
                archive.addfile(info)
            elif kind == "lnk":
                info.type = tarfile.LNKTYPE
                info.linkname = str(entry.get("linkname", ""))
                archive.addfile(info)
            elif kind == "chr":
                info.type = tarfile.CHRTYPE
                info.devmajor, info.devminor = 1, 3
                archive.addfile(info)
            else:
                data = bytes(entry.get("data", b""))
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def _good_members(
    version: str,
    manifest_bytes: bytes,
    *,
    version_text: Optional[str] = None,
    manifest_member: Optional[bytes] = None,
    prefix: str = "",
) -> List[Dict[str, Any]]:
    root = f"popopx-bot-studio-{version}"
    return [
        {"name": f"{prefix}{root}", "kind": "dir"},
        {"name": f"{prefix}{root}/VERSION", "data": (version_text if version_text is not None else version + "\n").encode()},
        {"name": f"{prefix}{root}/BUILD-MANIFEST.json", "data": manifest_member if manifest_member is not None else manifest_bytes},
        {"name": f"{prefix}{root}/app.py", "data": b"print('new')\n"},
        {"name": f"{prefix}{root}/bin", "kind": "dir"},
        {"name": f"{prefix}{root}/bin/start.sh", "data": b"#!/bin/sh\necho start\n", "mode": 0o755},
    ]


def _release(
    version: str = "2.0.0",
    *,
    members: Optional[List[Dict[str, Any]]] = None,
    manifest_bytes: Optional[bytes] = None,
    sums_text: Optional[str] = None,
    sums_seed: str = SEED,
    archive_seed: str = SEED,
    archive_sig: bool = True,
    omit: Tuple[str, ...] = (),
) -> Dict[str, Any]:
    root = f"popopx-bot-studio-{version}"
    if manifest_bytes is None:
        manifest_bytes = json.dumps(
            {"schema": "popopx.release.manifest.v1", "version": version, "name": root}, sort_keys=True
        ).encode()
    if members is None:
        members = _good_members(version, manifest_bytes)
    archive = _tar_bytes(members)
    archive_name = f"popopx-bot-studio-{version}.tar.gz"
    if sums_text is None:
        sums_text = (
            f"{hashlib.sha256(archive).hexdigest()}  {archive_name}\n"
            f"{hashlib.sha256(manifest_bytes).hexdigest()}  BUILD-MANIFEST.json\n"
        )
    sums_bytes = sums_text.encode()
    assets: Dict[str, bytes] = {
        "SHA256SUMS.txt": sums_bytes,
        "SHA256SUMS.txt.sig": (pap_crypto.sign_message(sums_seed, sums_bytes) + "\n").encode(),
        "BUILD-MANIFEST.json": manifest_bytes,
        archive_name: archive,
    }
    if archive_sig:
        assets[archive_name + ".sig"] = (pap_crypto.sign_message(archive_seed, archive) + "\n").encode()
    for name in omit:
        assets.pop(name, None)
    return {
        "version": version,
        "archive_name": archive_name,
        "archive": archive,
        "manifest": manifest_bytes,
        "sums": sums_bytes,
        "assets": assets,
    }


class _FakeGitHub:
    """既当 ``http_get`` 又当 ``download``：只认白名单形状的 URL，完全离线。"""

    def __init__(
        self,
        release: Dict[str, Any],
        *,
        tag: str = "v2.0.0",
        api_status: int = 200,
        api_body: Optional[bytes] = None,
        not_found: Tuple[str, ...] = (),
    ) -> None:
        self.tag = tag
        self.assets: Dict[str, bytes] = dict(release["assets"])
        self.api_status = api_status
        self.api_body = api_body
        self.not_found = set(not_found)
        self.download_missing: set = set()
        self.calls: List[Tuple[str, Dict[str, str]]] = []
        self.downloads: List[str] = []
        self.download_redirects: List[str] = []
        self.redirect_all = False

    def asset_url(self, name: str) -> str:
        return f"{ASSET_BASE}/{self.tag}/{name}"

    async def __call__(self, url: str, headers: Dict[str, str], max_bytes: int) -> Tuple[int, Dict[str, str], bytes]:
        self.calls.append((url, dict(headers)))
        if url == API_URL:
            body = self.api_body
            if body is None:
                payload = {
                    "tag_name": self.tag,
                    "assets": [
                        {"name": name, "browser_download_url": self.asset_url(name)}
                        for name in self.assets
                    ],
                }
                body = json.dumps(payload).encode()
            return self.api_status, {}, body
        name = url.rsplit("/", 1)[-1]
        if name in self.not_found or name not in self.assets:
            return 404, {}, b"missing"
        return 200, {}, self.assets[name]

    async def download(self, url: str, path: Path, max_bytes: int) -> Tuple[int, str]:
        self.downloads.append(url)
        if self.redirect_all:
            return 302, self.asset_url("archive-moved.tar.gz")
        if self.download_redirects:
            return 302, self.download_redirects.pop(0)
        name = url.rsplit("/", 1)[-1]
        if name in self.download_missing or name not in self.assets:
            return 404, ""
        path.write_bytes(self.assets[name])
        return 200, ""


class _Rig:
    """一套临时运行目录 + 替身，覆盖检查、准备、交换与恢复。"""

    def __init__(
        self,
        *,
        current: str = "1.0.0",
        version: str = "2.0.0",
        tag: Optional[str] = None,
        restart_code: int = 0,
        restart_command: Tuple[str, ...] = ("/bin/true",),
        release: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.base = Path(tempfile.mkdtemp(prefix="upd-rig-"))
        self.current = current
        self.install = self.base / "popopx-bot-studio"
        (self.install / ".venv").mkdir(parents=True)
        (self.install / "var" / "studio").mkdir(parents=True)
        (self.install / "dist").mkdir()
        (self.install / "VERSION").write_text(current + "\n", encoding="utf-8")
        (self.install / "app.py").write_text("print('old')\n", encoding="utf-8")
        (self.install / ".env").write_text("SECRET=old\n", encoding="utf-8")
        (self.install / ".venv" / "probe.txt").write_text("venv\n", encoding="utf-8")
        (self.install / "var" / "studio" / "db.sqlite").write_bytes(b"db\n")
        (self.install / "dist" / "keep.txt").write_text("dist\n", encoding="utf-8")
        self.data_dir = self.install / "var" / "studio"
        self.release = release if release is not None else _release(version)
        self.github = _FakeGitHub(self.release, tag=tag or f"v{version}")
        self.restart_code = restart_code
        self.restart_command = list(restart_command)
        self.restart_calls: List[Tuple[List[str], Path]] = []
        self.updater = self.make(self.github)

    def make(
        self,
        github: _FakeGitHub,
        *,
        current: Optional[str] = None,
        install: Optional[Path] = None,
        data_dir: Optional[Path] = None,
        keys: Optional[List[str]] = None,
        restart_command: Optional[List[str]] = None,
        enabled: bool = True,
    ) -> au.AutoUpdater:
        return au.AutoUpdater(
            current_version=current or self.current,
            install_dir=Path(install) if install is not None else self.install,
            data_dir=Path(data_dir) if data_dir is not None else self.data_dir,
            public_keys=[PUB] if keys is None else keys,
            http_get=github,
            download=github.download,
            restart_runner=self._restart,
            restart_command=list(self.restart_command if restart_command is None else restart_command),
            clock=lambda: NOW_S,
            enabled=enabled,
        )

    def _restart(self, argv: List[str], cwd: Path) -> Tuple[int, str]:
        self.restart_calls.append((list(argv), Path(cwd)))
        return self.restart_code, ("ok" if self.restart_code == 0 else "boom")

    def cleanup(self) -> None:
        shutil.rmtree(self.base, ignore_errors=True)


@contextmanager
def _rig(**kwargs: Any) -> Iterator[_Rig]:
    rig = _Rig(**kwargs)
    try:
        yield rig
    finally:
        rig.cleanup()


def _stage(rig: _Rig, version: str = "2.0.0", extra: Optional[Dict[str, bytes]] = None) -> Path:
    staged = Path(tempfile.mkdtemp(prefix="dummy-stage-", dir=str(rig.base)))
    (staged / "VERSION").write_text(version + "\n", encoding="utf-8")
    for name, data in (extra or {}).items():
        target = staged / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return staged


def _leftovers(rig: _Rig) -> List[str]:
    return sorted(path.name for path in rig.base.glob(f".{rig.install.name}.staged-*"))


def _write_marker(
    rig: _Rig,
    phase: str,
    *,
    staged: Optional[Path] = None,
    old: Optional[Path] = None,
    failed: Optional[Path] = None,
) -> Dict[str, Any]:
    payload = {
        "version": "2.0.0",
        "from_version": "1.0.0",
        "install_dir": str(rig.install),
        "staged_dir": str(staged or rig.base / "staged"),
        "old_dir": str(old or rig.base / "old"),
        "failed_dir": str(failed or rig.base / "failed"),
        "phase": phase,
        "started_at_ms": NOW_MS,
    }
    rig.updater._write_marker(payload)
    return payload


# ------------------------------------------------------------------- semver
def _semver(t: SelfTest) -> None:
    t.eq("解析 v 前缀", au.parse_version("v1.2.3"), (1, 2, 3, ()))
    t.eq("预发布标识符", au.parse_version("2.0.0-rc.1"), (2, 0, 0, ((1, "rc"), (0, 1))))
    t.eq("构建元数据不参与比较", au.parse_version("2.0.0-rc.1+build.7"), (2, 0, 0, ((1, "rc"), (0, 1))))
    t.eq("次版本按数值比较", au.compare_versions("1.2.3", "1.10.0"), -1)
    t.eq("预发布序号按数值比较", au.compare_versions("2.0.0-rc.2", "2.0.0-rc.10"), -1)
    t.eq("预发布低于正式版", au.compare_versions("2.0.0-rc.1", "2.0.0"), -1)
    t.eq("构建元数据相等", au.compare_versions("1.0.0+a", "1.0.0+b"), 0)
    t.eq("相同版本相等", au.compare_versions("3.4.5", "v3.4.5"), 0)
    t.eq("数字预发布低于字母", au.compare_versions("1.0.0-1", "1.0.0-alpha"), -1)
    _err(t, "拒绝两段版本号", "version_invalid", au.parse_version, "1.2")
    _err(t, "拒绝空版本号", "version_invalid", au.parse_version, "v")
    _err(t, "拒绝四段版本号", "version_invalid", au.parse_version, "1.2.3.4")
    _err(t, "拒绝空预发布段", "version_invalid", au.parse_version, "1.2.3-")


# --------------------------------------------------------------------- sums
def _sums(t: SelfTest) -> None:
    low = "a" * 64
    high = "B" * 64
    text = f"{low}  popopx-bot-studio-2.0.0.tar.gz\r\n{high} *BUILD-MANIFEST.json\n"
    parsed = au.parse_sums(text, ("popopx-bot-studio-2.0.0.tar.gz", "BUILD-MANIFEST.json"))
    t.eq("清单双空格与 * 前缀", parsed["popopx-bot-studio-2.0.0.tar.gz"], low)
    t.eq("清单摘要统一小写", parsed["BUILD-MANIFEST.json"], "b" * 64)
    _err(t, "重复条目被拒", "sums_invalid", au.parse_sums,
         f"{low}  x\n{low}  x\n", ("x",))
    _err(t, "子路径条目被拒", "sums_invalid", au.parse_sums, f"{low}  sub/x\n", ("sub/x",))
    _err(t, "反斜杠条目被拒", "sums_invalid", au.parse_sums, f"{low}  a\\\\b\n", ("a\\\\b",))
    _err(t, "单列行被拒", "sums_invalid", au.parse_sums, f"{low}\n", ())
    _err(t, "缺条目被拒", "sums_incomplete", au.parse_sums, f"{low}  x\n", ("x", "y"))
    _err(t, "多条目被拒", "sums_incomplete", au.parse_sums,
         f"{low}  x\n{low}  y\n", ("x",))
    _err(t, "非十六进制摘要被拒", "sums_invalid", au.parse_sums, "z" * 64 + "  x\n", ("x",))


# ---------------------------------------------------------------- signatures
def _signature(t: SelfTest) -> None:
    message = b"popopx release payload"
    signature = pap_crypto.sign_message(SEED, message)
    t.eq("合法 detached 签名通过", au.verify_detached([PUB], message, signature), True)
    t.eq("错误公钥被拒", au.verify_detached([OTHER_PUB], message, signature), False)
    t.eq("篡改数据被拒", au.verify_detached([PUB], message + b"x", signature), False)
    t.eq("多公钥轮换任一通过", au.verify_detached([OTHER_PUB, PUB], message, signature), True)
    t.eq("带填充的签名被拒", au.verify_detached([PUB], message, signature + "="), False)
    t.eq("空签名被拒", au.verify_detached([PUB], message, ""), False)
    t.eq("畸形公钥列表全拒", au.verify_detached(["not-a-key"], message, signature), False)


# --------------------------------------------------------------- URL policy
def _url_policy(t: SelfTest) -> None:
    good = f"{ASSET_BASE}/v2.0.0/popopx-bot-studio-2.0.0.tar.gz"
    t.eq("白名单发行 URL 原样返回", au.validate_remote_url(good), good)
    t.eq("显式 443 端口接受", au.validate_remote_url("https://github.com:443/x"), "https://github.com:443/x")
    _err(t, "http 被拒", "url_invalid", au.validate_remote_url, "http://github.com/x")
    _err(t, "非白名单主机被拒", "url_invalid", au.validate_remote_url, "https://evil.example/x")
    _err(t, "raw.githubusercontent 不在名单", "url_invalid",
         au.validate_remote_url, "https://raw.githubusercontent.com/x/y")
    _err(t, "userinfo 被拒", "url_invalid", au.validate_remote_url, "https://user@github.com/x")
    _err(t, "fragment 被拒", "url_invalid", au.validate_remote_url, "https://github.com/x#frag")
    _err(t, "非 443 端口被拒", "url_invalid", au.validate_remote_url, "https://github.com:8443/x")
    _err(t, "非法端口被拒", "url_invalid", au.validate_remote_url, "https://github.com:abc/x")
    _err(t, "空白字符被拒", "url_invalid", au.validate_remote_url, "https://github.com/a b")
    _err(t, "控制字符被拒", "url_invalid", au.validate_remote_url, "https://github.com/a\nb")

    async def scenario() -> None:
        calls: List[str] = []

        async def direct(url: str, headers: Dict[str, str], max_bytes: int) -> Tuple[int, Dict[str, str], bytes]:
            calls.append(url)
            return 200, {}, b"direct"

        status, body = await au.fetch_following(direct, API_URL)
        t.eq("fetch 直接返回 200", (status, body), (200, b"direct"))
        t.eq("fetch 未多余跳转", len(calls), 1)

        queue: List[Tuple[int, Dict[str, str], bytes]] = [
            (302, {"location": ASSET_BASE + "/v2.0.0/x"}, b""),
            (200, {}, b"final"),
        ]

        async def redirecting(url: str, headers: Dict[str, str], max_bytes: int) -> Tuple[int, Dict[str, str], bytes]:
            calls.append(url)
            return queue.pop(0)

        status, body = await au.fetch_following(redirecting, API_URL)
        t.eq("fetch 跟随一跳", (status, body), (200, b"final"))
        t.eq("重定向地址仍过白名单", calls[-1], ASSET_BASE + "/v2.0.0/x")

        async def several(url: str, headers: Dict[str, str], max_bytes: int) -> Tuple[int, Dict[str, str], bytes]:
            return 302, {}, b""

        await _aerr(t, "无 Location 的重定向被拒", "redirect_invalid",
                    au.fetch_following(several, API_URL))

        async def bad_target(url: str, headers: Dict[str, str], max_bytes: int) -> Tuple[int, Dict[str, str], bytes]:
            return 302, {"location": "https://evil.example/x"}, b""

        await _aerr(t, "重定向到非白名单主机被拒", "url_invalid",
                    au.fetch_following(bad_target, API_URL))

        async def looping(url: str, headers: Dict[str, str], max_bytes: int) -> Tuple[int, Dict[str, str], bytes]:
            calls.append(url)
            return 302, {"location": API_URL}, b""

        calls.clear()
        await _aerr(t, "超过 4 跳的重定向被拒", "redirect_limit",
                    au.fetch_following(looping, API_URL))
        t.eq("重定向上限正好访存 5 次", len(calls), 5)

        async def never(url: str, headers: Dict[str, str], max_bytes: int) -> Tuple[int, Dict[str, str], bytes]:
            calls.append(url)
            return 200, {}, b""

        calls.clear()
        await _aerr(t, "起始 URL 非法时不发请求", "url_invalid",
                    au.fetch_following(never, "http://github.com/x"))
        t.eq("起始 URL 非法时零调用", len(calls), 0)

    asyncio.run(scenario())


# --------------------------------------------------------------- safe extract
def _safe_extract(t: SelfTest) -> None:
    version = "2.0.0"
    release = _release(version)

    with _rig(release=release) as rig:
        archive_path = rig.base / "good.tar.gz"
        archive_path.write_bytes(release["archive"])
        staging = Path(tempfile.mkdtemp(prefix="extract-good-", dir=str(rig.base)))
        tree, total = rig.updater._safe_extract(archive_path, version, staging)
        t.eq("解包输出目录存在", tree.is_dir(), True)
        t.eq("解包 VERSION", (tree / "VERSION").read_text(encoding="utf-8").strip(), version)
        t.eq("解包脚本内容", (tree / "bin" / "start.sh").read_text(encoding="utf-8"), "#!/bin/sh\necho start\n")
        t.eq("可执行位保留", stat.S_IMODE((tree / "bin" / "start.sh").stat().st_mode), 0o755)
        t.eq("解包字节数", total,
             len(version + "\n") + len(release["manifest"]) + len("print('new')\n") + len("#!/bin/sh\necho start\n"))

        setuid = _release(
            version,
            members=[
                {"name": f"popopx-bot-studio-{version}", "kind": "dir"},
                {"name": f"popopx-bot-studio-{version}/VERSION", "data": version.encode()},
                {"name": f"popopx-bot-studio-{version}/BUILD-MANIFEST.json", "data": release["manifest"]},
                {"name": f"popopx-bot-studio-{version}/tool", "data": b"x", "mode": 0o4755},
            ],
        )
        setuid_path = rig.base / "setuid.tar.gz"
        setuid_path.write_bytes(setuid["archive"])
        staging2 = Path(tempfile.mkdtemp(prefix="extract-setuid-", dir=str(rig.base)))
        tree2, _ = rig.updater._safe_extract(setuid_path, version, staging2)
        t.eq("setuid 位被剥离", stat.S_IMODE((tree2 / "tool").stat().st_mode), 0o755)

        dotted = _release(
            version,
            members=_good_members(version, release["manifest"], prefix="./"),
        )
        dotted_path = rig.base / "dotted.tar.gz"
        dotted_path.write_bytes(dotted["archive"])
        staging3 = Path(tempfile.mkdtemp(prefix="extract-dot-", dir=str(rig.base)))
        tree3, _ = rig.updater._safe_extract(dotted_path, version, staging3)
        t.eq("./ 前缀被归一", (tree3 / "VERSION").read_text(encoding="utf-8").strip(), version)

        root = f"popopx-bot-studio-{version}"
        attacks: List[Tuple[str, bytes, str]] = [
            ("绝对路径", _tar_bytes([{"name": "/etc/passwd", "data": b"x"}]), "archive_invalid"),
            ("父目录段", _tar_bytes([{"name": f"{root}/../evil", "data": b"x"}]), "archive_invalid"),
            ("符号链接", _tar_bytes([
                {"name": root, "kind": "dir"},
                {"name": f"{root}/link", "kind": "sym", "linkname": "/etc/passwd"},
            ]), "archive_invalid"),
            ("硬链接", _tar_bytes([
                {"name": root, "kind": "dir"},
                {"name": f"{root}/link", "kind": "lnk", "linkname": "VERSION"},
            ]), "archive_invalid"),
            ("设备节点", _tar_bytes([
                {"name": root, "kind": "dir"},
                {"name": f"{root}/dev", "kind": "chr"},
            ]), "archive_invalid"),
            ("错误顶层目录", _tar_bytes([{"name": "other/VERSION", "data": b"2.0.0"}]), "archive_invalid"),
            ("顶层不是目录", _tar_bytes([{"name": root, "data": b"x"}]), "archive_invalid"),
            ("缺少 VERSION", _tar_bytes([
                {"name": root, "kind": "dir"},
                {"name": f"{root}/BUILD-MANIFEST.json", "data": release["manifest"]},
            ]), "archive_invalid"),
            ("VERSION 与 tag 不符", _tar_bytes(_good_members(
                version, release["manifest"], version_text="3.0.0\n")), "archive_invalid"),
            ("缺少 manifest", _tar_bytes([
                {"name": root, "kind": "dir"},
                {"name": f"{root}/VERSION", "data": version.encode()},
            ]), "archive_invalid"),
            ("manifest 版本不符", _tar_bytes(_good_members(
                version, release["manifest"],
                manifest_member=json.dumps({"schema": "popopx.release.manifest.v1", "version": "3.0.0"}).encode(),
            )), "archive_invalid"),
            ("垃圾归档", b"not a gzip archive", "archive_invalid"),
        ]
        for index, (label, payload, want) in enumerate(attacks):
            attack_path = rig.base / f"attack-{index}.tar.gz"
            attack_path.write_bytes(payload)
            staging_attack = Path(tempfile.mkdtemp(prefix="extract-bad-", dir=str(rig.base)))
            _err(t, f"解包拒绝{label}", want,
                 rig.updater._safe_extract, attack_path, version, staging_attack)


# ------------------------------------------------------------- check/prepare
def _check_ok(t: SelfTest) -> None:
    with _rig() as rig:
        result = asyncio.run(rig.updater.check())
        t.eq("检查状态", result["state"], "checked")
        t.eq("检查当前版本", result["current"], "1.0.0")
        t.eq("检查最新版本", result["latest"], "2.0.0")
        t.eq("发现可用更新", result["update_available"], True)
        t.eq("检查时间取注入时钟", result["checked_at_ms"], NOW_MS)
        t.eq("归档资产名", result["assets"]["archive"], "popopx-bot-studio-2.0.0.tar.gz")
        t.eq("清单签名已验证", result["assets"]["sums_verified"], True)
        t.eq("manifest 已验证", result["assets"]["manifest_verified"], True)
        t.eq("归档可选签名存在", result["assets"]["archive_signature"], True)
        t.eq("归档摘要与清单一致", result["assets"]["archive_sha256"],
             hashlib.sha256(rig.release["archive"]).hexdigest())
        t.eq("检查记录写入状态", rig.updater.status()["last_check"]["state"], "checked")
        t.eq("发行接口 URL", rig.github.calls[0][0], API_URL)
        t.contains("发行接口 Accept 头", rig.github.calls[0][1].get("Accept", ""), "vnd.github")

        same = asyncio.run(rig.make(_FakeGitHub(rig.release), current="2.0.0").check())
        t.eq("同版本无更新", same["update_available"], False)
        older = asyncio.run(rig.make(_FakeGitHub(rig.release), current="3.0.0").check())
        t.eq("更高当前版本无更新", older["update_available"], False)


def _check_failures(t: SelfTest) -> None:
    with _rig() as rig:
        base_release = rig.release
        cases: List[Tuple[str, str, _FakeGitHub]] = [
            ("发行接口 HTTP 500", "release_lookup_failed",
             _FakeGitHub(base_release, api_status=500, api_body=b"{}")),
            ("发行接口非 JSON", "release_lookup_failed",
             _FakeGitHub(base_release, api_body=b"<html>")),
            ("tag 缺 v 前缀", "release_lookup_failed",
             _FakeGitHub(base_release, tag="2.0.0")),
            ("tag 版本非法", "version_invalid",
             _FakeGitHub(base_release, tag="v2.0")),
            ("缺少 SHA256SUMS 签名", "asset_missing",
             _FakeGitHub(_release(omit=("SHA256SUMS.txt.sig",)))),
            ("清单签名用错密钥", "sums_signature_invalid",
             _FakeGitHub(_release(sums_seed=OTHER_SEED))),
        ]
        for label, want, github in cases:
            _run_err(t, label, want, rig.make(github).check())

        extra = base_release["sums"].decode() + f"{'c' * 64}  extra.txt\n"
        _run_err(t, "清单多列资产被拒", "sums_incomplete",
                 rig.make(_FakeGitHub(_release(sums_text=extra))).check())

        wrong_manifest_sum = (
            f"{hashlib.sha256(base_release['archive']).hexdigest()}  {base_release['archive_name']}\n"
            f"{'0' * 64}  BUILD-MANIFEST.json\n"
        )
        _run_err(t, "manifest 摘要不符", "manifest_hash_mismatch",
                 rig.make(_FakeGitHub(_release(sums_text=wrong_manifest_sum))).check())

        bad_schema = json.dumps({"schema": "wrong", "version": "2.0.0", "name": "popopx-bot-studio-2.0.0"}).encode()
        _run_err(t, "manifest schema 不符", "manifest_invalid",
                 rig.make(_FakeGitHub(_release(manifest_bytes=bad_schema))).check())

        bad_version = json.dumps(
            {"schema": "popopx.release.manifest.v1", "version": "9.9.9", "name": "popopx-bot-studio-2.0.0"}
        ).encode()
        _run_err(t, "manifest version 不符", "manifest_invalid",
                 rig.make(_FakeGitHub(_release(manifest_bytes=bad_version))).check())

        _run_err(t, "manifest 非 JSON", "manifest_invalid",
                 rig.make(_FakeGitHub(_release(manifest_bytes=b"{nope"))).check())

        not_found = _FakeGitHub(base_release, not_found=("BUILD-MANIFEST.json",))
        _run_err(t, "资产 404 被拒", "asset_fetch_failed", rig.make(not_found).check())

        _run_err(t, "更新关闭时拒绝检查", "update_disabled",
                 rig.make(_FakeGitHub(base_release), enabled=False).check())
        _run_err(t, "缺少公钥时拒绝检查", "update_pubkey_missing",
                 rig.make(_FakeGitHub(base_release), keys=[]).check())


def _prepare_ok(t: SelfTest) -> None:
    with _rig() as rig:
        result = asyncio.run(rig.updater.prepare())
        t.eq("准备状态", result["state"], "prepared")
        t.eq("准备版本", result["version"], "2.0.0")
        t.eq("准备归档摘要", result["archive_sha256"],
             hashlib.sha256(rig.release["archive"]).hexdigest())
        staged = Path(result["staged_dir"])
        t.eq("staging 在运行目录同父级", rig.install.parent.resolve() in staged.resolve().parents, True)
        t.eq("staging 内 VERSION", (staged / "VERSION").read_text(encoding="utf-8").strip(), "2.0.0")
        t.eq("staging 内有 manifest", (staged / "BUILD-MANIFEST.json").exists(), True)
        t.eq("准备未触碰运行目录", (rig.install / "VERSION").read_text(encoding="utf-8").strip(), "1.0.0")
        t.eq("准备未触碰 .env", (rig.install / ".env").read_text(encoding="utf-8"), "SECRET=old\n")

    with _rig(current="2.0.0", version="2.0.0") as rig:
        result = asyncio.run(rig.updater.prepare())
        t.eq("已是最新版直接返回", result["state"], "up_to_date")
        t.eq("已是最新版不下载", len(rig.github.downloads), 0)
        t.eq("已是最新版只查一次发行", len(rig.github.calls), 1)

    with _rig(release=_release(archive_sig=False)) as rig:
        result = asyncio.run(rig.updater.prepare())
        t.eq("归档无签名仍是可选", result["state"], "prepared")
        t.eq("检查报告无归档签名", result["check"]["assets"]["archive_signature"], False)


def _prepare_failures(t: SelfTest) -> None:
    with _rig(release=_release(archive_seed=OTHER_SEED)) as rig:
        _run_err(t, "归档签名错误中止准备", "archive_signature_invalid", rig.updater.prepare())
        t.eq("归档签名失败清理 staging", _leftovers(rig), [])

    with _rig() as rig:
        archive_name = rig.release["archive_name"]
        wrong = (
            f"{'0' * 64}  {archive_name}\n"
            f"{hashlib.sha256(rig.release['manifest']).hexdigest()}  BUILD-MANIFEST.json\n"
        )
        updater = rig.make(_FakeGitHub(_release(sums_text=wrong)))
        _run_err(t, "归档摘要不符中止准备", "archive_hash_mismatch", updater.prepare())
        t.eq("摘要不符清理 staging", _leftovers(rig), [])

    with _rig() as rig:
        rig.github.download_missing.add(rig.release["archive_name"])
        _run_err(t, "归档下载 404 中止准备", "asset_fetch_failed", rig.updater.prepare())
        t.eq("下载失败清理 staging", _leftovers(rig), [])

    with _rig() as rig:
        target = rig.github.asset_url(rig.release["archive_name"])
        rig.github.download_redirects.append(target)
        result = asyncio.run(rig.updater.prepare())
        t.eq("归档允许一跳重定向", result["state"], "prepared")
        t.eq("归档发生两次下载调用", len(rig.github.downloads), 2)

    with _rig() as rig:
        rig.github.download_redirects.append("https://evil.example/archive.tar.gz")
        _run_err(t, "归档重定向到非白名单被拒", "url_invalid", rig.updater.prepare())
        t.eq("坏重定向清理 staging", _leftovers(rig), [])

    with _rig() as rig:
        rig.github.redirect_all = True
        _run_err(t, "归档重定向超过上限被拒", "redirect_limit", rig.updater.prepare())
        t.eq("重定向次数上限 5 次", len(rig.github.downloads), 5)
        t.eq("超限重定向清理 staging", _leftovers(rig), [])


# -------------------------------------------------------------------- apply
def _apply_ok(t: SelfTest) -> None:
    with _rig() as rig:
        prepared = asyncio.run(rig.updater.prepare())
        staged = Path(prepared["staged_dir"])
        result = rig.updater.apply(staged, "2.0.0")
        t.eq("应用状态", result["state"], "applied")
        t.eq("应用目标版本", result["to"], "2.0.0")
        t.eq("重启退出码透传", result["restart_code"], 0)
        t.eq("VERSION 已更新", (rig.install / "VERSION").read_text(encoding="utf-8").strip(), "2.0.0")
        t.eq("代码已更新", (rig.install / "app.py").read_text(encoding="utf-8"), "print('new')\n")
        t.eq("manifest 随新树落地", (rig.install / "BUILD-MANIFEST.json").exists(), True)
        t.eq("保留 .env", (rig.install / ".env").read_text(encoding="utf-8"), "SECRET=old\n")
        t.eq("保留 .venv", (rig.install / ".venv" / "probe.txt").read_text(encoding="utf-8"), "venv\n")
        t.eq("保留数据目录", (rig.data_dir / "db.sqlite").read_bytes(), b"db\n")
        t.eq("保留 dist", (rig.install / "dist" / "keep.txt").read_text(encoding="utf-8"), "dist\n")
        t.eq("staging 已消费", staged.exists(), False)
        t.eq("阶段标记已清除", rig.updater._read_marker(), None)
        t.eq("旧目录已删除", list(rig.base.glob(f"{rig.install.name}.old-*")), [])
        t.eq("失败目录不存在", list(rig.base.glob(f"{rig.install.name}.failed-*")), [])
        t.eq("重启只调用一次", len(rig.restart_calls), 1)
        t.eq("重启参数原样透传", rig.restart_calls[0][0], ["/bin/true"])
        t.eq("重启工作目录是运行目录", rig.restart_calls[0][1], rig.install.resolve())


def _apply_rejections(t: SelfTest) -> None:
    with _rig() as rig:
        _err(t, "目标版本形状不合法被拒", "version_invalid",
             rig.updater.apply, rig.install, "not-a-version")
        _err(t, "运行目录必须绝对路径", "install_dir_invalid",
             rig.make(rig.github, install=Path("relative-install-dir")).apply, rig.install, "2.0.0")
        _err(t, "运行目录不存在被拒", "install_dir_invalid",
             rig.make(rig.github, install=rig.base / "missing").apply, rig.install, "2.0.0")

        link = rig.base / "install-link"
        link.symlink_to(rig.install, target_is_directory=True)
        _err(t, "运行目录是符号链接被拒", "install_dir_invalid",
             rig.make(rig.github, install=link).apply, rig.install, "2.0.0")

    with _rig() as rig:
        (rig.install / ".git").mkdir()
        _err(t, "git 工作区拒绝目录交换", "install_dir_invalid",
             rig.updater.apply, rig.install, "2.0.0")

    with _rig() as rig:
        (rig.install / "mystery.txt").write_text("x", encoding="utf-8")
        staged = _stage(rig, extra={"app.py": b"print('new')\n"})
        _err(t, "未知顶层条目被拒", "install_dir_invalid",
             rig.updater.apply, staged, "2.0.0")

    with _rig() as rig:
        updater = rig.make(rig.github, data_dir=rig.install / "docs")
        _err(t, "数据目录不在保留条目下被拒", "install_dir_invalid",
             updater.apply, _stage(rig), "2.0.0")

    with _rig() as rig:
        _err(t, "staging 不是目录被拒", "staged_invalid",
             rig.updater.apply, rig.base / "absent-stage", "2.0.0")
        no_version = Path(tempfile.mkdtemp(prefix="no-version-", dir=str(rig.base)))
        _err(t, "staging 缺 VERSION 被拒", "staged_invalid",
             rig.updater.apply, no_version, "2.0.0")

    with _rig() as rig:
        _err(t, "staging 版本不符被拒", "staged_invalid",
             rig.updater.apply, _stage(rig, version="9.9.9"), "2.0.0")
        _err(t, "staging 含保留条目被拒", "staged_invalid",
             rig.updater.apply, _stage(rig, extra={".env": b"x"}), "2.0.0")

    with _rig() as rig:
        updater = rig.make(rig.github, restart_command=[])
        _err(t, "未配置重启命令被拒", "restart_not_configured",
             updater.apply, _stage(rig), "2.0.0")

    with _rig() as rig:
        staged = _stage(rig)
        marker = _write_marker(rig, "prepared", staged=staged)
        t.eq("标记文件权限 0600",
             stat.S_IMODE(rig.updater._marker_path().stat().st_mode), 0o600)
        t.eq("状态报告未完成标记", rig.updater.status()["pending_marker"]["phase"], marker["phase"])
        try:
            rig.updater.apply(staged, "2.0.0")
        except au.UpdateError as exc:
            t.eq("未完成标记阻止交换", exc.code, "update_pending")
            t.eq("未完成标记返回 409", exc.status_code, 409)
        else:
            t.check("未完成标记阻止交换", False, "期望 update_pending，实际未抛错")

    with _rig() as rig:
        rig.updater._marker_path().write_text("{not json", encoding="utf-8")
        t.eq("畸形标记按无标记处理", rig.updater._read_marker(), None)
        t.eq("畸形标记不在状态里", rig.updater.status()["pending_marker"], None)


# ---------------------------------------------------------- rollback/recovery
def _restart_failure(t: SelfTest) -> None:
    with _rig(restart_code=1) as rig:
        prepared = asyncio.run(rig.updater.prepare())
        staged = Path(prepared["staged_dir"])
        _err(t, "重启失败触发回滚", "restart_failed", rig.updater.apply, staged, "2.0.0")
        t.eq("回滚后 VERSION 是旧版", (rig.install / "VERSION").read_text(encoding="utf-8").strip(), "1.0.0")
        t.eq("回滚后代码是旧版", (rig.install / "app.py").read_text(encoding="utf-8"), "print('old')\n")
        t.eq("回滚保留 .env", (rig.install / ".env").read_text(encoding="utf-8"), "SECRET=old\n")
        t.eq("回滚保留数据目录", (rig.data_dir / "db.sqlite").read_bytes(), b"db\n")
        t.eq("回滚保留 dist", (rig.install / "dist" / "keep.txt").exists(), True)
        t.eq("新旧两次重启都发生", len(rig.restart_calls), 2)
        t.eq("旧版重启退出码记录",
             rig.updater._read_marker().get("rollback_restart_code"), 1)
        t.eq("标记停在 rolled_back", rig.updater._read_marker()["phase"], "rolled_back")
        t.eq("新树进 failed 旁路", len(list(rig.base.glob(f"{rig.install.name}.failed-*"))), 1)
        t.eq("回滚后主目录仍存在", rig.install.is_dir(), True)

        recovery = rig.updater.recover_on_start()
        t.eq("启动恢复清理回滚残骸", recovery["state"], "cleaned_after_rollback")
        t.eq("failed 目录被清理", list(rig.base.glob(f"{rig.install.name}.failed-*")), [])
        t.eq("回滚标记被清除", rig.updater._read_marker(), None)
        t.eq("恢复后仍是旧版", (rig.install / "VERSION").read_text(encoding="utf-8").strip(), "1.0.0")


def _recover_phases(t: SelfTest) -> None:
    with _rig() as rig:
        t.eq("无标记时恢复是空操作", rig.updater.recover_on_start(), {"ok": True, "state": "none"})

    with _rig() as rig:
        staged = _stage(rig)
        _write_marker(rig, "prepared", staged=staged)
        recovery = rig.updater.recover_on_start()
        t.eq("prepared 阶段丢弃 staging", recovery["state"], "discarded_prepared")
        t.eq("prepared 阶段删 staging 目录", staged.exists(), False)
        t.eq("prepared 阶段运行目录不变", (rig.install / "VERSION").read_text(encoding="utf-8").strip(), "1.0.0")
        t.eq("prepared 阶段清标记", rig.updater._read_marker(), None)

    with _rig() as rig:
        staged = Path(tempfile.mkdtemp(prefix="recover-staged-", dir=str(rig.base)))
        old = rig.base / "popopx-bot-studio.old-recover"
        os.rename(rig.install, old)
        os.rename(old / ".env", staged / ".env")
        os.rename(old / "var", staged / "var")
        _write_marker(rig, "swapped_old", staged=staged, old=old)
        recovery = rig.updater.recover_on_start()
        t.eq("交换中断时反向回滚", recovery["state"], "rolled_back")
        t.eq("旧目录恢复为运行目录", rig.install.is_dir(), True)
        t.eq("保留条目搬回旧目录", (rig.install / ".env").read_text(encoding="utf-8"), "SECRET=old\n")
        t.eq("数据目录搬回旧目录", (rig.install / "var" / "studio" / "db.sqlite").exists(), True)
        t.eq("中断 staging 被清理", staged.exists(), False)

    with _rig() as rig:
        old = rig.base / "popopx-bot-studio.old-forward"
        shutil.copytree(rig.install, old)
        (rig.install / "VERSION").write_text("2.0.0\n", encoding="utf-8")
        _write_marker(rig, "swapped_old", staged=rig.base / "staged-forward", old=old)
        recovery = rig.updater.recover_on_start()
        t.eq("交换完成后崩溃时向前完成", recovery["state"], "completed_forward")
        t.eq("前滚保留新目录", (rig.install / "VERSION").read_text(encoding="utf-8").strip(), "2.0.0")
        t.eq("前滚清理旧目录", old.exists(), False)

    with _rig() as rig:
        old = rig.base / "popopx-bot-studio.old-clean"
        shutil.copytree(rig.install, old)
        _write_marker(rig, "installed_new", old=old)
        recovery = rig.updater.recover_on_start()
        t.eq("install 已就位时清理旧目录", recovery["state"], "cleaned")
        t.eq("install 崩溃窗口清理旧树", old.exists(), False)
        t.eq("install 后标记被清", rig.updater._read_marker(), None)

    with _rig() as rig:
        old = rig.base / "popopx-bot-studio.old-restore"
        failed = rig.base / "popopx-bot-studio.failed-restore"
        os.rename(rig.install, old)
        (old / ".env").unlink()
        failed.mkdir()
        (failed / ".env").write_text("SECRET=new\n", encoding="utf-8")
        _write_marker(rig, "installed_new", old=old, failed=failed)
        recovery = rig.updater.recover_on_start()
        t.eq("install 缺失时从 failed 恢复", recovery["state"], "cleaned")
        t.eq("保留条目从新树搬回", (rig.install / ".env").read_text(encoding="utf-8"), "SECRET=new\n")
        t.eq("恢复后 failed 清理", failed.exists(), False)

    with _rig() as rig:
        old = rig.base / "popopx-bot-studio.old-rf"
        failed = rig.base / "popopx-bot-studio.failed-rf"
        os.rename(rig.install, old)
        failed.mkdir()
        (failed / "var").mkdir()
        _write_marker(rig, "restart_failed", old=old, failed=failed)
        recovery = rig.updater.recover_on_start()
        t.eq("restart_failed 阶段可恢复", recovery["state"], "cleaned")
        t.eq("restart_failed 恢复旧目录", rig.install.is_dir(), True)

    with _rig() as rig:
        failed = rig.base / "popopx-bot-studio.failed-rb"
        failed.mkdir()
        _write_marker(rig, "rolled_back", failed=failed)
        recovery = rig.updater.recover_on_start()
        t.eq("rolled_back 阶段清理残骸", recovery["state"], "cleaned_after_rollback")
        t.eq("rolled_back 后标记清除", rig.updater._read_marker(), None)

    with _rig() as rig:
        _write_marker(rig, "bogus-phase")
        recovery = rig.updater.recover_on_start()
        t.eq("未知阶段丢弃标记", recovery["state"], "unknown_phase_discarded")
        t.eq("未知阶段后无标记", rig.updater._read_marker(), None)

    with _rig() as rig:
        shutil.rmtree(rig.install)
        _write_marker(rig, "installed_new", old=rig.base / "missing-old", failed=rig.base / "missing-failed")
        recovery = rig.updater.recover_on_start()
        t.eq("新旧目录都缺时要求人工恢复", recovery["state"], "manual_recovery_needed")
        t.eq("人工恢复态保留标记", rig.updater._read_marker() is not None, True)
        rig.updater._clear_marker()


# ------------------------------------------------------------------- status
def _status(t: SelfTest) -> None:
    with _rig() as rig:
        status = rig.updater.status()
        t.eq("状态 ok", status["ok"], True)
        t.eq("状态 enabled", status["enabled"], True)
        t.eq("状态当前版本", status["current"], "1.0.0")
        t.eq("状态运行目录", status["install_dir"], str(rig.install))
        t.eq("状态重启已配置", status["restart_configured"], True)
        t.eq("状态公钥数量", status["keys"], 1)
        t.eq("初始检查状态", status["last_check"], {"state": "never"})
        t.eq("初始无未完成标记", status["pending_marker"], None)

        asyncio.run(rig.updater.check())
        t.eq("检查后状态可读", rig.updater.status()["last_check"]["latest"], "2.0.0")


# --------------------------------------------------------------- signing CLI
def _cli(*args: str, env: Optional[Dict[str, str]] = None) -> subprocess.CompletedProcess:
    full_env = {key: value for key, value in os.environ.items() if key != "POPOPX_RELEASE_SIGNING_KEY"}
    if env:
        full_env.update(env)
    return subprocess.run(
        [sys.executable, str(SIGN_SCRIPT), *args],
        capture_output=True,
        text=True,
        env=full_env,
        timeout=120,
    )


def _signing_cli(t: SelfTest) -> None:
    work = Path(tempfile.mkdtemp(prefix="upd-cli-"))
    try:
        key = work / "release-signing.key"
        generated = _cli("keygen", "--out", str(key))
        t.eq("keygen 退出码", generated.returncode, 0)
        t.eq("keygen 私钥权限 0600", stat.S_IMODE(key.stat().st_mode), 0o600)
        pub_line = next(
            (line.split("=", 1)[1] for line in generated.stdout.splitlines() if line.startswith("public_key=")),
            "",
        )
        t.check("keygen 打印 32 字节公钥", pap_crypto.key_shape_ok(pub_line), f"got={pub_line!r}")

        again = _cli("keygen", "--out", str(key))
        t.check("keygen 拒绝覆盖", again.returncode != 0 and "拒绝覆盖" in again.stderr,
                again.stderr.strip()[:120])

        pub = _cli("pubkey", "--key", str(key))
        t.eq("pubkey 与 keygen 输出一致", pub.stdout.strip(), pub_line)

        env_pub = _cli("pubkey", env={"POPOPX_RELEASE_SIGNING_KEY": bytes(range(32)).hex()})
        t.eq("pubkey 支持环境变量种子", env_pub.stdout.strip(), PUB)

        data = work / "payload.bin"
        data.write_bytes(b"release payload\n")
        sig = work / "payload.bin.sig"
        signed = _cli("sign", "--key", str(key), "--in", str(data), "--out", str(sig))
        t.eq("sign 退出码", signed.returncode, 0)
        decoded = pap_crypto.b64url_decode(sig.read_text(encoding="ascii").strip())
        t.eq("签名是 64 原始字节", len(decoded or b""), 64)

        # 随机公钥可能以 "-" 开头，必须用 --public-key=<值> 单 token 形式，
        # 否则 argparse 会把它当成选项（rc=2），这是一次 1/64 概率的假红。
        verified = _cli("verify", f"--public-key={pub_line}", "--in", str(data), "--sig", str(sig))
        t.eq("verify 正样本通过", verified.returncode, 0)
        t.contains("verify 输出 VERIFY OK", verified.stdout, "VERIFY OK")

        duplicate = _cli("sign", "--key", str(key), "--in", str(data), "--out", str(sig))
        t.check("sign 默认拒绝覆盖", duplicate.returncode != 0 and "--force" in duplicate.stderr,
                duplicate.stderr.strip()[:120])

        forced = _cli("sign", "--key", str(key), "--in", str(data), "--out", str(sig), "--force")
        t.eq("sign --force 覆盖成功", forced.returncode, 0)

        data.write_bytes(b"tampered payload\n")
        tampered = _cli("verify", f"--public-key={pub_line}", "--in", str(data), "--sig", str(sig))
        t.eq("verify 篡改文件失败", tampered.returncode, 1)

        wrong_key = _cli("verify", "--public-key", OTHER_PUB, "--in", str(data), "--sig", str(sig))
        t.eq("verify 错误公钥失败", wrong_key.returncode, 1)

        env_sig = work / "env.sig"
        env_signed = _cli(
            "sign", "--in", str(data), "--out", str(env_sig),
            env={"POPOPX_RELEASE_SIGNING_KEY": bytes(range(32)).hex()},
        )
        env_verified = _cli("verify", "--public-key", PUB, "--in", str(data), "--sig", str(env_sig))
        t.check("环境变量签名可用",
                env_signed.returncode == 0 and env_verified.returncode == 0,
                f"sign={env_signed.returncode} verify={env_verified.returncode}")
    finally:
        shutil.rmtree(work, ignore_errors=True)


# -------------------------------------------------------------------- group
def group_auto_update(test: SelfTest, _harness: Harness) -> None:
    _semver(test)
    _sums(test)
    _signature(test)
    _url_policy(test)
    _safe_extract(test)
    _check_ok(test)
    _check_failures(test)
    _prepare_ok(test)
    _prepare_failures(test)
    _apply_ok(test)
    _apply_rejections(test)
    _restart_failure(test)
    _recover_phases(test)
    _status(test)
    _signing_cli(test)


GROUPS: Dict[str, Callable[[SelfTest, Harness], None]] = {
    "auto_update": group_auto_update,
}


def main() -> int:
    """单独跑本组：``python3 -m app.selftest_auto_update``。"""
    only = [arg for arg in sys.argv[1:] if arg in GROUPS] or list(GROUPS)
    test = SelfTest(only=only)
    harness = Harness(test)
    started = time.time()
    try:
        for name in only:
            before_a, before_f = test.assertions, test.failures
            test.section(name)
            print(f"[group] {name}", flush=True)
            try:
                GROUPS[name](test, harness)
            except Exception as exc:  # noqa: BLE001 - 分组异常必须显式失败，不能吞
                test.failures += 1
                test.problems.append(f"FAIL [{name}] 分组异常 {type(exc).__name__}: {exc}")
                print(f"  FAIL [{name}] 分组异常 {type(exc).__name__}: {exc}", flush=True)
            test.per_group[name] = (test.assertions - before_a, test.failures - before_f)
            print(f"[group] {name}: 断言 {test.per_group[name][0]} 条，失败 {test.per_group[name][1]} 条", flush=True)
    finally:
        harness.close()
    print()
    for name, (count, failed) in test.per_group.items():
        print(f"  {name:22} {count:4} 条  {failed:3} 失败  {'ok' if failed == 0 else 'FAIL'}")
    print(f"合计 {test.assertions} 条断言，{len(only)}/{len(GROUPS)} 组，{test.failures} 条失败，"
          f"用时 {time.time() - started:.1f}s")
    if test.problems:
        print("\n".join(test.problems[:80]))
    return 0 if test.failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
