#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
冻结态正式用例（P2 批次2 · 任务 Q1 · @orchestrator 派单 a66339a9）

背景：冻结态（PLAN_FREEZED 403）实现已落地（resource_quota.py check_and_raise
降级后存量超限分支），但此前测试多为【单元级】check_and_raise 直调（test_p1a_frozen_state.py）
或混入契约 checks 表的一档。任务 Q1 要求【新增】独立正式用例：
契约异常经【生产 app】TestClient(backend.main:app, raise_server_exceptions=False)
→ 状态码符合 §7 归属表（PlanFrozenError → 403 PLAN_FREEZED）+ 冻结语义断言。

判据（与第 10 道门禁同源，§92.5 形态断言）：
- 403 + error_code=PLAN_FREEZED
- RFC7807 形态：detail + details + 顶层 data 7 键基线（403 档含 contact_sales）
- 两层语义：data.plan 中文名（免费版）+ data.plan_id 机器码（free）+ details.plan 机器码
- 冻结文案：message 含「降级」「冻结」（PM 决策 B1/B2 可缩不可扩语义）

⛔ 不建自建 FastAPI()（假绿/假红漂移）——一律走生产 app。
⚠️ 异常在路由函数体内构造（异常实例不得出现在路由签名/默认值位置 → pydantic deepcopy
TypeError，§88 指挥官实锤）。
"""

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient


def test_frozen_state_production_app_403_contract():
    """冻结态正式用例：生产 app 端到端 → 403 PLAN_FREEZED + 完整契约形态。

    语义（PM 决策 B1/B2 + §7 归属表）：降级后存量超限（usage > limit）→ 冻结新增，
    存量可查看/编辑/删除（可缩不可扩）。PlanFrozenError → 403 PLAN_FREEZED。
    """
    import backend.main as m

    def _make_router():
        router = APIRouter()

        async def _frozen():
            from backend.services.resource_quota import PlanFrozenError
            # 构造传机器码（§90.4：details.plan 存什么透出什么；生产调用方传机器码）
            raise PlanFrozenError(
                quota_type="website", limit=1, current=5, plan="free", plan_id="free"
            )

        router.add_api_route("/__p2_q1_frozen", _frozen, methods=["GET"])
        return router

    router = _make_router()
    m.app.include_router(router)
    try:
        with TestClient(m.app, raise_server_exceptions=False) as client:
            resp = client.get("/__p2_q1_frozen")
            body = resp.json()

            # ① 状态码 + error_code（§7 归属表）
            assert resp.status_code == 403, (
                f"冻结态应 403，实际 {resp.status_code}（生产 app 端到端）"
            )
            assert body.get("error_code") == "PLAN_FREEZED", (
                f"error_code 应 PLAN_FREEZED，实际 {body}"
            )

            # ② RFC7807 形态：detail + details + 顶层 data（403 资源总量型）
            assert "detail" in body and "details" in body, (
                f"403 冻结态 = RFC7807 形态（须有 detail/details 容器）：{body}"
            )
            data = body.get("data") or {}
            for field in ("quota_type", "limit", "current", "plan", "plan_id", "upgrade_url"):
                assert field in data, f"data 缺字段 {field}：{body}"
            # ⭐ @pm 七项判据第 6 项：data.reset_at 非空且可解析为 ISO 时间
            # （P2 丁：reset_at 恒 "" 假字段已修 → 真实重置时间，非空且可解析）
            _ra = data.get("reset_at") or ""
            assert _ra, f"data.reset_at 应为非空真实重置时间（P2 丁修复），实际 {_ra!r}"
            import datetime as _dt
            try:
                _dt.date.fromisoformat(str(_ra)[:10])
            except ValueError as _e:
                raise AssertionError(f"data.reset_at 应可解析为 ISO 日期：{_ra!r}（{_e}）")

            # ③ 两层语义（§24）：data.plan 中文名 / data.plan_id + details.plan 机器码
            assert data["plan"] == "免费版", f"data.plan 应中文名「免费版」：{data}"
            assert data["plan_id"] == "free", f"data.plan_id 应机器码 free：{data}"
            assert body["details"].get("plan") == "free", (
                f"details.plan 应机器码 free（§24）：{body}"
            )
            assert body["details"].get("plan_id") == "free", (
                f"details.plan_id 应机器码 free（§24）：{body}"
            )

            # ④ 冻结文案：message 含「降级/冻结」（决策 B1/B2 可缩不可扩语义）
            msg = str(body.get("detail") or body.get("message") or "")
            assert "冻结" in msg, f"冻结态文案应含「冻结」，实际 {msg!r}"
    finally:
        # 清理临时路由（勿污染生产 app）
        m.app.router.routes[:] = [
            r for r in m.app.router.routes
            if getattr(r, "path", "") != "/__p2_q1_frozen"
        ]


def test_frozen_state_not_500_on_production_app():
    """冻结态非 500 防线：PlanFrozenError 经生产 app 必须被 handler 正确接住。

    ⛔ 回归防线：若 register_contract_handlers 被移除或 handler 形态写错，
    冻结态会落 Exception 兜底/500 → 本用例红（与第 10 道门禁反向1 同构）。
    """
    import backend.main as m

    def _make_router():
        router = APIRouter()

        async def _frozen():
            from backend.services.resource_quota import PlanFrozenError
            raise PlanFrozenError(
                quota_type="website", limit=1, current=5, plan="free", plan_id="free"
            )

        router.add_api_route("/__p2_q1_frozen_500", _frozen, methods=["GET"])
        return router

    router = _make_router()
    m.app.include_router(router)
    try:
        with TestClient(m.app, raise_server_exceptions=False) as client:
            resp = client.get("/__p2_q1_frozen_500")
            assert resp.status_code == 403, (
                f"冻结态不得 500（契约 handler 必须接住），实际 {resp.status_code}"
            )
            body = resp.json()
            assert body.get("error_code") == "PLAN_FREEZED", f"error_code：{body}"
            assert isinstance(body.get("data"), dict), f"顶层 data 缺失：{body}"
    finally:
        m.app.router.routes[:] = [
            r for r in m.app.router.routes
            if getattr(r, "path", "") != "/__p2_q1_frozen_500"
        ]