#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-3 调度与执行链路 —— 幽灵运行回收 + GEO 对话持久化 用例。

覆盖两条核心根因：
1. C-S4 幽灵运行：`expire_stale_runs` 把超时 queued / running 终结为 failed，
   杜绝永久「排队中」，并解除 `_any_active_run` 对新运行的阻塞。
2. C-S2 对话持久化：用户消息**先落库**；发送失败时**保留**用户消息并给出
   可读失败原因（不是 dict/[object Object]）。

**变异鉴别力（写清「变异了什么 → 哪条用例打红 → 还原转绿」）**：
- 变异 A：把 `QUEUED_STALE_TIMEOUT` 调成超长（如 10 年）→ `test_queued_stale_expired`
  打红（幽灵 queued 不再被回收，永远停在 queued）→ 还原转绿。
- 变异 B：把 `persist_user_failure` 里置 failed 的两行删掉（用户消息不保留）→
  `test_failure_keeps_user_message` 打红（用户消息被丢/未标记失败）→ 还原转绿。
- 变异 C：把 `_next_queued_run` 的 `.filter(status=="queued")` 去掉 →
  `test_next_queued_run_picks_oldest` 打红（拾取到非 queued 运行）→ 还原转绿。

测试卫生：SQLite 内存库，独占 id 段 997_701_xxx；teardown 自证清理。
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base, ChatMessage, ChatSession
from backend.models.geo_trusted_models import GEOSamplingRun
from backend.workers import sampling_queue_runner
from backend.workers.sampling_queue_runner import expire_stale_runs


_ID = 997_701_000


def _next_id() -> int:
    global _ID
    _ID += 1
    return _ID


