from typing import TypeVar

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import (
    GEOBrandProfile,
    GEOCampaign,
    GEOKnowledgeBase,
    GEOKnowledgeEntry,
    GEOKnowledgeSource,
)
from backend.schemas.geo_trusted import (
    BrandCreate,
    BrandPatch,
    KnowledgeBaseCreate,
    KnowledgeEntryCreate,
    KnowledgeEntryPatch,
    SourceCreate,
)

ModelT = TypeVar("ModelT")


class _KnowledgeCatalogRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _commit(self, instance: ModelT) -> ModelT:
        try:
            self.db.commit()
            self.db.refresh(instance)
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return instance

    def create_brand_profile(self, user_id: int, data: BrandCreate) -> GEOBrandProfile:
        profile = GEOBrandProfile(
            user_id=user_id,
            canonical_name=data.canonical_name,
            website_url=data.website_url,
            locale=data.locale,
            aliases={"schema_version": 1, "aliases": data.aliases or []},
        )
        self.db.add(profile)
        try:
            self.db.flush()
            self.db.add(GEOCampaign(
                user_id=user_id,
                brand_profile_id=profile.id,
                name=data.campaign_name,
                status="draft",
                locale=data.locale,
            ))
            self.db.commit()
            self.db.refresh(profile)
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return profile

    def get_brand_profile(self, user_id: int, profile_id: int) -> GEOBrandProfile | None:
        return self.db.query(GEOBrandProfile).filter_by(id=profile_id, user_id=user_id).first()

    def list_brand_profiles(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        offset: int | None = None,
    ) -> list[GEOBrandProfile]:
        actual_offset = skip if offset is None else offset
        return self.db.query(GEOBrandProfile).filter_by(user_id=user_id).order_by(
            GEOBrandProfile.id.desc(),
        ).offset(actual_offset).limit(limit).all()

    def update_brand_profile(self, user_id: int, profile_id: int, data: BrandPatch) -> GEOBrandProfile | None:
        profile = self.get_brand_profile(user_id, profile_id)
        if profile is None:
            return None
        values = data.model_dump(exclude_unset=True)
        if "aliases" in values:
            values["aliases"] = {"schema_version": 1, "aliases": values["aliases"] or []}
        for field, value in values.items():
            setattr(profile, field, value)
        return self._commit(profile)

    def get_campaign(self, user_id: int, brand_profile_id: int) -> GEOCampaign | None:
        return self.db.query(GEOCampaign).filter_by(
            user_id=user_id,
            brand_profile_id=brand_profile_id,
        ).first()

    def create_knowledge_base(
        self,
        user_id: int,
        campaign_id: int,
        brand_profile_id: int,
        data: KnowledgeBaseCreate,
    ) -> GEOKnowledgeBase | None:
        campaign = self.get_campaign(user_id, brand_profile_id)
        if campaign is None or campaign.id != campaign_id:
            return None
        knowledge_base = GEOKnowledgeBase(
            user_id=user_id,
            campaign_id=campaign_id,
            brand_profile_id=brand_profile_id,
            name=data.name,
            locale=data.locale,
            status="active",
        )
        self.db.add(knowledge_base)
        return self._commit(knowledge_base)

    def list_knowledge_bases(
        self,
        user_id: int,
        campaign_id: int | None = None,
        brand_profile_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
        offset: int | None = None,
    ) -> list[GEOKnowledgeBase]:
        query = self.db.query(GEOKnowledgeBase).filter_by(user_id=user_id)
        if campaign_id is not None:
            query = query.filter_by(campaign_id=campaign_id)
        if brand_profile_id is not None:
            query = query.filter_by(brand_profile_id=brand_profile_id)
        actual_offset = skip if offset is None else offset
        return query.order_by(GEOKnowledgeBase.id.desc()).offset(actual_offset).limit(limit).all()

    def get_knowledge_base(self, user_id: int, knowledge_base_id: int) -> GEOKnowledgeBase | None:
        return self.db.query(GEOKnowledgeBase).filter_by(id=knowledge_base_id, user_id=user_id).first()

    def create_entry(self, user_id: int, knowledge_base_id: int, data: KnowledgeEntryCreate) -> GEOKnowledgeEntry | None:
        if self.get_knowledge_base(user_id, knowledge_base_id) is None:
            return None
        entry = GEOKnowledgeEntry(
            user_id=user_id,
            knowledge_base_id=knowledge_base_id,
            entry_key=data.entry_key,
            entry_type=data.entry_type,
            title=data.title,
            is_active=True,
        )
        self.db.add(entry)
        return self._commit(entry)

    def list_entries(
        self,
        user_id: int,
        knowledge_base_id: int,
        skip: int = 0,
        limit: int = 100,
        offset: int | None = None,
    ) -> list[GEOKnowledgeEntry]:
        actual_offset = skip if offset is None else offset
        return self.db.query(GEOKnowledgeEntry).filter_by(
            user_id=user_id,
            knowledge_base_id=knowledge_base_id,
        ).order_by(GEOKnowledgeEntry.id.desc()).offset(actual_offset).limit(limit).all()

    def get_entry(self, user_id: int, entry_id: int) -> GEOKnowledgeEntry | None:
        return self.db.query(GEOKnowledgeEntry).filter_by(id=entry_id, user_id=user_id).first()

    def update_entry(self, user_id: int, entry_id: int, data: KnowledgeEntryPatch) -> GEOKnowledgeEntry | None:
        entry = self.get_entry(user_id, entry_id)
        if entry is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(entry, field, value)
        return self._commit(entry)

    def create_source(self, user_id: int, knowledge_base_id: int, data: SourceCreate) -> GEOKnowledgeSource | None:
        if self.get_knowledge_base(user_id, knowledge_base_id) is None:
            return None
        source = GEOKnowledgeSource(
            user_id=user_id,
            knowledge_base_id=knowledge_base_id,
            source_type=data.source_type,
            title=data.title,
            publisher=data.publisher,
            source_url=data.source_url,
            content_hash=data.content_hash,
            published_at=data.published_at,
        )
        self.db.add(source)
        return self._commit(source)

    def list_sources(
        self,
        user_id: int,
        knowledge_base_id: int,
        skip: int = 0,
        limit: int = 100,
        offset: int | None = None,
    ) -> list[GEOKnowledgeSource]:
        actual_offset = skip if offset is None else offset
        return self.db.query(GEOKnowledgeSource).filter_by(
            user_id=user_id,
            knowledge_base_id=knowledge_base_id,
        ).order_by(GEOKnowledgeSource.id.desc()).offset(actual_offset).limit(limit).all()

    def get_source(self, user_id: int, source_id: int) -> GEOKnowledgeSource | None:
        return self.db.query(GEOKnowledgeSource).filter_by(id=source_id, user_id=user_id).first()
