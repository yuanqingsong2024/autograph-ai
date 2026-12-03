#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""R1 回归：爬虫测试端点必须把降级标记透出到响应顶层

缺陷背景
--------
`POST /crawler/test/{platform}` 此前无论采集源是否被反爬拦截，
都返回 `status:"success"`、`success:True`，且不把 `is_fallback`
提到响应顶层。前端只能靠 `items_preview[].metadata.is_fallback`
自行推断，占位性质不显著。

R1 判定结论：选 A（微博 hot_band、知乎 api.zhihu.com 实测可用），
占位数据降为最后兜底。本用例锁死端点对降级标记的透出契约：
1. 全部条目为占位时，响应顶层 is_fallback=True，且带 fallback_reason
2. 真实条目时，顶层 is_fallback=False
3. 顶层标记存在，供前端直接消费（不再只靠 preview 推断）
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers import crawler_management
from backend.services.crawlers.base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
)


def _make_adapter(items):
    """测试桩必须复用真实 BaseCrawlerAdapter 的归类/统计逻辑。

    端点在 R2 之后统一走 adapter.run_test()（计时 + 归类 + 记统计），
    若桩只实现 fetch_trending 就会因缺少 run_test 而落入失败分支，
    用例就测不到「降级标记透出」本身。故继承真实基类，只覆盖数据来源。
    """

    class FakeAdapter(BaseCrawlerAdapter):
        def __init__(self):
            super().__init__(CrawlerConfig())
            self._items = items

        async def fetch_trending(self, count):
            return self._items[:count]

        def get_platform_name(self):
            return "weibo"

    return FakeAdapter()


def _build_client(platform, items):
    app = FastAPI()
    app.include_router(crawler_management.router, prefix="/api/v1/data-collection")

    class FakeCollector:
        crawler_adapters = {platform: _make_adapter(items)}
        crawler_status = {}

    app.dependency_overrides[crawler_management.get_collector_manager] = (
        lambda: FakeCollector()
    )
    app.dependency_overrides[crawler_management.get_current_user] = (
        lambda: {"id": 1, "username": "qa"}
    )
    return TestClient(app)


def _fallback_items(n=3):
    return [
        {
            "id": i,
            "title": "#今日热点新闻#",
            "metadata": {
                "platform": "weibo",
                "is_fallback": True,
                "fallback_reason": "所有数据源（移动端API、PC端页面）均不可用",
            },
        }
        for i in range(n)
    ]


def _real_items(n=3):
    return [
        {
            "id": i,
            "title": f"真实热搜{i}",
            "metadata": {"platform": "weibo", "source": "hot_band"},
        }
        for i in range(n)
    ]


def _post(client, platform="weibo"):
    return client.post(
        f"/api/v1/data-collection/crawler/test/{platform}",
        params={"count": 3},
    )


def test_all_fallback_items_surface_top_level_flag():
    """全部为占位条目 ⇒ 顶层 is_fallback=True + fallback_reason"""
    with _build_client("weibo", _fallback_items()) as client:
        resp = _post(client)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["is_fallback"] is True
    assert data["fallback_reason"]
    assert "占位" in resp.json()["message"]


def test_real_items_top_level_flag_false():
    """真实条目 ⇒ 顶层 is_fallback=False，message 不提占位"""
    with _build_client("weibo", _real_items()) as client:
        resp = _post(client)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["is_fallback"] is False
    assert data["fallback_reason"] is None
    assert "占位" not in resp.json()["message"]
    assert data["success"] is True


def test_top_level_flag_present_for_frontend_direct_consumption():
    """顶层标记字段必须始终存在，供前端直接消费"""
    with _build_client("weibo", _real_items()) as client:
        resp = _post(client)
    data = resp.json()["data"]
    assert "is_fallback" in data
    assert "fallback_reason" in data


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
