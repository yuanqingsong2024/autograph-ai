"""
配额查询 API 路由

提供当前用户配额使用情况的查询接口。
F6: 配额统一闸 [AG-OPT-008]
"""
import logging
from typing import List, Dict, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse
from backend.services.quota_engine import QuotaFeature, get_quota_engine
from backend.services.org_context import resolve_quota_subject

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/quota", tags=["配额管理"])


# =============================================================================
# 功能名映射（F6 前端统一对话框使用）
# =============================================================================

QUOTA_FEATURE_LABELS: Dict[str, str] = {
    QuotaFeature.GEO_SCORE: "可引用性评分",
    QuotaFeature.WEBSITE_AUDIT: "网站审计",
    QuotaFeature.KEYWORD_EXPAND: "关键词问题扩展",
    QuotaFeature.AI_GENERATION: "AI 生成",
    QuotaFeature.CITATION_CHECK: "引用观察检索",
    QuotaFeature.GEO_CHAT: "GEO 智能助手",
    QuotaFeature.TECHNICAL_SEO: "技术 SEO 分析",
    QuotaFeature.EEAT_ANALYZE: "E-E-A-T 检测",
    QuotaFeature.CORE_EEAT_AUDIT: "CORE-EEAT 审计",
    QuotaFeature.AI_VISIBILITY_SAMPLE: "AI 可见度追踪采样",
}


# =============================================================================
# 响应模型
# =============================================================================

class QuotaFeatureUsage(BaseModel):
    """单个功能的配额使用情况"""
    feature: str
    label: str
    used: int
    limit: int
    remaining: int
    is_unlimited: bool
    reset_at: str


class QuotaUsageResponse(BaseModel):
    """配额使用情况响应"""
    plan: str
    subject: str  # "org" | "user"
    backend: str  # "memory" | "redis"
    features: List[QuotaFeatureUsage]


# =============================================================================
# 端点
# =============================================================================

@router.get("/usage", response_model=BaseResponse)
async def get_quota_usage(
    current_user: dict = Depends(get_current_user),
):
    """
    获取当前用户的配额使用情况。

    返回所有已注册 QuotaFeature 的使用统计。
    """
    user_id = current_user.get("id")
    if user_id is None:
        return BaseResponse(
            success=False,
            message="未认证",
        )

    # PM 决策 34（P2 §4）：解析真失败 → 503（服务不可用），非 500；不静默降级。
    # no such table 已在 org_context 内部容错（返回 None → 走 user subject），不会抛到此处。
    # ⚠️ HTTPException 继承自 Exception → 必须先 except HTTPException: raise
    #    原样透出业务 4xx（如 403 无权访问组织），否则被吞成 503 → 客户端把
    #    「没权限」读成「服务端挂了可无限重试」→ 重试风暴（P2 批次2 乙）。
    try:
        subject = resolve_quota_subject(user_id, current_user)
    except HTTPException:
        raise
    except Exception:
        logger.exception("解析配额主体失败 user_id=%s → 503（quota/usage）", user_id)
        raise HTTPException(status_code=503, detail="服务暂时不可用，请稍后重试")
    engine = get_quota_engine()

    # 遍历所有 feature
    features: List[QuotaFeatureUsage] = []
    for feature_key in dir(QuotaFeature):
        if feature_key.startswith("_"):
            continue
        feature = getattr(QuotaFeature, feature_key)
        if not isinstance(feature, str):
            continue

        usage = await engine.get_usage(
            subject=subject.key,
            plan=subject.plan,
            feature=feature,
        )

        features.append(QuotaFeatureUsage(
            feature=feature,
            label=QUOTA_FEATURE_LABELS.get(feature, feature),
            used=usage.get("used", 0),
            limit=usage.get("limit", 0),
            remaining=usage.get("remaining", 0),
            is_unlimited=usage.get("is_unlimited", False),
            reset_at=usage.get("reset_at", ""),
        ))

    return BaseResponse(
        success=True,
        message="获取成功",
        data=QuotaUsageResponse(
            plan=subject.plan,
            subject="org" if subject.org_id else "user",
            backend=engine.backend,
            features=features,
        ),
    )
