import hashlib
import json
from datetime import datetime, timezone
from typing import Literal

from fastapi import Depends
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.models.geo_trusted_models import (
    GEOBrandProfile,
    GEOCampaign,
    GEOKnowledgeBase,
    GEOKnowledgeEntry,
    GEOKnowledgeRevision,
    GEOKnowledgeSnapshot,
    GEOKnowledgeSource,
)
from backend.repositories.geo_knowledge_repository import (
    GEOKnowledgeRepository,
    RevisionMember,
    SnapshotManifest,
)
from backend.schemas.geo_trusted import (
    BrandCreate,
    BrandPatch,
    KnowledgeBaseCreate,
    KnowledgeEntryCreate,
    KnowledgeEntryPatch,
    RevisionCreate,
    SourceCreate,
)

ReviewDecision = Literal["approve", "reject"]


class KnowledgeResourceNotFoundError(RuntimeError):
    pass


class SnapshotIneligibleRevisionError(RuntimeError):
    pass


class GEOKnowledgeService:
    def __init__(self, db: Session) -> None:
        self.repository = GEOKnowledgeRepository(db)

    def create_brand_profile(self, user_id: int, data: BrandCreate) -> GEOBrandProfile:
        return self.repository.create_brand_profile(user_id, data)

    def get_brand_profile(self, user_id: int, profile_id: int) -> GEOBrandProfile | None:
        return self.repository.get_brand_profile(user_id, profile_id)

    def list_brand_profiles(self, user_id: int) -> list[GEOBrandProfile]:
        return self.repository.list_brand_profiles(user_id, limit=10_000)

    def update_brand_profile(self, user_id: int, profile_id: int, data: BrandPatch) -> GEOBrandProfile | None:
        return self.repository.update_brand_profile(user_id, profile_id, data)

    def get_campaign(self, user_id: int, brand_profile_id: int) -> GEOCampaign | None:
        return self.repository.get_campaign(user_id, brand_profile_id)

    def create_knowledge_base(
        self,
        user_id: int,
        campaign_id: int,
        brand_profile_id: int,
        data: KnowledgeBaseCreate,
    ) -> GEOKnowledgeBase | None:
        return self.repository.create_knowledge_base(user_id, campaign_id, brand_profile_id, data)

    def list_knowledge_bases(self, user_id: int, brand_profile_id: int) -> list[GEOKnowledgeBase]:
        return self.repository.list_knowledge_bases(
            user_id,
            brand_profile_id=brand_profile_id,
            limit=10_000,
        )

    def get_knowledge_base(self, user_id: int, knowledge_base_id: int) -> GEOKnowledgeBase | None:
        return self.repository.get_knowledge_base(user_id, knowledge_base_id)

    def create_entry(self, user_id: int, knowledge_base_id: int, data: KnowledgeEntryCreate) -> GEOKnowledgeEntry | None:
        return self.repository.create_entry(user_id, knowledge_base_id, data)

    def list_entries(self, user_id: int, knowledge_base_id: int) -> list[GEOKnowledgeEntry]:
        return self.repository.list_entries(user_id, knowledge_base_id, limit=10_000)

    def get_entry(self, user_id: int, entry_id: int) -> GEOKnowledgeEntry | None:
        return self.repository.get_entry(user_id, entry_id)

    def update_entry(self, user_id: int, entry_id: int, data: KnowledgeEntryPatch) -> GEOKnowledgeEntry | None:
        return self.repository.update_entry(user_id, entry_id, data)

    def create_revision(
        self,
        entry_id: int,
        user_id: int,
        data: RevisionCreate,
    ) -> GEOKnowledgeRevision | None:
        content_hash = hashlib.sha256(data.content.encode("utf-8")).hexdigest()
        return self.repository.create_revision(
            user_id,
            entry_id,
            data,
            content_hash=content_hash,
        )

    def submit_revision(self, entry_id: int, user_id: int) -> GEOKnowledgeRevision:
        revisions = self.repository.list_revisions(user_id, entry_id)
        draft = next((revision for revision in revisions if revision.review_status == "draft"), None)
        if draft is None:
            raise KnowledgeResourceNotFoundError("没有可提交的草稿修订")
        return self._submit_revision_by_id(draft.id, user_id)

    def submit_revision_by_id(self, revision_id: int, user_id: int) -> GEOKnowledgeRevision:
        return self._submit_revision_by_id(revision_id, user_id)

    def _submit_revision_by_id(self, revision_id: int, user_id: int) -> GEOKnowledgeRevision:
        updated = self.repository.update_revision_status(user_id, revision_id, "pending_review")
        if updated is None:
            raise KnowledgeResourceNotFoundError("知识修订不存在")
        return updated

    def get_revision(self, user_id: int, revision_id: int) -> GEOKnowledgeRevision | None:
        return self.repository.get_revision(user_id, revision_id)

    def list_revisions(self, user_id: int, entry_id: int) -> list[GEOKnowledgeRevision]:
        return self.repository.list_revisions(user_id, entry_id, limit=10_000)

    def list_revision_sources(self, user_id: int, revision_id: int) -> list[GEOKnowledgeSource]:
        return self.repository.list_revision_sources(user_id, revision_id)

    def review_revision(
        self,
        revision_id: int,
        user_id: int,
        decision: ReviewDecision,
        reason: str,
    ) -> GEOKnowledgeRevision:
        status = "approved" if decision == "approve" else "rejected"
        updated = self.repository.update_revision_status(user_id, revision_id, status, reason)
        if updated is None:
            raise KnowledgeResourceNotFoundError("知识修订不存在")
        return updated

    def expire_revision(self, revision_id: int, user_id: int, reason: str) -> GEOKnowledgeRevision:
        updated = self.repository.update_revision_status(user_id, revision_id, "expired", reason)
        if updated is None:
            raise KnowledgeResourceNotFoundError("知识修订不存在")
        return updated

    def create_source(self, user_id: int, knowledge_base_id: int, data: SourceCreate) -> GEOKnowledgeSource | None:
        return self.repository.create_source(user_id, knowledge_base_id, data)

    def list_sources(self, user_id: int, knowledge_base_id: int) -> list[GEOKnowledgeSource]:
        return self.repository.list_sources(user_id, knowledge_base_id, limit=10_000)

    def get_snapshot(self, user_id: int, snapshot_id: int) -> GEOKnowledgeSnapshot | None:
        return self.repository.get_snapshot(user_id, snapshot_id)

    def create_snapshot(
        self,
        knowledge_base_id: int,
        user_id: int,
        revision_ids: list[int],
    ) -> GEOKnowledgeSnapshot:
        if not revision_ids:
            raise SnapshotIneligibleRevisionError("快照至少需要一个修订")
        knowledge_base = self.repository.get_knowledge_base(user_id, knowledge_base_id)
        if knowledge_base is None:
            raise KnowledgeResourceNotFoundError("知识库不存在")
        revisions = [self.repository.get_revision(user_id, revision_id) for revision_id in revision_ids]
        if any(revision is None for revision in revisions):
            raise KnowledgeResourceNotFoundError("知识修订不存在")
        now = datetime.now(timezone.utc)
        seen_entries: set[int] = set()
        members: list[RevisionMember] = []
        for revision in revisions:
            if revision is None:
                raise KnowledgeResourceNotFoundError("知识修订不存在")
            entry = self.repository.get_entry(user_id, revision.entry_id)
            expires_at = revision.expires_at
            if expires_at is not None and expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            eligible = (
                entry is not None
                and entry.knowledge_base_id == knowledge_base_id
                and revision.review_status == "approved"
                and (expires_at is None or expires_at > now)
                and revision.entry_id not in seen_entries
            )
            if not eligible:
                raise SnapshotIneligibleRevisionError("快照包含不符合条件的修订")
            sources = self.repository.list_revision_sources(user_id, revision.id)
            members.append(RevisionMember(
                entry_id=revision.entry_id,
                revision_id=revision.id,
                revision_no=revision.revision_no,
                content_hash=revision.content_hash,
                source_ids=[source.id for source in sources],
                source_hashes=sorted(source.content_hash for source in sources),
            ))
            seen_entries.add(revision.entry_id)
        members.sort(key=lambda member: (member["entry_id"], member["revision_id"]))
        manifest = SnapshotManifest(schema_version=1, members=members)
        canonical_json = json.dumps(
            manifest,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        snapshot_hash = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
        snapshot = self.repository.create_snapshot(
            user_id,
            knowledge_base_id,
            knowledge_base.campaign_id,
            snapshot_hash,
            manifest,
        )
        if snapshot is None:
            raise KnowledgeResourceNotFoundError("知识库不存在")
        return snapshot


def get_geo_knowledge_service(db: Session = Depends(get_db)) -> GEOKnowledgeService:
    return GEOKnowledgeService(db)
