"""A small in-memory rate limiter for login, sign-up and verification.

Following the OWASP Authentication Cheat Sheet, failed logins are limited
per ACCOUNT (so spreading guesses over many IP addresses doesn't help) and
per IP address (so one machine can't try many accounts).

The counts live in this process's memory. That is fine for one server
(Render's free plan runs one). With several servers you would keep them
in a shared store such as Redis instead.
"""
import math
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, window: float, now: float) -> deque[float]:
        hits = self._hits[key]
        while hits and hits[0] <= now - window:
            hits.popleft()
        return hits

    def check(self, key: str, limit: int, window: float) -> None:
        """Raise 429 if `key` already used up `limit` hits in the last `window` seconds."""
        now = time.monotonic()
        with self._lock:
            hits = self._prune(key, window, now)
            if len(hits) >= limit:
                retry = max(1, math.ceil(hits[0] + window - now))
                raise HTTPException(
                    429,
                    f"Too many attempts. Please wait {retry // 60 or 1} minute(s) and try again.",
                    headers={"Retry-After": str(retry)},
                )

    def hit(self, key: str) -> None:
        with self._lock:
            self._hits[key].append(time.monotonic())

    def clear(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._hits.clear()
            else:
                self._hits.pop(key, None)


limiter = RateLimiter()

WINDOW = 15 * 60  # 15 minutes
FAILED_LOGINS_PER_ACCOUNT = 10
FAILED_LOGINS_PER_IP = 30
SIGNUPS_PER_IP = 10


def client_ip(request: Request) -> str:
    """The caller's IP. Render's proxy adds the real address as the LAST
    entry of X-Forwarded-For (earlier entries can be faked by the caller)."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"
