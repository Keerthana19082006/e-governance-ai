import time
from collections import OrderedDict
from typing import List
from fastapi import HTTPException, Request, status
from app.core.config import settings


class SlidingWindowRateLimiter:
    """Bounded in-memory sliding-window rate limiter with stale IP eviction."""

    def __init__(self, max_entries: int = 10000):
        self.max_entries = max_entries
        self._buckets: OrderedDict[str, List[float]] = OrderedDict()

    def clear(self) -> None:
        self._buckets.clear()

    def check(self, key: str, limit: int, window_seconds: float = 60.0) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds

        existing = self._buckets.get(key, [])
        active = [ts for ts in existing if ts > cutoff]

        if len(active) >= limit:
            self._buckets[key] = active
            self._buckets.move_to_end(key)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Maximum {limit} requests per minute.",
            )

        active.append(now)
        self._buckets[key] = active
        self._buckets.move_to_end(key)

        # Evict oldest buckets if bounded capacity exceeded
        while len(self._buckets) > self.max_entries:
            self._buckets.popitem(last=False)


rate_limiter = SlidingWindowRateLimiter()


def get_client_ip(request: Request) -> str:
    """Extract client IP safely, trusting X-Forwarded-For only when configured."""
    if settings.TRUST_PROXY_HEADERS:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            first_ip = xff.split(",")[0].strip()
            if first_ip:
                return first_ip
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
    return request.client.host if request.client else "127.0.0.1"

