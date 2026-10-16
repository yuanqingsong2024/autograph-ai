"""
扩展 agent_action_audit 审计字段（QA-1016 BUG-004）

开发库 alembic_version 已是 2026_10_15_extend_agent_audit，且 agent_action_audit
已带 risk_level / result_summary / request_id / error_message 四列，但该修订文件
从未提交进仓库。confirmation_service 写审计时依赖 risk_level、result_summary，
因此在此补回该修订（幂等：列已存在则跳过）。

Revision ID: 2026_10_15_extend_agent_audit
Revises: 2026_10_15_extend_agent_confirmations
Create Date: 2026-10-15
"""
from alembic import op
import sqlalchemy as sa

revision = '2026_10_15_extend_agent_audit'
down_revision = '2026_10_15_extend_agent_confirmations'
branch_labels = None
depends_on = None

_COLUMNS = [
    ('risk_level', lambda: sa.Column('risk_level', sa.String(16), nullable=True)),
    ('result_summary', lambda: sa.Column('result_summary', sa.Text, nullable=True)),
    ('request_id', lambda: sa.Column('request_id', sa.String(64), nullable=True)),
    ('error_message', lambda: sa.Column('error_message', sa.Text, nullable=True)),
]


def _existing_columns():
    return {c['name'] for c in sa.inspect(op.get_bind()).get_columns('agent_action_audit')}


def upgrade() -> None:
    existing = _existing_columns()
    missing = [make() for name, make in _COLUMNS if name not in existing]
    if missing:
        with op.batch_alter_table('agent_action_audit') as batch_op:
            for col in missing:
                batch_op.add_column(col)


def downgrade() -> None:
    existing = _existing_columns()
    drop = [name for name, _ in reversed(_COLUMNS) if name in existing]
    if drop:
        with op.batch_alter_table('agent_action_audit') as batch_op:
            for name in drop:
                batch_op.drop_column(name)
