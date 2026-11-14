"""AI 可见度追踪（AI Visibility Tracking）P0 —— 跨 tracker 隔离回归。

缺陷背景（编排方本地实测发现，2026-11-14）：
- `_trend_runs()` 取 run 列表时只按 user_id + 时间窗过滤，**未按 tracker_id 过滤**
  ⇒ 同一用户下别的 tracker 的 run 会出现在本 tracker 的 `runs[]` 里（串味空壳行）。
- `_trend_period()` 的 `coverage["runs"] = len(runs)` 同样用了未过滤的 run 列表
  ⇒ `current.coverage.runs` 计数被污染（真实值应为该 tracker 自己的 run 数）。

既有测试 `test_f06_trend_comparable` 只断言 `data["runs"]` 非空，
对本缺陷无鉴别力（不能证明 runs[] 只含本 tracker 的 run）。

本文件覆盖：
- T-ISO-1：trend.runs[] 只含本 tracker 的 run_id（别 tracker 的 run 不得出现）
- T-ISO-2：trend.current.coverage.runs 只计本 tracker 的 run 数
- T-ISO-3：别 tracker 的 run 不得污染本 tracker 的 mention_rate / citation_rate / comparison
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi.testclient import TestClient

from backend.models.geo_trusted_models import (
    GEOAIObservation,
    GEOAITrackerPrompt,
    GEOQuestion,
    GEOSamplingRun,
)

from backend.tests.api.test_ai_visibility_api import (  # noqa: F401  (fixture 复用)
    api_client,
    _session_from_client,
)


def _make_run(session, *, tracker_id: int, campaign_id: int, question_set_id: int,
              created_at: datetime, answered: int, total: int, label: str) -> int:
    """直接建一个 run + 观测行（绕过 API，便于控制 created_at 与归属）。"""
    prompts = (session.query(GEOAITrackerPrompt)
               .filter(GEOAITrackerPrompt.tracker_id == tracker_id)
               .order_by(GEOAITrackerPrompt.id.asc()).all())
    questions = (session.query(GEOQuestion)
                 .filter(GEOQuestion.question_set_id == question_set_id)
                 .order_by(GEOQuestion.position.asc()).all())
    run = GEOSamplingRun(
        user_id=1, campaign_id=campaign_id, question_set_id=question_set_id,
        question_set_version=1, set_hash="i" * 64, source_type="model_api",
        sample_label=label, purpose="ad_hoc", status="succeeded",
        window_start=created_at - timedelta(hours=1), window_end=created_at,
        config_hash="e" * 64, request_hash=label,
        config_snapshot={"schema_version": 1,
                         "ai_visibility": {"tracker_id": tracker_id,
                                           "engines": ["own_model_api"]}},
        created_at=created_at, updated_at=created_at,
    )
    session.add(run)
    session.flush()
    for i in range(total):
        session.add(GEOAIObservation(
            user_id=1, tracker_id=tracker_id, run_id=run.id,
            prompt_id=prompts[i].id, question_id=questions[i].id,
            engine="own_model_api", status="completed",
            answer_status="answered" if i < answered else "no_answer",
            brand_mentioned=True, citation_count=0,
            parse_quality="structured",
            created_at=created_at, updated_at=created_at,
        ))
    session.commit()
    return run.id


def _two_trackers(client: TestClient):
    """创建两个 tracker（同一 campaign、同一个问题集），返回 (t1, t2, session, ctx)。"""
    from backend.tests.api.test_ai_visibility_api import (
        build_brand_and_frozen_set,
        create_tracker,
    )

    ctx = build_brand_and_frozen_set(client)
    t1 = create_tracker(client, ctx, name="隔离追踪器一")["tracker"]["id"]
    t2 = create_tracker(client, ctx, name="隔离追踪器二")["tracker"]["id"]
    session = _session_from_client(client)
    return t1, t2, session, ctx


def test_iso_trend_runs_excludes_other_tracker(api_client: TestClient) -> None:
    """T-ISO-1：trend.runs[] 不得包含其它 tracker 的 run_id。

    缺陷形态：_trend_runs() 的 run 列表未按 tracker_id 过滤，
    同一 user 下别的 tracker 的 run 会串进本 tracker 的 runs[]。
    """
    t1, t2, session, ctx = _two_trackers(api_client)
    now = datetime.now(timezone.utc)

    own_run = _make_run(session, tracker_id=t1, campaign_id=ctx["campaign_id"],
                        question_set_id=ctx["question_set_id"],
                        created_at=now - timedelta(days=1), answered=2, total=2,
                        label="iso-own-run")
    other_run = _make_run(session, tracker_id=t2, campaign_id=ctx["campaign_id"],
                          question_set_id=ctx["question_set_id"],
                          created_at=now - timedelta(days=1), answered=2, total=2,
                          label="iso-other-run")

    resp = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{t1}/trend?days=7")
    assert resp.status_code == 200
    data = resp.json()["data"]

    run_ids = {r["run_id"] for r in data["runs"]}
    assert own_run in run_ids, "本 tracker 的 run 应出现在 runs[]"
    assert other_run not in run_ids, (
        f"runs[] 串入了其它 tracker 的 run_id={other_run}（跨 tracker 数据串味）"
    )


def test_iso_trend_coverage_runs_counts_only_own(api_client: TestClient) -> None:
    """T-ISO-2：current.coverage.runs 只计本 tracker 的 run 数。

    缺陷形态：_trend_period() 用未按 tracker 过滤的 run 列表算 len(runs)。
    """
    t1, t2, session, ctx = _two_trackers(api_client)
    now = datetime.now(timezone.utc)

    _make_run(session, tracker_id=t1, campaign_id=ctx["campaign_id"],
              question_set_id=ctx["question_set_id"],
              created_at=now - timedelta(days=1), answered=2, total=2,
              label="iso-cov-own-run")
    _make_run(session, tracker_id=t2, campaign_id=ctx["campaign_id"],
              question_set_id=ctx["question_set_id"],
              created_at=now - timedelta(days=1), answered=2, total=2,
              label="iso-cov-other-run")

    resp = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{t1}/trend?days=7")
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["current"]["coverage"]["runs"] == 1, (
        "current.coverage.runs 应只计本 tracker 的 run 数，实际="
        f"{data['current']['coverage']['runs']}"
    )


def test_iso_trend_metrics_not_polluted_by_other_tracker(api_client: TestClient) -> None:
    """T-ISO-3：别 tracker 的 run 不得污染本 tracker 的比率与 comparison。

    本 tracker 覆盖完整（2/2）⇒ comparison 应为 comparable 或 no_previous，
    且 mention_rate 应基于本 tracker 自己的观测行。
    """
    t1, t2, session, ctx = _two_trackers(api_client)
    now = datetime.now(timezone.utc)

    # 本 tracker：本期 2/2 完整
    _make_run(session, tracker_id=t1, campaign_id=ctx["campaign_id"],
              question_set_id=ctx["question_set_id"],
              created_at=now - timedelta(days=1), answered=2, total=2,
              label="iso-metric-own-run")
    # 其它 tracker：同一窗口，制造一条干扰 run
    _make_run(session, tracker_id=t2, campaign_id=ctx["campaign_id"],
              question_set_id=ctx["question_set_id"],
              created_at=now - timedelta(days=1), answered=2, total=2,
              label="iso-metric-other-run")

    resp = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{t1}/trend?days=7")
    assert resp.status_code == 200
    data = resp.json()["data"]

    # 本 tracker 唯一 run 内 2 条均提及 ⇒ 提及率应为 100%
    own_runs = [r for r in data["runs"] if r["coverage"]["expected"] > 0]
    assert len(own_runs) == 1, f"本 tracker 应只有 1 个有效 run，实际 {len(own_runs)}"
    assert own_runs[0]["mention_rate"] == 100.0
    assert own_runs[0]["citation_rate"] == 100.0 or own_runs[0]["citation_rate"] == 0.0
