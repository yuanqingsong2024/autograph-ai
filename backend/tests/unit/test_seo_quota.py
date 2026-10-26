#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SEO 配额服务测试
"""
from datetime import datetime, timedelta

from services.seo_quota import QuotaManager, SEOQuotaModel


class TestSEOQuotaService:
    """SEO 按次配额服务测试"""

    def _new_manager(self):
        manager = QuotaManager()
        with manager.db_manager.get_session() as session:
            session.query(SEOQuotaModel).delete()
            session.commit()
        return manager

    def test_default_user_quota_is_free_plan(self):
        manager = self._new_manager()

        status = manager.get_quota_status(user_id=1001)

        assert status["plan"] == "free"
        assert status["daily"]["limit"] == 1
        assert status["daily"]["used"] == 0
        assert status["daily"]["remaining"] == 1
        assert status["monthly"]["limit"] == 1

    def test_check_and_consume_optimize_success_then_exhausted(self):
        manager = self._new_manager()

        allowed, status = manager.check_and_consume_optimize(user_id=1002)
        assert allowed is True
        assert status["daily"]["used"] == 1
        assert status["daily"]["remaining"] == 0

        allowed, status = manager.check_and_consume_optimize(user_id=1002)
        assert allowed is False
        assert status["within_limit"] is False
        assert status["daily"]["remaining"] == 0

    def test_set_plan_updates_limits(self):
        manager = self._new_manager()

        status = manager.set_plan(user_id=1003, plan="pro")

        assert status["plan"] == "pro"
        assert status["daily"]["limit"] == 10
        assert status["monthly"]["limit"] == 30

    def test_set_plan_normalizes_legacy_id(self):
        """历史 plan id 写入时归一化为新口径"""
        manager = self._new_manager()
        old_id = "personal"

        status = manager.set_plan(user_id=1005, plan=old_id)

        assert status["plan"] == "pro"
        assert status["daily"]["limit"] == 10
        assert status["monthly"]["limit"] == 30

    def test_daily_and_monthly_reset_logic(self):
        manager = self._new_manager()
        manager.set_plan(user_id=1004, plan="pro")
        manager.check_and_consume_optimize(user_id=1004)

        with manager.db_manager.get_session() as session:
            quota = session.query(SEOQuotaModel).filter(
                SEOQuotaModel.user_id == 1004
            ).first()
            quota.daily_optimize_used = 5
            quota.monthly_optimize_used = 9
            quota.last_daily_reset_at = datetime.now() - timedelta(days=1)
            quota.last_monthly_reset_at = datetime.now().replace(day=1) - timedelta(days=1)
            session.commit()

        status = manager.get_quota_status(user_id=1004)

        assert status["daily"]["used"] == 0
        assert status["monthly"]["used"] == 0
        assert status["daily"]["remaining"] == status["daily"]["limit"]
