#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R1-4（C-S4）· 追踪器运行终态必须携带可读失败原因。

**为什么单列一个文件**：C-S4 的「失败 0/1 无原因」有**两条独立的写入路径**，
此前只覆盖了普通采样路径（`test_be_r1_sampling_executor.py`）：

- 普通采样运行 → `workers/geo_sampling_worker.py::_process_run`
- **AI 可见度追踪运行** → `services/geo_ai_visibility_service.py::process_ai_visibility_run`
  → `_finish_run`。这条路径修复前**只迁移 status、不写 error_***，而走查里
  「追踪器运行失败但看不到原因」正是这条路径（`config_snapshot.ai_visibility`
  标记的 run）。DB 里 `geo_sampling_results.error_summary` 已存着
  「未配置任何AI模型」，但运行行是空的 ⇒ 列表读不出来。

**变异鉴别力（变异了什么 → 哪条用例打红 → 还原后转绿）**

| 变异 | 打红用例 | 还原 |
|---|---|---|
| 删掉 `_finish_run` 里 `error_code=final_code` 参数 | `test_finish_run_failed_writes_readable_reason` | 转绿 |
| 删掉 `_finish_run` 里 `clear_errors=(final_status == "succeeded")` | `test_finish_run_succeeded_clears_stale_reason` | 转绿 |
| 把 0 成功 0 失败一律判 succeeded（去掉 `error_code` 判断） | `test_finish_run_zero_zero_with_reason_is_failed` | 转绿 |
| 删掉 `_failure_reason` 里从 `GEOSamplingResult` 取 `error_summary` 的分支 | `test_failure_reason_prefers_persisted_result_summary` | 转绿 |

