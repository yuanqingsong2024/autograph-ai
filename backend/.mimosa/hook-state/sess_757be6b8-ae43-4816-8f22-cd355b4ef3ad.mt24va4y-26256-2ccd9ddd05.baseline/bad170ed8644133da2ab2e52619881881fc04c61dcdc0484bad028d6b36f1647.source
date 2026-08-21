import hashlib
from datetime import datetime, timezone
from typing import Literal, TypedDict

from sqlalchemy.exc import SQLAlchemyError

from backend.models.geo_trusted_models import (
    GEOKnowledgeRevision,
    GEOKnowledgeRevisionSource,
    GEOKnowledgeSnapshot,
    GEOKnowledgeSource,
)
from backend.repositories.geo_knowledge_catalog_repository import _KnowledgeCatalogRepository
from backend.schemas.geo_trusted import RevisionCreate

RevisionStatus = Literal["draft", "pending_review", "approved", "rejected", "expired"]


class RevisionMember(TypedDict):
    entry_id: int
    revision_id: int
    revision_no: int
    content_hash: str
    source_ids: list[int]
    source_hashes: list[str]


class SnapshotManifest(TypedDict):
    schema_version: int
    members: list[RevisionMember]


class InvalidRevisionTransitionError(RuntimeError):
    pass


class _KnowledgeRevisionRepository(_KnowledgeCatalogRepository):
    def create_revision(
        self,
        user_id: int,
        entry_id: int,
        data: RevisionCreate,
        created_by: int | None = None,
        *,
        content_hash: str | None = None,
    ) -> GEOKnowledgeRevision | None:
        entry = self.get_entry(user_id, entry_id)
        if entry is None:
            return None
        source_ids = sorted(set(data.source_ids))
        sources = self._sources_for_revision(user_id, entry.knowledge_base_id, source_ids)
        if len(sources) != len(source_ids):
            return None
        latest = self.db.query(GEOKnowledgeRevision.revision_no).filter_by(
            user_id=user_id,
            entry_id=entry_id,
        ).order_by(GEOKnowledgeRevision.revision_no.desc()).first()
        revision = GEOKnowledgeRevision(
            user_id=user_id,
            entry_id=entry_id,
            revision_no=latest[0] + 1 if latest else 1,
            content=data.content,
            content_hash=content_hash or hashlib.sha256(data.content.encode()).hexdigest(),
            review_status="draft",
            valid_from=data.valid_from,
            expires_at=data.expires_at,
            created_by=created_by or user_id,
        )
        self.db.add(revision)
        try:
            self.db.flush()
            self.db.add_all([
                GEOKnowledgeRevisionSource(user_id=user_id, revision_id=revision.id, source_id=source.id)
                for source in sources
            ])
            self.db.commit()
            self.db.refresh(revision)
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return revision

    def _sources_for_revision(self, user_id: int, knowledge_base_id: int, source_ids: list[int]) -> list[GEOKnowledgeSource]:
        if not source_ids:
            return []
        return self.db.query(GEOKnowledgeSource).filter(
            GEOKnowledgeSource.user_id == user_id,
            GEOKnowledgeSource.knowledge_base_id == knowledge_base_id,
            GEOKnowledgeSource.id.in_(source_ids),
        ).all()

    def get_revision(self, user_id: int, revision_id: int) -> GEOKnowledgeRevision | None:
        return self.db.query(GEOKnowledgeRevision).filter_by(id=revision_id, user_id=user_id).first()

    def list_revisions(
        self,
        user_id: int,
        entry_id: int | None = None,
        revision_ids: list[int] | None = None,
        skip: int = 0,
        limit: int = 100,
        offset: int | None = None,
    ) -> list[GEOKnowledgeRevision]:
        query = self.db.query(GEOKnowledgeRevision).filter_by(user_id=user_id)
        if entry_id is not None:
            query = query.filter_by(entry_id=entry_id)
        if revision_ids is not None:
            query = query.filter(GEOKnowledgeRevision.id.in_(revision_ids))
        actual_offset = skip if offset is None else offset
        return query.order_by(GEOKnowledgeRevision.created_at.desc()).offset(actual_offset).limit(limit).all()

    def list_revision_sources(self, user_id: int, revision_id: int) -> list[GEOKnowledgeSource]:
        return self.db.query(GEOKnowledgeSource).join(GEOKnowledgeRevisionSource).filter(
            GEOKnowledgeRevisionSource.user_id == user_id,
            GEOKnowledgeRevisionSource.revision_id == revision_id,
            GEOKnowledgeSource.user_id == user_id,
        ).order_by(GEOKnowledgeSource.id).all()

    def update_revision_status(
        self,
        user_id: int,
        revision_id: int,
        status: RevisionStatus,
        reason: str | None = None,
        actor_id: int | None = None,
        now: datetime | None = None,
    ) -> GEOKnowledgeRevision | None:
        revision = self.get_revision(user_id, revision_id)
        if revision is None:
            return None
        transitions = {
            "draft": {"pending_review"},
            "pending_review": {"approved", "rejected"},
            "approved": {"expired"},
            "rejected": set(),
            "expired": set(),
        }
        if status not in transitions[revision.review_status]:
            raise InvalidRevisionTransitionError(
                f"修订不能从 {revision.review_status} 转换为 {status}",
            )
        transition_time = now or datetime.now(timezone.utc)
        actor = actor_id or user_id
        revision.__dict__["_geo_status_transition_allowed"] = True
        revision.review_status = status
        if status == "pending_review":
            revision.submitted_by = actor
            revision.submitted_at = transition_time
        else:
            revision.reviewed_by = actor
            revision.reviewed_at = transition_time
            revision.review_reason = reason
        return self._commit(revision)

    def create_snapshot(
        self,
        user_id: int,
        knowledge_base_id: int,
        campaign_id: int,
        snapshot_hash: str,
        member_manifest: SnapshotManifest,
        created_by: int | None = None,
    ) -> GEOKnowledgeSnapshot | None:
        knowledge_base = self.get_knowledge_base(user_id, knowledge_base_id)
        if knowledge_base is None or knowledge_base.campaign_id != campaign_id:
            return None
        existing = self.db.query(GEOKnowledgeSnapshot).filter_by(
            user_id=user_id,
            campaign_id=campaign_id,
            snapshot_hash=snapshot_hash,
        ).first()
        if existing is not None:
            return existing
        snapshot = GEOKnowledgeSnapshot(
            user_id=user_id,
            campaign_id=campaign_id,
            knowledge_base_id=knowledge_base_id,
            snapshot_hash=snapshot_hash,
            member_count=len(member_manifest["members"]),
            member_manifest=member_manifest,
            created_by=created_by or user_id,
        )
        self.db.add(snapshot)
        return self._commit(snapshot)

    def get_snapshot(self, user_id: int, snapshot_id: int) -> GEOKnowledgeSnapshot | None:
        return self.db.query(GEOKnowledgeSnapshot).filter_by(id=snapshot_id, user_id=user_id).first()

    def list_snapshots(
        self,
        user_id: int,
        knowledge_base_id: int | None = None,
        campaign_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
        offset: int | None = None,
    ) -> list[GEOKnowledgeSnapshot]:
        query = self.db.query(GEOKnowledgeSnapshot).filter_by(user_id=user_id)
        if knowledge_base_id is not None:
            query = query.filter_by(knowledge_base_id=knowledge_base_id)
        if campaign_id is not None:
            query = query.filter_by(campaign_id=campaign_id)
        actual_offset = skip if offset is None else offset
        return query.order_by(GEOKnowledgeSnapshot.created_at.desc()).offset(actual_offset).limit(limit).all()
