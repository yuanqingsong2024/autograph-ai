"""添加 user_profiles 表

创建 user_profiles 表，保存用户内容创作画像（内容类型/平台/品类偏好、创作时间模式、
内容统计），供智能推荐服务（recommendation_service）与 generated_contents 触发器使用。
此前该表在代码中被引用但从未在任何迁移中创建，导致推荐接口报 "no such table: user_profiles"。

Revision ID: add_user_profiles_v1
Revises: add_brand_profiles_v1
Create Date: 2026-09-17

仅包含 SQLite 兼容的 CREATE TABLE（内联外键 + 索引）。
"""
from alembic import op
import sqlalchemy as sa

revision: str = "add_user_profiles_v1"
down_revision: str | None = "add_brand_profiles_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    if not insp.has_table("user_profiles"):
        op.create_table(
            "user_profiles",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("content_type_preferences", sa.Text(), nullable=True),
            sa.Column("platform_preferences", sa.Text(), nullable=True),
            sa.Column("category_preferences", sa.Text(), nullable=True),
            sa.Column("creation_time_pattern", sa.Text(), nullable=True),
            sa.Column("total_contents", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_published", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("avg_content_quality", sa.Float(), nullable=False, server_default="0"),
            sa.Column("active_days", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_active_at", sa.String(length=64), nullable=True),
            sa.Column("profile_updated_at", sa.String(length=64), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )

    if insp.has_table("user_profiles"):
        if not any(idx["name"] == 'idx_user_profiles_user_id' for idx in insp.get_indexes("user_profiles")):
            op.create_index("idx_user_profiles_user_id", "user_profiles", ["user_id"], unique=True)


def downgrade() -> None:
    op.drop_index("idx_user_profiles_user_id", table_name="user_profiles")
    op.drop_table("user_profiles")
