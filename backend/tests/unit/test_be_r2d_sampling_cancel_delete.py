#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R2d · 采样运行取消/删除接口一致性（N13）。

覆盖走查两条现象：
- 取消：可取消态点取消报 409「当前采样状态不允许取消」（陈旧 UI 已落到 failed）
- 删除：失败态点删除报 **405 Method Not Allowed**（后端根本没这个端点）

**变异鉴别力（变异 → 打红 → 还原转绿）**
- 变异 A：删掉 `@router.delete("/sampling/runs/{run_id}")` 装饰器（回到基线只有 GET/POST）
  ⇒ `test_delete_failed_run_returns_200` / `test_delete_cancelled_run_removes_results`
  打红（405 Method Not Allowed）→ 还原转绿。
- 变异 B：把取消端点恢复成 `if run.status not in {"queued","running"}: return error(409, ...)`
  ⇒ `test_cancel_on_failed_run_is_not_409` / `test_cancel_on_cancelled_run_is_idempotent`
  打红（409）→ 还原转绿。
- 变异 C：删掉 `delete_run` 里的状态守卫（`if run.status not in DELETABLE_RUN_STATUSES`）
  ⇒ `test_delete_queued_run_is_409` 打红（排队中被删掉，worker 会丢失任务）→ 还原转绿。

