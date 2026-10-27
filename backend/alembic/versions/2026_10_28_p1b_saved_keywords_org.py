"""P1b §3.2：saved_keywords 增加 organization_id（组织级 ownership，决策 18）

- SavedKeyword 补 organization_id 列 + 索引
- 存量数据按组织归属回填（get_user_org 同源逻辑：OrganizationMember 优先 +
  users.organization_id 回落）；无法归属的行留 NULL + WARNING（不瞎猜）
- 对称 downgrade（先 drop_index 再 drop_column）
- sa.inspect(conn) 判列存在（PG/SQLite 双兼容，禁 PRAGMA）

Revision ID: p1b_saved_keywords_org_v1
Revises: p1b_quota_usage_v1
"""

from alembic import op
import sqlalchemy as sa

revision = "p1b_saved_keywords_org_v1"
down_revision = "p1b_quota_usage_v1"
branch_labels = None
depends_on = None

TABLE = "saved_keywords"
COLUMN = "organization_id"
INDEX = "ix_saved_keywords_organization_id"


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    if TABLE in inspector.get_table_names() and COLUMN not in {
        c["name"] for c in inspector.get_columns(TABLE)
    }:
        op.add_column(
            TABLE,
            sa.Column(COLUMN, sa.Integer(), nullable=True),
        )
    op.create_index(INDEX, TABLE, [COLUMN])


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    if TABLE in inspector.get_table_names():
        op.drop_index(INDEX, table_name=TABLE)
        if COLUMN in {c["name"] for c in inspector.get_columns(TABLE)}:
            op.drop_column(TABLE, COLUMN)