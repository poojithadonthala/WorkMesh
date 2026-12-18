from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass

from fastapi import Request

from workmesh.core.errors import http_error


@dataclass(frozen=True)
class RateLimitRule:
    name: str
    limit: int
    window_seconds: int


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._events.clear()

    def check(self, key: str, rule: RateLimitRule) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - rule.window_seconds
        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= rule.limit:
                retry_after = max(1, int(rule.window_seconds - (now - bucket[0]) + 0.999))
                return False, retry_after
            bucket.append(now)
            # prune empty bucket occasionally
            if not bucket:
                self._events.pop(key, None)
            return True, 0


rate_limiter = InMemoryRateLimiter()


def client_ip(request: Request) -> str:
    # Do not trust client-supplied forwarding headers: they are trivially spoofable
    # and would let a caller rotate rate-limit buckets at will. Deployments behind a
    # proxy must make the peer address available through request.client.
    client = request.client.host if request.client else "unknown"
    return (client or "unknown")[:100]


def enforce_rate_limit(request: Request, rule: RateLimitRule, *parts: str) -> None:
    key = "|".join([rule.name, client_ip(request), *[p.strip().lower() for p in parts if p]])
    allowed, retry_after = rate_limiter.check(key, rule)
    if not allowed:
        raise http_error(
            429,
            "Too many requests. Please try again later.",
            "RATE_LIMITED",
            headers={"Retry-After": str(retry_after)},
        )
