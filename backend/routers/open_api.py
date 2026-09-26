"""Open API 网关（实验 / 未正式交付）

AG-GAP-012：当前仅提供需登录的 health 探测，不是面向第三方的正式 Open API。
无 API Key 网关、无业务资源 CRUD、无版本化对外 SLA。
对外文档与定价页不得宣称「Open API 已上线」。
"""
from fastapi import APIRouter, Depends

from backend.middleware.auth_middleware import get_current_user
from backend.core.settings import settings

router = APIRouter(tags=["Open API（实验）"])

OPEN_API_STATUS = "experimental"  # planned | experimental | ga


@router.get("/health")
async def health(current_user: dict = Depends(get_current_user)):
    """Return experimental Open API status (authenticated)."""
    return {
        "message": "Open API 处于实验状态（仅 health）",
        "data": {
            "status": "ok",
            "open_api_status": OPEN_API_STATUS,
            "ga": False,
            "authenticated_user_id": current_user.get("id"),
            "available_endpoints": ["GET /api/v1/open/v1/health"],
            "notes": [
                "非第三方正式网关；无 API Key 鉴权面",
                "业务能力请使用现有 /api/v1/* 用户 JWT API",
            ],
            "redis": {
                "enabled": bool(settings.redis_enabled),
                "available": False,
            },
        },
    }
