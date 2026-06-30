"""Cache management endpoints — stats, invalidation, and flush."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import AuthUser, get_current_user
from app.models.common import ApiResponse
from app.services.cache import (
    cache_clear_all,
    cache_invalidate_prefix,
    get_cache_stats,
)

router = APIRouter(prefix="/cache", tags=["Cache"])


@router.get("/stats")
async def cache_stats(user: AuthUser = Depends(get_current_user)):
    """Return cache hit/miss/error statistics."""
    stats = await get_cache_stats()
    return ApiResponse(success=True, data=stats)


@router.post("/invalidate/embeddings")
async def invalidate_embeddings(user: AuthUser = Depends(get_current_user)):
    """Clear all cached embeddings."""
    count = await cache_invalidate_prefix("emb:")
    return ApiResponse(success=True, data={"deleted": count})


@router.post("/invalidate/retrieval")
async def invalidate_retrieval(user: AuthUser = Depends(get_current_user)):
    """Clear all cached retrieval results."""
    count = await cache_invalidate_prefix("ret:")
    return ApiResponse(success=True, data={"deleted": count})


@router.post("/invalidate/generation")
async def invalidate_generation(user: AuthUser = Depends(get_current_user)):
    """Clear all cached generation results."""
    count = await cache_invalidate_prefix("gen:")
    return ApiResponse(success=True, data={"deleted": count})


@router.post("/flush")
async def flush_cache(user: AuthUser = Depends(get_current_user)):
    """Flush the entire cache."""
    await cache_clear_all()
    return ApiResponse(success=True, data={"message": "Cache flushed"})
