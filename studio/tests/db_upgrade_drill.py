#!/usr/bin/env python3
"""数据库升级演练 v12 → v17：逐迁移事务、幂等、被打断、备份/WAL/完整性、
恢复前副本、恢复回滚、降级拒绝、字段加密密钥托管。

全部使用临时目录里的真实 SQLite 文件，不触碰任何生产账本。
运行：cd studio && python3 tests/db_upgrade_drill.py
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
import stat
import sys
import tempfile
import traceback
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parents[1]
if str(STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(STUDIO_DIR))

from app import database as dbmod
from app.config import SECURE_FILE_MODE, Settings
from app.database import (
    Database,
    backup_database,
    check_integrity,
    connect,
    restore_database,
)
from app.field_crypto import ENVELOPE_PREFIX, FieldCipher, FieldCryptoError, is_encrypted

checks = 0
failures = 0


def expect(label: str, want, got) -> None:
    global checks, failures
    checks += 1
    if want != got:
        failures += 1
        print(f"FAIL {label}：want={want!r} got={got!r}", file=sys.stderr)
    else:
        print(f"ok {label}")


def expect_raises(label: str, fn, needle: str = "") -> None:
    global checks, failures
    checks += 1
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - drill 需要按类型/文案断言
        message = str(exc)
        if needle and needle not in message:
            failures += 1
            print(f"FAIL {label}：异常文案不含 {needle!r}（{message}）", file=sys.stderr)
        else:
            print(f"ok {label}")
        return
    failures += 1
    print(f"FAIL {label}：预期抛错但成功返回", file=sys.stderr)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def migration_versions(path: Path) -> list:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        rows = conn.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()
        return [int(row[0]) for row in rows]
    finally:
        conn.close()


def raw_token(path: Path, name: str) -> str:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        row = conn.execute("SELECT bot_token FROM bots WHERE name = ?", (name,)).fetchone()
        return str(row[0]) if row else ""
    finally:
        conn.close()


def build_v12(path: Path) -> Database:
    database = Database(path)
    applied = database.migrate(target_version=12)
    expect(f"{path.name} 建立 v12 迁移序列", list(range(1, 13)), applied)
    expect(f"{path.name} schema_version=12", 12, database.schema_version())
    return database


def insert_v12_bot(database: Database, bot_id: str, name: str, port: int, token: str) -> None:
    """按 v12 当时的列写一行历史数据（v13 才加 bot_token_hash）。"""
    now = 1_700_000_000.0
    with database._lock:
        database.conn.execute(
            "INSERT INTO bots (id, name, display_name, port, status, bot_token, "
            "smp_servers, default_locale, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 'draft', ?, '', 'en', ?, ?)",
            (bot_id, name, "Drill Bot", port, token, now, now),
        )


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="popopx-db-drill-") as tmp_raw:
        work = Path(tmp_raw)
        live = work / "studio.db"

        # ------------------------------------------------ A. v12 冷备
        db12 = build_v12(live)
        expect("账本以 WAL 模式打开", "wal", db12.journal_mode())
        expect("v12 bots 表存在", True, "bots" in db12.table_names())
        insert_v12_bot(db12, "bot_drill", "drill_bot", 19301, "drill-v12-token")
        token1 = "drill-v12-token"
        expect("v12 历史 Bot 写入成功", "drill_bot", db12.get_bot("bot_drill")["name"])
        db12.close()

        cold = work / "backup-v12.db"
        cold_res = backup_database(live, cold)
        expect("冷备 schema 版本 = 12", 12, cold_res["schema_version"])
        expect("冷备完整性 ok", "ok", cold_res["integrity"])
        expect("冷备文件模式 0600", SECURE_FILE_MODE, file_mode(cold))
        expect("冷备报告摘要与文件一致", sha256_of(cold), cold_res["sha256"])
        expect("冷备含 v12 迁移行", list(range(1, 13)), migration_versions(cold))
        expect("冷备含 v12 历史 Bot 行", "drill-v12-token", raw_token(cold, "drill_bot"))

        # ------------------------------------------------ B. 升级 v12 → v17
        db = Database(live)
        applied = db.migrate(target_version=17)
        expect("升级应用迁移 = [13, 14, 15, 16, 17]", [13, 14, 15, 16, 17], applied)
        expect("升级后 schema_version=17", 17, db.schema_version())
        expect("迁移行 1..17 且无重复", list(range(1, 18)), migration_versions(live))
        expect("升级后 Bot 数据完好", "Drill Bot", db.get_bot("bot_drill")["display_name"])
        expect("升级后令牌可读回", token1, db.get_bot("bot_drill")["bot_token"])
        expect("重复 migrate 幂等返回空", [], db.migrate())
        expect("幂等后迁移行不增", list(range(1, 18)), migration_versions(live))

        # ---------------------------- C. 迁移被打断：单迁移整体回滚、可重试
        interrupted_path = work / "interrupted.db"
        interrupted = build_v12(interrupted_path)
        real_migrations = dbmod._MIGRATIONS
        poisoned = real_migrations[:12] + (
            (
                13,
                "drill poisoned migration",
                (
                    "CREATE TABLE drill_interrupted (id INTEGER)",
                    "INSERT INTO drill_missing_table VALUES (1)",
                ),
            ),
        )
        dbmod._MIGRATIONS = poisoned
        try:
            expect_raises("迁移中的失败语句向上抛出", lambda: interrupted.migrate())
        finally:
            dbmod._MIGRATIONS = real_migrations
        expect("被打断后版本停在 12", 12, interrupted.schema_version())
        expect("被打断的迁移没有落版本行", list(range(1, 13)), migration_versions(interrupted_path))
        expect("被打断的半张表已回滚", False, "drill_interrupted" in interrupted.table_names())
        expect("重试应用 [13, 14, 15, 16, 17]", [13, 14, 15, 16, 17], interrupted.migrate())
        expect("重试后无残留半张表", False, "drill_interrupted" in interrupted.table_names())
        interrupted.close()

        # 迁移之间被打断：分两个进程时段续跑
        staged_path = work / "staged.db"
        staged = build_v12(staged_path)
        dbmod._MIGRATIONS = real_migrations[:13]
        try:
            expect("第一时段只应用 13", [13], staged.migrate())
        finally:
            dbmod._MIGRATIONS = real_migrations
        expect("时段之间版本 = 13", 13, staged.schema_version())
        expect("第二时段续跑 14、15、16、17", [14, 15, 16, 17], staged.migrate())
        staged.close()

        # ------------------------------------------------ D. 在线备份（WAL）
        bot2 = db.create_bot("drill_bot2", 19302)
        expect("WAL 旁挂文件存在", True, Path(str(live) + "-wal").exists())
        bak17 = work / "backup-v17.db"
        bak_res = backup_database(db, bak17)
        expect("在线备份 schema 版本 = 17", 17, bak_res["schema_version"])
        expect("在线备份完整性 ok", "ok", bak_res["integrity"])
        expect("在线备份自包含（无 -wal 旁挂）", False, Path(str(bak17) + "-wal").exists())
        conn = sqlite3.connect(f"file:{bak17}?mode=ro", uri=True)
        try:
            names = {row[0] for row in conn.execute("SELECT name FROM bots").fetchall()}
        finally:
            conn.close()
        expect("备份快照包含 WAL 中最新写入", {"drill_bot", "drill_bot2"}, names)
        expect_raises("备份拒绝覆盖已存在目标", lambda: backup_database(db, bak17), "拒绝覆盖")
        db.close()

        # ------------------------------------------------ E. 恢复（回滚路径）
        live_sha_before_restore = sha256_of(live)
        for suffix in ("-wal", "-shm"):
            Path(str(live) + suffix).write_bytes(b"drill-stale-sidecar")
        restore_res = restore_database(cold, live)
        expect("恢复后 schema 版本 = 12", 12, restore_res["schema_version"])
        expect("恢复后完整性 ok", "ok", restore_res["integrity"])
        expect("恢复清掉残留 WAL 旁挂", False, Path(str(live) + "-wal").exists())
        expect("恢复清掉残留 SHM 旁挂", False, Path(str(live) + "-shm").exists())
        previous = Path(restore_res["previous"])
        expect("恢复前副本存在", True, previous.is_file())
        expect("恢复前副本 = 覆盖前字节", live_sha_before_restore, sha256_of(previous))
        expect("恢复前副本模式 0600", SECURE_FILE_MODE, file_mode(previous))
        expect("恢复后是 v12 账本", list(range(1, 13)), migration_versions(live))

        # 旧库前滚：恢复的 v12 可被当前程序再次升级，数据仍在
        rolled = connect(live)
        expect("恢复后的 v12 可前滚到 17", 17, rolled.schema_version())
        expect("前滚后 Bot 数据仍在", "drill_bot", rolled.get_bot("bot_drill")["name"])
        expect("回滚确实丢掉了升级后新增行", None, rolled.get_bot(bot2["id"]))
        rolled.close()

        # ---------------- F. 恢复失败自动回滚（注入恢复后校验失败）
        live_sha_guard = sha256_of(live)
        real_check = dbmod.check_integrity
        calls = {"n": 0}

        def poisoned_check(path):
            calls["n"] += 1
            return "ok" if calls["n"] == 1 else "drill-corrupt"

        dbmod.check_integrity = poisoned_check
        try:
            expect_raises(
                "恢复后校验失败 → 自动回滚",
                lambda: restore_database(cold, live),
                "已回滚",
            )
        finally:
            dbmod.check_integrity = real_check
        expect("回滚后目标字节不变", live_sha_guard, sha256_of(live))
        rolled = connect(live)
        expect("回滚后仍是 v17", 17, rolled.schema_version())
        rolled.close()

        # ------------------------------------------------ G. 降级拒绝
        future = work / "future.db"
        shutil.copyfile(cold, future)
        conn = sqlite3.connect(str(future))
        try:
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at, description) "
                "VALUES (18, 0, 'drill future')"
            )
            conn.commit()
        finally:
            conn.close()
        expect_raises(
            "备份 schema 更新 → 拒绝降级恢复",
            lambda: restore_database(future, live),
            "拒绝降级恢复",
        )
        expect("降级拒绝未触碰目标", live_sha_guard, sha256_of(live))

        notledger = work / "notledger.db"
        conn = sqlite3.connect(str(notledger))
        try:
            conn.execute("CREATE TABLE whatever (x INTEGER)")
            conn.commit()
        finally:
            conn.close()
        expect_raises(
            "非本应用账本 → 拒绝恢复",
            lambda: restore_database(notledger, live),
            "不是本应用的账本",
        )

        # ------------------------------------------------ H. 字段加密密钥托管
        settings = Settings(data_dir=work / "data")
        cipher = FieldCipher.from_settings(settings)
        key_file = settings.field_key_file
        expect("字段密钥独立落盘 field.key", True, key_file.is_file())
        expect("字段密钥文件模式 0600", SECURE_FILE_MODE, file_mode(key_file))
        expect("密钥取值稳定", settings.ensure_field_secret(), settings.ensure_field_secret())

        db = Database(live)
        db.attach_field_cipher(cipher)
        plaintext = "drill-plaintext-token-9f2c"
        bot3 = db.create_bot("crypto_bot", 19303, bot_token=plaintext)
        expect("加密后读路径透明解密", plaintext, bot3["bot_token"])
        stored = raw_token(live, "crypto_bot")
        expect("落盘是信封密文", True, is_encrypted(stored))
        expect("落盘带 enc:v1: 前缀", True, stored.startswith(ENVELOPE_PREFIX))
        expect("落盘不含明文", False, plaintext in stored)
        db_bytes = live.read_bytes()
        expect("账本字节不含明文令牌", False, plaintext.encode() in db_bytes)
        expect(
            "账本字节不含主密钥",
            False,
            settings.ensure_field_secret().encode() in db_bytes,
        )
        wrong = FieldCipher("drill-wrong-master-key")
        expect_raises(
            "错误主密钥无法解密",
            lambda: wrong.decrypt(stored, purpose="bot_token"),
            "字段密文校验失败",
        )
        db.close()

        expect("演练结束账本完整性 ok", "ok", check_integrity(live))

    if failures:
        print(f"数据库升级演练失败：{failures}/{checks}", file=sys.stderr)
        return 1
    print(f"数据库升级演练通过：{checks} 条断言")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001 - 顶层兜底便于 CI 里看到完整堆栈
        traceback.print_exc()
        sys.exit(2)
