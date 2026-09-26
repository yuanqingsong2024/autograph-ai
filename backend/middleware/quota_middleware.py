"""
配额装饰器与依赖注入

用于在路由中快速挂载配额检查。
"""
from functools import wraps
from typing import Callable, Optional
from fastapi import HTTPException

try:
    from backend.services.quota_engine import QuotaEngine, QuotaExceededError
except ImportError:
    from services.quota_engine import QuotaEngine, QuotaExceededError


# Feature 枚举
class QuotaFeature:
    """配额特性枚举"""
    GEO_SCORE = "geo_score"
    WEBSITE_AUDIT = "website_audit"
    KEYWORD_EXPAND = "keyword_expand"
    AI_GENERATION = "ai_generation"
    CITATION_CHECK = "citation_check"
    GEO_CHAT = "geo_chat"
    TECHNICAL_SEO = "technical_seo"


def require_quota(feature: str, amount: int = 1):
    """
    配额检查装饰器

    用法:
    @router.post("/analyze")
    @require_quota(QuotaFeature.GEO_SCORE)
    async def analyze():
        ...
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 获取 current_user
            current_user = kwargs.get('current_user')
            if not current_user:
                raise HTTPException(status_code=401, detail="未认证")

            org_id = current_user.get('org_id') or current_user.get('user_id', 1)
            plan = current_user.get('plan', 'free')

            try:
                engine = QuotaEngine()
                result = await engine.consume_or_raise(
                    org_id=org_id,
                    plan=plan,
                    feature=feature,
                    amount=amount
                )
                # 将配额信息注入到 kwargs
                kwargs['_quota_info'] = result
                return await func(*args, **kwargs)
            except QuotaExceededError as e:
                raise HTTPException(
                    status_code=429,
                    detail={
                        "error": "配额不足",
                        "message": f"您的 {feature} 配额已用完，请升级套餐或等待重置",
                        "quota_type": feature,
                        "limit": e.limit,
                        "current": e.current,
                    }
                )
            except Exception as e:
                # 非配额错误继续抛出
                raise

        return wrapper
    return decorator


async def check_quota(
    current_user: dict,
    feature: str,
    amount: int = 1
) -> dict:
    """
    检查配额（不扣减）

    用法:
    async def my_endpoint(current_user: dict = Depends(get_current_user)):
        quota_info = await check_quota(current_user, QuotaFeature.GEO_SCORE)
        if quota_info['remaining'] < 5:
            return {"warning": "配额即将用完"}
    """
    org_id = current_user.get('org_id') or current_user.get('user_id', 1)
    plan = current_user.get('plan', 'free')

    engine = QuotaEngine()
    return await engine.get_usage(org_id, plan, feature)
