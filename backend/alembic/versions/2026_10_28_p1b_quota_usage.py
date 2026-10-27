"""P1b 决策 24：quota_usage 表（频次型配额持久化权威源）

- 唯一键 (subject_type, subject_id, feature, month)：双写时唯一冲突走 UPDATE 自增
- subject_type: 'org'/'user'；month: 'YYYY-MM'
- 用 sa.inspect(conn) 检查表存在（兼容 PG/SQLite）

Revision ID: p1b_quota_usage_v1
Revises: p1a_publish_batch_id_v1
"""

from alembic import op
import sqlalchemy as sa

revision = "p1b_quota_usage_v1"
down_revision = "p1a_publish_batch_id_v1"
branch_labels = None
depends_on = None

TABLE = "quota_usage"


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    if TABLE not in inspector.get_table_names():
        op.create_table(
            TABLE,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("subject_type", sa.String(10), nullable=False),
            sa.Column("subject_id", sa.Integer(), nullable=False),
            sa.Column("feature", sa.String(50), nullable=False),
            sa.Column("month", sa.String(7), nullable=False),
            sa.Column("usage_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
            sa.UniqueConstraint(
                "subject_type",
                "subject_id",
                "feature",
                "month",
                name="uq_quota_usage_subject_feature_month",
            ),
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    if TABLE in inspector.get_table_names():
        op.drop_table(TABLE)