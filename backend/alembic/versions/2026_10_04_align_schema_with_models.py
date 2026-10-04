"""align_schema_with_models_v1

Align DB schema with SQLAlchemy models in db_models.py.

Revision ID: align_schema_with_models_v1
Revises: f8_citation_verification_v1
Create Date: 2026-10-04
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers
revision = 'align_schema_with_models_v1'
down_revision = 'f8_citation_verification_v1'
branch_labels = None
depends_on = None


# =============================================================================
# Data-driven column definitions for the 29 missing columns
# Each tuple: (table_name, Column)
# =============================================================================
def _added_columns():
    """返回 (table, Column) 列表；每次调用新建 Column，避免同进程内重复 attach。"""
    return [
    # ai_model_configs
    ('ai_model_configs', sa.Column('secret_key', sa.Text(), nullable=True)),
    ('ai_model_configs', sa.Column('is_enabled', sa.Boolean(), nullable=True, server_default=sa.true())),
    ('ai_model_configs', sa.Column('is_available', sa.Boolean(), nullable=True, server_default=sa.true())),
    
    # ai_providers
    ('ai_providers', sa.Column('api_key', sa.Text(), nullable=True, server_default='')),  # NOT NULL in model with default ''
    ('ai_providers', sa.Column('secret_key', sa.Text(), nullable=True)),
    ('ai_providers', sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default=sa.true())),
    ('ai_providers', sa.Column('is_builtin', sa.Boolean(), nullable=False, server_default=sa.true())),
    
    # ai_usage_records
    ('ai_usage_records', sa.Column('error_message', sa.Text(), nullable=True)),
    
    # api_keys
    ('api_keys', sa.Column('encrypted_api_key', sa.Text(), nullable=True)),  # existing rows need nullable
    ('api_keys', sa.Column('encrypted_secret_key', sa.Text(), nullable=True)),
    ('api_keys', sa.Column('is_default', sa.Boolean(), nullable=True, server_default=sa.false())),
    
    # backup_records
    ('backup_records', sa.Column('backup_path', sa.Text(), nullable=True)),
    
    # optimization_history
    ('optimization_history', sa.Column('original_content', sa.Text(), nullable=True)),  # existing rows need nullable
    ('optimization_history', sa.Column('optimized_content', sa.Text(), nullable=True)),  # existing rows need nullable
    
    # platform_settings
    ('platform_settings', sa.Column('setting_value', sa.Text(), nullable=True)),
    ('platform_settings', sa.Column('is_encrypted', sa.Boolean(), nullable=True, server_default=sa.false())),
    
    # security_settings
    ('security_settings', sa.Column('is_sensitive', sa.Boolean(), nullable=True, server_default=sa.false())),
    
    # seo_quota
    ('seo_quota', sa.Column('last_daily_reset_at', sa.DateTime(), nullable=True)),
    ('seo_quota', sa.Column('last_monthly_reset_at', sa.DateTime(), nullable=True)),
    
    # ai_provider_models
    ('ai_provider_models', sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default=sa.true())),
    ('ai_provider_models', sa.Column('is_default', sa.Boolean(), nullable=False, server_default=sa.false())),
    ('ai_provider_models', sa.Column('is_builtin', sa.Boolean(), nullable=False, server_default=sa.true())),
    
    # collected_data
    ('collected_data', sa.Column('collected_at', sa.DateTime(), nullable=True)),
    
    # document_versions
    ('document_versions', sa.Column('summary', sa.Text(), nullable=True)),
    ('document_versions', sa.Column('saved_at', sa.DateTime(), nullable=True)),
    ('document_versions', sa.Column('is_auto_save', sa.Boolean(), nullable=True, server_default=sa.false())),
    
    # publish_records
    ('publish_records', sa.Column('response_data', sa.Text(), nullable=True)),
    
    # workflow_runs
    ('workflow_runs', sa.Column('results', sa.Text(), nullable=True)),
    ('workflow_runs', sa.Column('error', sa.Text(), nullable=True)),
    ]


def upgrade():
    """Create missing tables and add missing columns to align with models."""
    insp = sa.inspect(op.get_bind())

    # ============================================================
    # 1. Create tables without FK dependencies first
    # ============================================================

    # saved_keywords
    if not insp.has_table('saved_keywords'):
        op.create_table(
            'saved_keywords',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('project_id', sa.Integer(), nullable=True),
            sa.Column('keyword', sa.String(length=255), nullable=False),
            sa.Column('search_volume', sa.Integer(), nullable=True),
            sa.Column('difficulty', sa.Float(), nullable=True),
            sa.Column('cpc', sa.Float(), nullable=True),
            sa.Column('competition', sa.Float(), nullable=True),
            sa.Column('intent', sa.String(length=50), nullable=True),
            sa.Column('tags', sa.Text(), nullable=True),
            sa.Column('location_code', sa.String(length=32), nullable=True),
            sa.Column('location_name', sa.String(length=128), nullable=True),
            sa.Column('language_code', sa.String(length=16), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_saved_keywords_user_id', 'saved_keywords', ['user_id'])
        op.create_index('ix_saved_keywords_project_id', 'saved_keywords', ['project_id'])
        op.create_index('ix_saved_keywords_keyword', 'saved_keywords', ['keyword'])
        op.create_index('ix_saved_keywords_intent', 'saved_keywords', ['intent'])
        op.create_index('ix_saved_keywords_created_at', 'saved_keywords', ['created_at'])

    # competitor_profiles
    if not insp.has_table('competitor_profiles'):
        op.create_table(
            'competitor_profiles',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('domain', sa.String(length=500), nullable=False),
            sa.Column('seo_score', sa.Float(), nullable=True),
            sa.Column('geo_score', sa.Float(), nullable=True),
            sa.Column('backlink_count', sa.Integer(), nullable=True),
            sa.Column('domain_authority', sa.Float(), nullable=True),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('first_analyzed_at', sa.DateTime(), nullable=True),
            sa.Column('last_analyzed_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_competitor_profiles_user_id', 'competitor_profiles', ['user_id'])
        op.create_index('ix_competitor_profiles_domain', 'competitor_profiles', ['domain'])
        op.create_index('ix_competitor_profiles_last_analyzed_at', 'competitor_profiles', ['last_analyzed_at'])

    # trending_topics
    if not insp.has_table('trending_topics'):
        op.create_table(
            'trending_topics',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('title', sa.Text(), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('category', sa.String(length=100), nullable=True),
            sa.Column('source', sa.String(length=50), nullable=False),
            sa.Column('source_url', sa.Text(), nullable=True),
            sa.Column('source_id', sa.String(length=255), nullable=False),
            sa.Column('heat_index', sa.Float(), nullable=True),
            sa.Column('rank_position', sa.Integer(), nullable=True),
            sa.Column('trend', sa.String(length=20), nullable=True),
            sa.Column('status', sa.String(length=20), nullable=True),
            sa.Column('trending_at', sa.DateTime(), nullable=True),
            sa.Column('expires_at', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('source', 'source_id', name='_trending_topics_source_uc')
        )

    # traffic_alerts
    if not insp.has_table('traffic_alerts'):
        op.create_table(
            'traffic_alerts',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('property_url', sa.String(length=500), nullable=False),
            sa.Column('alert_type', sa.String(length=32), nullable=False),
            sa.Column('severity', sa.String(length=16), nullable=False),
            sa.Column('metric_name', sa.String(length=32), nullable=False),
            sa.Column('current_value', sa.Float(), nullable=True),
            sa.Column('previous_value', sa.Float(), nullable=True),
            sa.Column('change_percent', sa.Float(), nullable=True),
            sa.Column('change_absolute', sa.Float(), nullable=True),
            sa.Column('period', sa.String(length=32), nullable=True),
            sa.Column('compared_period', sa.String(length=32), nullable=True),
            sa.Column('possible_causes', sa.Text(), nullable=True),
            sa.Column('recommended_actions', sa.Text(), nullable=True),
            sa.Column('status', sa.String(length=16), nullable=True),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('resolved_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_traffic_alerts_user_id', 'traffic_alerts', ['user_id'])
        op.create_index('ix_traffic_alerts_property_url', 'traffic_alerts', ['property_url'])

    # ============================================================
    # 2. Create citation tables (citation_tracks -> citation_history) and others
    # ============================================================

    # citation_tracks (depends on users only)
    if not insp.has_table('citation_tracks'):
        op.create_table(
            'citation_tracks',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('content_title', sa.String(length=500), nullable=False),
            sa.Column('content_url', sa.String(length=1000), nullable=True),
            sa.Column('content_hash', sa.String(length=128), nullable=True),
            sa.Column('tracking_keywords', sa.Text(), nullable=True),
            sa.Column('platform', sa.String(length=64), nullable=False),
            sa.Column('platform_name', sa.String(length=128), nullable=True),
            sa.Column('citation_status', sa.String(length=32), nullable=False),
            sa.Column('citation_url', sa.String(length=1000), nullable=True),
            sa.Column('citation_snippet', sa.Text(), nullable=True),
            sa.Column('citation_position', sa.Integer(), nullable=True),
            sa.Column('citation_relevance', sa.Float(), nullable=True),
            sa.Column('citation_count', sa.Integer(), nullable=False),
            sa.Column('first_cited_at', sa.DateTime(), nullable=True),
            sa.Column('last_cited_at', sa.DateTime(), nullable=True),
            sa.Column('last_scan_at', sa.DateTime(), nullable=True),
            sa.Column('scan_error', sa.Text(), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_citation_tracks_user_id', 'citation_tracks', ['user_id'])
        op.create_index('ix_citation_tracks_content_hash', 'citation_tracks', ['content_hash'])
        op.create_index('ix_citation_tracks_platform', 'citation_tracks', ['platform'])
        op.create_index('ix_citation_tracks_citation_status', 'citation_tracks', ['citation_status'])
        op.create_index('ix_citation_tracks_is_active', 'citation_tracks', ['is_active'])
        op.create_index('ix_citation_tracks_created_at', 'citation_tracks', ['created_at'])
        op.create_index('ix_citation_tracks_last_cited_at', 'citation_tracks', ['last_cited_at'])

    # citation_history (depends on citation_tracks)
    if not insp.has_table('citation_history'):
        op.create_table(
            'citation_history',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('citation_track_id', sa.Integer(), nullable=False),
            sa.Column('was_cited', sa.Boolean(), nullable=False),
            sa.Column('citation_url', sa.String(length=1000), nullable=True),
            sa.Column('citation_snippet', sa.Text(), nullable=True),
            sa.Column('citation_position', sa.Integer(), nullable=True),
            sa.Column('citation_relevance', sa.Float(), nullable=True),
            sa.Column('search_query', sa.String(length=500), nullable=True),
            sa.Column('platform', sa.String(length=64), nullable=True),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('scanned_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['citation_track_id'], ['citation_tracks.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_citation_history_citation_track_id', 'citation_history', ['citation_track_id'])
        op.create_index('ix_citation_history_scanned_at', 'citation_history', ['scanned_at'])

    # competitor_comparison_records
    if not insp.has_table('competitor_comparison_records'):
        op.create_table(
            'competitor_comparison_records',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('target_domain', sa.String(length=500), nullable=False),
            sa.Column('competitor_domains', sa.Text(), nullable=True),
            sa.Column('comparison_data', sa.Text(), nullable=True),
            sa.Column('seo_gap', sa.Float(), nullable=True),
            sa.Column('geo_gap', sa.Float(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )

    # content_gap_records
    if not insp.has_table('content_gap_records'):
        op.create_table(
            'content_gap_records',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('target_domain', sa.String(length=500), nullable=False),
            sa.Column('competitor_domains', sa.Text(), nullable=True),
            sa.Column('gap_keywords', sa.Text(), nullable=True),
            sa.Column('priority_gaps', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )

    # ============================================================
    # 3. Create website audit tables (website_audit_reports -> audit_pages)
    # ============================================================

    # website_audit_reports
    if not insp.has_table('website_audit_reports'):
        op.create_table(
            'website_audit_reports',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('url', sa.String(length=500), nullable=False),
            sa.Column('domain', sa.String(length=255), nullable=False),
            sa.Column('status', sa.String(length=32), nullable=False),
            sa.Column('total_pages', sa.Integer(), nullable=True),
            sa.Column('analyzed_pages', sa.Integer(), nullable=True),
            sa.Column('seo_score_avg', sa.Float(), nullable=True),
            sa.Column('geo_score_avg', sa.Float(), nullable=True),
            sa.Column('issues_critical', sa.Integer(), nullable=True),
            sa.Column('issues_warning', sa.Integer(), nullable=True),
            sa.Column('issues_suggestion', sa.Integer(), nullable=True),
            sa.Column('report_data', sa.Text(), nullable=True),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('started_at', sa.DateTime(), nullable=True),
            sa.Column('completed_at', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_website_audit_reports_user_id', 'website_audit_reports', ['user_id'])
        op.create_index('ix_website_audit_reports_domain', 'website_audit_reports', ['domain'])

    # audit_pages (depends on website_audit_reports)
    if not insp.has_table('audit_pages'):
        op.create_table(
            'audit_pages',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('report_id', sa.Integer(), nullable=False),
            sa.Column('url', sa.String(length=500), nullable=False),
            sa.Column('status', sa.String(length=32), nullable=False),
            sa.Column('http_status', sa.String(length=16), nullable=True),
            sa.Column('title', sa.String(length=255), nullable=True),
            sa.Column('seo_score', sa.Float(), nullable=True),
            sa.Column('geo_score', sa.Float(), nullable=True),
            sa.Column('word_count', sa.Integer(), nullable=True),
            sa.Column('issues', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['report_id'], ['website_audit_reports.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_audit_pages_report_id', 'audit_pages', ['report_id'])

    # ============================================================
    # 4. Create GSC tables (gsc_snapshots -> gsc_keyword_snapshots)
    # ============================================================

    # gsc_snapshots
    if not insp.has_table('gsc_snapshots'):
        op.create_table(
            'gsc_snapshots',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('property_url', sa.String(length=500), nullable=False),
            sa.Column('date', sa.DateTime(), nullable=False),
            sa.Column('clicks', sa.Integer(), nullable=True),
            sa.Column('impressions', sa.Integer(), nullable=True),
            sa.Column('ctr', sa.Float(), nullable=True),
            sa.Column('avg_position', sa.Float(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('property_url', 'date', name='_gsc_snapshot_uc')
        )
        op.create_index('ix_gsc_snapshots_property_url', 'gsc_snapshots', ['property_url'])
        op.create_index('ix_gsc_snapshots_date', 'gsc_snapshots', ['date'])

    # gsc_keyword_snapshots (depends on gsc_snapshots)
    if not insp.has_table('gsc_keyword_snapshots'):
        op.create_table(
            'gsc_keyword_snapshots',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('snapshot_id', sa.Integer(), nullable=False),
            sa.Column('property_url', sa.String(length=500), nullable=False),
            sa.Column('date', sa.DateTime(), nullable=False),
            sa.Column('keyword', sa.String(length=500), nullable=False),
            sa.Column('clicks', sa.Integer(), nullable=True),
            sa.Column('impressions', sa.Integer(), nullable=True),
            sa.Column('ctr', sa.Float(), nullable=True),
            sa.Column('position', sa.Float(), nullable=True),
            sa.ForeignKeyConstraint(['snapshot_id'], ['gsc_snapshots.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('snapshot_id', 'keyword', name='_gsc_kw_snapshot_uc')
        )
        op.create_index('ix_gsc_keyword_snapshots_snapshot_id', 'gsc_keyword_snapshots', ['snapshot_id'])
        op.create_index('ix_gsc_keyword_snapshots_keyword', 'gsc_keyword_snapshots', ['keyword'])
        op.create_index('ix_gsc_keyword_snapshots_date', 'gsc_keyword_snapshots', ['date'])
        op.create_index('ix_gsc_keyword_snapshots_property_url', 'gsc_keyword_snapshots', ['property_url'])

    # ============================================================
    # 5. Add missing columns to existing tables (data-driven)
    # ============================================================
    
    # Re-inspect to get current state
    insp = sa.inspect(op.get_bind())
    
    # Group columns by table
    tables_to_add = {}
    added = set()  # (table, column) 本次实际新增的列
    for table_name, col in _added_columns():
        if table_name not in tables_to_add:
            tables_to_add[table_name] = []
        tables_to_add[table_name].append(col)
    
    # For each table, compute missing columns and add them in batch
    for table_name, cols in tables_to_add.items():
        if not insp.has_table(table_name):
            continue
        
        existing_cols = {c["name"] for c in insp.get_columns(table_name)}
        cols_to_add = [col for col in cols if col.name not in existing_cols]
        
        if cols_to_add:
            with op.batch_alter_table(table_name) as batch_op:
                for col in cols_to_add:
                    batch_op.add_column(col)
                    added.add((table_name, col.name))
    
    # ============================================================
    # 6. Rename-style data copy (only for columns this run added)
    # ============================================================
    def _copy(table, new, old):
        if (table, new) not in added:
            return
        cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}
        if old in cols:
            op.execute(sa.text(f"UPDATE {table} SET {new} = {old} WHERE {new} IS NULL AND {old} IS NOT NULL"))

    _copy('api_keys', 'encrypted_api_key', 'api_key')
    _copy('optimization_history', 'original_content', 'before_content')
    _copy('optimization_history', 'optimized_content', 'after_content')
    _copy('platform_settings', 'setting_value', 'config_value')
    _copy('backup_records', 'backup_path', 'file_path')
    _copy('workflow_runs', 'results', 'result')
    _copy('workflow_runs', 'error', 'error_message')

    # ============================================================
    # 7. Relax legacy NOT NULL columns not mapped by the models
    # ============================================================

    LEGACY_NOT_NULL_TO_RELAX = {
        'ai_model_configs': ['is_active', 'supports_streaming'],
        'ai_providers': ['is_active', 'is_visible'],
        'api_keys': ['is_verified'],
        'platform_settings': ['is_required'],
        'security_settings': ['is_visible'],
        'seo_quota': ['last_reset_at', 'monthly_reset_at'],
        'ai_provider_models': ['is_active', 'is_deprecated', 'supports_function_calling'],
        'collected_data': ['updated_at'],
        'document_versions': ['created_at', 'is_published'],
    }

    insp = sa.inspect(op.get_bind())
    for table_name, col_names in LEGACY_NOT_NULL_TO_RELAX.items():
        if not insp.has_table(table_name):
            continue
        existing_cols = {c['name']: c for c in insp.get_columns(table_name)}
        notnull_cols = [
            (name, existing_cols[name]['type'])
            for name in col_names
            if name in existing_cols and not existing_cols[name]['nullable']
        ]
        if notnull_cols:
            with op.batch_alter_table(table_name) as batch_op:
                for col_name, col_type in notnull_cols:
                    batch_op.alter_column(col_name, existing_type=col_type, nullable=True)


def downgrade():
    """
    Drop tables and columns created by this revision.

    Note: On a database that had these tables/columns prior to this migration
    (e.g., created via create_all from models), this downgrade will also drop
    those pre-existing objects. This is acceptable for development/testing;
    production databases should use a full backup before downgrading.

    Note: Section 7 (relaxing legacy NOT NULL columns) is NOT reversed in downgrade;
    those columns remain nullable after downgrade.
    """
    insp = sa.inspect(op.get_bind())
    
    # ============================================================
    # 1. Drop the 12 tables (reverse FK dependency order)
    # ============================================================
    
    # Tables depending on others first
    if insp.has_table('gsc_keyword_snapshots'):
        op.drop_table('gsc_keyword_snapshots')
    if insp.has_table('gsc_snapshots'):
        op.drop_table('gsc_snapshots')
    if insp.has_table('audit_pages'):
        op.drop_table('audit_pages')
    if insp.has_table('citation_history'):
        op.drop_table('citation_history')
    if insp.has_table('competitor_comparison_records'):
        op.drop_table('competitor_comparison_records')
    if insp.has_table('content_gap_records'):
        op.drop_table('content_gap_records')
    if insp.has_table('website_audit_reports'):
        op.drop_table('website_audit_reports')
    if insp.has_table('citation_tracks'):
        op.drop_table('citation_tracks')
    if insp.has_table('traffic_alerts'):
        op.drop_table('traffic_alerts')
    if insp.has_table('trending_topics'):
        op.drop_table('trending_topics')
    if insp.has_table('competitor_profiles'):
        op.drop_table('competitor_profiles')
    if insp.has_table('saved_keywords'):
        op.drop_table('saved_keywords')
    
    # ============================================================
    # 2. Drop the 29 columns (batch mode, only if exists)
    # ============================================================
    
    # Re-inspect after table drops
    insp = sa.inspect(op.get_bind())
    
    # Columns to drop grouped by table (reverse of _added_columns() order)
    COLUMNS_TO_DROP = [
        # workflow_runs
        ('workflow_runs', 'results'),
        ('workflow_runs', 'error'),
        # publish_records
        ('publish_records', 'response_data'),
        # document_versions
        ('document_versions', 'is_auto_save'),
        ('document_versions', 'saved_at'),
        ('document_versions', 'summary'),
        # collected_data
        ('collected_data', 'collected_at'),
        # ai_provider_models
        ('ai_provider_models', 'is_builtin'),
        ('ai_provider_models', 'is_default'),
        ('ai_provider_models', 'is_enabled'),
        # seo_quota
        ('seo_quota', 'last_monthly_reset_at'),
        ('seo_quota', 'last_daily_reset_at'),
        # security_settings
        ('security_settings', 'is_sensitive'),
        # platform_settings
        ('platform_settings', 'is_encrypted'),
        ('platform_settings', 'setting_value'),
        # optimization_history
        ('optimization_history', 'optimized_content'),
        ('optimization_history', 'original_content'),
        # backup_records
        ('backup_records', 'backup_path'),
        # api_keys
        ('api_keys', 'is_default'),
        ('api_keys', 'encrypted_secret_key'),
        ('api_keys', 'encrypted_api_key'),
        # ai_usage_records
        ('ai_usage_records', 'error_message'),
        # ai_providers
        ('ai_providers', 'is_builtin'),
        ('ai_providers', 'is_enabled'),
        ('ai_providers', 'secret_key'),
        ('ai_providers', 'api_key'),
        # ai_model_configs
        ('ai_model_configs', 'is_available'),
        ('ai_model_configs', 'is_enabled'),
        ('ai_model_configs', 'secret_key'),
    ]
    
    # Group by table
    drop_by_table = {}
    for table_name, col_name in COLUMNS_TO_DROP:
        if table_name not in drop_by_table:
            drop_by_table[table_name] = []
        drop_by_table[table_name].append(col_name)
    
    # Drop columns per table
    for table_name, col_names in drop_by_table.items():
        if not insp.has_table(table_name):
            continue
        
        existing_cols = {c["name"] for c in insp.get_columns(table_name)}
        cols_to_drop = [c for c in col_names if c in existing_cols]
        
        if cols_to_drop:
            with op.batch_alter_table(table_name) as batch_op:
                for col_name in cols_to_drop:
                    batch_op.drop_column(col_name)
