"""采集器注册表回归测试。"""

import pytest

from backend.services.collector_registry import CrawlerAdapterRegistry


def test_registry_tracks_adapters_and_statuses():
    registry = CrawlerAdapterRegistry()
    adapter = object()
    status = object()

    registry.register("weibo", adapter, status)

    assert registry.get("weibo") is adapter
    assert registry.get_status("weibo") is status
    assert registry.names() == ["weibo"]
    assert registry.adapters["weibo"] is adapter
    assert registry.statuses["weibo"] is status


def test_registry_removes_adapter_and_status_together():
    registry = CrawlerAdapterRegistry()
    registry.register("zhihu", object(), object())

    removed = registry.remove("zhihu")

    assert removed is True
    assert registry.get("zhihu") is None
    assert registry.get_status("zhihu") is None
    assert registry.names() == []
    assert registry.remove("missing") is False
