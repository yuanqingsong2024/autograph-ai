"""添加组织和成员表

Revision ID: add_organizations_v2
Revises: a1f2b3c4d5e6
Create Date: 2026-09-11

"""
from alembic import op
import sqlalchemy as sa

revision = 'add_organizations_v2'
down_revision = 'a1f2b3c4d5e6'
branch_labels = None
depends_on = None


def upgrade():
    # 创建 organizations 表
    op.create_table(
        'organizations',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('plan', sa.String(length=50), nullable=False, server_default='free'),
        sa.Column('stripe_customer_id', sa.String(length=255), nullable=True),
        sa.Column('stripe_subscription_id', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    # 创建 organization_members 表
    op.create_table(
        'organization_members',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('organization_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=50), nullable=False, server_default='member'),
        sa.Column('invited_by', sa.Integer(), nullable=True),
        sa.Column('joined_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['invited_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'user_id', name='uq_org_member')
    )

    # 为 users 表添加 organization_id 外键
    # QA-1016 BUG-005: SQLite 不支持 ALTER 约束，用 batch 模式（PostgreSQL 上等价于直接 ALTER）
    with op.batch_alter_table('users') as batch_op:
        batch_op.add_column(sa.Column('organization_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            'fk_users_organization',
            'organizations',
            ['organization_id'], ['id'],
            ondelete='SET NULL'
        )

    # 索引
    op.create_index('idx_org_members_org_id', 'organization_members', ['organization_id'])
    op.create_index('idx_org_members_user_id', 'organization_members', ['user_id'])
    op.create_index('idx_users_org_id', 'users', ['organization_id'])


def downgrade():
    op.drop_index('idx_users_org_id', table_name='users')
    op.drop_index('idx_org_members_user_id', table_name='organization_members')
    op.drop_index('idx_org_members_org_id', table_name='organization_members')
    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_constraint('fk_users_organization', type_='foreignkey')
        batch_op.drop_column('organization_id')
    op.drop_table('organization_members')
    op.drop_table('organizations')
