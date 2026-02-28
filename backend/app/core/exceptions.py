"""
Custom exception classes and FastAPI exception handlers.
"""

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse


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


# ---------- FastAPI exception handlers ----------

async def parrs_exception_handler(_request: Request, exc: ParrsException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "data": None, "message": exc.message},
    )


async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "data": None, "message": exc.detail},
    )


async def generic_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"success": False, "data": None, "message": "Internal server error"},
    )
