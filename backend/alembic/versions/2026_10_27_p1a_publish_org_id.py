"""P1a：publish_records 增加 organization_id + 索引（PM 决策 14 按组织计数）

- ADD COLUMN organization_id（nullable，避免迁移失败）
- 存量回填：user_id → users.organization_id
- 按组织计数是高频查询（每次发布 COUNT DISTINCT content_id WHERE organization_id=:org），
  必须建索引；downgrade 时删索引。
- 用 sa.inspect(conn) 检查列/索引存在（不依赖 SQLite 专有 PRAGMA，兼容 PG）。

Revision ID: p1a_publish_org_id_v1
Revises: geo_mentions_sentiment_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "p1a_publish_org_id_v1"
down_revision = "geo_mentions_sentiment_v1"
branch_labels = None
depends_on = None

INDEX_NAME = "ix_publish_records_organization_id"


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    cols = {c["name"] for c in inspector.get_columns("publish_records")}
    if "organization_id" not in cols:
        op.add_column(
            "publish_records",
            sa.Column("organization_id", sa.Integer(), nullable=True),
        )

    # 存量回填：user_id → users.organization_id（幂等：仅回填 NULL 行）
    conn.execute(
        sa.text(
            "UPDATE publish_records SET organization_id = "
            "(SELECT u.organization_id FROM users u WHERE u.id = publish_records.user_id) "
            "WHERE organization_id IS NULL"
        )
    )

    # 建索引（按组织计数是高频查询）
    indexes = {ix["name"] for ix in inspector.get_indexes("publish_records")}
    if INDEX_NAME not in indexes:
        op.create_index(INDEX_NAME, "publish_records", ["organization_id"])


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    indexes = {ix["name"] for ix in inspector.get_indexes("publish_records")}
    if INDEX_NAME in indexes:
        op.drop_index(INDEX_NAME, table_name="publish_records")
    cols = {c["name"] for c in inspector.get_columns("publish_records")}
    if "organization_id" in cols:
        op.drop_column("publish_records", "organization_id")