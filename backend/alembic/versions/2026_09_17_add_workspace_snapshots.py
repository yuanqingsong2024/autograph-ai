"""添加 workspace_analysis_snapshots 表

创建 workspace_analysis_snapshots 表，保存 SEO/GEO 分析结果快照，
供内容工作台"从分析结果导入"面板读取（workspace_import 路由）。

Revision ID: add_workspace_snapshots_v1
Revises: add_user_profiles_v1
Create Date: 2026-09-17

仅包含 SQLite 兼容的 CREATE TABLE（内联索引）。
"""
from alembic import op
import sqlalchemy as sa

revision: str = "add_workspace_snapshots_v1"
down_revision: str | None = "add_user_profiles_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    if not insp.has_table("workspace_analysis_snapshots"):
        op.create_table(
            "workspace_analysis_snapshots",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("analysis_type", sa.String(length=20), nullable=False),
            sa.Column("payload", sa.Text(), nullable=False),
            sa.Column("source_content", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint("id"),
        )

    if insp.has_table("workspace_analysis_snapshots"):
        if not any(idx["name"] == 'idx_analysis_snapshots_user' for idx in insp.get_indexes("workspace_analysis_snapshots")):
            op.create_index(
                "idx_analysis_snapshots_user",
                "workspace_analysis_snapshots",
                ["user_id", "analysis_type", "created_at"],
            )


def downgrade() -> None:
    op.drop_index("idx_analysis_snapshots_user", table_name="workspace_analysis_snapshots")
    op.drop_table("workspace_analysis_snapshots")
