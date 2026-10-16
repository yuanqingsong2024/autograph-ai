"""
F8: 引用验证迁移测试

测试 add_citation_verification_v1 迁移。
"""
from pathlib import Path as _Path

_MIGRATION_FILE = _Path(__file__).resolve().parents[2] / "alembic" / "versions" / "2026_10_01_add_citation_verification_v1.py"
import pytest
from alembic.config import Config
from alembic import command
from sqlalchemy import create_engine, inspect
import tempfile
import os


class TestCitationVerificationMigration:
    """迁移测试"""

    def test_migration_adds_columns(self):
        """迁移添加所需列"""
        # 读取迁移文件检查列名
        migration_path = str(_MIGRATION_FILE)
        with open(migration_path, 'r') as f:
            content = f.read()

        # 验证包含必需的列
        required_columns = [
            'observation_method',
            'observation_confidence',
            'first_observed_at',
            'verification_status',
            'verification_platform_label',
            'verification_evidence_url',
            'verification_note',
            'verified_at',
            'match_method',  # citation_history
        ]

        for col in required_columns:
            assert col in content, f"迁移缺少列: {col}"

    def test_migration_has_downgrade(self):
        """迁移有 downgrade"""
        migration_path = str(_MIGRATION_FILE)
        with open(migration_path, 'r') as f:
            content = f.read()

        assert "def downgrade():" in content
        assert "drop_column" in content

    def test_revision_chain(self):
        """revision 链正确"""
        migration_path = str(_MIGRATION_FILE)
        with open(migration_path, 'r') as f:
            content = f.read()

        # 验证 revision ID
        assert "revision = 'f8_citation_verification_v1'" in content
        # 验证依赖
        assert "down_revision = 'add_geo_citability_runs_v1'" in content
