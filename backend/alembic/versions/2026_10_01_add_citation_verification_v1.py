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


def _ensure_table_from_model(table_name):
    """QA-1016 BUG-005: citation_tracks/citation_history 在早期由应用 create_all 建表，
    迁移链里没有建表步骤。全新库上先按 ORM 模型建表（已含本迁移的新列），
    已有表时只补缺失列。返回 True 表示表是本次新建的。"""
    bind = op.get_bind()
    if table_name in sa.inspect(bind).get_table_names():
        return False
    from backend.models.db_models import Base
    Base.metadata.tables[table_name].create(bind, checkfirst=True)
    return True


def _add_missing(table_name, columns):
    existing = {c['name'] for c in sa.inspect(op.get_bind()).get_columns(table_name)}
    for col in columns:
        if col.name not in existing:
            op.add_column(table_name, col)


def upgrade():
    """添加引用验证相关字段"""
    # citation_tracks 表新增字段
    if not _ensure_table_from_model('citation_tracks'):
        _add_missing('citation_tracks', [
            sa.Column('observation_method', sa.String(32), nullable=True, server_default='web_search_observation'),
            sa.Column('observation_confidence', sa.String(8), nullable=True),
            sa.Column('first_observed_at', sa.DateTime, nullable=True),
            sa.Column('verification_status', sa.String(16), nullable=False, server_default='unverified', index=True),
            sa.Column('verification_platform_label', sa.String(32), nullable=True),
            sa.Column('verification_evidence_url', sa.String(1000), nullable=True),
            sa.Column('verification_note', sa.Text, nullable=True),
            sa.Column('verified_at', sa.DateTime, nullable=True),
        ])

    # citation_history 表新增字段
    if not _ensure_table_from_model('citation_history'):
        _add_missing('citation_history', [sa.Column('match_method', sa.String(16), nullable=True)])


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
