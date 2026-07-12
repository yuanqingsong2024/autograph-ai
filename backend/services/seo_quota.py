"""
SEO 配额服务

为 SEO SaaS MVP 提供按次配额（而非 token/cost 配额）。
采用与 content_optimizer / usage_tracker 一致的服务自建表模式：
- 本地 declarative Base
- __init__ 中 _ensure_table_exists()
- 全局单例 get_quota_manager()
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional, Tuple

from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.ext.declarative import declarative_base

from core.database_config import db_manager

import logging

logger = logging.getLogger(__name__)

Base = declarative_base()


class SEOQuotaModel(Base):
    """SEO 按次配额模型"""
    __tablename__ = "seo_quota"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, unique=True, index=True)
    plan = Column(String(32), nullable=False, default="free")
    daily_optimize_limit = Column(Integer, nullable=False, default=1)
    daily_optimize_used = Column(Integer, nullable=False, default=0)
    monthly_optimize_limit = Column(Integer, nullable=False, default=1)
    monthly_optimize_used = Column(Integer, nullable=False, default=0)
    last_daily_reset_at = Column(DateTime, default=datetime.now)
    last_monthly_reset_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class QuotaManager:
    """SEO 配额管理器（按次）"""

    PLAN_LIMITS = {
        "free": {
            "daily_optimize_limit": 1,
            "monthly_optimize_limit": 1,
        },
        "personal": {
            "daily_optimize_limit": 10,
            "monthly_optimize_limit": 30,
        },
        "team": {
            "daily_optimize_limit": 100,
            "monthly_optimize_limit": 300,
        },
    }

    def __init__(self):
        self.db_manager = db_manager
        self._ensure_table_exists()

    def _ensure_table_exists(self) -> None:
        """确保配额表存在"""
        try:
            Base.metadata.create_all(self.db_manager.engine)
        except Exception as e:
            logger.error(f"创建 SEO 配额表失败: {str(e)}")

    def _default_limits(self, plan: str) -> Dict[str, int]:
        return self.PLAN_LIMITS.get(plan, self.PLAN_LIMITS["free"])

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
                "plan": quota.plan,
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

    def set_plan(self, user_id: int, plan: str, is_active: bool = True) -> Dict:
        """设置/更新用户套餐"""
        limits = self._default_limits(plan)
        self._ensure_user_quota(user_id)

        with self.db_manager.get_session() as session:
            quota = session.query(SEOQuotaModel).filter(
                SEOQuotaModel.user_id == user_id
            ).first()

            if quota is None:
                raise RuntimeError("SEO quota record not found after initialization")

            quota.plan = plan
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
                    "plan": quota.plan,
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


def get_quota_manager() -> QuotaManager:
    """获取 SEO 配额服务单例"""
    global _quota_manager
    if _quota_manager is None:
        _quota_manager = QuotaManager()
    return _quota_manager
