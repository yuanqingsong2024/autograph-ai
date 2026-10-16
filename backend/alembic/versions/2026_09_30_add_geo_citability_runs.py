"""
添加 GEO Citability Runs 表

Revision ID: add_geo_citability_runs_v1
Revises: add_geo_briefs_v1
创建日期: 2026-09-30
F5 Citability 复测对比 [AG-OPT-001]
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'add_geo_citability_runs_v1'
down_revision = 'add_geo_briefs_v1'
branch_labels = None
depends_on = None


def upgrade():
    insp = sa.inspect(op.get_bind())

    if not insp.has_table('geo_citability_runs'):
        op.create_table(
            'geo_citability_runs',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('input_type', sa.String(10), nullable=False),
            sa.Column('url', sa.String(1000), nullable=True),
            sa.Column('url_normalized', sa.String(1000), nullable=True),
            sa.Column('label', sa.String(200), nullable=True),
            sa.Column('content_hash', sa.String(64), nullable=True),
            sa.Column('excerpt', sa.String(500), nullable=True),
            sa.Column('score', sa.Float(), nullable=False),
            sa.Column('grade', sa.String(2), nullable=False),
            sa.Column('breakdown_json', sa.Text(), nullable=False),
            sa.Column('answer_block_score', sa.Float(), nullable=True),
            sa.Column('self_containment_score', sa.Float(), nullable=True),
            sa.Column('structure_score', sa.Float(), nullable=True),
            sa.Column('statistics_score', sa.Float(), nullable=True),
            sa.Column('authority_score', sa.Float(), nullable=True),
            sa.Column('suggestions_json', sa.Text(), nullable=True),
            sa.Column('word_count', sa.Integer(), nullable=True),
            sa.Column('scorer_version', sa.String(50), nullable=True),
            sa.Column('source', sa.String(30), nullable=False, server_default='citability_page'),
            sa.Column('analyzed_at', sa.DateTime(), nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.PrimaryKeyConstraint('id'),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
            sa.Index('idx_geo_citability_runs_user_id', 'user_id'),
            sa.Index('idx_geo_citability_runs_url_normalized', 'url_normalized'),
            sa.Index('idx_geo_citability_runs_label', 'label'),
            sa.Index('idx_geo_citability_runs_content_hash', 'content_hash'),
            sa.Index('idx_geo_citability_runs_user_url_analyzed', 'user_id', 'url_normalized', 'analyzed_at'),
            sa.Index('idx_geo_citability_runs_user_label_analyzed', 'user_id', 'label', 'analyzed_at'),
        )


def downgrade():
    op.drop_table('geo_citability_runs')
