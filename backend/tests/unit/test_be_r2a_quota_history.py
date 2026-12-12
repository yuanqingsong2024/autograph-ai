#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BE-R2a · B-S1 SEO 配额三处同源修复的鉴别力用例

覆盖：
  1. 今日 / 本月 / 历史 三处来自**同一数据源**（optimization_history）
     —— 同一响应里给出，且互相不矛盾
  2. 真实跑一次优化（落一行 history）后，今日 / 本月 / 历史**同步 +1**
  3. 优化失败（无 history 落库）后，三处**同步回落到 0**（不再出现「本月已用 1 / 历史 0 次」）
  4. 历史脏计数自愈：计数器虚高且超过预约 TTL 时，以真实行数为准
  5. /history 的 total 为真实 COUNT(*)，不受分页 limit 截断

鉴别力（变异 → 打红 → 还原 → 转绿）见 workspace/residual-2026-12-10/BE-R2a-report.md。
"""
from datetime import datetime, timedelta

import pytest

from services.seo_quota import QuotaManager, SEOQuotaModel
from backend.models.db_models import OptimizationHistoryModel

import backend.routers.content_optimization as co_router

#: 本文件的测试用户 id 下界（只清自己造的脏数据，不动别人的）
_UID_FLOOR = 9000


def _reset_tables() -> QuotaManager:
    """清空本用例使用的 seo_quota / optimization_history 行（避免跨用例污染）。"""
    manager = QuotaManager()
    with manager.db_manager.get_session() as session:
        session.query(SEOQuotaModel).filter(
            SEOQuotaModel.user_id >= _UID_FLOOR
        ).delete(synchronize_session=False)
        session.query(OptimizationHistoryModel).filter(
            OptimizationHistoryModel.user_id >= _UID_FLOOR
        ).delete(synchronize_session=False)
        session.commit()
    return manager


def _add_history(user_id: int, when: "datetime | None" = None) -> int:
    """真实写入一行优化历史（= 一次成功的消费）。"""
    with QuotaManager().db_manager.get_session() as session:
        row = OptimizationHistoryModel(
            user_id=user_id,
            original_content="原文",
            optimized_content="优化后",
            optimization_type="seo",
            before_score=60,
            after_score=80,
            improvement_score=20,
            model_used="stub",
            tokens_used=10,
            cost=0.0,
            created_at=when or datetime.now(),
        )
        session.add(row)
        session.commit()
        return row.id


def _three_places(status: dict) -> tuple:
    """取出「今日已用 / 本月已用 / 历史今日 / 历史本月」，便于断言互相一致。"""
    return (
        status["daily"]["used"],
        status["monthly"]["used"],
        status["history"]["today"],
        status["history"]["month"],
    )


class TestBS1ThreePlacesSameSource:
    """B-S1-①：三处同源、互相一致"""

    def test_status_exposes_single_source_history_block(self):
        manager = _reset_tables()
        status = manager.get_quota_status(user_id=9001)

        assert status["source"] == "optimization_history"
        assert _three_places(status) == (0, 0, 0, 0)
        assert status["history"]["consistent"] is True

    def test_real_history_row_drives_all_three_places(self):
        """今日 / 本月 / 历史 都由 optimization_history 行数决定（同源）"""
        manager = _reset_tables()
        _add_history(9002)
        status = manager.get_quota_status(user_id=9002)

        assert status["daily"]["used"] == 1
        assert status["monthly"]["used"] == 1
        assert status["history"]["today"] == 1
        assert status["history"]["month"] == 1
        assert status["history"]["total"] == 1
        assert status["history"]["consistent"] is True

    def test_old_row_counts_in_total_but_not_today(self):
        """跨窗口：更早的历史只计入 total，不进今日/本月"""
        manager = _reset_tables()
        old = datetime.now().replace(day=1) - timedelta(days=40)
        _add_history(9003, when=old)
        status = manager.get_quota_status(user_id=9003)

        assert status["history"]["total"] == 1
        assert status["history"]["today"] == 0
        assert status["history"]["month"] == 0
        assert _three_places(status) == (0, 0, 0, 0)


class TestBS1ConsumeSyncs:
    """B-S1-②：消耗一次后三处同步变化；失败后同步回落"""

    def test_consume_reservation_blocks_and_is_visible(self):
        manager = _reset_tables()
        allowed, status = manager.check_and_consume_optimize(user_id=9004)
        assert allowed is True
        # 预约中：今日/本月已用 1，历史仍 0（尚未落行），pending 可见
        assert status["daily"]["used"] == 1
        assert status["monthly"]["used"] == 1
        assert status["daily"]["pending"] == 1
        assert status["history"]["today"] == 0
        assert status["history"]["consistent"] is False

        allowed, status = manager.check_and_consume_optimize(user_id=9004)
        assert allowed is False, "预约中仍应挡住第二次（free 档 1/天）"

    def test_release_returns_all_three_to_zero(self):
        """优化失败回滚：三处同步回落 —— 消除「本月 1 / 历史 0」"""
        manager = _reset_tables()
        manager.check_and_consume_optimize(user_id=9005)
        assert manager.get_quota_status(9005)["monthly"]["used"] == 1

        status = manager.release_optimize(user_id=9005)

        assert _three_places(status) == (0, 0, 0, 0)
        assert status["daily"]["pending"] == 0
        assert status["history"]["consistent"] is True
        assert status["within_limit"] is True

    def test_release_never_goes_negative(self):
        manager = _reset_tables()
        status = manager.release_optimize(user_id=9006)
        assert status["daily"]["used"] == 0
        assert status["monthly"]["used"] == 0

    def test_stale_counter_self_heals_to_real_rows(self):
        """历史脏计数（计数器 1 / 历史 0 且早已过期）必须自愈为 0"""
        manager = _reset_tables()
        manager._ensure_user_quota(9007)
        stale = datetime.now() - timedelta(hours=2)
        with manager.db_manager.get_session() as session:
            quota = session.query(SEOQuotaModel).filter(
                SEOQuotaModel.user_id == 9007
            ).first()
            quota.daily_optimize_used = 1
            quota.monthly_optimize_used = 1
            quota.updated_at = stale
            session.commit()

        status = manager.get_quota_status(user_id=9007)

        assert status["monthly"]["used"] == 0, "过期脏计数未被纠正"
        assert status["daily"]["used"] == 0
        assert status["history"]["today"] == 0
        assert status["within_limit"] is True


class _FakeOptimizer:
    """只替换 AI 执行结果；配额与路由逻辑保持真实。"""

    def __init__(self, *, success: bool, history_id=1, total=0):
        self._success = success
        self._history_id = history_id
        self._total = total

    async def optimize_content(self, **kwargs):
        if self._success:
            return {"success": True, "history_id": self._history_id,
                    "optimized_content": "优化后内容", "tokens_used": 10,
                    "model_used": "stub", "cost": 0.0}
        return {"success": False, "error": "模型未配置", "history_id": None}

    async def count_history(self, user_id):
        return self._total

    async def get_history(self, user_id, limit=20, offset=0):
        return [{"id": 1}]


class TestBS1RouteContract:
    """/quota 与 /history 的对外契约"""

    @pytest.mark.asyncio
    async def test_failed_optimize_leaves_all_three_zero(self, monkeypatch):
        manager = _reset_tables()
        monkeypatch.setattr(co_router, "get_content_optimizer",
                            lambda: _FakeOptimizer(success=False))

        response = await co_router.optimize_content(
            co_router.OptimizeContentRequest(content="待优化内容", optimization_type="seo"),
            current_user={"id": 9010},
        )

        status = manager.get_quota_status(user_id=9010)
        assert _three_places(status) == (0, 0, 0, 0)
        assert status["history"]["consistent"] is True
        assert response.data["quota"]["daily"]["used"] == 0

    @pytest.mark.asyncio
    async def test_successful_optimize_moves_all_three_together(self, monkeypatch):
        """成功路径：历史真实落一行 ⇒ 今日 / 本月 / 历史 同步为 1"""
        manager = _reset_tables()

        class _WritingOptimizer(_FakeOptimizer):
            async def optimize_content(self, **kwargs):
                _add_history(9011)  # 真实落库（真实消费）
                return {"success": True, "history_id": 1, "optimized_content": "优化后",
                        "tokens_used": 10, "model_used": "stub", "cost": 0.0}

        monkeypatch.setattr(co_router, "get_content_optimizer",
                            lambda: _WritingOptimizer(success=True))

        class _FakeTracker:
            async def record_usage(self, **kwargs):
                return None

        monkeypatch.setattr(co_router, "get_usage_tracker", lambda: _FakeTracker())

        await co_router.optimize_content(
            co_router.OptimizeContentRequest(content="待优化内容", optimization_type="seo"),
            current_user={"id": 9011},
        )

        status = manager.get_quota_status(user_id=9011)
        assert _three_places(status) == (1, 1, 1, 1)
        assert status["daily"]["pending"] == 0
        assert status["history"]["consistent"] is True
        assert status["history"]["total"] == 1

    @pytest.mark.asyncio
    async def test_quota_endpoint_carries_history_block(self, monkeypatch):
        """GET /quota 一个响应给出今日 / 本月 / 历史，且互相一致"""
        _reset_tables()
        _add_history(9012)

        class _FakeUsageTracker:
            async def check_quota(self, user_id):
                return {"used": 0, "limit": 0}

        monkeypatch.setattr(co_router, "get_usage_tracker", lambda: _FakeUsageTracker())

        response = await co_router.get_quota(current_user={"id": 9012})
        seo_quota = response.data["seo_quota"]

        assert seo_quota["source"] == "optimization_history"
        assert seo_quota["daily"]["used"] == 1
        assert seo_quota["monthly"]["used"] == 1
        assert seo_quota["history"]["today"] == 1
        assert seo_quota["history"]["month"] == 1
        assert seo_quota["history"]["total"] == 1
        assert seo_quota["history"]["consistent"] is True

    @pytest.mark.asyncio
    async def test_history_total_is_real_count_not_truncated(self, monkeypatch):
        _reset_tables()
        monkeypatch.setattr(co_router, "get_content_optimizer",
                            lambda: _FakeOptimizer(success=True, total=7))

        response = await co_router.get_optimization_history(
            limit=1, offset=0, current_user={"id": 9013}
        )

        assert len(response.data["histories"]) == 1
        assert response.data["total"] == 7, "total 仍被 limit 截断"


class TestBS1RealOptimizeEndToEnd:
    """真实链路（stub AI）：消费一次 ⇒ 三处同时变化"""

    @pytest.mark.asyncio
    async def test_real_optimize_writes_history_and_syncs_three_places(self):
        from backend.services.content_optimizer import ContentOptimizer
        from autograph_content_sdk import ContentOptimizer as SDKContentOptimizer

        manager = _reset_tables()

        class _StubAdapter:
            async def generate_text(self, **kwargs):
                return {"content": "优化后的内容，围绕搜索意图组织结构与关键词。",
                        "tokens_used": 42, "model": "stub-model", "cost": 0.001}

        optimizer = ContentOptimizer.__new__(ContentOptimizer)
        optimizer._adapter = _StubAdapter()
        optimizer._sdk = SDKContentOptimizer(ai_adapter=_StubAdapter())
        optimizer.db_manager = manager.db_manager

        before = manager.get_quota_status(user_id=9020)
        assert _three_places(before) == (0, 0, 0, 0)

        allowed, _ = manager.check_and_consume_optimize(user_id=9020)
        assert allowed is True

        result = await optimizer.optimize_content(
            content="内容优化是提升搜索表现的核心工作。", user_id=9020, save_history=True
        )
        assert result["success"] is True
        assert result["history_id"]

        after = manager.get_quota_status(user_id=9020)
        assert _three_places(after) == (1, 1, 1, 1)
        assert after["history"]["consistent"] is True
