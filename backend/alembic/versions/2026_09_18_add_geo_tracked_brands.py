"""添加 geo_tracked_brands 表

创建 geo_tracked_brands 表，保存用户主动添加待监控的品牌列表（品牌追踪功能），
与 geo_brand_mentions（品牌提及记录）语义区分。

Revision ID: add_geo_tracked_brands_v1
Revises: add_workspace_snapshots_v1
Create Date: 2026-09-18

仅包含 SQLite 兼容的 CREATE TABLE。
"""
from alembic import op
import sqlalchemy as sa

revision: str = "add_geo_tracked_brands_v1"
down_revision: str | None = "add_workspace_snapshots_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    if not insp.has_table("geo_tracked_brands"):
        op.create_table(
            "geo_tracked_brands",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.Text(), nullable=False),
            sa.Column("website", sa.String(length=500), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )

    if insp.has_table("geo_tracked_brands"):
        if not any(idx["name"] == 'idx_geo_tracked_brands_user' for idx in insp.get_indexes("geo_tracked_brands")):
            op.create_index("idx_geo_tracked_brands_user", "geo_tracked_brands", ["user_id"])


def downgrade() -> None:
    op.drop_index("idx_geo_tracked_brands_user", table_name="geo_tracked_brands")
    op.drop_table("geo_tracked_brands")
