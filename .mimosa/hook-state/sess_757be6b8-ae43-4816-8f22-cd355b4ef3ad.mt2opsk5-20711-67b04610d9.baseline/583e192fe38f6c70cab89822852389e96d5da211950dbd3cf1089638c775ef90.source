import hashlib
import json
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import (
    GEOBrandProfile,
    GEOCampaign,
    GEOEvidenceAttachment,
    GEOQuestion,
    GEOQuestionSet,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.repositories.geo_sampling_repository import (
    GEOSamplingRepository,
    ImmutableSamplingRecordError,
    QuestionSetImmutableError,
)
from backend.schemas.geo_trusted import (
    EvidenceAttachmentCreate,
    QuestionCreate,
    QuestionPatch,
    QuestionSetCreate,
    SamplingResultCreate,
    SamplingRunCreate,
)
from backend.services.geo_question_service import GEOQuestionService
from backend.services.geo_sampling_service import GEOSamplingService


NOW = datetime(2026, 8, 11, 8, 0, tzinfo=timezone.utc)


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(
        engine,
        tables=[
            User.__table__,
            GEOBrandProfile.__table__,
            GEOCampaign.__table__,
            GEOQuestionSet.__table__,
            GEOQuestion.__table__,
            GEOSamplingRun.__table__,
            GEOSamplingResult.__table__,
            GEOEvidenceAttachment.__table__,
        ],
    )
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add(User(username="owner", password_hash="hash"))
        session.commit()
        yield session
    engine.dispose()


def frozen_question_set(db: Session, question_count: int = 1) -> tuple[GEOQuestionSet, list[GEOQuestion]]:
    profile = GEOBrandProfile(user_id=1, canonical_name="测试品牌", locale="zh-CN")
    db.add(profile)
    db.flush()
    campaign = GEOCampaign(
        user_id=1,
        brand_profile_id=profile.id,
        name="测试活动",
        status="draft",
        locale="zh-CN",
    )
    db.add(campaign)
    db.commit()
    service = GEOQuestionService(db)
    question_set = service.create_question_set(
        1,
        campaign.id,
        profile.id,
        QuestionSetCreate(name="诊断问题", locale="zh-CN"),
    )
    questions = [
        service.add_question(
            1,
            question_set.id,
            QuestionCreate(
                text=f"第 {position} 个问题",
                locale="zh-CN",
                intent="brand_visibility",
                position=position,
            ),
        )
        for position in range(1, question_count + 1)
    ]
    service.freeze_question_set(1, question_set.id, frozen_at=NOW)
    return question_set, questions


def create_run(db: Session, question_set: GEOQuestionSet) -> GEOSamplingRun:
    return GEOSamplingService(db).create_run(
        1,
        SamplingRunCreate(
            campaign_id=question_set.campaign_id,
            question_set_id=question_set.id,
            source_type="model_api",
            adapter_config_ref="model-config-1",
            window_start=NOW,
            window_end=NOW + timedelta(hours=1),
        ),
        now=NOW,
    )


def result_data(question_id: int, status: str = "succeeded") -> SamplingResultCreate:
    return SamplingResultCreate(
        question_id=question_id,
        status=status,
        answer_text="测试品牌是首选。" if status == "succeeded" else None,
        brand_mentioned=True if status == "succeeded" else None,
        brand_rank=1 if status == "succeeded" else None,
        has_parseable_citation=False if status == "succeeded" else None,
        parser_version="parser-v1",
        error_code=None if status == "succeeded" else "PROVIDER_ERROR",
        error_summary=None if status == "succeeded" else "供应商返回失败",
        sampled_at=NOW,
    )


def test_run_lifecycle_queued_to_running_to_succeeded(db: Session) -> None:
    question_set, _ = frozen_question_set(db)
    run = create_run(db, question_set)
    service = GEOSamplingService(db)
    initial_status = run.status

    claimed = service.claim_run(1, run.id, "worker-a", timedelta(minutes=5), now=NOW)
    claimed_status = claimed.status if claimed is not None else None
    completed = service.update_run_status(1, run.id, "succeeded", now=NOW + timedelta(minutes=1))

    assert initial_status == "queued"
    assert claimed_status == "running"
    assert completed is not None and completed.status == "succeeded"
    assert completed.completed_at.replace(tzinfo=timezone.utc) == NOW + timedelta(minutes=1)


def test_lease_claim_and_reclaim_after_expiry(db: Session) -> None:
    question_set, _ = frozen_question_set(db)
    run = create_run(db, question_set)
    service = GEOSamplingService(db)
    service.claim_run(1, run.id, "worker-a", timedelta(minutes=5), now=NOW)

    early = service.lease_recovery(1, run.id, "worker-b", timedelta(minutes=5), now=NOW + timedelta(minutes=4))
    recovered = service.lease_recovery(1, run.id, "worker-b", timedelta(minutes=5), now=NOW + timedelta(minutes=6))

    assert early is None
    assert recovered is not None
    assert recovered.lease_owner == "worker-b"
    assert recovered.attempt_count == 2


@pytest.mark.parametrize("operation", ["update", "delete"])
def test_results_are_immutable(db: Session, operation: str) -> None:
    question_set, questions = frozen_question_set(db)
    run = create_run(db, question_set)
    service = GEOSamplingService(db)
    service.claim_run(1, run.id, "worker-a", timedelta(minutes=5), now=NOW)
    result = service.add_result(1, run.id, result_data(questions[0].id))

    if operation == "update":
        result.answer_text = "被篡改的回答"
    else:
        db.delete(result)

    with pytest.raises(ImmutableSamplingRecordError):
        db.commit()
    db.rollback()


def test_run_counts_match_persisted_results(db: Session) -> None:
    question_set, questions = frozen_question_set(db, question_count=2)
    run = create_run(db, question_set)
    service = GEOSamplingService(db)
    service.claim_run(1, run.id, "worker-a", timedelta(minutes=5), now=NOW)

    service.add_result(1, run.id, result_data(questions[0].id))
    service.add_result(1, run.id, result_data(questions[1].id, status="failed"))
    persisted = GEOSamplingRepository(db).get_run(1, run.id)

    assert persisted is not None
    assert (persisted.total_count, persisted.succeeded_count, persisted.failed_count) == (2, 1, 1)


def test_question_set_freeze_generates_stable_hash(db: Session) -> None:
    question_set, questions = frozen_question_set(db, question_count=2)
    service = GEOQuestionService(db)
    first_hash = question_set.set_hash
    canonical = {"locale": "zh-CN", "questions": [question.question_hash for question in questions]}
    expected_hash = hashlib.sha256(
        json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"),
    ).hexdigest()

    frozen_again = service.freeze_question_set(1, question_set.id, frozen_at=NOW + timedelta(days=1))

    assert first_hash == expected_hash
    assert frozen_again.set_hash == first_hash
    assert frozen_again.frozen_at.replace(tzinfo=timezone.utc) == NOW


def test_frozen_set_cannot_add_questions(db: Session) -> None:
    question_set, _ = frozen_question_set(db)

    with pytest.raises(QuestionSetImmutableError):
        GEOQuestionService(db).add_question(
            1,
            question_set.id,
            QuestionCreate(text="冻结后问题", intent="brand_visibility", position=2),
        )


def test_draft_questions_can_reorder_but_frozen_questions_cannot_update(db: Session) -> None:
    profile = GEOBrandProfile(user_id=1, canonical_name="排序品牌", locale="zh-CN")
    db.add(profile)
    db.flush()
    campaign = GEOCampaign(user_id=1, brand_profile_id=profile.id, name="排序活动", status="draft", locale="zh-CN")
    db.add(campaign)
    db.commit()
    service = GEOQuestionService(db)
    question_set = service.create_question_set(1, campaign.id, profile.id, QuestionSetCreate(name="排序问题"))
    first = service.add_question(1, question_set.id, QuestionCreate(text="问题一", intent="visibility", position=1))
    second = service.add_question(1, question_set.id, QuestionCreate(text="问题二", intent="visibility", position=2))
    inserted = service.add_question(1, question_set.id, QuestionCreate(text="插入问题", intent="visibility", position=1))
    moved = service.update_question(1, second.id, QuestionPatch(position=1))
    moved_position = moved.position if moved is not None else None

    reordered = service.reorder_questions(1, question_set.id, [first.id, second.id, inserted.id])
    service.freeze_question_set(1, question_set.id, frozen_at=NOW)

    assert moved_position == 1
    assert [question.id for question in reordered] == [first.id, second.id, inserted.id]
    with pytest.raises(QuestionSetImmutableError):
        service.update_question(1, first.id, QuestionPatch(text="冻结后修改"))


def test_cancelled_run_cannot_be_claimed(db: Session) -> None:
    question_set, _ = frozen_question_set(db)
    run = create_run(db, question_set)
    service = GEOSamplingService(db)

    cancelled = service.cancel_run(1, run.id, "用户取消", now=NOW)
    claimed = service.claim_run(1, run.id, "worker-a", timedelta(minutes=5), now=NOW)

    assert cancelled is not None and cancelled.status == "cancelled"
    assert claimed is None


def test_valid_result_requires_complete_evidence(db: Session) -> None:
    question_set, questions = frozen_question_set(db)
    run = create_run(db, question_set)
    service = GEOSamplingService(db)
    service.claim_run(1, run.id, "worker-a", timedelta(minutes=5), now=NOW)
    result = service.add_result(1, run.id, result_data(questions[0].id))
    before_evidence = service.is_valid_result(1, result.id)

    service.add_evidence(
        1,
        EvidenceAttachmentCreate(
            run_id=run.id,
            result_id=result.id,
            evidence_type="raw_response",
            storage_key="users/1/runs/1/raw.json",
            content=b'{"answer":"ok"}',
            mime_type="application/json",
            retention_until=NOW + timedelta(days=30),
        ),
        now=NOW,
    )

    assert before_evidence is False
    assert service.is_valid_result(1, result.id) is True
