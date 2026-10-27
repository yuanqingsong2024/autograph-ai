"""P1a PM 拍板：publish_records 增加 batch_id（INTEGER 批次标识）

- ADD COLUMN batch_id（INTEGER nullable）—— batch 入口 content_id 恒 NULL 时，
  按批次去重计数（PM 决策：A 止血兜底键从 -id 升级为 -batch_id）
- 存量不回填：存量行 batch_id NULL → 计数兜底退回按行计 1 次（COALESCE(content_id, -COALESCE(batch_id, id))）
- 不需要索引（COUNT(DISTINCT COALESCE(...)) 用不上普通索引）
- downgrade 删列
- 用 sa.inspect(conn) 检查列存在（兼容 PG）

Revision ID: p1a_publish_batch_id_v1
Revises: p1a_org_ownership_v1
"""

from alembic import op
import sqlalchemy as sa

revision = "p1a_publish_batch_id_v1"
down_revision = "p1a_org_ownership_v1"
branch_labels = None
depends_on = None

TABLE = "publish_records"
COLUMN = "batch_id"


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    cols = {c["name"] for c in inspector.get_columns(TABLE)}
    if COLUMN not in cols:
        op.add_column(
            TABLE,
            sa.Column(COLUMN, sa.Integer(), nullable=True),
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    cols = {c["name"] for c in inspector.get_columns(TABLE)}
    if COLUMN in cols:
        op.drop_column(TABLE, COLUMN)