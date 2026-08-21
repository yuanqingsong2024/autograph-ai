from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.models.db_models import Base
from backend.models.geo_trusted_models import GEOSamplingResult, GEOSamplingRun
from backend.services.geo_metrics_service import GEOMetricsService


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    yield session
    session.close()
    engine.dispose()


def create_run(db: Session, request_hash: str = "baseline", source_type: str = "model_api") -> GEOSamplingRun:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    run = GEOSamplingRun(
        user_id=1,
        campaign_id=10,
        question_set_id=20,
        question_set_version=3,
        set_hash="a" * 64,
        source_type=source_type,
        provider="provider-a",
        platform="platform-a",
        model="model-a",
        sample_label="baseline",
        purpose="baseline",
        status="succeeded",
        window_start=start,
        window_end=start + timedelta(days=1),
        config_hash="b" * 64,
        request_hash=request_hash,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def test_all_five_metric_formulas_with_known_results(db: Session) -> None:
    # 前置条件（Given）：三个有效结果和一个失败结果具有已知指标字段。
    run = create_run(db)
    sampled_at = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    db.add_all([
        GEOSamplingResult(
            user_id=1, run_id=run.id, question_id=1, source_type="model_api",
            provider="provider-a", platform="platform-a", model="model-a", status="succeeded",
            answer_text="回答 1", answer_hash="1" * 64, brand_mentioned=True, brand_rank=1,
            has_parseable_citation=True, verified_fact_correct=2, verified_fact_total=2,
            parser_version="v1", raw_metadata={"schema_version": 1, "evidence_complete": True}, sampled_at=sampled_at,
        ),
        GEOSamplingResult(
            user_id=1, run_id=run.id, question_id=2, source_type="model_api",
            provider="provider-a", platform="platform-a", model="model-a", status="succeeded",
            answer_text="回答 2", answer_hash="2" * 64, brand_mentioned=True, brand_rank=3,
            has_parseable_citation=False, verified_fact_correct=1, verified_fact_total=2,
            parser_version="v1", raw_metadata={"schema_version": 1, "evidence_complete": True}, sampled_at=sampled_at,
        ),
        GEOSamplingResult(
            user_id=1, run_id=run.id, question_id=3, source_type="model_api",
            provider="provider-a", platform="platform-a", model="model-a", status="succeeded",
            answer_text="回答 3", answer_hash="3" * 64, brand_mentioned=False, brand_rank=None,
            has_parseable_citation=True, verified_fact_correct=0, verified_fact_total=0,
            parser_version="v1", raw_metadata={"schema_version": 1, "evidence_complete": True}, sampled_at=sampled_at,
        ),
        GEOSamplingResult(
            user_id=1, run_id=run.id, question_id=4, source_type="model_api",
            provider="provider-a", platform="platform-a", model="model-a", status="failed",
            answer_text=None, answer_hash=None, brand_mentioned=True, brand_rank=1,
            has_parseable_citation=True, verified_fact_correct=1, verified_fact_total=1,
            parser_version="v1", raw_metadata={"schema_version": 1, "evidence_complete": True}, sampled_at=sampled_at,
        ),
    ])
    db.commit()

    # 操作（When）：计算该运行的五项指标。
    response = GEOMetricsService(db).calculate_metrics(1, run.id)

    # 结果（Then）：公式分子、分母和值均与已知结果一致。
    assert response.metrics["mention_rate"].value == pytest.approx(2 / 3)
    assert response.metrics["first_recommend_rate"].value == pytest.approx(1 / 3)
    assert response.metrics["average_rank"].value == pytest.approx(2.0)
    assert response.metrics["citation_rate"].value == pytest.approx(2 / 3)
    assert response.metrics["fact_accuracy"].value == pytest.approx(3 / 4)
    assert response.metrics["mention_rate"].numerator == 2
    assert response.metrics["mention_rate"].denominator == 3
    assert response.metrics["average_rank"].numerator == 4
    assert response.metrics["average_rank"].denominator == 2


def test_zero_denominator_is_unmeasured(db: Session) -> None:
    # 前置条件（Given）：运行只有失败结果。
    run = create_run(db)
    db.add(GEOSamplingResult(
        user_id=1, run_id=run.id, question_id=1, source_type="model_api", status="failed",
        answer_text=None, parser_version="v1", raw_metadata={"schema_version": 1, "evidence_complete": False},
        verified_fact_correct=0, verified_fact_total=0, sampled_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    ))
    db.commit()

    # 操作（When）：计算指标。
    response = GEOMetricsService(db).calculate_metrics(1, run.id)

    # 结果（Then）：所有零分母指标为未测量而不是零值。
    for metric in response.metrics.values():
        assert metric.value is None
        assert metric.measured is False
        assert metric.numerator == 0
        assert metric.denominator == 0


def test_excluded_results_do_not_enter_valid_denominator(db: Session) -> None:
    # 前置条件（Given）：一个有效结果和四种排除状态结果。
    run = create_run(db)
    statuses = ["succeeded", "failed", "cancelled", "needs_user_action", "unparseable"]
    for question_id, status in enumerate(statuses, 1):
        db.add(GEOSamplingResult(
            user_id=1, run_id=run.id, question_id=question_id, source_type="model_api", status=status,
            answer_text="可解析" if status == "succeeded" else None, brand_mentioned=status == "succeeded",
            parser_version="v1", raw_metadata={"schema_version": 1, "evidence_complete": True},
            verified_fact_correct=0, verified_fact_total=0, sampled_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        ))
    db.commit()

    # 操作（When）：计算提及率。
    metric = GEOMetricsService(db).calculate_metrics(1, run.id).metrics["mention_rate"]

    # 结果（Then）：只有成功、可解析且证据完整的结果进入分母。
    assert metric.value == 1.0
    assert metric.denominator == 1
    assert metric.excluded == 4


def test_generic_web_search_is_a_separate_default_group(db: Session) -> None:
    # 前置条件（Given）：同一运行包含模型 API 与通用网页搜索观察。
    run = create_run(db)
    for question_id, source_type in enumerate(("model_api", "generic_web_search"), 1):
        db.add(GEOSamplingResult(
            user_id=1, run_id=run.id, question_id=question_id, source_type=source_type, status="succeeded",
            answer_text="可解析", brand_mentioned=source_type == "model_api", parser_version="v1",
            raw_metadata={"schema_version": 1, "evidence_complete": True}, verified_fact_correct=0,
            verified_fact_total=0, sampled_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        ))
    db.commit()

    # 操作（When）：按默认来源分层计算。
    groups = GEOMetricsService(db).calculate_metric_groups(1, run.id)

    # 结果（Then）：网页观察不与真实模型来源混为一个指标。
    by_source = {group.source_type: group for group in groups}
    assert set(by_source) == {"model_api", "generic_web_search"}
    assert by_source["model_api"].metrics["mention_rate"].value == 1.0
    assert by_source["generic_web_search"].metrics["mention_rate"].value == 0.0


def test_source_provider_platform_model_and_window_layering(db: Session) -> None:
    # 前置条件（Given）：两个结果仅来源维度和时间不同。
    run = create_run(db)
    db.add_all([
        GEOSamplingResult(
            user_id=1, run_id=run.id, question_id=1, source_type="model_api", provider="provider-a",
            platform="platform-a", model="model-a", status="succeeded", answer_text="目标结果",
            brand_mentioned=True, parser_version="v1", raw_metadata={"schema_version": 1, "evidence_complete": True},
            verified_fact_correct=0, verified_fact_total=0, sampled_at=datetime(2026, 1, 1, 12, tzinfo=timezone.utc),
        ),
        GEOSamplingResult(
            user_id=1, run_id=run.id, question_id=2, source_type="manual_import", provider="provider-b",
            platform="platform-b", model="model-b", status="succeeded", answer_text="其他结果",
            brand_mentioned=False, parser_version="v1", raw_metadata={"schema_version": 1, "evidence_complete": True},
            verified_fact_correct=0, verified_fact_total=0, sampled_at=datetime(2026, 1, 2, 12, tzinfo=timezone.utc),
        ),
    ])
    db.commit()

    # 操作（When）：应用完整来源维度与半开时间窗口过滤。
    response = GEOMetricsService(db).calculate_metrics(1, run.id, filters={
        "source_type": "model_api", "provider": "provider-a", "platform": "platform-a", "model": "model-a",
        "window_start": datetime(2026, 1, 1, tzinfo=timezone.utc),
        "window_end": datetime(2026, 1, 2, tzinfo=timezone.utc),
    })

    # 结果（Then）：只有目标来源层进入指标。
    assert response.metrics["mention_rate"].value == 1.0
    assert response.metrics["mention_rate"].denominator == 1
