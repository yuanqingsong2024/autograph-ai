"""
扩展 Agent 确认协议字段（PM 架构文档第 4.2 节）

- 添加 tool_version, input_snapshot, display_summary, confirmed_at, executed_at
- 新增 status 索引扩展（覆盖 executing, failed）

Revision ID: 2026_10_15_extend_agent_confirmations
Revises: 2026_10_14_add_agent_confirmations
Create Date: 2026-10-15
"""
from alembic import op
import sqlalchemy as sa

revision = '2026_10_15_extend_agent_confirmations'
down_revision = '2026_10_14_add_agent_confirmations'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 添加缺失字段
    with op.batch_alter_table('chat_confirmations') as batch_op:
        batch_op.add_column(sa.Column('tool_version', sa.String(32), nullable=True))
        batch_op.add_column(sa.Column('display_summary', sa.Text, nullable=True))
        batch_op.add_column(sa.Column('confirmed_at', sa.DateTime, nullable=True))
        batch_op.add_column(sa.Column('executed_at', sa.DateTime, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('chat_confirmations') as batch_op:
        batch_op.drop_column('executed_at')
        batch_op.drop_column('confirmed_at')
        batch_op.drop_column('display_summary')
        batch_op.drop_column('tool_version')
