"""创建 AI 可见度追踪（AI Visibility Tracking）P0 的 4 张新表。

Revision ID: geo_ai_visibility_p0_v1
Revises: unify_generated_content_v1
Create Date: 2026-11-13

对应架构方案 workspace/t_a75fcd9b §3（A-01）：
- geo_ai_trackers（追踪器）
- geo_ai_tracker_prompts（追踪器 × 问题桥接）
- geo_ai_observations（观测行，独立物理表，ADR-001）
- geo_ai_sources（被引来源）

仅建新表，不 alter 任何既有表（render_as_batch 对纯建表无影响）。
downgrade 为 drop（功能未发布，无用户数据；将来已上线需先做数据导出手工确认）。

SQLite 与 PostgreSQL 兼容：
- CHECK 约束仅 PG 建（沿用 bd5a042d4d5c 的 _check 惯例）；ORM 层约束语义不受影响
- SQLite 索引经 batch_alter_table + if_not_exists 创建（幂等）
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "geo_ai_visibility_p0_v1"
down_revision: str | Sequence[str] | None = "unify_generated_content_v1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _is_postgresql() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def _check(sqltext: str, name: str) -> tuple[sa.CheckConstraint, ...]:
    """SQLite 环境按仓库惯例跳过 CHECK，PostgreSQL 保留完整约束。"""
    if not _is_postgresql():
        return ()
    return (sa.CheckConstraint(sqltext, name=name),)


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


def upgrade() -> None:
    # ------------------------------------------------------------------
    # 表 A：geo_ai_trackers（追踪器）
    # ------------------------------------------------------------------
    op.create_table(
        "geo_ai_trackers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("brand_profile_id", sa.Integer(), sa.ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("engines", sa.JSON(), nullable=False),
        sa.Column("location_code", sa.Integer(), nullable=True),
        sa.Column("language_code", sa.String(16), nullable=True),
        sa.Column("schedule_interval", sa.String(16), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_run_id", sa.Integer(), sa.ForeignKey("geo_sampling_runs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("last_skip_reason", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "campaign_id", "name", name="uq_ai_tracker_user_campaign_name"
        ),
        *_check(
            "schedule_interval IN ('daily', 'weekly', 'monthly')",
            "ck_ai_tracker_schedule_interval",
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_ai_trackers",
        (
            ("ix_geo_ai_trackers_user_id", ("user_id",)),
            ("ix_ai_tracker_pickup", ("user_id", "enabled", "next_run_at")),
        ),
    )

    # ------------------------------------------------------------------
    # 表 B：geo_ai_tracker_prompts（追踪器 × 问题桥接）
    # ------------------------------------------------------------------
    op.create_table(
        "geo_ai_tracker_prompts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("tracker_id", sa.Integer(), sa.ForeignKey("geo_ai_trackers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("geo_questions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("topic", sa.String(100), nullable=False),
        sa.Column("branded", sa.Boolean(), nullable=False),
        sa.Column("paused", sa.Boolean(), nullable=False),
        sa.Column("archived", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "tracker_id", "question_id", name="uq_ai_tracker_prompt"
        ),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_ai_tracker_prompts",
        (
            ("ix_geo_ai_tracker_prompts_user_id", ("user_id",)),
            ("ix_ai_tracker_prompt_active", ("user_id", "tracker_id", "paused", "archived")),
        ),
    )

    # ------------------------------------------------------------------
    # 表 C：geo_ai_observations（观测行，独立物理表）
    # ------------------------------------------------------------------
    op.create_table(
        "geo_ai_observations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("tracker_id", sa.Integer(), sa.ForeignKey("geo_ai_trackers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("run_id", sa.Integer(), sa.ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("prompt_id", sa.Integer(), sa.ForeignKey("geo_ai_tracker_prompts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("geo_questions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("result_id", sa.Integer(), sa.ForeignKey("geo_sampling_results.id", ondelete="SET NULL"), nullable=True),
        sa.Column("engine", sa.String(64), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("answer_status", sa.String(16), nullable=True),
        sa.Column("brand_mentioned", sa.Boolean(), nullable=True),
        sa.Column("brand_rank", sa.Integer(), nullable=True),
        sa.Column("citation_count", sa.Integer(), nullable=False),
        sa.Column("parse_quality", sa.String(16), nullable=False),
        sa.Column("parser_version", sa.String(64), nullable=False),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error", sa.String(64), nullable=True),
        sa.Column("verification_status", sa.String(24), nullable=False),
        sa.Column("verification_evidence_url", sa.String(1000), nullable=True),
        sa.Column("verification_note", sa.Text(), nullable=True),
        sa.Column("verification_platform", sa.String(100), nullable=True),
        sa.Column("verified_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "run_id", "prompt_id", "engine", name="uq_ai_observation_run_prompt_engine"
        ),
        *_check("status IN ('pending', 'completed', 'failed')", "ck_ai_observation_status"),
        *_check(
            "answer_status IS NULL OR answer_status IN ('answered', 'no_answer')",
            "ck_ai_observation_answer_status",
        ),
        *_check(
            "verification_status IN ('unverified', 'user_verified', 'rejected')",
            "ck_ai_observation_verification_status",
        ),
        *_check(
            "parse_quality IN ('structured', 'fallback', 'unknown', 'none')",
            "ck_ai_observation_parse_quality",
        ),
        *_check("brand_rank IS NULL OR brand_rank > 0", "ck_ai_observation_rank"),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_ai_observations",
        (
            ("ix_geo_ai_observations_user_id", ("user_id",)),
            ("ix_ai_observation_run_status", ("user_id", "run_id", "status")),
            ("ix_ai_observation_tracker_time", ("user_id", "tracker_id", "collected_at")),
        ),
    )

    # ------------------------------------------------------------------
    # 表 D：geo_ai_sources（来源）
    # ------------------------------------------------------------------
    op.create_table(
        "geo_ai_sources",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("observation_id", sa.Integer(), sa.ForeignKey("geo_ai_observations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("run_id", sa.Integer(), sa.ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("domain", sa.String(253), nullable=False),
        sa.Column("title", sa.String(500), nullable=True),
        sa.Column("position", sa.Integer(), nullable=True),
        sa.Column("ownership", sa.String(16), nullable=False),
        sa.Column("detected_by", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "observation_id", "url", name="uq_ai_source_observation_url"
        ),
        *_check("ownership IN ('own', 'competitor', 'other')", "ck_ai_source_ownership"),
        *_check("position IS NULL OR position > 0", "ck_ai_source_position"),
        if_not_exists=True,
    )
    _create_indexes(
        "geo_ai_sources",
        (
            ("ix_geo_ai_sources_user_id", ("user_id",)),
            ("ix_ai_source_observation", ("user_id", "observation_id")),
            ("ix_ai_source_domain", ("user_id", "domain")),
            ("ix_ai_source_ownership", ("user_id", "ownership")),
        ),
    )


def downgrade() -> None:
    # 逆序 drop（子表先、父表后）
    op.drop_table("geo_ai_sources", if_exists=True)
    op.drop_table("geo_ai_observations", if_exists=True)
    op.drop_table("geo_ai_tracker_prompts", if_exists=True)
    op.drop_table("geo_ai_trackers", if_exists=True)