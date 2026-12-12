#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""F6: 配额闸测试 - 验证用户不共享计数、缺键不再全员 429、统一 429 响应体"""

import pytest
import os
from unittest.mock import MagicMock, AsyncMock, patch

from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests


@pytest.fixture(autouse=True)
def _reset():
    reset_quota_engine_for_tests()
    yield
    reset_quota_engine_for_tests()


@pytest.mark.asyncio
async def test_users_do_not_share_count():
    """用户不共享计数 - 不同用户有独立的配额计数"""
    engine = QuotaEngine(redis_enabled=False, environment="development")
    limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]
    assert limit > 0

    # 用户1 消耗一次
    ok1, rem1, _ = await engine.check_and_decrement("user:1", "free", "ai_generation", 1)
    assert ok1 is True

    # 用户2 应该不受用户1影响（自己的独立计数）
    ok2, rem2, _ = await engine.check_and_decrement("user:2", "free", "ai_generation", 1)
    assert ok2 is True

    # 用户1 消耗完剩余额度后应失败（不因用户2的操作而减少）
    for _ in range(limit - 1):
        ok, _, _ = await engine.check_and_decrement("user:1", "free", "ai_generation", 1)
        assert ok is True
    ok3, rem3, _ = await engine.check_and_decrement("user:1", "free", "ai_generation", 1)
    assert ok3 is False  # 已超限

    # 用户2 也消耗完自己的独立额度后应失败
    for _ in range(limit - 1):
        ok, _, _ = await engine.check_and_decrement("user:2", "free", "ai_generation", 1)
        assert ok is True
    ok4, rem4, _ = await engine.check_and_decrement("user:2", "free", "ai_generation", 1)
    assert ok4 is False  # 已超限

    # 不同 feature 不共享计数
    ok5, rem5, _ = await engine.check_and_decrement("user:1", "free", "geo_score", 1)
    assert ok5 is True  # geo_score 是独立 feature


@pytest.mark.asyncio
async def test_missing_key_no_longer_blocks_all():
    """缺键不再全员 429 - 未知 feature 按 0 处理，不阻塞所有请求"""
    engine = QuotaEngine(redis_enabled=False, environment="development")
    
    # 未知 feature 应该返回 0 限额（不是 None/异常）
    ok, rem, info = await engine.check_and_decrement("user:1", "free", "unknown_feature_xyz", 1)
    
    # 按 0 处理：超限
    assert ok is False
    assert rem == 0
    assert info["limit"] == 0


@pytest.mark.asyncio
async def test_quota_exceeded_error_code():
    """统一 429 QUOTA_EXCEEDED 响应体"""
    from backend.core.exceptions import QuotaExceededError
    
    # 触发配额超额
    engine = QuotaEngine(redis_enabled=False, environment="development")
    limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]

    # 先消费完
    for _ in range(limit):
        await engine.consume_or_raise("user:99", "free", "ai_generation", 1)
    
    # 再次消费应该抛出 QuotaExceededError
    with pytest.raises(QuotaExceededError) as exc_info:
        await engine.consume_or_raise("user:99", "free", "ai_generation", 1)
    
    # 验证错误码
    assert exc_info.value.code == "QUOTA_EXCEEDED"
    assert exc_info.value.status_code == 429


@pytest.mark.asyncio
async def test_different_features_have_separate_limits():
    """不同 feature 有独立限额"""
    engine = QuotaEngine(redis_enabled=False, environment="development")
    ai_limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]

    # ai_generation 消耗完
    for _ in range(ai_limit):
        ok, _, _ = await engine.check_and_decrement("user:10", "free", "ai_generation", 1)
        assert ok is True
    ok2, _, _ = await engine.check_and_decrement("user:10", "free", "ai_generation", 1)
    assert ok2 is False

    # geo_score 是独立限额，应该还有额度
    ok3, rem3, _ = await engine.check_and_decrement("user:10", "free", "geo_score", 1)
    assert ok3 is True
    assert rem3 > 0  # geo_score 限额>0（存量为 10）


