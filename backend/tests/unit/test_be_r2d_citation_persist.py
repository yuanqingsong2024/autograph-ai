#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R2d · 引用追踪检测结果持久化（N14）。

走查现象：Perplexity 检测做完（报错），切到「追踪任务」仍「暂无数据 共 0 条」。

根因（实测定位）：`POST /api/v1/citation/check` **全程不写库** —— 只 return
BaseResponse，既无 `db` 依赖也无 `CitationTrack` / `CitationHistory` 写入；
只有 `/track` 与 `/tracks/{id}/rescan` 才写库。⇒ 检测做完，追踪任务仍是 0 条。

验收要求：**每次检测（成功或失败）都写入「追踪任务」与平台统计**。

**变异鉴别力（变异 → 打红 → 还原转绿）**
- 变异 A：删掉 `check_citation` 单平台分支里的 `_persist_check_results_safely(...)`
  调用 ⇒ `test_check_success_persists_track_and_history` /
  `test_tracks_list_not_empty_after_check` 打红（追踪任务 0 条）→ 还原转绿。
- 变异 B：把 `_status_for_result` 改回「有 error_message 就 return None」
  （即失败不落库）⇒ `test_check_failure_still_persists_error_track` 打红
  （失败检测没有留下记录）→ 还原转绿。
- 变异 C：`_persist_check_results` 去掉 `db.add(CitationHistory(...))`
  ⇒ `test_check_success_persists_track_and_history` 打红（历史为空）→ 还原转绿。

测试卫生：SQLite 内存库（全量建表），独占 user_id 段 997_761_xxx，不触网。
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, CitationHistory, CitationTrack
from backend.routers import citation_tracker as citation_router
from backend.services.citation_tracker_service import CitationResult, CitationTracker

OWNER = 997_761_001


class _FakeQuota:
    """配额依赖替身：只提供端点读取的档位字段（不触网、不扣费）。"""

    def __init__(self, plan: str) -> None:
        self.subject = SimpleNamespace(plan=plan, key=f"user:{OWNER}")


def _quota_override(plan: str):
    return lambda: _FakeQuota(plan)


@pytest.fixture()
def make_client(monkeypatch):
    """构造一个只挂 citation 路由的 app；档位可指定。"""

    def _build(plan: str = "free"):
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()

        app = FastAPI()
        app.include_router(citation_router.router)
        app.dependency_overrides[get_current_user] = lambda: {"id": OWNER, "role": "user"}

        def _db():
            yield session

        app.dependency_overrides[get_db] = _db

        # 配额依赖是 require_quota(...) 生成的闭包：按路由 dependant 里的真实
        # call 对象注册覆盖（直接调 require_quota(...) 会造出另一个函数对象，不匹配）。
        check_route = next(
            r for r in citation_router.router.routes
            if getattr(r, "path", "") == "/api/v1/citation/check"
        )
        for dep in check_route.dependant.dependencies:
            if dep.call is not None and dep.name == "quota":
                app.dependency_overrides[dep.call] = _quota_override(plan)
                break
        else:  # pragma: no cover - 依赖结构变了要立刻发现
            raise AssertionError("未在 /citation/check 上找到 quota 依赖")

        client = TestClient(app, raise_server_exceptions=False)
        client.app.state.test_session = session
        client.app.state.test_engine = engine
        return client

    yield _build


def _stub_check(monkeypatch, *, was_cited: bool, error_message: str | None):
    """把上游 Jina 检测替换成固定结果（只替换外部 IO，不动落库逻辑）。"""

    async def fake(self, content, title="", platform="doubao", keywords=None):
        return CitationResult(
            platform=platform,
            platform_name=CitationTracker().resolve_platform_config(platform)["name"],
            was_cited=was_cited,
            citation_url="https://example.com/post" if was_cited else None,
            citation_snippet="引用片段" if was_cited else None,
            citation_position=1 if was_cited else None,
            citation_relevance=0.9 if was_cited else None,
            search_query="示例关键词",
            scanned_at="2026-12-12T00:00:00",
            error_message=error_message,
        )

    monkeypatch.setattr(CitationTracker, "check_citation", fake)


def test_check_success_persists_track_and_history(make_client, monkeypatch):
    """检测成功 ⇒ 追踪任务 1 条 + 历史 1 条，且字段来自真实检测结果。"""
    _stub_check(monkeypatch, was_cited=True, error_message=None)
    client = make_client("free")
    session = client.app.state.test_session

    resp = client.post(
        "/api/v1/citation/check",
        json={"content": "这是一段用于引用检测的正文内容。", "title": "N14 标题", "platform": "perplexity"},
    )

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["success"] is True
    assert len(body["data"]["persisted_tracks"]) == 1
    assert body["data"]["persist_error"] is None

    tracks = session.query(CitationTrack).filter(CitationTrack.user_id == OWNER).all()
    assert len(tracks) == 1
    assert tracks[0].platform == "perplexity"
    assert tracks[0].citation_status == "cited"
    assert tracks[0].citation_url == "https://example.com/post"
    assert tracks[0].last_scan_at is not None

    history = session.query(CitationHistory).all()
    assert len(history) == 1
    assert history[0].was_cited is True
    assert history[0].platform == "perplexity"


