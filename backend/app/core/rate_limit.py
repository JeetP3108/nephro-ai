"""Lightweight in-memory sliding-window rate limiter."""

from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Track request timestamps per key inside a one-minute window."""

    def __init__(self, limit: int, window_seconds: float = 60.0) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.limit:
                retry_after = max(1, math.ceil(bucket[0] + self.window_seconds - now))
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


_LIMITER: SlidingWindowRateLimiter | None = None
_LIMITER_LIMIT: int | None = None
_LIMITER_LOCK = threading.Lock()


def get_rate_limiter(limit: int) -> SlidingWindowRateLimiter:
    global _LIMITER, _LIMITER_LIMIT
    with _LIMITER_LOCK:
        if _LIMITER is None or _LIMITER_LIMIT != limit:
            _LIMITER = SlidingWindowRateLimiter(limit)
            _LIMITER_LIMIT = limit
        return _LIMITER


def reset_rate_limiter() -> None:
    global _LIMITER, _LIMITER_LIMIT
    with _LIMITER_LOCK:
        if _LIMITER is not None:
            _LIMITER.reset()
        _LIMITER = None
        _LIMITER_LIMIT = None
