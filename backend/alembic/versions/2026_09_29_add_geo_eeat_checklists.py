"""添加 E-E-A-T 清单表 geo_eeat_checklists

F1 功能的核心数据表：
- 存储用户保存的 E-E-A-T 检测清单
- 支持 CRUD、重新检测、人工状态持久化

Revision ID: add_geo_eeat_checklists_v1
Revises: add_share_audit_tables_v1
Create Date: 2026-09-29

F1 E-E-A-T 真清单与 Dashboard 去假 [AG-OPT-004]
"""
from alembic import op
import sqlalchemy as sa

revision: str = "add_geo_eeat_checklists_v1"
down_revision: str | None = "add_share_audit_tables_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    if not insp.has_table("geo_eeat_checklists"):
        op.create_table(
            "geo_eeat_checklists",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("title", sa.String(length=500), nullable=True),
            sa.Column("url", sa.String(length=1000), nullable=True),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("content_hash", sa.String(length=64), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=True),
            sa.Column("source", sa.String(length=30), nullable=False, server_default="manual"),
            sa.Column("content_id", sa.Integer(), nullable=True),
            sa.Column("analysis_json", sa.Text(), nullable=False),
            sa.Column("overall_score", sa.Integer(), nullable=True),
            sa.Column("experience_score", sa.Integer(), nullable=True),
            sa.Column("expertise_score", sa.Integer(), nullable=True),
            sa.Column("authoritativeness_score", sa.Integer(), nullable=True),
            sa.Column("trustworthiness_score", sa.Integer(), nullable=True),
            sa.Column("item_states_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("done_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_items", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("analyzed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
    if insp.has_table("geo_eeat_checklists"):
        for idx_name, cols in [
            ("ix_geo_eeat_checklists_content_hash", ["content_hash"]),
            ("ix_geo_eeat_checklists_user_updated", ["user_id", "updated_at"]),
            ("ix_geo_eeat_checklists_user_id", ["user_id"]),
        ]:
            if not any(idx["name"] == idx_name for idx in insp.get_indexes("geo_eeat_checklists")):
                op.create_index(idx_name, "geo_eeat_checklists", cols)


def downgrade() -> None:
    op.drop_index("ix_geo_eeat_checklists_user_id", table_name="geo_eeat_checklists")
    op.drop_index("ix_geo_eeat_checklists_user_updated", table_name="geo_eeat_checklists")
    op.drop_index("ix_geo_eeat_checklists_content_hash", table_name="geo_eeat_checklists")
    op.drop_table("geo_eeat_checklists")
