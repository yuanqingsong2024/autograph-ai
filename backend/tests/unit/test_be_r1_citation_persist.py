#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R1-5（N14）· 引用检测结果持久化：成功**或**失败都要写追踪任务与历史。

**根因（N14）**：修复前 `/api/v1/citation/check` 端点连 db 都没注入，检测完什么
都不写 ⇒ Perplexity 报错检测做完后「追踪任务」仍「暂无数据 共 0 条」，
与「检测完成」自相矛盾。

**变异鉴别力（变异了什么 → 哪条用例打红 → 还原后转绿）**
- 变异 A：删掉 `_persist_check_results` 里的 `db.commit()`（只 add 不提交）
  → `test_success_writes_track_and_history` 打红（重读 0 行）→ 还原转绿。
- 变异 B：删掉 `if result.error_message:` 分支（失败不落库）
  → `test_failure_writes_track_with_reason` 打红 → 还原转绿。
- 变异 C：把幂等口径改成每次新建 CitationTrack（去掉 user+platform+content_hash 查询）
  → `test_repeated_check_reuses_same_track` 打红（同内容检测出多条任务）→ 还原转绿。

测试卫生：SQLite 内存库，独占 id 段 997_703_xxx。
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base, CitationHistory, CitationTrack
from backend.routers.citation_tracker import CitationCheckRequest, _persist_check_results
from backend.services.citation_tracker_service import CitationResult

USER_ID = 997_703_001


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [CitationTrack.__table__, CitationHistory.__table__]
    Base.metadata.create_all(engine, tables=tables)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    # 自证清理：本用例不污染其他库（内存库随 engine.dispose 消失，这里只做断言兜底）
    session.query(CitationHistory).delete()
    session.query(CitationTrack).delete()
    session.commit()
    session.close()
    engine.dispose()


def _cited_result() -> CitationResult:
    return CitationResult(
        platform="perplexity",
        platform_name="Perplexity",
        was_cited=True,
        citation_url="https://example.com/post",
        citation_snippet="Autograph 是一个 AI 写作助手",
        citation_position=2,
        citation_relevance=0.87,
        search_query="autograph 是什么",
        scanned_at="2026-12-12T00:00:00",
    )


def _failed_result() -> CitationResult:
    return CitationResult(
        platform="perplexity",
        platform_name="Perplexity",
        was_cited=False,
        search_query="autograph 是什么",
        scanned_at="2026-12-12T00:00:00",
        error_message="Jina 鉴权失败，请检查 API Key 是否有效",
    )


def _request(content: str = "正文内容", title: str = "标题") -> CitationCheckRequest:
    return CitationCheckRequest(content=content, title=title, keywords=["autograph"])


def _persist(db, req: CitationCheckRequest, results: list) -> list:
    """按合并后的落库契约调用（N14 落库实现取 BE-R2d 版：全 kwargs）。

    BE-R1 原本是位置参数签名 `_persist_check_results(db, user_id, request, results)`，
    合并交接文档裁决「保留 BE-R2d 版落库实现」，故调用点统一改为 kwargs。
    ⛔ 断言强度不变：这里只是适配签名，行为断言（幂等 / 失败落库 / 用户隔离）照旧。
    """
    return _persist_check_results(
        db,
        user_id=USER_ID,
        content=req.content,
        title=req.title or "",
        content_url=req.content_url,
        keywords=list(req.keywords or []),
        results=results,
    )


def test_success_writes_track_and_history(db):
    """检测成功 ⇒ 追踪任务 + 历史各落一行，状态为 cited，列表不再 0 条。

    变异点：去掉 commit（只 add 不提交）⇒ 重读 0 行。
    """
    _persist(db, _request(), [_cited_result()])

    tracks = db.query(CitationTrack).filter(CitationTrack.user_id == USER_ID).all()
    assert len(tracks) == 1
    track = tracks[0]
    assert track.citation_status == "cited"
    assert track.citation_count == 1
    assert track.first_cited_at is not None
    assert track.last_cited_at is not None
    assert track.last_scan_at is not None
    assert track.scan_error is None

    history = db.query(CitationHistory).all()
    assert len(history) == 1
    assert history[0].was_cited is True
    assert history[0].citation_track_id == track.id


def test_failure_writes_track_with_reason(db):
    """检测失败同样落库，且原因可读（⛔ 不得因为「失败」就什么都不写）。

    变异点：删掉 error_message 分支 ⇒ 失败检测不留痕，列表仍 0 条。
    """
    _persist(db, _request(), [_failed_result()])

    tracks = db.query(CitationTrack).filter(CitationTrack.user_id == USER_ID).all()
    assert len(tracks) == 1
    track = tracks[0]
    assert track.citation_status == "error"
    assert track.scan_error and "鉴权失败" in track.scan_error

    history = db.query(CitationHistory).all()
    assert len(history) == 1
    assert history[0].error_message and "鉴权失败" in history[0].error_message


def test_repeated_check_reuses_same_track(db):
    """同一 user + 平台 + 同内容重复检测 ⇒ 复用同一条追踪任务并追加历史。

    变异点：去掉幂等查询 ⇒ 每次检测新增一行任务。
    """
    req = _request()
    _persist(db, req, [_cited_result()])
    _persist(db, req, [_cited_result()])

    tracks = db.query(CitationTrack).filter(CitationTrack.user_id == USER_ID).all()
    assert len(tracks) == 1, "同内容重复检测不应产生多条追踪任务"
    assert len(db.query(CitationHistory).all()) == 2, "每次检测都应追加一条历史"


def test_different_content_creates_separate_track(db):
    """内容不同 ⇒ 视为不同追踪任务（幂等口径不能把无关内容合并）。"""
    _persist(db, _request(content="内容A"), [_cited_result()])
    _persist(db, _request(content="内容B"), [_cited_result()])

    assert db.query(CitationTrack).filter(CitationTrack.user_id == USER_ID).count() == 2


def test_multi_platform_writes_one_track_per_platform(db):
    """多平台检测 ⇒ 每个平台一条追踪任务（平台统计才不会恒 0）。"""
    second = CitationResult(
        platform="doubao",
        platform_name="豆包",
        was_cited=False,
        search_query="autograph 是什么",
        scanned_at="2026-12-12T00:00:00",
    )
    _persist(db, _request(), [_cited_result(), second])

    tracks = db.query(CitationTrack).filter(CitationTrack.user_id == USER_ID).all()
    by_platform = {t.platform: t for t in tracks}
    assert set(by_platform) == {"perplexity", "doubao"}
    assert by_platform["perplexity"].citation_status == "cited"
    assert by_platform["doubao"].citation_status == "not_cited"


def test_track_is_user_scoped(db):
    """持久化必须带 user_id（跨用户不串数据）。"""
    _persist(db, _request(), [_cited_result()])
    assert db.query(CitationTrack).filter(CitationTrack.user_id == USER_ID).count() == 1
    assert db.query(CitationTrack).filter(CitationTrack.user_id == USER_ID + 1).count() == 0
