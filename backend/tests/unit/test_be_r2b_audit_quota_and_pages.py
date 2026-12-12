"""BE-R2b / B-S5：网站审计「额度重置时间明示」+「页数校验与执行口径一致」。

走查现象（2026-12-09 / 复验 2026-12-10）：
    1. 免费版月额度用完时只提示「额度已用完」，**没有重置时间**；
    2. 最大页面数填 5 被标 [invalid]，但按钮又能点 —— 校验自相矛盾。

已排除项（卡体）：`quota_engine.get_usage()` 早已返回 `reset_at`（UTC 下月 1 日），
所以缺陷不在引擎，而在**接口没把它带出去**。

本文件验收的三件事：
    A. 429 响应体与文案都携带具体重置日期（data.reset_at 非空且文案含该日期）；
    B. 页数上限在「声明 = 执行」两侧一致：schema 允许的 1..500 就是执行层接受的
       范围，且请求的 max_pages 必须真正传到执行层（此前后台任务丢参数 → 填 5
       实际按默认 50 跑）；
    C. 前端表单声明区间（1..500）与后端一致（防「前端说 invalid 而接口接受」）。
"""
import asyncio
from datetime import date

import pytest

from backend.core.exceptions import QuotaExceededError
from backend.routers.website_audit import WebsiteAuditStartRequest, run_audit_task
from backend.services.quota_engine import get_quota_engine
from backend.core.month_window import utc_next_month_first

import backend.main as main_module


# =============================================================================
# A. 额度用尽时必须明示重置时间
# =============================================================================

@pytest.mark.asyncio
async def test_429_payload_carries_reset_at():
    """429 响应体 data.reset_at 必须是具体日期（不是空串、不是占位）。"""
    exc = QuotaExceededError(
        quota_type="website_audit", limit=1, current=1, plan="free", plan_id="free"
    )
    response = await main_module.quota_exceeded_handler(None, exc)
    import json

    body = json.loads(response.body.decode("utf-8"))

    assert response.status_code == 429
    reset_at = body["data"]["reset_at"]
    assert reset_at, "data.reset_at 不得为空（B-S5：额度用尽必须明示重置时间）"
    # 必须是可解析的 ISO 日期，且落在未来
    parsed = date.fromisoformat(reset_at)
    assert parsed > date.today()


@pytest.mark.asyncio
async def test_429_message_states_the_same_reset_date():
    """文案里的日期必须与 data.reset_at 是同一个（不得写死「下月1日」）。"""
    exc = QuotaExceededError(
        quota_type="website_audit", limit=1, current=1, plan="free", plan_id="free",
        reset_at="2026-11-01",
    )
    response = await main_module.quota_exceeded_handler(None, exc)
    import json

    body = json.loads(response.body.decode("utf-8"))

    assert body["data"]["reset_at"] == "2026-11-01"
    assert "2026-11-01" in body["message"], body["message"]


def test_quota_engine_reset_at_matches_month_window():
    """引擎给出的 reset_at 与 quota_engine._get_reset_date() 同源（UTC 自然月）。"""
    engine = get_quota_engine()
    expected = utc_next_month_first()
    usage = asyncio.run(engine.get_usage(subject="user:34", plan="free", feature="website_audit"))

    assert usage["reset_at"] == date(expected.year, expected.month, expected.day).isoformat()


# =============================================================================
# B. 页数：声明区间 == 执行区间
# =============================================================================

def test_max_pages_schema_accepts_5():
    """填 5 必须被 schema 接受（走查：填 5 却标 [invalid]）。"""
    request = WebsiteAuditStartRequest(url="https://example.com", max_pages=5)
    assert request.max_pages == 5


@pytest.mark.parametrize("value", [1, 5, 50, 500])
def test_max_pages_upper_bound_matches_execution(value):
    """schema 允许的边界值必须都能构造成功（1..500）。"""
    assert WebsiteAuditStartRequest(url="https://example.com", max_pages=value).max_pages == value


@pytest.mark.parametrize("value", [0, -1, 501])
def test_max_pages_out_of_range_rejected(value):
    """越界值必须在 schema 层被拒（422），不留「接受但执行不认」的口子。"""
    with pytest.raises(Exception):
        WebsiteAuditStartRequest(url="https://example.com", max_pages=value)


def test_request_max_pages_reaches_execution_layer(monkeypatch):
    """请求的 max_pages 必须真正透传到 service.start_audit（不得回落默认 50）。

    这是「校验与执行口径一致」的核心：此前后台任务不带 max_pages，
    填 5 时接口按 5 记账、实际却按 50 爬。
    """
    import backend.routers.website_audit as router_module

    captured = {}

    class _FakeService:
        async def start_audit(self, db, report_id, max_pages=50, progress_callback=None):
            captured["max_pages"] = max_pages
            captured["report_id"] = report_id
            return {"status": "completed"}

    class _FakeDB:
        def rollback(self):
            pass

        def query(self, *args, **kwargs):
            class _Q:
                def filter(self, *a, **k):
                    return self

                def first(self):
                    return None

            return _Q()

        def close(self):
            pass

    monkeypatch.setattr(router_module, "WebsiteAuditService", _FakeService)
    import backend.core.database as db_module

    monkeypatch.setattr(db_module, "SessionLocal", lambda: _FakeDB())

    run_audit_task(7, 5)

    assert captured["report_id"] == 7
    assert captured["max_pages"] == 5, "后台任务必须使用请求值，不得回落默认 50"


def test_start_endpoint_passes_max_pages_to_background_task():
    """路由层：start_audit 必须把 request.max_pages 交给后台任务。"""
    import inspect

    import backend.routers.website_audit as router_module

    source = inspect.getsource(router_module.start_audit)
    assert "background_tasks.add_task(run_audit_task, report.id, request.max_pages)" in source, (
        "start_audit 必须把请求的 max_pages 透传给 run_audit_task"
    )


# =============================================================================
# C. 前端表单声明区间与后端一致（防「前端说 invalid 而接口接受」）
# =============================================================================

def test_frontend_page_range_matches_backend():
    """WebsiteAudit.vue 的 1..500 与后端 schema 的 1..500 必须一致。"""
    import os
    import re

    vue = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
        "frontend", "src", "views", "WebsiteAudit", "WebsiteAudit.vue",
    )
    if not os.path.exists(vue):
        pytest.skip("前端目录不在本 worktree（后端单仓检出）")

    with open(vue, encoding="utf-8") as handle:
        source = handle.read()

    assert re.search(r':min="1"', source), "前端最小页数应为 1（与后端 ge=1 一致）"
    assert re.search(r':max="500"', source), "前端最大页数应为 500（与后端 le=500 一致）"
    # 提示文案的区间也要与后端一致
    assert "1–500" in source or "1-500" in source