测试卫生：SQLite 内存库，独占 user_id 段 997_706_xxx，不触碰任何共享库。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base, CompetitorProfile
from backend.models.geo_trusted_models import (
    GEOAIObservation,
    GEOAITracker,
    GEOAITrackerPrompt,
    GEOBrandProfile,
    GEOCampaign,
    GEOCostAttempt,
    GEOQuestion,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.services.geo_ai_visibility_service import GeoAIVisibilityService
from backend.services.geo_sampling_service import GEOSamplingService

USER_ID = 997_706_001
TRACKER_ID = 997_706_101
_ID = 997_706_000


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
    tables = [
        GEOSamplingRun.__table__,
        GEOSamplingResult.__table__,
        GEOAIObservation.__table__,
        GEOAITracker.__table__,
        GEOCampaign.__table__,
        GEOCostAttempt.__table__,
        GEOBrandProfile.__table__,
        CompetitorProfile.__table__,
        GEOQuestion.__table__,
        GEOAITrackerPrompt.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def _make_run(db, *, status: str = "running", error_code=None, error_summary=None) -> GEOSamplingRun:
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
        config_snapshot={"schema_version": 1, "ai_visibility": {"tracker_id": TRACKER_ID}},
        total_count=0,
        succeeded_count=0,
        failed_count=0,
        error_code=error_code,
        error_summary=error_summary,
        created_at=now,
        updated_at=now,
    )
    db.add(run)
    db.commit()
    return run


def _make_failed_result(db, run: GEOSamplingRun, *, code: str, summary: str) -> GEOSamplingResult:
    """落一条失败结果行（模拟「未配置任何AI模型」已落库的真实形态）。"""
    now = datetime.now(timezone.utc)
    row = GEOSamplingResult(
        user_id=USER_ID,
        run_id=run.id,
        question_id=_next_id(),
        source_type="model_api",
        status="failed",
        parser_version="1.0",
        verified_fact_correct=0,
        verified_fact_total=0,
        error_code=code,
        error_summary=summary,
        sampled_at=now,
        created_at=now,
    )
    db.add(row)
    db.commit()
    return row


def _make_observation(
    db,
    run: GEOSamplingRun,
    *,
    status: str,
    result_id=None,
    error=None,
    question_id=None,
) -> GEOAIObservation:
    obs = GEOAIObservation(
        user_id=USER_ID,
        tracker_id=TRACKER_ID,
        run_id=run.id,
        prompt_id=_next_id(),
        question_id=question_id if question_id is not None else _next_id(),
        engine="own_model_api",
        status=status,
        result_id=result_id,
        error=error,
    )
    db.add(obs)
    db.commit()
    return obs


# ================= 1. 失败终态必须带可读原因 =================


def test_finish_run_failed_writes_readable_reason(db):
    """`_finish_run` 判 failed 时必须把 error_code/error_summary **一起**落库。

    变异点：`_finish_run` 不把 error_* 传给 `update_run_status`
    ⇒ 运行列表只有「失败 1」没有任何原因（C-S4 的原始现象）。
    """
    run = _make_run(db)
    service = GeoAIVisibilityService(db)
    sampling = GEOSamplingService(db)

    service._finish_run(
        sampling,
        run,
        0,
        1,
        error_code="PROVIDER_ERROR",
        error_summary="AI 模型调用失败（未配置可用的 AI 模型）：请到 设置 → AI 模型 添加供应商与模型并设为默认",
    )

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "failed"
    assert reloaded.completed_at is not None
    assert reloaded.error_code == "PROVIDER_ERROR"
    assert reloaded.error_summary and reloaded.error_summary.strip()
    assert "AI 模型" in reloaded.error_summary
    # 终态必须释放租约，否则继续阻塞「已有进行中的运行」
    assert reloaded.lease_owner is None
    assert reloaded.lease_expires_at is None


def test_finish_run_partial_failed_writes_reason(db):
    """部分失败也是失败：必须有原因，且不能因为「有成功」就把原因吞掉。"""
    run = _make_run(db)
    service = GeoAIVisibilityService(db)
    sampling = GEOSamplingService(db)

    service._finish_run(
        sampling,
        run,
        1,
        2,
        error_code="TIMEOUT",
        error_summary="AI 模型调用超时：请稍后重试",
    )

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "partial_failed"
    assert reloaded.error_code == "TIMEOUT"
    assert reloaded.error_summary and "超时" in reloaded.error_summary


def test_finish_run_failure_without_reason_still_readable(db):
    """调用方没给原因时兜底成可读文案（⛔ 不得写空串，否则等于「失败无原因」）。"""
    run = _make_run(db)
    service = GeoAIVisibilityService(db)
    sampling = GEOSamplingService(db)

    service._finish_run(sampling, run, 0, 2)

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "failed"
    assert reloaded.error_code == "SAMPLING_FAILED"
    assert reloaded.error_summary and reloaded.error_summary.strip()
    assert "2" in reloaded.error_summary  # 写明共几个观测


# ================= 2. 成功必须清掉上一次的失败原因 =================


def test_finish_run_succeeded_clears_stale_reason(db):
    """成功终结必须把上一次失败的 error_* 清成 NULL。

    变异点：去掉 `clear_errors` ⇒ 运行已成功却仍显示旧的失败原因
    （`None` 只是「不写」，不等于写成 NULL）。
    """
    run = _make_run(
        db,
        error_code="PROVIDER_ERROR",
        error_summary="上一次失败的旧原因（不应残留到成功运行上）",
    )
    service = GeoAIVisibilityService(db)
    sampling = GEOSamplingService(db)

    service._finish_run(sampling, run, 2, 0)

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "succeeded"
    assert reloaded.error_code is None
    assert reloaded.error_summary is None


def test_finish_run_zero_zero_with_reason_is_failed(db):
    """0 成功 0 失败且带原因 ⇒ failed（⛔ 不得谎报「成功 0/0」，那正是排队中 0/0 的变种）。

    变异点：把「0 成功 0 失败」一律判 succeeded ⇒ 本条打红。
    """
    run = _make_run(db)
    service = GeoAIVisibilityService(db)
    sampling = GEOSamplingService(db)

    service._finish_run(
        sampling,
        run,
        0,
        0,
        error_code="NO_OBSERVATIONS",
        error_summary="该采样运行没有任何待执行的观测行，请检查追踪器配置后重新发起运行",
    )

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "failed"
    assert reloaded.error_code == "NO_OBSERVATIONS"
    assert reloaded.error_summary and "观测" in reloaded.error_summary


# ================= 3. 原因取自真实落库的结果行 =================


def test_failure_reason_prefers_persisted_result_summary(db):
    """失败原因优先取「结果行已落库的 error_summary」（真实原因），不是观测码。

    变异点：`_failure_reason` 去掉从 `GEOSamplingResult` 取值的分支
    ⇒ 原因退化成错误码的中文泛化解释，丢掉「未配置任何AI模型」这种可操作原文。
    """
    run = _make_run(db)
    real_reason = "未配置任何AI模型：请到 设置 → AI 模型 添加供应商与模型"
    result = _make_failed_result(db, run, code="PROVIDER_ERROR", summary=real_reason)
    obs = _make_observation(db, run, status="failed", result_id=result.id, error="PROVIDER_ERROR")

    service = GeoAIVisibilityService(db)
    code, summary = service._failure_reason(run, obs, "failed")

    assert code == "PROVIDER_ERROR"
    assert summary == real_reason


def test_failure_reason_maps_known_code_when_result_row_missing(db):
    """结果行缺失时，用观测错误码映射成可读中文（⛔ 不是把英文码直接给用户）。"""
    run = _make_run(db)
    obs = _make_observation(db, run, status="failed", error="TIMEOUT")

    service = GeoAIVisibilityService(db)
    code, summary = service._failure_reason(run, obs, "failed")

    assert code == "TIMEOUT"
    assert "超时" in summary


def test_failure_reason_never_returns_empty_summary(db):
    """完全无信息时也必须给出非空可读文案（⛔ 空串 = 失败无原因）。"""
    run = _make_run(db)
    obs = _make_observation(db, run, status="failed", error=None)

    service = GeoAIVisibilityService(db)
    code, summary = service._failure_reason(run, obs, "no_answer")

    assert code
    assert summary and summary.strip()


# ================= 4. 真实调用方：process_ai_visibility_run 必须把原因带给 _finish_run =================


def test_process_run_propagates_failure_reason_to_run_row(db):
    """走 `process_ai_visibility_run` 真实调用链：失败观测的原因必须落到 run 行。

    变异点（M6）：`process_ai_visibility_run` 调 `_finish_run` 时不传
    `error_summary=first_failure_summary` ⇒ 只单独测 `_finish_run` 会全绿，
    但真实链路上运行行**没有原因** ⇒ 本条打红。这正是 C-S4 的用户可见现象
    （「失败 0/1」却看不到为什么）。
    """
    from backend.models.geo_trusted_models import GEOAITracker, GEOBrandProfile

    brand = GEOBrandProfile(
        id=_next_id(),
        user_id=USER_ID,
        canonical_name="QA复验-品牌",
        locale="zh-CN",
        aliases={"schema_version": 1, "aliases": []},
    )
    db.add(brand)
    db.flush()
    db.add(GEOCampaign(id=1, user_id=USER_ID, brand_profile_id=brand.id, name="测试项目", locale="zh-CN"))
    db.commit()

    tracker = GEOAITracker(
        id=TRACKER_ID,
        user_id=USER_ID,
        campaign_id=1,
        brand_profile_id=brand.id,
        name="QA复验-追踪器",
        engines={"schema_version": 1, "engines": ["own_model_api"]},
        schedule_interval="weekly",
        enabled=True,
    )
    db.add(tracker)
    db.commit()

    run = _make_run(db)
    run.config_snapshot = {
        "schema_version": 1,
        "ai_visibility": {"tracker_id": TRACKER_ID},
    }
    db.commit()

    service = GeoAIVisibilityService(db)
    sampling = GEOSamplingService(db)

    # 一条真实问题 + 一条待执行观测；执行时适配器抛异常
    # （等价线上「未配置任何AI模型」的失败路径）。
    # ⛔ 必须有真实问题行：否则观测会在 `_execute_observation` 里因
    #    QUESTION_MISSING 提前失败，走不到适配器异常分支 ⇒ 用例验不到
    #    「适配器异常原文被透传」这条链路（也就抓不到 M6 变异）。
    question_id = _next_id()
    db.add(
        GEOQuestion(
            id=question_id,
            user_id=USER_ID,
            question_set_id=1,
            position=1,
            question_text="autograph 是什么",
            question_hash="q" * 64,
            locale="zh-CN",
            intent="informational",
            is_active=True,
        )
    )
    db.commit()
    _make_observation(db, run, status="pending", question_id=question_id)

    class _BoomAdapter:
        def search(self, *a, **kw):
            raise RuntimeError(
                "未配置任何AI模型：请到 设置 → AI 模型 添加供应商与模型并设为默认"
            )

    service.process_ai_visibility_run(sampling, run, adapter=_BoomAdapter())

    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    assert reloaded.status == "failed"
    # ⛔ 真实链路上必须能读到原因（变异 M6 会把下面两行都变成 None）
    assert reloaded.error_code
    assert reloaded.error_summary and reloaded.error_summary.strip()
    # 必须是可读中文（⛔ 不是空串、不是「无原因」兜底之外的英文堆栈）
    assert len(reloaded.error_summary) > 8
    # ⛔ 鉴别力关键：必须是**真实原因原文**，不是 `_finish_run` 的通用兜底文案。
    # 只断言「非空」会放过「调用方没把原因传下去」的变异（M6）：兜底文案同样非空。
    assert reloaded.error_code == "SAMPLING_EXCEPTION"
    assert "未配置任何AI模型" in reloaded.error_summary, (
        "真实失败原因未从 process_ai_visibility_run 透传到运行行 —— "
        f"实际落到库里的原因：{reloaded.error_summary!r}"
    )
    assert "适配器未返回可读原因" not in reloaded.error_summary, (
        "运行行落到的是 _finish_run 的通用兜底文案 ⇒ 真实原因在调用链上丢了"
    )
