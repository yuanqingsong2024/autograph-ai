"""
热点话题服务韧性测试

测试统一适配器在部分失败时的表现
"""
import pytest
from backend.services.collectors.unified_trending_adapter import (
    UnifiedTrendingAdapter,
    GoogleTrendsAdapter,
    RedditRSSAdapter,
    DataSource
)


def test_adapter_initialization():
    """测试适配器可以正常初始化"""
    adapter = UnifiedTrendingAdapter()
    assert adapter is not None
    assert adapter.google_adapter is not None
    assert adapter.reddit_adapter is not None


def test_google_adapter_exists():
    """测试 Google Trends 适配器存在"""
    adapter = GoogleTrendsAdapter()
    assert adapter is not None


def test_reddit_adapter_exists():
    """测试 Reddit 适配器存在"""
    adapter = RedditRSSAdapter()
    assert adapter is not None
    assert adapter.initialized is True


def test_datasource_enum():
    """测试数据源枚举"""
    assert DataSource.GOOGLE_TRENDS.value == "google_trends"
    assert DataSource.REDDIT.value == "reddit"
    assert DataSource.WEIBO.value == "weibo"
    assert DataSource.MIXED.value == "mixed"


@pytest.mark.asyncio
async def test_unified_adapter_get_all_trending():
    """测试获取所有来源数据"""
    adapter = UnifiedTrendingAdapter()
    # 注意：实际网络请求可能失败，这是预期行为
    results = await adapter.get_all_trending([DataSource.REDDIT], limit=5)

    # 返回值应该是字典
    assert isinstance(results, dict)
    assert "reddit" in results
    # reddit 应该返回列表（即使是空列表或错误）
    assert isinstance(results["reddit"], list)
