"""
品牌档案服务单元测试

使用内存 SQLite FakeDb 替换服务模块的 db_manager，验证真实 SQL 逻辑
（版本递增、变更日志、JSON 字段解析、归属校验）。
"""
import json
import sqlite3

import pytest

from backend.services import brand_profile_service


class FakeDb:
    """与 UnifiedDatabaseManager 同契约的 execute_query/execute_update 实现。"""

    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE brand_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                organization_id INTEGER,
                name TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT, updated_at TEXT
            );
            CREATE TABLE brand_profile_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                version_no INTEGER NOT NULL,
                change_note TEXT NOT NULL DEFAULT '',
                one_liner TEXT NOT NULL DEFAULT '',
                what_it_does TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT '',
                business_model TEXT NOT NULL DEFAULT '',
                target_audience TEXT NOT NULL DEFAULT '',
                personas TEXT NOT NULL DEFAULT '[]',
                pain_points TEXT NOT NULL DEFAULT '[]',
                competitors TEXT NOT NULL DEFAULT '[]',
                differentiators TEXT NOT NULL DEFAULT '[]',
                objections TEXT NOT NULL DEFAULT '[]',
                customer_language TEXT NOT NULL DEFAULT '[]',
                brand_voice TEXT NOT NULL DEFAULT '{}',
                proof_points TEXT NOT NULL DEFAULT '[]',
                goals TEXT NOT NULL DEFAULT '{}',
                created_at TEXT
            );
            """
        )

    def execute_query(self, query, params=None):
        cur = self.conn.execute(query, params or [])
        return [dict(r) for r in cur.fetchall()]

    def execute_update(self, query, params=None):
        cur = self.conn.execute(query, params or [])
        self.conn.commit()
        return cur.rowcount


@pytest.fixture
def fake_db(monkeypatch):
    db = FakeDb()
    monkeypatch.setattr(brand_profile_service, "db_manager", db)
    return db


class TestBrandProfileService:
    def test_create_profile_creates_v1(self, fake_db):
        profile = brand_profile_service.create_profile(user_id=7, name="MyBrand")
        assert profile["name"] == "MyBrand"
        assert profile["status"] == "active"
        assert profile["content"]["version_no"] == 1
        assert profile["content"]["change_note"] == "初始版本"

    def test_list_profiles_includes_current_version(self, fake_db):
        brand_profile_service.create_profile(user_id=7, name="A")
        brand_profile_service.create_profile(user_id=7, name="B")
        profiles = brand_profile_service.list_profiles(user_id=7)
        assert len(profiles) == 2
        assert all(p["current_version"] == 1 for p in profiles)
        assert all(p["id"] for p in profiles)

    def test_publish_version_increments_and_persists_fields(self, fake_db):
        profile = brand_profile_service.create_profile(user_id=7, name="A")
        pid = profile["id"]
        updated = brand_profile_service.publish_version(
            profile_id=pid,
            user_id=7,
            fields={
                "one_liner": "让内容被 AI 引用",
                "target_audience": "独立博主",
                "customer_language": ["又是底层文案的一天", "文档看不懂"],
                "differentiators": ["GEO 双评分"],
            },
            change_note="补充定位与顾客语言",
        )
        assert updated["content"]["version_no"] == 2
        assert updated["content"]["change_note"] == "补充定位与顾客语言"
        assert updated["content"]["one_liner"] == "让内容被 AI 引用"
        assert updated["content"]["customer_language"] == ["又是底层文案的一天", "文档看不懂"]
        assert updated["content"]["differentiators"] == ["GEO 双评分"]

    def test_get_profile_raises_for_foreign_user(self, fake_db):
        profile = brand_profile_service.create_profile(user_id=7, name="A")
        with pytest.raises(KeyError, match="不存在"):
            brand_profile_service.get_profile(profile["id"], user_id=8)

    def test_list_versions_newest_first(self, fake_db):
        profile = brand_profile_service.create_profile(user_id=7, name="A")
        brand_profile_service.publish_version(profile["id"], 7, {"one_liner": "v2"}, "第二版")
        brand_profile_service.publish_version(profile["id"], 7, {"one_liner": "v3"}, "第三版")
        versions = brand_profile_service.list_versions(profile["id"], 7)
        assert [v["version_no"] for v in versions] == [3, 2, 1]

    def test_archive_profile_soft_deletes(self, fake_db):
        profile = brand_profile_service.create_profile(user_id=7, name="A")
        brand_profile_service.archive_profile(profile["id"], 7)
        rows = fake_db.execute_query(
            "SELECT status FROM brand_profiles WHERE id = ?", [profile["id"]]
        )
        assert rows[0]["status"] == "archived"

    def test_archive_profile_raises_for_foreign_user(self, fake_db):
        profile = brand_profile_service.create_profile(user_id=7, name="A")
        with pytest.raises(KeyError, match="不存在"):
            brand_profile_service.archive_profile(profile["id"], 8)

    def test_get_active_context_formats_profile(self, fake_db):
        profile = brand_profile_service.create_profile(user_id=7, name="A")
        brand_profile_service.publish_version(
            profile["id"], 7,
            {
                "one_liner": "AI 内容创作与 SEO SaaS",
                "target_audience": "独立博主",
                "differentiators": ["双评分", "多平台发布"],
                "customer_language": ["又被流量焦虑折磨"],
                "objections": ["定价太贵", "学习成本高"],
            },
            "初稿",
        )
        context = brand_profile_service.get_active_context(7)
        assert "【品牌上下文】" in context
        assert "AI 内容创作与 SEO SaaS" in context
        assert "又被流量焦虑折磨" in context
        assert "双评分" in context

    def test_get_active_context_empty_without_profile(self, fake_db):
        assert brand_profile_service.get_active_context(7) == ""

    def test_get_active_context_only_uses_active_profile(self, fake_db):
        profile = brand_profile_service.create_profile(user_id=7, name="A")
        brand_profile_service.archive_profile(profile["id"], 7)
        assert brand_profile_service.get_active_context(7) == ""


def test_first_version_preserves_workspace_brand_rules(fake_db):
    voice = {"tone": "professional", "forbidden_words": "绝对\n唯一"}
    created = brand_profile_service.create_profile(
        user_id=7, name="示例甲", initial_fields={
            "target_audience": "企业客户", "brand_voice": voice, "version_no": 12,
        },
    )
    saved = brand_profile_service.get_profile(created["id"], 7)["content"]
    assert saved["version_no"] == 1
    assert saved["target_audience"] == "企业客户"
    assert saved["brand_voice"] == voice
    assert saved["personas"] == []
