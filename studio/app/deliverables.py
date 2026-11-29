"""任务成果文件的收集、SHA-256 清单、投递前暂存与零留存清理。

工作流/多专家任务把最终成果写进目标 Bot 的 ``task-scratch/<task_id>``。清理回调必须
在删目录**之前**把成果搬到发起 Bot 的 ``files/deliverables/<task_id>`` 暂存区：

1. 扫描只接受普通文件，跳过符号链接、隐藏文件、临时后缀，并限制单文件/总量/深度；
2. 每个文件算 SHA-256，暂存后重新计算并与源哈希比对，避免「复制到一半」的假成果；
3. 生成 ``deliverables-manifest.json``，卡片与审计只引用文件名、大小和哈希，从不把
   正文写进审计；
4. ``zero_retention`` 在投递尝试结束后删除整个暂存目录，无论发送成功与否。
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from .bot_supervisor import BotPaths
from .config import Settings

DELIVERABLE_DIR = "deliverables"
MANIFEST_NAME = "deliverables-manifest.json"
MANIFEST_SCHEMA = "popopx.deliverables.v1"

DELIVERABLE_SUFFIXES = frozenset({
    ".md", ".markdown", ".txt", ".csv", ".tsv", ".json", ".jsonl", ".yaml", ".yml",
    ".html", ".htm", ".pdf", ".zip", ".tar", ".gz", ".png", ".jpg", ".jpeg", ".gif",
    ".svg", ".webp", ".ics", ".xlsx", ".docx", ".pptx", ".xml",
})
_TEMP_SUFFIXES = (".tmp", ".part", ".partial", ".swp", ".log", ".lock")

MAX_DELIVERABLES = 16
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_TOTAL_BYTES = 128 * 1024 * 1024
MAX_DEPTH = 6
SECURE_DIR_MODE = 0o700
SECURE_FILE_MODE = 0o600

_TASK_ID_RE = re.compile(r"^tk_[0-9a-f]{12}$")
_BOT_ID_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}$")


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _within(root: Path, candidate: Path) -> bool:
    try:
        return os.path.commonpath([str(root), str(candidate)]) == str(root)
    except ValueError:
        return False


def safe_relative(name: Any) -> str:
    """把成果相对路径收敛成安全的 POSIX 形式；非法形状抛 ``ValueError``。"""
    text = str(name or "").replace("\\", "/").strip()
    if text.startswith("/") or re.match(r"^[A-Za-z]:/", text):
        raise ValueError("absolute path")
    parts = [part for part in text.split("/") if part not in ("", ".")]
    if not parts or len(parts) > MAX_DEPTH:
        raise ValueError("empty or too deep")
    for part in parts:
        if part == ".." or "\x00" in part or part.startswith("."):
            raise ValueError(f"unsafe path segment {part!r}")
    return "/".join(parts)


def _candidate_entries(
    scratch: Path, declared: Sequence[Any]
) -> Tuple[List[Tuple[str, Path]], int]:
    chosen: List[Tuple[str, Path]] = []
    seen: set[str] = set()
    skipped = 0
    if declared:
        for raw in list(declared)[: MAX_DELIVERABLES * 2]:
            try:
                rel = safe_relative(raw)
            except ValueError:
                skipped += 1
                continue
            if rel in seen or rel == MANIFEST_NAME:
                continue
            raw_path = scratch / rel
            if raw_path.is_symlink():
                skipped += 1
                continue
            path = raw_path.resolve()
            if not _within(scratch, path) or not path.is_file():
                skipped += 1
                continue
            seen.add(rel)
            chosen.append((rel, path))
        return chosen, skipped
    for current, dirnames, filenames in os.walk(scratch, followlinks=False):
        current_path = Path(current)
        dirnames[:] = [
            name for name in dirnames
            if not name.startswith(".") and not (current_path / name).is_symlink()
        ]
        for name in filenames:
            path = current_path / name
            if path.is_symlink():
                continue
            try:
                rel = safe_relative(path.relative_to(scratch))
            except (ValueError, OSError):
                skipped += 1
                continue
            if rel in seen:
                continue
            suffix = path.suffix.lower()
            if suffix not in DELIVERABLE_SUFFIXES or name.startswith("."):
                continue
            if suffix in _TEMP_SUFFIXES:
                continue
            seen.add(rel)
            chosen.append((rel, path))
    return chosen, skipped


def scan_deliverables(
    scratch: Any,
    *,
    declared: Sequence[Any] = (),
) -> Tuple[List[Dict[str, Any]], int]:
    """只读扫描成果文件并计算哈希；不复制、不删除。"""
    root = Path(str(scratch)).resolve()
    if not root.is_dir():
        return [], 0
    candidates, skipped = _candidate_entries(root, declared)
    entries: List[Dict[str, Any]] = []
    total = 0
    for rel, path in sorted(candidates, key=lambda item: item[0]):
        if len(entries) >= MAX_DELIVERABLES:
            skipped += 1
            continue
        try:
            stat = path.stat()
        except OSError:
            skipped += 1
            continue
        if not path.is_file() or stat.st_size <= 0 or stat.st_size > MAX_FILE_BYTES:
            skipped += 1
            continue
        if total + stat.st_size > MAX_TOTAL_BYTES:
            skipped += 1
            continue
        try:
            sha = _sha256_file(path)
        except OSError:
            skipped += 1
            continue
        entries.append({
            "name": rel,
            "source": str(path),
            "size_bytes": int(stat.st_size),
            "sha256": sha,
            "media_type": mimetypes.guess_type(rel)[0] or "application/octet-stream",
        })
        total += int(stat.st_size)
    return entries, skipped


def _validate_ids(bot_id: str, task_id: str) -> None:
    if not _TASK_ID_RE.match(str(task_id or "")):
        raise ValueError(f"非法任务号 {task_id!r}")
    if not _BOT_ID_RE.match(str(bot_id or "")):
        raise ValueError(f"非法 Bot id {bot_id!r}")


def _staging_root(settings: Settings, bot_id: str, task_id: str, *, create: bool = True) -> Path:
    paths = BotPaths.for_bot(settings, bot_id)
    files_dir = paths.files_dir
    if files_dir.is_symlink():
        raise ValueError("files 根是符号链接")
    if create:
        files_dir.mkdir(parents=True, exist_ok=True)
        try:
            files_dir.chmod(SECURE_DIR_MODE)
        except OSError:
            pass
    parent = files_dir / DELIVERABLE_DIR
    if create:
        parent.mkdir(parents=True, exist_ok=True)
        try:
            parent.chmod(SECURE_DIR_MODE)
        except OSError:
            pass
    if not files_dir.exists() or not parent.exists():
        return parent / task_id
    resolved_files = files_dir.resolve()
    resolved_parent = parent.resolve()
    if resolved_parent != resolved_files and not _within(resolved_files, resolved_parent):
        raise ValueError("暂存目录逃出 files 根")
    root = resolved_parent / task_id
    if root.exists() and (root.is_symlink() or not root.is_dir()):
        raise ValueError("暂存路径不是普通目录")
    if not _within(resolved_parent, root):
        raise ValueError("暂存路径逃出 deliverables 根")
    return root


def stage_deliverables(
    settings: Settings,
    bot_id: str,
    task_id: str,
    scratch: Any,
    *,
    declared: Sequence[Any] = (),
) -> Dict[str, Any]:
    """把成果复制到发起 Bot 的暂存区，写清单并逐文件复核哈希。"""
    _validate_ids(bot_id, task_id)
    entries, skipped = scan_deliverables(scratch, declared=declared)
    if not entries:
        return {"root": "", "files": [], "manifest": {}, "total_bytes": 0, "skipped": skipped}
    root = _staging_root(settings, bot_id, task_id)
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
    try:
        root.chmod(SECURE_DIR_MODE)
    except OSError:
        pass
    staged: List[Dict[str, Any]] = []
    total = 0
    for entry in entries:
        relative = safe_relative(entry["name"])
        destination = (root / relative).resolve()
        if not _within(root.resolve(), destination):
            raise ValueError("目标路径逃出暂存根")
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            destination.parent.chmod(SECURE_DIR_MODE)
        except OSError:
            pass
        shutil.copyfile(entry["source"], destination)
        destination.chmod(SECURE_FILE_MODE)
        size = destination.stat().st_size
        sha = _sha256_file(destination)
        if size != entry["size_bytes"] or sha != entry["sha256"]:
            raise ValueError(f"暂存校验失败 {relative}")
        staged.append({
            "name": relative,
            "staged_path": str(destination),
            "size_bytes": size,
            "sha256": sha,
            "media_type": entry["media_type"],
        })
        total += size
    manifest_body = {
        "schema": MANIFEST_SCHEMA,
        "task_id": task_id,
        "bot_id": bot_id,
        "generated_at": _now_iso(),
        "total_bytes": total,
        "files": [
            {"name": item["name"], "size_bytes": item["size_bytes"],
             "sha256": item["sha256"], "media_type": item["media_type"]}
            for item in staged
        ],
    }
    manifest_bytes = json.dumps(
        manifest_body, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    manifest_path = root / MANIFEST_NAME
    manifest_path.write_bytes(manifest_bytes)
    manifest_path.chmod(SECURE_FILE_MODE)
    manifest = {
        "name": MANIFEST_NAME,
        "staged_path": str(manifest_path),
        "size_bytes": len(manifest_bytes),
        "sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "media_type": "application/json",
        "schema": MANIFEST_SCHEMA,
        "task_id": task_id,
        "bot_id": bot_id,
        "generated_at": manifest_body["generated_at"],
        "files": manifest_body["files"],
    }
    return {"root": str(root), "files": staged, "manifest": manifest,
            "total_bytes": total, "skipped": skipped}


def purge_staged(settings: Settings, bot_id: str, task_id: str) -> bool:
    """删除一个任务的暂存目录；只碰 ``files/deliverables/<tk_…>``。"""
    try:
        _validate_ids(bot_id, task_id)
        root = _staging_root(settings, bot_id, task_id, create=False)
    except (ValueError, OSError):
        return False
    if not root.exists():
        return False
    if root.is_symlink() or not root.is_dir():
        return False
    try:
        shutil.rmtree(root)
        return True
    except OSError:
        return False


def manifest_metadata(staged: Mapping[str, Any]) -> Dict[str, Any]:
    """审计/卡片用的无正文元数据：只有名字、大小、哈希。"""
    manifest = dict(staged.get("manifest") or {})
    return {
        "count": len(list(staged.get("files") or ())),
        "total_bytes": int(staged.get("total_bytes") or 0),
        "manifest_sha256": str(manifest.get("sha256") or ""),
        "files": [
            {"name": item.get("name"), "size_bytes": item.get("size_bytes"),
             "sha256": item.get("sha256")}
            for item in list(staged.get("files") or ())
        ],
    }


__all__ = (
    "DELIVERABLE_DIR",
    "DELIVERABLE_SUFFIXES",
    "MANIFEST_NAME",
    "MANIFEST_SCHEMA",
    "MAX_DELIVERABLES",
    "manifest_metadata",
    "purge_staged",
    "safe_relative",
    "scan_deliverables",
    "stage_deliverables",
)
