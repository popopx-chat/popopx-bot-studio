"""双目录发布布局：`<install>` 符号链接 + `<install>.releases/<version>` + shared。

原子切换只替换符号链接；`.env/.venv/var/dist` 等运行期条目落在 shared，
版本目录内以相对链接指回，升级不会丢数据。
"""

from __future__ import annotations

import os
import secrets
import shutil
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from app.auto_update import (
    PRESERVED_ENTRIES,
    UpdateError,
    parse_version,
    version_key,
)


class DeploymentLayout:
    def __init__(self, install_dir: Path) -> None:
        self.install_dir = Path(os.path.abspath(str(install_dir)))
        self.releases_dir = self.install_dir.with_name(self.install_dir.name + ".releases")
        self.shared_dir = self.releases_dir / "shared"

    # ------------------------------------------------------------- inspection
    def is_managed(self) -> bool:
        return self.install_dir.is_symlink()

    def state(self) -> str:
        if self.install_dir.is_symlink():
            return "managed" if self.active_version() else "foreign_symlink"
        if self.install_dir.is_dir():
            return "real"
        return "missing"

    def active_version(self) -> str:
        if not self.install_dir.is_symlink():
            return ""
        try:
            target = Path(os.readlink(self.install_dir))
        except OSError:
            return ""
        if not target.is_absolute():
            target = self.install_dir.parent / target
        try:
            resolved = target.resolve(strict=False)
            rel = resolved.relative_to(self.releases_dir.resolve(strict=False))
        except (OSError, ValueError):
            return ""
        if len(rel.parts) != 1:
            return ""
        try:
            parse_version(rel.parts[0])
        except UpdateError:
            return ""
        return rel.parts[0]

    def release_dir(self, version: str) -> Path:
        parse_version(str(version))
        return self.releases_dir / str(version)

    def list_releases(self) -> List[str]:
        if not self.releases_dir.is_dir():
            return []
        found: List[str] = []
        for entry in self.releases_dir.iterdir():
            if entry.name == "shared" or entry.is_symlink() or not entry.is_dir():
                continue
            try:
                parse_version(entry.name)
            except UpdateError:
                continue
            found.append(entry.name)
        return sorted(found, key=version_key)

    def status(self) -> Dict[str, Any]:
        releases = self.list_releases()
        return {
            "install_dir": str(self.install_dir),
            "releases_dir": str(self.releases_dir),
            "shared_dir": str(self.shared_dir),
            "state": self.state(),
            "active": self.active_version(),
            "releases": releases,
            "shared_entries": sorted(entry.name for entry in self.shared_dir.iterdir()) if self.shared_dir.is_dir() else [],
        }

    # ---------------------------------------------------------------- layout
    def ensure_dirs(self) -> None:
        self.releases_dir.mkdir(mode=0o755, parents=True, exist_ok=True)
        self.shared_dir.mkdir(mode=0o755, parents=True, exist_ok=True)

    def _managed_link_target(self, version: str) -> str:
        return f"{self.releases_dir.name}/{version}"

    def stage(self, extracted: Path, version: str) -> Path:
        """把已验签解包树放入 releases/<version>；不触碰 current 链接。"""
        parse_version(str(version))
        self.ensure_dirs()
        destination = self.release_dir(version)
        if self.active_version() == str(version):
            raise UpdateError("release_active", f"{version} 正在运行，拒绝覆盖", status_code=409)
        if destination.exists() or destination.is_symlink():
            if destination.is_symlink() or not destination.is_dir():
                destination.unlink()
            else:
                shutil.rmtree(destination)
        extracted = Path(extracted)
        if not extracted.is_dir():
            raise UpdateError("layout_invalid", f"待发布目录不存在：{extracted}", status_code=500)
        os.rename(extracted, destination)
        os.chmod(destination, 0o755)
        if self.shared_dir.is_dir() and self.is_managed():
            self.ensure_shared_links(version)
        return destination

    def bootstrap(self, current_version: str) -> Dict[str, Any]:
        """把真实安装目录一次性迁移为双目录布局。要求服务已停止。"""
        parse_version(str(current_version))
        state = self.state()
        if state == "managed":
            self.ensure_dirs()
            self.ensure_shared_links(self.active_version())
            return {"mode": "managed", "active": self.active_version()}
        if state == "foreign_symlink":
            raise UpdateError(
                "layout_foreign_symlink",
                f"{self.install_dir} 是指向发布目录之外的符号链接，拒绝接管",
                status_code=409,
            )
        if state != "real":
            raise UpdateError("install_dir_missing", f"安装目录不存在：{self.install_dir}", status_code=500)
        if (self.install_dir / ".git").exists():
            raise UpdateError(
                "install_dir_is_repository",
                "安装目录是 git 工作树；源码部署请用 git，在线更新只接管发行包目录",
                status_code=409,
            )
        self.ensure_dirs()
        for name in PRESERVED_ENTRIES:
            source = self.install_dir / name
            target = self.shared_dir / name
            if not (source.exists() or source.is_symlink()):
                continue
            if target.exists() or target.is_symlink():
                raise UpdateError(
                    "preserved_conflict",
                    f"shared/{name} 与安装目录内的 {name} 同时存在，拒绝合并",
                    status_code=409,
                )
            os.rename(source, target)
        destination = self.release_dir(current_version)
        if destination.exists() or destination.is_symlink():
            raise UpdateError("release_exists", f"发布目录已存在：{destination}", status_code=409)
        os.rename(self.install_dir, destination)
        self.ensure_shared_links(current_version)
        self._swap_link(current_version)
        return {"mode": "bootstrapped", "active": current_version, "release": str(destination)}

    def _ensure_shared_entry(self, name: str) -> Optional[Path]:
        shared = self.shared_dir / name
        if shared.exists() or shared.is_symlink():
            return shared
        if name == ".env":
            shared.write_text("", encoding="utf-8")
            os.chmod(shared, 0o600)
            return shared
        if name == "var":
            shared.mkdir(mode=0o700)
            return shared
        return None

    def ensure_shared_links(self, version: str) -> None:
        """为版本目录建立指向 shared 的相对链接；保留既有 shared 数据。"""
        self.ensure_dirs()
        release = self.release_dir(version)
        if not release.is_dir():
            raise UpdateError("release_missing", f"发布目录不存在：{release}", status_code=500)
        for name in PRESERVED_ENTRIES:
            link = release / name
            shared = self.shared_dir / name
            expected = f"../shared/{name}"
            if link.is_symlink():
                current = os.readlink(link)
                resolved = (link.parent / current).resolve(strict=False)
                if shared.exists() and resolved == shared.resolve(strict=False):
                    if current != expected:
                        link.unlink()
                        os.symlink(expected, link)
                    continue
                if resolved.exists():
                    raise UpdateError(
                        "preserved_conflict",
                        f"{link} 指向 shared 之外的位置，拒绝接管",
                        status_code=409,
                    )
                link.unlink()
            elif link.exists():
                if shared.exists() or shared.is_symlink():
                    raise UpdateError(
                        "preserved_conflict",
                        f"{link} 与 shared/{name} 同时存在，拒绝合并",
                        status_code=409,
                    )
                os.rename(link, shared)
            if not (shared.exists() or shared.is_symlink()):
                shared = self._ensure_shared_entry(name)
            if shared is None or not shared.exists():
                continue
            os.symlink(expected, link)

    def _swap_link(self, version: str) -> None:
        target = self._managed_link_target(version)
        temp = self.install_dir.with_name(f".{self.install_dir.name}.link-{secrets.token_hex(6)}")
        try:
            os.symlink(target, temp)
            os.replace(temp, self.install_dir)
        except OSError as exc:
            try:
                temp.unlink()
            except OSError:
                pass
            raise UpdateError(
                "layout_switch_failed",
                f"无法原子切换 {self.install_dir}：{exc.__class__.__name__}",
                status_code=500,
            ) from None

    def activate(self, version: str) -> Dict[str, Any]:
        parse_version(str(version))
        release = self.release_dir(version)
        if not release.is_dir():
            raise UpdateError("release_missing", f"发布目录不存在：{release}", status_code=500)
        if not self.install_dir.is_symlink():
            raise UpdateError("layout_not_bootstrapped", "安装目录尚未迁移为双目录布局", status_code=409)
        self.ensure_shared_links(version)
        previous = self.active_version()
        self._swap_link(version)
        return {"previous": previous, "active": version, "target": os.readlink(self.install_dir)}

    def rollback_to(self, version: str) -> Dict[str, Any]:
        return self.activate(version)

    def previous_release(self, exclude: Optional[str] = None) -> str:
        releases = [name for name in self.list_releases() if name != exclude]
        return releases[-1] if releases else ""

    def cleanup(self, keep: Iterable[str] = ()) -> List[str]:
        keep_set: Set[str] = set(keep)
        active = self.active_version()
        if active:
            keep_set.add(active)
        removed: List[str] = []
        for version in self.list_releases():
            if version in keep_set:
                continue
            shutil.rmtree(self.releases_dir / version, ignore_errors=True)
            removed.append(version)
        return removed

    def resolve_after_bootstrap(self, path: Path) -> Path:
        """把安装目录内的路径映射到迁移后的真实位置（shared 或版本目录）。"""
        candidate = Path(os.path.abspath(str(path)))
        try:
            relative = candidate.relative_to(self.install_dir)
        except ValueError:
            return candidate
        if relative.parts and relative.parts[0] in PRESERVED_ENTRIES:
            return self.shared_dir.joinpath(*relative.parts)
        active = self.active_version()
        if not active:
            return candidate
        return self.release_dir(active).joinpath(*relative.parts)
