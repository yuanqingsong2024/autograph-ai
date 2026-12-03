#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
R7 · 数据库健康探测回归测试（任务 t_4e1c2dae）

根因：`check_database_health()` 在 SQLAlchemy 2.0 下执行裸字符串 SQL
（`conn.execute("SELECT 1")`）必然抛 `Not an executable object: 'SELECT 1'`，
导致 `/api/v1/monitoring/health` 的 `services.database.status` 恒为 unhealthy，
与数据库实际是否可用无关（而 `/api/health` 同时报 connected ⇒ 两处矛盾）。

本文件守护两条验收口径：
① 数据库可用 ⇒ database.status == "healthy"，error 为 None；
② 数据库不可用 ⇒ status == "unhealthy"，且 error **不含**探测器自身错误
   （"Not an executable object"）——即区分「服务真故障」与「探测代码坏了」。

落点策略：独立 FastAPI app + dependency_overrides[get_current_user]（对齐
test_p2_q3_batch1_auth.py），并 patch 探测用的 engine，隔离真实 DB。
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from backend.middleware.auth_middleware import get_current_user
from backend.routers import monitoring


def _build_client() -> TestClient:
    """构造独立 app（不依赖 conftest autouse override），登录态注入假用户。"""
    app = FastAPI()
    app.include_router(monitoring.router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "r7-tester"}
    return TestClient(app)


@pytest.fixture
def client():
    return _build_client()


# ---------------------------------------------------------------------------
# 探测函数级：直接断言 check_database_health 的返回
# ---------------------------------------------------------------------------

def test_probe_returns_healthy_on_real_engine():
    """数据库真实可用 ⇒ (True, None)。用内存 SQLite 真连一次。"""
    eng = create_engine("sqlite:///:memory:", poolclass=NullPool)
    original = monitoring.engine
    try:
        monitoring.engine = eng
        healthy, err = monitoring.check_database_health()
        assert healthy is True
        assert err is None
    finally:
        monitoring.engine = original
        eng.dispose()


def test_probe_does_not_emit_bare_string_sql():
    """守护根因：探测必须用 text() 包装，不得回退裸字符串。

    用一个「拒绝裸字符串」的哨兵连接包装真实引擎：若探测回退到
    conn.execute("SELECT 1")（裸 str），哨兵会抛出可识别错误 ⇒ 本用例红。
    """
    real = create_engine("sqlite:///:memory:", poolclass=NullPool)

    class _SentinelConn:
        def __init__(self, conn):
            self._conn = conn

        def execute(self, statement, *args, **kwargs):
            if isinstance(statement, str):
                raise AssertionError(
                    f"探测器执行了裸字符串 SQL（应为 text() 包装）: {statement!r}"
                )
            return self._conn.execute(statement, *args, **kwargs)

        def __enter__(self):
            self._conn.__enter__()
            return self

        def __exit__(self, *a):
            return self._conn.__exit__(*a)

    class _SentinelEngine:
        def connect(self):
            return _SentinelConn(real.connect())

        def dispose(self):
            real.dispose()

    original = monitoring.engine
    try:
        monitoring.engine = _SentinelEngine()
        healthy, err = monitoring.check_database_health()
        assert healthy is True, f"探测应成功，实际 err={err}"
        assert err is None
    finally:
        monitoring.engine = original
        real.dispose()


# ---------------------------------------------------------------------------
# 端点级：/api/v1/monitoring/health 的 services.database
# ---------------------------------------------------------------------------

def test_endpoint_database_healthy_when_db_up(client, monkeypatch):
    """数据库可用 ⇒ services.database.status == healthy 且无 error。"""
    eng = create_engine("sqlite:///:memory:", poolclass=NullPool)
    monkeypatch.setattr(monitoring, "engine", eng)
    try:
        resp = client.get("/api/v1/monitoring/health")
        assert resp.status_code == 200
        db = resp.json()["services"]["database"]
        assert db["status"] == "healthy"
        assert db["error"] is None
        assert "Not an executable object" not in (db["error"] or "")
    finally:
        eng.dispose()


def test_endpoint_database_unhealthy_when_db_down_without_probe_bug(client, monkeypatch):
    """数据库真不通 ⇒ unhealthy，但 error 是连接故障、非探测器自身错误。

    用 connect() 必抛的假引擎，稳定模拟「数据库不可达」。关键断言：error
    不得是 "Not an executable object" 这类探测器代码错误——那意味着探测
    本身坏了，会把「代码 bug」伪装成「数据库故障」。
    """
    class _DeadEngine:
        def connect(self):
            raise ConnectionError("database is unreachable (simulated)")

        def dispose(self):
            pass

    monkeypatch.setattr(monitoring, "engine", _DeadEngine())
    resp = client.get("/api/v1/monitoring/health")
    assert resp.status_code == 200
    body = resp.json()
    db = body["services"]["database"]
    assert db["status"] == "unhealthy"
    assert "Not an executable object" not in (db["error"] or ""), (
        "error 仍是探测器自身错误 ⇒ 探测代码仍坏，未真正修复"
    )
    # 真故障时整体应降级（database 真不通 ⇒ degraded，与 R3 口径一致）
    assert body["status"] == "degraded"


def test_endpoint_no_not_executable_object_on_healthy_db(client, monkeypatch):
    """数据库正常时，全响应里不得出现 'Not an executable object'。"""
    eng = create_engine("sqlite:///:memory:", poolclass=NullPool)
    monkeypatch.setattr(monitoring, "engine", eng)
    try:
        resp = client.get("/api/v1/monitoring/health")
        assert resp.status_code == 200
        assert "Not an executable object" not in resp.text
        db = resp.json()["services"]["database"]
        assert db["status"] == "healthy"
    finally:
        eng.dispose()
