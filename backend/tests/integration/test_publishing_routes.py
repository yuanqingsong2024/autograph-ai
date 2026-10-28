#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
发布路由集成测试

优先覆盖低耦合查询类接口与基础错误路径，
通过依赖覆写和 mock 隔离真实数据库与平台配置服务。
"""

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import publishing
import backend.services.sqlite_platform_config_service as platform_config_module


class MockPlatformConfigService:
    """平台配置服务 mock"""

    def get_user_platform_configs(self, user_id):
        return {
            "platforms": {
                "wechat": {
                    "configured": True,
                    "enabled": True,
                    "platform_info": {"name": "微信公众号"},
                },
                "xiaohongshu": {
                    "configured": True,
                    "enabled": False,
                    "platform_info": {"name": "小红书"},
                },
                "zhihu": {
                    "configured": False,
                    "enabled": False,
                    "platform_info": {"name": "知乎"},
                },
            }
        }


@pytest.fixture
async def client():
    """创建发布路由测试应用（已鉴权：override get_current_user 提供合法身份）。

    ⚠️ P2 零鉴权批 1：publishing 路由已加 `Depends(get_current_user)`（@backend 落地，
    正确安全改动）→ 自建 app 不 override 会 401（test_health_check 曾 401 == 200 红）。
    ‖ 照仓库既有范式（test_geo_eeat.py / §141 conftest auth_user_override）提供身份。
    """
    app = FastAPI()
    app.include_router(publishing.router, prefix="/api/publishing")
    # ⭐ 已鉴权：覆盖 get_current_user（合法身份），与路由内 Depends 同一函数对象
    from backend.middleware.auth_middleware import get_current_user
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 7, "username": "publisher", "email": "publisher@example.com",
        "role": "user", "permissions": ["read", "write"],
    }
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, app


class TestPublishingRoutesIntegration:
    """发布路由集成测试"""

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """测试发布服务健康检查"""
        http_client, _ = client

        response = await http_client.get("/api/publishing/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok", "message": "发布服务正常"}

    @pytest.mark.asyncio
    async def test_get_platforms_success(self, client, monkeypatch):
        """测试获取平台列表"""
        http_client, app = client

        async def override_current_user():
            return {"id": 7, "username": "publisher"}

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(
            platform_config_module,
            "SQLitePlatformConfigService",
            MockPlatformConfigService,
        )

        response = await http_client.get("/api/publishing/platforms")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert len(body["data"]) == 2

        platforms = {item["value"]: item for item in body["data"]}
        assert platforms["wechat"]["label"] == "微信公众号"
        assert platforms["wechat"]["enabled"] is True
        assert platforms["xiaohongshu"]["status"] == "已禁用"
        assert "zhihu" not in platforms

    @pytest.mark.asyncio
    async def test_get_publish_list_success(self, client, monkeypatch):
        """测试获取发布记录列表"""
        http_client, app = client

        async def override_current_user():
            return {"id": 9, "username": "publisher"}

        def mock_execute_query(query, params):
            if "COUNT(*) as count FROM publish_records" in query:
                return [{"count": 2}]
            if "FROM publish_records" in query and "LIMIT ? OFFSET ?" in query:
                return [
                    {
                        "id": 1,
                        "content_id": 101,
                        "platform": "wechat",
                        "title": "第一篇文章",
                        "status": "success",
                        "published_at": "2026-06-04 10:00:00",
                        "error_message": None,
                        "created_at": "2026-06-04 09:50:00",
                    },
                    {
                        "id": 2,
                        "content_id": 102,
                        "platform": "xiaohongshu",
                        "title": "第二篇文章",
                        "status": "failed",
                        "published_at": "2026-06-04 11:00:00",
                        "error_message": "平台限流",
                        "created_at": "2026-06-04 10:50:00",
                    },
                ]
            return []

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(publishing.db_manager, "execute_query", mock_execute_query)

        response = await http_client.get("/api/publishing/list", params={"page": 1, "size": 20})

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["total"] == 2
        assert body["data"]["page"] == 1
        assert len(body["data"]["items"]) == 2
        assert body["data"]["items"][0]["title"] == "第一篇文章"
        assert body["data"]["items"][1]["error_message"] == "平台限流"

    @pytest.mark.asyncio
    async def test_delete_publish_record_not_found(self, client, monkeypatch):
        """测试删除不存在的发布记录"""
        http_client, app = client

        async def override_current_user():
            return {"id": 9}

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(publishing.db_manager, "execute_query", lambda query, params: [])

        response = await http_client.delete("/api/publishing/record/999")

        app.dependency_overrides.clear()

        assert response.status_code == 404
        assert response.json()["detail"] == "发布记录不存在"

    @pytest.mark.asyncio
    async def test_get_publish_stats_success(self, client, monkeypatch):
        """测试获取发布统计"""
        http_client, app = client

        async def override_current_user():
            return {"id": 5}

        def mock_execute_query(query, params):
            if "COUNT(*) as total_published" in query:
                return [{"total_published": 10, "successful": 8, "failed": 2}]
            if "GROUP BY platform" in query:
                return [
                    {"platform": "wechat", "published": 6, "success_count": 5},
                    {"platform": "xiaohongshu", "published": 4, "success_count": 3},
                ]
            return []

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(publishing.db_manager, "execute_query", mock_execute_query)

        response = await http_client.get("/api/publishing/stats")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["totalPublished"] == 10
        assert body["data"]["successful"] == 8
        assert body["data"]["failed"] == 2
        assert body["data"]["successRate"] == 80.0
        assert len(body["data"]["platforms"]) == 2
        assert body["data"]["platforms"][0]["name"] == "wechat"

    @pytest.mark.asyncio
    async def test_get_publish_stats_overview_success(self, client, monkeypatch):
        """测试获取发布统计概览"""
        http_client, app = client

        async def override_current_user():
            return {"id": 3}

        def mock_execute_query(query, params):
            if "FROM publish_records" in query:
                return [{"total_published": 12, "successful": 9, "failed": 3}]
            if "FROM generated_content" in query:
                return [{"total_generated": 20, "total_words": 5600, "published_count": 11}]
            if "FROM collected_data" in query:
                return [{"total_collected": 30, "completed": 24, "processing": 2}]
            return []

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(publishing.db_manager, "execute_query", mock_execute_query)

        response = await http_client.get("/api/publishing/stats/overview")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["publishing"]["total"] == 12
        assert body["data"]["publishing"]["successful"] == 9
        assert body["data"]["content_generation"]["total"] == 20
        assert body["data"]["content_generation"]["total_words"] == 5600
        assert body["data"]["data_collection"]["completed"] == 24

    @pytest.mark.asyncio
    async def test_publish_missing_required_params(self, client):
        """测试单平台发布缺少必要参数"""
        http_client, app = client

        async def override_current_user():
            return {"id": 1}

        app.dependency_overrides[publishing.get_current_user] = override_current_user

        response = await http_client.post("/api/publishing/publish", json={"content_id": 1})

        app.dependency_overrides.clear()

        assert response.status_code == 400
        assert response.json()["detail"] == "缺少必要参数"

    @pytest.mark.asyncio
    async def test_publish_content_not_found(self, client, monkeypatch):
        """测试单平台发布时内容不存在"""
        http_client, app = client

        async def override_current_user():
            return {"id": 1}

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(publishing.db_manager, "execute_query", lambda query, params: [])

        response = await http_client.post(
            "/api/publishing/publish",
            json={"content_id": 999, "platform": "wechat"},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 404
        assert response.json()["detail"] == "内容不存在"

    @pytest.mark.asyncio
    @pytest.mark.xfail(
        reason="approval_status 审批工作流未实现（GeneratedContent 模型无此字段，待功能落地后启用）",
        strict=False,
    )
    async def test_publish_blocked_by_approval_status(self, client, monkeypatch):
        """测试未审批内容被阻止发布"""
        http_client, app = client

        async def override_current_user():
            return {"id": 2}

        def mock_execute_query(query, params):
            if "FROM generated_content" in query:
                return [{
                    "title": "待审核文章",
                    "content": "正文内容",
                    "approval_status": "pending",
                }]
            return []

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(publishing.db_manager, "execute_query", mock_execute_query)

        response = await http_client.post(
            "/api/publishing/publish",
            json={"content_id": 10, "platform": "wechat"},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["status"] == "blocked"
        assert body["data"]["error"] == "Pending Review"

    @pytest.mark.asyncio
    async def test_publish_unconfigured_platform_reports_failed(self, client, monkeypatch):
        """测试平台未配置时如实返回 failed（不再记录假成功）"""
        http_client, app = client

        async def override_current_user():
            return {"id": 3}

        def mock_execute_query(query, params):
            lower = (query or "").lower()
            if "from generated_content" in lower:
                return [{
                    "title": "已审批文章",
                    "content": "正文内容",
                    "approval_status": "approved",
                }]
            # P1a 方案 A：预检链（get_user_org_id → get_org_plan → count_*）需返回
            # pro 组织归属，否则 user 3 回落 free → max_publish=0 被拦（非本用例意图）。
            if "from users" in lower and "organization_id" in lower:
                return [{"organization_id": 1}]
            if "from organizations" in lower and "plan" in lower:
                return [{"plan": "pro"}]
            if lower.lstrip().startswith("select count("):
                return [{"c": 0}]
            return []

        class MockContentFilter:
            def check_content(self, text):
                return True, []

        def mock_get_content_filter():
            return MockContentFilter()

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(publishing.db_manager, "execute_query", mock_execute_query)
        monkeypatch.setattr(publishing.db_manager, "execute_update", lambda query, params: 1)
        monkeypatch.setattr("backend.services.content_filter.get_content_filter", mock_get_content_filter)

        response = await http_client.post(
            "/api/publishing/publish",
            json={"content_id": 11, "platform": "wechat"},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["message"].startswith("发布失败")
        assert body["data"]["status"] == "failed"
        assert body["data"]["error"]
        assert body["data"]["content_id"] == 11
        assert body["data"]["platform"] == "wechat"

    @pytest.mark.asyncio
    async def test_batch_publish_missing_required_params(self, client):
        """测试批量发布缺少必要参数"""
        http_client, app = client

        async def override_current_user():
            return {"id": 4}

        app.dependency_overrides[publishing.get_current_user] = override_current_user

        response = await http_client.post("/api/publishing/batch-publish", json={"content_id": 1})

        app.dependency_overrides.clear()

        assert response.status_code == 400
        assert response.json()["detail"] == "缺少必要参数"

    @pytest.mark.asyncio
    @pytest.mark.xfail(
        reason="approval_status 审批工作流未实现（GeneratedContent 模型无此字段，待功能落地后启用）",
        strict=False,
    )
    async def test_batch_publish_blocked_by_approval_status(self, client, monkeypatch):
        """测试批量发布被审批状态阻止"""
        http_client, app = client

        async def override_current_user():
            return {"id": 5}

        def mock_execute_query(query, params):
            if "FROM generated_content" in query:
                return [{
                    "title": "待审批批量文章",
                    "content": "正文内容",
                    "approval_status": "draft",
                }]
            return []

        app.dependency_overrides[publishing.get_current_user] = override_current_user
        monkeypatch.setattr(publishing.db_manager, "execute_query", mock_execute_query)

        response = await http_client.post(
            "/api/publishing/batch-publish",
            json={"content_id": 22, "platforms": ["wechat", "xiaohongshu"]},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 403
        assert response.json()["detail"] == "文章尚未通过审批，无法执行批量发布"
