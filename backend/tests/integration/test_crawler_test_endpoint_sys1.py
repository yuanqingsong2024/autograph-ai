#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""SYS1 回归：爬虫管理路由不得因缺少 datetime 导入而 500

缺陷背景
--------
`routers/crawler_management.py` 里多处使用 `datetime.now()`，
但文件头部缺少 `from datetime import datetime`，
⇒ `POST /data-collection/crawler/test/{platform}` 直接抛
`NameError: name 'datetime' is not defined`，被包装成 500 INTERNAL_ERROR。
前端即便把请求路径修正到正确前缀，用户点「测试」仍拿不到连通结果。

本用例锁三件事：
1. 模块级：`datetime` 名称必须存在于模块命名空间（删掉 import 即打红）
2. 端到端：用 mock 采集器调用测试端点，必须 200 + status=success，
   且 count 真实传达到适配器
3. 契约层：`/api/v1/api/...`（前端旧写法的产物）必然 404，锁死根因
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers import crawler_management


class FakeAdapter:
    """返回固定条目的假爬虫适配器"""

    def __init__(self, items_count=5):
        self._items_count = items_count
        self.calls = []

    async def fetch_trending(self, count):
        self.calls.append(count)
        return [
            {
                "id": i,
                "title": f"热点{i}",
                "content": f"热点{i}",
                "source": "weibo",
                "source_type": "crawler",
                "rank": i + 1,
                "metadata": {"platform": "weibo"},
            }
            for i in range(min(count, self._items_count))
        ]

    async def run_test(self, count):
        """R2：测试端点统一走 run_test（计时+归类+记入统计）"""
        items = await self.fetch_trending(count)
        return {
            "items": items,
            "outcome": "success",
            "is_fallback": False,
            "fallback_reason": None,
            "response_time": 0.001,
        }

    def get_statistics(self):
        return {
            "total_requests": 1,
            "success_rate": 100,
            "average_response_time": 0.5,
        }


class FakeCollector:
    """最小采集器：只暴露测试端点用到的 crawler_adapters"""

    def __init__(self, platforms=("weibo", "zhihu")):
        self.crawler_adapters = {name: FakeAdapter() for name in platforms}
        self.crawler_status = {}


def _build_client(collector) -> TestClient:
    app = FastAPI()
    app.include_router(crawler_management.router, prefix="/api/v1/data-collection")
    # 直接覆写 FastAPI 依赖，绕开真实鉴权与真实采集器
    app.dependency_overrides[crawler_management.get_collector_manager] = (
        lambda: collector
    )
    app.dependency_overrides[crawler_management.get_current_user] = (
        lambda: {"id": 34, "username": "autograph-qa-20261129"}
    )
    return TestClient(app)


def test_module_exposes_datetime_name():
    """模块必须能取到 datetime，否则所有测试端点都会 NameError → 500"""
    assert hasattr(crawler_management, "datetime"), (
        "crawler_management 缺少 datetime 名称"
        "（忘记 from datetime import datetime）"
    )
    assert callable(crawler_management.datetime)
    assert crawler_management.datetime.now() is not None


@pytest.mark.parametrize("platform", ["weibo", "zhihu"])
def test_test_endpoint_returns_success_with_count(platform):
    """测试端点必须返回 200 + success，且 count 真实传达到适配器"""
    collector = FakeCollector()

    with _build_client(collector) as client:
        resp = client.post(
            f"/api/v1/data-collection/crawler/test/{platform}",
            params={"count": 3},
        )

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "success", body
    assert body["data"]["platform"] == platform
    assert body["data"]["items_count"] == 3
    # count 参数必须传达到适配器（不能丢了 query 传参）
    assert collector.crawler_adapters[platform].calls == [3]
    assert isinstance(body["data"]["response_time"], (int, float))
    assert body["data"]["timestamp"]
    assert body["data"]["items_preview"]
    assert "Not Found" not in resp.text


def test_test_endpoint_rejects_unintegrated_platform():
    """未接入平台返回 404 并给出具体原因（不是裸路由 Not Found）"""
    collector = FakeCollector(platforms=("weibo", "zhihu"))

    with _build_client(collector) as client:
        resp = client.post(
            "/api/v1/data-collection/crawler/test/douyin", params={"count": 3}
        )

    assert resp.status_code == 404
    # 必须是业务原因，而不是 FastAPI 的裸路由 "Not Found"
    assert "douyin" in resp.text
    assert resp.json().get("detail") != "Not Found"


def test_double_api_prefix_is_not_found():
    """锁死前端旧写法的后果：/api/v1/api/... 必然 404（确认根因）"""
    collector = FakeCollector()

    with _build_client(collector) as client:
        resp = client.post(
            "/api/v1/api/data-collection/crawler/test/weibo", params={"count": 3}
        )

    assert resp.status_code == 404
    assert resp.json().get("detail") == "Not Found"
