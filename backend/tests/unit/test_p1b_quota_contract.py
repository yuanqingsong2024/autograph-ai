#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1b T2 —— 频次型错误体（P1b 核心，决策 27 三缺口）

被测契约（P1b-需求文档.md §1.6 + P1b-权威口径速查表.md §3 事项① + §5.3）：
- 缺口1：message 不得含英文 feature 名 → 中文资源名（FEATURE_NAMES_CN 唯一来源）
          ai_generation→'AI 生成'、website_audit→'网站审计'
- 缺口2：data.plan / data.plan_id 非空且真实套餐（pro 不得变 free）
- 缺口3：归属统一（T4 覆盖，见 test_p1b_org_unification.py）
- 契约第 3 档模板：您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。
                  额度将于下月1日重置，或升级套餐立即提升。
- LIMIT_KEY_TO_FEATURE 补 3 映射：ai_generation→max_ai_generation_per_month、
  website_audit→max_website_audit_per_month、keyword→max_keywords
- 限额对齐 pricing.json：free ai_generation=30 / website_audit=1 / keyword=5；
  pro keyword=50；agency keyword=200（⚠️ 不是 keyword_expand 的 -1）
- enterprise 的 -1 → 不限，永不拒绝
- 回归：P1a 8 档错误码契约（PLAN_LIMIT_EXCEEDED 403 / PLAN_QUOTA_EXCEEDED 429 /
  QUOTA_EXCEEDED 429 / PLAN_FREEZED 403 / PLAN_NO_ORG 403 / PLAN_IDENTITY_MISSING 401）

