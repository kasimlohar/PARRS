"""Request-scoped middleware: request IDs, security headers, body size limits.

These are lightweight Starlette middlewares added to the FastAPI app.
"""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.config import settings

logger = logging.getLogger(__name__)


# ── Request ID + Logging Middleware ───────────────────────────────────────────

class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a unique X-Request-Id to every request/response for tracing.

    Also logs request method, path, status, and duration.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint,
    ) -> Response:
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
        # Store on request state so handlers can access it
        request.state.request_id = request_id

        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        response.headers["X-Request-Id"] = request_id

        # Structured access log (skip health checks to reduce noise)
        if request.url.path != "/health":
            logger.info(
                "req=%s %s %s → %d (%dms)",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
                elapsed_ms,
            )

        return response


# ── Security Headers Middleware ───────────────────────────────────────────────

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add standard security headers to all responses."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint,
    ) -> Response:
        response = await call_next(request)

        # Prevent MIME-type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"
        # XSS protection (legacy browsers)
        response.headers["X-XSS-Protection"] = "1; mode=block"
        # Don't leak referrer beyond origin
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        # Restrict permissions
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        # Strict transport security (only effective over HTTPS)
        if not settings.debug:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response


# ── Request Body Size Limit Middleware ────────────────────────────────────────

class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests with Content-Length exceeding the configured max.

    - File uploads: max_file_size_mb (default 50 MB)
    - JSON bodies: 1 MB (generous for chat payloads)
    """

    MAX_JSON_BYTES = 1 * 1024 * 1024        # 1 MB
    UPLOAD_PATHS = ("/api/documents/upload",)

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint,
    ) -> Response:
        content_length = request.headers.get("content-length")
        if content_length is None:
            return await call_next(request)

        try:
            size = int(content_length)
        except ValueError:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"success": False, "data": None, "message": "Invalid Content-Length header"},
            )

        path = request.url.path
        if any(path.startswith(p) for p in self.UPLOAD_PATHS):
            max_bytes = settings.max_file_size_mb * 1024 * 1024
        else:
            max_bytes = self.MAX_JSON_BYTES

        if size > max_bytes:
            max_mb = max_bytes / (1024 * 1024)
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={
                    "success": False,
                    "data": None,
                    "message": f"Request body too large. Maximum: {max_mb:.0f} MB",
                },
            )

        return await call_next(request)
