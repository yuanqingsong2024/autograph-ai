#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R1-4 · 采样运行执行器：状态推进到终态 + 失败必须带可读原因。

**根因（C-S4）**：修复前 worker 的失败分支只迁移 `status`，不写
`error_code` / `error_summary` ⇒ 运行列表显示「失败 0/1」却没有任何原因可读，
用户无法自助判断该去配什么（AI 模型 / 适配器 / 问题集）。

**变异鉴别力（变异了什么 → 哪条用例打红 → 还原后转绿）**
- 变异 A：把 `GEOSamplingRepository.update_run_status` 里的
  `if error_summary is not None: values["error_summary"] = ...` 删掉
  → `test_fail_run_persists_readable_reason` 打红（终态无原因）→ 还原转绿。
- 变异 B：把 `_fail_run` 改成直接 `service.update_run_status(..., "failed")`
  不传 error_code/error_summary → `test_no_adapter_failure_has_reason` 打红。
- 变异 C：把 `_process_run` 里「无活跃问题」分支改回只迁移状态
  → `test_no_active_questions_failure_has_reason` 打红。
- 变异 D：把 `create_result` 里的计数 UPDATE 删掉
  → `test_progress_counters_increment_per_result` 打红（进度恒 0/0）。

测试卫生：SQLite 内存库，独占 id 段 997_702_xxx；teardown 自证清理。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base
from backend.models.geo_trusted_models import (
    GEOQuestion,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.services.geo_sampling_service import GEOSamplingService
from backend.workers import geo_sampling_worker

_ID = 997_702_000


def _next_id() -> int:
    global _ID
    _ID += 1
    return _ID


@pytest.fixture()
def db():
    """SQLite 内存库，仅建本用例需要的表（避免 create_all 拉起全部 FK 依赖）。"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [
        GEOSamplingRun.__table__,
        GEOSamplingResult.__table__,
        GEOQuestion.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def _make_run(db, *, status: str = "queued", source_type: str = "model_api") -> GEOSamplingRun:
    now = datetime.now(timezone.utc)
    run = GEOSamplingRun(
        id=_next_id(),
        user_id=1,
        campaign_id=1,
        question_set_id=1,
        question_set_version=1,
        set_hash="h" * 64,
        source_type=source_type,
        sample_label=source_type,
        purpose="ad_hoc",
        status=status,
        window_start=now,
        window_end=now + timedelta(hours=1),
        config_hash="c" * 64,
        request_hash=uuid.uuid4().hex * 2,
        config_snapshot={"schema_version": 1},
        total_count=0,
        succeeded_count=0,
        failed_count=0,
        created_at=now,
        updated_at=now,
    )
    db.add(run)
    db.commit()
    return run


# ================= 1. 终态与原因必须同一次写入 =================


def test_fail_run_persists_readable_reason(db):
    """`_fail_run` 必须把 status 与可读原因**一起**落库（不是只改状态）。

    变异点：`update_run_status` 丢掉 error_code/error_summary 的写入。
    """
    run = _make_run(db, status="running")
    service = GEOSamplingService(db)

    geo_sampling_worker._fail_run(
        service,
        run,
        code="ADAPTER_NOT_CONFIGURED",
        summary="未配置 model_api 采样适配器，无法执行本次采样。请在部署配置中启用对应适配器后重试",
    )

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "failed"
    assert reloaded.completed_at is not None
    assert reloaded.error_code == "ADAPTER_NOT_CONFIGURED"
    # 原因必须非空且可读中文（不是空串、不是英文堆栈）
    assert reloaded.error_summary and reloaded.error_summary.strip()
    assert "未配置" in reloaded.error_summary
    assert "适配器" in reloaded.error_summary
    # 终态必须清掉租约，否则会继续阻塞 _any_active_run
    assert reloaded.lease_owner is None
    assert reloaded.lease_expires_at is None


def test_fail_run_never_writes_empty_reason(db):
    """调用方漏传原因时兜底成可读文案，⛔ 不得写空串（空原因 = 用户看到「失败」却不知道为什么）。"""
    run = _make_run(db, status="running")
    service = GEOSamplingService(db)

    geo_sampling_worker._fail_run(service, run, code="SAMPLING_FAILED", summary="   ")

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.error_summary
    assert reloaded.error_summary.strip()
    assert "失败" in reloaded.error_summary


def test_update_run_status_rejects_unknown_status(db):
    """终态白名单仍然生效（不得把运行写成任意字符串）。"""
    from backend.repositories.geo_sampling_repository import InvalidRunTransitionError

    run = _make_run(db, status="running")
    service = GEOSamplingService(db)
    with pytest.raises(InvalidRunTransitionError):
        service.update_run_status(1, run.id, "whatever")


# ================= 2. worker 失败分支的真实路径 =================


def test_no_adapter_failure_has_reason(db, monkeypatch):
    """适配器未注册 ⇒ 运行进 failed 终态，且原因写明「未配置哪个适配器」。

    变异点：失败分支只迁移状态、不写原因（C-S4 的「失败无原因」）。
    """

    class _EmptyRegistry:
        def get(self, _source_type):
            return None

    monkeypatch.setattr(geo_sampling_worker, "registry", _EmptyRegistry())

    run = _make_run(db, status="queued", source_type="model_api")
    service = GEOSamplingService(db)

    geo_sampling_worker._process_run(db, service, run, "worker-test-1")

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "failed"  # 不永久停留 queued
    assert reloaded.error_code == "ADAPTER_NOT_CONFIGURED"
    assert reloaded.error_summary and "未配置" in reloaded.error_summary
    assert "model_api" in reloaded.error_summary


def test_no_active_questions_failure_has_reason(db, monkeypatch):
    """有适配器但问题集无启用问题 ⇒ failed + 可读原因（提示去启用问题）。

    变异点：该分支退回「只迁移状态不写原因」。
    """

    class _StubAdapter:
        def capabilities(self):
            return {"source_type": "model_api"}

    class _StubRegistry:
        def get(self, _source_type):
            return _StubAdapter()

    monkeypatch.setattr(geo_sampling_worker, "registry", _StubRegistry())

    run = _make_run(db, status="queued", source_type="model_api")
    service = GEOSamplingService(db)

    geo_sampling_worker._process_run(db, service, run, "worker-test-2")

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "failed"
    assert reloaded.error_code == "NO_ACTIVE_QUESTIONS"
    assert reloaded.error_summary and reloaded.error_summary.strip()
    assert "问题" in reloaded.error_summary


def test_run_already_claimed_is_not_reprocessed(db, monkeypatch):
    """非 queued 运行不得被重复领取（否则会覆盖已终态的记录）。"""

    class _StubRegistry:
        def get(self, _source_type):
            return object()

    monkeypatch.setattr(geo_sampling_worker, "registry", _StubRegistry())

    run = _make_run(db, status="succeeded")
    service = GEOSamplingService(db)

    geo_sampling_worker._process_run(db, service, run, "worker-test-3")

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "succeeded"  # 未被改写
    assert reloaded.error_summary is None


# ================= 3. 列表可见进度 =================


def test_progress_counters_increment_per_result(db):
    """每落一条结果，运行的总数/成功数/失败数就前进一格（列表可见进度）。

    变异点：`create_result` 去掉计数 UPDATE ⇒ 列表恒 0/0。
    """
    from backend.repositories.geo_sampling_repository import GEOSamplingRepository

    run = _make_run(db, status="running")
    repo = GEOSamplingRepository(db)
    now = datetime.now(timezone.utc)

    def _result(qid: int, status: str) -> GEOSamplingResult:
        return GEOSamplingResult(
            user_id=1,
            run_id=run.id,
            question_id=qid,
            source_type="model_api",
            status=status,
            parser_version="1.0",
            verified_fact_correct=0,
            verified_fact_total=0,
            sampled_at=now,
            created_at=now,
        )

    repo.create_result(_result(1, "succeeded"))
    repo.create_result(_result(2, "failed"))

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.total_count == 2
    assert reloaded.succeeded_count == 1
    assert reloaded.failed_count == 1
