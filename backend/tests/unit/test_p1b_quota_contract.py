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
    """PlanQuotaExceededError（P1a 已实现）message 已符合契约第 3 档模板骨架。

    BE-R2b / B-S5：重置引导片段由写死的「下月1日」改为**具体日期**
    （与 data.reset_at 同源，都是 UTC 下月 1 日），因此这里断言「含 YYYY-MM-DD +
    与 utc_next_month_first() 一致」，而不是匹配一句不可能永远正确的自然语言。
    """
    from backend.core.month_window import utc_next_month_first
    from backend.services.resource_quota import PlanQuotaExceededError

    exc = PlanQuotaExceededError(quota_type="website_audit", limit=1, current=1, plan="免费版", plan_id="free")
    m = exc.message
    for frag in ("您的", "本月", "次", "额度已用完", "已用", "额度将于", "重置，或升级套餐立即提升。"):
        assert frag in m, f"message 缺契约片段 {frag!r}：{m}"
    assert utc_next_month_first().strftime("%Y-%m-%d") in m, (
        f"message 必须写明具体重置日期（B-S5）：{m}"
    )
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


def test_frequency_exceeded_data_plan_is_real_tier():
    """造 pro 组织触发超限 → 异常对象 details.plan = 机器码 'pro'（非硬编码 free）。

    ⚠️ 两层语义（@orchestrator 裁定统一口径，撤回此前"应改中文名"要求）：
    - **异常对象** `details.plan` = 英文机器码（pro）—— exceptions.py 产出，本用例断言此层
    - **响应体** `data.plan` = 中文名（专业版）—— main.py handler 转换（已存在，独立一层）
    两者各管一段：details.plan 保持机器码（否则打红这条）；响应体 data.plan 由 handler 转中文。
    同时防 get_user_org_by_db 硬编码 plan='free' 那个坑：plan 必须来自 organizations 表
    的真实套餐（pro → 机器码 'pro'）。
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
            # 异常层：details.plan = 机器码 pro（exceptions.py）；响应体中文名由 handler 转换
            assert data.get("plan") == "pro", (
                f"details.plan 应为机器码 pro（异常层，非硬编码 free），实际 {data.get('plan')!r}"
            )
            assert data.get("plan_id") == "pro", f"details.plan_id 应为机器码 pro，实际 {data.get('plan_id')!r}"
        finally:
            db_manager.execute_update("DELETE FROM organizations WHERE id = ?", [org_id])
            db_manager.execute_update("DELETE FROM quota_usage WHERE subject_id = ?", [org_id])
    finally:
        reset_quota_engine_for_tests()


@pytest.mark.asyncio
async def test_ac29_handler_layer_plan_chinese_name():
    """AC-29 响应体层：quota_exceeded_handler 输出 data.plan = 中文名 / data.plan_id = 机器码。

    ⚠️ 两层语义（§24 订正版）：
    - 异常对象 `exc.details.plan` = 机器码（pro）—— exceptions.py 产出
    - 响应体 `data.plan` = 中文名（专业版）—— main.py handler 用 PLAN_NAMES_CN 转换
    本用例测 **handler 层**（端到端：构造异常 → handler → JSONResponse），
    并同时断言异常层保持机器码，两层各管一段。
    """
    import json

    import backend.main as m
    from backend.core.exceptions import QuotaExceededError

    exc = QuotaExceededError(
        quota_type="ai_generation", limit=1000, current=1001, plan="pro", plan_id="pro"
    )
    resp = await m.quota_exceeded_handler(None, exc)
    body = json.loads(resp.body)

    # 异常层：details.plan = 机器码（§24，handler 依赖它做映射）
    assert exc.details.get("plan") == "pro", f"异常层 details.plan 应为机器码 pro：{exc.details}"
    # 响应体层：data.plan = 中文名 / data.plan_id = 机器码（AC-29）
    assert body["data"]["plan"] == "专业版", f"响应体 data.plan 应为中文名「专业版」：{body['data']}"
    assert body["data"]["plan_id"] == "pro", f"响应体 data.plan_id 应为机器码 pro：{body['data']}"
    assert body["data"]["upgrade_url"] == "/pricing"
    # 响应体 error_code/message 契约（429 扁平形态：顶层 error_code + status:"error"，禁嵌套 or 放宽）
    assert body.get("error_code") == "QUOTA_EXCEEDED", (
        f"顶层 error_code 应为 QUOTA_EXCEEDED（429 扁平形态，禁 error.code 嵌套放行）：{body}"
    )
    assert body.get("status") == "error", f"顶层 status 应为 'error'（429 扁平形态）：{body}"
    assert "error" not in body, f"不得出现扁平 error 容器：{body}"
    assert "您的专业版本月 1000 次" in resp.body.decode(), "message 应含中文套餐名 + 用量"


def test_quota_exceeded_has_dedicated_handler_not_stolen():
    """429 守卫（§130 派单）：QuotaExceededError 必须注册 quota_exceeded_handler，
    不得被 AppException 基类 handler 抢走（Starlette 精确匹配优先的隐式约定
    需要测试钉住）。

    实测（副本验证）：误删 main.py:740 的
    `add_exception_handler(QuotaExceededError, quota_exceeded_handler)` 后，
    PlanQuotaExceededError 会漂到 AppException 基类 handler（from_error）→
    **状态码仍 429、error_code 仍对，但形态从扁平漂移成 RFC7807**
    （出现 detail/details 容器）——即「429 语义静默漂移」，端到端形态断言
    能抓，但失效定位不直接。本条注册表级断言让「删注册 → 立刻红」。
    """
    import backend.main as m
    from backend.core.exceptions import QuotaExceededError

    handler = m.app.exception_handlers.get(QuotaExceededError)
    assert handler is not None, (
        "QuotaExceededError 未注册专用 handler —— 429 会漂到 AppException 基类"
        "（main.py:740 注册被误删？）"
    )
    assert getattr(handler, "__name__", "") == "quota_exceeded_handler", (
        f"QuotaExceededError handler 应为 quota_exceeded_handler，实际 {handler!r}"
    )
    # handler 可调用性 + 签名（防止有人注册了一个错误的 callable）
    import inspect
    assert callable(handler), "quota_exceeded_handler 应可调用"
    sig = inspect.signature(handler)
    assert len(sig.parameters) >= 2, (
        f"quota_exceeded_handler 签名应 (request, exc)，实际 {sig}"
    )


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


# ---------------------------------------------------------------------------
# 生产 app handler 注册（第 10 道门禁检测原型 —— §46 真根因：AppException 无 handler）
# ---------------------------------------------------------------------------

def test_contract_exceptions_registered_in_production_app():
    """8 档契约异常类抛经生产 app 必须返回契约状态码（非 500）—— 第 10 道门禁检测原型。

    ⚠️ 行为断言（§46.8 纪律：验证异常/拦截/错误体必须用生产 app）：
    生产 app（main.py）的 Exception 兜底 handler（rfc7807_exception_handler :544）通过
    `RFC7807ProblemDetails.from_error(exc)` 读取 AppException 的 code/status_code/details，
    能正确生成 403/429 契约响应（实测 content_optimization 403 + 7 键基线 ✅）。
    因此「无 AppException 专用 handler」不等同 500 —— 关键是兜底能否正确转换。
    本用例断言：4 个契约异常类经生产 app 兜底后返回**契约状态码**（非 500 INTERNAL_ERROR）。
    """
    import backend.main as m

    handler = m.app.exception_handlers.get(Exception)
    assert handler is not None, "生产 app 必须注册 Exception 兜底 handler（rfc7807）"

    from backend.services.resource_quota import (
        PlanFrozenError,
        PlanIdentityMissingError,
        PlanLimitExceededError,
        PlanNoOrgError,
    )

    # 构造各契约异常（各自携带 code/status_code/details）
    cases = [
        (PlanLimitExceededError(quota_type="website", limit=5, current=5, plan="pro", plan_id="pro"), 403),
        (PlanFrozenError(quota_type="website", limit=5, current=6, plan="free", plan_id="free"), 403),
        (PlanNoOrgError(quota_type="publish", action="发布"), 403),
        (PlanIdentityMissingError(message="当前请求缺少用户身份"), 401),
    ]
    for exc, expect_status in cases:
        import asyncio

        # 构造最小 request（rfc7807 handler 读 request.url.path / request.method）
        class _R:
            url = type("URL", (), {"path": "/api/v1/test"})()
            method = "POST"
        resp = asyncio.run(handler(_R(), exc))
        assert resp.status_code == expect_status, (
            f"{type(exc).__name__} 经生产 app 兜底应返回 {expect_status}，"
            f"实际 {resp.status_code}（§46：契约错误被报成 500 = 缺陷）"
        )


def test_production_app_quota_rejected_403():
    """走**生产 app**（TestClient(m.app)）真实请求：配额不足 → 403 PLAN_LIMIT_EXCEEDED + 7 键基线。

    ⚠️ 纪律（§46.8）：验证异常/拦截/错误体必须用生产 app —— 自建 FastAPI + 自注册 handler
    会假绿（漏掉「异常类能否被接住」）。@backend 已修 Exception 兜底（rfc7807_exception_handler
    经 RFC7807ProblemDetails.from_error 读取 AppException 的 code/status_code/details）→
    本用例转绿（403 + PLAN_LIMIT_EXCEEDED + 7 键基线）。
    """
    from fastapi.testclient import TestClient

    import backend.main as m
    import backend.routers.content_optimization as content_optimization

    class _MockQuotaManager:
        def check_and_consume_optimize(self, user_id):
            return False, {
                "plan": "free",
                "within_limit": False,
                "daily": {"used": 1, "limit": 1, "remaining": 0},
                "monthly": {"used": 1, "limit": 1, "remaining": 0},
            }

    async def _mock_current_user():
        return {
            "id": 997_600_999,
            "username": "ac29-p1b",
            "email": "ac29@example.com",
            "role": "user",
            "permissions": ["read", "write"],
        }

    # 用生产 app + 依赖覆盖（保持真实 handler 链）
    m.app.dependency_overrides[content_optimization.get_current_user] = _mock_current_user
    try:
        orig_qm = content_optimization.get_quota_manager
        orig_opt = content_optimization.get_content_optimizer
        content_optimization.get_quota_manager = lambda: _MockQuotaManager()
        content_optimization.get_content_optimizer = lambda: object()
        try:
            with TestClient(m.app, raise_server_exceptions=False) as client:
                resp = client.post(
                    "/api/v1/content-optimization/optimize",
                    json={"content": "原文", "optimization_type": "comprehensive"},
                )
        finally:
            content_optimization.get_quota_manager = orig_qm
            content_optimization.get_content_optimizer = orig_opt
    finally:
        m.app.dependency_overrides.pop(content_optimization.get_current_user, None)

    # 期望：403 PLAN_LIMIT_EXCEEDED + 7 键基线 + 顶层契约形态（§59/§92：顶层 error_code + data；
    #    RFC7807 形态下 status 字段 = 数字 HTTP 状态码（403），非字符串 "error"）
    assert resp.status_code == 403, f"生产 app 配额不足应 403，实际 {resp.status_code}（§46：无 AppException handler→500）"
    body = resp.json()
    # ⚠️ §59 契约要求顶层 error_code + 顶层 data——禁「error.code 嵌套也放行」的 or 放宽
    #   （AppException.to_dict 的 {"error":{"code":...}} 嵌套形态会被放过，抓不到 §59 缺口①）
    assert body.get("error_code") == "PLAN_LIMIT_EXCEEDED", (
        f"顶层 error_code 应为 PLAN_LIMIT_EXCEEDED（禁 error.details 嵌套形态）：{body}"
    )
    # RFC7807 形态：status = HTTP 数字状态码；且不得有扁平 "error" 嵌套容器
    assert "error" not in body, f"不得出现扁平 error 容器（RFC7807 顶层 error_code 形态）：{body}"
    data = body.get("data", {})
    #  §141.5 口径：本测试为固定 403 档（resp.status_code == 403 已断言）→ 7 键基线
    # （quota_type/limit/current/reset_at/plan/plan_id/upgrade_url）+ 403 独有
    # contact_sales；429 档无 contact_sales 由门禁/端到端覆盖
    expect_keys = ("quota_type", "limit", "current", "reset_at", "plan", "plan_id",
                   "upgrade_url", "contact_sales")
    for field in expect_keys:
        assert field in data, f"响应体 data 缺 {field}（403 档 7 键基线 + contact_sales）：{body}"
    #  reset_at 非空且可解析 ISO（PM 决策 25）
    import datetime as _dt
    assert data.get("reset_at"), f"reset_at 应非空：{data}"
    _dt.date.fromisoformat(str(data["reset_at"])[:10])


def test_production_app_contract_exceptions_end_to_end():
    """生产 app 端到端：5 类契约异常经 register_contract_handlers 注册链 → 状态码 + 契约响应体。

    ⚠️ §59.7 要求：AC-29 用例直调 handler（绕过注册表）只证明单元逻辑，不证明生产注册正确。
    本用例走 **TestClient(backend.main:app)**（生产 app 已调用 register_contract_handlers →
    AppException 基类 handler 生效）→ 5 类契约异常各抛一次 → 断言：
    ① status_code 对（403/403/403/401/429）
    ② 顶层 error_code 对（PLAN_LIMIT_EXCEEDED/PLAN_FREEZED/PLAN_NO_ORG/
       PLAN_IDENTITY_MISSING/PLAN_QUOTA_EXCEEDED）
    ③ 顶层 data 7 键基线（quota_type/limit/current/reset_at/plan/plan_id/upgrade_url）
       + 403 档独有 contact_sales（429 档无此键）
    ④ data.plan = 中文名 / data.plan_id = 机器码 / upgrade_url = /pricing（§24 三层契约）

    ⚠️ 异常实例【绝不能出现在路由函数的签名/默认值位置】——FastAPI 会把函数默认值
    当查询参数默认值，pydantic 去 deepcopy 它 → deepcopy 用位置参数重建 → 契约异常
    __init__ 是 keyword-only → TypeError → 500。
    ✅ 本用例在【各路由函数体内构造】异常（等价于闭包捕获，均不在默认值位置），
    实测两种写法（函数体内构造 / 闭包捕获）都返回正确 403/429。
    """
    import backend.main as m
    from fastapi import APIRouter
    from fastapi.testclient import TestClient

    def _make_router():
        router = APIRouter()

        async def _limit():
            from backend.services.resource_quota import PlanLimitExceededError
            # §90.4：构造必须传机器码（details.plan 存什么透出什么；生产调用方传机器码）
            raise PlanLimitExceededError(quota_type="website", limit=5, current=5, plan="pro", plan_id="pro")

        async def _frozen():
            from backend.services.resource_quota import PlanFrozenError
            raise PlanFrozenError(quota_type="website", limit=5, current=6, plan="free", plan_id="free")

        async def _noorg():
            from backend.services.resource_quota import PlanNoOrgError
            raise PlanNoOrgError(quota_type="publish", action="发布")

        async def _identity():
            from backend.services.resource_quota import PlanIdentityMissingError
            raise PlanIdentityMissingError(message="当前请求缺少用户身份")

        async def _quota():
            from backend.services.resource_quota import PlanQuotaExceededError
            raise PlanQuotaExceededError(quota_type="publish", limit=10, current=10, plan="pro", plan_id="pro")

        router.add_api_route("/__p1b_e2e_limit", _limit, methods=["GET"])
        router.add_api_route("/__p1b_e2e_frozen", _frozen, methods=["GET"])
        router.add_api_route("/__p1b_e2e_noorg", _noorg, methods=["GET"])
        router.add_api_route("/__p1b_e2e_identity", _identity, methods=["GET"])
        router.add_api_route("/__p1b_e2e_quota", _quota, methods=["GET"])
        return router

    checks = [
        ("/__p1b_e2e_limit", 403, "PLAN_LIMIT_EXCEEDED", "pro", "专业版", False),
        ("/__p1b_e2e_frozen", 403, "PLAN_FREEZED", "free", "免费版", False),
        ("/__p1b_e2e_noorg", 403, "PLAN_NO_ORG", "free", "免费版", True),   # 无套餐档
        ("/__p1b_e2e_identity", 401, "PLAN_IDENTITY_MISSING", "free", "免费版", True),  # 无套餐档
        ("/__p1b_e2e_quota", 429, "PLAN_QUOTA_EXCEEDED", "pro", "专业版", False),
    ]

    router = _make_router()
    m.app.include_router(router)
    try:
        with TestClient(m.app, raise_server_exceptions=False) as client:
            for pathname, expect_status, expect_code, exp_mc, exp_cn, exp_no_pkg in checks:
                resp = client.get(pathname)
                assert resp.status_code == expect_status, (
                    f"{pathname} 应 {expect_status}，实际 {resp.status_code}（生产 app 端到端）"
                )
                body = resp.json()
                # 顶层 error_code（403 RFC7807 / 429 扁平形态下顶层都应有 error_code——
                # 禁 error.code 嵌套 or 放宽，否则抓不到响应体形态缺陷）
                assert body.get("error_code") == expect_code, (
                    f"{pathname} 顶层 error_code 应 {expect_code}（禁 error.code 嵌套放行），实际 {body}"
                )
                # §92.5 分层断言（权威口径）
                data = body.get("data") or {}
                # 7 键基线（403/429 共有）：quota_type/limit/current/reset_at/plan/plan_id/upgrade_url
                for field in ("quota_type", "limit", "current", "reset_at",
                              "plan", "plan_id", "upgrade_url"):
                    assert field in data, f"{pathname} data 缺 {field}（7 键基线）：{body}"
                if expect_status == 429:
                    # 429 = 扁平形态（quota_exceeded_handler，无 detail/details 容器）
                    assert data.get("plan_id") == exp_mc, f"{pathname} plan_id：{data}"
                elif exp_no_pkg:
                    # noorg / identity：无套餐语义（用户未加入组织/缺身份）
                    #  异常对象 details 层 plan/plan_id = 空（_build_error_details(qt,0,0,"","")）
                    #   → §2643：PLAN_NO_ORG 不生成升级按钮，无套餐概念。
                    #  响应体 data 层：from_error 对空 plan_id 的兜底 = free（§59.5：
                    #   _plan_id = details.plan_id or details.plan or "free"）→
                    #   data.plan=免费版 / data.plan_id=free 是【当前实现的合法行为】。
                    # → 断言分层：data 层免兜底 free；details 层空串（两层语义）。
                    assert data.get("plan") == "免费版", (
                        f"{pathname} 响应体层兜底 free：{data}"
                    )
                    assert data.get("plan_id") == "free", (
                        f"{pathname} 响应体层兜底 free：{data}"
                    )
                    assert body.get("details", {}).get("plan") == "", (
                        f"{pathname} 异常层应原样空（无套餐语义）：{body}"
                    )
                    assert body.get("details", {}).get("plan_id", "") in ("", None), (
                        f"{pathname} 异常层 plan_id 应为空（无套餐语义）：{body}"
                    )
                else:
                    # 有套餐档：两层语义（§24/§92.3）
                    assert data.get("plan") == exp_cn, f"{pathname} data.plan 应中文名：{data}"
                    assert data.get("plan_id") == exp_mc, f"{pathname} data.plan_id 应机器码：{data}"
                    assert body.get("details", {}).get("plan") == data["plan_id"] == exp_mc, (
                        f"{pathname} details.plan 应机器码（§24）：{body}"
                    )
                #  形态断言（第 10 道门禁唯一有效判据，§92.5）
                if expect_status == 429:
                    assert "detail" not in body and "details" not in body, "429 = 扁平形态（无 detail/details 容器）"
                else:
                    assert "detail" in body and "details" in body, "403/401 = RFC7807 形态（须有 detail/details）"
                #  §141.5：reset_at 非空 ISO + contact_sales 分档（403 有 / 429 必须键不存在）
                import datetime as _dt
                assert data.get("reset_at"), f"{pathname} reset_at 应非空：{data}"
                _dt.date.fromisoformat(str(data["reset_at"])[:10])
                if expect_status == 429:
                    assert "contact_sales" not in data, (
                        f"{pathname} 429 档不得含 contact_sales 键（PM 裁定）：{data}"
                    )
                else:
                    assert "contact_sales" in data, (
                        f"{pathname} 403/401 档应含 contact_sales 键（enterprise 专属字段）：{data}"
                    )
    finally:
        # 清理临时路由（勿污染生产 app）
        m.app.router.routes[:] = [
            r for r in m.app.router.routes
            if getattr(r, "path", "") not in {p for p, _, _, _, _, _ in checks}
        ]


def test_no_duplicate_registration_across_dual_imports():
    """重复注册检测：QuotaExceededError 家族不得出现跨模块双份注册。

    ⚠️ §144 修订：判据按【逻辑类】（类名 + 源码内容 sha256）分组，不按模块名字符串——
       双导入的本质是「同一份源码的不同模块对象」，与模块叫什么名字无关。
       实测旧判据（"core.exceptions" in module）对变异 F（同源码新模块名）/
       变异 G（物理副本 backend/exceptions.py）假绿。
    ⚠️ 双导入路径已由 §74 动作①② 根治（全仓只剩 backend/core/exceptions.py 一份）；
       若复发，形态必为【新增一份物理文件】（模块名不含 core.exceptions）。
    ⚠️ AppException 基类不判：它是基类 handler（_contract_base_handler），其所有子类
       按 MRO 落同一个 handler，不构成「同一逻辑类双份」。
    """
    import hashlib
    import inspect

    import backend.main as m

    def _logical_key(cls) -> str:
        """逻辑类标识：类名 + 其源码内容的 sha256 前 12 位。

        同一份源码被当作两个模块对象导入时，内容哈希相同 → 逻辑同一类。
        §144 §4：物理副本（backend/exceptions.py）也能被 inspect.getsource 读到
        相同内容 → 归入同一逻辑类 → 双注册被识破。
        """
        try:
            src = inspect.getsource(cls)
        except (OSError, TypeError):
            src = getattr(cls, "__name__", "")
        digest = hashlib.sha256(src.encode()).hexdigest()[:12]
        return f"{getattr(cls, '__name__', '')}:{digest}"

    registered = list(m.app.exception_handlers.keys())
    groups = {}
    for cls in registered:
        # 只盯 QuotaExceededError 家族（429 语义类）——AppException 基类排除（§74 防御合法）
        if getattr(cls, "__name__", "") != "QuotaExceededError":
            continue
        groups.setdefault(_logical_key(cls), set()).add(getattr(cls, "__module__", ""))

    dup = {key: mods for key, mods in groups.items() if len(mods) > 1}
    assert not dup, (
        f"同一逻辑 429 类在多个模块对象下各注册一份：{dup}——§62.8 要求只注册一份"
    )