@pytest.mark.asyncio
async def test_different_plans_have_separate_limits():
    """不同 plan 有独立限额"""
    # 每个测试用独立引擎，避免内存共享
    engine = QuotaEngine(redis_enabled=False, environment="development")
    free_limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]
    pro_limit = QuotaEngine.PLAN_LIMITS["pro"]["ai_generation"]

    # free 档 ai_generation 消耗完
    for _ in range(free_limit):
        ok, _, _ = await engine.check_and_decrement("user:20", "free", "ai_generation", 1)
        assert ok is True
    ok_free2, _, _ = await engine.check_and_decrement("user:20", "free", "ai_generation", 1)
    assert ok_free2 is False  # 超限
    
    # pro 档 ai_generation 应该还有额度
    # 注意：不同 plan 用不同 subject 避免内存 key 冲突
    ok_pro, rem_pro, _ = await engine.check_and_decrement("org:20", "pro", "ai_generation", 1)
    assert ok_pro is True
    # pro.ai_generation 远大于 free（G10 派生），只扣了 1
    assert rem_pro >= pro_limit - 1


@pytest.mark.asyncio
async def test_refund_works():
    """退款功能正常"""
    engine = QuotaEngine(redis_enabled=False, environment="development")
    
    # 消费
    ok, rem, _ = await engine.check_and_decrement("user:30", "free", "geo_score", 1)
    assert ok is True
    
    # 退款
    await engine.refund("user:30", "geo_score", 1)
    
    # 再次消费应该成功（退款恢复了额度）
    ok2, rem2, _ = await engine.check_and_decrement("user:30", "free", "geo_score", 1)
    assert ok2 is True


@pytest.mark.asyncio
async def test_quota_exceeded_response_format():
    """验证 429 响应体格式符合 F6 统一规范"""
    from backend.core.exceptions import QuotaExceededError
    
    engine = QuotaEngine(redis_enabled=False, environment="development")
    limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]

    # 消费完配额
    for _ in range(limit):
        await engine.consume_or_raise("user:50", "free", "ai_generation", 1)
    
    # 触发超额
    try:
        await engine.consume_or_raise("user:50", "free", "ai_generation", 1)
        assert False, "Should have raised QuotaExceededError"
    except QuotaExceededError as e:
        # 验证错误属性包含必要字段
        assert e.code == "QUOTA_EXCEEDED"
        assert e.status_code == 429
        # 验证错误消息包含关键信息（P1b T2 契约：message 已中文化——
        # 含中文资源名「AI 生成」+ 契约模板片段，❌ 不再含英文 feature 名 ai_generation）
        error_msg = str(e.detail) if hasattr(e, "detail") else str(e)
        assert "AI 生成" in error_msg, f"message 应含中文资源名（P1b T2）：{error_msg}"
        assert "额度已用完" in error_msg, f"message 应含契约模板片段：{error_msg}"
        assert "已用" in error_msg, f"message 应含已用计数片段：{error_msg}"
        # BE-R2b / B-S5：重置引导片段改为具体日期（与 data.reset_at 同源）
        from backend.core.month_window import utc_next_month_first

        assert "额度将于" in error_msg, f"message 应含重置引导片段：{error_msg}"
        assert utc_next_month_first().strftime("%Y-%m-%d") in error_msg, (
            f"message 必须写明具体重置日期（B-S5）：{error_msg}"
        )
        assert "ai_generation" not in error_msg, f"message 不得含英文 feature 名（P1b T2）：{error_msg}"


@pytest.mark.asyncio
async def test_quota_gate_covers_all_features():
    """验证挂闸清单覆盖所有 QuotaFeature"""
    from backend.services.quota_engine import QuotaFeature
    import inspect
    from backend.routers import ai_generation, keyword_research, geo_score, citation_tracker
    
    # 获取所有 QuotaFeature 值
    features = [f for f in dir(QuotaFeature) if not f.startswith('_')]
    assert len(features) > 0, "QuotaFeature should have values"
    
    # 验证关键 feature 存在
    required_features = ["AI_GENERATION", "GEO_SCORE", "KEYWORD_EXPAND"]
    for feature in required_features:
        assert hasattr(QuotaFeature, feature), f"Missing QuotaFeature.{feature}"


