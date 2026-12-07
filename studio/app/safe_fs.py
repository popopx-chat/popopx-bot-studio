"""工具文件访问的 TOCTOU 安全层。

``resource_policy.canonical_path`` 只在授权时解析一次路径；授权通过后、真正
open 之前，攻击者仍可能把路径上的文件或目录换成指向白名单外的符号链接。
本模块把「检查」与「打开」合并成同一个原子操作：

* POSIX 支持 ``dir_fd`` + ``O_NOFOLLOW`` 时，从 ``/`` 开始逐段打开目录，每段
  都拒绝符号链接；最终文件用 ``O_NOFOLLOW`` 打开后只用该 fd 读写。路径上任
  何一段是符号链接都会得到 ``symlink_refused``，而不是被跟随。
* 平台不支持时降级为「先 lstat、再 open、打开后用 fstat 校验同一对象」，
  并把 :data:`SAFE_WALK` 暴露给启动日志，降级事实不会被静默忽略。

读永远先经 fstat 校验普通文件并受字节上限约束；写永远 0600 且不跟随符号
链接。降级模式无法防御「中间目录被换成符号链接」的竞态，只作为不支持
``dir_fd`` 平台的安全下限，并在启动时明确记录。
"""

from __future__ import annotations

import errno
import os
import stat
from typing import List, Optional, Sequence, Tuple

_READ_CHUNK = 65536
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)

#: True 表示走「目录 fd + 逐段 O_NOFOLLOW」的完整防护；False 表示平台降级。
SAFE_WALK = (
    os.name == "posix"
    and _NOFOLLOW != 0
    and _O_DIRECTORY != 0
    and os.sep == "/"
    and os.open in os.supports_dir_fd
    and os.mkdir in os.supports_dir_fd
)


class SafeFsError(RuntimeError):
    """稳定的错误码：bad_path / symlink_refused / not_found / not_a_file /
    too_large / not_a_directory / race_detected / io_error。"""

    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(f"{code}: {message}" if message else code)
        self.code = str(code)
        self.detail = str(message)


def _fail(code: str, detail: str = "") -> None:
    raise SafeFsError(code, detail)


def _map_os_error(exc: OSError) -> SafeFsError:
    if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
        return SafeFsError("symlink_refused", "路径包含符号链接")
    if exc.errno == errno.ENOENT:
        return SafeFsError("not_found", "路径不存在")
    if exc.errno == errno.ENOTDIR:
        return SafeFsError("not_a_directory", "路径中有普通文件挡路")
    if exc.errno == errno.EISDIR:
        return SafeFsError("not_a_file", "目标是一个目录")
    return SafeFsError("io_error", f"{type(exc).__name__}: {exc}")


def _components(path: str) -> List[str]:
    if not path or "\x00" in path:
        _fail("bad_path", "空路径或含 NUL")
    if not os.path.isabs(path):
        _fail("bad_path", "路径必须是绝对路径")
    parts = [part for part in path.split(os.sep) if part not in ("", ".")]
    if not parts:
        _fail("bad_path", "不允许以根目录本身作为目标")
    for part in parts:
        if part == "..":
            _fail("bad_path", "路径含 ..")
    return parts


# --------------------------------------------------------------- 安全目录链
def _walk_dirs(root_fd: int, parts: Sequence[str], *, create: bool) -> int:
    """返回最末目录的 fd（调用方负责关闭）；``create`` 时逐段补建。"""
    fd = os.dup(root_fd)
    try:
        for name in parts:
            nxt = _step_dir(fd, name, create=create)
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise


def _step_dir(fd: int, name: str, *, create: bool) -> int:
    flags = os.O_RDONLY | _O_DIRECTORY | _NOFOLLOW | _O_CLOEXEC
    try:
        return os.open(name, flags, dir_fd=fd)
    except OSError as exc:
        if exc.errno == errno.ENOTDIR and _is_symlink_at(fd, name):
            raise SafeFsError("symlink_refused", "目录链中有符号链接") from exc
        if not create or exc.errno != errno.ENOENT:
            raise _map_os_error(exc) from exc
    try:
        os.mkdir(name, 0o700, dir_fd=fd)
    except FileExistsError:
        pass
    except OSError as exc:
        raise _map_os_error(exc) from exc
    try:
        return os.open(name, flags, dir_fd=fd)
    except OSError as exc:
        raise _map_os_error(exc) from exc


def _is_symlink_at(fd: int, name: str) -> bool:
    try:
        return stat.S_ISLNK(os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode)
    except OSError:
        return False


