#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据采集路由集成测试

覆盖依赖可覆写、低耦合的查询与成本估算接口。
"""

from types import SimpleNamespace

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import data_collection


class MockCollector:
    """最小采集器 mock"""

    def __init__(
        self,
        available_platforms=None,
        crawler_platforms=None,
        juhe_adapter=None,
        jina_adapter=None,
        dify_adapter=None,
        crawler_status=None,
        cost_stats=None,
    ):
        self._available_platforms = available_platforms or []
        self._crawler_platforms = crawler_platforms or []
        self.juhe_adapter = juhe_adapter
        self.jina_adapter = jina_adapter
        self.dify_adapter = dify_adapter
        self.crawler_adapters = {name: object() for name in self._crawler_platforms}
        self.crawler_status = crawler_status or {}
        self._cost_stats = cost_stats or {"call_stats": {}}

    def get_available_platforms(self):
        return self._available_platforms

    def list_crawler_adapters(self):
        return self._crawler_platforms

    def get_cost_stats(self):
        return self._cost_stats


class MockCrawlerStatus:
    """爬虫状态 mock"""

    def __init__(self, enabled, platform, health="healthy"):
        self.enabled = enabled
        self.platform = platform
        self.health = health

    def to_dict(self):
        return {
            "platform": self.platform,
            "enabled": self.enabled,
            "health": self.health,
        }


@pytest.fixture
async def client():
    """创建带依赖覆写的数据采集测试应用"""
    app = FastAPI()
    app.include_router(data_collection.router, prefix="/api/data-collection")
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, app


class TestDataCollectionRoutesIntegration:
    """数据采集路由集成测试"""

    @pytest.mark.asyncio
    async def test_get_supported_platforms_success(self, client):
        """测试支持平台列表接口"""
        http_client, app = client

        async def override_collector_manager():
            return MockCollector(
                available_platforms=["weibo", "zhihu", "baidu"],
                crawler_platforms=["weibo", "zhihu", "douyin"],
            )

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager

        response = await http_client.get("/api/data-collection/platforms")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        platforms = {item["id"]: item for item in body["data"]}
        assert "weibo" in platforms
        assert platforms["weibo"]["supports_api"] is True
        assert platforms["weibo"]["supports_crawler"] is True
        assert platforms["douyin"]["recommended_method"] == "crawler"

    @pytest.mark.asyncio
    async def test_estimate_cost_for_crawler_method(self, client):
        """测试爬虫采集成本估算"""
        http_client, app = client

        async def override_collector_manager():
            return MockCollector(juhe_adapter=None)

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager

        response = await http_client.post(
            "/api/data-collection/cost-estimate",
            json={
                "platforms": ["weibo", "zhihu"],
                "count": 10,
                "method": "crawler",
                "use_ai_optimization": False,
            },
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["totalCost"] == 0.0
        assert body["data"]["isFree"] is True
        assert body["data"]["breakdown"][0]["service"] == "crawler"

    @pytest.mark.asyncio
    async def test_estimate_cost_for_auto_method_with_api_and_ai(self, client):
        """测试自动模式叠加 AI 优化的成本估算"""
        http_client, app = client

        async def override_collector_manager():
            return MockCollector(juhe_adapter=object())

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager

        response = await http_client.post(
            "/api/data-collection/cost-estimate",
            json={
                "platforms": ["weibo", "baidu"],
                "count": 5,
                "method": "auto",
                "use_ai_optimization": True,
            },
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["totalCost"] == 0.22
        assert body["data"]["isFree"] is False
        services = [item["service"] for item in body["data"]["breakdown"]]
        assert services == ["juhe", "dify"]

    @pytest.mark.asyncio
    async def test_get_services_status_success(self, client):
        """测试获取采集服务状态"""
        http_client, app = client

        async def override_collector_manager():
            return MockCollector(
                available_platforms=["weibo", "zhihu"],
                crawler_platforms=["weibo", "douyin"],
                juhe_adapter=object(),
                jina_adapter=object(),
                dify_adapter=None,
                crawler_status={
                    "weibo": MockCrawlerStatus(True, "weibo"),
                    "douyin": MockCrawlerStatus(False, "douyin", health="degraded"),
                },
                cost_stats={
                    "call_stats": {
                        "juhe": 3,
                        "jina": 2,
                        "dify": 0,
                        "crawler": 5,
                    }
                },
            )

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager

        response = await http_client.get("/api/data-collection/services/status")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"

        services = {item["name"]: item for item in body["data"]}
        assert set(services.keys()) == {"juhe", "jina_reader", "dify", "crawler"}
        assert services["juhe"]["configured"] is True
        assert services["juhe"]["totalCalls"] == 3
        assert services["jina_reader"]["configured"] is True
        assert services["dify"]["configured"] is False
        assert services["crawler"]["enabled"] is True
        assert "douyin" in services["crawler"]["supportedPlatforms"]

    @pytest.mark.asyncio
    async def test_get_crawler_status_all_platforms(self, client):
        """测试获取所有爬虫状态"""
        http_client, app = client

        async def override_collector_manager():
            return MockCollector(
                crawler_platforms=["weibo", "zhihu"],
                crawler_status={
                    "weibo": MockCrawlerStatus(True, "weibo"),
                    "zhihu": MockCrawlerStatus(False, "zhihu", health="degraded"),
                },
            )

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager

        response = await http_client.get("/api/data-collection/crawler/status")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["weibo"]["enabled"] is True
        assert body["data"]["zhihu"]["health"] == "degraded"

    @pytest.mark.asyncio
    async def test_get_crawler_status_single_platform_not_found(self, client):
        """测试获取不存在平台的爬虫状态"""
        http_client, app = client

        async def override_collector_manager():
            return MockCollector(
                crawler_platforms=["weibo"],
                crawler_status={
                    "weibo": MockCrawlerStatus(True, "weibo"),
                },
            )

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager

        response = await http_client.get("/api/data-collection/crawler/status", params={"platform": "zhihu"})

        app.dependency_overrides.clear()

        assert response.status_code == 404
        assert response.json()["detail"] == "平台 zhihu 不存在"

    @pytest.mark.asyncio
    async def test_get_cost_stats_success(self, client):
        """测试获取成本统计"""
        http_client, app = client

        mock_stats = {
            "total_cost": 3.58,
            "call_stats": {
                "juhe": 12,
                "jina": 4,
                "crawler": 20,
            },
        }

        async def override_collector_manager():
            return MockCollector(cost_stats=mock_stats)

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager

        response = await http_client.get("/api/data-collection/cost-stats")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert body["data"] == mock_stats
