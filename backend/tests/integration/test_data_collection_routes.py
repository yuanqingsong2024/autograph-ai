#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据采集路由集成测试

覆盖依赖可覆写、低耦合的查询与成本估算接口。
"""

from types import SimpleNamespace

import inspect

from fastapi import FastAPI
from fastapi.params import Depends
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


class MockValidationResult:
    """数据校验结果 mock"""

    def __init__(self, fixed_data=None):
        self.fixed_data = fixed_data


class MockValidator:
    """数据校验器 mock"""

    def __init__(self, fixed_items=None, summary=None):
        self._fixed_items = fixed_items or []
        self._summary = summary or {"valid": 0, "invalid": 0, "fixed": 0}

    def validate_batch(self, items, auto_fix=True):
        if self._fixed_items:
            return [MockValidationResult(item) for item in self._fixed_items]
        return [MockValidationResult() for _ in items]

    def get_validation_summary(self, validation_results):
        return self._summary


class MockTempRepo:
    """临时结果仓库 mock"""

    def __init__(self, session_id="session-test-001"):
        self._session_id = session_id

    def generate_session_id(self):
        return self._session_id

    def create(self, temp_data, user_id, session_id):
        return {
            "id": 1,
            "title": temp_data["title"],
            "content": temp_data["content"],
            "source": temp_data["source"],
            "session_id": session_id,
            "user_id": user_id,
            "metadata": temp_data["metadata"],
        }


class MockCollectionResult:
    """采集结果 mock"""

    def __init__(
        self,
        success,
        items=None,
        metadata=None,
        cost=0.0,
        strategy_used="auto",
        errors=None,
        search_keywords=None,
        is_keyword_search=False,
        keyword_search_supported=True,
        fallback_warning=None,
    ):
        self.success = success
        self.items = items or []
        self.metadata = metadata or {}
        self.cost = cost
        self.strategy_used = strategy_used
        self.errors = errors or []
        self.search_keywords = search_keywords or []
        self.is_keyword_search = is_keyword_search
        self.keyword_search_supported = keyword_search_supported
        self.fallback_warning = fallback_warning


@pytest.fixture
async def client():
    """创建带依赖覆写的数据采集测试应用（已鉴权：override get_current_user）

    ⚠️ P2 零鉴权批次③：data_collection 路由已加 `Depends(get_current_user)`
    （@backend 落地，正确安全改动）→ 自建 app 不 override 会 401。
    ‖ 照仓库既有范式（test_geo_eeat.py / §141 conftest auth_user_override）提供身份。
    """
    app = FastAPI()
    app.include_router(data_collection.router, prefix="/api/v1/data-collection")
    # ⭐ 已鉴权：覆盖 get_current_user（合法身份）。
    # ⚠️ 该文件的 import 是 try/except 双路径：conftest 把 backend/ 注入 sys.path 后
    #    命中 `from middleware.auth_middleware import get_current_user`（裸路径，与
    #    backend.middleware.auth_middleware 不是同一函数对象）⇒ 必须 override
    #    data_collection.get_current_user（模块内引用），不能 override backend 版。
    app.dependency_overrides[data_collection.get_current_user] = lambda: {
        "id": 7, "username": "collector", "email": "collector@example.com",
        "role": "user", "permissions": ["read", "write"],
    }
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, app




def test_protected_collection_handlers_keep_user_dependency():
    """结构性护栏：匿名依赖必须继续存在（路由装配由生产 app 负责）。

    用 inspect.signature 直读生产函数的参数级 Depends；删除任一函数的
    `Depends(get_current_user)` 会令本测试红，避免只在依赖覆盖的宇宙里永绿。
    """
    targets = [
        ("get_services_status", "get_current_user"),
        ("collect_data", "get_current_user"),
        ("collect_from_url", "get_current_user"),
        ("get_supported_platforms", "get_current_user"),
        ("get_crawler_status", "get_current_user"),
        ("get_collection_stats", "get_current_user"),
        ("get_cost_stats", "get_current_user"),
        ("estimate_cost", "get_current_user"),
    ]
    for function_name, dependency_name in targets:
        endpoint = getattr(data_collection, function_name, None)
        assert endpoint is not None, f"生产 handler 缺失：{function_name}"
        deps = {
            getattr(getattr(param.default, "dependency", None), "__name__", "")
            for param in inspect.signature(endpoint).parameters.values()
            if isinstance(param.default, Depends)
        }
        assert dependency_name in deps, (
            f"{function_name} 必须保留 Depends({dependency_name})，当前依赖={sorted(deps)}"
        )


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

        response = await http_client.get("/api/v1/data-collection/platforms")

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
            "/api/v1/data-collection/cost-estimate",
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
            "/api/v1/data-collection/cost-estimate",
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

        response = await http_client.get("/api/v1/data-collection/services/status")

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

        response = await http_client.get("/api/v1/data-collection/crawler/status")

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

        response = await http_client.get("/api/v1/data-collection/crawler/status", params={"platform": "zhihu"})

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

        response = await http_client.get("/api/v1/data-collection/cost-stats")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert body["data"] == mock_stats

    @pytest.mark.asyncio
    async def test_collect_data_success(self, client, monkeypatch):
        """测试主采集接口成功路径"""
        http_client, app = client

        async def override_collector_manager():
            collector = MockCollector()

            async def collect(**kwargs):
                return MockCollectionResult(
                    success=True,
                    items=[
                        {
                            "title": "微博热搜1",
                            "content": "内容1",
                            "platform": "weibo",
                            "url": "https://example.com/1",
                            "author": "author1",
                        }
                    ],
                    metadata={
                        "method_used": {
                            "primary": "api",
                            "fallback_used": False,
                            "per_platform": {"weibo": "api"},
                        }
                    },
                    cost=0.12,
                    strategy_used="auto",
                    errors=[],
                    search_keywords=["AI"],
                    is_keyword_search=True,
                    keyword_search_supported=True,
                    fallback_warning=None,
                )

            collector.collect = collect
            return collector

        async def override_validator():
            return MockValidator(
                fixed_items=[
                    {
                        "title": "微博热搜1",
                        "content": "内容1",
                        "platform": "weibo",
                        "url": "https://example.com/1",
                        "author": "author1",
                    }
                ],
                summary={"valid": 1, "invalid": 0, "fixed": 0},
            )

        async def override_current_user():
            return {"id": 88, "username": "tester"}

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager
        app.dependency_overrides[data_collection.get_data_validator] = override_validator
        app.dependency_overrides[data_collection.get_current_user] = override_current_user
        monkeypatch.setattr(data_collection, "get_temp_result_repository", lambda: MockTempRepo())

        response = await http_client.post(
            "/api/v1/data-collection/collect",
            json={
                "platforms": ["weibo"],
                "keywords": ["AI"],
                "max_count": 5,
                "use_ai_optimization": False,
                "strategy": "auto",
                "source_type": "api",
            },
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["session_id"] == "session-test-001"
        assert body["data"]["is_temp"] is True
        assert body["data"]["collected_count"] == 1
        assert body["data"]["cost"] == 0.12
        assert body["data"]["method_used"]["primary"] == "api"
        assert body["data"]["validation"]["valid"] == 1
        assert body["data"]["items"][0]["title"] == "微博热搜1"

    @pytest.mark.asyncio
    async def test_collect_data_invalid_source_type(self, client):
        """测试非法 source_type 返回400"""
        http_client, app = client

        async def override_collector_manager():
            return MockCollector()

        async def override_validator():
            return MockValidator()

        async def override_current_user():
            return {"id": 1}

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager
        app.dependency_overrides[data_collection.get_data_validator] = override_validator
        app.dependency_overrides[data_collection.get_current_user] = override_current_user

        response = await http_client.post(
            "/api/v1/data-collection/collect",
            json={
                "platforms": ["weibo"],
                "keywords": [],
                "max_count": 5,
                "use_ai_optimization": False,
                "strategy": "auto",
                "source_type": "invalid-source",
            },
        )

        app.dependency_overrides.clear()

        assert response.status_code == 400
        detail = response.json()["detail"]
        assert detail["error_code"] == "INVALID_SOURCE_TYPE"
        assert "valid_types" in detail

    @pytest.mark.asyncio
    async def test_collect_from_url_success(self, client):
        """测试 URL 采集成功路径"""
        http_client, app = client

        async def override_collector_manager():
            collector = MockCollector()

            async def collect_from_url(**kwargs):
                return MockCollectionResult(
                    success=True,
                    items=[
                        {"title": "URL文章", "content": "正文", "source": "custom_url"}
                    ],
                    cost=0.03,
                    strategy_used="url",
                )

            collector.collect_from_url = collect_from_url
            return collector

        async def override_validator():
            return MockValidator(
                fixed_items=[
                    {"title": "URL文章", "content": "正文", "source": "custom_url"}
                ]
            )

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager
        app.dependency_overrides[data_collection.get_data_validator] = override_validator

        response = await http_client.post(
            "/api/v1/data-collection/collect-url",
            json={
                "url": "https://example.com/article",
                "use_ai_optimization": False,
            },
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["cost"] == 0.03
        assert body["data"]["strategy_used"] == "url"
        assert body["data"]["items"][0]["title"] == "URL文章"

    @pytest.mark.asyncio
    async def test_collect_from_url_failure(self, client):
        """测试 URL 采集失败路径"""
        http_client, app = client

        async def override_collector_manager():
            collector = MockCollector()

            async def collect_from_url(**kwargs):
                return MockCollectionResult(
                    success=False,
                    items=[],
                    errors=["URL不可访问"],
                )

            collector.collect_from_url = collect_from_url
            return collector

        async def override_validator():
            return MockValidator()

        app.dependency_overrides[data_collection.get_collector_manager] = override_collector_manager
        app.dependency_overrides[data_collection.get_data_validator] = override_validator

        response = await http_client.post(
            "/api/v1/data-collection/collect-url",
            json={
                "url": "https://example.com/bad",
                "use_ai_optimization": True,
            },
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "error"
        assert body["message"] == "URL采集失败"
        assert body["data"]["errors"] == ["URL不可访问"]
