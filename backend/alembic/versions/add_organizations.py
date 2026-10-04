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


def _col_exists(table: str, col: str) -> bool:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table(table):
        return False
    return col in [c["name"] for c in insp.get_columns(table)]


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("organizations"):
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

    if not insp.has_table("organization_members"):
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

    # 表可能刚在上面创建，重新获取 inspector，避免反射缓存导致误判
    insp = sa.inspect(op.get_bind())
    has_org_col = _col_exists('users', 'organization_id')
    has_fk = any(fk.get('name') == 'fk_users_organization' for fk in insp.get_foreign_keys('users'))
    if not has_org_col or not has_fk:
        with op.batch_alter_table('users') as batch_op:
            if not has_org_col:
                batch_op.add_column(sa.Column('organization_id', sa.Integer(), nullable=True))
            if not has_fk:
                batch_op.create_foreign_key(
                    'fk_users_organization',
                    'organizations',
                    ['organization_id'], ['id'],
                    ondelete='SET NULL'
                )

    # 索引
    insp = sa.inspect(op.get_bind())
    member_indexes = {idx["name"] for idx in insp.get_indexes('organization_members')}
    user_indexes = {idx["name"] for idx in insp.get_indexes('users')}
    if 'idx_org_members_org_id' not in member_indexes:
        op.create_index('idx_org_members_org_id', 'organization_members', ['organization_id'])
    if 'idx_org_members_user_id' not in member_indexes:
        op.create_index('idx_org_members_user_id', 'organization_members', ['user_id'])
    if 'idx_users_org_id' not in user_indexes:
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
