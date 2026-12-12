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
from backend.models.db_models import (
    Base,
    OptimizationHistoryModel,
    SEOQuotaModel,
)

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

    #: 「进行中预约」有效期（秒）。
    #: 计数器（seo_quota）只作为执行中的临时占位；超过该时长仍未落到
    #: optimization_history 的计数视为历史脏数据，回落到真实行数（B-S1 自愈）。
    RESERVATION_TTL_SECONDS = 300

    #: 用量唯一数据源标记（今日 / 本月 / 历史三处同源）
    USAGE_SOURCE = "optimization_history"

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

    # ------------------------------------------------------------------
    # B-S1：今日 / 本月 / 历史 三处同源
    # 唯一数据源 = optimization_history（每一次成功的优化恰好落一行）；
    # seo_quota 计数器退化为「执行中预约」的临时占位，且受 TTL 约束。
    # ------------------------------------------------------------------

    @staticmethod
    def _window_bounds(now: Optional[datetime] = None) -> Tuple[datetime, datetime]:
        """返回（今日起点, 本月起点）。"""
        now = now or datetime.now()
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return day_start, day_start.replace(day=1)

    @staticmethod
    def _count_history(session, user_id: int, since: Optional[datetime] = None) -> int:
        """统计某用户的优化历史行数（since=None 表示全量）。"""
        query = session.query(OptimizationHistoryModel).filter(
            OptimizationHistoryModel.user_id == user_id
        )
        if since is not None:
            query = query.filter(OptimizationHistoryModel.created_at >= since)
        return int(query.count())

    def _resolve_usage(self, session, quota: SEOQuotaModel,
                       now: Optional[datetime] = None) -> Dict:
        """解析「今日 / 本月 / 历史」三处用量（单一实现，所有出口共用）。

        用量以 ``optimization_history`` 行数为权威；``seo_quota`` 计数器只在
        预约有效期内作为执行中占位参与计算，过期即视为历史脏计数并被纠正。
        """
        now = now or datetime.now()
        day_start, month_start = self._window_bounds(now)

        count_today = self._count_history(session, quota.user_id, day_start)
        count_month = self._count_history(session, quota.user_id, month_start)
        count_total = self._count_history(session, quota.user_id, None)

        reservation_live = bool(quota.updated_at) and (
            (now - quota.updated_at).total_seconds() <= self.RESERVATION_TTL_SECONDS
        )
        pending_daily = (
            max(0, int(quota.daily_optimize_used) - count_today) if reservation_live else 0
        )
        pending_monthly = (
            max(0, int(quota.monthly_optimize_used) - count_month) if reservation_live else 0
        )

        used_daily = count_today + pending_daily
        used_monthly = count_month + pending_monthly
        daily_remaining = self._remaining(used_daily, quota.daily_optimize_limit)
        monthly_remaining = self._remaining(used_monthly, quota.monthly_optimize_limit)

        return {
            "count_today": count_today,
            "count_month": count_month,
            "count_total": count_total,
            "pending_daily": pending_daily,
            "pending_monthly": pending_monthly,
            "used_daily": used_daily,
            "used_monthly": used_monthly,
            "daily_remaining": daily_remaining,
            "monthly_remaining": monthly_remaining,
            "within_limit": bool(quota.is_active)
            and daily_remaining > 0
            and monthly_remaining > 0,
            "reservation_live": reservation_live,
        }

    def _status_payload(self, quota: SEOQuotaModel, resolved: Dict) -> Dict:
        """把解析结果渲染成对外契约（今日 / 本月 / 历史 在同一响应内）。"""
        return {
            "plan": self._normalize_plan_id(quota.plan),
            "is_active": quota.is_active,
            "within_limit": resolved["within_limit"],
            "source": self.USAGE_SOURCE,
            "daily": {
                "used": resolved["used_daily"],
                "limit": quota.daily_optimize_limit,
                "remaining": resolved["daily_remaining"],
                "pending": resolved["pending_daily"],
            },
            "monthly": {
                "used": resolved["used_monthly"],
                "limit": quota.monthly_optimize_limit,
                "remaining": resolved["monthly_remaining"],
                "pending": resolved["pending_monthly"],
            },
            # 历史次数：与今日 / 本月同一次解析、同一张表
            "history": {
                "today": resolved["count_today"],
                "month": resolved["count_month"],
                "total": resolved["count_total"],
                "consistent": resolved["pending_daily"] == 0
                and resolved["pending_monthly"] == 0,
            },
            "last_daily_reset_at": quota.last_daily_reset_at.isoformat()
            if quota.last_daily_reset_at
            else None,
            "last_monthly_reset_at": quota.last_monthly_reset_at.isoformat()
            if quota.last_monthly_reset_at
            else None,
        }

    def get_quota_status(self, user_id: int) -> Dict:
        """获取用户当前 SEO 配额状态（今日 / 本月 / 历史 同源）"""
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

            resolved = self._resolve_usage(session, quota)
            return self._status_payload(quota, resolved)

    def check_and_consume_optimize(self, user_id: int) -> Tuple[bool, Dict]:
        """检查并扣减一次 optimize 配额。返回 (是否允许, 最新状态)。

        计数器在此只作「执行中预约」：真实消费以 optimization_history 落行为准，
        因此失败路径调用 ``release_optimize`` 后三处数字会同步回落。
        """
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

            resolved = self._resolve_usage(session, quota)
            if not resolved["within_limit"]:
                return False, self._status_payload(quota, resolved)

            quota.daily_optimize_used = resolved["used_daily"] + 1
            quota.monthly_optimize_used = resolved["used_monthly"] + 1
            quota.updated_at = datetime.now()
            session.commit()

        return True, self.get_quota_status(user_id)

    def release_optimize(self, user_id: int) -> Dict:
        """回滚一次 optimize 预约（B-S1：消费必须与实际产出的历史记录同源同步）。

        优化失败（无历史记录落库）时调用，避免出现「本月已用 1 / 历史 0 次」的矛盾。
        """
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

            resolved = self._resolve_usage(session, quota)
            quota.daily_optimize_used = max(0, resolved["used_daily"] - 1)
            quota.monthly_optimize_used = max(0, resolved["used_monthly"] - 1)
            quota.updated_at = datetime.now()
            session.commit()

        return self.get_quota_status(user_id)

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
               history, last_daily_reset_at, last_monthly_reset_at}, ...]。
        与 ``get_quota_status`` 共用同一解析实现（今日 / 本月 / 历史 同源），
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

                resolved = self._resolve_usage(session, quota)
                payload = self._status_payload(quota, resolved)
                payload["user_id"] = quota.user_id
                results.append(payload)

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
