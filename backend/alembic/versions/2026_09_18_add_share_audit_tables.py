"""添加 report_share_links / scheduled_audits / scheduled_audit_runs 表

补全两个此前因模型缺失而无法启用的功能的数据层：
- report_share_links：SEO 审计报告分享链接（share_link 路由）
- scheduled_audits + scheduled_audit_runs：定时网站审计任务（scheduled_audit 路由）

Revision ID: add_share_audit_tables_v1
Revises: add_geo_tracked_brands_v1
Create Date: 2026-09-18

仅包含 SQLite 兼容的 CREATE TABLE。
"""
from alembic import op
import sqlalchemy as sa

revision: str = "add_share_audit_tables_v1"
down_revision: str | None = "add_geo_tracked_brands_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    if not insp.has_table("report_share_links"):
        op.create_table(
            "report_share_links",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("report_id", sa.Integer(), nullable=True),
            sa.Column("share_token", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("password", sa.String(length=255), nullable=True),
            sa.Column("expires_at", sa.DateTime(), nullable=True),
            sa.Column("allow_download", sa.String(length=5), nullable=False, server_default="true"),
            sa.Column("view_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_active", sa.String(length=5), nullable=False, server_default="true"),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("share_token"),
        )
    if insp.has_table("report_share_links"):
        if not any(idx["name"] == 'ix_report_share_links_share_token' for idx in insp.get_indexes("report_share_links")):
            op.create_index("ix_report_share_links_share_token", "report_share_links", ["share_token"])

    if not insp.has_table("scheduled_audits"):
        op.create_table(
            "scheduled_audits",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("url", sa.String(length=500), nullable=False),
            sa.Column("domain", sa.String(length=200), nullable=True),
            sa.Column("max_pages", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("schedule_type", sa.String(length=20), nullable=False),
            sa.Column("schedule_cron", sa.String(length=100), nullable=True),
            sa.Column("next_run_at", sa.DateTime(), nullable=True),
            sa.Column("last_run_at", sa.DateTime(), nullable=True),
            sa.Column("run_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_active", sa.String(length=5), nullable=False, server_default="true"),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )

    if not insp.has_table("scheduled_audit_runs"):
        op.create_table(
            "scheduled_audit_runs",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("task_id", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="running"),
            sa.Column("started_at", sa.DateTime(), nullable=True),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["task_id"], ["scheduled_audits.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )


def downgrade() -> None:
    op.drop_table("scheduled_audit_runs")
    op.drop_table("scheduled_audits")
    op.drop_index("ix_report_share_links_share_token", table_name="report_share_links")
    op.drop_table("report_share_links")