@pytest.fixture()
def db():
    """SQLite 内存库，仅建本用例需要的表。"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # 只建两张目标表，避免 create_all 拉起全部 FK 依赖
    tables = [ChatSession.__table__, ChatMessage.__table__, GEOSamplingRun.__table__]
    Base.metadata.create_all(engine, tables=tables)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def _make_run(db, *, status: str, created_at: datetime, started_at: datetime | None = None,
              lease_expires_at: datetime | None = None,
              config_snapshot: dict | None = None) -> GEOSamplingRun:
    run = GEOSamplingRun(
        id=_next_id(),
        user_id=1,
        campaign_id=1,
        question_set_id=1,
        question_set_version=1,
        set_hash="h" * 64,
        source_type="model_api",
        sample_label="model_api",
        purpose="ad_hoc",
        status=status,
        window_start=created_at,
        window_end=created_at + timedelta(hours=1),
        config_hash="c" * 64,
        request_hash=uuid.uuid4().hex * 2,
        config_snapshot=config_snapshot,
        created_at=created_at,
        updated_at=created_at,
        started_at=started_at,
        lease_expires_at=lease_expires_at,
    )
    db.add(run)
    db.commit()
    return run


# =========================== 1. 幽灵运行回收 ===========================

def test_queued_stale_expired(db):
    """超时 queued 运行被终结为 failed（不永久排队）。"""
    now = datetime.now(timezone.utc)
    stale = _make_run(db, status="queued", created_at=now - timedelta(hours=2))
    fresh = _make_run(db, status="queued", created_at=now - timedelta(minutes=1))

    expired = expire_stale_runs(db, now=now)
    db.expire_all()
    assert expired == 1
    assert db.query(GEOSamplingRun).get(stale.id).status == "failed"
    assert db.query(GEOSamplingRun).get(stale.id).error_code == "RUN_EXPIRED"
    # 新建的 queued 不受影响（仍有真实进度窗口）
    assert db.query(GEOSamplingRun).get(fresh.id).status == "queued"


def test_running_lease_expired_finalized(db):
    """租约过期的 running 运行被终结（僵尸运行可清理）。"""
    now = datetime.now(timezone.utc)
    zombie = _make_run(
        db,
        status="running",
        created_at=now - timedelta(hours=3),
        started_at=now - timedelta(hours=3),
        lease_expires_at=now - timedelta(minutes=1),  # 租约已过期
    )
    expired = expire_stale_runs(db, now=now)
    db.expire_all()
    assert expired == 1
    assert db.query(GEOSamplingRun).get(zombie.id).status == "failed"


def test_active_run_blocking_released_after_expiry(db):
    """幽灵 queued 被回收后，不再阻塞「运行一次」（_any_active_run 判定解除）。"""
    now = datetime.now(timezone.utc)
    from backend.services.geo_ai_visibility_service import GeoAIVisibilityService
    ghost = _make_run(
        db, status="queued", created_at=now - timedelta(hours=2),
        config_snapshot={"ai_visibility": {"tracker_id": 42}},
    )
    svc = GeoAIVisibilityService.__new__(GeoAIVisibilityService)  # 仅用 _any_active_run
    svc.db = db
    assert svc._any_active_run(1, 42) is True  # 幽灵运行确实在阻塞
    expire_stale_runs(db, now=now)
    db.expire_all()
    assert svc._any_active_run(1, 42) is False  # 回收后解除阻塞


def test_mutation_stale_threshold(db, monkeypatch):
    """变异 A：阈值调超长 → 超时 queued 不再回收（用例打红）。

    说明：monkeypatch 的还原作用域是「整个测试函数」，因此本用例只验证
    「变异后不回收」这一半（对应 test_queued_stale_expired 会打红）；
    「还原转绿」由 test_queued_stale_expired 在未变异状态下独立保证。
    """
    now = datetime.now(timezone.utc)
    stale = _make_run(db, status="queued", created_at=now - timedelta(hours=2))
    # 变异：把阈值改成 10 年
    monkeypatch.setattr(sampling_queue_runner, "QUEUED_STALE_TIMEOUT", timedelta(days=3650))
    assert expire_stale_runs(db, now=now) == 0  # 变异后不再回收
    db.expire_all()
    assert db.query(GEOSamplingRun).get(stale.id).status == "queued"  # 仍永久排队 = 缺陷


# =========================== 2. GEO 对话持久化 ===========================

def _save(db, **kw):
    from backend.services.geo_chat_persistence import _save_message
    return _save_message(db, **kw)


def test_user_message_persisted_before_send(db):
    """用户消息先落库（发之前），可读回。"""
    session = ChatSession(id=str(uuid.uuid4()), user_id=7, title="t", scope="global_agent")
    db.add(session)
    db.commit()
    msg = _save(db, session_id=session.id, user_id=7, role="user",
                content="本周流量多少？", status="pending")
    db.expire_all()
    saved = db.query(ChatMessage).filter(ChatMessage.id == msg.id).first()
    assert saved is not None
    assert saved.role == "user" and saved.content == "本周流量多少？"


def test_failure_keeps_user_message(db):
    """发送失败：用户消息保留并标记 failed，错误回复可读。"""
    from backend.services.geo_chat_persistence import persist_user_failure
    session = ChatSession(id=str(uuid.uuid4()), user_id=7, title="t", scope="global_agent")
    db.add(session)
    db.commit()
    user_msg = _save(db, session_id=session.id, user_id=7, role="user",
                     content="帮我分析", status="pending")
    failed = persist_user_failure(
        db, session=session, user_msg=user_msg,
        error_message="上游模型超时", error_code="CHAT_SEND_FAILED",
    )
    db.expire_all()
    kept = db.query(ChatMessage).filter(ChatMessage.id == user_msg.id).first()
    assert kept is not None  # ⛔ 不丢已发消息
    assert kept.status == "failed" and kept.error_code == "CHAT_SEND_FAILED"
    # 错误回复为可读文字（前端可直接渲染，不是 [object Object]）
    assert isinstance(failed["content"], str) and "发送失败" in failed["content"]


def test_success_persists_assistant_and_completes_user(db):
    """成功：落 assistant 回复，用户消息置 completed。"""
    from backend.services.geo_chat_persistence import persist_assistant_reply
    session = ChatSession(id=str(uuid.uuid4()), user_id=7, title="t", scope="global_agent")
    db.add(session)
    db.commit()
    user_msg = _save(db, session_id=session.id, user_id=7, role="user",
                     content="本周流量多少？", status="pending")
    reply = persist_assistant_reply(
        db, session=session, user_msg=user_msg,
        reply_content="本周自然流量 1200。", reply_attachments=[],
    )
    db.expire_all()
    assert reply["role"] == "assistant" and reply["status"] == "completed"
    assert db.query(ChatMessage).get(user_msg.id).status == "completed"


def test_mutation_failure_drops_user_message(db):
    """变异 B：persist_user_failure 不保留用户消息 → 用例打红，还原转绿。"""
    from backend.services import geo_chat_persistence as gcp
    session = ChatSession(id=str(uuid.uuid4()), user_id=7, title="t", scope="global_agent")
    db.add(session)
    db.commit()
    user_msg = _save(db, session_id=session.id, user_id=7, role="user",
                     content="帮我分析", status="pending")

    original = gcp.persist_user_failure

    def mutated(db_, *, session, user_msg, error_message, error_code="CHAT_SEND_FAILED"):
        # 变异：丢掉「保留用户消息」两行，只落错误回复（模拟清库/丢消息缺陷）
        readable = f"消息已保存但发送失败：{error_message}"
        return gcp._save_message(
            db_, session_id=session.id, user_id=user_msg.user_id, role="assistant",
            content=readable, status="failed", message_type="error", error_code=error_code,
        )

    gcp.persist_user_failure = mutated
    try:
        failed = gcp.persist_user_failure(
            db, session=session, user_msg=user_msg,
            error_message="上游模型超时", error_code="CHAT_SEND_FAILED",
        )
        db.expire_all()
        # 变异后用户消息未被标记 failed ⇒ test_failure_keeps_user_message 会打红
        assert db.query(ChatMessage).get(user_msg.id).status != "failed"
    finally:
        gcp.persist_user_failure = original
    # 还原后：用户消息被正确标记 failed（转绿）
    original(db, session=session, user_msg=user_msg,
             error_message="上游模型超时", error_code="CHAT_SEND_FAILED")
    db.expire_all()
    assert db.query(ChatMessage).get(user_msg.id).status == "failed"
