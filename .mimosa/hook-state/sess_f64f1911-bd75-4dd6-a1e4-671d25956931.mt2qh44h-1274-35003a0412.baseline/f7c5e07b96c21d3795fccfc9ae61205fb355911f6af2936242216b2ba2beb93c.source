from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import GEOCampaign, GEOKnowledgeRevision
from backend.repositories.geo_knowledge_repository import (
    GEOKnowledgeRepository,
    InvalidRevisionTransitionError,
)
from backend.schemas.geo_trusted import (
    BrandCreate,
    KnowledgeBaseCreate,
    KnowledgeEntryCreate,
    RevisionCreate,
)
from backend.services.geo_knowledge_service import (
    GEOKnowledgeService,
    SnapshotIneligibleRevisionError,
)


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
        session.add(User(id=1, username="owner", password_hash="hash"))
        session.commit()
        yield session
    engine.dispose()


@pytest.fixture
def knowledge(db: Session) -> tuple[GEOKnowledgeService, GEOKnowledgeRepository, int]:
    repo = GEOKnowledgeRepository(db)
    brand = repo.create_brand_profile(
        1,
        BrandCreate(campaign_name="活动", canonical_name="品牌", locale="zh-CN"),
    )
    assert brand is not None
    campaign = db.query(GEOCampaign).filter(GEOCampaign.brand_profile_id == brand.id).one()
    base = repo.create_knowledge_base(
        1,
        campaign.id,
        brand.id,
        KnowledgeBaseCreate(name="主知识库"),
    )
    assert base is not None
    return GEOKnowledgeService(db), repo, base.id


def create_revision(
    repo: GEOKnowledgeRepository,
    base_id: int,
    key: str,
    content: str,
    *,
    valid_from: datetime | None = None,
    expires_at: datetime | None = None,
) -> GEOKnowledgeRevision:
    entry = repo.create_entry(
        1,
        base_id,
        KnowledgeEntryCreate(entry_key=key, entry_type="brand_fact", title=key),
    )
    assert entry is not None
    revision = repo.create_revision(
        1,
        entry.id,
        RevisionCreate(content=content, valid_from=valid_from, expires_at=expires_at),
    )
    assert revision is not None
    return revision


def approve(service: GEOKnowledgeService, revision: GEOKnowledgeRevision) -> None:
    service.submit_revision(revision.entry_id, 1)
    service.review_revision(revision.id, 1, "approve", "证据充分")


def test_snapshot_only_accepts_approved_non_expired_revisions(
    knowledge: tuple[GEOKnowledgeService, GEOKnowledgeRepository, int],
) -> None:
    service, repo, base_id = knowledge
    approved = create_revision(repo, base_id, "approved", "已批准")
    draft = create_revision(repo, base_id, "draft", "仍是草稿")
    approve(service, approved)

    with pytest.raises(SnapshotIneligibleRevisionError):
        service.create_snapshot(base_id, 1, [approved.id, draft.id])

    snapshot = service.create_snapshot(base_id, 1, [approved.id])
    assert snapshot.member_count == 1
    assert snapshot.member_manifest["members"][0]["revision_id"] == approved.id


def test_snapshot_hash_is_deterministic(
    knowledge: tuple[GEOKnowledgeService, GEOKnowledgeRepository, int],
) -> None:
    service, repo, base_id = knowledge
    first = create_revision(repo, base_id, "first", "事实一")
    second = create_revision(repo, base_id, "second", "事实二")
    approve(service, first)
    approve(service, second)

    forward = service.create_snapshot(base_id, 1, [first.id, second.id])
    reverse = service.create_snapshot(base_id, 1, [second.id, first.id])

    assert forward.snapshot_hash == reverse.snapshot_hash
    assert forward.id == reverse.id


def test_rejected_revision_cannot_be_approved(
    knowledge: tuple[GEOKnowledgeService, GEOKnowledgeRepository, int],
) -> None:
    service, repo, base_id = knowledge
    revision = create_revision(repo, base_id, "rejected", "待驳回")
    service.submit_revision(revision.entry_id, 1)
    service.review_revision(revision.id, 1, "reject", "证据不足")

    with pytest.raises(InvalidRevisionTransitionError):
        service.review_revision(revision.id, 1, "approve", "反悔")


def test_expired_revision_cannot_enter_snapshot(
    knowledge: tuple[GEOKnowledgeService, GEOKnowledgeRepository, int],
) -> None:
    service, repo, base_id = knowledge
    now = datetime.now(timezone.utc)
    revision = create_revision(
        repo,
        base_id,
        "expired",
        "过期事实",
        valid_from=now - timedelta(days=2),
        expires_at=now - timedelta(days=1),
    )
    approve(service, revision)

    with pytest.raises(SnapshotIneligibleRevisionError):
        service.create_snapshot(base_id, 1, [revision.id])


def test_review_transitions_draft_to_pending_to_approved(
    knowledge: tuple[GEOKnowledgeService, GEOKnowledgeRepository, int],
) -> None:
    service, repo, base_id = knowledge
    revision = create_revision(repo, base_id, "flow", "审核事实")

    pending = service.submit_revision(revision.entry_id, 1)
    assert pending.review_status == "pending_review"
    assert pending.submitted_at is not None

    approved = service.review_revision(revision.id, 1, "approve", "证据充分")
    assert approved.review_status == "approved"
    assert approved.reviewed_at is not None
