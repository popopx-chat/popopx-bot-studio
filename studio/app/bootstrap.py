"""零配置首次引导：数据目录、0600 密钥、SQLite 迁移与一次性管理员令牌。

只在 ``--serve`` 路径调用：测试、备份、自检等命令不经过这里，因此不会在
意料外的目录里生成令牌或密钥文件。production 环境与
``POPOPX_STUDIO_STRICT_SECRETS=1`` 走「外置密钥」语义——不生成任何东西，
缺失的管理令牌只告警（管理路由 fail-closed）。
"""

from __future__ import annotations

import os
import secrets
import stat
from pathlib import Path
from typing import Any, Dict, Optional

from .config import SECURE_FILE_MODE, Settings
from .database import connect


def read_admin_token(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip() if path.is_file() else ""
    except OSError:
        return ""


def _write_admin_token(path: Path) -> str:
    """0600 独占落盘；并发启动的晚到者以磁盘上的值为准。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(
            path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, SECURE_FILE_MODE
        )
        try:
            os.write(descriptor, secrets.token_urlsafe(32).encode("utf-8"))
        finally:
            os.close(descriptor)
        os.chmod(path, SECURE_FILE_MODE)
    except FileExistsError:
        pass
    return read_admin_token(path)


def _mode_of(path: Path) -> Optional[int]:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except OSError:
        return None


def prepare_zero_config(settings: Settings) -> Dict[str, Any]:
    """在绑定端口前完成一切初始化，返回可打印的引导摘要。

    幂等：第二次启动不再生成令牌，只从 ``admin.token`` 读回；密钥文件同理
    （``_ensure_key`` 先读后写）。返回值中的 ``token`` 只在本次进程内用于首启
    打印，绝不写日志、不落库。
    """
    settings.ensure_directories()
    strict = bool(settings.strict_secrets or settings.environment == "production")
    info: Dict[str, Any] = {
        "data_dir": str(settings.data_dir),
        "strict": strict,
        "token_created": False,
        "token": "",
        "admin_token_source": "env" if settings.admin_token else "missing",
        "keys_ready": [],
        "schema_version": 0,
    }
    token_file = settings.admin_token_file
    if strict:
        if not settings.admin_token:
            settings.startup_warnings.append(
                f"严格密钥模式（{settings.environment}/POPOPX_STUDIO_STRICT_SECRETS）下未设置 "
                "STUDIO_ADMIN_TOKEN：管理路由将全部返回 401，且不会自动生成令牌"
            )
    elif not settings.admin_token:
        existed = read_admin_token(token_file)
        if existed:
            settings.admin_token = existed
            info["admin_token_source"] = "file"
        else:
            settings.admin_token = _write_admin_token(token_file)
            if settings.admin_token:
                info["admin_token_source"] = "generated"
                info["token_created"] = True
                info["token"] = settings.admin_token
    mode = _mode_of(token_file)
    if mode is not None and mode & 0o077:
        settings.startup_warnings.append(
            f"管理员令牌文件 {token_file} 权限为 0{mode:o}（应为 0600），"
            f"请执行 chmod 600 '{token_file}'"
        )
    if not strict:
        # 初次运行就把加密面所需密钥落齐：控制台第一次创建 Bot 时不会再触发
        # 密钥生成分支，日志里也不会出现「运行时才建钥」的意外延迟。
        settings.ensure_field_secret()
        settings.ensure_eco_secret()
        info["keys_ready"] = [
            str(path.name)
            for path in (settings.field_key_file, settings.eco_key_file)
            if path.is_file()
        ]
    db = connect(settings.db_file)
    try:
        info["schema_version"] = int(db.schema_version())
    finally:
        db.close()
    return info
