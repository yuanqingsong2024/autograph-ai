"""可信 GEO 生成任务服务测试。"""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import (
    GEOBrandProfile,
    GEOCampaign,
    GEOKnowledgeBase,
    GEOKnowledgeSnapshot,
    GEOQuestion,
    GEOQuestionSet,
)
from backend.repositories.geo_generation_repository import calculate_request_hash
from backend.schemas.geo_trusted import GenerationJobCreate
from backend.services.geo_generation_job_service import GEOGenerationJobService


@pytest.fixture
def db() -> Session:
    """创建隔离的 SQLite 内存会话。"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def generation_context(db: Session) -> dict[str, int | str]:
    """创建一个属于同一冻结问题集的有效快照上下文。"""
    user = User(username="geo-owner", password_hash="hash")
    db.add(user)
    db.flush()
    brand = GEOBrandProfile(user_id=user.id, canonical_name="示例品牌", locale="zh-CN")
    db.add(brand)
    db.flush()
    campaign = GEOCampaign(
        user_id=user.id,
        brand_profile_id=brand.id,
        name="示例活动",
        locale="zh-CN",
        status="active",
    )
    db.add(campaign)
    db.flush()
    knowledge_base = GEOKnowledgeBase(
        user_id=user.id,
        campaign_id=campaign.id,
        brand_profile_id=brand.id,
        name="事实库",
        locale="zh-CN",
        status="active",
    )
    db.add(knowledge_base)
    question_set = GEOQuestionSet(
        user_id=user.id,
        campaign_id=campaign.id,
        brand_profile_id=brand.id,
        name="冻结问题集",
        locale="zh-CN",
        version=1,
        status="frozen",
        set_hash="set-hash",
        frozen_by=user.id,
        frozen_at=datetime.now(timezone.utc),
    )
    db.add_all([knowledge_base, question_set])
    db.flush()
    question = GEOQuestion(
        user_id=user.id,
        question_set_id=question_set.id,
        position=1,
        question_text="示例品牌提供什么服务？",
        question_hash="question-hash",
        locale="zh-CN",
        intent="overview",
        is_active=True,
    )
    snapshot = GEOKnowledgeSnapshot(
        user_id=user.id,
        campaign_id=campaign.id,
        knowledge_base_id=knowledge_base.id,
        snapshot_hash="snapshot-hash",
        member_count=1,
        member_manifest={
            "schema_version": 1,
            "members": [
                {
                    "revision_id": 11,
                    "entry_id": 21,
                    "revision_no": 1,
                    "content_hash": "fact-hash",
                    "content": "示例品牌提供咨询服务。",
                    "source_ids": [31],
                    "entry_type": "service",
                },
            ],
        },
        created_by=user.id,
    )
    db.add_all([question, snapshot])
    db.commit()
    return {
        "user_id": user.id,
        "campaign_id": campaign.id,
        "snapshot_id": snapshot.id,
        "question_set_id": question_set.id,
        "question_id": question.id,
    }


def _payload(context: dict[str, int | str]) -> GenerationJobCreate:
    """构造生成任务请求。"""
    return GenerationJobCreate(
        campaign_id=int(context["campaign_id"]),
        knowledge_snapshot_id=int(context["snapshot_id"]),
        question_ids=[int(context["question_id"])],
        generation_type="article",
        input_params={"locale": "zh-CN", "tone": "专业"},
    )


def test_create_job_with_valid_snapshot_and_questions(
    db: Session,
    generation_context: dict[str, int | str],
) -> None:
    """Given 冻结快照和问题，When 创建任务，Then 保存顺序问题 ID 和可复现哈希。"""
    service = GEOGenerationJobService(db)
    payload = _payload(generation_context)

    job = service.create_job(int(generation_context["user_id"]), payload)

    assert job.status == "queued"
    assert job.question_ids == payload.question_ids
    assert job.request_hash == calculate_request_hash(
        payload.knowledge_snapshot_id,
        payload.question_ids,
        payload.generation_type,
        payload.input_params,
    )


def test_request_hash_is_idempotent(
    db: Session,
    generation_context: dict[str, int | str],
) -> None:
    """Given 相同生成请求，When 创建两次，Then 复用同一个任务。"""
    service = GEOGenerationJobService(db)
    user_id = int(generation_context["user_id"])
    payload = _payload(generation_context)

    first = service.create_job(user_id, payload)
    second = service.create_job(user_id, payload)

    assert second.id == first.id
    assert len(service.repository.list_jobs(user_id)) == 1


def test_claim_job_and_recover_expired_lease(
    db: Session,
    generation_context: dict[str, int | str],
) -> None:
    """Given 任务租约过期，When 恢复租约，Then 任务回到队列并可再次领取。"""
    service = GEOGenerationJobService(db)
    user_id = int(generation_context["user_id"])
    job = service.create_job(user_id, _payload(generation_context))
    claimed = service.claim_job(user_id, job.id, "worker-a", lease_seconds=5)

    assert claimed is not None
    recovered_at = datetime.now(timezone.utc) + timedelta(seconds=10)
    assert service.lease_recovery(recovered_at) == 1
    recovered = service.repository.get_job(user_id, job.id)
    assert recovered is not None
    assert recovered.status == "queued"
    assert service.claim_job(user_id, job.id, "worker-b") is not None


def test_success_creates_asset_and_version_in_one_flow(
    db: Session,
    generation_context: dict[str, int | str],
) -> None:
    """Given 已领取任务和生成结果，When 完成任务，Then 创建资产版本并回写版本 ID。"""
    service = GEOGenerationJobService(db)
    user_id = int(generation_context["user_id"])
    job = service.create_job(user_id, _payload(generation_context))
    service.claim_job(user_id, job.id, "worker-a")

    completed = service.complete_success(
        user_id,
        job.id,
        {
            "title": "示例品牌服务指南",
            "content": "示例品牌提供咨询服务。",
            "structured_fields": {"entity": "示例品牌", "facts": [11]},
            "quality_report": {"schema_version": 1, "overall_passed": True},
            "knowledge_snapshot_hash": "snapshot-hash",
        },
    )

    assert completed.status == "succeeded"
    assert completed.asset_id is not None
    assert completed.asset_version_id is not None
    version = service.asset_repository.get_version(user_id, completed.asset_version_id)
    assert version is not None
    assert version.asset_id == completed.asset_id
    assert version.approval_status == "draft"
