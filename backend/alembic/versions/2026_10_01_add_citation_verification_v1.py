"""add_citation_verification_v1

F8: 引用验证记录表
- observation 相关字段
- verification 相关字段
- match_method

Revision ID: f8_citation_verification_v1
Revises: add_geo_citability_runs_v1
Create Date: 2026-10-01
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers
revision = 'f8_citation_verification_v1'
down_revision = 'add_geo_citability_runs_v1'
branch_labels = None
depends_on = None


def upgrade():
    """添加引用验证相关字段"""
    insp = sa.inspect(op.get_bind())

    if insp.has_table('citation_tracks'):
        for col_name in (
            'observation_method', 'observation_confidence', 'first_observed_at',
            'verification_status', 'verification_platform_label', 'verification_evidence_url',
            'verification_note', 'verified_at',
        ):
            if col_name not in [c["name"] for c in insp.get_columns('citation_tracks')]:
                col_defs = {
                    'observation_method': sa.Column('observation_method', sa.String(32), nullable=True, server_default='web_search_observation'),
                    'observation_confidence': sa.Column('observation_confidence', sa.String(8), nullable=True),
                    'first_observed_at': sa.Column('first_observed_at', sa.DateTime, nullable=True),
                    'verification_status': sa.Column('verification_status', sa.String(16), nullable=False, server_default='unverified', index=True),
                    'verification_platform_label': sa.Column('verification_platform_label', sa.String(32), nullable=True),
                    'verification_evidence_url': sa.Column('verification_evidence_url', sa.String(1000), nullable=True),
                    'verification_note': sa.Column('verification_note', sa.Text, nullable=True),
                    'verified_at': sa.Column('verified_at', sa.DateTime, nullable=True),
                }
                op.add_column('citation_tracks', col_defs[col_name])

    if insp.has_table('citation_history'):
        if 'match_method' not in [c["name"] for c in insp.get_columns('citation_history')]:
            op.add_column('citation_history', sa.Column('match_method', sa.String(16), nullable=True))


def downgrade():
    """移除引用验证相关字段"""
    # citation_tracks 表
    op.drop_column('citation_tracks', 'observation_method')
    op.drop_column('citation_tracks', 'observation_confidence')
    op.drop_column('citation_tracks', 'first_observed_at')
    op.drop_column('citation_tracks', 'verification_status')
    op.drop_column('citation_tracks', 'verification_platform_label')
    op.drop_column('citation_tracks', 'verification_evidence_url')
    op.drop_column('citation_tracks', 'verification_note')
    op.drop_column('citation_tracks', 'verified_at')

    # citation_history 表
    op.drop_column('citation_history', 'match_method')
