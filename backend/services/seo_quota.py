"""
SEO 配额服务

为 SEO SaaS MVP 提供按次配额（而非 token/cost 配额）。
采用与 content_optimizer / usage_tracker 一致的服务自建表模式：
- 本地 declarative Base
- 表结构统一由 alembic/versions/initial_schema.py 建表管理
- 全局单例 get_quota_manager()
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional, Tuple

from sqlalchemy import Boolean, Column, DateTime, Integer, String

from backend.core.database_config import db_manager

import logging
from backend.models.db_models import Base, SEOQuotaModel

logger = logging.getLogger(__name__)

#: 历史 id 到新口径的映射（存量数据兼容，见 _normalize_plan_id）
_LEGACY_ID_MAPPING = [
    ("personal", "pro"),
    ("team", "agency"),
]
_LEGACY_ID_MAP = dict(_LEGACY_ID_MAPPING)


class QuotaManager:
    """SEO 配额管理器（按次）"""

    #: 新口径 plan id（与 pricing.json 一致：free / pro / agency / enterprise）
    PLAN_LIMITS = {
        "free": {
            "daily_optimize_limit": 1,
            "monthly_optimize_limit": 1,
        },
        "pro": {
            "daily_optimize_limit": 10,
            "monthly_optimize_limit": 30,
        },
        "agency": {
            "daily_optimize_limit": 100,
            "monthly_optimize_limit": 300,
        },
        "enterprise": {
            "daily_optimize_limit": 100,
            "monthly_optimize_limit": 300,
        },
    }

    def __init__(self):
        self.db_manager = db_manager

    @staticmethod
    def _normalize_plan_id(plan: Optional[str]) -> str:
        """
        把历史 plan id 归一化为新口径 id。

        存量数据库中可能仍是旧值，统一映射到新口径，避免额度回落到 free。
        未知 id 一律按 free 处理。
        """
        if not plan:
            return "free"
        key = str(plan).strip().lower()
        return _LEGACY_ID_MAP.get(key, key)

    def _default_limits(self, plan: str) -> Dict[str, int]:
        plan_id = self._normalize_plan_id(plan)
        return self.PLAN_LIMITS.get(plan_id, self.PLAN_LIMITS["free"])

    def _ensure_user_quota(self, user_id: int) -> SEOQuotaModel:
        """确保用户有配额记录，没有则创建免费版默认记录"""
        with self.db_manager.get_session() as session:
            quota = session.query(SEOQuotaModel).filter(
                SEOQuotaModel.user_id == user_id
            ).first()

            if quota:
                return quota

            defaults = self._default_limits("free")
            quota = SEOQuotaModel(
                user_id=user_id,
                plan="free",
                daily_optimize_limit=defaults["daily_optimize_limit"],
                monthly_optimize_limit=defaults["monthly_optimize_limit"],
                daily_optimize_used=0,
                monthly_optimize_used=0,
                last_daily_reset_at=datetime.now(),
                last_monthly_reset_at=datetime.now(),
                is_active=True,
            )
            session.add(quota)
            session.commit()
            session.refresh(quota)
            return quota

    def _reset_if_needed(self, quota: SEOQuotaModel) -> bool:
        """按天/月自动重置已用次数。返回是否发生了重置。"""
        now = datetime.now()
        changed = False

        if not quota.last_daily_reset_at or quota.last_daily_reset_at.date() != now.date():
            quota.daily_optimize_used = 0
            quota.last_daily_reset_at = now
            changed = True

        month_changed = (
            not quota.last_monthly_reset_at
            or quota.last_monthly_reset_at.year != now.year
            or quota.last_monthly_reset_at.month != now.month
        )
        if month_changed:
            quota.monthly_optimize_used = 0
            quota.last_monthly_reset_at = now
            changed = True

        return changed

    def _remaining(self, used: int, limit: int) -> int:
        return max(limit - used, 0)

    def get_quota_status(self, user_id: int) -> Dict:
        """获取用户当前 SEO 配额状态"""
        self._ensure_user_quota(user_id)

        with self.db_manager.get_session() as session:
            quota = session.query(SEOQuotaModel).filter(
                SEOQuotaModel.user_id == user_id
            ).first()

            if quota is None:
                raise RuntimeError("SEO quota record not found after initialization")

            if self._reset_if_needed(quota):
                session.commit()
                session.refresh(quota)

            daily_remaining = self._remaining(
                quota.daily_optimize_used,
                quota.daily_optimize_limit,
            )
            monthly_remaining = self._remaining(
                quota.monthly_optimize_used,
                quota.monthly_optimize_limit,
            )
            within_limit = quota.is_active and daily_remaining > 0 and monthly_remaining > 0

            return {
                "plan": self._normalize_plan_id(quota.plan),
                "is_active": quota.is_active,
                "within_limit": within_limit,
                "daily": {
                    "used": quota.daily_optimize_used,
                    "limit": quota.daily_optimize_limit,
                    "remaining": daily_remaining,
                },
                "monthly": {
                    "used": quota.monthly_optimize_used,
                    "limit": quota.monthly_optimize_limit,
                    "remaining": monthly_remaining,
                },
                "last_daily_reset_at": quota.last_daily_reset_at.isoformat() if quota.last_daily_reset_at else None,
                "last_monthly_reset_at": quota.last_monthly_reset_at.isoformat() if quota.last_monthly_reset_at else None,
            }

    def check_and_consume_optimize(self, user_id: int) -> Tuple[bool, Dict]:
        """检查并扣减一次 optimize 配额。返回 (是否允许, 最新状态)。"""
        self._ensure_user_quota(user_id)

        with self.db_manager.get_session() as session:
            quota = session.query(SEOQuotaModel).filter(
                SEOQuotaModel.user_id == user_id
            ).first()

            if quota is None:
                raise RuntimeError("SEO quota record not found after initialization")

            if self._reset_if_needed(quota):
                session.commit()
                session.refresh(quota)

            daily_remaining = self._remaining(quota.daily_optimize_used, quota.daily_optimize_limit)
            monthly_remaining = self._remaining(quota.monthly_optimize_used, quota.monthly_optimize_limit)
            allowed = quota.is_active and daily_remaining > 0 and monthly_remaining > 0

            if not allowed:
                return False, {
                    "plan": quota.plan,
                    "is_active": quota.is_active,
                    "within_limit": False,
                    "daily": {
                        "used": quota.daily_optimize_used,
                        "limit": quota.daily_optimize_limit,
                        "remaining": daily_remaining,
                    },
                    "monthly": {
                        "used": quota.monthly_optimize_used,
                        "limit": quota.monthly_optimize_limit,
                        "remaining": monthly_remaining,
                    },
                }

            quota.daily_optimize_used += 1
            quota.monthly_optimize_used += 1
            session.commit()
            session.refresh(quota)

            return True, {
                "plan": quota.plan,
                "is_active": quota.is_active,
                "within_limit": True,
                "daily": {
                    "used": quota.daily_optimize_used,
                    "limit": quota.daily_optimize_limit,
                    "remaining": self._remaining(quota.daily_optimize_used, quota.daily_optimize_limit),
                },
                "monthly": {
                    "used": quota.monthly_optimize_used,
                    "limit": quota.monthly_optimize_limit,
                    "remaining": self._remaining(quota.monthly_optimize_used, quota.monthly_optimize_limit),
                },
            }

    def estimate_rank_check_cost(self, keyword_count: int, devices: int, serp_depth: int) -> int:
        """Estimate quota units for a rank-check request."""
        return max(0, int(keyword_count)) * max(1, int(devices)) * max(1, int(serp_depth) // 100)

    def set_plan(self, user_id: int, plan: str, is_active: bool = True) -> Dict:
        """设置/更新用户套餐（落库前统一归一化为新口径 plan id）"""
        plan_id = self._normalize_plan_id(plan)
        limits = self._default_limits(plan_id)
        self._ensure_user_quota(user_id)

        with self.db_manager.get_session() as session:
            quota = session.query(SEOQuotaModel).filter(
                SEOQuotaModel.user_id == user_id
            ).first()

            if quota is None:
                raise RuntimeError("SEO quota record not found after initialization")

            quota.plan = plan_id
            quota.daily_optimize_limit = limits["daily_optimize_limit"]
            quota.monthly_optimize_limit = limits["monthly_optimize_limit"]
            quota.is_active = is_active
            quota.updated_at = datetime.now()
            session.commit()

        return self.get_quota_status(user_id)

    def list_all_quota_status(self) -> List[Dict]:
        """列出所有用户的 SEO 配额状态（供管理员查看）。

        返回 [{user_id, plan, is_active, within_limit, daily, monthly,
               last_daily_reset_at, last_monthly_reset_at}, ...]。
        会顺带按需重置已过期的日/月计数器。
        """
        with self.db_manager.get_session() as session:
            quotas = session.query(SEOQuotaModel).order_by(
                SEOQuotaModel.user_id
            ).all()

            results: List[Dict] = []
            for quota in quotas:
                if self._reset_if_needed(quota):
                    session.commit()
                    session.refresh(quota)

                daily_remaining = self._remaining(
                    quota.daily_optimize_used, quota.daily_optimize_limit
                )
                monthly_remaining = self._remaining(
                    quota.monthly_optimize_used, quota.monthly_optimize_limit
                )
                within_limit = quota.is_active and daily_remaining > 0 and monthly_remaining > 0

                results.append({
                    "user_id": quota.user_id,
                    "plan": self._normalize_plan_id(quota.plan),
                    "is_active": quota.is_active,
                    "within_limit": within_limit,
                    "daily": {
                        "used": quota.daily_optimize_used,
                        "limit": quota.daily_optimize_limit,
                        "remaining": daily_remaining,
                    },
                    "monthly": {
                        "used": quota.monthly_optimize_used,
                        "limit": quota.monthly_optimize_limit,
                        "remaining": monthly_remaining,
                    },
                    "last_daily_reset_at": quota.last_daily_reset_at.isoformat() if quota.last_daily_reset_at else None,
                    "last_monthly_reset_at": quota.last_monthly_reset_at.isoformat() if quota.last_monthly_reset_at else None,
                })

            return results

_quota_manager: Optional[QuotaManager] = None

# 兼容旧版排名追踪服务的类名导入。
SEOQuotaService = QuotaManager


def get_quota_manager() -> QuotaManager:
    """获取 SEO 配额服务单例"""
    global _quota_manager
    if _quota_manager is None:
        _quota_manager = QuotaManager()
    return _quota_manager
