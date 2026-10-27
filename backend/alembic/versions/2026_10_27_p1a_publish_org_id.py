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

    # 存量回填：organization_members 优先（与运行时 org_context 同源口径）
    # - 运行时（org_context.py）：先查 OrganizationMember（user 的 org 归属），
    #   而非 users.organization_id（弱引用：换组织/移除成员时可能过期/置 NULL）
    # - 一个用户属多组织时：按 joined_at 最小（最早加入）取，并 WARNING 记录歧义
    # - 解析不出（已离开组织 / 从未入会）：保持 NULL + WARNING —— 该记录不计入
    #   任何组织额度（宁可 NULL 不可按 user 计，PM 决策 14 要求组织主体）
    # 幂等：仅回填 organization_id IS NULL 的行
    # SQLite / PG 兼容：使用标量子查询 + MIN(joined_at)
    conn.execute(
        sa.text(
            """
            UPDATE publish_records
            SET organization_id = (
                SELECT om.organization_id
                FROM organization_members om
                WHERE om.user_id = publish_records.user_id
                ORDER BY om.joined_at ASC
                LIMIT 1
            )
            WHERE organization_id IS NULL
            """
        )
    )
    # 歧义/未归属告警（仅统计，不阻断迁移；输出到迁移日志）
    ambiguous = conn.execute(
        sa.text(
            """
            SELECT pr.user_id, COUNT(DISTINCT om.organization_id) AS org_cnt
            FROM publish_records pr
            JOIN organization_members om ON om.user_id = pr.user_id
            WHERE pr.organization_id IS NULL
            GROUP BY pr.user_id
            HAVING COUNT(DISTINCT om.organization_id) > 1
            """
        )
    ).fetchall()
    if ambiguous:
        for row in ambiguous:
            print(
                f"WARNING[backfill]: user_id={row[0]} 属 {row[1]} 个组织，"
                "已按最早加入回填，其余组织不计入（额度归属歧义）"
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