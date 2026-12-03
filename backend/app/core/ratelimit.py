"""In-process rate limits for the paid Gemini paths (one Cloud Run instance = one set of counters).

Gemini is reached only through /ws/voice, so the limits sit there (see app/api/voice.py):
  * voice sessions started per user per hour
  * voice sessions open at once per user
  * turns per user per minute (a typed/recognised message in text mode, a push-to-talk utterance in Live mode)
  * Live session length
The process-wide request pacer for text calls is GEMINI_TEXT_RPM (agent/gemini._Pacer).
"""
from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque


class SlidingWindow:
    """At most `limit` events per `window_s` seconds per key."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_s: float, now: float | None = None) -> int | None:
        """Record an event. Returns None when allowed, else the whole seconds until the next event is allowed."""
        if limit <= 0:
            return None  # 0 = unlimited
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= now - window_s:
                q.popleft()
            if len(q) >= limit:
                return max(1, math.ceil(q[0] + window_s - now))
            q.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


class Concurrency:
    """At most `limit` open slots per key."""

    def __init__(self) -> None:
        self._open: dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()

    def acquire(self, key: str, limit: int) -> bool:
        with self._lock:
            if 0 < limit <= self._open[key]:
                return False
            self._open[key] += 1
            return True

    def release(self, key: str) -> None:
        with self._lock:
            self._open[key] = max(0, self._open[key] - 1)

    def reset(self) -> None:
        with self._lock:
            self._open.clear()


session_starts = SlidingWindow()
turns = SlidingWindow()
open_sessions = Concurrency()


def reset_all() -> None:
    session_starts.reset()
    turns.reset()
    open_sessions.reset()


def limited_message(what: str, retry_after_s: int) -> dict:
    wait = f"{retry_after_s} s" if retry_after_s < 120 else f"{math.ceil(retry_after_s / 60)} min"
    return {"type": "error", "code": "rate_limited", "retry_after_s": retry_after_s,
            "message": f"Too many {what}. Please wait {wait} and try again."}
