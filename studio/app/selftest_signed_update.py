"""签名在线更新自检分组：``release-manifest`` 验签、排空、备份、切换与回滚。

分组键 ``signed_update``，覆盖交付要求里的四个失败面：

* **Ed25519 与清单**：``SHA256SUMS.txt``、``release-manifest.json``、归档三份
  detached 签名任一篡改即拒绝；schema/版本/归档名/摘要/min_version 逐一校验；
* **更新策略**：``manual`` / ``security_only`` / ``auto`` 与 up-to-date 判定，
  环境变量解析在 ``config`` 层失败关闭；
* **Worker 租约排空**：等待活跃租约收尾、超时只审计不强杀、排空期间停止认领；
* **备份与双目录切换**：``<db>.pre-update-<version>.bak`` 命名/0600/integrity、
  符号链接原子切换、健康失败自动回滚版本与数据库、手动回滚与 journal 恢复提示；
* **运营中心 API**：状态/检查/排空/恢复/升级/回滚六条路由的鉴权、确认版本、
  ``trace_id`` 审计串联与组件缺席时的 503。

全部走替身：源码树不是安装目录，GitHub 用假 ``http_get``/``download``，
命令执行器/健康探测/spawn 全部注入。真实 Release、真实停服重启不在这里声称。
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from app import pap_crypto
from app.auto_update import UpdateError
from app.config import ConfigError
from app.database import check_integrity, connect
from app.version import APP_VERSION
from updater.layout import DeploymentLayout
from updater.manifest import (
    POLICIES,
    RELEASE_PRODUCT,
    RELEASE_SCHEMA,
    key_fingerprints,
    manifest_summary,
    parse_release_manifest,
    policy_allows,
    trusted_public_keys,
    verify_release_manifest,
)
from updater.rollout import (
    JOURNAL_SUFFIX,
    TERMINAL_PHASES,
    JournalStore,
    RolloutController,
    http_health_probe,
    journal_path_for,
)
from updater.updater import SignedUpdater

from .selftest import Harness, SelfTest
from .selftest_auto_update import _FakeGitHub, _good_members, _tar_bytes

SEED = pap_crypto.b64url_encode(bytes(range(32, 64)))
PUB = pap_crypto.public_key_b64_from_seed(SEED)
OTHER_SEED = pap_crypto.b64url_encode(bytes(range(64, 96)))
OTHER_PUB = pap_crypto.public_key_b64_from_seed(OTHER_SEED)
NOW_S = 1_800_000_000.0
RELEASE_COMMIT = "4aedae21d63cc30bea855309d11484f99f0f65e9"
STUDIO_DIR = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ helpers
def _err(
    t: SelfTest,
    label: str,
    want: str,
    fn: Any,
    *args: Any,
    **kwargs: Any,
) -> bool:
    try:
        result = fn(*args, **kwargs)
    except UpdateError as exc:
        return t.check(label, exc.code == want, f"got={exc.code!r} want={want!r}")
    except Exception as exc:  # noqa: BLE001 - 错误类型也是被测对象
        return t.check(label, False, f"意外异常 {type(exc).__name__}: {exc}")
    return t.check(label, False, f"期望 {want!r}，实际未抛错（返回 {result!r}）")


async def _aerr(t: SelfTest, label: str, want: str, awaitable: Any) -> bool:
    try:
        result = await awaitable
    except UpdateError as exc:
        return t.check(label, exc.code == want, f"got={exc.code!r} want={want!r}")
    except Exception as exc:  # noqa: BLE001
        return t.check(label, False, f"意外异常 {type(exc).__name__}: {exc}")
    return t.check(label, False, f"期望 {want!r}，实际未抛错（返回 {result!r}）")


def _cfg_err(t: SelfTest, label: str, want: str, harness: Harness, **overrides: Any) -> bool:
    try:
        harness.settings(**overrides)
    except ConfigError as exc:
        return t.check(label, want in str(exc), f"异常 {exc!r} 不含 {want!r}")
    except Exception as exc:  # noqa: BLE001
        return t.check(label, False, f"意外异常 {type(exc).__name__}: {exc}")
    return t.check(label, False, f"期望 ConfigError（{want}），实际加载成功")


def _build_manifest_bytes(version: str) -> bytes:
    return json.dumps(
        {
            "schema": "popopx.release.manifest.v1",
            "version": version,
            "name": f"popopx-bot-studio-{version}",
        },
        sort_keys=True,
    ).encode()


def _release(
    version: str = "2.0.0",
    *,
    security: bool = False,
    channel: str = "stable",
    commit: str = RELEASE_COMMIT,
    min_version: str = "",
    manifest_extra: Optional[Dict[str, Any]] = None,
    manifest_seed: str = SEED,
    sums_seed: str = SEED,
    archive_seed: str = SEED,
    tarball_name: str = "",
    sums_extra: str = "",
    members: Optional[List[Dict[str, Any]]] = None,
    omit: Tuple[str, ...] = (),
    mutate: Optional[Any] = None,
) -> Dict[str, Any]:
    build_manifest = _build_manifest_bytes(version)
    if members is None:
        members = _good_members(version, build_manifest)
    archive = _tar_bytes(members)
    archive_name = f"popopx-bot-studio-{version}.tar.gz"
    sums_text = (
        f"{hashlib.sha256(archive).hexdigest()}  {archive_name}\n"
        f"{hashlib.sha256(build_manifest).hexdigest()}  BUILD-MANIFEST.json\n"
        + sums_extra
    )
    manifest = {
        "schema": RELEASE_SCHEMA,
        "schema_version": 1,
        "name": RELEASE_PRODUCT,
        "version": version,
        "commit": commit,
        "generated": "2026-12-12T00:00:00Z",
        "tests": "47/13885/0",
        "tarball": tarball_name or archive_name,
        "tarball_sha256": hashlib.sha256(archive).hexdigest(),
        "security": security,
        "channel": channel,
        "min_version": min_version,
    }
    manifest.update(manifest_extra or {})
    manifest_bytes = json.dumps(manifest, sort_keys=True).encode()
    sums_bytes = sums_text.encode()
    assets: Dict[str, bytes] = {
        "SHA256SUMS.txt": sums_bytes,
        "SHA256SUMS.txt.sig": (pap_crypto.sign_message(sums_seed, sums_bytes) + "\n").encode(),
        "release-manifest.json": manifest_bytes,
        "release-manifest.json.sig": (
            pap_crypto.sign_message(manifest_seed, manifest_bytes) + "\n"
        ).encode(),
        "BUILD-MANIFEST.json": build_manifest,
        archive_name: archive,
        archive_name + ".sig": (pap_crypto.sign_message(archive_seed, archive) + "\n").encode(),
    }
    for name in omit:
        assets.pop(name, None)
    payload: Dict[str, Any] = {
        "version": version,
        "archive_name": archive_name,
        "archive": archive,
        "assets": assets,
    }
    if mutate is not None:
        mutate(payload)
    return payload


def _no_spawn(*_args: Any, **_kwargs: Any) -> Any:
    raise RuntimeError("spawn_not_injected")


def _updater(
    base: Path,
    *,
    current: str = "1.0.0",
    keys: Sequence[str] = (PUB,),
    release: Optional[Dict[str, Any]] = None,
    policy: str = "manual",
    install: Optional[Path] = None,
    db_path: Optional[Path] = None,
    **overrides: Any,
) -> Tuple[SignedUpdater, _FakeGitHub]:
    install_dir = Path(install) if install is not None else base / "popopx-bot-studio"
    install_dir.mkdir(parents=True, exist_ok=True)
    release = release if release is not None else _release()
    github = _FakeGitHub(release, tag=f"v{release['version']}")
    defaults: Dict[str, Any] = {
        "stop_command": ["/bin/true"],
        "start_command": ["/bin/true"],
        "health_url": "http://127.0.0.1:8099/healthz",
        "clock": lambda: NOW_S,
        "poll_interval": 0.01,
        "spawn": _no_spawn,
    }
    defaults.update(overrides)
    updater = SignedUpdater(
        current_version=current,
        install_dir=install_dir,
        data_dir=base / "data",
        db_path=Path(db_path) if db_path is not None else base / "data" / "studio.db",
        public_keys=list(keys),
        policy=policy,
        http_get=github,
        download=github.download,
        **defaults,
    )
    return updater, github


def _make_ledger(path: Path) -> None:
    db = connect(path)
    try:
        with db.transaction() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS rig_marker (value TEXT NOT NULL)")
            conn.execute("INSERT INTO rig_marker (value) VALUES ('original')")
    finally:
        db.close()


def _marker_values(path: Path) -> List[str]:
    import sqlite3

    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return [str(row[0]) for row in conn.execute("SELECT value FROM rig_marker ORDER BY rowid")]
    finally:
        conn.close()


# ------------------------------------------------------------------- manifest
def _manifest_checks(t: SelfTest) -> None:
    release = _release()
    manifest_bytes = release["assets"]["release-manifest.json"]
    signature = release["assets"]["release-manifest.json.sig"].decode()
    t.check("清单验签通过", verify_release_manifest([PUB], manifest_bytes, signature))
    t.check("清单验签容忍尾随换行", verify_release_manifest([PUB], manifest_bytes, signature + "\n"))
    t.check(
        "清单篡改即拒签",
        not verify_release_manifest([PUB], manifest_bytes.replace(b"2.0.0", b"2.0.1"), signature),
    )
    t.check("错误公钥拒签", not verify_release_manifest([OTHER_PUB], manifest_bytes, signature))
    t.check("空签名拒签", not verify_release_manifest([PUB], manifest_bytes, ""))
    t.check("垃圾签名拒签", not verify_release_manifest([PUB], manifest_bytes, "not-a-signature"))

    parsed = parse_release_manifest(manifest_bytes, expected_version="2.0.0", expected_tarball="popopx-bot-studio-2.0.0.tar.gz")
    t.eq("清单 schema", parsed.schema, RELEASE_SCHEMA)
    t.eq("清单 schema_version", parsed.schema_version, 1)
    t.eq("清单 name", parsed.name, RELEASE_PRODUCT)
    t.eq("清单版本", parsed.version, "2.0.0")
    t.eq("清单 commit 归一化小写", parsed.commit, RELEASE_COMMIT.lower())
    t.eq("清单 security 布尔", parsed.security, False)
    t.eq("清单 channel", parsed.channel, "stable")
    t.eq("清单摘要即原文 SHA-256", parsed.raw_sha256, __import__("hashlib").sha256(manifest_bytes).hexdigest())
    summary = manifest_summary(parsed)
    t.eq("清单摘要 version", summary["version"], "2.0.0")
    t.check("清单摘要不带原始字节", "raw" not in summary and isinstance(summary["tarball"], str))

    base = json.loads(manifest_bytes)

    def variant(**changes: Any) -> bytes:
        payload = dict(base)
        payload.update(changes)
        return json.dumps(payload, sort_keys=True).encode()

    _err(t, "非 JSON 清单拒绝", "release_manifest_invalid", parse_release_manifest, b"{oops")
    _err(t, "空清单拒绝", "release_manifest_invalid", parse_release_manifest, b"")
    _err(t, "数组清单拒绝", "release_manifest_invalid", parse_release_manifest, b"[]")
    _err(t, "schema 不符拒绝", "release_manifest_invalid", parse_release_manifest, variant(schema="other.v1"))
    for bad in (True, "1", 2, 0, None):
        _err(
            t,
            f"schema_version={bad!r} 拒绝",
            "release_manifest_invalid",
            parse_release_manifest,
            variant(schema_version=bad),
        )
    _err(t, "name 不符拒绝", "release_manifest_invalid", parse_release_manifest, variant(name="other-product"))
    _err(t, "版本非法拒绝", "version_invalid", parse_release_manifest, variant(version="two"))
    _err(
        t,
        "tag 与清单版本不符拒绝",
        "release_manifest_mismatch",
        parse_release_manifest,
        manifest_bytes,
        expected_version="2.0.1",
    )
    _err(t, "commit 过短拒绝", "release_manifest_invalid", parse_release_manifest, variant(commit="abc12"))
    _err(t, "commit 非十六进制拒绝", "release_manifest_invalid", parse_release_manifest, variant(commit="zzzzzzz"))
    t.eq(
        "commit 大写接受并归一化",
        parse_release_manifest(variant(commit="ABCDEF12")).commit,
        "abcdef12",
    )
    _err(t, "tarball 带路径拒绝", "release_manifest_invalid", parse_release_manifest, variant(tarball="../x.tar.gz"))
    _err(t, "tarball 形状非法拒绝", "release_manifest_invalid", parse_release_manifest, variant(tarball="thing.tar.gz"))
    _err(
        t,
        "归档名与期望不符拒绝",
        "release_manifest_mismatch",
        parse_release_manifest,
        manifest_bytes,
        expected_tarball="popopx-bot-studio-9.9.9.tar.gz",
    )
    _err(
        t,
        "tarball_sha256 非摘要拒绝",
        "release_manifest_invalid",
        parse_release_manifest,
        variant(tarball_sha256="0" * 63),
    )
    _err(t, "security 非布尔拒绝", "release_manifest_invalid", parse_release_manifest, variant(security="true"))
    _err(t, "channel 大写拒绝", "release_manifest_invalid", parse_release_manifest, variant(channel="Stable"))
    _err(t, "min_version 非字符串拒绝", "release_manifest_invalid", parse_release_manifest, variant(min_version=3))
    _err(t, "min_version 非法拒绝", "version_invalid", parse_release_manifest, variant(min_version="3"))
    _err(
        t,
        "当前版本低于 min_version 拒绝",
        "updater_too_old",
        parse_release_manifest,
        variant(min_version="3.0.0"),
        current_version="1.0.0",
    )
    t.check(
        "当前版本满足 min_version",
        parse_release_manifest(variant(min_version="1.5.0"), current_version="2.0.0").min_version == "1.5.0",
    )
    t.check(
        "空 min_version 允许",
        parse_release_manifest(variant(min_version="")).min_version == "",
    )

    keys, source = trusted_public_keys({})
    t.eq("无内置公钥时来源 none", source, "none")
    t.eq("无内置公钥时为空", keys, [])
    keys, source = trusted_public_keys({"POPOPX_STUDIO_UPDATE_PUBKEY": f"{PUB},{PUB},{OTHER_PUB}"})
    t.eq("环境变量公钥来源", source, "env")
    t.eq("环境变量公钥去重", keys, [PUB, OTHER_PUB])
    keys, source = trusted_public_keys({"UPDATE_PUBKEY": OTHER_PUB})
    t.eq("旧变量名仍可覆盖", (keys, source), ([OTHER_PUB], "env"))
    _err(t, "非法公钥拒绝", "update_pubkey_invalid", trusted_public_keys, {"POPOPX_STUDIO_UPDATE_PUBKEY": "short"})
    t.eq("公钥指纹数与密钥数一致", len(key_fingerprints([PUB, OTHER_PUB])), 2)
    t.check("公钥指纹带摘要前缀", key_fingerprints([PUB])[0].startswith("sha256:"))
    t.check("公钥指纹不泄露密钥", PUB not in key_fingerprints([PUB])[0])


def _policy_checks(t: SelfTest) -> None:
    latest = parse_release_manifest(_release()["assets"]["release-manifest.json"])
    secure = parse_release_manifest(_release(security=True)["assets"]["release-manifest.json"])
    t.eq("策略枚举固定", POLICIES, ("manual", "security_only", "auto"))
    manual = policy_allows("manual", "1.0.0", latest)
    t.eq("manual 不自动升级", (manual["allowed"], manual["reason"]), (False, "manual"))
    auto = policy_allows("auto", "1.0.0", latest)
    t.eq("auto 允许升级", (auto["allowed"], auto["reason"]), (True, "auto"))
    security_only_plain = policy_allows("security_only", "1.0.0", latest)
    t.eq(
        "security_only 跳过普通版本",
        (security_only_plain["allowed"], security_only_plain["reason"]),
        (False, "not_security_release"),
    )
    security_only_fix = policy_allows("security_only", "1.0.0", secure)
    t.eq(
        "security_only 升级安全版本",
        (security_only_fix["allowed"], security_only_fix["reason"]),
        (True, "security_release"),
    )
    same = policy_allows("auto", "2.0.0", latest)
    t.eq("同版本判定 up_to_date", (same["allowed"], same["reason"]), (False, "up_to_date"))
    newer = policy_allows("auto", "2.1.0", latest)
    t.eq("本机更新时也不降级", (newer["allowed"], newer["reason"]), (False, "up_to_date"))
    _err(t, "未知策略拒绝", "update_policy_invalid", policy_allows, "sometimes", "1.0.0", latest)


# --------------------------------------------------------------------- layout
def _layout_missing(t: SelfTest) -> None:
    base = Path(tempfile.mkdtemp(prefix="su-layout-missing-"))
    layout = DeploymentLayout(base / "absent")
    try:
        t.eq("缺失安装目录 state=missing", layout.state(), "missing")
        t.eq("缺失安装目录没有活跃版本", layout.active_version(), "")
        t.eq("缺失安装目录没有发布列表", layout.list_releases(), [])
        status = layout.status()
        t.eq("布局状态带 install_dir", status["install_dir"], str(base / "absent"))
        t.eq("布局状态 shared_entries 为空", status["shared_entries"], [])
        _err(t, "缺失目录 bootstrap 拒绝", "install_dir_missing", layout.bootstrap, "1.0.0")
        _err(t, "缺失版本 activate 拒绝", "release_missing", layout.activate, "2.0.0")
    finally:
        import shutil

        shutil.rmtree(base, ignore_errors=True)


def _layout_checks(t: SelfTest) -> None:
    base = Path(tempfile.mkdtemp(prefix="su-layout-"))
    install = base / "popopx-bot-studio"
    try:
        install.mkdir()
        (install / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        (install / "app.py").write_text("print('old')\n", encoding="utf-8")
        (install / ".env").write_text("SECRET=old\n", encoding="utf-8")
        (install / ".venv").mkdir()
        (install / ".venv" / "probe.txt").write_text("venv\n", encoding="utf-8")
        (install / "var" / "studio").mkdir(parents=True)
        (install / "var" / "studio" / "db.sqlite").write_bytes(b"db\n")
        (install / "dist").mkdir()
        (install / "dist" / "keep.txt").write_text("dist\n", encoding="utf-8")

        layout = DeploymentLayout(install)
        t.eq("真实目录 state=real", layout.state(), "real")
        t.eq("真实目录未托管", layout.is_managed(), False)
        t.eq("真实目录没有活跃版本", layout.active_version(), "")
        layout.ensure_dirs()
        (layout.releases_dir / "2.0.0").mkdir()
        _err(t, "未迁移前 activate 拒绝", "layout_not_bootstrapped", layout.activate, "2.0.0")
        import shutil as _shutil

        _shutil.rmtree(layout.releases_dir / "2.0.0")

        boot = layout.bootstrap("1.0.0")
        t.eq("bootstrap 模式", boot["mode"], "bootstrapped")
        t.eq("bootstrap 后 state=managed", layout.state(), "managed")
        t.eq("bootstrap 后活跃版本", layout.active_version(), "1.0.0")
        t.check("安装目录变成符号链接", install.is_symlink())
        t.eq("链接目标为相对发布目录", os.readlink(install), "popopx-bot-studio.releases/1.0.0")
        t.eq("shared/.env 保留", (layout.shared_dir / ".env").read_text(encoding="utf-8"), "SECRET=old\n")
        t.eq("shared/.venv 保留", (layout.shared_dir / ".venv" / "probe.txt").read_text(encoding="utf-8"), "venv\n")
        t.check("版本目录内 .env 指向 shared", (layout.release_dir("1.0.0") / ".env").is_symlink())
        t.eq(
            "版本目录内 .env 相对链接",
            os.readlink(layout.release_dir("1.0.0") / ".env"),
            "../shared/.env",
        )
        t.eq("迁移不丢旧应用文件", (install / "app.py").read_text(encoding="utf-8"), "print('old')\n")
        again = layout.bootstrap("1.0.0")
        t.eq("已托管 bootstrap 幂等", again["mode"], "managed")

        staged = base / "staged"
        staged.mkdir()
        (staged / "VERSION").write_text("2.0.0\n", encoding="utf-8")
        (staged / "app.py").write_text("print('new')\n", encoding="utf-8")
        destination = layout.stage(staged, "2.0.0")
        t.eq("stage 落入版本目录", destination, layout.release_dir("2.0.0"))
        t.check("stage 为共享 .venv 建链接", (destination / ".venv").is_symlink())
        t.eq(
            "stage 的共享链接指向 shared",
            os.readlink(destination / ".venv"),
            "../shared/.venv",
        )
        t.eq("stage 不复制共享内容", (destination / ".venv" / "probe.txt").read_text(encoding="utf-8"), "venv\n")
        t.eq("stage 后活跃版本不变", layout.active_version(), "1.0.0")
        _err(t, "stage 拒绝覆盖活跃版本", "release_active", layout.stage, staged, "1.0.0")
        again_staged = base / "staged-again"
        again_staged.mkdir()
        (again_staged / "VERSION").write_text("2.0.0\n", encoding="utf-8")
        (again_staged / "app.py").write_text("print('new')\n", encoding="utf-8")
        t.check(
            "stage 可重建非活跃目录",
            layout.stage(again_staged, "2.0.0") == layout.release_dir("2.0.0"),
        )

        activated = layout.activate("2.0.0")
        t.eq("activate 记录前版本", activated["previous"], "1.0.0")
        t.eq("activate 后活跃版本", layout.active_version(), "2.0.0")
        t.eq(
            "切换后旧环境仍可读",
            (install / ".venv" / "probe.txt").read_text(encoding="utf-8"),
            "venv\n",
        )
        t.eq(
            "切换后新版本文件生效",
            (install / "app.py").read_text(encoding="utf-8"),
            "print('new')\n",
        )
        t.eq("发布列表按版本排序", layout.list_releases(), ["1.0.0", "2.0.0"])
        t.eq("previous_release 排除当前", layout.previous_release(exclude="2.0.0"), "1.0.0")

        t.eq(
            "resolve 保留项映射 shared",
            layout.resolve_after_bootstrap(install / ".venv" / "probe.txt"),
            layout.shared_dir / ".venv" / "probe.txt",
        )
        t.eq(
            "resolve 应用文件映射版本目录",
            layout.resolve_after_bootstrap(install / "app.py"),
            layout.release_dir("2.0.0") / "app.py",
        )
        outside = base / "outside.txt"
        t.eq("resolve 外部路径原样", layout.resolve_after_bootstrap(outside), outside)

        rollback = layout.rollback_to("1.0.0")
        t.eq("rollback_to 前版本", rollback["previous"], "2.0.0")
        t.eq("rollback_to 后活跃版本", layout.active_version(), "1.0.0")

        (layout.releases_dir / "0.9.0").mkdir()
        removed = layout.cleanup(keep=("2.0.0",))
        t.eq("cleanup 删除过期版本", removed, ["0.9.0"])
        t.check("cleanup 保留活跃与指定版本", {"1.0.0", "2.0.0"} <= set(layout.list_releases()))

        status = layout.status()
        t.eq("布局状态回报 managed", status["state"], "managed")
        t.eq("布局状态回报活跃版本", status["active"], "1.0.0")
        t.check("布局 shared_entries 含 .env", ".env" in status["shared_entries"])
    finally:
        import shutil

        shutil.rmtree(base, ignore_errors=True)


def _layout_refusals(t: SelfTest) -> None:
    base = Path(tempfile.mkdtemp(prefix="su-layout-refuse-"))
    try:
        repo = base / "repo-install"
        repo.mkdir()
        (repo / ".git").mkdir()
        _err(t, "拒绝接管 git 工作树", "install_dir_is_repository", DeploymentLayout(repo).bootstrap, "1.0.0")

        foreign_target = base / "elsewhere"
        foreign_target.mkdir()
        foreign = base / "foreign-install"
        os.symlink(foreign_target, foreign)
        layout = DeploymentLayout(foreign)
        t.eq("外部符号链接 state=foreign_symlink", layout.state(), "foreign_symlink")
        t.eq("外部符号链接无活跃版本", layout.active_version(), "")
        _err(t, "拒绝接管外部符号链接", "layout_foreign_symlink", layout.bootstrap, "1.0.0")

        conflict = base / "conflict-install"
        (conflict / "var").mkdir(parents=True)
        layout = DeploymentLayout(conflict)
        layout.ensure_dirs()
        (layout.shared_dir / "var").mkdir()
        _err(t, "shared 冲突拒绝合并", "preserved_conflict", layout.bootstrap, "1.0.0")

        minimal = base / "minimal-install"
        minimal.mkdir()
        (minimal / "dist").mkdir()
        layout = DeploymentLayout(minimal)
        layout.bootstrap("1.0.0")
        shared_env = layout.shared_dir / ".env"
        shared_var = layout.shared_dir / "var"
        t.check("缺失 .env 以空文件补齐", shared_env.is_file() and shared_env.read_text() == "")
        t.eq("补齐 .env 为 0600", stat.S_IMODE(shared_env.stat().st_mode), 0o600)
        t.eq("补齐 var 为 0700", stat.S_IMODE(shared_var.stat().st_mode), 0o700)
        t.check("补齐后版本目录内有链接", (layout.release_dir("1.0.0") / ".env").is_symlink())
        t.check("未出现的 .venv 不虚构", not (layout.release_dir("1.0.0") / ".venv").exists())
    finally:
        import shutil

        shutil.rmtree(base, ignore_errors=True)


# -------------------------------------------------------------------- journal
def _journal_checks(t: SelfTest) -> None:
    base = Path(tempfile.mkdtemp(prefix="su-journal-"))
    install = base / "popopx-bot-studio"
    install.mkdir()
    try:
        path = journal_path_for(install)
        t.eq("journal 与安装目录同级", path, base / "popopx-bot-studio.update-journal.json")
        t.eq("journal 后缀常量", JOURNAL_SUFFIX, ".update-journal.json")
        store = JournalStore(path)
        t.eq("无 journal 时读取为空", store.read(), None)
        written = store.write({"phase": "prepared", "trace_id": "upd-j1", "from_version": "1.0.0"})
        t.eq("journal 写入保持 phase", store.read()["phase"], "prepared")
        t.check("journal 写入时间戳", int(written["created_at_ms"]) > 0 and int(written["updated_at_ms"]) > 0)
        t.eq("journal 文件 0600", stat.S_IMODE(path.stat().st_mode), 0o600)
        store.write({"phase": "stopped"})
        merged = store.read()
        t.eq("第二次写入覆盖 phase", merged["phase"], "stopped")
        t.eq("第二次写入不带 trace_id（由调用方合并）", merged.get("trace_id"), None)
        store.clear()
        t.eq("clear 后读取为空", store.read(), None)
        store.clear()
        t.check("clear 幂等", not path.exists())
        t.check("终态集合含 completed", "completed" in TERMINAL_PHASES)
        t.check("prepared 不是终态", "prepared" not in TERMINAL_PHASES)
    finally:
        import shutil

        shutil.rmtree(base, ignore_errors=True)


# --------------------------------------------------------------------- drain
def _submit(stack: Any, key: str) -> Tuple[str, str]:
    result = stack.task_runtime.submit(
        idempotency_key=key,
        capability="local.health",
        executor_kind="local",
        executor_ref="studio.local.health",
        payload={"input": {}},
        trace_id=f"trace-{key}",
    )
    task_id = str(result["task"]["task_id"])
    job = stack.task_runtime.job(task_id) or {}
    return task_id, str(job.get("job_id") or "")


def _lease_job(stack: Any, task_id: str, *, lease_seconds: float = 300.0) -> None:
    now = time.time()
    with stack.db.transaction() as conn:
        conn.execute(
            "UPDATE dispatch_jobs SET status = 'leased', attempts = 1, lease_owner = ?, "
            "lease_expires_at = ?, heartbeat_at = ?, updated_at = ? WHERE task_id = ?",
            ("selftest-worker", now + lease_seconds, now, now, task_id),
        )


def _finish_job(stack: Any, task_id: str) -> None:
    now = time.time()
    with stack.db.transaction() as conn:
        conn.execute(
            "UPDATE dispatch_jobs SET status = 'succeeded', updated_at = ? WHERE task_id = ?",
            (now, task_id),
        )


def _drain_checks(t: SelfTest, harness: Harness) -> None:
    stack = harness.stack(tag="signed-update-drain")
    worker = stack.dispatch_worker
    db = stack.db

    timeout_task, _ = _submit(stack, "su-drain-timeout-1")
    _lease_job(stack, timeout_task)
    timed = harness.async_run(worker.enter_drain_mode, timeout=0.05)
    t.eq("超时排空不判定为已排空", timed["drained"], False)
    t.eq("超时排空标记 timed_out", timed["timed_out"], True)
    t.check("超时排空回报活跃数", int(timed["active"]) >= 1, str(timed))
    t.eq("超时排空回报配置时限", timed["timeout_seconds"], 0.05)
    t.check(
        "排空超时写审计",
        any(
            row["action"] == "self_update.drain_timeout" and row["target"] == worker.worker_id
            for row in db.list_admin_audit(limit=100)
        ),
    )
    t.check("超时后仍处于 draining", worker.drain_status()["draining"] is True)

    blocked_task, _ = _submit(stack, "su-drain-blocked-2")
    blocked = harness.async_run(worker.run_once)
    t.eq("排空期间停止认领新作业", blocked["claimed"], 0)
    _finish_job(stack, timeout_task)
    resumed = worker.resume_claims()
    t.eq("resume 清除 draining", resumed["draining"], False)
    t.eq("resume 后 status 不再 draining", worker.drain_status()["draining"], False)
    after_resume = harness.async_run(worker.run_once)
    t.check("resume 后恢复认领", after_resume["claimed"] >= 1, str(after_resume))
    t.eq("被阻塞任务最终成功", stack.taskbus.get(blocked_task)["status"], "SUCCEEDED")

    wait_task, _ = _submit(stack, "su-drain-wait-3")
    _lease_job(stack, wait_task)

    async def wait_scenario() -> Dict[str, Any]:
        async def finish_soon() -> None:
            await asyncio.sleep(0.15)
            _finish_job(stack, wait_task)

        finisher = asyncio.create_task(finish_soon())
        result = await worker.enter_drain_mode(timeout=3.0)
        await finisher
        return result

    waited = harness.async_run(wait_scenario)
    t.eq("等待中的租约收尾后排空成功", waited["drained"], True)
    t.eq("排空成功活跃数为 0", waited["active"], 0)
    t.check("排空确实等待了活跃租约", float(waited["waited_seconds"]) >= 0.1, str(waited))
    worker.resume_claims()

    t.eq("worker_id 稳定", worker.worker_id, stack.dispatch_worker.worker_id)
    t.check("排空审计零正文", all(
        "input" not in json.dumps(row, ensure_ascii=False)
        for row in db.list_admin_audit(limit=100)
    ))


# -------------------------------------------------------------------- backups
def _backup_checks(t: SelfTest, harness: Harness) -> None:
    stack = harness.stack(tag="signed-update-backup")
    db_path = Path(stack.db.path)
    base = Path(tempfile.mkdtemp(prefix="su-backup-"))
    try:
        updater, _github = _updater(base, db_path=db_path)
        first = updater.backup_for_update("2.0.0")
        backup = db_path.with_name(db_path.name + ".pre-update-2.0.0.bak")
        t.eq("备份命名带目标版本", Path(first["path"]), backup)
        t.check("首次备份非复用", first["reused"] is False)
        t.eq("备份 integrity=ok", first["integrity"], "ok")
        t.eq("备份文件 0600", stat.S_IMODE(backup.stat().st_mode), 0o600)
        t.eq("备份内容 integrity 复核", check_integrity(backup), "ok")
        second = updater.backup_for_update("2.0.0")
        t.check("同版本备份复用", second["reused"] is True)

        corrupt = db_path.with_name(db_path.name + ".pre-update-2.0.1.bak")
        corrupt.write_bytes(b"not-a-database")
        _err(t, "既有坏备份拒绝复用", "backup_invalid", updater.backup_for_update, "2.0.1")

        missing_base = Path(tempfile.mkdtemp(prefix="su-backup-missing-"))
        try:
            missing, _ = _updater(missing_base)
            try:
                missing.backup_for_update("2.0.0")
            except Exception as exc:  # noqa: BLE001 - LedgerError 原样上抛
                t.check("源库缺失时备份失败", True, type(exc).__name__)
            else:
                t.check("源库缺失时备份失败", False)
        finally:
            import shutil

            shutil.rmtree(missing_base, ignore_errors=True)
    finally:
        import shutil

        shutil.rmtree(base, ignore_errors=True)


# --------------------------------------------------------------------- network
def _network_checks(t: SelfTest, harness: Harness) -> None:
    base = Path(tempfile.mkdtemp(prefix="su-net-"))
    try:
        updater, github = _updater(base)
        t.eq("status 当前版本", updater.status()["current"], "1.0.0")
        t.eq("status 策略", updater.status()["policy"], "manual")
        t.eq("status 公钥数", updater.status()["keys"], 1)
        t.eq("status ready_to_apply", updater.status()["ready_to_apply"], True)
        t.eq("preflight 通过", updater.preflight(), None)

        check = harness.async_run(updater.check)
        t.eq("check 最新版本", check["latest"], "2.0.0")
        t.eq("check 有更新", check["update_available"], True)
        t.eq("check 策略判定 manual", check["decision"]["reason"], "manual")
        t.eq("check 签名算法", check["signatures"]["algorithm"], "Ed25519")
        t.eq("check 密钥指纹数", len(check["signatures"]["keys"]), 1)
        t.eq("check 资产签名齐全", check["assets"]["archive_signature"], True)
        t.eq("check 清单摘要", check["manifest"]["tarball"], "popopx-bot-studio-2.0.0.tar.gz")

        up_to_date, _ = _updater(base, current="2.0.0")
        same = harness.async_run(up_to_date.check)
        t.eq("同版本 check 无更新", same["update_available"], False)
        t.eq("同版本策略 reason", same["decision"]["reason"], "up_to_date")
        prepared_same = harness.async_run(up_to_date.prepare)
        t.eq("同版本 prepare 短路", prepared_same["state"], "up_to_date")

        no_keys, _ = _updater(base, keys=())
        t.eq("无公钥 status enabled=False", no_keys.status()["enabled"], False)
        _err(t, "无公钥 check 拒绝", "update_pubkey_missing", lambda: harness.async_run(no_keys.check))
        _err(t, "无公钥 prepare 拒绝", "update_pubkey_missing", lambda: harness.async_run(no_keys.prepare))

        for sentinel in ("sums", "manifest"):
            broken = _release()
            if sentinel == "sums":
                broken["assets"]["SHA256SUMS.txt"] = broken["assets"]["SHA256SUMS.txt"] + b"\n"
            else:
                broken["assets"]["release-manifest.json"] = broken["assets"]["release-manifest.json"].replace(
                    b'"channel": "stable"', b'"channel": "beta"'
                )
            bad, _ = _updater(base, release=broken)
            _err(
                t,
                f"{sentinel} 篡改拒签",
                "sums_signature_invalid" if sentinel == "sums" else "release_manifest_signature_invalid",
                lambda u=bad: harness.async_run(u.check),
            )

        no_manifest_sig = _release(omit=("release-manifest.json.sig",))
        missing_sig, _ = _updater(base, release=no_manifest_sig)
        _err(t, "缺清单签名资产", "asset_missing", lambda: harness.async_run(missing_sig.check))

        wrong_key = _release(manifest_seed=OTHER_SEED)
        wrong_key_updater, _ = _updater(base, release=wrong_key)
        _err(
            t,
            "错误私钥签发的清单拒绝",
            "release_manifest_signature_invalid",
            lambda: harness.async_run(wrong_key_updater.check),
        )

        version_drift = _release(manifest_extra={"version": "2.0.1"})
        drift, _ = _updater(base, release=version_drift)
        _err(t, "清单版本与 tag 不符", "release_manifest_mismatch", lambda: harness.async_run(drift.check))

        tarball_drift = _release(tarball_name="popopx-bot-studio-2.0.1.tar.gz")
        tarball_bad, _ = _updater(base, release=tarball_drift)
        _err(t, "清单归档名不符", "release_manifest_mismatch", lambda: harness.async_run(tarball_bad.check))

        sha_drift = _release(manifest_extra={"tarball_sha256": "0" * 64})
        sha_bad, _ = _updater(base, release=sha_drift)
        _err(t, "清单摘要与 SHA256SUMS 不符", "release_manifest_mismatch", lambda: harness.async_run(sha_bad.check))

        build_drift = _release(
            mutate=lambda release: release["assets"].__setitem__(
                "BUILD-MANIFEST.json", b'{"schema": "popopx.release.manifest.v1"}'
            )
        )
        build_bad, _ = _updater(base, release=build_drift)
        _err(t, "BUILD-MANIFEST 摘要不符", "manifest_hash_mismatch", lambda: harness.async_run(build_bad.check))

        sums_extra = _release(sums_extra="0" * 64 + "  extra.txt\n")
        extra_bad, _ = _updater(base, release=sums_extra)
        _err(t, "SHA256SUMS 集合多余条目拒绝", "sums_incomplete", lambda: harness.async_run(extra_bad.check))

        prepared = harness.async_run(updater.prepare)
        t.eq("prepare 状态", prepared["state"], "prepared")
        t.eq("prepare 版本", prepared["version"], "2.0.0")
        staged = Path(prepared["staged_dir"])
        t.eq("prepare 落入版本目录", staged, updater.layout.release_dir("2.0.0"))
        t.eq("prepare 后 VERSION 正确", (staged / "VERSION").read_text(encoding="utf-8"), "2.0.0\n")
        t.check("prepare 下载了归档", any(url.endswith(".tar.gz") for url in github.downloads))
        t.eq("prepare 不遗留 staging", list(updater.layout.releases_dir.glob(".staging-*")), [])

        archive_sig_bad = _release(archive_seed=OTHER_SEED)
        sig_bad, _ = _updater(base, release=archive_sig_bad)
        err = _err(
            t,
            "归档 detached 签名被篡改拒绝",
            "archive_signature_invalid",
            lambda: harness.async_run(sig_bad.prepare),
        )
        t.check("归档签名失败也不遗留 staging", not list(sig_bad.layout.releases_dir.glob(".staging-*")))

        unsafe = _release(
            members=_good_members("2.0.0", _build_manifest_bytes("2.0.0"))
            + [{"name": "popopx-bot-studio-2.0.0/../escape.txt", "data": b"x"}]
        )
        unsafe_updater, _ = _updater(base, release=unsafe)
        _err(t, "解包含 .. 拒绝", "archive_invalid", lambda: harness.async_run(unsafe_updater.prepare))

        no_archive = _release(omit=("popopx-bot-studio-2.0.0.tar.gz",))
        missing_archive, _ = _updater(base, release=no_archive)
        _err(t, "缺归档资产", "asset_missing", lambda: harness.async_run(missing_archive.check))

        redirect_release = _release()
        redirect_updater, redirect_github = _updater(base)
        copy_name = "popopx-bot-studio-2.0.0-copy.tar.gz"
        redirect_github.assets[copy_name] = redirect_release["archive"]
        redirect_github.download_redirects = [redirect_github.asset_url(copy_name)]
        redirected = harness.async_run(redirect_updater.prepare)
        t.eq("归档重定向后仍完成准备", redirected["state"], "prepared")

        preflight_base = Path(tempfile.mkdtemp(prefix="su-preflight-"))
        try:
            repo_install = preflight_base / "popopx-bot-studio"
            (repo_install / ".git").mkdir(parents=True)
            repo_updater, _ = _updater(preflight_base, install=repo_install)
            _err(t, "preflight 拒绝 git 工作树", "install_dir_is_repository", repo_updater.preflight)
            host_updater, _ = _updater(
                preflight_base, install=preflight_base / "host-install",
                health_url="http://10.0.0.5:8099/healthz",
            )
            _err(t, "preflight 拒绝非回环健康地址", "health_url_not_loopback", host_updater.preflight)
            no_cmd, _ = _updater(preflight_base, install=preflight_base / "nocmd-install", stop_command=[])
            _err(t, "preflight 缺少停服命令", "rollout_commands_missing", no_cmd.preflight)
        finally:
            import shutil

            shutil.rmtree(preflight_base, ignore_errors=True)
    finally:
        import shutil

        shutil.rmtree(base, ignore_errors=True)


# --------------------------------------------------------------------- rollout
class _Rig:
    def __init__(
        self,
        *,
        with_git: bool = False,
        with_db: bool = True,
        fail_health: bool = False,
        fail_first_start: bool = False,
        stop_code: int = 0,
    ) -> None:
        self.base = Path(tempfile.mkdtemp(prefix="su-rollout-"))
        self.install = self.base / "popopx-bot-studio"
        self.install.mkdir()
        if with_git:
            (self.install / ".git").mkdir()
        (self.install / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        (self.install / "app.py").write_text("print('old')\n", encoding="utf-8")
        (self.install / ".env").write_text("SECRET=old\n", encoding="utf-8")
        (self.install / ".venv").mkdir()
        (self.install / ".venv" / "probe.txt").write_text("venv\n", encoding="utf-8")
        (self.install / "dist").mkdir()
        self.db_path = self.install / "var" / "studio" / "studio.db"
        if with_db:
            self.db_path.parent.mkdir(parents=True)
            _make_ledger(self.db_path)
        self.layout = DeploymentLayout(self.install)
        self.layout.ensure_dirs()
        release = self.layout.releases_dir / "2.0.0"
        release.mkdir()
        (release / "VERSION").write_text("2.0.0\n", encoding="utf-8")
        (release / "app.py").write_text("print('new')\n", encoding="utf-8")
        self.journal = JournalStore(journal_path_for(self.install))
        self.db_after = self.layout.shared_dir / "var" / "studio" / "studio.db"
        self.backup_path = self.db_after.with_name("studio.db.pre-update-2.0.0.bak")
        self.fail_health = fail_health
        self.fail_first_start = fail_first_start
        self.stop_code = stop_code
        self.calls: List[Tuple[str, List[str]]] = []
        self.resume_reasons: List[str] = []
        self.start_calls = 0
        self.sleeps: List[float] = []
        self.ticks = 0

    def runner(self, argv: Sequence[str], cwd: Path) -> Tuple[int, str]:
        self.calls.append((Path(cwd).name, list(argv)))
        if list(argv) == ["stop"]:
            return self.stop_code, "stop" if self.stop_code == 0 else "stop-boom"
        if list(argv) == ["start"]:
            self.start_calls += 1
            if self.fail_first_start and self.start_calls == 1:
                return 5, "start-boom"
            if self.start_calls == 1:
                mutate = self.db_after if self.db_after.exists() else self.db_path
                import sqlite3

                conn = sqlite3.connect(str(mutate))
                try:
                    conn.execute("INSERT INTO rig_marker (value) VALUES ('mutated')")
                    conn.commit()
                finally:
                    conn.close()
        return 0, "ok"

    def prober(self, url: str, version: str, timeout: float) -> Tuple[bool, str]:
        if self.fail_health and version == "2.0.0":
            return False, "health_boom"
        return True, "ok"

    def clock(self) -> float:
        self.ticks += 1
        return float(self.ticks)

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(float(seconds))

    def resume(self, reason: str) -> None:
        self.resume_reasons.append(str(reason))

    def controller(self) -> RolloutController:
        return RolloutController(
            layout=self.layout,
            journal=self.journal,
            db_path=self.db_after,
            backup_path=self.backup_path,
            from_version="1.0.0",
            to_version="2.0.0",
            stop_command=["stop"],
            start_command=["start"],
            health_url="http://127.0.0.1:8099/healthz",
            health_timeout=2.0,
            poll_interval=0.01,
            runner=self.runner,
            prober=self.prober,
            resume_hook=self.resume,
            sleep=self.sleep,
            clock=self.clock,
        )

    def cleanup(self) -> None:
        import shutil

        shutil.rmtree(self.base, ignore_errors=True)


def _rollout_success(t: SelfTest) -> None:
    rig = _Rig()
    try:
        result = rig.controller().run()
        t.eq("成功切换状态 completed", result["state"], "completed")
        t.eq("成功切换后活跃版本", result["active"], "2.0.0")
        t.eq("切换后旧版本仍可回滚", rig.layout.release_dir("1.0.0").is_dir(), True)
        t.eq("新版本文件生效", (rig.install / "app.py").read_text(encoding="utf-8"), "print('new')\n")
        t.eq("共享环境保留", (rig.install / ".env").read_text(encoding="utf-8"), "SECRET=old\n")
        t.eq("数据库备份存在", rig.backup_path.is_file(), True)
        t.eq("数据库备份 0600", stat.S_IMODE(rig.backup_path.stat().st_mode), 0o600)
        t.eq("数据库备份 integrity=ok", check_integrity(rig.backup_path), "ok")
        t.eq("成功 run 未触发回滚", rig.resume_reasons, [])
        t.eq("停服再启动的顺序", [argv for _cwd, argv in rig.calls], [["stop"], ["start"]])
        journal = rig.journal.read() or {}
        t.eq("journal 终态 completed", journal.get("phase"), "completed")
        t.eq("journal 记录 from/to", (journal.get("from_version"), journal.get("to_version")), ("1.0.0", "2.0.0"))
        t.check("journal 有健康证据", str(journal.get("health") or "") == "ok")
        t.eq("journal 文件 0600", stat.S_IMODE(rig.journal.path.stat().st_mode), 0o600)
        t.eq("服务端升级过程写迁移行", "mutated" in _marker_values(rig.db_after), True)
    finally:
        rig.cleanup()


def _rollout_health_rollback(t: SelfTest) -> None:
    rig = _Rig(fail_health=True)
    try:
        _err(t, "健康失败上报 health_probe_failed", "health_probe_failed", rig.controller().run)
        t.eq("健康失败回滚后活跃版本", rig.layout.active_version(), "1.0.0")
        journal = rig.journal.read() or {}
        t.eq("健康失败 journal 终态", journal.get("phase"), "rolled_back")
        t.eq("健康失败原因", journal.get("reason"), "health_failed")
        t.eq("健康失败恢复数据库", (journal.get("restore") or {}).get("restored"), True)
        t.eq("回滚恢复数据库快照", _marker_values(rig.db_after), ["original"])
        t.eq("健康失败重启旧版本", rig.resume_reasons, [])
        t.eq("健康失败调用顺序", [argv for _cwd, argv in rig.calls], [["stop"], ["start"], ["stop"], ["start"]])
        t.check("健康失败也执行了探测", rig.fail_health and journal.get("healthy") is True)
    finally:
        rig.cleanup()


def _rollout_start_failure(t: SelfTest) -> None:
    rig = _Rig(fail_first_start=True)
    try:
        _err(t, "新版本启动失败上报", "health_probe_failed", rig.controller().run)
        journal = rig.journal.read() or {}
        t.eq("启动失败原因", journal.get("reason"), "start_failed")
        t.eq("启动失败回滚终态", journal.get("phase"), "rolled_back")
        t.eq("启动失败旧版本重启", journal.get("start_exit"), 0)
        t.eq("启动失败后活跃旧版本", rig.layout.active_version(), "1.0.0")
        t.eq("启动失败数据库恢复", _marker_values(rig.db_after), ["original"])
    finally:
        rig.cleanup()


def _rollout_pre_switch_failures(t: SelfTest) -> None:
    stop_rig = _Rig(stop_code=7)
    try:
        _err(t, "停服失败中止", "update_stop_failed", stop_rig.controller().run)
        journal = stop_rig.journal.read() or {}
        t.eq("停服失败阶段", journal.get("stage"), "stop")
        t.eq("停服失败不迁移目录", stop_rig.layout.state(), "real")
        t.eq("停服失败通知恢复认领", stop_rig.resume_reasons, ["stop_failed"])
    finally:
        stop_rig.cleanup()

    git_rig = _Rig(with_git=True)
    try:
        _err(t, "git 工作树拒绝在线更新", "install_dir_is_repository", git_rig.controller().run)
        journal = git_rig.journal.read() or {}
        t.eq("bootstrap 失败阶段", journal.get("stage"), "bootstrap_failed")
        t.eq("bootstrap 失败重启旧版本", git_rig.resume_reasons, ["bootstrap_failed"])
        t.eq("bootstrap 失败后目录未迁移", git_rig.layout.state(), "real")
    finally:
        git_rig.cleanup()

    backup_rig = _Rig(with_db=False)
    try:
        _err(t, "数据库缺失导致备份失败", "update_backup_failed", backup_rig.controller().run)
        journal = backup_rig.journal.read() or {}
        t.eq("备份失败阶段", journal.get("stage"), "backup_failed")
        t.eq("备份失败未切版本", backup_rig.layout.active_version(), "1.0.0")
        t.eq("备份失败重启旧版本", backup_rig.resume_reasons, ["backup_failed"])
    finally:
        backup_rig.cleanup()


def _rollout_manual_rollback(t: SelfTest) -> None:
    rig = _Rig()
    try:
        rig.controller().run()
        self_controller = rig.controller()
        manual = self_controller.rollback("manual")
        t.eq("手动回滚状态", manual["state"], "rolled_back")
        t.eq("手动回滚后活跃版本", rig.layout.active_version(), "1.0.0")
        t.eq("手动回滚恢复数据库", _marker_values(rig.db_after), ["original"])
        journal = rig.journal.read() or {}
        t.eq("手动回滚 journal 终态", journal.get("phase"), "rolled_back")
        t.eq("手动回滚原因", journal.get("reason"), "manual")
        t.eq("手动回滚旧版本健康", journal.get("healthy"), True)
        again = rig.controller().rollback("manual")
        t.eq("重复回滚幂等（已在旧版本）", again["state"], "rolled_back")
    finally:
        rig.cleanup()

    no_journal = _Rig()
    try:
        controller = no_journal.controller()
        _err(t, "缺 journal 回滚拒绝", "rollback_target_missing", controller.rollback, "manual")
    finally:
        no_journal.cleanup()


def _rollout_probe_helpers(t: SelfTest) -> None:
    ok, detail = http_health_probe("http://10.1.2.3:8099/healthz", "1.0.0", 0.1)
    t.eq("健康探测拒绝非回环地址", (ok, detail), (False, "health_url_not_loopback"))


# --------------------------------------------------------------- updater flow
def _updater_flow_checks(t: SelfTest, harness: Harness) -> None:
    stack = harness.stack(tag="signed-update-flow")
    worker = stack.dispatch_worker
    base = Path(tempfile.mkdtemp(prefix="su-flow-"))
    try:
        spawns: List[Tuple[List[str], Path, Dict[str, str]]] = []

        def spawn(args: List[str], cwd: Path, env: Dict[str, str]) -> Any:
            spawns.append((list(args), Path(cwd), dict(env)))
            return object()

        updater, _github = _updater(
            base,
            spawn=spawn,
            db_path=base / "popopx-bot-studio" / "var" / "studio" / "studio.db",
        )
        prepared = harness.async_run(updater.prepare)
        journal = updater.write_prepared_journal(
            prepared, trace_id="upd-trace-flow", actor="selftest", drain={"drained": True}
        )
        t.eq("写 journal 后 phase=prepared", journal["phase"], "prepared")
        t.eq("journal 记录 trace", journal["trace_id"], "upd-trace-flow")
        t.eq("journal 记录升级后数据库路径", Path(journal["db_path"]), updater.layout.shared_dir / "var/studio/studio.db")
        t.check("journal 备份名带目标版本", str(journal["backup_path"]).endswith(".pre-update-2.0.0.bak"))
        t.eq("journal 记录启动命令", journal["start_command"], ["/bin/true"])
        t.eq("journal 记录健康地址", journal["health_url"], "http://127.0.0.1:8099/healthz")
        t.eq("journal 记录 actor", journal["actor"], "selftest")
        status = updater.status()
        t.eq("status 看到待完成 journal", status["journal_pending"], True)
        t.eq("status journal phase", status["journal_phase"], "prepared")
        summary = updater.journal_summary()
        t.eq("journal_summary 待完成", summary["pending"], True)
        t.eq("journal_summary 目标版本", summary["to"], "2.0.0")
        recovery = updater.recover_on_start()
        t.eq("启动恢复提示待完成", recovery["pending"], True)
        t.check("启动恢复提示措辞", "未完成" in recovery["warning"])
        _err(
            t,
            "已存在 journal 时拒绝再次升级",
            "update_in_progress",
            lambda: harness.async_run(updater.apply_from_service, worker=worker, workflows_active=lambda: 0),
        )

        fresh_base = Path(tempfile.mkdtemp(prefix="su-flow-apply-"))
        try:
            applied, _ = _updater(
                fresh_base,
                spawn=lambda args, cwd, env: spawns.append((list(args), Path(cwd), dict(env))) or object(),
            )
            result = harness.async_run(
                applied.apply_from_service,
                worker=worker,
                workflows_active=lambda: 0,
                trace_id="upd-trace-apply",
                grace=5.0,
            )
            t.eq("服务端升级返回 scheduled", result["state"], "scheduled")
            t.eq("服务端升级记录 trace", result["trace_id"], "upd-trace-apply")
            t.eq("服务端升级目标版本", result["to"], "2.0.0")
            t.eq("服务端升级排空成功", result["drain"]["drain"]["drained"], True)
            t.eq("升级流程暂停认领", worker.drain_status()["draining"], True)
            t.check("升级触发 detached rollout", any("--journal" in args and "update" in args for args, _c, _e in spawns))
            scheduled = applied.journal.read() or {}
            t.eq("服务端升级 journal phase", scheduled.get("phase"), "prepared")
            t.eq("服务端升级 journal drain", (scheduled.get("drain") or {}).get("drain", {}).get("drained"), True)
            t.check("spawn 环境带管理令牌键", any("STUDIO_ADMIN_TOKEN" in env for _a, _c, env in spawns))
            worker.resume_claims()
        finally:
            import shutil

            shutil.rmtree(fresh_base, ignore_errors=True)

        fail_base = Path(tempfile.mkdtemp(prefix="su-flow-spawnfail-"))
        try:
            failing, _ = _updater(fail_base, spawn=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no spawn")))
            _err(
                t,
                "spawn 失败上报",
                "rollout_spawn_failed",
                lambda: harness.async_run(failing.apply_from_service, worker=worker, workflows_active=lambda: 0),
            )
            journal = failing.journal.read() or {}
            t.eq("spawn 失败 journal 终态", journal.get("phase"), "failed")
            t.eq("spawn 失败阶段", journal.get("stage"), "spawn")
            t.eq("spawn 失败恢复认领", worker.drain_status()["draining"], False)
        finally:
            import shutil

            shutil.rmtree(fail_base, ignore_errors=True)

        timeout_base = Path(tempfile.mkdtemp(prefix="su-flow-drain-timeout-"))
        try:
            leased_task, _ = _submit(stack, "su-flow-leased-1")
            _lease_job(stack, leased_task)
            timeout_updater, _ = _updater(timeout_base, spawn=lambda *a, **k: object())
            _err(
                t,
                "活跃租约阻止升级",
                "drain_timeout",
                lambda: harness.async_run(
                    timeout_updater.apply_from_service, worker=worker, grace=0.05, workflows_active=lambda: 0
                ),
            )
            t.eq("活跃租约不写 journal", timeout_updater.journal.read(), None)
            t.eq("活跃租约失败后恢复认领", worker.drain_status()["draining"], False)
            _finish_job(stack, leased_task)
        finally:
            import shutil

            shutil.rmtree(timeout_base, ignore_errors=True)

        wf_base = Path(tempfile.mkdtemp(prefix="su-flow-wf-"))
        try:
            wf_updater, _ = _updater(wf_base, spawn=lambda *a, **k: object())
            _err(
                t,
                "运行中的工作流阻止升级",
                "workflows_active",
                lambda: harness.async_run(
                    wf_updater.apply_from_service,
                    worker=worker,
                    workflows_active=lambda: 2,
                    grace=0.05,
                ),
            )
            t.eq("工作流阻止后恢复认领", worker.drain_status()["draining"], False)
        finally:
            import shutil

            shutil.rmtree(wf_base, ignore_errors=True)

        rollback_base = Path(tempfile.mkdtemp(prefix="su-flow-rollback-"))
        try:
            rb_updater, _ = _updater(rollback_base, spawn=lambda args, cwd, env: spawns.append((list(args), Path(cwd), dict(env))) or object())
            rb_prepared = harness.async_run(rb_updater.prepare)
            rb_updater.write_prepared_journal(rb_prepared, trace_id="upd-trace-rb", actor="selftest")
            rb_updater.layout.ensure_dirs()
            (rb_updater.layout.releases_dir / "1.0.0").mkdir()
            rolled = harness.async_run(
                rb_updater.rollback_from_service,
                worker=worker,
                workflows_active=lambda: 0,
                trace_id="upd-trace-rb",
            )
            t.eq("服务端回滚返回 scheduled", rolled["state"], "rollback_scheduled")
            t.eq("服务端回滚目标", rolled["to"], "1.0.0")
            t.eq("回滚流程暂停认领", worker.drain_status()["draining"], True)
            t.check("回滚触发 detached rollout", any("rollback" in args for args, _c, _e in spawns))
            t.eq("回滚后 journal phase", (rb_updater.journal.read() or {}).get("phase"), "rollback_scheduled")
            worker.resume_claims()
        finally:
            import shutil

            shutil.rmtree(rollback_base, ignore_errors=True)

        empty_base = Path(tempfile.mkdtemp(prefix="su-flow-rb-empty-"))
        try:
            empty_updater, _ = _updater(empty_base)
            _err(
                t,
                "无 journal 时拒绝回滚",
                "rollback_no_journal",
                lambda: harness.async_run(empty_updater.rollback_from_service, worker=worker),
            )
        finally:
            import shutil

            shutil.rmtree(empty_base, ignore_errors=True)

        manual_updater, github = _updater(Path(tempfile.mkdtemp(prefix="su-flow-auto-")))
        try:
            t.eq("manual 策略 auto_cycle 短路", harness.async_run(
                manual_updater.auto_cycle, worker=worker
            )["state"], "manual")
            t.eq("manual 短路不联网", github.calls, [])
            t.eq("manual 短路不改 last_check", manual_updater.last_check["state"], "never")
            t.check("策略集合与配置一致", set(POLICIES) == {"manual", "security_only", "auto"})
        finally:
            import shutil

            shutil.rmtree(manual_updater.install_dir.parent, ignore_errors=True)

        security_base = Path(tempfile.mkdtemp(prefix="su-flow-security-"))
        try:
            security_updater, _ = _updater(security_base, policy="security_only")
            skipped = harness.async_run(security_updater.auto_cycle, worker=worker)
            t.eq("security_only 跳过普通版本", (skipped["state"], skipped["reason"]), ("skipped", "not_security_release"))
            secured, _ = _updater(
                security_base,
                policy="security_only",
                release=_release(security=True),
                stop_command=[],
                start_command=[],
            )
            t.eq(
                "security_only 放行安全版本但缺命令",
                harness.async_run(secured.auto_cycle, worker=worker)["reason"],
                "rollout_commands_missing",
            )
            auto_no_cmd, _ = _updater(security_base, policy="auto", stop_command=[], start_command=[])
            t.eq(
                "auto 策略缺命令也跳过",
                harness.async_run(auto_no_cmd.auto_cycle, worker=worker)["reason"],
                "rollout_commands_missing",
            )
        finally:
            import shutil

            shutil.rmtree(security_base, ignore_errors=True)
    finally:
        import shutil

        shutil.rmtree(base, ignore_errors=True)


# ------------------------------------------------------------------ config
def _config_checks(t: SelfTest, harness: Harness) -> None:
    settings = harness.settings(
        POPOPX_STUDIO_AUTO_UPDATE="auto",
        POPOPX_STUDIO_UPDATE_PUBKEY=PUB,
        POPOPX_STUDIO_UPDATE_STOP_COMMAND='["/bin/true"]',
        POPOPX_STUDIO_UPDATE_START_COMMAND='["/bin/true", "serve"]',
        POPOPX_STUDIO_UPDATE_GRACE_SECONDS="45",
        POPOPX_STUDIO_UPDATE_POLL_INTERVAL="2.5",
        POPOPX_STUDIO_UPDATE_HEALTH_TIMEOUT="90",
    )
    t.eq("默认策略可改 auto", settings.studio_auto_update, "auto")
    t.eq("公钥进 Settings", settings.studio_update_pubkey, PUB)
    t.eq("停服命令按 argv 解析", settings.studio_update_stop_command, ["/bin/true"])
    t.eq("启动命令保留多段", settings.studio_update_start_command, ["/bin/true", "serve"])
    t.eq("宽限秒数解析", settings.studio_update_grace_seconds, 45.0)
    t.eq("轮询间隔解析", settings.studio_update_poll_interval, 2.5)
    t.eq("健康超时解析", settings.studio_update_health_timeout, 90.0)
    t.eq("默认策略仍是 manual", harness.settings().studio_auto_update, "manual")

    _cfg_err(t, "未知策略拒绝", "POPOPX_STUDIO_AUTO_UPDATE", harness, POPOPX_STUDIO_AUTO_UPDATE="sometimes")
    _cfg_err(t, "安装目录必须绝对路径", "绝对路径", harness, POPOPX_STUDIO_UPDATE_INSTALL_DIR="relative/place")
    _cfg_err(
        t,
        "健康地址只允许回环",
        "只允许回环",
        harness,
        POPOPX_STUDIO_UPDATE_HEALTH_URL="http://10.1.2.3:8099/healthz",
    )
    _cfg_err(t, "命令 JSON 非法拒绝", "不是合法 JSON", harness, POPOPX_STUDIO_UPDATE_STOP_COMMAND="stop")
    _cfg_err(t, "命令数组为空拒绝", "非空字符串数组", harness, POPOPX_STUDIO_UPDATE_STOP_COMMAND="[]")
    _cfg_err(t, "命令项非字符串拒绝", "每一项", harness, POPOPX_STUDIO_UPDATE_STOP_COMMAND='["stop", 1]')
    _cfg_err(t, "宽限秒数负数拒绝", "超出允许范围", harness, POPOPX_STUDIO_UPDATE_GRACE_SECONDS="-1")
    _cfg_err(t, "宽限秒数上限拒绝", "超出允许范围", harness, POPOPX_STUDIO_UPDATE_GRACE_SECONDS="601")
    _cfg_err(t, "轮询间隔过小拒绝", "超出允许范围", harness, POPOPX_STUDIO_UPDATE_POLL_INTERVAL="0.01")
    _cfg_err(t, "健康超时非数字拒绝", "必须是数字", harness, POPOPX_STUDIO_UPDATE_HEALTH_TIMEOUT="soon")
    _err(
        t,
        "非法公钥在 from_settings 拒绝",
        "update_pubkey_invalid",
        SignedUpdater.from_settings,
        harness.settings(POPOPX_STUDIO_UPDATE_PUBKEY="short"),
    )


# ---------------------------------------------------------------------- API
class _FakeJournal:
    def __init__(self, payload: Optional[Dict[str, Any]] = None) -> None:
        self.payload = dict(payload or {})
        self.path = Path(tempfile.mkdtemp(prefix="su-fake-journal-")) / "journal.json"

    def read(self) -> Optional[Dict[str, Any]]:
        return dict(self.payload) if self.payload else None

    def write(self, payload: Mapping[str, Any]) -> Dict[str, Any]:
        self.payload = dict(payload)
        return dict(self.payload)

    def clear(self) -> None:
        self.payload = {}


class _FakeUpdater:
    def __init__(
        self,
        *,
        current: str = "1.2.0",
        journal: Optional[Dict[str, Any]] = None,
        check_error: Optional[UpdateError] = None,
        apply_error: Optional[UpdateError] = None,
        rollback_error: Optional[UpdateError] = None,
    ) -> None:
        self.current_version = current
        self.journal = _FakeJournal(journal)
        self.check_error = check_error
        self.apply_error = apply_error
        self.rollback_error = rollback_error
        self.check_calls = 0
        self.applied: List[Dict[str, Any]] = []
        self.rolled: List[Dict[str, Any]] = []

    def status(self) -> Dict[str, Any]:
        entry = self.journal.read()
        phase = str((entry or {}).get("phase") or "")
        return {
            "ok": True,
            "enabled": True,
            "current": self.current_version,
            "policy": "manual",
            "key_source": "env",
            "keys": 1,
            "key_fingerprints": ["ed25519:" + "a" * 16],
            "install_dir": "/srv/popopx-studio",
            "layout": {"state": "managed", "active": "1.2.0"},
            "health_url": "http://127.0.0.1:8090/healthz",
            "commands": {"stop": True, "start": True, "restart": False},
            "ready_to_apply": True,
            "journal": entry,
            "journal_phase": phase,
            "journal_pending": bool(phase and phase not in TERMINAL_PHASES),
            "last_check": {"state": "never"},
            "last_prepared": {"state": "never"},
        }

    async def check(self) -> Dict[str, Any]:
        self.check_calls += 1
        if self.check_error is not None:
            raise self.check_error
        return {
            "ok": True,
            "state": "checked",
            "current": self.current_version,
            "latest": "2.0.0",
            "update_available": True,
            "policy": "manual",
            "decision": {"policy": "manual", "allowed": False, "reason": "manual"},
            "security": False,
            "channel": "stable",
            "manifest": {"version": "2.0.0"},
            "assets": {"archive": "popopx-bot-studio-2.0.0.tar.gz"},
            "signatures": {"algorithm": "Ed25519", "keys": ["ed25519:" + "a" * 16], "key_source": "env"},
        }

    async def apply_from_service(self, **kwargs: Any) -> Dict[str, Any]:
        self.applied.append(dict(kwargs))
        if self.apply_error is not None:
            raise self.apply_error
        return {"ok": True, "state": "scheduled", "trace_id": kwargs.get("trace_id"), "to": "2.0.0"}

    async def rollback_from_service(self, **kwargs: Any) -> Dict[str, Any]:
        self.rolled.append(dict(kwargs))
        if self.rollback_error is not None:
            raise self.rollback_error
        return {"ok": True, "state": "rollback_scheduled", "trace_id": kwargs.get("trace_id"), "to": "1.1.0"}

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


def _api_checks(t: SelfTest, harness: Harness) -> None:
    stack = harness.stack(tag="signed-update-api")
    fake = _FakeUpdater(journal={
        "phase": "prepared",
        "trace_id": "upd-trace-1",
        "from_version": "1.1.0",
        "to_version": "2.0.0",
        "updated_at_ms": int(NOW_S * 1000),
    })
    stack.signed_updates = fake
    client, _stack = harness.client(stack)
    auth = harness.auth()

    denied = client.get("/api/admin/ops/update/status")
    t.eq("更新状态未鉴权 401", denied.status_code, 401)

    status = client.get("/api/admin/ops/update/status", headers=auth)
    t.eq("更新状态 200", status.status_code, 200)
    payload = status.json()
    t.eq("更新状态 ok", payload.get("ok"), True)
    update = payload["update"]
    t.eq("更新状态当前版本", update["current"], "1.2.0")
    t.eq("更新状态密钥数", update["keys"], 1)
    t.eq("更新状态 ready", update["ready_to_apply"], True)
    t.eq("更新状态 journal phase", update["journal_phase"], "prepared")
    t.eq("更新状态带 worker_drain", update["worker_drain"]["draining"], False)
    t.check("更新状态带活跃工作流计数", isinstance(update["active_workflow_runs"], int))

    security = stack.ops.panel("security_center")["signed_update"]
    t.eq("安全面板带签名更新", (security["enabled"], security["keys"]), (True, 1))
    resources = stack.ops.panel("resource_center")
    t.eq("资源面板带排空状态", resources["worker_drain"]["draining"], False)
    t.eq("资源面板带签名更新", resources["signed_update"]["current"], "1.2.0")

    checked = client.post("/api/admin/ops/update/check", headers=auth, json={"trace_id": "upd-trace-1"})
    t.eq("手动检查 200", checked.status_code, 200)
    t.eq("手动检查回显 trace", checked.json()["trace_id"], "upd-trace-1")
    t.eq("手动检查调用 updater", fake.check_calls, 1)
    row = next(
        (item for item in stack.db.list_admin_audit(limit=100) if item["action"] == "self_update.check"),
        None,
    )
    t.check("手动检查落审计", row is not None)
    t.eq("审计目标带 trace_id", (row or {}).get("target"), "update:upd-trace-1")

    fake.check_error = UpdateError("release_lookup_failed", "GitHub 返回 HTTP 500", status_code=502)
    failed = client.post("/api/admin/ops/update/check", headers=auth, json={"trace_id": "upd-trace-err"})
    t.eq("检查失败回传状态码", failed.status_code, 502)
    t.eq("检查失败错误码", failed.json().get("error"), "release_lookup_failed")
    t.eq("检查失败也回显 trace", failed.json().get("trace_id"), "upd-trace-err")
    fake.check_error = None

    drained = client.post("/api/admin/ops/update/drain", headers=auth, json={"timeout": 0.05, "trace_id": "upd-trace-1"})
    t.eq("排空路由 200", drained.status_code, 200)
    t.eq("排空路由结果", drained.json()["drain"]["drained"], True)
    t.check(
        "排空路由落审计",
        any(item["action"] == "self_update.drain" for item in stack.db.list_admin_audit(limit=100)),
    )
    resumed = client.post("/api/admin/ops/update/resume", headers=auth, json={"reason": "self-test", "trace_id": "upd-trace-1"})
    t.eq("恢复路由 200", resumed.status_code, 200)
    t.eq("恢复路由结果", resumed.json()["drain"]["draining"], False)
    t.check(
        "恢复路由落审计",
        any(item["action"] == "self_update.resume" for item in stack.db.list_admin_audit(limit=100)),
    )
    bad_timeout = client.post("/api/admin/ops/update/drain", headers=auth, json={"timeout": "long"})
    t.eq("排空超时参数非法 400", bad_timeout.status_code, 400)
    t.eq("排空超时参数错误码", bad_timeout.json()["error"], "timeout_invalid")

    mismatch = client.post(
        "/api/admin/ops/update/apply", headers=auth, json={"confirm": "1.1.0", "trace_id": "upd-trace-1"}
    )
    t.eq("升级确认版本不符 409", mismatch.status_code, 409)
    t.eq("确认版本不符不调用 updater", fake.applied, [])
    applied = client.post(
        "/api/admin/ops/update/apply",
        headers=auth,
        json={"confirm": "1.2.0", "trace_id": "upd-trace-1", "grace": 7},
    )
    t.eq("升级路由 200", applied.status_code, 200)
    t.eq("升级路由返回 scheduled", applied.json()["result"]["state"], "scheduled")
    t.eq("升级路由传 grace", fake.applied[0]["grace"], 7.0)
    t.eq("升级路由传 trace", fake.applied[0]["trace_id"], "upd-trace-1")
    t.check("升级路由带操作者指纹", str(fake.applied[0]["actor"]).startswith("admin-sha256:"))
    t.check(
        "升级路由落审计",
        any(item["action"] == "self_update.apply" for item in stack.db.list_admin_audit(limit=100)),
    )
    fake.apply_error = UpdateError("drain_timeout", "仍有 2 个活跃租约", status_code=409)
    refused = client.post(
        "/api/admin/ops/update/apply", headers=auth, json={"confirm": "1.2.0", "trace_id": "upd-trace-err"}
    )
    t.eq("升级失败回传状态码", refused.status_code, 409)
    t.eq("升级失败错误码", refused.json()["error"], "drain_timeout")
    fake.apply_error = None

    rb_mismatch = client.post(
        "/api/admin/ops/update/rollback", headers=auth, json={"confirm": "1.0.0", "trace_id": "upd-trace-1"}
    )
    t.eq("回滚确认版本不符 409", rb_mismatch.status_code, 409)
    rb_target = client.post(
        "/api/admin/ops/update/rollback",
        headers=auth,
        json={"confirm": "1.2.0", "trace_id": "upd-trace-1", "to": "1.0.0"},
    )
    t.eq("回滚目标不符 409", rb_target.status_code, 409)
    t.eq("回滚目标不符错误码", rb_target.json()["error"], "rollback_target_mismatch")
    t.eq("回滚目标不符不调用 updater", fake.rolled, [])
    rolled = client.post(
        "/api/admin/ops/update/rollback",
        headers=auth,
        json={"confirm": "1.2.0", "trace_id": "upd-trace-1", "to": "1.1.0"},
    )
    t.eq("回滚路由 200", rolled.status_code, 200)
    t.eq("回滚路由返回 scheduled", rolled.json()["result"]["state"], "rollback_scheduled")
    t.check("回滚路由传操作者", bool(fake.rolled[0].get("actor")))
    t.check(
        "回滚路由落审计",
        any(item["action"] == "self_update.rollback" for item in stack.db.list_admin_audit(limit=100)),
    )
    fake.rollback_error = UpdateError("already_rolled_back", "当前已经是 1.1.0", status_code=409)
    rb_err = client.post(
        "/api/admin/ops/update/rollback", headers=auth, json={"confirm": "1.2.0", "trace_id": "upd-trace-err"}
    )
    t.eq("回滚失败回传状态码", rb_err.status_code, 409)
    t.eq("回滚失败错误码", rb_err.json()["error"], "already_rolled_back")
    fake.rollback_error = None

    trace = stack.ops.trace(trace_id="upd-trace-1")
    actions = {item["action"] for item in trace["updates"]["audit"]}
    t.check("trace 串起检查审计", "self_update.check" in actions)
    t.check("trace 串起升级审计", "self_update.apply" in actions)
    t.check("trace 串起回滚审计", "self_update.rollback" in actions)
    t.eq("trace 命中 journal", trace["updates"]["journal"].get("phase"), "prepared")
    kinds = [item for item in trace["timeline"] if item["kind"] == "system_update"]
    t.check("时间线含系统更新条目", len(kinds) >= 2)
    t.check("时间线含 journal 条目", any(item["id"] == "journal" for item in kinds))
    t.check("trace 不泄露令牌", "self-test-token" not in json.dumps(trace, ensure_ascii=False))

    stack.signed_updates = None
    t.eq("组件缺席状态 503", client.get("/api/admin/ops/update/status", headers=auth).status_code, 503)
    t.eq(
        "组件缺席检查 503",
        client.post("/api/admin/ops/update/check", headers=auth, json={}).status_code,
        503,
    )
    t.eq(
        "组件缺席升级 503",
        client.post("/api/admin/ops/update/apply", headers=auth, json={"confirm": "1.2.0"}).status_code,
        503,
    )
    t.eq(
        "组件缺席回滚 503",
        client.post("/api/admin/ops/update/rollback", headers=auth, json={"confirm": "1.2.0"}).status_code,
        503,
    )
    stack.signed_updates = fake


# ---------------------------------------------------------------------- CLI
def _cli_checks(t: SelfTest, harness: Harness) -> None:
    install = harness.root / "cli-install"
    install.mkdir()
    env = harness.env(
        POPOPX_STUDIO_UPDATE_PUBKEY=PUB,
        POPOPX_STUDIO_AUTO_UPDATE="auto",
        POPOPX_STUDIO_UPDATE_INSTALL_DIR=str(install),
        POPOPX_STUDIO_UPDATE_STOP_COMMAND='["/bin/true"]',
        POPOPX_STUDIO_UPDATE_START_COMMAND='["/bin/true"]',
    )
    env["PYTHONPATH"] = str(STUDIO_DIR) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "updater", *args],
            cwd=str(STUDIO_DIR),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    version = run("--version")
    t.eq("CLI --version 退出码", version.returncode, 0)
    t.eq("CLI --version 输出", version.stdout.strip(), APP_VERSION)

    status = run("update", "status", "--json")
    t.eq("CLI status 退出码", status.returncode, 0)
    payload = json.loads(status.stdout)
    t.eq("CLI status current", payload["current"], APP_VERSION)
    t.eq("CLI status policy", payload["policy"], "auto")
    t.eq("CLI status keys", payload["keys"], 1)
    t.eq("CLI status install_dir", payload["install_dir"], str(install))
    t.eq("CLI status layout", payload["layout"]["state"], "real")
    t.eq(
        "CLI status 默认健康地址回环且就绪",
        (payload["health_url"], payload["ready_to_apply"]),
        ("http://127.0.0.1:8090/healthz", True),
    )

    text = run("update", "status")
    t.eq("CLI 文本状态退出码", text.returncode, 0)
    t.contains("CLI 文本状态含 policy", text.stdout, "policy=auto")
    t.contains("CLI 文本状态含 layout", text.stdout, "layout=real")

    confirm = run("update", "apply")
    t.eq("CLI apply 未确认退出 2", confirm.returncode, 2)
    t.contains("CLI apply 提示确认", confirm.stderr, "--yes")
    t.check("仓库根有 popopx-studio 启动器", (STUDIO_DIR.parent / "popopx-studio").is_file())


# --------------------------------------------------------------------- group
def group_signed_update(t: SelfTest, harness: Harness) -> None:
    _manifest_checks(t)
    _policy_checks(t)
    _layout_missing(t)
    _layout_checks(t)
    _layout_refusals(t)
    _journal_checks(t)
    _drain_checks(t, harness)
    _backup_checks(t, harness)
    _network_checks(t, harness)
    _rollout_success(t)
    _rollout_health_rollback(t)
    _rollout_start_failure(t)
    _rollout_pre_switch_failures(t)
    _rollout_manual_rollback(t)
    _rollout_probe_helpers(t)
    _updater_flow_checks(t, harness)
    _config_checks(t, harness)
    _api_checks(t, harness)
    _cli_checks(t, harness)


GROUPS: Dict[str, Any] = {
    "signed_update": group_signed_update,
}


__all__ = ("GROUPS",)
