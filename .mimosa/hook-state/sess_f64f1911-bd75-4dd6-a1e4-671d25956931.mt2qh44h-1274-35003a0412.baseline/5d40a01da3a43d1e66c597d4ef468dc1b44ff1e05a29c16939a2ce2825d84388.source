from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import GEOCampaign
from backend.repositories.geo_knowledge_repository import (
    ImmutableKnowledgeRecordError,
    InvalidRevisionTransitionError,
    GEOKnowledgeRepository,
)
from backend.schemas.geo_trusted import (
    BrandCreate,
    BrandPatch,
    KnowledgeBaseCreate,
    KnowledgeEntryCreate,
    RevisionCreate,
)
from backend.services.geo_knowledge_service import GEOKnowledgeService


@pytest.fixture
def db() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add_all(
            [
                User(id=1, username="owner", password_hash="hash"),
                User(id=2, username="other", password_hash="hash"),
            ]
        )
        session.commit()
        yield session
    engine.dispose()


def create_entry(repo: GEOKnowledgeRepository) -> int:
    brand = repo.create_brand_profile(
        1,
        BrandCreate(campaign_name="活动", canonical_name="品牌", locale="zh-CN"),
    )
    assert brand is not None
    campaign = repo.db.query(GEOCampaign).filter(GEOCampaign.brand_profile_id == brand.id).one()
    knowledge_base = repo.create_knowledge_base(
        1,
        campaign.id,
        brand.id,
        KnowledgeBaseCreate(name="主知识库"),
    )
    assert knowledge_base is not None
    entry = repo.create_entry(
        1,
        knowledge_base.id,
        KnowledgeEntryCreate(entry_key="brand.name", entry_type="brand_fact", title="品牌名"),
    )
    assert entry is not None
    return entry.id


def test_owner_can_crud_brand_profile(db: Session) -> None:
    repo = GEOKnowledgeRepository(db)

    brand = repo.create_brand_profile(
        1,
        BrandCreate(campaign_name="活动", canonical_name="原品牌", locale="zh-CN"),
    )
    assert brand is not None
    updated = repo.update_brand_profile(1, brand.id, BrandPatch(canonical_name="新品牌"))

    assert repo.get_brand_profile(1, brand.id) is updated
    assert [item.id for item in repo.list_brand_profiles(1)] == [brand.id]
    assert updated is not None
    assert updated.canonical_name == "新品牌"


def test_non_owner_gets_none(db: Session) -> None:
    repo = GEOKnowledgeRepository(db)
    brand = repo.create_brand_profile(
        1,
        BrandCreate(campaign_name="活动", canonical_name="品牌", locale="zh-CN"),
    )
    assert brand is not None

    assert repo.get_brand_profile(2, brand.id) is None
    assert repo.update_brand_profile(2, brand.id, BrandPatch(canonical_name="越权")) is None


def test_revision_content_hash_is_unique_per_entry(db: Session) -> None:
    repo = GEOKnowledgeRepository(db)
    entry_id = create_entry(repo)
    payload = RevisionCreate(content="可信事实")
    first = repo.create_revision(1, entry_id, payload)
    assert first is not None

    with pytest.raises(IntegrityError):
        repo.create_revision(1, entry_id, payload)


def test_snapshot_is_immutable_after_creation(db: Session) -> None:
    repo = GEOKnowledgeRepository(db)
    entry_id = create_entry(repo)
    revision = repo.create_revision(1, entry_id, RevisionCreate(content="可信事实"))
    assert revision is not None
    service = GEOKnowledgeService(db)
    service.submit_revision(entry_id, 1)
    service.review_revision(revision.id, 1, "approve", "证据充分")
    entry = repo.get_entry(1, entry_id)
    assert entry is not None
    snapshot = service.create_snapshot(entry.knowledge_base_id, 1, [revision.id])

    snapshot.snapshot_hash = "0" * 64
    with pytest.raises(ImmutableKnowledgeRecordError):
        db.commit()
    db.rollback()


def test_revision_status_transitions(db: Session) -> None:
    repo = GEOKnowledgeRepository(db)
    entry_id = create_entry(repo)
    revision = repo.create_revision(
        1,
        entry_id,
        RevisionCreate(
            content="限时事实",
            valid_from=datetime.now(timezone.utc) - timedelta(days=1),
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        ),
    )
    assert revision is not None

    pending = repo.update_revision_status(1, revision.id, "pending_review")
    approved = repo.update_revision_status(1, revision.id, "approved", reason="通过")
    expired = repo.update_revision_status(1, revision.id, "expired", reason="已失效")

    assert pending is not None
    assert approved is not None
    assert expired is not None
    assert expired.review_status == "expired"
    with pytest.raises(InvalidRevisionTransitionError):
        repo.update_revision_status(1, revision.id, "approved", reason="重新通过")


def test_revision_content_is_immutable(db: Session) -> None:
    repo = GEOKnowledgeRepository(db)
    entry_id = create_entry(repo)
    revision = repo.create_revision(1, entry_id, RevisionCreate(content="原始事实"))
    assert revision is not None

    revision.content = "篡改事实"
    with pytest.raises(ImmutableKnowledgeRecordError):
        db.commit()
    db.rollback()
