#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R1-4 · 追踪器「运行一次」+ 采样运行终态可读（C-S4）。

**根因（C-S4）** 两处，缺一不可：
1. **写入侧**：worker 的失败分支只迁移 status，不写 error_code/error_summary
   ⇒ 运行列表「失败 0/1」但没有任何原因（见 test_be_r1_sampling_executor.py）。
2. **读取侧**：`GeoAIVisibilityService._run_row`（列表行）与
   `run_response`（创建/取消响应）**根本没带 error_* 字段** ⇒ 即使 DB 里
   `error_summary` 已存着「未配置任何AI模型」，列表页也读不出来。
   这与「详情接口有原因、列表没有」的走查现象完全吻合。

**变异鉴别力（变异了什么 → 哪条用例打红 → 还原后转绿）**
- 变异 A：删掉 `_run_row` 里的 `error_code`/`error_summary` 两行
  → `test_tracker_run_list_exposes_readable_failure_reason` 打红 → 还原转绿。
- 变异 B：删掉 `run_response` 里的 error_* 两个参数
  → `test_run_response_carries_failure_reason` 打红 → 还原转绿。
- 变异 C：让 `expire_stale_runs` 只改 status 不写 error_summary
  → `test_stale_queued_run_is_terminalized_with_reason` 打红 → 还原转绿。

测试卫生：SQLite 内存库，独占 user_id 段 997_704_xxx；不触碰线上数据。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base
from backend.models.geo_trusted_models import GEOAIObservation, GEOSamplingRun
from backend.routers.geo_promotion_sampling import run_response
from backend.services.geo_ai_visibility_service import GeoAIVisibilityService
from backend.workers.sampling_queue_runner import expire_stale_runs

USER_ID = 997_704_001
TRACKER_ID = 997_704_101
_ID = 997_704_000


def _next_id() -> int:
    global _ID
    _ID += 1
    return _ID


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [GEOSamplingRun.__table__, GEOAIObservation.__table__]
    Base.metadata.create_all(engine, tables=tables)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def _make_run(
    db,
    *,
    status: str = "queued",
    error_code: str | None = None,
    error_summary: str | None = None,
    created_at: datetime | None = None,
) -> GEOSamplingRun:
    now = datetime.now(timezone.utc)
    run = GEOSamplingRun(
        id=_next_id(),
        user_id=USER_ID,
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
        config_hash="c" * 64,
        request_hash=f"{_next_id():064d}",
        config_snapshot={"schema_version": 1},
        total_count=0,
        succeeded_count=0,
        failed_count=0,
        error_code=error_code,
        error_summary=error_summary,
        created_at=created_at or now,
        updated_at=now,
    )
    db.add(run)
    db.commit()
    return run


def _make_observation(db, run: GEOSamplingRun, *, status: str, engine_name: str = "own_model_api"):
    obs = GEOAIObservation(
        user_id=USER_ID,
        tracker_id=TRACKER_ID,
        run_id=run.id,
        prompt_id=_next_id(),
        question_id=_next_id(),
        engine=engine_name,
        status=status,
    )
    db.add(obs)
    db.commit()
    return obs


def _service_with_runs(db, runs: list[GEOSamplingRun]) -> GeoAIVisibilityService:
    """构造服务实例，把 `_tracker_runs` 固定到给定运行列表。

    为什么用替换而不是建完整 tracker/prompt/question 三表：本用例要验的是
    「运行列表行是否把失败原因读出来」，与 tracker 关联关系的构造无关；
    替换后 `_run_row` 里真正的观测统计与 error_* 取值逻辑仍然被完整执行。
    """
    service = GeoAIVisibilityService(db)
    service._tracker_runs = lambda user_id, tracker_id: list(runs)  # type: ignore[assignment]
    return service


# ================= 1. 列表行必须带可读失败原因 =================


