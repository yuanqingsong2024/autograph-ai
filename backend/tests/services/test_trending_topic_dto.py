"""
TrendingTopic DTO 字段边界测试

测试统一适配器返回的话题数据格式
"""
import pytest


def test_topic_format():
    """测试话题数据格式正确"""
    from backend.services.collectors.unified_trending_adapter import TrendingTopic, DataSource

    topic = TrendingTopic(
        id="test_1",
        title="测试话题",
        source=DataSource.REDDIT,
        platform="r/seo",
        url="https://reddit.com/r/seo/post/123",
        rank=1,
        score=100,
        heat_index=85
    )

    assert topic.id == "test_1"
    assert topic.title == "测试话题"
    assert topic.source == DataSource.REDDIT
    assert topic.rank == 1
    assert topic.score == 100


def test_topic_to_dict():
    """测试话题转换为字典"""
    from backend.services.collectors.unified_trending_adapter import TrendingTopic, DataSource

    topic = TrendingTopic(
        id="test_1",
        title="测试话题",
        source=DataSource.GOOGLE_TRENDS,
        platform="Google",
        url="https://google.com/search?q=test",
        rank=1,
        score=50,
        heat_index=70
    )

    data = topic.to_dict()

    assert data["id"] == "test_1"
    assert data["title"] == "测试话题"
    assert data["source"] == "google_trends"
    assert data["platform"] == "Google"
    assert data["rank"] == 1
    assert data["score"] == 50
    assert data["heat_index"] == 70


def test_multiple_sources():
    """测试多数据源"""
    from backend.services.collectors.unified_trending_adapter import TrendingTopic, DataSource

    sources = [
        DataSource.GOOGLE_TRENDS,
        DataSource.REDDIT,
        DataSource.WEIBO,
    ]

    for source in sources:
        topic = TrendingTopic(
            id=f"topic_{source.value}",
            title=f"来自 {source.value} 的话题",
            source=source,
            platform="test",
            url="https://example.com",
            rank=1
        )
        assert topic.source == source
        assert topic.to_dict()["source"] == source.value
