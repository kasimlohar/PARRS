"""Top-level API router — aggregates all sub-routers."""

from fastapi import APIRouter

from app.api.cache import router as cache_router
from app.api.chat import router as chat_router
from app.api.dashboard import router as dashboard_router
from app.api.documents import router as documents_router
from app.api.subjects import router as subjects_router

api_router = APIRouter()

api_router.include_router(dashboard_router)
api_router.include_router(subjects_router)
api_router.include_router(documents_router)
api_router.include_router(chat_router)
api_router.include_router(cache_router)
