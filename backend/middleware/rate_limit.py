"""Thread-safe sliding-window rate limiter middleware for NexaAI API."""
import math
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional, Tuple
from flask import jsonify, request

from config import config


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by client identity and route bucket."""

    def __init__(self):
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: int = 60, now: Optional[float] = None) -> Tuple[bool, int, int]:
        """Record a hit if under limit. Returns (allowed, remaining, reset_seconds)."""
        ts = now if now is not None else time.monotonic()
        cutoff = ts - window_seconds
        with self._lock:
            q = self._buckets[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                oldest = q[0]
                reset_after = max(1, math.ceil(window_seconds - (ts - oldest)))
                return False, 0, reset_after
            q.append(ts)
            remaining = max(0, limit - len(q))
            reset_after = max(1, math.ceil(window_seconds - (ts - q[0]))) if q else window_seconds
            return True, remaining, reset_after

    def stats(self) -> Dict[str, int]:
        """Return summary statistics for active rate-limiter buckets."""
        with self._lock:
            return {
                "active_buckets": len(self._buckets),
                "tracked_requests": sum(len(q) for q in self._buckets.values()),
            }

    def reset(self, key: Optional[str] = None):
        """Clear one bucket or all buckets."""
        with self._lock:
            if key is None:
                self._buckets.clear()
            else:
                self._buckets.pop(key, None)


rate_limiter = SlidingWindowRateLimiter()


def _resolve_client_key() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    client_ip = forwarded or request.remote_addr or "127.0.0.1"
    user_id = request.headers.get("X-User-Id", "")
    bucket = "auth" if request.path.startswith("/api/auth/") else "api"
    return f"{bucket}:{user_id or client_ip}"


def register_rate_limit_middleware(app):
    """Enforce sliding-window rate limiting and emit X-RateLimit-* headers on /api/* endpoints."""
    app.config.setdefault("RATE_LIMIT_ENABLED", True)
    app.config.setdefault("RATE_LIMIT_WINDOW_SECONDS", 60)

    @app.before_request
    def _enforce_rate_limit():
        if not app.config.get("RATE_LIMIT_ENABLED", True):
            return None
        if not request.path.startswith("/api/"):
            return None
        if request.path in ("/api/health", "/api/notifications/stream"):
            return None

        limit = int(app.config.get("RATE_LIMIT_MAX", config.RATE_LIMIT_PER_MINUTE))
        if request.path in ("/api/auth/login", "/api/auth/register"):
            limit = int(app.config.get("AUTH_RATE_LIMIT_MAX", max(30, limit // 2)))
        window = int(app.config.get("RATE_LIMIT_WINDOW_SECONDS", 60))

        key = _resolve_client_key()
        allowed, remaining, reset_after = rate_limiter.check(key, limit=limit, window_seconds=window)
        request._rate_limit_meta = (limit, remaining, reset_after)
        if not allowed:
            resp = jsonify({
                "error": "Rate limit exceeded. Please retry shortly.",
                "code": "rate_limited",
                "status": 429,
                "retry_after_seconds": reset_after,
            })
            resp.status_code = 429
            resp.headers["Retry-After"] = str(reset_after)
            resp.headers["X-RateLimit-Limit"] = str(limit)
            resp.headers["X-RateLimit-Remaining"] = "0"
            resp.headers["X-RateLimit-Reset"] = str(reset_after)
            return resp
        return None

    @app.after_request
    def _attach_rate_limit_headers(response):
        meta = getattr(request, "_rate_limit_meta", None)
        if meta:
            limit, remaining, reset_after = meta
            response.headers["X-RateLimit-Limit"] = str(limit)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(reset_after)
        return response
