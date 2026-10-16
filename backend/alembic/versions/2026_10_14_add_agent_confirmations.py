"""
P1: Agent 写动作确认与审计表

- chat_confirmations: 二次确认 token 表
- agent_action_audit: 写动作审计日志

Revision ID: 2026_10_14_add_agent_confirmations
Revises: 2026_10_14_add_agent_chat_tables
Create Date: 2026-10-14
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '2026_10_14_add_agent_confirmations'
down_revision = '2026_10_14_add_agent_chat_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 创建 chat_confirmations 表
    op.create_table(
        'chat_confirmations',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('session_id', sa.String(36), sa.ForeignKey('chat_sessions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('message_id', sa.String(36), sa.ForeignKey('chat_messages.id', ondelete='CASCADE'), nullable=True),
        sa.Column('tool_id', sa.String(128), nullable=False),
        sa.Column('tool_input', sa.Text, nullable=False, server_default='{}'),
        sa.Column('input_hash', sa.String(64), nullable=False),
        sa.Column('risk_level', sa.String(16), nullable=False),
        sa.Column('status', sa.String(16), nullable=False, server_default='pending'),
        sa.Column('expires_at', sa.DateTime, nullable=False),
        sa.Column('used_at', sa.DateTime, nullable=True),
        sa.Column('cancelled_at', sa.DateTime, nullable=True),
        sa.Column('result_message_id', sa.String(36), nullable=True),
        sa.Column('result_ref', sa.String(255), nullable=True),
        sa.Column('error_code', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    op.create_index('idx_chat_confirmations_user_status', 'chat_confirmations', ['user_id', 'status'])
    op.create_index('idx_chat_confirmations_session_status', 'chat_confirmations', ['session_id', 'status'])

    # 创建 agent_action_audit 表
    op.create_table(
        'agent_action_audit',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.Integer, nullable=False, index=True),
        sa.Column('session_id', sa.String(36), nullable=False),
        sa.Column('confirmation_id', sa.String(36), nullable=True),
        sa.Column('tool_id', sa.String(128), nullable=False),
        sa.Column('action', sa.String(16), nullable=False),
        sa.Column('input_hash', sa.String(64), nullable=True),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('result_ref', sa.String(255), nullable=True),
        sa.Column('idempotency_key_hash', sa.String(64), nullable=True),
        sa.Column('error_code', sa.String(64), nullable=True),
        sa.Column('latency_ms', sa.Integer, nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_index('idx_agent_action_audit_user_time', 'agent_action_audit', ['user_id', 'created_at'])
    op.create_index('idx_agent_action_audit_session', 'agent_action_audit', ['session_id', 'created_at'])


def downgrade() -> None:
    op.drop_index('idx_agent_action_audit_session', table_name='agent_action_audit')
    op.drop_index('idx_agent_action_audit_user_time', table_name='agent_action_audit')
    op.drop_table('agent_action_audit')

    op.drop_index('idx_chat_confirmations_session_status', table_name='chat_confirmations')
    op.drop_index('idx_chat_confirmations_user_status', table_name='chat_confirmations')
    op.drop_table('chat_confirmations')
