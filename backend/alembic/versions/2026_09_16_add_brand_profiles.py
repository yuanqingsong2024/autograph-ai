"""添加品牌档案表

创建 brand_profiles 与 brand_profile_versions 两张表，用于保存用户的产品营销上下文
（产品定位 / 目标受众 / 痛点原话 / 竞品 / 差异化 / 异议 / 顾客语言 / 品牌语气 / 证据点 / 目标），
供所有 AI 生成与优化功能自动注入（对齐 product-marketing 技能的上下文文档模式）。

Revision ID: add_brand_profiles_v1
Revises: add_organizations_v2
Create Date: 2026-09-16

仅包含 SQLite 兼容的 CREATE TABLE（内联外键 + 索引），不包含 ALTER TABLE。
生产 PostgreSQL 由 CI postgres-migrations job 覆盖全链升级。
"""
from alembic import op
import sqlalchemy as sa

revision: str = "add_brand_profiles_v1"
down_revision: str | None = "add_organizations_v2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    # 品牌档案主表（每用户一个或多个档案，含当前版本指针语义）
    if not insp.has_table("brand_profiles"):
        op.create_table(
            "brand_profiles",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("organization_id", sa.Integer(), nullable=True),
            sa.Column("name", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )

    # 档案内容版本表（version_no 递增 + change_note 变更日志）
    if not insp.has_table("brand_profile_versions"):
        op.create_table(
            "brand_profile_versions",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("profile_id", sa.Integer(), nullable=False),
            sa.Column("version_no", sa.Integer(), nullable=False),
            sa.Column("change_note", sa.Text(), nullable=False, server_default=""),
            sa.Column("one_liner", sa.Text(), nullable=False, server_default=""),
            sa.Column("what_it_does", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.Text(), nullable=False, server_default=""),
            sa.Column("business_model", sa.Text(), nullable=False, server_default=""),
            sa.Column("target_audience", sa.Text(), nullable=False, server_default=""),
            sa.Column("personas", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("pain_points", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("competitors", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("differentiators", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("objections", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("customer_language", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("brand_voice", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("proof_points", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("goals", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["profile_id"], ["brand_profiles.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("profile_id", "version_no", name="uq_brand_profile_version"),
        )

    if insp.has_table("brand_profiles"):
        if not any(idx["name"] == 'idx_brand_profiles_user_id' for idx in insp.get_indexes("brand_profiles")):
            op.create_index("idx_brand_profiles_user_id", "brand_profiles", ["user_id"])
    if insp.has_table("brand_profile_versions"):
        if not any(idx["name"] == 'idx_brand_profile_versions_profile_id' for idx in insp.get_indexes("brand_profile_versions")):
            op.create_index("idx_brand_profile_versions_profile_id", "brand_profile_versions", ["profile_id"])


def downgrade() -> None:
    op.drop_index("idx_brand_profile_versions_profile_id", table_name="brand_profile_versions")
    op.drop_index("idx_brand_profiles_user_id", table_name="brand_profiles")
    op.drop_table("brand_profile_versions")
    op.drop_table("brand_profiles")
