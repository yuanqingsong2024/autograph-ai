#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a 未知 plan 处理测试（PM 决策 8b，陷阱③）

背景缺陷：org_context._normalize_plan 注释写「未知一律按 free」，实现是
`dict(legacy_pairs).get(key, key)` —— 未知原样透传 → QuotaEngine._get_quota_limit
→ PLAN_LIMITS.get(未知,{}) → {} → .get(feature, 0) → 0 = 全部禁用（付费用户脏数据直接失去配额）。

PM 决策 8b：P1 修实现（未知 → 按 free 处理）+ 告警日志。
验收：未知 plan 的组织拿到 **free 额度**（1 网站/30 生成/5 关键词），且**产生告警日志**——不是「额度 0」。

TDD 说明：当前实现（未知透传→禁用）下相关断言为**预期红灯**，等 @backend 修改后转绿。
"""
import logging
import pytest


def test_normalize_plan_unknown_returns_free():
    """决策 8b：未知 plan → 按 free 处理"""
    from backend.services.org_context import _normalize_plan

    result = _normalize_plan("totally_unknown_plan")
    assert result == "free", (
        f"未知 plan 应按 free 处理（决策 8b），实际 {result!r}"
    )


def test_normalize_plan_unknown_logs_warning():
    """决策 8b：未知 plan → 产生告警日志（不能静默）"""
    from backend.services.org_context import _normalize_plan

    records = []
    handler = logging.Handler()
    handler.emit = lambda r: records.append(r)
    logger = logging.getLogger("backend.services.org_context")
    logger.addHandler(handler)
    try:
        _normalize_plan("totally_unknown_plan")
    finally:
        logger.removeHandler(handler)
    assert any(r.levelno >= logging.WARNING for r in records), (
        "未知 plan 应产生 WARNING 级告警日志"
    )


def test_normalize_plan_legacy_mapping_kept():
    """PM 决策 4：旧 id 兼容映射必须保留（personal→pro / team→agency）"""
    from backend.services.org_context import _normalize_plan

    assert _normalize_plan("personal") == "pro"
    assert _normalize_plan("team") == "agency"


@pytest.mark.parametrize("valid_plan", ["free", "pro", "agency", "enterprise"])
def test_normalize_plan_valid_plans_unchanged(valid_plan):
    """新四档原样保留"""
    from backend.services.org_context import _normalize_plan

    assert _normalize_plan(valid_plan) == valid_plan


@pytest.mark.asyncio
async def test_unknown_plan_gets_free_quota_not_zero():
    """决策 8b 核心验收：未知 plan 的组织拿 free 额度（非 0 禁用）"""
    from backend.services.quota_engine import QuotaEngine
    from backend.services.org_context import _normalize_plan

    engine = QuotaEngine(redis_enabled=False, environment="development")
    plan = _normalize_plan("dirty_value_from_legacy")
    # free 档 ai_generation 应为正数（pricing.json 派生 30），不是 0
    limit = QuotaEngine.PLAN_LIMITS.get(plan, {}).get("ai_generation", 0)
    assert limit > 0, (
        f"未知 plan 归一化为 {plan!r} 后 ai_generation 限额应为正数（30），实际 {limit}"
    )
    ok, rem, info = await engine.check_and_decrement("org:1", plan, "ai_generation", 1)
    assert ok is True, "free 档首次生成应允许"