def test_check_failure_still_persists_error_track(make_client, monkeypatch):
    """检测失败（Jina 401 / 上游异常）同样落库：citation_status=error + scan_error。"""
    _stub_check(
        monkeypatch,
        was_cited=False,
        error_message="Jina API error: 401 Unauthorized",
    )
    client = make_client("free")
    session = client.app.state.test_session

    resp = client.post(
        "/api/v1/citation/check",
        json={"content": "失败的检测也必须留下记录。", "platform": "perplexity"},
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["persisted_tracks"][0]["citation_status"] == "error"

    track = session.query(CitationTrack).filter(CitationTrack.user_id == OWNER).one()
    assert track.citation_status == "error"
    assert "401" in (track.scan_error or "")

    history = session.query(CitationHistory).one()
    assert history.error_message and "401" in history.error_message
    assert history.was_cited is False


def test_tracks_list_not_empty_after_check(make_client, monkeypatch):
    """检测后「追踪任务」列表不再是「共 0 条」。"""
    _stub_check(monkeypatch, was_cited=False, error_message="上游超时")
    client = make_client("free")

    client.post(
        "/api/v1/citation/check",
        json={"content": "检测完成后列表必须有数据。", "platform": "perplexity"},
    )
    listed = client.get("/api/v1/citation/tracks")

    assert listed.status_code == 200, listed.text
    data = listed.json()["data"]
    assert data["total"] >= 1
    assert len(data["tracks"]) >= 1


def test_repeat_check_upserts_track_but_appends_history(make_client, monkeypatch):
    """同内容重复检测：追踪任务复用（不重复建行），历史逐次追加。"""
    client = make_client("free")
    payload = {"content": "同一段内容重复检测。", "platform": "perplexity"}

    _stub_check(monkeypatch, was_cited=False, error_message=None)
    client.post("/api/v1/citation/check", json=payload)
    _stub_check(monkeypatch, was_cited=True, error_message=None)
    client.post("/api/v1/citation/check", json=payload)

    session = client.app.state.test_session
    tracks = session.query(CitationTrack).filter(CitationTrack.user_id == OWNER).all()
    assert len(tracks) == 1
    assert tracks[0].citation_status == "cited"  # 状态被最新一次检测更新
    assert session.query(CitationHistory).count() == 2


def test_multi_platform_check_persists_every_platform(make_client, monkeypatch):
    """付费档多平台：每个平台各写一条追踪任务（逐平台统计）。"""

    async def fake_scan(self, content, title="", keywords=None, platform_ids=None):
        return [
            CitationResult(
                platform=pid,
                platform_name=CitationTracker().resolve_platform_config(pid)["name"],
                was_cited=(pid == "kimi"),
                search_query="示例关键词",
                scanned_at="2026-12-12T00:00:00",
                error_message=None if pid == "kimi" else "Jina API error: 429",
            )
            for pid in platform_ids
        ]

    monkeypatch.setattr(CitationTracker, "scan_platforms", fake_scan)
    client = make_client("pro")
    session = client.app.state.test_session

    resp = client.post(
        "/api/v1/citation/check",
        json={
            "content": "多平台检测落库。",
            "platforms": ["perplexity", "kimi", "doubao"],
        },
    )

    assert resp.status_code == 200, resp.text
    persisted = resp.json()["data"]["persisted_tracks"]
    assert {p["platform"] for p in persisted} == {"perplexity", "kimi", "doubao"}
    statuses = {p["platform"]: p["citation_status"] for p in persisted}
    assert statuses["kimi"] == "cited"
    assert statuses["perplexity"] == "error"

    tracks = session.query(CitationTrack).filter(CitationTrack.user_id == OWNER).all()
    assert len(tracks) == 3
    assert session.query(CitationHistory).count() == 3


def test_persist_failure_does_not_turn_result_into_500(make_client, monkeypatch):
    """落库失败不得把「检测已完成」变成 500，也不得静默吞掉（data.persist_error 回传）。"""
    _stub_check(monkeypatch, was_cited=True, error_message=None)

    def boom(*args, **kwargs):
        raise RuntimeError("模拟落库故障")

    monkeypatch.setattr(citation_router, "_persist_check_results", boom)
    client = make_client("free")

    resp = client.post(
        "/api/v1/citation/check",
        json={"content": "落库故障不得吞掉检测结果。", "platform": "perplexity"},
    )

    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["was_cited"] is True
    assert data["persist_error"] and "RuntimeError" in data["persist_error"]
