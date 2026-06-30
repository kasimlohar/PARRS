"""
Custom exception classes and FastAPI exception handlers.

All error responses follow the standard envelope:
  { "success": false, "data": null, "message": "..." }
"""

import logging

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class ParrsException(Exception):
    """Base exception for PARRS backend."""
    def __init__(self, message: str = "Internal server error", status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class DocumentProcessingError(ParrsException):
    """Raised when document ingestion / processing fails."""
    def __init__(self, message: str = "Document processing failed"):
        super().__init__(message=message, status_code=500)


class DuplicateDocumentError(ParrsException):
    """Raised when a duplicate file hash is detected."""
    def __init__(self, message: str = "This document has already been uploaded"):
        super().__init__(message=message, status_code=409)


class RetrievalError(ParrsException):
    """Raised when the retrieval pipeline fails."""
    def __init__(self, message: str = "Retrieval failed"):
        super().__init__(message=message, status_code=500)


class LLMError(ParrsException):
    """Raised when the LLM call fails."""
    def __init__(self, message: str = "LLM generation failed"):
        super().__init__(message=message, status_code=502)


class FileTooLargeError(ParrsException):
    """Raised when uploaded file exceeds size limit."""
    def __init__(self, max_mb: int):
        super().__init__(
            message=f"File exceeds the maximum allowed size of {max_mb} MB",
            status_code=413,
        )


class RateLimitError(ParrsException):
    """Raised when rate limit is exceeded."""
    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message=message, status_code=429)


class ValidationError(ParrsException):
    """Raised for custom input validation failures."""
    def __init__(self, message: str = "Validation error"):
        super().__init__(message=message, status_code=422)


# ---------- FastAPI exception handlers ----------

def _request_id(request: Request) -> str:
    """Extract the request ID attached by RequestIdMiddleware."""
    return getattr(request.state, "request_id", "unknown")


async def parrs_exception_handler(request: Request, exc: ParrsException) -> JSONResponse:
    logger.warning("ParrsException [req=%s]: %s (status=%d)", _request_id(request), exc.message, exc.status_code)
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "data": None, "message": exc.message},
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    logger.warning("HTTPException [req=%s]: %s (status=%d)", _request_id(request), exc.detail, exc.status_code)
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "data": None, "message": exc.detail},
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle Pydantic / FastAPI request validation errors with user-friendly messages."""
    errors = exc.errors()
    # Build concise error messages
    messages: list[str] = []
    for err in errors[:5]:  # limit to first 5 errors
        loc = " → ".join(str(l) for l in err.get("loc", []) if l != "body")
        msg = err.get("msg", "invalid value")
        messages.append(f"{loc}: {msg}" if loc else msg)

    detail = "; ".join(messages) if messages else "Invalid request data"
    logger.info("Validation error [req=%s]: %s", _request_id(request), detail)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"success": False, "data": None, "message": detail},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled exception [req=%s]: %s: %s",
        _request_id(request), type(exc).__name__, exc,
        exc_info=True,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"success": False, "data": None, "message": "Internal server error"},
    )