def test_tracker_run_list_exposes_readable_failure_reason(db):
    """追踪器运行列表：失败运行必须能读到「为什么失败」。

    变异点：`_run_row` 不带 error_code / error_summary ⇒ 列表只有「失败 1」。
    """
    reason = "未配置任何AI模型：请到 设置 → AI 模型 添加供应商与模型"
    run = _make_run(db, status="failed", error_code="PROVIDER_ERROR", error_summary=reason)
    _make_observation(db, run, status="failed")

    service = _service_with_runs(db, [run])
    items, total = service.list_runs(USER_ID, TRACKER_ID)

    assert total == 1
    row = items[0]
    # 进度可见（不永久 0/0）
    assert row["expected"] == 1
    assert row["failed"] == 1
    # 原因可读（⛔ 不是空串、不是英文堆栈）
    assert row["error_code"] == "PROVIDER_ERROR"
    assert row["error_summary"] and row["error_summary"].strip()
    assert "未配置" in row["error_summary"]


def test_tracker_run_list_progress_counts_are_per_observation(db):
    """列表进度来自观测行真实统计：pending/completed/failed 各自独立计数。

    变异点：把三处 sum 全部改成 len(observations) ⇒ 计数虚高，本条打红。
    """
    run = _make_run(db, status="running")
    _make_observation(db, run, status="pending")
    _make_observation(db, run, status="completed")
    _make_observation(db, run, status="failed")

    service = _service_with_runs(db, [run])
    row = service.list_runs(USER_ID, TRACKER_ID)[0][0]

    assert row["expected"] == 3
    assert row["pending"] == 1
    assert row["completed"] == 1
    assert row["failed"] == 1


def test_tracker_run_detail_and_list_agree_on_reason(db):
    """详情与列表对同一失败运行给出**同一份**原因（口径不分裂）。

    变异点：只给 detail 补 error_* 而列表不补 ⇒ 本条打红（列表侧为空）。
    """
    reason = "未配置 model_api 采样适配器，无法执行本次采样"
    run = _make_run(db, status="failed", error_code="ADAPTER_NOT_CONFIGURED", error_summary=reason)
    _make_observation(db, run, status="failed")

    service = _service_with_runs(db, [run])
    detail = service.get_run_detail(USER_ID, TRACKER_ID, run.id)
    row = service.list_runs(USER_ID, TRACKER_ID)[0][0]

    assert detail["error_summary"] == reason
    assert row["error_summary"] == reason
    assert detail["error_code"] == row["error_code"] == "ADAPTER_NOT_CONFIGURED"


# ================= 2. 创建/取消响应带失败原因 =================


def test_run_response_carries_failure_reason(db):
    """`run_response`（创建/取消响应用它）也必须带 error_*，否则前端拿到「失败」无原因。

    变异点：`run_response` 不传 error_code/error_summary ⇒ 本条打红。
    """
    reason = "共 1 个问题，成功 0 个、失败 1 个；首个失败原因：未配置任何AI模型"
    run = _make_run(db, status="failed", error_code="PROVIDER_ERROR", error_summary=reason)

    payload = run_response(run)

    assert payload.status == "failed"
    assert payload.error_code == "PROVIDER_ERROR"
    assert payload.error_summary == reason


# ================= 3. 幽灵运行必须落终态且带原因 =================


def test_stale_queued_run_is_terminalized_with_reason(db):
    """排队超过阈值仍未被拾取 ⇒ 终结为 failed 且写可读原因（⛔ 不永久「排队中 0/0」）。

    变异点：`expire_stale_runs` 只改 status 不写 error_summary ⇒ 本条打红。
    """
    old = datetime.now(timezone.utc) - timedelta(hours=3)
    run = _make_run(db, status="queued", created_at=old)

    expired = expire_stale_runs(db)

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert expired >= 1
    assert reloaded.status == "failed"
    assert reloaded.completed_at is not None
    assert reloaded.error_code == "RUN_EXPIRED"
    assert reloaded.error_summary and reloaded.error_summary.strip()
    assert "过期" in reloaded.error_summary
    # 必须是**可操作**的原因（⛔ 只写「已过期」等于没说该做什么）
    assert "重新发起运行" in reloaded.error_summary
    # 终态必须释放租约，否则继续阻塞「已有进行中的运行」
    assert reloaded.lease_owner is None
    assert reloaded.lease_expires_at is None


def test_fresh_queued_run_is_not_expired(db):
    """新建的 queued 运行不得被误判为幽灵（否则刚创建就变失败）。

    变异点：把阈值判断写成 `>= now - 0`（恒真）⇒ 本条打红。
    """
    run = _make_run(db, status="queued")

    expire_stale_runs(db)

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "queued"
    assert reloaded.error_summary is None
