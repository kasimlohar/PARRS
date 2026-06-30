"""Per-user sliding-window rate limiter.

Uses Redis (if available from the cache layer) with a fallback to an in-memory
token-bucket.  Exposed as a FastAPI middleware that checks **authenticated**
requests only (the user ID comes from the JWT).

Rate limit headers are always returned:
  X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Any

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.config import settings

logger = logging.getLogger(__name__)


# ── In-memory sliding window (fallback when Redis is unavailable) ─────────────

class _MemoryWindow:
    """Per-key sliding-window counter backed by a list of timestamps."""

    def __init__(self) -> None:
        self._windows: dict[str, list[float]] = defaultdict(list)

    def hit(self, key: str, limit: int, window_secs: int = 60) -> tuple[bool, int, int]:
        """Record a hit.  Returns (allowed, remaining, reset_epoch)."""
        now = time.time()
        cutoff = now - window_secs
        # Prune expired entries
        self._windows[key] = [t for t in self._windows[key] if t > cutoff]
        count = len(self._windows[key])

        if count >= limit:
            reset_at = int(self._windows[key][0] + window_secs)
            return False, 0, reset_at

        self._windows[key].append(now)
        remaining = limit - count - 1
        reset_at = int(now + window_secs)
        return True, remaining, reset_at


_mem_window = _MemoryWindow()


# ── Redis sliding window ─────────────────────────────────────────────────────

async def _redis_hit(key: str, limit: int, window_secs: int = 60) -> tuple[bool, int, int] | None:
    """Try Redis ZSET sliding window.  Returns None if Redis not available."""
    try:
        from app.services.cache import _redis_client
        if _redis_client is None:
            return None

        now = time.time()
        cutoff = now - window_secs
        pipe = _redis_client.pipeline()
        pipe.zremrangebyscore(key, 0, cutoff)
        pipe.zadd(key, {str(now): now})
        pipe.zcard(key)
        pipe.expire(key, window_secs + 1)
        results = await pipe.execute()  # type: ignore[misc]
        count = results[2]

        if count > limit:
            # Remove the just-added entry since we're over limit
            await _redis_client.zrem(key, str(now))  # type: ignore[misc]
            # Get the oldest entry to calculate reset time
            oldest = await _redis_client.zrange(key, 0, 0, withscores=True)  # type: ignore[misc]
            reset_at = int(oldest[0][1] + window_secs) if oldest else int(now + window_secs)
            return False, 0, reset_at

        remaining = limit - count
        reset_at = int(now + window_secs)
        return True, remaining, reset_at
    except Exception as exc:
        logger.debug("Redis rate-limit check failed, falling back to memory: %s", exc)
        return None


# ── Middleware ─────────────────────────────────────────────────────────────────

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limiter scoped per authenticated user.

    Unauthenticated requests and health/docs paths are exempt.
    """

    # Paths exempt from rate limiting
    EXEMPT_PREFIXES = ("/health", "/docs", "/redoc", "/openapi.json")

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint,
    ) -> Response:
        # Skip if rate limiting is disabled
        if settings.rate_limit_per_minute <= 0:
            return await call_next(request)

        # Skip exempt paths
        path = request.url.path
        if any(path.startswith(p) for p in self.EXEMPT_PREFIXES):
            return await call_next(request)

        # Extract user ID from auth header (lightweight — don't fully validate here,
        # that happens in get_current_user).  We just need a key.
        user_key = self._extract_user_key(request)
        if user_key is None:
            # Unauthenticated — rate limit by IP instead
            forwarded = request.headers.get("x-forwarded-for")
            user_key = f"ip:{forwarded.split(',')[0].strip()}" if forwarded else f"ip:{request.client.host if request.client else 'unknown'}"

        rate_key = f"rl:{user_key}"
        limit = settings.rate_limit_per_minute

        # Try Redis first, fall back to memory
        result = await _redis_hit(rate_key, limit, window_secs=60)
        if result is None:
            result = _mem_window.hit(rate_key, limit, window_secs=60)

        allowed, remaining, reset_at = result

        if not allowed:
            logger.warning("Rate limit exceeded for %s", user_key)
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "success": False,
                    "data": None,
                    "message": f"Rate limit exceeded. Max {limit} requests per minute.",
                },
                headers={
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_at),
                    "Retry-After": str(max(reset_at - int(time.time()), 1)),
                },
            )

        response = await call_next(request)

        # Attach rate limit headers to every response
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_at)

        return response

    @staticmethod
    def _extract_user_key(request: Request) -> str | None:
        """Cheaply extract a user identifier from the Authorization header."""
        auth = request.headers.get("authorization", "")
        if not auth.startswith("Bearer "):
            return None
        token = auth[7:]
        # Decode just the payload (no verification — that's done later)
        try:
            import base64
            payload_b64 = token.split(".")[1]
            # Add padding
            payload_b64 += "=" * (-len(payload_b64) % 4)
            import json
            payload = json.loads(base64.urlsafe_b64decode(payload_b64))
            sub = payload.get("sub")
            return f"user:{sub}" if sub else None
        except Exception:
            return None
