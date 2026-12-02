"""Simple thread-safe sliding-window rate limiter for API endpoints."""

from collections import defaultdict, deque
import threading
import time
from typing import Deque, Dict

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by client identity."""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        """Record a request for `key` or raise HTTP 429 if limit exceeded."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            queue = self._hits[key]
            while queue and queue[0] < cutoff:
                queue.popleft()
            if len(queue) >= self.max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded for AI endpoint. Please wait before retrying.",
                )
            queue.append(now)

    def reset(self) -> None:
        """Clear recorded hits (useful in tests)."""
        with self._lock:
            self._hits.clear()


def build_rate_limit_key(request: Request, user_id: str | None = None) -> str:
    """Build rate-limit bucket key from authenticated user ID or client host."""
    if user_id:
        return f"user:{user_id}"
    host = request.client.host if request.client else "unknown"
    return f"ip:{host}"
