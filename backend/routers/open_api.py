"""Minimal authenticated Open API endpoints."""
from fastapi import APIRouter, Depends

from backend.middleware.auth_middleware import get_current_user
from backend.core.settings import settings
from backend.services.ws_manager import manager

router = APIRouter(tags=["Open API"])


@router.get("/health")
async def health(current_user: dict = Depends(get_current_user)):
    """Return API and optional Redis listener status."""
    return {
        "message": "Open API 可用",
        "data": {
            "status": "ok",
            "authenticated_user_id": current_user.get("id"),
            "redis": {
                "enabled": bool(settings.redis_enabled),
                "available": bool(manager.redis_available),
            },
        },
    }
