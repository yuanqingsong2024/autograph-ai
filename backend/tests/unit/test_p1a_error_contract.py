#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a 错误契约测试（PM 决策 14d + 派单依据 §七）

验收目标：
1. `data.plan` = 套餐中文名（免费版/专业版/代理版/企业版）
2. 新增 `data.plan_id` = free/pro/agency/enterprise
3. `message` 不得含英文 feature 名（ai_generation / website / publish / seat 等一律不得出现）
4. error_code 保持（QUOTA_EXCEEDED / P1 扩展为 PLAN_QUOTA_EXCEEDED / PLAN_LIMIT_EXCEEDED / PLAN_FREEZED）
5. plan_id 可被前端 normalizePlanId 识别（单一事实源 frontend/src/utils/planNames.ts）

TDD 说明：当前 main.py:624 quota_exceeded_handler 的 `plan=""` 硬编码空串、
无 `plan_id` 字段、message 用 f"{quota_type}配额已用尽"（英文 feature 名）——
以下断言在当前实现为**预期红灯**，等 @backend 按 PM 决策 14d 扩展后转绿。
本文件**只测契约暴露形态**，不依赖 checker 是否实现。
"""
import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient

from backend.core.exceptions import QuotaExceededError


# ---------------------------------------------------------------------------
# 复用现有器：临时路由抛 QuotaExceededError，验证 429 统一映射（沿用 qa1016 范式）
# ---------------------------------------------------------------------------

@pytest.fixture
def quota_error_client():
    from backend.main import app

    r = APIRouter()

    @r.get("/__p1a_quota_error")
    async def _boom():
        raise QuotaExceededError(quota_type="websites", limit=1, current=1)

    app.include_router(r)
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.router.routes[:] = [
            x for x in app.router.routes if getattr(x, "path", "") != "/__p1a_quota_error"
        ]


def test_error_response_status_and_error_code_kept(quota_error_client):
    """429 与 error_code 形态保留（不因 P1 扩展而破坏既有契约）"""
    resp = quota_error_client.get("/__p1a_quota_error")
    assert resp.status_code == 429
    body = resp.json()
    assert body["status"] == "error"
    assert body["error_code"] in ("QUOTA_EXCEEDED", "PLAN_QUOTA_EXCEEDED", "PLAN_LIMIT_EXCEEDED")


def test_error_response_has_plan_name_chinese(quota_error_client):
    """PM 决策 14d：data.plan = 套餐中文名（不能是空串/英文 feature 名）"""
    resp = quota_error_client.get("/__p1a_quota_error")
    body = resp.json()
    data = body.get("data", {})
    plan = str(data.get("plan", ""))
    assert plan in ("免费版", "专业版", "代理版", "企业版", "定制"), (
        f"data.plan 应为套餐中文名，实际 {plan!r}"
    )


def test_error_response_has_plan_id(quota_error_client):
    """PM 决策 14d：新增 data.plan_id = 机器可读套餐 id，前端可做逻辑判断"""
    resp = quota_error_client.get("/__p1a_quota_error")
    data = resp.json().get("data", {})
    assert "plan_id" in data, "响应体必须新增 data.plan_id 字段"
    assert data["plan_id"] in ("free", "pro", "agency", "enterprise"), (
        f"plan_id 应为 free/pro/agency/enterprise，实际 {data['plan_id']!r}"
    )


@pytest.mark.parametrize("forbidden", ["ai_generation", "website", "publish", "seat",
                                       "websites", "publishing", "quota_type", "max_"])
def test_message_has_no_english_feature_name(quota_error_client, forbidden):
    """message 是用户可见文案，不得含英文 feature/维度名"""
    resp = quota_error_client.get("/__p1a_quota_error")
    message = str(resp.json().get("message", ""))
    assert forbidden.lower() not in message.lower(), (
        f"message 含英文 feature 名 {forbidden!r} → {message!r}"
    )


def test_error_detail_has_usage_limit(quota_error_client):
    """detail 必须含 limit/usage（当前用量与上限），供前端组装升级提示"""
    resp = quota_error_client.get("/__p1a_quota_error")
    data = resp.json().get("data", {})
    # 兼容现有 quota_type/limit/current 与 P1 扩展的 dimension/limit/usage 两种形态
    limit = data.get("limit")
    usage = data.get("usage") if "usage" in data else data.get("current")
    assert limit is not None, "data 必须含 limit"
    assert usage is not None, "data 必须含 usage/current"
    assert int(limit) >= 0
    assert int(usage) >= 0


@pytest.mark.parametrize("plan_id", ["free", "pro", "agency", "enterprise"])
def test_plan_id_recognizable_by_frontend_normalize(plan_id):
    """plan_id 可被前端 normalizePlanId 识别（单一事实源 planNames.ts）"""
    from backend.services.org_context import _normalize_plan
    normalized = _normalize_plan(plan_id)
    assert normalized == plan_id, (
        f"plan_id {plan_id!r} 经 _normalize_plan 应原样保留，实际 {normalized!r}"
    )


def test_error_code_constants_defined():
    """P1 目标三分错误码类已存在（resource_quota_service.py）"""
    from backend.services.resource_quota_service import (
        PlanFrozenError,
        PlanLimitExceededError,
        PlanQuotaExceededError,
    )
    from backend.core.exceptions import QuotaExceededError

    # 三类均已定义（P1 派单 §七：PLAN_LIMIT_EXCEEDED(403) / PLAN_QUOTA_EXCEEDED(429) / PLAN_FREEZED(403)）
    assert PlanLimitExceededError.__name__ == "PlanLimitExceededError"
    assert PlanQuotaExceededError.__name__ == "PlanQuotaExceededError"
    assert PlanFrozenError.__name__ == "PlanFrozenError"
    # 频次超限（PlanQuotaExceededError）应继承 QuotaExceededError → 复用 429 映射
    assert issubclass(PlanQuotaExceededError, QuotaExceededError), (
        "PlanQuotaExceededError 应继承 QuotaExceededError（429）"
    )


# ---------------------------------------------------------------------------
# 口径更正（2026-10-27 @orchestrator）：error_code 语义 + 403/429 区分
#   PLAN_LIMIT_EXCEEDED = 资源总量型超限 = 403（网站 / 席位）
#   PLAN_QUOTA_EXCEEDED = 频次配额超限   = 429（发布月度 / AI 生成 / 审计）
#   别搞反：LIMIT=总量上限(403)，QUOTA=频次配额(429)；429 是「稍后重试」语义，
#   资源总量型重试没用 → 必须 403。
# ---------------------------------------------------------------------------

#: 资源总量型维度（403）与频次配额型维度（429）的映射 —— 供 A 层断言钉死区分
RESOURCE_LIMIT_DIMENSIONS = {"website", "seat"}
#: P1b 命名对齐：残留死变量 QUOTA_DIMENSIONS（含错名 publish_daily）已清理——
#: 规范 feature 名 = publish（架构 cee153e2 / 契约 [08]）；频次型维度见 P1b 测试系列
QUOTA_DIMENSIONS = {"publish"}


@pytest.fixture
def limit_error_client():
    """抛 PlanLimitExceededError（资源总量超限，403）的临时路由"""
    from backend.main import app
    from backend.services.resource_quota_service import PlanLimitExceededError

    r = APIRouter()

    @r.get("/__p1a_limit_error")
    async def _boom():
        raise PlanLimitExceededError(
            quota_type="website",
            limit=1,
            current=1,
            plan="免费版",
            plan_id="free",
        )

    app.include_router(r)
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.router.routes[:] = [
            x for x in app.router.routes if getattr(x, "path", "") != "/__p1a_limit_error"
        ]


@pytest.fixture
def quota_p1_client():
    """抛 PlanQuotaExceededError（频次配额超限，429）的临时路由"""
    from backend.main import app
    from backend.services.resource_quota_service import PlanQuotaExceededError

    r = APIRouter()

    @r.get("/__p1a_quota_p1_error")
    async def _boom():
        raise PlanQuotaExceededError(
            quota_type="publish",
            limit=100,
            current=100,
            plan="专业版",
            plan_id="pro",
        )

    app.include_router(r)
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.router.routes[:] = [
            x for x in app.router.routes if getattr(x, "path", "") != "/__p1a_quota_p1_error"
        ]


def test_resource_limit_error_is_403(limit_error_client):
    """口径更正：资源总量型超限（网站/席位）→ HTTP 403，error_code=PLAN_LIMIT_EXCEEDED。

    429 是「稍后重试」语义，但「套餐只支持 1 个网站」重试没用 → 必须 403。
    """
    resp = limit_error_client.get("/__p1a_limit_error")
    assert resp.status_code == 403, (
        f"资源总量型超限应返回 403（重试无意义），实际 {resp.status_code}"
    )
    body = resp.json()
    # 兼容 AppException.to_dict()（error.code）与既有扁平（error_code）两种形态
    code = body.get("error_code") or (body.get("error") or {}).get("code")
    assert code == "PLAN_LIMIT_EXCEEDED", f"error_code 应为 PLAN_LIMIT_EXCEEDED，实际 {code!r}"


def test_quota_error_is_429_with_code(quota_p1_client):
    """口径更正：频次配额超限（发布月度）→ HTTP 429，error_code=PLAN_QUOTA_EXCEEDED。

    发布是「本月额度用尽，下月重置/稍后有用」→ 429 语义正确。
    """
    resp = quota_p1_client.get("/__p1a_quota_p1_error")
    assert resp.status_code == 429, (
        f"频次配额超限应返回 429，实际 {resp.status_code}"
    )
    body = resp.json()
    code = body.get("error_code") or (body.get("error") or {}).get("code")
    assert code == "PLAN_QUOTA_EXCEEDED", f"error_code 应为 PLAN_QUOTA_EXCEEDED，实际 {code!r}"


def test_resource_limit_does_not_reuse_429_handler(limit_error_client):
    """⭐ 独立 403 handler（口径反转核心风险点）：网站超限不得复用 429 的 quota_exceeded_handler。

    断言：状态码 403（不是 429）；响应体结构仍含 code/message/details
    （复用既有统一错误机制，不新造）。
    实测 403 handler 返回 RFC 7807 ProblemDetails 形态：
      {type, title, status, detail, error_code, instance, correlation_id, details}
    — detail 即用户可见 message（中文）；details 含 plan 中文名 / plan_id。
    """
    resp = limit_error_client.get("/__p1a_limit_error")
    assert resp.status_code != 429, (
        "资源总量型超限不得复用 429 的 quota_exceeded_handler"
    )
    body = resp.json()
    # 响应体结构：RFC 7807 ProblemDetails（detail=用户可见 message；details=结构化数据）
    assert body.get("error_code") == "PLAN_LIMIT_EXCEEDED", (
        f"error_code 应为 PLAN_LIMIT_EXCEEDED，实际 {body.get('error_code')!r}"
    )
    detail = str(body.get("detail", ""))
    assert detail, f"响应体应含 detail（用户可见文案），实际 keys={list(body.keys())}"
    assert body.get("details") is not None, (
        f"响应体应含 details（结构化数据），实际 keys={list(body.keys())}"
    )


def test_limit_error_message_has_chinese_plan_and_no_english(limit_error_client):
    """资源总量型错误：detail（用户可见文案）不含英文 feature 名，且含中文套餐名"""
    resp = limit_error_client.get("/__p1a_limit_error")
    body = resp.json()
    detail = str(body.get("detail") or "")
    # message 不得含英文 feature 名
    for forbidden in ("website", "websites", "seat", "seats", "quota_type", "max_"):
        assert forbidden.lower() not in detail.lower(), (
            f"资源总量型 detail 含英文 feature 名 {forbidden!r} → {detail!r}"
        )
    # details 里必须有中文套餐名 + plan_id（前端消费）
    details = body.get("details") or {}
    plan_cn = str(details.get("plan", ""))
    plan_id = str(details.get("plan_id", ""))
    assert plan_cn in ("免费版", "专业版", "代理版", "企业版"), (
        f"details.plan 应为中文套餐名，实际 {plan_cn!r}"
    )
    assert plan_id in ("free", "pro", "agency", "enterprise"), (
        f"details.plan_id 应为英文 id，实际 {plan_id!r}"
    )


@pytest.fixture
def seat_limit_error_client():
    """抛 PlanLimitExceededError（席位超限，资源总量型 403）的临时路由"""
    from backend.main import app
    from backend.services.resource_quota import PlanLimitExceededError

    r = APIRouter()

    @r.get("/__p1a_seat_limit_error")
    async def _boom():
        raise PlanLimitExceededError(
            quota_type="seat",
            limit=10,
            current=10,
            plan="代理版",
            plan_id="agency",
        )

    app.include_router(r)
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.router.routes[:] = [
            x for x in app.router.routes
            if getattr(x, "path", "") != "/__p1a_seat_limit_error"
        ]


@pytest.fixture
def free_publish_quota_client():
    """免费版尝试发布 → 抛 PlanQuotaExceededError（free max_publish=0，频次型 429）的临时路由"""
    from backend.main import app
    from backend.services.resource_quota import PlanQuotaExceededError

    r = APIRouter()

    @r.get("/__p1a_free_publish_error")
    async def _boom():
        raise PlanQuotaExceededError(
            quota_type="publish",
            limit=0,
            current=0,
            plan="免费版",
            plan_id="free",
        )

    app.include_router(r)
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.router.routes[:] = [
            x for x in app.router.routes
            if getattr(x, "path", "") != "/__p1a_free_publish_error"
        ]


def test_seat_limit_error_is_403(seat_limit_error_client):
    """口径更正：席位超限（资源总量型）→ HTTP 403，error_code=PLAN_LIMIT_EXCEEDED"""
    resp = seat_limit_error_client.get("/__p1a_seat_limit_error")
    assert resp.status_code == 403, (
        f"席位超限应返回 403（资源总量型），实际 {resp.status_code}"
    )
    body = resp.json()
    code = body.get("error_code") or (body.get("error") or {}).get("code")
    assert code == "PLAN_LIMIT_EXCEEDED", f"error_code 应为 PLAN_LIMIT_EXCEEDED，实际 {code!r}"


def test_free_publish_rejected_is_429_not_500(free_publish_quota_client):
    """⭐ 免费版尝试发布 → 429 PLAN_QUOTA_EXCEEDED（**不是 500**）

    free.max_publish_per_month=0（Daniel 定稿）：免费版不能发布是正确行为，
    但状态码必须是 429（频次型），绝不能是 500 系统错误——防「商业限制被报成系统故障」回归。
    """
    resp = free_publish_quota_client.get("/__p1a_free_publish_error")
    assert resp.status_code == 429, (
        f"免费版发布应返回 429（频次型额度拒绝），实际 {resp.status_code}（不能是 500）"
    )
    body = resp.json()
    code = body.get("error_code") or (body.get("error") or {}).get("code")
    assert code == "PLAN_QUOTA_EXCEEDED", f"error_code 应为 PLAN_QUOTA_EXCEEDED，实际 {code!r}"


def test_rejection_detail_has_upgrade_url(limit_error_client, quota_p1_client):
    """PM 决策 B3：拒绝响应带 upgrade_url（付费引导），前端可消费。

    注意两种响应形态：
    - 403（资源总量型）：RFC7807 ProblemDetails → details.upgrade_url
    - 429（频次型）：扁平 → data.upgrade_url
    """
    for client, path, key in ((limit_error_client, "/__p1a_limit_error", "details"),
                              (quota_p1_client, "/__p1a_quota_p1_error", "data")):
        resp = client.get(path)
        body = resp.json()
        container = body.get(key) or {}
        assert container.get("upgrade_url") == "/pricing", (
            f"{key}.upgrade_url 应为 /pricing，实际 {container.get('upgrade_url')!r}"
        )