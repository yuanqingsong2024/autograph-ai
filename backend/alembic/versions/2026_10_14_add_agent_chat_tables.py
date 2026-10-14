"""
添加 Agent 智能助手会话表

Revision ID: 2026_10_14_add_agent_chat_tables
Revises: 2026_10_01_add_citation_verification_v1
Create Date: 2026-10-14

- chat_sessions: Agent 会话表（UUID 主键）
- chat_messages: Agent 消息表（UUID 主键）
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '2026_10_14_add_agent_chat_tables'
down_revision = 'f8_citation_verification_v1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 创建 chat_sessions 表
    op.create_table(
        'chat_sessions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('organization_id', sa.Integer, nullable=True),
        sa.Column('title', sa.String(200), nullable=False, server_default='新会话'),
        sa.Column('scope', sa.String(32), nullable=False, server_default='global_agent'),
        sa.Column('status', sa.String(16), nullable=False, server_default='active'),
        sa.Column('route_context', sa.Text, nullable=False, server_default='{}'),
        sa.Column('message_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('last_message_at', sa.DateTime, nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # 创建 chat_sessions 索引
    op.create_index('idx_chat_sessions_user_updated', 'chat_sessions', ['user_id', 'updated_at'])
    op.create_index('idx_chat_sessions_org_updated', 'chat_sessions', ['organization_id', 'updated_at'])

    # 添加 CHECK 约束（SQLite 不支持，需在应用层验证）
    # op.create_check_constraint('ck_chat_sessions_scope', 'chat_sessions', "scope = 'global_agent'")
    # op.create_check_constraint('ck_chat_sessions_status', 'chat_sessions', "status IN ('active', 'archived', 'deleted')")

    # 创建 chat_messages 表
    op.create_table(
        'chat_messages',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('session_id', sa.String(36), sa.ForeignKey('chat_sessions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('role', sa.String(16), nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('message_type', sa.String(16), nullable=False, server_default='text'),
        sa.Column('intent', sa.String(64), nullable=True),
        sa.Column('model', sa.String(128), nullable=True),
        sa.Column('provider', sa.String(64), nullable=True),
        sa.Column('tool_calls', sa.Text, nullable=False, server_default='[]'),
        sa.Column('attachments', sa.Text, nullable=False, server_default='[]'),
        sa.Column('suggestions', sa.Text, nullable=False, server_default='[]'),
        sa.Column('citations', sa.Text, nullable=False, server_default='[]'),
        sa.Column('prompt_tokens', sa.Integer, nullable=True),
        sa.Column('completion_tokens', sa.Integer, nullable=True),
        sa.Column('status', sa.String(16), nullable=False, server_default='completed'),
        sa.Column('error_code', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    # 创建 chat_messages 索引
    op.create_index('idx_chat_messages_session_created', 'chat_messages', ['session_id', 'created_at'])
    op.create_index('idx_chat_messages_user_created', 'chat_messages', ['user_id', 'created_at'])

    # 添加 CHECK 约束（SQLite 不支持）
    # op.create_check_constraint('ck_chat_messages_role', 'chat_messages', "role IN ('user', 'assistant', 'system', 'tool')")
    # op.create_check_constraint('ck_chat_messages_type', 'chat_messages', "message_type IN ('text', 'tool_call', 'tool_result', 'error')")
    # op.create_check_constraint('ck_chat_messages_status', 'chat_messages', "status IN ('pending', 'completed', 'failed')")


def downgrade() -> None:
    op.drop_index('idx_chat_messages_user_created', table_name='chat_messages')
    op.drop_index('idx_chat_messages_session_created', table_name='chat_messages')
    op.drop_table('chat_messages')

    op.drop_index('idx_chat_sessions_org_updated', table_name='chat_sessions')
    op.drop_index('idx_chat_sessions_user_updated', table_name='chat_sessions')
    op.drop_table('chat_sessions')
