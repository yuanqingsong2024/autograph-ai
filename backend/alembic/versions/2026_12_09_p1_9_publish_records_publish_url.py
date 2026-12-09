"""P1-9-BE：publish_records 新增真实发布 URL 列 publish_url

背景（详见 report-P1-9-BE.md）：
- 历史 bug：单条/批量发布的 INSERT 把 publish_url 实参错位传给了 response_data 列，
  真实内容 URL 从未真正落库（失败路径下 response_data 恒为 NULL）。
- 本迁移只新增列，**不做**猜测式回填：存量 response_data 实测全为 NULL（见报告），
  无 URL 可回填，查不清就不回填。

Revision ID: p1_9_publish_url_v1
Revises: obs1_password_reset_v1
"""

from alembic import op
import sqlalchemy as sa

revision = "p1_9_publish_url_v1"
down_revision = "obs1_password_reset_v1"
branch_labels = None
depends_on = None

TABLE = "publish_records"
COLUMN = "publish_url"


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [c["name"] for c in inspector.get_columns(TABLE)] if TABLE in inspector.get_table_names() else []
    # 幂等：列已存在则跳过（与既有迁移守卫风格一致）
    if COLUMN in columns:
        return
    # 真实内容 URL（仅存可信的内容详情页；管理页 URL 不得写入，判定见路由层白名单）
    op.add_column(TABLE, sa.Column(COLUMN, sa.String(500), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if TABLE not in inspector.get_table_names():
        return
    columns = [c["name"] for c in inspector.get_columns(TABLE)]
    if COLUMN not in columns:
        return
    op.drop_column(TABLE, COLUMN)
