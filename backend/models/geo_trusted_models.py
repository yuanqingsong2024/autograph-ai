"""
可信 GEO 闭环 ORM 模型

严格遵循设计第 6 节全部表定义：
- 所有实体使用整数 id 主键，直接保存 user_id
- 不可变表（Revision/Snapshot/Result/Evidence/AssetVersion/AuditLog）无 updated_at
- 可变表含 created_at/updated_at
- JSON 顶层含 schema_version
- 内容哈希统一使用 SHA-256 十六进制小写
- FK 删除策略为 restrict

复用现有 backend/models/db_models 的 Base 实例。
"""

from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Boolean,
    UniqueConstraint, Index, CheckConstraint, BigInteger, JSON, LargeBinary
)
from sqlalchemy.orm import relationship

from backend.models.db_models import Base


# =============================================================================
# 共享常量（机器可检验契约 — 设计第 13 节）
# =============================================================================

# 枚举值 — 设计 6.1-6.5
ENTRY_TYPES = (
    "brand_fact", "product", "service", "case",
    "qualification", "prohibited_claim", "competitor",
)
REVIEW_STATUSES = ("draft", "pending_review", "approved", "rejected", "expired")
CAMPAIGN_STATUSES = ("draft", "active", "paused", "completed")
KNOWLEDGE_BASE_STATUSES = ("active", "archived")
QUESTION_SET_STATUSES = ("draft", "frozen", "archived")
SOURCE_TYPES = ("model_api", "manual_import", "browser_automation", "generic_web_search")
SAMPLING_RUN_STATUSES = (
    "queued", "running", "succeeded", "partial_failed",
    "failed", "cancelled", "needs_user_action",
)
SAMPLING_RESULT_STATUSES = ("succeeded", "failed", "cancelled", "needs_user_action", "unparseable")
SAMPLING_PURPOSE = ("baseline", "retest", "ad_hoc")
EVIDENCE_TYPES = (
    "raw_response", "screenshot", "import_file",
    "provider_receipt", "source_file",
)
GENERATION_TYPES = ("article", "faq", "product_comparison", "video_script")
GENERATION_JOB_STATUSES = (
    "queued", "running", "succeeded", "failed", "cancelled", "needs_user_action",
)
ASSET_STATUSES = ("draft", "pending_review", "approved", "published", "monitoring")
ASSET_VERSION_APPROVAL_STATUSES = ("draft", "pending_review", "approved", "rejected")
PUBLICATION_STATUSES = (
    "queued", "publishing", "published", "failed",
    "awaiting_manual_confirmation", "recorded_only",
)
MONITORING_SCHEDULE_STATUSES = ("active", "paused", "completed")
SOURCE_TYPE_CATEGORIES = ("url", "file", "manual_record")
BROWSER_CREDENTIAL_TOS_CHECKLIST_KEYS = (
    "tos_accepted", "data_retention_agreed", "allowlist_confirmed",
    "rate_limit_configured", "abuse_policy_acknowledged",
)

# 设计第 6 节规定的表名
GEO_TRUSTED_TABLES = {
    "geo_campaigns", "geo_brand_profiles", "geo_knowledge_bases",
    "geo_knowledge_entries", "geo_knowledge_revisions", "geo_knowledge_sources",
    "geo_knowledge_revision_sources", "geo_knowledge_snapshots",
    "geo_question_sets", "geo_questions", "geo_sampling_runs",
    "geo_sampling_results", "geo_evidence_attachments",
    "geo_generation_jobs", "geo_content_assets", "geo_asset_versions",
    "geo_publication_executions", "geo_monitoring_schedules",
    "geo_audit_logs", "geo_browser_credentials",
}

# 设计第 13 节规定的五个指标
METRIC_NAMES = (
    "mention_rate", "first_recommend_rate", "average_rank",
    "citation_rate", "fact_accuracy",
)


# =============================================================================
# 6.2 聚合与品牌表
# =============================================================================

