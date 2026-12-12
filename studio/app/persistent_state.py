"""重启后仍然有效的限流/重放状态。

访客配额本身已经由 ``guest_links.uses`` 持久化；生命周期 nonce 由
``task_nonces`` 持久化；这里补上唯一还留在进程内的东西——滑窗限流的命中
历史。限流器读库失败时 **拒绝放行**（fail closed），而不是退回进程内存。
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List

from .database import Database


class PersistentStateError(RuntimeError):
    def __init__(self, code: str, detail: str = "") -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        super().__init__(f"{self.code}: {self.detail}")


class RateHitStore:
    """``platform_rate_hits`` 的唯一读写口；按 ``(scope, key)`` 存时间戳。"""

    def __init__(self, db: Database, *, clock: Callable[[], float] = time.time) -> None:
        self.db = db
        self.clock = clock

    def recent(self, scope: str, key: str, *, since: float, now: float) -> List[float]:
        try:
            with self.db.transaction() as conn:
                conn.execute(
                    "DELETE FROM platform_rate_hits WHERE scope = ? AND key = ? AND ts < ?",
                    (str(scope), str(key), float(since)),
                )
                rows = conn.execute(
                    "SELECT ts FROM platform_rate_hits WHERE scope = ? AND key = ? AND ts >= ? "
                    "ORDER BY ts",
                    (str(scope), str(key), float(since)),
                ).fetchall()
        except Exception as exc:  # noqa: BLE001 - 读不到历史就按「已限流」处理
            raise PersistentStateError("rate_store_unavailable", type(exc).__name__) from exc
        return [float(row["ts"]) for row in rows]

    def record(self, scope: str, key: str, *, ts: float) -> None:
        try:
            with self.db.transaction() as conn:
                conn.execute(
                    "INSERT INTO platform_rate_hits (scope, key, ts) VALUES (?, ?, ?)",
                    (str(scope), str(key), float(ts)),
                )
        except Exception as exc:  # noqa: BLE001
            raise PersistentStateError("rate_store_unavailable", type(exc).__name__) from exc

    def clear(self, scope: str = "", key: str = "") -> int:
        clauses = []
        params: List[Any] = []
        if scope:
            clauses.append("scope = ?")
            params.append(str(scope))
        if key:
            clauses.append("key = ?")
            params.append(str(key))
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        try:
            with self.db.transaction() as conn:
                cursor = conn.execute(f"DELETE FROM platform_rate_hits{where}", tuple(params))
                return int(cursor.rowcount)
        except Exception as exc:  # noqa: BLE001
            raise PersistentStateError("rate_store_unavailable", type(exc).__name__) from exc

    def count_keys(self, scope: str = "") -> int:
        with self.db._lock:
            if scope:
                row = self.db.conn.execute(
                    "SELECT COUNT(DISTINCT key) AS count FROM platform_rate_hits WHERE scope = ?",
                    (str(scope),),
                ).fetchone()
            else:
                row = self.db.conn.execute(
                    "SELECT COUNT(DISTINCT key) AS count FROM platform_rate_hits"
                ).fetchone()
        return int(row["count"]) if row is not None else 0


class PersistentRateLimiter:
    """滑窗 + 突发窗口；命中历史在库里，重启不清零。"""

    def __init__(
        self,
        store: RateHitStore,
        *,
        scope: str = "guest",
        window_seconds: float = 60.0,
        window_hits: int = 30,
        burst_seconds: float = 10.0,
        burst_hits: int = 8,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.store = store
        self.scope = str(scope)
        self.window_seconds = float(window_seconds)
        self.window_hits = max(1, int(window_hits))
        self.burst_seconds = float(burst_seconds)
        self.burst_hits = max(1, int(burst_hits))
        self.clock = clock

    def hit(self, key: str, now: float) -> float:
        moment = float(now)
        horizon = max(self.window_seconds, self.burst_seconds)
        try:
            stamps = self.store.recent(self.scope, str(key), since=moment - horizon, now=moment)
        except PersistentStateError:
            # fail closed：读不到历史时按窗口全长拒绝，宁可误伤不可放行。
            return max(0.1, self.window_seconds)
        recent = [item for item in stamps if moment - item <= self.window_seconds]
        burst = [item for item in stamps if moment - item <= self.burst_seconds]
        if len(recent) >= self.window_hits or len(burst) >= self.burst_hits:
            if len(recent) >= self.window_hits:
                return max(0.1, recent[0] + self.window_seconds - moment)
            return max(0.1, burst[0] + self.burst_seconds - moment)
        try:
            self.store.record(self.scope, str(key), ts=moment)
        except PersistentStateError:
            return max(0.1, self.window_seconds)
        return 0.0

    def reset(self, key: str = "") -> None:
        self.store.clear(self.scope, key)

    def count(self) -> int:
        return self.store.count_keys(self.scope)

    def __len__(self) -> int:
        return self.count()


class PersistentSessionBindings:
    """访客会话登记的可选持久化实现。

    默认门户仍使用进程内登记并在重启时 fail closed；需要跨重启续会话的部署
    可以显式换成这个实现。两者 API 相同（``open/live/forget/count``）。
    """

    def __init__(self, db: Database, *, limit: int = 20_000) -> None:
        self.db = db
        self.limit = max(16, int(limit))

    def open(self, link_id: str, digest: str, *, now: float, until: float) -> float:
        horizon = max(float(now), float(until))
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO guest_session_bindings (session_key, expires_at, updated_at) "
                "VALUES (?, ?, ?) ON CONFLICT(session_key) DO UPDATE SET "
                "expires_at = excluded.expires_at, updated_at = excluded.updated_at",
                (f"{link_id}|{digest}", horizon, float(now)),
            )
            conn.execute("DELETE FROM guest_session_bindings WHERE expires_at <= ?", (float(now),))
        return horizon

    def live(self, link_id: str, digest: str, moment: float) -> bool:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT expires_at FROM guest_session_bindings WHERE session_key = ?",
                (f"{link_id}|{digest}",),
            ).fetchone()
        return bool(row is not None and float(row["expires_at"]) > float(moment))

    def forget(self, link_id: str) -> int:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM guest_session_bindings WHERE session_key LIKE ?",
                (f"{link_id}|%",),
            )
        return int(cursor.rowcount)

    def count(self, link_id: str = "") -> int:
        with self.db._lock:
            if link_id:
                row = self.db.conn.execute(
                    "SELECT COUNT(*) AS count FROM guest_session_bindings WHERE session_key LIKE ?",
                    (f"{link_id}|%",),
                ).fetchone()
            else:
                row = self.db.conn.execute(
                    "SELECT COUNT(*) AS count FROM guest_session_bindings"
                ).fetchone()
        return int(row["count"]) if row is not None else 0

    def __len__(self) -> int:
        return self.count()


def persistent_nonce_guard(taskbus: Any) -> Callable[[str, str, float], None]:
    """把 :meth:`TaskOrchestrator.guard_nonce` 暴露成可直接注入的回调。"""

    def guard(source: str, nonce: str, expires_at: float) -> None:
        taskbus.guard_nonce(source, nonce, expires_at)

    return guard


__all__ = (
    "PersistentRateLimiter",
    "PersistentSessionBindings",
    "PersistentStateError",
    "RateHitStore",
    "persistent_nonce_guard",
)
