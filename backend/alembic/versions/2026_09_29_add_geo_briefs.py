"""
添加 GEO Briefs 表

Revision ID: add_geo_briefs_v1
Revises: add_geo_eeat_checklists_v1
创建日期: 2026-09-29
F2 GEO Brief 持久化与编辑 [AG-OPT-003]
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'add_geo_briefs_v1'
down_revision = 'add_geo_eeat_checklists_v1'
branch_labels = None
depends_on = None


def upgrade():
    insp = sa.inspect(op.get_bind())

    if not insp.has_table('geo_briefs'):
        op.create_table(
            'geo_briefs',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('title', sa.String(300), nullable=False),
            sa.Column('seed_keyword', sa.String(255), nullable=False),
            sa.Column('target_platform', sa.String(50), nullable=True),
            sa.Column('status', sa.String(20), nullable=False, server_default='draft'),
            sa.Column('questions_json', sa.Text(), nullable=False),
            sa.Column('guidelines_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('question_source_meta_json', sa.Text(), nullable=True),
            sa.Column('question_set_id', sa.Integer(), nullable=True),
            sa.Column('last_generated_content_id', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), onupdate=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.PrimaryKeyConstraint('id'),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
            sa.Index('idx_geo_briefs_user_id', 'user_id'),
            sa.Index('idx_geo_briefs_seed_keyword', 'seed_keyword'),
            sa.Index('idx_geo_briefs_user_updated', 'user_id', 'updated_at'),
        )


def downgrade():
    op.drop_table('geo_briefs')
