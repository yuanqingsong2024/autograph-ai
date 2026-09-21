"""
GEO 配额检查装饰器

在工作流执行前检查用户配额，支持：
- 配额检查（generation, sampling, publish 三种类型）
- 预估消耗
- 自动扣除
"""

from __future__ import annotations

import logging
from functools import wraps
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class QuotaExceededError(Exception):
    """配额超限错误"""
    
    def __init__(self, quota_type: str, limit: int, used: int):
        self.quota_type = quota_type
        self.limit = limit
        self.used = used
        super().__init__(f"配额 {quota_type} 超限: 已用 {used}/{limit}")


class GEOQuotaService:
    """
    GEO 工作流配额服务
    
    使用示例：
        service = GEOQuotaService()
        
        # 检查配额
        can_proceed = await service.check_quota(
            user_id=1,
            quota_type="generation",
            estimated_cost=1000
        )
        
        # 扣除配额
        await service.deduct_quota(
            user_id=1,
            quota_type="generation",
            tokens=1000,
            cost=0.01
        )
    """
    
    # 配额类型定义
    QUOTA_TYPES = {
        "generation": {
            "name": "内容生成",
            "default_limit": 100,  # 默认每日限制
        },
        "sampling": {
            "name": "AI 采样",
            "default_limit": 50,
        },
        "publish": {
            "name": "发布",
            "default_limit": 20,
        },
    }
    
    def __init__(self):
        self._tracker = None
    
    @property
    def tracker(self):
        if self._tracker is None:
            from backend.services.usage_tracker import get_usage_tracker
            self._tracker = get_usage_tracker()
        return self._tracker
    
    async def check_quota(
        self,
        user_id: int,
        quota_type: str,
        estimated_cost: float = 0,
        estimated_tokens: int = 0
    ) -> dict[str, Any]:
        """
        检查配额是否足够
        
        Args:
            user_id: 用户 ID
            quota_type: 配额类型 (generation/sampling/publish)
            estimated_cost: 预估成本
            estimated_tokens: 预估 token 数
            
        Returns:
            检查结果
        """
        if quota_type not in self.QUOTA_TYPES:
            return {
                "success": True,
                "can_proceed": True,
                "warning": f"未知配额类型: {quota_type}"
            }
        
        try:
            quota_status = await self.tracker.check_quota(user_id)
            
            if not quota_status.get("quota_enabled", False):
                return {
                    "success": True,
                    "can_proceed": True,
                    "reason": "配额未启用"
                }
            
            daily_tokens = quota_status.get("daily", {}).get("tokens", {})
            daily_cost = quota_status.get("daily", {}).get("cost", {})
            
            used_tokens = daily_tokens.get("used", 0)
            limit_tokens = daily_tokens.get("limit", self.QUOTA_TYPES[quota_type]["default_limit"] * 1000)
            
            used_cost = daily_cost.get("used", 0)
            limit_cost = daily_cost.get("limit", 10.0)  # 默认 $10/天
            
            will_exceed_tokens = (used_tokens + estimated_tokens) > limit_tokens
            will_exceed_cost = (used_cost + estimated_cost) > limit_cost
            
            can_proceed = not (will_exceed_tokens or will_exceed_cost)
            
            return {
                "success": True,
                "can_proceed": can_proceed,
                "quota_type": quota_type,
                "tokens": {
                    "used": used_tokens,
                    "limit": limit_tokens,
                    "remaining": max(0, limit_tokens - used_tokens),
                    "estimated": estimated_tokens,
                    "will_exceed": will_exceed_tokens
                },
                "cost": {
                    "used": used_cost,
                    "limit": limit_cost,
                    "remaining": max(0, limit_cost - used_cost),
                    "estimated": estimated_cost,
                    "will_exceed": will_exceed_cost
                }
            }
            
        except Exception as e:
            logger.error(f"配额检查失败: {e}")
            return {
                "success": False,
                "can_proceed": True,  # 失败时放行，避免阻塞
                "error": str(e)
            }
    
    async def deduct_quota(
        self,
        user_id: int,
        quota_type: str,
        tokens: int = 0,
        cost: float = 0,
        metadata: Optional[dict] = None
    ) -> dict[str, Any]:
        """
        扣除配额
        
        Args:
            user_id: 用户 ID
            quota_type: 配额类型
            tokens: 消耗的 token 数
            cost: 消耗的成本
            metadata: 额外元数据
            
        Returns:
            扣除结果
        """
        if tokens == 0 and cost == 0:
            return {"success": True, "message": "无需扣除"}
        
        try:
            # 使用 usage_tracker 记录
            await self.tracker.record_usage(
                user_id=user_id,
                provider="geo_workflow",
                model=quota_type,
                request_type=f"geo_{quota_type}",
                prompt_tokens=tokens // 2,
                completion_tokens=tokens // 2,
                cost=cost,
                duration_ms=0,
                status="success"
            )
            
            logger.info(f"✅ 配额扣除成功: user={user_id}, type={quota_type}, tokens={tokens}, cost={cost}")
            
            return {
                "success": True,
                "deducted": {
                    "tokens": tokens,
                    "cost": cost
                }
            }
            
        except Exception as e:
            logger.error(f"配额扣除失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def estimate_cost(
        self,
        generation_type: str,
        content_length: int = 0
    ) -> dict[str, Any]:
        """
        预估工作流成本
        
        Args:
            generation_type: 生成类型 (article/faq/product_comparison/video_script)
            content_length: 预估内容长度
            
        Returns:
            预估成本
        """
        # 基于内容长度和类型估算
        base_tokens = {
            "article": 2000,
            "faq": 1000,
            "product_comparison": 2500,
            "video_script": 1500,
        }
        
        generation_tokens = base_tokens.get(generation_type, 1500)
        sampling_tokens = 500  # 每次采样
        total_tokens = generation_tokens + (sampling_tokens * 3)  # 假设 3 次采样
        
        # 粗略估算成本 (假设 $0.001/1K tokens)
        estimated_cost = total_tokens * 0.000001
        
        return {
            "estimated_tokens": total_tokens,
            "estimated_cost": estimated_cost,
            "breakdown": {
                "generation": generation_tokens,
                "sampling": sampling_tokens * 3,
                "total": total_tokens
            }
        }


# 全局单例
_quota_service: Optional[GEOQuotaService] = None


def get_geo_quota_service() -> GEOQuotaService:
    """获取配额服务单例"""
    global _quota_service
    if _quota_service is None:
        _quota_service = GEOQuotaService()
    return _quota_service


def require_quota(quota_type: str):
    """
    配额检查装饰器
    
    使用示例：
        @router.post("/execute")
        @require_quota("generation")
        async def execute_workflow(...):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 从 kwargs 中获取 user_id
            user_id = kwargs.get("current_user", {}).get("id") if isinstance(kwargs.get("current_user"), dict) else kwargs.get("user_id")
            
            if user_id is None:
                # 尝试从 Depends 获取
                for arg in args:
                    if isinstance(arg, dict) and "id" in arg:
                        user_id = arg.get("id")
                        break
            
            if user_id is not None:
                service = get_geo_quota_service()
                result = await service.check_quota(user_id, quota_type)
                
                if not result.get("can_proceed", True):
                    from fastapi import HTTPException
                    raise HTTPException(
                        status_code=429,
                        detail={
                            "error": "配额超限",
                            "quota_type": quota_type,
                            "remaining": result.get("tokens", {}).get("remaining", 0),
                            "reset_at": "次日零点"
                        }
                    )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator
