"""
品牌档案路由集成测试

使用 ASGITransport 挂载 brand_profiles 路由，override get_current_user，
并用内存 FakeDb 替换服务层 db_manager，验证 HTTP 契约与错误路径。
"""
import sqlite3

import httpx
import pytest
from fastapi import FastAPI

from backend.routers import brand_profiles
from backend.services import brand_profile_service


class FakeDb:
    """与 UnifiedDatabaseManager 同契约的内存 SQLite 实现。"""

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
def client(monkeypatch):
    monkeypatch.setattr(brand_profile_service, "db_manager", FakeDb())

    app = FastAPI()
    app.include_router(brand_profiles.router)

    async def override_current_user():
        return {"id": 42}

    app.dependency_overrides[brand_profiles.get_current_user] = override_current_user
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://testserver")


class TestBrandProfileRoutes:
    @pytest.mark.asyncio
    async def test_create_and_get_profile(self, client):
        async with client:
            resp = await client.post(
                "/api/v1/brand-profiles",
                json={"name": "MyBrand"},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["success"] is True
            profile = body["data"]
            assert profile["name"] == "MyBrand"
            assert profile["content"]["version_no"] == 1

            pid = profile["id"]
            resp = await client.get(f"/api/v1/brand-profiles/{pid}")
            assert resp.status_code == 200
            assert resp.json()["data"]["id"] == pid

    @pytest.mark.asyncio
    async def test_list_profiles(self, client):
        async with client:
            await client.post("/api/v1/brand-profiles", json={"name": "A"})
            await client.post("/api/v1/brand-profiles", json={"name": "B"})
            resp = await client.get("/api/v1/brand-profiles")
            assert resp.status_code == 200
            assert len(resp.json()["data"]) == 2

    @pytest.mark.asyncio
    async def test_publish_version_endpoint(self, client):
        async with client:
            created = (await client.post(
                "/api/v1/brand-profiles", json={"name": "A"}
            )).json()["data"]
            pid = created["id"]
            resp = await client.post(
                f"/api/v1/brand-profiles/{pid}/versions",
                json={
                    "change_note": "补充定位",
                    "one_liner": "AI 内容创作 SaaS",
                    "customer_language": ["流量焦虑"],
                },
            )
            assert resp.status_code == 200
            content = resp.json()["data"]["content"]
            assert content["version_no"] == 2
            assert content["one_liner"] == "AI 内容创作 SaaS"
            assert content["customer_language"] == ["流量焦虑"]

            versions = (await client.get(
                f"/api/v1/brand-profiles/{pid}/versions"
            )).json()["data"]
            assert [v["version_no"] for v in versions] == [2, 1]

    @pytest.mark.asyncio
    async def test_get_foreign_profile_returns_404(self, client):
        async with client:
            resp = await client.get("/api/v1/brand-profiles/999")
            assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_archive_profile(self, client):
        async with client:
            created = (await client.post(
                "/api/v1/brand-profiles", json={"name": "A"}
            )).json()["data"]
            resp = await client.delete(f"/api/v1/brand-profiles/{created['id']}")
            assert resp.status_code == 200
            assert resp.json()["data"]["id"] == created["id"]

    @pytest.mark.asyncio
    async def test_auto_draft_returns_version(self, client):
        async with client:
            created = (await client.post(
                "/api/v1/brand-profiles", json={"name": "A"}
            )).json()["data"]
            resp = await client.post(
                f"/api/v1/brand-profiles/{created['id']}/auto-draft",
                json={"site_url": ""},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["success"] is True
            # 无 site_url 时走降级草稿，version_no 递增到 2
            assert body["data"]["content"]["version_no"] == 2
            assert "auto-draft" in body["data"]["content"]["change_note"]