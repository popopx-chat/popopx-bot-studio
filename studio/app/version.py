"""版本号的唯一来源：仓库根 ``VERSION`` 文件。

发布归档把 ``VERSION`` 放在包根，和 ``studio/`` 同级，因此从
``studio/app/version.py`` 向上两级即可读到；文件缺失或形状不合法时退回
:data:`FALLBACK_VERSION`（安装脚本只拷贝 ``studio/`` 的部署形态也还能启动）。
"""

from __future__ import annotations

import re
from pathlib import Path

FALLBACK_VERSION = "1.1.0"
VERSION_FILE = Path(__file__).resolve().parents[2] / "VERSION"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


def read_version(path: Path | str = VERSION_FILE) -> str:
    try:
        text = Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return FALLBACK_VERSION
    return text if VERSION_RE.fullmatch(text) else FALLBACK_VERSION


APP_VERSION = read_version()

__all__ = ("APP_VERSION", "FALLBACK_VERSION", "VERSION_FILE", "VERSION_RE", "read_version")
