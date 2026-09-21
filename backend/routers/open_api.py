"""Minimal authenticated Open API endpoints."""
from fastapi import APIRouter, Depends

from backend.middleware.auth_middleware import get_current_user
from backend.core.settings import settings

router = APIRouter(tags=["Open API"])


@router.get("/health")
async def health(current_user: dict = Depends(get_current_user)):
    """Return API status."""
    return {
        "message": "Open API 可用",
        "data": {
            "status": "ok",
            "authenticated_user_id": current_user.get("id"),
            "redis": {
                "enabled": bool(settings.redis_enabled),
                "available": False,  # WebSocket/Redis 监听器已移除
            },
        },
    }
