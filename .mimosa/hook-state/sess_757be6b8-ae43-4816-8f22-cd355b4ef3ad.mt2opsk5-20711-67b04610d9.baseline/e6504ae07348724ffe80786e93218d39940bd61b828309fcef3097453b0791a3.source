"""创建可信 GEO 闭环所需的 20 张表。

Revision ID: bd5a042d4d5c
Revises: add_event_tracking_tables
Create Date: 2026-08-11
"""

# noqa: SIZE_OK -- 单一迁移必须完整承载 20 张表的声明式结构

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "bd5a042d4d5c"
down_revision: str | Sequence[str] | None = "add_event_tracking_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


GEO_TRUSTED_TABLES = (
    "geo_brand_profiles",
    "geo_campaigns",
    "geo_knowledge_bases",
    "geo_knowledge_entries",
    "geo_knowledge_revisions",
    "geo_evidence_attachments",
    "geo_knowledge_sources",
    "geo_knowledge_revision_sources",
    "geo_knowledge_snapshots",
    "geo_question_sets",
    "geo_questions",
    "geo_sampling_runs",
    "geo_sampling_results",
    "geo_generation_jobs",
    "geo_content_assets",
    "geo_asset_versions",
    "geo_publication_executions",
    "geo_monitoring_schedules",
    "geo_audit_logs",
    "geo_browser_credentials",
)

DEFERRED_FOREIGN_KEYS = (
    (
        "fk_geo_evidence_attachments_run_id",
        "geo_evidence_attachments",
        "geo_sampling_runs",
        ["run_id"],
        ["id"],
        "RESTRICT",
    ),
    (
        "fk_geo_evidence_attachments_result_id",
        "geo_evidence_attachments",
        "geo_sampling_results",
        ["result_id"],
        ["id"],
        "SET NULL",
    ),
    (
        "fk_geo_generation_jobs_asset_id",
        "geo_generation_jobs",
        "geo_content_assets",
        ["asset_id"],
        ["id"],
        "SET NULL",
    ),
    (
        "fk_geo_generation_jobs_asset_version_id",
        "geo_generation_jobs",
        "geo_asset_versions",
        ["asset_version_id"],
        ["id"],
        "SET NULL",
    ),
    (
        "fk_geo_content_assets_current_version_id",
        "geo_content_assets",
        "geo_asset_versions",
        ["current_version_id"],
        ["id"],
        "SET NULL",
    ),
)


def _is_postgresql() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def _check(sqltext: str, name: str) -> tuple[sa.CheckConstraint, ...]:
    """SQLite 环境按契约跳过 CHECK，PostgreSQL 保留完整约束。"""
    if not _is_postgresql():
        return ()
    return (sa.CheckConstraint(sqltext, name=name),)


def _cyclic_fk(target: str, ondelete: str) -> tuple[sa.ForeignKey, ...]:
    """SQLite 在建表时内联循环外键，PostgreSQL 待所有表就绪后补建。"""
    if _is_postgresql():
        return ()
    return (sa.ForeignKey(target, ondelete=ondelete),)


def _create_indexes(
    table_name: str,
    indexes: Sequence[tuple[str, Sequence[str]]],
) -> None:
    if not _is_postgresql():
        with op.batch_alter_table(table_name) as batch_op:
            for index_name, columns in indexes:
                batch_op.create_index(
                    index_name,
                    list(columns),
                    unique=False,
                    if_not_exists=True,
                )
        return

    for index_name, columns in indexes:
        op.create_index(
            index_name,
            table_name,
            list(columns),
            unique=False,
            if_not_exists=True,
        )


def _create_deferred_foreign_keys() -> None:
    if not _is_postgresql():
        return

    inspector = None if op.get_context().as_sql else sa.inspect(op.get_bind())
    for name, source, referent, local_columns, remote_columns, ondelete in DEFERRED_FOREIGN_KEYS:
        existing_names = set()
        if inspector is not None:
            existing_names = {
                constraint["name"]
                for constraint in inspector.get_foreign_keys(source)
                if constraint["name"] is not None
            }
        if name not in existing_names:
            op.create_foreign_key(
                name,
                source,
                referent,
                local_columns,
                remote_columns,
                ondelete=ondelete,
            )