class GEOCampaign(Base):
    """GEO 活动 — 五项功能共享的聚合根"""
    __tablename__ = "geo_campaigns"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    brand_profile_id = Column(Integer, ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    status = Column(String(20), nullable=False, default="draft")  # draft/active/paused/completed
    locale = Column(String(16), nullable=False)
    target_markets = Column(JSON, nullable=True)  # {"schema_version": 1, "region_codes": [...]}
    sampling_budget = Column(JSON, nullable=True)
    report_branding = Column(JSON)
    settings = Column(JSON, nullable=True)  # {"schema_version": 1, "feature_flags": {...}}
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_campaign_user_name"),
        Index("ix_campaign_user_status", "user_id", "status"),
        Index("ix_campaign_user_updated", "user_id", "updated_at"),
        CheckConstraint("status IN ('draft', 'active', 'paused', 'completed')", name="ck_campaign_status"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    brand_profile = relationship("GEOBrandProfile", back_populates="campaign", uselist=False)
    knowledge_bases = relationship("GEOKnowledgeBase", back_populates="campaign", cascade="all, delete-orphan")
    question_sets = relationship("GEOQuestionSet", back_populates="campaign", cascade="all, delete-orphan")
    sampling_runs = relationship("GEOSamplingRun", back_populates="campaign", cascade="all, delete-orphan")
    assets = relationship("GEOContentAsset", back_populates="campaign", cascade="all, delete-orphan")
    monitoring_schedules = relationship("GEOMonitoringSchedule", back_populates="campaign", cascade="all, delete-orphan")


class GEOBrandProfile(Base):
    """品牌 Profile — Campaign 唯一绑定的品牌身份"""
    __tablename__ = "geo_brand_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    canonical_name = Column(String(200), nullable=False)
    website_url = Column(String(1000), nullable=True)
    locale = Column(String(16), nullable=False)
    aliases = Column(JSON, nullable=True)  # {"schema_version": 1, "aliases": [...]}
    industry = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "canonical_name", "locale", name="uq_brand_profile_user_name_locale"),
        Index("ix_brand_profile_user_updated", "user_id", "updated_at"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign", back_populates="brand_profile", uselist=False)
    knowledge_bases = relationship("GEOKnowledgeBase", back_populates="brand_profile", cascade="all, delete-orphan")
    question_sets = relationship("GEOQuestionSet", back_populates="brand_profile", cascade="all, delete-orphan")


# =============================================================================
# 6.3 知识域实体
# =============================================================================

class GEOKnowledgeBase(Base):
    """知识库 — 品牌知识容器"""
    __tablename__ = "geo_knowledge_bases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    brand_profile_id = Column(Integer, ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"), nullable=False)
    name = Column(String(200), nullable=False)
    locale = Column(String(16), nullable=False)
    status = Column(String(20), nullable=False, default="active")  # active/archived
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "campaign_id", "locale", "status", name="uq_knowledge_base_user_campaign_locale_status"),
        Index("ix_knowledge_base_user_brand", "user_id", "brand_profile_id"),
        Index("ix_knowledge_base_user_updated", "user_id", "updated_at"),
        CheckConstraint("status IN ('active', 'archived')", name="ck_knowledge_base_status"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign", back_populates="knowledge_bases")
    brand_profile = relationship("GEOBrandProfile", back_populates="knowledge_bases")
    entries = relationship("GEOKnowledgeEntry", back_populates="knowledge_base", cascade="all, delete-orphan")
    sources = relationship("GEOKnowledgeSource", back_populates="knowledge_base", cascade="all, delete-orphan")
    snapshots = relationship("GEOKnowledgeSnapshot", back_populates="knowledge_base", cascade="all, delete-orphan")


class GEOKnowledgeEntry(Base):
    """知识条目 — 七类事实的可编辑逻辑容器"""
    __tablename__ = "geo_knowledge_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    knowledge_base_id = Column(Integer, ForeignKey("geo_knowledge_bases.id", ondelete="RESTRICT"), nullable=False)
    entry_key = Column(String(160), nullable=False)
    entry_type = Column(String(32), nullable=False)
    title = Column(String(300), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "knowledge_base_id", "entry_key", name="uq_knowledge_entry_key"),
        Index("ix_knowledge_entry_type", "user_id", "knowledge_base_id", "entry_type", "is_active"),
        CheckConstraint(
            "entry_type IN ('brand_fact', 'product', 'service', 'case', "
            "'qualification', 'prohibited_claim', 'competitor')",
            name="ck_knowledge_entry_type",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    knowledge_base = relationship("GEOKnowledgeBase", back_populates="entries")
    revisions = relationship("GEOKnowledgeRevision", back_populates="entry", cascade="all, delete-orphan")


class GEOKnowledgeRevision(Base):
    """知识修订 — 不可变事实内容"""
    __tablename__ = "geo_knowledge_revisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    entry_id = Column(Integer, ForeignKey("geo_knowledge_entries.id", ondelete="RESTRICT"), nullable=False, index=True)
    revision_no = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False)
    review_status = Column(String(24), nullable=False, default="draft")
    valid_from = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    submitted_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    review_reason = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    # 无 updated_at — 不可变

    __table_args__ = (
        UniqueConstraint("user_id", "entry_id", "revision_no", name="uq_revision_no"),
        UniqueConstraint("user_id", "entry_id", "content_hash", name="uq_revision_content_hash"),
        Index("ix_revision_status_expires", "user_id", "review_status", "expires_at"),
        Index("ix_revision_entry_created", "user_id", "entry_id", "created_at"),
        CheckConstraint(
            "review_status IN ('draft', 'pending_review', 'approved', 'rejected', 'expired')",
            name="ck_revision_review_status",
        ),
        CheckConstraint(
            "expires_at IS NULL OR (valid_from IS NOT NULL AND expires_at > valid_from)",
            name="ck_revision_valid_range",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    entry = relationship("GEOKnowledgeEntry", back_populates="revisions")
    created_by_user = relationship("User", foreign_keys=[created_by])
    sources = relationship("GEOKnowledgeRevisionSource", back_populates="revision", cascade="all, delete-orphan")


class GEOKnowledgeSource(Base):
    """知识来源 — 来源记录"""
    __tablename__ = "geo_knowledge_sources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    knowledge_base_id = Column(Integer, ForeignKey("geo_knowledge_bases.id", ondelete="RESTRICT"), nullable=False)
    source_type = Column(String(24), nullable=False)  # url/file/manual_record
    title = Column(String(500), nullable=False)
    publisher = Column(String(300), nullable=True)
    source_url = Column(String(1000), nullable=True)
    attachment_id = Column(Integer, ForeignKey("geo_evidence_attachments.id", ondelete="SET NULL"), nullable=True)
    content_hash = Column(String(64), nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)
    retrieved_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    metadata_json = Column(JSON, nullable=True)  # {"schema_version": 1, "mime": "...", "language": "..."}
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "knowledge_base_id", "content_hash", name="uq_source_content_hash"),
        Index("ix_source_user_base_type", "user_id", "knowledge_base_id", "source_type"),
        CheckConstraint(
            "source_type IN ('url', 'file', 'manual_record')",
            name="ck_source_source_type",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    knowledge_base = relationship("GEOKnowledgeBase", back_populates="sources")
    revisions = relationship("GEOKnowledgeRevisionSource", back_populates="source", cascade="all, delete-orphan")


class GEOKnowledgeRevisionSource(Base):
    """修订-来源关联表"""
    __tablename__ = "geo_knowledge_revision_sources"

    revision_id = Column(Integer, ForeignKey("geo_knowledge_revisions.id", ondelete="RESTRICT"), primary_key=True, nullable=False)
    source_id = Column(Integer, ForeignKey("geo_knowledge_sources.id", ondelete="RESTRICT"), primary_key=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_revsrc_user_source", "user_id", "source_id"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    revision = relationship("GEOKnowledgeRevision", back_populates="sources")
    source = relationship("GEOKnowledgeSource", back_populates="revisions")


class GEOKnowledgeSnapshot(Base):
    """知识快照 — 创建后不可变"""
    __tablename__ = "geo_knowledge_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    knowledge_base_id = Column(Integer, ForeignKey("geo_knowledge_bases.id", ondelete="RESTRICT"), nullable=False)
    snapshot_hash = Column(String(64), nullable=False)
    member_count = Column(Integer, nullable=False)
    member_manifest = Column(JSON, nullable=False)  # {"schema_version": 1, "members": [...]}
    created_by = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    # 无 updated_at — 不可变

    __table_args__ = (
        UniqueConstraint("user_id", "campaign_id", "snapshot_hash", name="uq_snapshot_hash"),
        Index("ix_snapshot_user_campaign_created", "user_id", "campaign_id", "created_at"),
        CheckConstraint("member_count > 0", name="ck_snapshot_member_count"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign")
    knowledge_base = relationship("GEOKnowledgeBase", back_populates="snapshots")
    created_by_user = relationship("User", foreign_keys=[created_by])


# =============================================================================
# 6.4 采样域实体
# =============================================================================

class GEOQuestionSet(Base):
    """问题集 — 版本化容器"""
    __tablename__ = "geo_question_sets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    brand_profile_id = Column(Integer, ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"), nullable=False)
    name = Column(String(200), nullable=False)
    locale = Column(String(16), nullable=False)
    version = Column(Integer, nullable=False)
    status = Column(String(16), nullable=False, default="draft")
    set_hash = Column(String(64), nullable=True)  # frozen 时非空
    frozen_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    frozen_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "campaign_id", "version", name="uq_question_set_version"),
        UniqueConstraint("user_id", "campaign_id", "set_hash", name="uq_question_set_hash"),
        Index("ix_question_set_user_campaign_status", "user_id", "campaign_id", "status"),
        CheckConstraint(
            "status IN ('draft', 'frozen', 'archived')",
            name="ck_question_set_status",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign", back_populates="question_sets")
    brand_profile = relationship("GEOBrandProfile", back_populates="question_sets")
    questions = relationship("GEOQuestion", back_populates="question_set", cascade="all, delete-orphan")
    sampling_runs = relationship("GEOSamplingRun", back_populates="question_set")


class GEOQuestion(Base):
    """问题 — 单个问题"""
    __tablename__ = "geo_questions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    question_set_id = Column(Integer, ForeignKey("geo_question_sets.id", ondelete="RESTRICT"), nullable=False)
    position = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    question_hash = Column(String(64), nullable=False)
    locale = Column(String(16), nullable=False)
    intent = Column(String(64), nullable=False)
    target_entity = Column(String(200), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "question_set_id", "position", name="uq_question_position"),
        UniqueConstraint("user_id", "question_set_id", "question_hash", name="uq_question_hash"),
        Index("ix_question_user_set_active", "user_id", "question_set_id", "is_active"),
        CheckConstraint("position > 0", name="ck_question_position"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    question_set = relationship("GEOQuestionSet", back_populates="questions")


class GEOSamplingRun(Base):
    """采样运行 — 持久化采样执行"""
    __tablename__ = "geo_sampling_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    question_set_id = Column(Integer, ForeignKey("geo_question_sets.id", ondelete="RESTRICT"), nullable=False)
    question_set_version = Column(Integer, nullable=False)
    set_hash = Column(String(64), nullable=False)
    source_type = Column(String(32), nullable=False)
    provider = Column(String(100), nullable=True)
    platform = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    sample_label = Column(String(64), nullable=False)
    purpose = Column(String(16), nullable=False, default="ad_hoc")
    status = Column(String(32), nullable=False, default="queued")
    window_start = Column(DateTime(timezone=True), nullable=False)
    window_end = Column(DateTime(timezone=True), nullable=False)
    config_hash = Column(String(64), nullable=False)
    request_hash = Column(String(64), nullable=False)
    config_snapshot = Column(JSON, nullable=True)  # {"schema_version": 1, ...}
    import_batch_id = Column(String(64), nullable=True, unique=True)
    operator_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    import_attachment_id = Column(Integer, ForeignKey("geo_evidence_attachments.id", ondelete="SET NULL"), nullable=True)
    total_count = Column(Integer, nullable=False, default=0)
    succeeded_count = Column(Integer, nullable=False, default=0)
    failed_count = Column(Integer, nullable=False, default=0)
    error_code = Column(String(64), nullable=True)
    error_summary = Column(Text, nullable=True)
    lease_owner = Column(String(100), nullable=True)
    lease_expires_at = Column(DateTime(timezone=True), nullable=True)
    attempt_count = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "request_hash", name="uq_sampling_run_request_hash"),
        Index("ix_sampling_run_user_status_created", "user_id", "status", "created_at"),
        Index("ix_sampling_run_campaign_purpose_window", "user_id", "campaign_id", "purpose", "window_end"),
        Index("ix_sampling_run_lease", "status", "lease_expires_at"),
        CheckConstraint(
            "source_type IN ('model_api', 'manual_import', 'browser_automation', 'generic_web_search')",
            name="ck_sampling_run_source_type",
        ),
        CheckConstraint(
            "purpose IN ('baseline', 'retest', 'ad_hoc')",
            name="ck_sampling_run_purpose",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'partial_failed', 'failed', 'cancelled', 'needs_user_action')",
            name="ck_sampling_run_status",
        ),
        CheckConstraint("window_end > window_start", name="ck_sampling_run_window"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign", back_populates="sampling_runs")
    question_set = relationship("GEOQuestionSet", back_populates="sampling_runs")
    results = relationship("GEOSamplingResult", back_populates="run", cascade="all, delete-orphan")


class GEOSamplingResult(Base):
    """采样结果 — 不可变，每个问题一条"""
    __tablename__ = "geo_sampling_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False)
    question_id = Column(Integer, ForeignKey("geo_questions.id", ondelete="RESTRICT"), nullable=False)
    source_type = Column(String(32), nullable=False)
    provider = Column(String(100), nullable=True)
    platform = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    status = Column(String(24), nullable=False)
    answer_text = Column(Text, nullable=True)
    answer_hash = Column(String(64), nullable=True)
    brand_mentioned = Column(Boolean, nullable=True)
    brand_rank = Column(Integer, nullable=True)
    has_parseable_citation = Column(Boolean, nullable=True)
    verified_fact_correct = Column(Integer, nullable=False, default=0)
    verified_fact_total = Column(Integer, nullable=False, default=0)
    parser_version = Column(String(64), nullable=False)
    raw_metadata = Column(JSON, nullable=True)  # {"schema_version": 1, ...}
    error_code = Column(String(64), nullable=True)
    error_summary = Column(Text, nullable=True)
    sampled_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    # 无 updated_at — 不可变

    __table_args__ = (
        UniqueConstraint("user_id", "run_id", "question_id", name="uq_sampling_result_run_question"),
        Index("ix_sampling_result_user_run_status", "user_id", "run_id", "status"),
        Index("ix_sampling_result_user_question", "user_id", "question_id", "sampled_at"),
        Index("ix_sampling_result_user_source", "user_id", "source_type", "platform", "model"),
        CheckConstraint(
            "status IN ('succeeded', 'failed', 'cancelled', 'needs_user_action', 'unparseable')",
            name="ck_sampling_result_status",
        ),
        CheckConstraint("brand_rank IS NULL OR brand_rank > 0", name="ck_sampling_result_rank"),
        CheckConstraint("verified_fact_correct >= 0 AND verified_fact_total >= 0 AND verified_fact_correct <= verified_fact_total", name="ck_sampling_result_fact"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    run = relationship("GEOSamplingRun", back_populates="results")
    question = relationship("GEOQuestion")
    evidence = relationship("GEOEvidenceAttachment", back_populates="result", cascade="all, delete-orphan")


class GEOEvidenceAttachment(Base):
    """证据附件 — 不可变，受控存储"""
    __tablename__ = "geo_evidence_attachments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False)
    result_id = Column(Integer, ForeignKey("geo_sampling_results.id", ondelete="SET NULL"), nullable=True)
    evidence_type = Column(String(32), nullable=False)
    storage_key = Column(String(500), nullable=False)
    content_hash = Column(String(64), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    mime_type = Column(String(100), nullable=False)
    encryption_key_ref = Column(String(200), nullable=True)
    retention_until = Column(DateTime(timezone=True), nullable=False)
    metadata_json = Column(JSON, nullable=True)  # {"schema_version": 1, ...}
    created_by = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    # 无 updated_at — 不可变

    __table_args__ = (
        UniqueConstraint("user_id", "storage_key", name="uq_evidence_storage_key"),
        UniqueConstraint("user_id", "content_hash", "evidence_type", "run_id", name="uq_evidence_content_hash_type_run"),
        Index("ix_evidence_user_run", "user_id", "run_id"),
        Index("ix_evidence_user_result", "user_id", "result_id"),
        Index("ix_evidence_retention", "retention_until"),
        CheckConstraint(
            "evidence_type IN ('raw_response', 'screenshot', 'import_file', 'provider_receipt', 'source_file')",
            name="ck_evidence_type",
        ),
        CheckConstraint("size_bytes > 0", name="ck_evidence_size"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    run = relationship("GEOSamplingRun", foreign_keys=[run_id])
    result = relationship("GEOSamplingResult", back_populates="evidence")
    created_by_user = relationship("User", foreign_keys=[created_by])


# =============================================================================
# 6.5 生成、资产、发布与监测
# =============================================================================

class GEOGenerationJob(Base):
    """生成任务 — 持久化编排"""
    __tablename__ = "geo_generation_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    knowledge_snapshot_id = Column(Integer, ForeignKey("geo_knowledge_snapshots.id", ondelete="RESTRICT"), nullable=False)
    question_set_id = Column(Integer, ForeignKey("geo_question_sets.id", ondelete="RESTRICT"), nullable=False)
    question_ids = Column(JSON, nullable=False)  # 有序 ID 数组，仅用于展示
    generation_type = Column(String(32), nullable=False)
    input_params = Column(JSON, nullable=True)  # {"schema_version": 1, ...}
    request_hash = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False, default="queued")
    quality_report = Column(JSON, nullable=True)  # {"schema_version": 1, "gates": {...}}
    asset_id = Column(Integer, ForeignKey("geo_content_assets.id", ondelete="SET NULL"), nullable=True)
    asset_version_id = Column(Integer, ForeignKey("geo_asset_versions.id", ondelete="SET NULL"), nullable=True)
    error_code = Column(String(64), nullable=True)
    error_summary = Column(Text, nullable=True)
    lease_owner = Column(String(100), nullable=True)
    lease_expires_at = Column(DateTime(timezone=True), nullable=True)
    attempt_count = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "request_hash", name="uq_generation_job_request_hash"),
        Index("ix_generation_job_user_campaign_status", "user_id", "campaign_id", "status"),
        Index("ix_generation_job_lease", "status", "lease_expires_at"),
        CheckConstraint(
            "generation_type IN ('article', 'faq', 'product_comparison', 'video_script')",
            name="ck_generation_type",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled', 'needs_user_action')",
            name="ck_generation_job_status",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign")
    knowledge_snapshot = relationship("GEOKnowledgeSnapshot")
    question_set = relationship("GEOQuestionSet")


class GEOContentAsset(Base):
    """内容资产 — 复用并收敛状态"""
    __tablename__ = "geo_content_assets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    title = Column(String(500), nullable=False)
    status = Column(String(20), nullable=False, default="draft")
    current_version_id = Column(Integer, ForeignKey("geo_asset_versions.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "campaign_id", "title", name="uq_asset_title"),
        Index("ix_asset_user_campaign_status", "user_id", "campaign_id", "status"),
        Index("ix_asset_user_updated", "user_id", "updated_at"),
        CheckConstraint(
            "status IN ('draft', 'pending_review', 'approved', 'published', 'monitoring')",
            name="ck_asset_status",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign", back_populates="assets")
    versions = relationship("GEOAssetVersion", back_populates="asset", cascade="all, delete-orphan",
                            foreign_keys="GEOAssetVersion.asset_id")
    current_version = relationship("GEOAssetVersion", foreign_keys=[current_version_id], post_update=True)


class GEOAssetVersion(Base):
    """资产版本 — 不可变"""
    __tablename__ = "geo_asset_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    asset_id = Column(Integer, ForeignKey("geo_content_assets.id", ondelete="RESTRICT"), nullable=False)
    knowledge_snapshot_id = Column(Integer, ForeignKey("geo_knowledge_snapshots.id", ondelete="SET NULL"), nullable=True)
    generation_job_id = Column(Integer, ForeignKey("geo_generation_jobs.id", ondelete="SET NULL"), nullable=True)
    version = Column(Integer, nullable=False)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False)
    knowledge_snapshot_hash = Column(String(64), nullable=True)
    question_ids = Column(JSON, nullable=True)  # 有序 ID 数组
    quality_report = Column(JSON, nullable=True)  # {"schema_version": 1, "gates": {...}}
    approval_status = Column(String(24), nullable=False, default="draft")
    approved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    review_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    # 无 updated_at — 批准后不可变

    __table_args__ = (
        UniqueConstraint("user_id", "asset_id", "version", name="uq_asset_version_no"),
        UniqueConstraint("user_id", "asset_id", "content_hash", name="uq_asset_version_hash"),
        Index("ix_asset_version_user_asset_approval", "user_id", "asset_id", "approval_status"),
        CheckConstraint(
            "approval_status IN ('draft', 'pending_review', 'approved', 'rejected')",
            name="ck_asset_version_approval_status",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    asset = relationship("GEOContentAsset", back_populates="versions", foreign_keys=[asset_id])
    knowledge_snapshot = relationship("GEOKnowledgeSnapshot")
    generation_job = relationship("GEOGenerationJob", foreign_keys=[generation_job_id])


class GEOPublicationExecution(Base):
    """发布执行 — 真实发布状态"""
    __tablename__ = "geo_publication_executions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    asset_version_id = Column(Integer, ForeignKey("geo_asset_versions.id", ondelete="RESTRICT"), nullable=False)
    channel = Column(String(100), nullable=False)
    status = Column(String(32), nullable=False, default="queued")
    idempotency_key = Column(String(64), nullable=False)
    request_hash = Column(String(64), nullable=False)
    platform_post_id = Column(String(200), nullable=True)
    publish_url = Column(String(1000), nullable=True)
    provider_receipt_hash = Column(String(64), nullable=True)
    attempt_count = Column(Integer, nullable=False, default=0)
    next_attempt_at = Column(DateTime(timezone=True), nullable=True)
    lease_owner = Column(String(100), nullable=True)
    lease_expires_at = Column(DateTime(timezone=True), nullable=True)
    error_code = Column(String(64), nullable=True)
    error_summary = Column(Text, nullable=True)
    receipt_metadata = Column(JSON, nullable=True)  # {"schema_version": 1, ...}
    published_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_publication_idempotency"),
        Index("ix_publication_user_status_retry", "user_id", "status", "next_attempt_at"),
        Index("ix_publication_user_asset_version", "user_id", "asset_version_id"),
        CheckConstraint(
            "status IN ('queued', 'publishing', 'published', 'failed', "
            "'awaiting_manual_confirmation', 'recorded_only')",
            name="ck_publication_status",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign")
    asset_version = relationship("GEOAssetVersion")


class GEOMonthlyIssue(Base):
    """站内月报收件箱。一期一条，重试只替换处理中的运行，不重复投递。"""
    __tablename__ = "geo_monthly_issues"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    campaign_id = Column(Integer, nullable=False)
    schedule_id = Column(Integer, nullable=False)
    period = Column(String(7), nullable=False)
    run_id = Column(Integer, nullable=False, unique=True)
    report_id = Column(Integer, unique=True)
    status = Column(String(24), nullable=False)
    attempts = Column(Integer, nullable=False, default=1)
    reason = Column(String(255))
    created_at = Column(DateTime(timezone=True), nullable=False)
    delivered_at = Column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("schedule_id", "period", name="uq_geo_issue_period"),
        Index("ix_geo_issue_owner", "user_id", "campaign_id"),
        Index("ix_geo_issue_status", "status"),
    )


class GEOProjectEvent(Base):
    """仅记录业务标识；回款必须关联已有到账记录。"""
    __tablename__ = "geo_project_events"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    campaign_id = Column(Integer, nullable=False)
    report_id = Column(Integer, nullable=False)
    kind = Column(String(24), nullable=False)
    receipt = Column(String(255), unique=True)
    amount_cny_minor = Column(Integer)
    created_at = Column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        Index("ix_geo_event_owner", "user_id", "campaign_id", "created_at"),
        UniqueConstraint("report_id", "kind", name="uq_geo_report_event"),
    )


class GEOMonitoringSchedule(Base):
    """监测计划 — 调度配置"""
    __tablename__ = "geo_monitoring_schedules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    asset_version_id = Column(Integer, ForeignKey("geo_asset_versions.id", ondelete="RESTRICT"), nullable=False)
    baseline_run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False)
    question_set_id = Column(Integer, ForeignKey("geo_question_sets.id", ondelete="RESTRICT"), nullable=False)
    source_types = Column(JSON, nullable=False)  # 有序数组
    monthly_scope = Column(JSON, nullable=True)
    interval_rule = Column(String(100), nullable=False)
    timezone = Column(String(64), nullable=False)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    last_run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(20), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "asset_version_id", "baseline_run_id", name="uq_monitoring_schedule_unique"),
        Index("ix_monitoring_schedule_status_next_run", "status", "next_run_at"),
        Index("ix_monitoring_schedule_user_campaign_status", "user_id", "campaign_id", "status"),
        CheckConstraint(
            "status IN ('active', 'paused', 'completed')",
            name="ck_monitoring_schedule_status",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    campaign = relationship("GEOCampaign", back_populates="monitoring_schedules")
    asset_version = relationship("GEOAssetVersion")
    baseline_run = relationship("GEOSamplingRun", foreign_keys=[baseline_run_id])
    question_set = relationship("GEOQuestionSet")
    last_run = relationship("GEOSamplingRun", foreign_keys=[last_run_id])


class GEOAuditLog(Base):
    """审计日志 — 不可变业务审计"""
    __tablename__ = "geo_audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    action = Column(String(64), nullable=False)
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(Integer, nullable=False)
    request_id = Column(String(64), nullable=False)
    result = Column(String(20), nullable=False)  # success/failure
    audit_metadata = Column("metadata", JSON, nullable=True)  # {"schema_version": 1, ...}
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    # 无 updated_at — 不可变

    __table_args__ = (
        UniqueConstraint("user_id", "request_id", "action", "resource_type", "resource_id", name="uq_audit_log_unique"),
        Index("ix_audit_log_user_resource", "user_id", "resource_type", "resource_id", "created_at"),
        Index("ix_audit_log_user_actor", "user_id", "actor_user_id", "created_at"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    actor_user = relationship("User", foreign_keys=[actor_user_id])


class GEOBrowserCredential(Base):
    """浏览器凭据配置 — 加密存储"""
    __tablename__ = "geo_browser_credentials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    platform = Column(String(100), nullable=False)
    credential_ref = Column(String(200), nullable=False, unique=True)
    ciphertext = Column(Text, nullable=False)
    key_version = Column(String(32), nullable=False)
    credential_metadata = Column("metadata", JSON, nullable=True)  # {"schema_version": 1, "configured": true, "enabled": false, ...}
    tos_checklist = Column(JSON, nullable=True)  # {"schema_version": 1, "tos_accepted": true, ...}
    is_global_enabled = Column(Boolean, nullable=False, default=False)
    is_user_enabled = Column(Boolean, nullable=False, default=False)
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "platform", name="uq_browser_credential_user_platform"),
        Index("ix_browser_credential_enabled", "is_global_enabled", "is_user_enabled"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])


class GEOReportJob(Base):
    """报告任务 — 持久化请求哈希与生成状态"""
    __tablename__ = "geo_report_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    request_hash = Column(String(64), nullable=False)
    report_branding = Column(JSON)
    run_ids = Column(JSON, nullable=False)  # 有序 ID 数组
    filters = Column(JSON, nullable=True)  # {"schema_version": 1, ...}
    format = Column(String(8), nullable=False)  # csv/json
    status = Column(String(16), nullable=False, default="queued")
    content = Column(LargeBinary, nullable=True)
    content_size = Column(Integer, nullable=True)
    download_token = Column(String(64), nullable=True)
    media_type = Column(String(100), nullable=True)
    error_code = Column(String(64), nullable=True)
    error_summary = Column(Text, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "request_hash", name="uq_report_job_request_hash"),
        Index("ix_report_job_user_status", "user_id", "status"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])


# =============================================================================
# AI 可见度追踪（AI Visibility Tracking）P0 —— 2026-11-13 新增
# =============================================================================
#
# 四张新表（geo_ai_trackers / geo_ai_tracker_prompts / geo_ai_observations /
# geo_ai_sources）对应架构方案（workspace/t_a75fcd9b）§3 的 A-01 数据模型：
# - 观测行为独立物理表（ADR-001），answer_text 不复制，由 result_id 引用
# - 判定快照（brand_mentioned/brand_rank/citation_count/parse_quality）写入后
#   不可变；verification_* 是 L2 人工标注（可变，三态覆盖）
# - 这些表不加入 GEO_TRUSTED_TABLES（该元组是「设计第 6 节规定的表名」，
#   历史迁移 bd5a042d4d5c 用其做 downgrade 循环；新表由新迁移自行管理）

# AI Visibility 解析管线版本常量（§4.6）：与 GEOSamplingResult.parser_version 同值来源；
# 升级提示词/解析逻辑 → v+1，旧行不改（不可变表），新 run 用新版本。
AI_VISIBILITY_PARSER_VERSION = "ai-visibility-v2-neutral"

AI_VISIBILITY_ENGINE_OWN_MODEL_API = "own_model_api"
AI_VISIBILITY_SCHEDULE_INTERVALS = ("daily", "weekly", "monthly")
AI_VISIBILITY_OBSERVATION_STATUSES = ("pending", "completed", "failed")
AI_VISIBILITY_ANSWER_STATUSES = ("answered", "no_answer")
AI_VISIBILITY_PARSE_QUALITIES = ("structured", "fallback", "unknown", "none")
AI_VISIBILITY_VERIFICATION_STATUSES = ("unverified", "user_verified", "rejected")
AI_VISIBILITY_OWNERSHIP_VALUES = ("own", "competitor", "other")


class GEOAITracker(Base):
    """AI 可见度追踪器（表 A）— 可变表，含 updated_at。"""

    __tablename__ = "geo_ai_trackers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    brand_profile_id = Column(Integer, ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"), nullable=False)
    name = Column(String(200), nullable=False)
    engines = Column(JSON, nullable=False)  # {"schema_version": 1, "engines": ["own_model_api"]}
    location_code = Column(Integer, nullable=True)  # 预留；P0 恒 NULL = 品牌 locale
    language_code = Column(String(16), nullable=True)  # 预留；P0 恒 NULL
    schedule_interval = Column(String(16), nullable=False, default="weekly")
    enabled = Column(Boolean, nullable=False, default=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    last_run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="SET NULL"), nullable=True)
    last_skip_reason = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint("user_id", "campaign_id", "name", name="uq_ai_tracker_user_campaign_name"),
        Index("ix_ai_tracker_pickup", "user_id", "enabled", "next_run_at"),
        CheckConstraint(
            "schedule_interval IN ('daily', 'weekly', 'monthly')",
            name="ck_ai_tracker_schedule_interval",
        ),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    prompts = relationship("GEOAITrackerPrompt", back_populates="tracker", cascade="all, delete-orphan")
    observations = relationship("GEOAIObservation", back_populates="tracker", cascade="all, delete-orphan")


class GEOAITrackerPrompt(Base):
    """追踪器 × 问题桥接（表 B）— 不复制问题文本，question_hash 保证同一措辞。"""

    __tablename__ = "geo_ai_tracker_prompts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    tracker_id = Column(Integer, ForeignKey("geo_ai_trackers.id", ondelete="RESTRICT"), nullable=False)
    question_id = Column(Integer, ForeignKey("geo_questions.id", ondelete="RESTRICT"), nullable=False)
    topic = Column(String(100), nullable=False, default="General")
    branded = Column(Boolean, nullable=False, default=False)  # 创建时判定（§6.5），历史行不改
    paused = Column(Boolean, nullable=False, default=False)
    archived = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint("user_id", "tracker_id", "question_id", name="uq_ai_tracker_prompt"),
        Index("ix_ai_tracker_prompt_active", "user_id", "tracker_id", "paused", "archived"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    tracker = relationship("GEOAITracker", back_populates="prompts")
    question = relationship("GEOQuestion", foreign_keys=[question_id])
    observations = relationship("GEOAIObservation", back_populates="prompt")


class GEOAIObservation(Base):
    """观测行（表 C）— 独立物理表，一次 prompt × engine × run。

    不可变判定快照（brand_mentioned/brand_rank/citation_count/parse_quality/
    parser_version）由执行服务写入后不再修改；verification_* 为 L2 人工标注
    （覆盖后值由读取层合并展示）。
    """

    __tablename__ = "geo_ai_observations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    tracker_id = Column(Integer, ForeignKey("geo_ai_trackers.id", ondelete="RESTRICT"), nullable=False)
    run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False)
    prompt_id = Column(Integer, ForeignKey("geo_ai_tracker_prompts.id", ondelete="RESTRICT"), nullable=False)
    question_id = Column(Integer, ForeignKey("geo_questions.id", ondelete="RESTRICT"), nullable=False)
    result_id = Column(Integer, ForeignKey("geo_sampling_results.id", ondelete="SET NULL"), nullable=True)
    engine = Column(String(64), nullable=False, default="own_model_api")
    status = Column(String(24), nullable=False, default="pending")  # pending/completed/failed
    answer_status = Column(String(16), nullable=True)  # answered/no_answer（completed 时非空）
    brand_mentioned = Column(Boolean, nullable=True)  # 判定快照（completed+answered 时布尔）
    brand_rank = Column(Integer, nullable=True)  # 判定快照；未提及为 NULL
    citation_count = Column(Integer, nullable=False, default=0)  # 判定快照；sources 中 own 数
    parse_quality = Column(String(16), nullable=False, default="none")  # structured/fallback/unknown/none
    parser_version = Column(String(64), nullable=False, default=AI_VISIBILITY_PARSER_VERSION)
    collected_at = Column(DateTime(timezone=True), nullable=True)
    error = Column(String(64), nullable=True)  # 稳定错误码；failed 时非空
    verification_status = Column(String(24), nullable=False, default="unverified")
    verification_evidence_url = Column(String(1000), nullable=True)
    verification_note = Column(Text, nullable=True)
    verification_platform = Column(String(100), nullable=True)
    verified_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint("user_id", "run_id", "prompt_id", "engine", name="uq_ai_observation_run_prompt_engine"),
        Index("ix_ai_observation_run_status", "user_id", "run_id", "status"),
        Index("ix_ai_observation_tracker_time", "user_id", "tracker_id", "collected_at"),
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed')",
            name="ck_ai_observation_status",
        ),
        CheckConstraint(
            "answer_status IS NULL OR answer_status IN ('answered', 'no_answer')",
            name="ck_ai_observation_answer_status",
        ),
        CheckConstraint(
            "verification_status IN ('unverified', 'user_verified', 'rejected')",
            name="ck_ai_observation_verification_status",
        ),
        CheckConstraint(
            "parse_quality IN ('structured', 'fallback', 'unknown', 'none')",
            name="ck_ai_observation_parse_quality",
        ),
        CheckConstraint("brand_rank IS NULL OR brand_rank > 0", name="ck_ai_observation_rank"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    tracker = relationship("GEOAITracker", back_populates="observations")
    run = relationship("GEOSamplingRun", foreign_keys=[run_id])
    prompt = relationship("GEOAITrackerPrompt", back_populates="observations")
    question = relationship("GEOQuestion", foreign_keys=[question_id])
    result = relationship("GEOSamplingResult", foreign_keys=[result_id])
    sources = relationship("GEOAISource", back_populates="observation", cascade="all, delete-orphan")


class GEOAISource(Base):
    """来源（表 D）— 被引页面，不可变（无 updated_at）。"""

    __tablename__ = "geo_ai_sources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    observation_id = Column(Integer, ForeignKey("geo_ai_observations.id", ondelete="RESTRICT"), nullable=False)
    run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False)
    url = Column(String(1000), nullable=False)  # 归一化 URL
    domain = Column(String(253), nullable=False)  # urlparse 提取 hostname（小写、去 www.）
    title = Column(String(500), nullable=True)  # 模型自报或 NULL
    position = Column(Integer, nullable=True)  # 模型自报推荐位，1-based；CK NULL 或 >0
    ownership = Column(String(16), nullable=False, default="other")  # own/competitor/other
    detected_by = Column(String(16), nullable=False, default="model_report")  # model_report/text_fallback
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "observation_id", "url", name="uq_ai_source_observation_url"),
        Index("ix_ai_source_observation", "user_id", "observation_id"),
        Index("ix_ai_source_domain", "user_id", "domain"),
        Index("ix_ai_source_ownership", "user_id", "ownership"),
        CheckConstraint("ownership IN ('own', 'competitor', 'other')", name="ck_ai_source_ownership"),
        CheckConstraint("position IS NULL OR position > 0", name="ck_ai_source_position"),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    observation = relationship("GEOAIObservation", back_populates="sources")
    run = relationship("GEOSamplingRun", foreign_keys=[run_id])


# =============================================================================
# 导出
# =============================================================================

__all__ = [
    "GEO_TRUSTED_TABLES",
    "ENTRY_TYPES",
    "REVIEW_STATUSES",
    "CAMPAIGN_STATUSES",
    "KNOWLEDGE_BASE_STATUSES",
    "QUESTION_SET_STATUSES",
    "SOURCE_TYPES",
    "SAMPLING_RUN_STATUSES",
    "SAMPLING_RESULT_STATUSES",
    "SAMPLING_PURPOSE",
    "EVIDENCE_TYPES",
    "GENERATION_TYPES",
    "GENERATION_JOB_STATUSES",
    "ASSET_STATUSES",
    "ASSET_VERSION_APPROVAL_STATUSES",
    "PUBLICATION_STATUSES",
    "MONITORING_SCHEDULE_STATUSES",
    "SOURCE_TYPE_CATEGORIES",
    "BROWSER_CREDENTIAL_TOS_CHECKLIST_KEYS",
    "METRIC_NAMES",
    "GEOCampaign",
    "GEOBrandProfile",
    "GEOKnowledgeBase",
    "GEOKnowledgeEntry",
    "GEOKnowledgeRevision",
    "GEOKnowledgeSource",
    "GEOKnowledgeRevisionSource",
    "GEOKnowledgeSnapshot",
    "GEOQuestionSet",
    "GEOQuestion",
    "GEOSamplingRun",
    "GEOSamplingResult",
    "GEOEvidenceAttachment",
    "GEOGenerationJob",
    "GEOContentAsset",
    "GEOAssetVersion",
    "GEOPublicationExecution",
    "GEOMonitoringSchedule",
    "GEOAuditLog",
    "GEOBrowserCredential",
    "GEOReportJob",
    "AI_VISIBILITY_PARSER_VERSION",
    "AI_VISIBILITY_ENGINE_OWN_MODEL_API",
    "AI_VISIBILITY_SCHEDULE_INTERVALS",
    "AI_VISIBILITY_OBSERVATION_STATUSES",
    "AI_VISIBILITY_ANSWER_STATUSES",
    "AI_VISIBILITY_PARSE_QUALITIES",
    "AI_VISIBILITY_VERIFICATION_STATUSES",
    "AI_VISIBILITY_OWNERSHIP_VALUES",
    "GEOAITracker",
    "GEOAITrackerPrompt",
    "GEOAIObservation",
    "GEOAISource",
]


class GEOCostAttempt(Base):
    """按外部调用记账，保留中断与重试；金额为十亿分之一美元。"""
    __tablename__ = "geo_cost_attempts"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    campaign_id = Column(Integer, nullable=False)
    period = Column(String(7), nullable=False)
    run_id = Column(Integer, nullable=False)
    question_id = Column(Integer, nullable=False)
    held = Column(BigInteger, nullable=False)
    actual = Column(BigInteger)
    engine = Column(String(128))
    requests = Column(BigInteger)
    retries = Column(BigInteger)
    state = Column(String(16), nullable=False)
    __table_args__ = (Index("ix_geo_cost_period", "user_id", "campaign_id", "period"),)


class GEOClientKey(Base):
    __tablename__ = "geo_client_keys"
    id = Column(Integer, primary_key=True)
    campaign_id = Column(Integer, nullable=False, index=True)
    org_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=False)
    name = Column(String(60), nullable=False)
    digest = Column(String(64), nullable=False, unique=True)
    can_generate = Column(Boolean, nullable=False)
    expires = Column(BigInteger, nullable=False)
    revoked = Column(BigInteger)
    last_used = Column(BigInteger)
    window = Column(BigInteger, nullable=False, default=0)
    calls = Column(Integer, nullable=False, default=0)


class GEODraftBatch(Base):
    __tablename__ = "geo_draft_batches"
    id = Column(Integer, primary_key=True)
    campaign_id = Column(Integer, nullable=False, index=True)
    org_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=False)
    request_id = Column(String(80), nullable=False)
    fingerprint = Column(String(64), nullable=False)
    job_ids = Column(JSON, nullable=False)
    created = Column(BigInteger, nullable=False)
    __table_args__ = (
        Index("ix_geo_batch_owner_page", "user_id", "org_id", "id"),
        UniqueConstraint("campaign_id", "request_id", name="uq_geo_draft_request"),
    )


class GEOReviewTask(Base):
    __tablename__ = "geo_review_tasks"
    id = Column(Integer, primary_key=True)
    version_id = Column(Integer, ForeignKey("geo_asset_versions.id", ondelete="CASCADE"), nullable=False, unique=True)
    batch_id = Column(Integer, ForeignKey("geo_draft_batches.id", ondelete="CASCADE"), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), index=True)
    decided_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))


