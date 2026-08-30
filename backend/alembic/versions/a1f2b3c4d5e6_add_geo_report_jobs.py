"""新增 geo_report_jobs 报告任务表。

Revision ID: a1f2b3c4d5e6
Revises: repair_collection_schema
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "a1f2b3c4d5e6"
down_revision: str | Sequence[str] | None = "repair_collection_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "geo_report_jobs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("campaign_id", sa.Integer(), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("run_ids", sa.JSON(), nullable=False),
        sa.Column("filters", sa.JSON(), nullable=True),
        sa.Column("format", sa.String(length=8), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="queued"),
        sa.Column("content", sa.LargeBinary(), nullable=True),
        sa.Column("content_size", sa.Integer(), nullable=True),
        sa.Column("download_token", sa.String(length=64), nullable=True),
        sa.Column("media_type", sa.String(length=100), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["campaign_id"], ["geo_campaigns.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "request_hash", name="uq_report_job_request_hash"),
        if_not_exists=True,
    )
    with op.batch_alter_table("geo_report_jobs") as batch_op:
        batch_op.create_index("ix_report_job_user_status", ["user_id", "status"], if_not_exists=True)


def downgrade() -> None:
    with op.batch_alter_table("geo_report_jobs") as batch_op:
        batch_op.drop_index("ix_report_job_user_status", if_exists=True)
    op.drop_table("geo_report_jobs", if_exists=True)
