"""P1a 决策 18：GeneratedContent / CollectedData 增加 organization_id（组织级 ownership）

- ADD COLUMN organization_id（nullable，避免迁移失败）
- 存量回填：user_id → users.organization_id（幂等：仅回填 NULL 行）
- 组织级 ownership 是高频查询（validate/delete/update 均按 org 过滤），建索引；
  downgrade 时删索引
- 用 sa.inspect(conn) 检查列/索引存在（不依赖 SQLite 专有 PRAGMA，兼容 PG）

Revision ID: p1a_org_ownership_v1
Revises: p1a_publish_org_id_v1
"""

from alembic import op
import sqlalchemy as sa

revision = "p1a_org_ownership_v1"
down_revision = "p1a_publish_org_id_v1"
branch_labels = None
depends_on = None

TABLES = [
    ("generated_content", "ix_generated_content_organization_id"),
    ("collected_data", "ix_collected_data_organization_id"),
]


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    for table, index_name in TABLES:
        cols = {c["name"] for c in inspector.get_columns(table)}
        if "organization_id" not in cols:
            op.add_column(
                table,
                sa.Column("organization_id", sa.Integer(), nullable=True),
            )

        # 存量回填：organization_members 优先（PM 决策 23 唯一权威口径，与
        # publish_records 回填 p1a_publish_org_id_v1 同源）；多组织按 joined_at 最早
        # 取；解析不出（已离开/从未入会）保持 NULL，不猜测、不回退用户级
        # 幂等：仅回填 organization_id IS NULL 的行；SQLite / PG 兼容（标量子查询）
        conn.execute(
            sa.text(
                f"""
                UPDATE {table}
                SET organization_id = (
                    SELECT om.organization_id
                    FROM organization_members om
                    WHERE om.user_id = {table}.user_id
                    ORDER BY om.joined_at ASC
                    LIMIT 1
                )
                WHERE organization_id IS NULL
                """
            )
        )

        # 建索引（组织级 ownership 是高频查询）
        indexes = {ix["name"] for ix in inspector.get_indexes(table)}
        if index_name not in indexes:
            op.create_index(index_name, table, ["organization_id"])


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    for table, index_name in TABLES:
        indexes = {ix["name"] for ix in inspector.get_indexes(table)}
        if index_name in indexes:
            op.drop_index(index_name, table_name=table)
        cols = {c["name"] for c in inspector.get_columns(table)}
        if "organization_id" in cols:
            op.drop_column(table, "organization_id")