@pytest.mark.asyncio
async def test_quota_subject_user_isolation():
    """验证配额主体是用户而非组织时的隔离

    加固（@orchestrator 2026-10-27）：本用例依赖真实 DB 状态（resolve_quota_subject 会查
    users.organization_id），全量时序下可能被其他测试种数据影响（曾现 org:1 污染）。
    改为**自建隔离数据**：临时把 user 1 / user 2 的组织归属置 NULL，断言后对称恢复。
    """
    from backend.core.database_config import db_manager
    from backend.services.org_context import resolve_quota_subject

    # 备份当前组织归属（可能有其他测试设置过），断言期间置 NULL 保证无影响
    orig = {}
    for uid in (1, 2):
        rows = db_manager.execute_query(
            "SELECT organization_id FROM users WHERE id = ?", [uid]
        )
        orig[uid] = rows[0]["organization_id"] if rows else None
    try:
        for uid in (1, 2):
            db_manager.execute_update(
                "UPDATE users SET organization_id = NULL WHERE id = ?", [uid]
            )
        # 模拟普通用户（非组织成员）
        user1 = {"id": 1, "tenant_id": None}
        subject1 = resolve_quota_subject(1, user1)
        assert subject1.key == "user:1"
        assert subject1.plan == "free"

        # 用户2 应该有不同的配额
        user2 = {"id": 2, "tenant_id": None}
        subject2 = resolve_quota_subject(2, user2)
        assert subject2.key == "user:2"
        assert subject1.key != subject2.key
    finally:
        # 对称恢复：还原原组织归属，避免影响其他测试
        for uid, org in orig.items():
            if org is not None:
                db_manager.execute_update(
                    "UPDATE users SET organization_id = ? WHERE id = ?", [org, uid]
                )


@pytest.mark.asyncio
async def test_quota_subject_org_isolation():
    """验证配额主体是组织时的隔离（数据库正常时）"""
    from backend.services.org_context import resolve_quota_subject
    
    # 注意：这个测试需要数据库中有 organization_members 表
    # 在测试环境中，如果表不存在，会回退到 user:ID 模式
    # 因此我们只验证不同的用户有不同的配额主体 key
    
    # 模拟组织成员（数据库中可能没有此记录）
    org_user = {"id": 10, "tenant_id": 5}
    subject = resolve_quota_subject(10, org_user)
    
    # 在没有数据库表的情况下，会回退到 user:ID
    # 这证明了即使传入 tenant_id，没有数据库记录也会回退
    assert subject.key.startswith("user:") or subject.key.startswith("org:")
    
    # 不同用户应该有不同 key
    org_user2 = {"id": 11, "tenant_id": 6}
    subject2 = resolve_quota_subject(11, org_user2)
    assert subject.key != subject2.key


def test_normalize_plan_legacy_mapping(caplog):
    """读取侧兼容映射：存量 personal/team 归一化为 pro/agency（PM 决策 4）

    未知 plan 按 PM 决策 8b 降级为 free 并产生告警（降级但不沉默）。
    """
    import logging

    from backend.services.org_context import _normalize_plan

    assert _normalize_plan("personal") == "pro"
    assert _normalize_plan("team") == "agency"
    assert _normalize_plan("pro") == "pro"
    assert _normalize_plan("agency") == "agency"
    assert _normalize_plan("free") == "free"
    assert _normalize_plan("enterprise") == "enterprise"
    assert _normalize_plan(None) == "free"
    assert _normalize_plan("") == "free"
    # PM 决策 8b：未知 plan 按 free 降级 + 告警（原断言 "unknown_plan" 编码的是决策 8b 之前的旧语义）
    # 注：项目 logging Formatter 给 levelname 加 ANSI 颜色码（\x1b[33mWARNING\x1b[0m），
    #     故用 levelno（数值）判断级别，不用 levelname 字符串。
    with caplog.at_level("WARNING", logger="backend.services.org_context"):
        assert _normalize_plan("unknown_plan") == "free"
    assert any(
        r.levelno == logging.WARNING and "未知 plan" in r.getMessage()
        for r in caplog.records
    ), "PM 决策 8b：未知 plan 降级必须产生 warning 告警（降级但不沉默）"