class GEOReviewComment(Base):
    __tablename__ = "geo_review_comments"
    id = Column(Integer, primary_key=True)
    task_id = Column(Integer, ForeignKey("geo_review_tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    message = Column(String(500), nullable=False)
    created = Column(BigInteger, nullable=False)


class GEOClientRelease(Base):
    __tablename__ = "geo_client_releases"
    id = Column(Integer, primary_key=True)
    batch_id = Column(Integer, ForeignKey("geo_draft_batches.id", ondelete="CASCADE"), nullable=False, unique=True)
    digest = Column(String(64), nullable=False, unique=True)
    versions = Column(JSON, nullable=False)
    label = Column(String(100), nullable=False)
    expires = Column(BigInteger, nullable=False)


class GEOHandoff(Base):
    """One decision per customer link. Retain history independently of revocation."""
    __tablename__ = "geo_handoffs"
    id = Column(Integer, primary_key=True)
    batch_id = Column(Integer, ForeignKey("geo_draft_batches.id", ondelete="CASCADE"), index=True, nullable=False)
    digest = Column(String(64), unique=True, nullable=False)
    versions = Column(JSON, nullable=False)
    label = Column(String(100), nullable=False)
    state = Column(String(16), nullable=False)
    rating = Column(Integer)
    note = Column(String(1000))
    item = Column(Integer)
    created = Column(BigInteger, nullable=False)
    expires = Column(BigInteger, nullable=False)
    decided = Column(BigInteger)
    started = Column(BigInteger)
    closed = Column(BigInteger)
    named_only = Column(Integer, nullable=False, default=0, server_default="0")
    reminder = Column(BigInteger)
    __table_args__ = (
        CheckConstraint("state IN ('pending','accepted','changes','revising','resubmitted','withdrawn','expired')", name="ck_geo_handoff_state"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_geo_handoff_rating"),
    )


class GEOStudioProfile(Base):
    __tablename__ = "geo_studio_profiles"
    id = Column(Integer, primary_key=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, nullable=False)
    org_id = Column(Integer, nullable=False)
    voice = Column(JSON, nullable=False)
    __table_args__ = (
        UniqueConstraint("campaign_id", "org_id", name="uq_studio_brand"),
    )


class GEOClientSeat(Base):
    __tablename__ = "geo_client_seats"
    id = Column(Integer, primary_key=True)
    handoff_id = Column(Integer, ForeignKey("geo_handoffs.id", ondelete="CASCADE"), nullable=False)
    client_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(12), nullable=False)
    revoked = Column(BigInteger)
    signed = Column(BigInteger)
    summary = Column(JSON)
    __table_args__ = (
        UniqueConstraint("handoff_id", "client_id", name="uq_geo_client_access"),
        CheckConstraint("role IN ('reader','approver')", name="ck_geo_client_role"),
    )


class GEOImprovement(Base):
    __tablename__ = "geo_improvements"
    id = Column(Integer, primary_key=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, nullable=False)
    org_id = Column(Integer, nullable=False)
    issue_id = Column(Integer, ForeignKey("geo_monthly_issues.id", ondelete="CASCADE"), nullable=False)
    metric = Column(String(32), nullable=False)
    baseline = Column(JSON, nullable=False)
    state = Column(String(16), nullable=False)
    note = Column(String(500))
    review = Column(JSON)
    created = Column(BigInteger, nullable=False)
    completed = Column(BigInteger)
    __table_args__ = (
        UniqueConstraint("issue_id", "org_id", "metric", name="uq_geo_improvement"),
    )


class GEOProductionPlan(Base):
    __tablename__ = "geo_production_plans"
    id = Column(Integer, primary_key=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, nullable=False)
    org_id = Column(Integer, nullable=False)
    recipe = Column(JSON, nullable=False)
    interval_days = Column(Integer, nullable=False)
    due = Column(BigInteger, nullable=False, index=True)
    state = Column(String(16), nullable=False)
    remaining = Column(Integer, nullable=False)
    last_batch = Column(Integer)
    error = Column(String(200))
    attempts = Column(Integer, nullable=False)
    __table_args__ = (
        CheckConstraint("state IN ('active','paused','blocked','finished')", name="ck_geo_plan_state"),
    )


class GEOSharedItem(Base):
    __tablename__ = "geo_shared_items"
    project_id = Column(Integer, nullable=False, server_default="0")
    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=False)
    kind = Column(String(16), nullable=False)
    label = Column(String(100), nullable=False)
    body = Column(Text, nullable=False)
    __table_args__ = (
        UniqueConstraint("org_id", "project_id", "kind", "label", name="uq_geo_scoped_label"),
    )


class GEOEditorBuffer(Base):
    __tablename__ = "geo_editor_buffers"
    id = Column(Integer, primary_key=True)
    version_id = Column(Integer, ForeignKey("geo_asset_versions.id", ondelete="CASCADE"), nullable=False, unique=True)
    serial = Column(Integer, nullable=False)
    payload = Column(JSON, nullable=False)


class GEOClientAnnotation(Base):
    __tablename__ = "geo_client_annotations"
    id = Column(Integer, primary_key=True)
    seat_id = Column(Integer, ForeignKey("geo_client_seats.id", ondelete="CASCADE"), index=True, nullable=False)
    item = Column(Integer, nullable=False)
    line = Column(Integer, nullable=False)
    quote = Column(String(180), nullable=False)
    message = Column(String(500), nullable=False)
    created = Column(BigInteger, nullable=False)
    answer = Column(String(500))
    answered = Column(BigInteger)