def _drop_deferred_foreign_keys() -> None:
    if not _is_postgresql():
        return

    inspector = None if op.get_context().as_sql else sa.inspect(op.get_bind())
    for name, source, *_ in reversed(DEFERRED_FOREIGN_KEYS):
        existing_names = {name}
        if inspector is not None:
            existing_names = {
                constraint["name"]
                for constraint in inspector.get_foreign_keys(source)
                if constraint["name"] is not None
            }
        if name in existing_names:
            op.drop_constraint(name, source, type_="foreignkey")


def upgrade() -> None:  # noqa: SIZE_OK -- 纯数据库结构定义需要与 20 个 ORM 表一一对应
    op.create_table(
        "geo_brand_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("canonical_name", sa.String(200), nullable=False),
        sa.Column("website_url", sa.String(1000), nullable=True),
        sa.Column("locale", sa.String(16), nullable=False),
        sa.Column("aliases", sa.JSON(), nullable=True),
        sa.Column("industry", sa.String(200), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "canonical_name",
            "locale",
            name="uq_brand_profile_user_name_locale",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_brand_profiles",
        (
            ("ix_geo_brand_profiles_user_id", ("user_id",)),
            ("ix_brand_profile_user_updated", ("user_id", "updated_at")),
        ),
    )

    op.create_table(
        "geo_campaigns",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "brand_profile_id",
            sa.Integer(),
            sa.ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"),
            nullable=False,
            unique=True,
        ),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("locale", sa.String(16), nullable=False),
        sa.Column("target_markets", sa.JSON(), nullable=True),
        sa.Column("settings", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check("status IN ('draft', 'active', 'paused', 'completed')", "ck_campaign_status"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "name", name="uq_campaign_user_name"),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_campaigns",
        (
            ("ix_geo_campaigns_user_id", ("user_id",)),
            ("ix_campaign_user_status", ("user_id", "status")),
            ("ix_campaign_user_updated", ("user_id", "updated_at")),
        ),
    )

    op.create_table(
        "geo_knowledge_bases",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "brand_profile_id",
            sa.Integer(),
            sa.ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("locale", sa.String(16), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check("status IN ('active', 'archived')", "ck_knowledge_base_status"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "campaign_id",
            "locale",
            "status",
            name="uq_knowledge_base_user_campaign_locale_status",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_knowledge_bases",
        (
            ("ix_geo_knowledge_bases_user_id", ("user_id",)),
            ("ix_knowledge_base_user_brand", ("user_id", "brand_profile_id")),
            ("ix_knowledge_base_user_updated", ("user_id", "updated_at")),
        ),
    )

    op.create_table(
        "geo_knowledge_entries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "knowledge_base_id",
            sa.Integer(),
            sa.ForeignKey("geo_knowledge_bases.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("entry_key", sa.String(160), nullable=False),
        sa.Column("entry_type", sa.String(32), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "entry_type IN ('brand_fact', 'product', 'service', 'case', "
            "'qualification', 'prohibited_claim', 'competitor')",
            "ck_knowledge_entry_type",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "knowledge_base_id",
            "entry_key",
            name="uq_knowledge_entry_key",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_knowledge_entries",
        (
            ("ix_geo_knowledge_entries_user_id", ("user_id",)),
            (
                "ix_knowledge_entry_type",
                ("user_id", "knowledge_base_id", "entry_type", "is_active"),
            ),
        ),
    )

    op.create_table(
        "geo_knowledge_revisions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "entry_id",
            sa.Integer(),
            sa.ForeignKey("geo_knowledge_entries.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("revision_no", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("review_status", sa.String(24), nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("submitted_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewed_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "review_status IN ('draft', 'pending_review', 'approved', 'rejected', 'expired')",
            "ck_revision_review_status",
        ),
        *_check(
            "expires_at IS NULL OR (valid_from IS NOT NULL AND expires_at > valid_from)",
            "ck_revision_valid_range",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "entry_id", "revision_no", name="uq_revision_no"),
        sa.UniqueConstraint(
            "user_id",
            "entry_id",
            "content_hash",
            name="uq_revision_content_hash",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_knowledge_revisions",
        (
            ("ix_geo_knowledge_revisions_user_id", ("user_id",)),
            ("ix_geo_knowledge_revisions_entry_id", ("entry_id",)),
            (
                "ix_revision_status_expires",
                ("user_id", "review_status", "expires_at"),
            ),
            (
                "ix_revision_entry_created",
                ("user_id", "entry_id", "created_at"),
            ),
        ),
    )

    op.create_table(
        "geo_evidence_attachments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("run_id", sa.Integer(), *_cyclic_fk("geo_sampling_runs.id", "RESTRICT"), nullable=False),
        sa.Column("result_id", sa.Integer(), *_cyclic_fk("geo_sampling_results.id", "SET NULL"), nullable=True),
        sa.Column("evidence_type", sa.String(32), nullable=False),
        sa.Column("storage_key", sa.String(500), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("encryption_key_ref", sa.String(200), nullable=True),
        sa.Column("retention_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "evidence_type IN ('raw_response', 'screenshot', 'import_file', "
            "'provider_receipt', 'source_file')",
            "ck_evidence_type",
        ),
        *_check("size_bytes > 0", "ck_evidence_size"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "storage_key", name="uq_evidence_storage_key"),
        sa.UniqueConstraint(
            "user_id",
            "content_hash",
            "evidence_type",
            "run_id",
            name="uq_evidence_content_hash_type_run",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_evidence_attachments",
        (
            ("ix_geo_evidence_attachments_user_id", ("user_id",)),
            ("ix_evidence_user_run", ("user_id", "run_id")),
            ("ix_evidence_user_result", ("user_id", "result_id")),
            ("ix_evidence_retention", ("retention_until",)),
        ),
    )

    op.create_table(
        "geo_knowledge_sources",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "knowledge_base_id",
            sa.Integer(),
            sa.ForeignKey("geo_knowledge_bases.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("source_type", sa.String(24), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("publisher", sa.String(300), nullable=True),
        sa.Column("source_url", sa.String(1000), nullable=True),
        sa.Column(
            "attachment_id",
            sa.Integer(),
            sa.ForeignKey("geo_evidence_attachments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "source_type IN ('url', 'file', 'manual_record')",
            "ck_source_source_type",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "knowledge_base_id",
            "content_hash",
            name="uq_source_content_hash",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_knowledge_sources",
        (
            ("ix_geo_knowledge_sources_user_id", ("user_id",)),
            (
                "ix_source_user_base_type",
                ("user_id", "knowledge_base_id", "source_type"),
            ),
        ),
    )

    op.create_table(
        "geo_knowledge_revision_sources",
        sa.Column(
            "revision_id",
            sa.Integer(),
            sa.ForeignKey("geo_knowledge_revisions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.Integer(),
            sa.ForeignKey("geo_knowledge_sources.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("revision_id", "source_id"),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_knowledge_revision_sources",
        (
            ("ix_geo_knowledge_revision_sources_user_id", ("user_id",)),
            ("ix_revsrc_user_source", ("user_id", "source_id")),
        ),
    )

    op.create_table(
        "geo_knowledge_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "knowledge_base_id",
            sa.Integer(),
            sa.ForeignKey("geo_knowledge_bases.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("snapshot_hash", sa.String(64), nullable=False),
        sa.Column("member_count", sa.Integer(), nullable=False),
        sa.Column("member_manifest", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        *_check("member_count > 0", "ck_snapshot_member_count"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "campaign_id",
            "snapshot_hash",
            name="uq_snapshot_hash",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_knowledge_snapshots",
        (
            ("ix_geo_knowledge_snapshots_user_id", ("user_id",)),
            (
                "ix_snapshot_user_campaign_created",
                ("user_id", "campaign_id", "created_at"),
            ),
        ),
    )

    op.create_table(
        "geo_question_sets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "brand_profile_id",
            sa.Integer(),
            sa.ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("locale", sa.String(16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("set_hash", sa.String(64), nullable=True),
        sa.Column("frozen_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("frozen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check("status IN ('draft', 'frozen', 'archived')", "ck_question_set_status"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "campaign_id",
            "version",
            name="uq_question_set_version",
        ),
        sa.UniqueConstraint(
            "user_id",
            "campaign_id",
            "set_hash",
            name="uq_question_set_hash",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_question_sets",
        (
            ("ix_geo_question_sets_user_id", ("user_id",)),
            (
                "ix_question_set_user_campaign_status",
                ("user_id", "campaign_id", "status"),
            ),
        ),
    )

    op.create_table(
        "geo_questions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "question_set_id",
            sa.Integer(),
            sa.ForeignKey("geo_question_sets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("question_hash", sa.String(64), nullable=False),
        sa.Column("locale", sa.String(16), nullable=False),
        sa.Column("intent", sa.String(64), nullable=False),
        sa.Column("target_entity", sa.String(200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check("position > 0", "ck_question_position"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "question_set_id",
            "position",
            name="uq_question_position",
        ),
        sa.UniqueConstraint(
            "user_id",
            "question_set_id",
            "question_hash",
            name="uq_question_hash",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_questions",
        (
            ("ix_geo_questions_user_id", ("user_id",)),
            (
                "ix_question_user_set_active",
                ("user_id", "question_set_id", "is_active"),
            ),
        ),
    )

    op.create_table(
        "geo_sampling_runs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "question_set_id",
            sa.Integer(),
            sa.ForeignKey("geo_question_sets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("question_set_version", sa.Integer(), nullable=False),
        sa.Column("set_hash", sa.String(64), nullable=False),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("provider", sa.String(100), nullable=True),
        sa.Column("platform", sa.String(100), nullable=True),
        sa.Column("model", sa.String(100), nullable=True),
        sa.Column("sample_label", sa.String(64), nullable=False),
        sa.Column("purpose", sa.String(16), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("config_hash", sa.String(64), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("config_snapshot", sa.JSON(), nullable=True),
        sa.Column("import_batch_id", sa.String(64), nullable=True, unique=True),
        sa.Column("operator_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column(
            "import_attachment_id",
            sa.Integer(),
            sa.ForeignKey("geo_evidence_attachments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("total_count", sa.Integer(), nullable=False),
        sa.Column("succeeded_count", sa.Integer(), nullable=False),
        sa.Column("failed_count", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("lease_owner", sa.String(100), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "source_type IN ('model_api', 'manual_import', 'browser_automation', "
            "'generic_web_search')",
            "ck_sampling_run_source_type",
        ),
        *_check("purpose IN ('baseline', 'retest', 'ad_hoc')", "ck_sampling_run_purpose"),
        *_check(
            "status IN ('queued', 'running', 'succeeded', 'partial_failed', 'failed', "
            "'cancelled', 'needs_user_action')",
            "ck_sampling_run_status",
        ),
        *_check("window_end > window_start", "ck_sampling_run_window"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "request_hash", name="uq_sampling_run_request_hash"),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_sampling_runs",
        (
            ("ix_geo_sampling_runs_user_id", ("user_id",)),
            (
                "ix_sampling_run_user_status_created",
                ("user_id", "status", "created_at"),
            ),
            (
                "ix_sampling_run_campaign_purpose_window",
                ("user_id", "campaign_id", "purpose", "window_end"),
            ),
            ("ix_sampling_run_lease", ("status", "lease_expires_at")),
        ),
    )

    op.create_table(
        "geo_sampling_results",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("run_id", sa.Integer(), sa.ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("geo_questions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("provider", sa.String(100), nullable=True),
        sa.Column("platform", sa.String(100), nullable=True),
        sa.Column("model", sa.String(100), nullable=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("answer_text", sa.Text(), nullable=True),
        sa.Column("answer_hash", sa.String(64), nullable=True),
        sa.Column("brand_mentioned", sa.Boolean(), nullable=True),
        sa.Column("brand_rank", sa.Integer(), nullable=True),
        sa.Column("has_parseable_citation", sa.Boolean(), nullable=True),
        sa.Column("verified_fact_correct", sa.Integer(), nullable=False),
        sa.Column("verified_fact_total", sa.Integer(), nullable=False),
        sa.Column("parser_version", sa.String(64), nullable=False),
        sa.Column("raw_metadata", sa.JSON(), nullable=True),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("sampled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "status IN ('succeeded', 'failed', 'cancelled', 'needs_user_action', 'unparseable')",
            "ck_sampling_result_status",
        ),
        *_check("brand_rank IS NULL OR brand_rank > 0", "ck_sampling_result_rank"),
        *_check(
            "verified_fact_correct >= 0 AND verified_fact_total >= 0 "
            "AND verified_fact_correct <= verified_fact_total",
            "ck_sampling_result_fact",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "run_id",
            "question_id",
            name="uq_sampling_result_run_question",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_sampling_results",
        (
            ("ix_geo_sampling_results_user_id", ("user_id",)),
            (
                "ix_sampling_result_user_run_status",
                ("user_id", "run_id", "status"),
            ),
            (
                "ix_sampling_result_user_question",
                ("user_id", "question_id", "sampled_at"),
            ),
            (
                "ix_sampling_result_user_source",
                ("user_id", "source_type", "platform", "model"),
            ),
        ),
    )

    op.create_table(
        "geo_generation_jobs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "knowledge_snapshot_id",
            sa.Integer(),
            sa.ForeignKey("geo_knowledge_snapshots.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "question_set_id",
            sa.Integer(),
            sa.ForeignKey("geo_question_sets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("question_ids", sa.JSON(), nullable=False),
        sa.Column("generation_type", sa.String(32), nullable=False),
        sa.Column("input_params", sa.JSON(), nullable=True),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("quality_report", sa.JSON(), nullable=True),
        sa.Column("asset_id", sa.Integer(), *_cyclic_fk("geo_content_assets.id", "SET NULL"), nullable=True),
        sa.Column("asset_version_id", sa.Integer(), *_cyclic_fk("geo_asset_versions.id", "SET NULL"), nullable=True),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("lease_owner", sa.String(100), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "generation_type IN ('article', 'faq', 'product_comparison', 'video_script')",
            "ck_generation_type",
        ),
        *_check(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled', "
            "'needs_user_action')",
            "ck_generation_job_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "request_hash",
            name="uq_generation_job_request_hash",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_generation_jobs",
        (
            ("ix_geo_generation_jobs_user_id", ("user_id",)),
            (
                "ix_generation_job_user_campaign_status",
                ("user_id", "campaign_id", "status"),
            ),
            ("ix_generation_job_lease", ("status", "lease_expires_at")),
        ),
    )

    op.create_table(
        "geo_content_assets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "current_version_id",
            sa.Integer(),
            *_cyclic_fk("geo_asset_versions.id", "SET NULL"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "status IN ('draft', 'pending_review', 'approved', 'published', 'monitoring')",
            "ck_asset_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "campaign_id", "title", name="uq_asset_title"),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_content_assets",
        (
            ("ix_geo_content_assets_user_id", ("user_id",)),
            (
                "ix_asset_user_campaign_status",
                ("user_id", "campaign_id", "status"),
            ),
            ("ix_asset_user_updated", ("user_id", "updated_at")),
        ),
    )

    op.create_table(
        "geo_asset_versions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("geo_content_assets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "knowledge_snapshot_id",
            sa.Integer(),
            sa.ForeignKey("geo_knowledge_snapshots.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "generation_job_id",
            sa.Integer(),
            sa.ForeignKey("geo_generation_jobs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("knowledge_snapshot_hash", sa.String(64), nullable=True),
        sa.Column("question_ids", sa.JSON(), nullable=True),
        sa.Column("quality_report", sa.JSON(), nullable=True),
        sa.Column("approval_status", sa.String(24), nullable=False),
        sa.Column("approved_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "approval_status IN ('draft', 'pending_review', 'approved', 'rejected')",
            "ck_asset_version_approval_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "asset_id",
            "version",
            name="uq_asset_version_no",
        ),
        sa.UniqueConstraint(
            "user_id",
            "asset_id",
            "content_hash",
            name="uq_asset_version_hash",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_asset_versions",
        (
            ("ix_geo_asset_versions_user_id", ("user_id",)),
            (
                "ix_asset_version_user_asset_approval",
                ("user_id", "asset_id", "approval_status"),
            ),
        ),
    )

    op.create_table(
        "geo_publication_executions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "asset_version_id",
            sa.Integer(),
            sa.ForeignKey("geo_asset_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("channel", sa.String(100), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("idempotency_key", sa.String(64), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("platform_post_id", sa.String(200), nullable=True),
        sa.Column("publish_url", sa.String(1000), nullable=True),
        sa.Column("provider_receipt_hash", sa.String(64), nullable=True),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lease_owner", sa.String(100), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("receipt_metadata", sa.JSON(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "status IN ('queued', 'publishing', 'published', 'failed', "
            "'awaiting_manual_confirmation', 'recorded_only')",
            "ck_publication_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_publication_idempotency",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_publication_executions",
        (
            ("ix_geo_publication_executions_user_id", ("user_id",)),
            (
                "ix_publication_user_status_retry",
                ("user_id", "status", "next_attempt_at"),
            ),
            (
                "ix_publication_user_asset_version",
                ("user_id", "asset_version_id"),
            ),
        ),
    )

    op.create_table(
        "geo_monitoring_schedules",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "asset_version_id",
            sa.Integer(),
            sa.ForeignKey("geo_asset_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "baseline_run_id",
            sa.Integer(),
            sa.ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "question_set_id",
            sa.Integer(),
            sa.ForeignKey("geo_question_sets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("source_types", sa.JSON(), nullable=False),
        sa.Column("interval_rule", sa.String(100), nullable=False),
        sa.Column("timezone", sa.String(64), nullable=False),
        sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_run_id", sa.Integer(), sa.ForeignKey("geo_sampling_runs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_check(
            "status IN ('active', 'paused', 'completed')",
            "ck_monitoring_schedule_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "asset_version_id",
            "baseline_run_id",
            name="uq_monitoring_schedule_unique",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_monitoring_schedules",
        (
            ("ix_geo_monitoring_schedules_user_id", ("user_id",)),
            (
                "ix_monitoring_schedule_status_next_run",
                ("status", "next_run_at"),
            ),
            (
                "ix_monitoring_schedule_user_campaign_status",
                ("user_id", "campaign_id", "status"),
            ),
        ),
    )

    op.create_table(
        "geo_audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.String(64), nullable=False),
        sa.Column("result", sa.String(20), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "request_id",
            "action",
            "resource_type",
            "resource_id",
            name="uq_audit_log_unique",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_audit_logs",
        (
            ("ix_geo_audit_logs_user_id", ("user_id",)),
            (
                "ix_audit_log_user_resource",
                ("user_id", "resource_type", "resource_id", "created_at"),
            ),
            (
                "ix_audit_log_user_actor",
                ("user_id", "actor_user_id", "created_at"),
            ),
        ),
    )

    op.create_table(
        "geo_browser_credentials",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("platform", sa.String(100), nullable=False),
        sa.Column("credential_ref", sa.String(200), nullable=False, unique=True),
        sa.Column("ciphertext", sa.Text(), nullable=False),
        sa.Column("key_version", sa.String(32), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("tos_checklist", sa.JSON(), nullable=True),
        sa.Column("is_global_enabled", sa.Boolean(), nullable=False),
        sa.Column("is_user_enabled", sa.Boolean(), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "platform",
            name="uq_browser_credential_user_platform",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_browser_credentials",
        (
            ("ix_geo_browser_credentials_user_id", ("user_id",)),
            (
                "ix_browser_credential_enabled",
                ("is_global_enabled", "is_user_enabled"),
            ),
        ),
    )

    _create_deferred_foreign_keys()


def downgrade() -> None:
    _drop_deferred_foreign_keys()
    for table_name in reversed(GEO_TRUSTED_TABLES):
        op.drop_table(table_name, if_exists=True)
