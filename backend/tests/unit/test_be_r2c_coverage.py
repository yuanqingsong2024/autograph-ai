"""BE-R2c · N17 追踪器覆盖率口径必须与运行状态一致（失败计入失败数）。

走查残留：追踪器详情覆盖率显示「已答 0/期望 1·无答案 0·失败 0」（合计 0/1），
同一运行的状态却是「失败(手动)」——两个数字互相矛盾。

根因（线上库实测，非推测）：
  `geo_sampling_runs.id=1` status=`failed`，其唯一观测行
  `geo_ai_observations.id=1` 仍是 `pending`（worker 从未执行到它）。
  旧实现把 pending 单独计数且页面不展示 ⇒ coverage 四项全 0，与 run 状态矛盾。

修复：`GeoAIVisibilityService._effective_observation_status` 把**终态运行**里
仍为 pending 的观测视为 failed —— 它确实没跑成功。`list_runs`（运行列表）与
`list_results`（覆盖率）共用该归一化，两处口径一致。

鉴别力（变异 → 打红 → 还原 → 转绿）：
  把 `_effective_observation_status` 改回 `return status`（不归一化）
  ⇒ `test_failed_run_counts_pending_as_failed` 与
  `test_run_list_and_coverage_agree_on_failed_count` 打红。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.geo_trusted_models import (
    GEOAIObservation,
    GEOAITracker,
    GEOAITrackerPrompt,
    GEOBrandProfile,
    GEOQuestion,
    GEOSamplingRun,
)
from backend.services.geo_ai_visibility_service import GeoAIVisibilityService

USER_ID = 77001
TRACKER_ID = 1
RUN_ID = 1
NOW = datetime(2026, 12, 12, 15, 0, tzinfo=timezone.utc)

#: 构造 service 所需的最小表集合（sqlite 不强制外键，无需连带建 users/campaigns）
_TABLES = [
    GEOBrandProfile.__table__,
    GEOQuestion.__table__,
    GEOSamplingRun.__table__,
    GEOAITracker.__table__,
    GEOAITrackerPrompt.__table__,
    GEOAIObservation.__table__,
]


@pytest.fixture()
def db():
    engine = create_engine("sqlite://")
    for table in _TABLES:
        table.create(engine, checkfirst=True)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed(db, *, run_status: str, observation_status: str, answer_status=None):
    """造一条运行 + 一条观测行（复刻走查现场：run=failed / obs=pending）。"""
    question_text = "什么品牌最适合做内容营销？"
    db.add(GEOBrandProfile(
        id=1, user_id=USER_ID, canonical_name="测试品牌", locale="zh-CN",
        website_url="https://brand.com", aliases={"schema_version": 1, "aliases": []},
    ))
    db.add(GEOQuestion(
        id=1, user_id=USER_ID, question_set_id=1, question_text=question_text,
        question_hash="h" * 64, locale="zh-CN", intent="brand_fact",
        position=1, is_active=True,
    ))
    db.add(GEOSamplingRun(
        id=RUN_ID, user_id=USER_ID, campaign_id=1, question_set_id=1,
        question_set_version=1, set_hash="s" * 64, source_type="model_api",
        sample_label="BE-R2c", status=run_status, purpose="ad_hoc",
        total_count=1, succeeded_count=0, failed_count=0,
        window_start=NOW, window_end=NOW + timedelta(hours=1),
        config_hash="c" * 64, request_hash="r" * 64,
        created_at=NOW,
        config_snapshot={"ai_visibility": {"tracker_id": TRACKER_ID, "engines": ["own_model_api"]}},
    ))
    db.add(GEOAITracker(
        id=TRACKER_ID, user_id=USER_ID, campaign_id=1, brand_profile_id=1,
        name="BE-R2c 追踪器", engines={"schema_version": 1, "engines": ["own_model_api"]},
        schedule_interval="weekly", enabled=True, created_at=NOW, updated_at=NOW,
    ))
    db.add(GEOAITrackerPrompt(
        id=1, user_id=USER_ID, tracker_id=TRACKER_ID, question_id=1,
        topic="General", branded=False, paused=False, archived=False, created_at=NOW,
    ))
    db.add(GEOAIObservation(
        id=1, user_id=USER_ID, tracker_id=TRACKER_ID, run_id=RUN_ID,
        prompt_id=1, question_id=1, engine="own_model_api",
        status=observation_status, answer_status=answer_status,
        created_at=NOW, updated_at=NOW,
    ))
    db.commit()


def _coverage(db) -> dict:
    data = GeoAIVisibilityService(db).list_results(
        USER_ID, TRACKER_ID, RUN_ID, engine=None, topic=None, brand_scope="all"
    )
    return data["coverage"]


def _run_row(db) -> dict:
    runs, _ = GeoAIVisibilityService(db).list_runs(USER_ID, TRACKER_ID)
    return runs[0]


# =============================================================================
# ① 走查现场复现
# =============================================================================


def test_failed_run_counts_pending_as_failed(db):
    """N17 核心：run=failed 且观测仍 pending ⇒ 失败 1、已答 0（不再四项全 0）。"""
    _seed(db, run_status="failed", observation_status="pending")

    coverage = _coverage(db)
    assert coverage["expected"] == 1
    assert coverage["completed"] == 0
    assert coverage["failed"] == 1, f"失败运行必须计入失败数，实际 coverage={coverage}"
    assert coverage["pending"] == 0, f"终态运行不应残留 pending，实际 coverage={coverage}"
    # 四项之和必须等于期望数（旧缺陷下是 0 ≠ 1）
    assert (
        coverage["completed"] + coverage["no_answer"] + coverage["failed"] + coverage["pending"]
    ) == coverage["expected"]


def test_run_list_and_coverage_agree_on_failed_count(db):
    """N17：运行列表（头部）与结果页覆盖率（正文）两处口径必须一致。"""
    _seed(db, run_status="failed", observation_status="pending")

    row = _run_row(db)
    coverage = _coverage(db)

    assert row["status"] == "failed"
    assert row["expected"] == coverage["expected"] == 1
    assert row["failed"] == coverage["failed"] == 1
    assert row["completed"] == coverage["completed"] == 0


@pytest.mark.parametrize("terminal_status", ["failed", "partial_failed", "cancelled", "needs_user_action"])
def test_all_terminal_run_statuses_normalize_pending(db, terminal_status):
    """任何终态运行里残留的 pending 都算失败（不只 failed 一种）。"""
    _seed(db, run_status=terminal_status, observation_status="pending")
    coverage = _coverage(db)
    assert coverage["failed"] == 1
    assert coverage["pending"] == 0


# =============================================================================
# ② 不得误伤：非终态 / 已执行的观测保持原样
# =============================================================================


def test_pending_stays_pending_for_non_terminal_run(db):
    """运行还在跑时，pending 观测仍是 pending（覆盖率要能显示"进行中"）。"""
    _seed(db, run_status="running", observation_status="pending")

    coverage = _coverage(db)
    assert coverage["pending"] == 1
    assert coverage["failed"] == 0
    assert coverage["expected"] == 1


def test_explicit_failed_observation_is_not_double_counted(db):
    """已经是 failed 的观测只计一次（归一化必须幂等）。"""
    _seed(db, run_status="failed", observation_status="failed")

    coverage = _coverage(db)
    assert coverage["failed"] == 1
    assert coverage["expected"] == 1


def test_answered_observation_on_terminal_run_still_counts_as_answered(db):
    """run 部分失败但该观测真的答了 ⇒ 仍计已答，不得被归一化抹掉。"""
    _seed(db, run_status="partial_failed", observation_status="completed", answer_status="answered")

    coverage = _coverage(db)
    assert coverage["completed"] == 1
    assert coverage["failed"] == 0
    assert coverage["no_answer"] == 0
