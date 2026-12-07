"""进程内滑动窗口限流器（认证失败、入站 Webhook 等）。

一致性边界（必须如实告知部署方）：计数只存在于**本进程**。多 worker /
多实例部署时，进程内计数不等于全局限流，需要把同样的键与窗口换到共享存储
（Redis、数据库表等）；本模块不假装自己是分布式的。

键空间有上限（``max_keys``），最旧的键在超限时被淘汰，避免攻击者用随机键
把内存撑大。时间源可注入（默认 ``time.monotonic``），测试无需睡眠。
"""

from __future__ import annotations

import threading
import time
from typing import Callable, Deque, Dict, Iterable, Optional, Tuple

from collections import deque

DEFAULT_AUTH_LIMIT = 20
DEFAULT_AUTH_WINDOW = 300.0
DEFAULT_WEBHOOK_LIMIT = 300
DEFAULT_WEBHOOK_WINDOW = 60.0


class SlidingWindowLimiter:
    """按 key 记录命中时间；``check`` 只读，``record`` 写入并返回超限后的等待秒数。"""

    def __init__(
        self,
        limit: int,
        window_seconds: float,
        *,
        max_keys: int = 4096,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.limit = max(0, int(limit))
        self.window = max(0.0, float(window_seconds))
        self.max_keys = max(16, int(max_keys))
        self._clock = clock
        self._lock = threading.Lock()
        self._hits: Dict[str, Deque[float]] = {}

    # ------------------------------------------------------------------ core
    def _prune(self, bucket: Deque[float], now: float) -> None:
        cutoff = now - self.window
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def check(self, key: str) -> float:
        """不写入；返回 0 表示允许，>0 表示还需等待的秒数。"""
        if self.limit <= 0 or self.window <= 0:
            return 0.0
        now = self._clock()
        with self._lock:
            bucket = self._hits.get(str(key))
            if not bucket:
                return 0.0
            self._prune(bucket, now)
            if len(bucket) < self.limit:
                return 0.0
            return max(0.0, self.window - (now - bucket[0]))

    def record(self, key: str) -> float:
        """写入一次命中；返回与 ``check`` 同语义的等待秒数。"""
        if self.limit <= 0 or self.window <= 0:
            return 0.0
        now = self._clock()
        name = str(key)
        with self._lock:
            bucket = self._hits.get(name)
            if bucket is None:
                if len(self._hits) >= self.max_keys:
                    oldest = next(iter(self._hits))
                    self._hits.pop(oldest, None)
                bucket = deque()
                self._hits[name] = bucket
            self._prune(bucket, now)
            bucket.append(now)
            if len(bucket) < self.limit:
                return 0.0
            return max(0.0, self.window - (now - bucket[0]))

    def clear(self, key: str) -> None:
        with self._lock:
            self._hits.pop(str(key), None)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def snapshot(self, limit: int = 8) -> Dict[str, int]:
        now = self._clock()
        with self._lock:
            rows: Iterable[Tuple[str, Deque[float]]] = list(self._hits.items())[: max(0, limit)]
            return {str(key): sum(1 for ts in bucket if ts > now - self.window) for key, bucket in rows}


# ---------------------------------------------------------------- 应用级配置
_auth_limiter = SlidingWindowLimiter(DEFAULT_AUTH_LIMIT, DEFAULT_AUTH_WINDOW)
_webhook_limiter = SlidingWindowLimiter(DEFAULT_WEBHOOK_LIMIT, DEFAULT_WEBHOOK_WINDOW)


def configure(
    *,
    auth_limit: int = DEFAULT_AUTH_LIMIT,
    auth_window: float = DEFAULT_AUTH_WINDOW,
    webhook_limit: int = DEFAULT_WEBHOOK_LIMIT,
    webhook_window: float = DEFAULT_WEBHOOK_WINDOW,
) -> None:
    """每次建应用时重配；0 表示该面关闭限流（配置层允许，但生产不建议）。"""
    global _auth_limiter, _webhook_limiter
    _auth_limiter = SlidingWindowLimiter(auth_limit, auth_window)
    _webhook_limiter = SlidingWindowLimiter(webhook_limit, webhook_window)


def auth_limiter() -> SlidingWindowLimiter:
    return _auth_limiter


def webhook_limiter() -> SlidingWindowLimiter:
    return _webhook_limiter


def client_host(value: Optional[str]) -> str:
    """只信任 socket 对端；不解析 X-Forwarded-For（由反代自身限流/清洗）。"""
    text = str(value or "").strip().lower()
    return text or "unknown"


def auth_key(surface: str, host: str) -> str:
    return f"auth|{surface}|{client_host(host)}"


def webhook_key(platform: str, bot_id: str, host: str) -> str:
    return f"hook|{str(platform or '').lower()}|{str(bot_id or '')}|{client_host(host)}"


def retry_after_for(retry: float) -> int:
    return max(1, int(round(float(retry) + 0.499)))


__all__ = (
    "DEFAULT_AUTH_LIMIT",
    "DEFAULT_AUTH_WINDOW",
    "DEFAULT_WEBHOOK_LIMIT",
    "DEFAULT_WEBHOOK_WINDOW",
    "SlidingWindowLimiter",
    "auth_key",
    "auth_limiter",
    "client_host",
    "configure",
    "retry_after_for",
    "webhook_key",
    "webhook_limiter",
)
