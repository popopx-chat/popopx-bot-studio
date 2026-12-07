"""同一 data_dir 的单实例运行锁。

Studio 的 A2A nonce、限流计数、访客领取、审批登记表全部是进程内状态：多个
worker / 多个容器共享一个数据目录，一次性语义就会失效。支持的部署模型因此
是「一个进程服务一个 data_dir」，本锁把这条约束变成启动时可执行的检查：

* ``cmd_serve`` 启动前非阻塞独占 flock，拿不到就以退出码 75 拒绝启动；
* ``cmd_restore`` 同样独占（恢复本就要求服务已停止），防止覆盖运行中的库；
* 平台没有 fcntl 时显式降级并打印警告，不静默假装已经加锁。

锁文件只承载 pid 诊断信息；互斥语义完全由 flock 提供，进程崩溃时内核自动
释放，不会留下需要人工清理的死锁。
"""

from __future__ import annotations

import errno
import os
import sys
from pathlib import Path
from typing import Callable, Optional

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]

LOCK_FILENAME = "studio-runtime.lock"


class RuntimeLockError(RuntimeError):
    pass


def _default_warn(message: str) -> None:
    print(f"[warn] {message}", file=sys.stderr)


class RuntimeLock:
    """可重入一次（同一实例第二次 acquire 报错）；用 with 或 try/finally 释放。"""

    def __init__(
        self,
        data_dir: object,
        *,
        purpose: str = "serve",
        warn: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.path = Path(str(data_dir)) / LOCK_FILENAME
        self.purpose = str(purpose or "serve")
        self.degraded = False
        self._warn = warn or _default_warn
        self._fd: Optional[int] = None

    @property
    def held(self) -> bool:
        return self._fd is not None

    def acquire(self) -> "RuntimeLock":
        if self._fd is not None:
            raise RuntimeLockError("同一 RuntimeLock 实例不能重复获取")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(
            self.path,
            os.O_RDWR | os.O_CREAT | getattr(os, "O_CLOEXEC", 0),
            0o600,
        )
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            pass
        if fcntl is None:
            self.degraded = True
            self._warn(
                "当前平台没有 fcntl，单实例约束未被强制执行：请自行保证只有一个进程使用该数据目录"
            )
        else:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                holder = _read_holder(fd)
                os.close(fd)
                if exc.errno in (errno.EACCES, errno.EAGAIN):
                    raise RuntimeLockError(
                        f"数据目录已被另一个进程占用{holder}，拒绝启动第二实例"
                    ) from None
                raise RuntimeLockError(f"无法获取运行锁：{exc}") from exc
        try:
            os.ftruncate(fd, 0)
            os.write(fd, f"{os.getpid()} {self.purpose}\n".encode("ascii", "replace"))
        except OSError:
            pass  # 诊断信息写失败不影响锁本身
        self._fd = fd
        return self

    def release(self) -> None:
        fd = self._fd
        if fd is None:
            return
        self._fd = None
        try:
            if fcntl is not None:
                try:
                    os.ftruncate(fd, 0)
                except OSError:
                    pass
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def __enter__(self) -> "RuntimeLock":
        return self.acquire()

    def __exit__(self, *exc_info: object) -> None:
        self.release()


def _read_holder(fd: int) -> str:
    try:
        os.lseek(fd, 0, os.SEEK_SET)
        data = os.read(fd, 96)
    except OSError:
        return ""
    text = data.decode("ascii", "replace").strip()
    return f"（当前持有者：{text}）" if text else ""


__all__ = ("LOCK_FILENAME", "RuntimeLock", "RuntimeLockError")