def _open_root() -> int:
    try:
        return os.open(os.sep, os.O_RDONLY | _O_DIRECTORY | _O_CLOEXEC)
    except OSError as exc:
        raise _map_os_error(exc) from exc


def _open_final(parent_fd: int, name: str, flags: int, mode: int = 0o600) -> int:
    try:
        return os.open(name, flags | _NOFOLLOW | _O_CLOEXEC, mode, dir_fd=parent_fd)
    except OSError as exc:
        raise _map_os_error(exc) from exc


# --------------------------------------------------------------------- 读
def read_text_secure(path: str, *, max_bytes: int) -> Tuple[str, int]:
    """返回 ``(text, bytes)``；文件必须是普通文件且不超过 ``max_bytes``。"""
    limit = max(0, int(max_bytes))
    if SAFE_WALK:
        return _read_walk(path, limit)
    return _read_degraded(path, limit)


def _read_walk(path: str, limit: int) -> Tuple[str, int]:
    parts = _components(path)
    root_fd = _open_root()
    try:
        parent = _walk_dirs(root_fd, parts[:-1], create=False)
    finally:
        os.close(root_fd)
    try:
        fd = _open_final(parent, parts[-1], os.O_RDONLY)
    finally:
        os.close(parent)
    return _read_fd(fd, limit)


def _read_fd(fd: int, limit: int) -> Tuple[str, int]:
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            _fail("not_a_file", "目标不是普通文件")
        if info.st_size > limit:
            _fail("too_large", f"文件 {info.st_size} 字节，超过读取上限 {limit}")
        chunks: List[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, _READ_CHUNK)
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                _fail("too_large", f"文件读取超过上限 {limit}")
            chunks.append(chunk)
        data = b"".join(chunks)
        return data.decode("utf-8", errors="replace"), len(data)
    finally:
        os.close(fd)


# --------------------------------------------------------------------- 写
def write_bytes_secure(path: str, data: bytes) -> None:
    """以 0600 写入；不跟随符号链接，父目录逐段安全创建。"""
    if SAFE_WALK:
        _write_walk(path, data)
    else:
        _write_degraded(path, data)


def _write_walk(path: str, data: bytes) -> None:
    parts = _components(path)
    root_fd = _open_root()
    try:
        parent = _walk_dirs(root_fd, parts[:-1], create=True)
    finally:
        os.close(root_fd)
    try:
        fd = _open_final(
            parent,
            parts[-1],
            os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
            0o600,
        )
    finally:
        os.close(parent)
    _write_fd(fd, data)


def _write_fd(fd: int, data: bytes) -> None:
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            _fail("not_a_file", "目标不是普通文件")
        os.fchmod(fd, 0o600)
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]
    finally:
        os.close(fd)


# --------------------------------------------------------------- 平台降级
def _read_degraded(path: str, limit: int) -> Tuple[str, int]:
    try:
        before = os.stat(path, follow_symlinks=False)
    except OSError as exc:
        raise _map_os_error(exc) from exc
    if stat.S_ISLNK(before.st_mode):
        _fail("symlink_refused", "目标是指向别处的符号链接")
    fd = _open_degraded(path, os.O_RDONLY, before)
    return _read_fd(fd, limit)


def _write_degraded(path: str, data: bytes) -> None:
    try:
        before = os.stat(path, follow_symlinks=False)
    except FileNotFoundError:
        before = None
    except OSError as exc:
        raise _map_os_error(exc) from exc
    if before is not None and stat.S_ISLNK(before.st_mode):
        _fail("symlink_refused", "目标是指向别处的符号链接")
    parent_dir = os.path.dirname(path)
    try:
        os.makedirs(parent_dir, mode=0o700, exist_ok=True)
    except OSError as exc:
        raise _map_os_error(exc) from exc
    flags = os.O_WRONLY | os.O_CREAT
    flags |= os.O_TRUNC if before is not None else os.O_EXCL
    try:
        fd = _open_degraded(path, flags, before)
    except FileExistsError:
        _fail("race_detected", "写入目标在检查后被创建")
    _write_fd(fd, data)


def _open_degraded(path: str, flags: int, before: Optional[os.stat_result]) -> int:
    try:
        fd = os.open(path, flags | _NOFOLLOW | _O_CLOEXEC, 0o600)
    except FileExistsError:
        raise
    except OSError as exc:
        raise _map_os_error(exc) from exc
    after = os.fstat(fd)
    if before is not None and (before.st_dev, before.st_ino) != (
        after.st_dev,
        after.st_ino,
    ):
        os.close(fd)
        _fail("race_detected", "打开的文件与检查时不是同一个对象")
    return fd


__all__ = ("SAFE_WALK", "SafeFsError", "read_text_secure", "write_bytes_secure")
