"""Shared response wrappers that match the frontend ApiResponse<T> type."""

from __future__ import annotations

from typing import Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Standard API response envelope.

    Frontend expects: { success: boolean; data: T | null; message?: string }
    """
    success: bool = True
    data: Optional[T] = None
    message: Optional[str] = None


class PaginatedResponse(BaseModel, Generic[T]):
    success: bool = True
    data: Optional[list[T]] = None
    total: int = 0
    page: int = 1
    per_page: int = 20
    message: Optional[str] = None