测试卫生：SQLite 内存库，仅建本用例用到的表；独占 id 段 997_760_xxx。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import (
    GEOEvidenceAttachment,
    GEOQuestion,
    GEOQuestionSet,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.routers.geo_promotion_sampling import router
from backend.services.geo_sampling_service import get_geo_sampling_service

OWNER = 997_760_001
OTHER = 997_760_002
_ID = 997_760_100


def _next_id() -> int:
    global _ID
    _ID += 1
    return _ID


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # 全量建表：删除前置校验要查 geo_monitoring_schedules / geo_ai_trackers /
    # geo_ai_observations（引用完整性守卫），缺表会抛 OperationalError ⇒ 500。
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": OWNER, "role": "user"}
    app.state.test_session = session

    def _db():
        yield session

    app.dependency_overrides[get_db] = _db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    session.close()
    engine.dispose()


def _seed_run(session, *, status: str) -> int:
    now = datetime.now(timezone.utc)
    run_id = _next_id()
    session.add(
        GEOSamplingRun(
            id=run_id,
            user_id=OWNER,
            campaign_id=1,
            question_set_id=1,
            question_set_version=1,
            set_hash="h" * 64,
            source_type="model_api",
            sample_label="model_api",
            purpose="ad_hoc",
            status=status,
            window_start=now,
            window_end=now + timedelta(hours=1),
            config_hash=f"{run_id:064d}"[:64],
            request_hash=f"{run_id + 500000:064d}"[:64],
            config_snapshot={"schema_version": 1},
            total_count=0,
            succeeded_count=0,
            failed_count=0,
        )
    )
    session.commit()
    return run_id


def _seed_result(session, run_id: int) -> int:
    now = datetime.now(timezone.utc)
    result_id = _next_id()
    session.add(
        GEOSamplingResult(
            id=result_id,
            user_id=OWNER,
            run_id=run_id,
            question_id=_next_id(),
            source_type="model_api",
            status="failed",
            parser_version="1.0",
            sampled_at=now,
        )
    )
    session.commit()
    return result_id


# ---------------------------------------------------------------------------
# 删除（N13 405）
# ---------------------------------------------------------------------------


def test_delete_failed_run_returns_200(client):
    """失败态运行可删除：DELETE 返回 200（⛔ 不得 405），且行真的消失。"""
    session = client.app.state.test_session
    run_id = _seed_run(session, status="failed")

    resp = client.delete(f"/sampling/runs/{run_id}")

    assert resp.status_code == 200, resp.text
    assert resp.json()["success"] is True
    assert session.query(GEOSamplingRun).filter(GEOSamplingRun.id == run_id).first() is None
    # 列表不再包含它
    listed = client.get("/sampling/runs").json()["data"]["items"]
    assert all(item["id"] != run_id for item in listed)


def test_delete_cancelled_run_removes_results(client):
    """删除终态运行必须连带清掉从属结果（否则留下孤儿行）。"""
    session = client.app.state.test_session
    run_id = _seed_run(session, status="cancelled")
    result_id = _seed_result(session, run_id)

    resp = client.delete(f"/sampling/runs/{run_id}")

    assert resp.status_code == 200, resp.text
    assert session.query(GEOSamplingResult).filter(GEOSamplingResult.id == result_id).first() is None


@pytest.mark.parametrize("status", ["queued", "running"])
def test_delete_in_flight_run_is_409(client, status):
    """排队中/执行中的运行不可删除：409 + 可读原因（状态确实不允许）。"""
    session = client.app.state.test_session
    run_id = _seed_run(session, status=status)

    resp = client.delete(f"/sampling/runs/{run_id}")

    assert resp.status_code == 409, resp.text
    body = resp.json()
    assert body["success"] is False
    assert "不允许删除" in body["message"]
    # 运行仍在
    assert session.query(GEOSamplingRun).filter(GEOSamplingRun.id == run_id).first() is not None


def test_delete_missing_run_is_404(client):
    resp = client.delete("/sampling/runs/999999999")
    assert resp.status_code == 404, resp.text


# ---------------------------------------------------------------------------
# 取消（N13 409）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", ["queued", "running"])
def test_cancel_on_cancellable_run_succeeds(client, status):
    """可取消态点取消成功（⛔ 不得误报 409）。"""
    session = client.app.state.test_session
    run_id = _seed_run(session, status=status)

    resp = client.post(f"/sampling/runs/{run_id}/cancel", json={"reason": "用户取消"})

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["data"]["status"] == "cancelled"
    assert body["data"]["id"] == run_id


@pytest.mark.parametrize("status", ["failed", "succeeded", "partial_failed"])
def test_cancel_on_finished_run_is_not_409(client, status):
    """已结束的运行点取消**不得**报 409：返回 200 + 当前真实状态 + 可读原因。

    走查现象正是「陈旧 UI 显示排队中，点取消报 409」—— 根因是运行早已终态。
    """
    session = client.app.state.test_session
    run_id = _seed_run(session, status=status)

    resp = client.post(f"/sampling/runs/{run_id}/cancel", json={})

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["success"] is True
    assert body["data"]["status"] == status  # 返回真实状态，供前端刷新
    assert "无需取消" in body["message"]


def test_cancel_on_cancelled_run_is_idempotent(client):
    """重复取消幂等：仍是 cancelled，200。"""
    session = client.app.state.test_session
    run_id = _seed_run(session, status="cancelled")

    resp = client.post(f"/sampling/runs/{run_id}/cancel", json={})

    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["status"] == "cancelled"


def test_cancel_missing_run_is_404(client):
    resp = client.post("/sampling/runs/999999999/cancel", json={})
    assert resp.status_code == 404, resp.text


@pytest.mark.parametrize("status", ["queued", "running", "succeeded", "expired"])
def test_reports_protect_only_referenced_runs(client, status):
    from backend.models.geo_trusted_models import GEOReportJob

    session = client.app.state.test_session
    target = _seed_run(session, status="succeeded")
    other = _seed_run(session, status="succeeded")
    session.add(GEOReportJob(user_id=OWNER, campaign_id=1, request_hash="a" * 64,
                             run_ids=[target], status=status, format="csv"))
    session.commit()
    assert client.delete(f"/sampling/runs/{other}").status_code == 200
    response = client.delete(f"/sampling/runs/{target}")
    assert response.status_code == 409 and "报告" in response.text
    assert session.get(GEOSamplingRun, target)


def test_existing_retest_protects_baseline(client):
    session = client.app.state.test_session
    before = _seed_run(session, status="succeeded")
    after = _seed_run(session, status="succeeded")
    session.get(GEOSamplingRun, after).config_snapshot = {"baseline_run_id": before}
    session.commit()
    assert client.delete(f"/sampling/runs/{before}").status_code == 409