测试卫生：独占 id 段 997_600_xxx 起；teardown 自证清理。
@backend 实现未落地 → xfail(strict=False)，落地后转绿。
"""
import re

import pytest

from backend.core.database_config import db_manager
from backend.services.resource_quota import LIMIT_KEY_TO_FEATURE
from backend.services.resource_quota_service import FEATURE_NAMES_CN, PLAN_NAMES_CN

#: 独占段：997_600_001 起（P1b T2 专用）
_SUBJ_SEQ = __import__("itertools").count(1)
_SUBJ_BASE = 997_600_000


def _next_subject_id():
    return _SUBJ_BASE + next(_SUBJ_SEQ)


@pytest.fixture(autouse=True)
def _cleanup_p1b_t2():
    yield
    db_manager.execute_update(
        "DELETE FROM quota_usage WHERE subject_id >= ? AND subject_id < ?",
        [_SUBJ_BASE + 1, _SUBJ_BASE + 10_000],
    )


# ---------------------------------------------------------------------------
# 缺口 1：message 不含英文 feature 名 + 契约模板
# ---------------------------------------------------------------------------

def test_frequency_exceeded_message_no_english_feature():
    """频次型超限 message 不含任何英文 feature 名（正则断言，防 ai_generation/website_audit）。

    目标：quota_middleware 触发超限时抛的 QuotaExceededError（exceptions.py:162）
    当前 `f"{quota_type}配额已用尽"` 含英文 → 待 @backend 改为中文资源名。
    """
    from backend.core.exceptions import QuotaExceededError

    exc = QuotaExceededError(quota_type="ai_generation", limit=30, current=30)
    assert not re.search(r"[a-z_]{4,}", exc.message), f"message 不得含英文 feature 名：{exc.message}"
    assert "AI 生成" in exc.message, f"message 应含中文资源名：{exc.message}"


def test_plan_quota_exceeded_message_matches_contract_template():
    """PlanQuotaExceededError（P1a 已实现）message 已符合契约第 3 档模板骨架。"""
    from backend.services.resource_quota import PlanQuotaExceededError

    exc = PlanQuotaExceededError(quota_type="website_audit", limit=1, current=1, plan="免费版", plan_id="free")
    m = exc.message
    for frag in ("您的", "本月", "次", "额度已用完", "已用", "额度将于下月1日重置，或升级套餐立即提升。"):
        assert frag in m, f"message 缺契约片段 {frag!r}：{m}"
    assert "网站审计" in m, f"message 应含中文资源名：{m}"
    assert not re.search(r"[a-z_]{4,}", m), f"message 不得含英文 feature 名：{m}"


# ---------------------------------------------------------------------------
# 缺口 2：data.plan / data.plan_id 非空 + 真实套餐
# ---------------------------------------------------------------------------

def test_frequency_exceeded_data_plan_nonempty():
    """频次型超限 data.plan / data.plan_id 非空（前端 planNames.ts 映射需要）。"""
    from backend.core.exceptions import QuotaExceededError

    exc = QuotaExceededError(quota_type="ai_generation", limit=30, current=30)
    details = exc.details
    assert details.get("plan"), f"details.plan 不得为空：{details}"
    assert details.get("plan_id"), f"details.plan_id 不得为空：{details}"
    assert details.get("upgrade_url"), "details.upgrade_url 非空"


@pytest.mark.xfail(
    reason="AC-29 未落地：quota_engine 抛 QuotaExceededError 时 middleware 传 plan=subject.plan（英文 pro），"
    "data.plan 尚未转中文名「专业版」；@backend 已裁定按 AC-29 改（工作区 5 文件 M 未提交）",
    strict=False,
)
def test_frequency_exceeded_data_plan_is_real_tier():
    """造 pro 组织触发超限 → data.plan 是中文套餐名 + data.plan_id 是英文机器码（AC-29）。

    ⚠️ 权威口径（P1b-需求文档.md AC-29 + PM-决策记录.md 缺口2）：
    - data.plan = **中文名**（免费版/专业版/代理版/企业版）—— 前端 planNames.ts 展示用
    - data.plan_id = **英文机器码**（free/pro/agency/enterprise）—— 前端映射键
    两者语义不同，不可互换。同时防 get_user_org_by_db 硬编码 plan='free' 那个坑：
    plan 必须来自 organizations 表的真实套餐（pro → 中文名「专业版」）。
    """
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests
    from backend.services.resource_quota import get_org_plan

    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        org_id = _next_subject_id()
        db_manager.execute_update(
            "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan",
            [org_id, f"p1b-t2-org-{org_id}", "pro"],
        )
        try:
            plan = get_org_plan(db_manager, org_id)
            assert plan == "pro", f"get_org_plan 应返回 pro，实际 {plan}"

            # 频次型消耗 pro 组织额度到超限
            limit = QuotaEngine.PLAN_LIMITS["pro"]["ai_generation"]
            import asyncio
            for _ in range(limit):
                asyncio.run(engine.consume_or_raise(f"org:{org_id}", "pro", "ai_generation", 1))
            from backend.core.exceptions import QuotaExceededError
            with pytest.raises(QuotaExceededError) as ei:
                asyncio.run(engine.consume_or_raise(f"org:{org_id}", "pro", "ai_generation", 1))
            data = ei.value.details
            # AC-29：data.plan = 中文名（专业版）；data.plan_id = 英文机器码（pro）
            assert data.get("plan") == "专业版", (
                f"details.plan 应为中文套餐名「专业版」（AC-29），实际 {data.get('plan')!r}"
            )
            assert data.get("plan_id") == "pro", f"details.plan_id 应为英文机器码 pro，实际 {data.get('plan_id')!r}"
        finally:
            db_manager.execute_update("DELETE FROM organizations WHERE id = ?", [org_id])
            db_manager.execute_update("DELETE FROM quota_usage WHERE subject_id = ?", [org_id])
    finally:
        reset_quota_engine_for_tests()


def test_frequency_exceeded_data_quota_type_machine_code():
    """data.quota_type 为英文 machine code（ai_generation 等，非中文）。"""
    from backend.core.exceptions import QuotaExceededError

    exc = QuotaExceededError(quota_type="ai_generation", limit=30, current=30)
    details = exc.details
    assert details.get("quota_type") == "ai_generation", f"quota_type 应保持英文：{details}"


# ---------------------------------------------------------------------------
# 资源名中文映射唯一来源
# ---------------------------------------------------------------------------

def test_feature_names_cn_mapping():
    """FEATURE_NAMES_CN 映射正确（唯一来源）：ai_generation→AI 生成、website_audit→网站审计。"""
    assert FEATURE_NAMES_CN.get("ai_generation") == "AI 生成"
    assert FEATURE_NAMES_CN.get("website_audit") == "网站审计"


def test_feature_names_cn_has_keyword():
    """FEATURE_NAMES_CN 应含 keyword→关键词（P1b T3 关键词维度需要）。"""
    assert FEATURE_NAMES_CN.get("keyword") == "关键词", (
        f"FEATURE_NAMES_CN 缺 keyword 映射，现有：{sorted(FEATURE_NAMES_CN)}"
    )


# ---------------------------------------------------------------------------
# LIMIT_KEY_TO_FEATURE 补齐 + 限额对齐 pricing.json
# ---------------------------------------------------------------------------

def test_limit_key_to_feature_extended():
    """LIMIT_KEY_TO_FEATURE 补 3 映射：ai_generation/website_audit/keyword。"""
    assert LIMIT_KEY_TO_FEATURE.get("max_ai_generation_per_month") == "ai_generation"
    assert LIMIT_KEY_TO_FEATURE.get("max_website_audit_per_month") == "website_audit"
    assert LIMIT_KEY_TO_FEATURE.get("max_keywords") == "keyword"


def test_pricing_json_frequency_limits():
    """pricing.json 限额对齐（实读）：free ai_generation=30 / website_audit=1 / keyword=5。"""
    import json
    import pathlib
    repo_root = pathlib.Path(__file__).resolve().parents[3]
    with open(repo_root / "pricing.json", encoding="utf-8") as f:
        pricing = json.load(f)
    plans = {p["id"]: p for p in pricing["plans"]}
    assert plans["free"]["limits"]["max_ai_generation_per_month"] == 30
    assert plans["free"]["limits"]["max_website_audit_per_month"] == 1
    assert plans["free"]["limits"]["max_keywords"] == 5
    # pro / agency 关键词限额
    assert plans["pro"]["limits"]["max_keywords"] == 50
    assert plans["agency"]["limits"]["max_keywords"] == 200
    # 所有档都含 max_keywords（额度接线前提）
    for pid in ("free", "pro", "agency", "enterprise"):
        assert "max_keywords" in plans[pid]["limits"], f"{pid} 缺 max_keywords"


def test_enterprise_unlimited_never_rejected():
    """enterprise 的 -1 → 不限，永不拒绝（消耗任意次都成功）。"""
    import asyncio

    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        sid = _next_subject_id()
        for _ in range(5):
            ok, rem, _ = asyncio.run(engine.check_and_decrement(f"org:{sid}", "enterprise", "ai_generation", 1))
            assert ok is True, "enterprise -1 应永不拒绝"
    finally:
        reset_quota_engine_for_tests()


# ---------------------------------------------------------------------------
# 回归：P1a 8 档错误码契约
# ---------------------------------------------------------------------------

def test_p1a_error_codes_regression():
    """P1a 8 档错误码契约仍成立（引用 P1a-实现契约.md）。"""
    from backend.services.resource_quota import (
        PlanIdentityMissingError,
        PlanLimitExceededError,
        PlanNoOrgError,
        PlanQuotaExceededError,
    )
    from backend.core.exceptions import QuotaExceededError

    # PLAN_LIMIT_EXCEEDED 403（资源总量型）
    e = PlanLimitExceededError(quota_type="website", limit=5, current=5, plan="专业版", plan_id="pro")
    assert e.code == "PLAN_LIMIT_EXCEEDED" and e.status_code == 403
    # PLAN_QUOTA_EXCEEDED 429（频次型）
    e = PlanQuotaExceededError(quota_type="publish", limit=10, current=10, plan="专业版", plan_id="pro")
    assert e.code == "PLAN_QUOTA_EXCEEDED" and e.status_code == 429
    # QUOTA_EXCEEDED 429（quota_engine 频次）
    e = QuotaExceededError(quota_type="ai_generation", limit=30, current=30)
    assert e.code == "QUOTA_EXCEEDED" and e.status_code == 429
    # PLAN_NO_ORG 403 / PLAN_IDENTITY_MISSING 401（关键字参数）
    e = PlanNoOrgError(quota_type="publish", action="发布")
    assert e.code == "PLAN_NO_ORG" and e.status_code == 403
    e = PlanIdentityMissingError(message="当前请求缺少用户身份")
    assert e.code == "PLAN_IDENTITY_MISSING" and e.status_code == 401
