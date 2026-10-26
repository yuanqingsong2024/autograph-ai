#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""AG-GAP-010: 配额引擎 Redis/内存回退与超额错误码"""

import pytest

from backend.core.exceptions import QuotaExceededError
from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests


@pytest.fixture(autouse=True)
def _reset():
    reset_quota_engine_for_tests()
    yield
    reset_quota_engine_for_tests()


@pytest.mark.asyncio
async def test_free_tier_over_quota_rejected_memory():
    engine = QuotaEngine(redis_enabled=False, environment="development")
    # free.ai_generation 限额来自 pricing.json 派生（G10：当前 30）
    limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]
    assert limit > 0, "free.ai_generation 应为有限正数（定稿 30）"

    # 消耗完限额
    for _ in range(limit):
        ok, rem, info = await engine.check_and_decrement(1, "free", "ai_generation", 1)
        assert ok is True
        assert info["backend"] == "memory"

    # 超限额扣减应被拒绝
    ok2, rem2, info2 = await engine.check_and_decrement(1, "free", "ai_generation", 1)
    assert ok2 is False
    assert info2["remaining"] == 0


@pytest.mark.asyncio
async def test_consume_or_raise_quota_exceeded_code():
    engine = QuotaEngine(redis_enabled=False, environment="development")
    limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]
    for _ in range(limit):
        await engine.consume_or_raise(9, "free", "ai_generation", 1)
    with pytest.raises(QuotaExceededError) as ei:
        await engine.consume_or_raise(9, "free", "ai_generation", 1)
    assert ei.value.code == "QUOTA_EXCEEDED"
    assert ei.value.status_code == 429


@pytest.mark.asyncio
async def test_keyword_analysis_free_limit_five():
    """测试 keyword_expand（在 free 档限制为 5）"""
    engine = QuotaEngine(redis_enabled=False, environment="development")
    # G0-3: keyword_analysis 已合并到 keyword_expand，统一使用 keyword_expand key
    for _ in range(5):
        ok, _, _ = await engine.check_and_decrement("user:2", "free", "keyword_expand", 1)
        assert ok is True
    ok, rem, info = await engine.check_and_decrement("user:2", "free", "keyword_expand", 1)
    assert ok is False
    assert rem == 0
