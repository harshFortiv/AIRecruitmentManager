from __future__ import annotations

import hashlib
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from math import ceil
from typing import Callable


@dataclass
class _AttemptBucket:
    attempts: deque[float] = field(default_factory=deque)
    blocked_until: float = 0.0


class LoginRateLimiter:
    def __init__(
        self,
        max_email_attempts: int,
        max_ip_attempts: int,
        window_seconds: int,
        block_seconds: int,
        clock: Callable[[], float] = time.monotonic,
        max_buckets: int = 10_000,
    ):
        self._limits = {
            "email": max_email_attempts,
            "ip": max_ip_attempts,
        }
        self._window_seconds = window_seconds
        self._block_seconds = block_seconds
        self._clock = clock
        self._max_buckets = max_buckets
        self._buckets: OrderedDict[str, _AttemptBucket] = OrderedDict()
        self._lock = threading.Lock()

    @staticmethod
    def _digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def _keys(self, email: str, client_ip: str) -> tuple[str, str]:
        normalized_email = email.strip().casefold()
        return (
            f"email:{self._digest(normalized_email)}",
            f"ip:{self._digest(client_ip or 'unknown')}",
        )

    def _prune(self, now: float) -> None:
        expired = []
        for key, bucket in self._buckets.items():
            while bucket.attempts and now - bucket.attempts[0] >= self._window_seconds:
                bucket.attempts.popleft()
            if bucket.blocked_until <= now:
                bucket.blocked_until = 0.0
            if not bucket.attempts and not bucket.blocked_until:
                expired.append(key)
        for key in expired:
            self._buckets.pop(key, None)

    def retry_after(self, email: str, client_ip: str) -> int | None:
        now = self._clock()
        with self._lock:
            self._prune(now)
            retry_after = max(
                (bucket.blocked_until - now
                 for key in self._keys(email, client_ip)
                 if (bucket := self._buckets.get(key)) is not None
                 and bucket.blocked_until > now),
                default=0.0,
            )
            return ceil(retry_after) if retry_after else None

    def record_failure(self, email: str, client_ip: str) -> None:
        now = self._clock()
        with self._lock:
            self._prune(now)
            for key, limit in zip(self._keys(email, client_ip), self._limits.values()):
                bucket = self._buckets.setdefault(key, _AttemptBucket())
                bucket.attempts.append(now)
                if len(bucket.attempts) >= limit:
                    bucket.blocked_until = now + self._block_seconds
                self._buckets.move_to_end(key)
            while len(self._buckets) > self._max_buckets:
                self._buckets.popitem(last=False)

    def record_success(self, email: str) -> None:
        email_key = f"email:{self._digest(email.strip().casefold())}"
        with self._lock:
            self._buckets.pop(email_key, None)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
