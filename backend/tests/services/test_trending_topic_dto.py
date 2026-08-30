"""TrendingTopic DTO 字段边界测试。

回归锁定：RSSHub 返回的 url/description/content 超过 DTO 契约上限时，
服务层必须截断到契约长度，否则 /trending/topics 因 Pydantic string_too_long
返回 500（此前真实联调中观察到的生产故障）。
"""

import pytest

from backend.routers.trending import TrendingTopic
from backend.services.trending_service import TrendingService


def _service() -> TrendingService:
    class _Adapter:
        async def fetch_platform_data(self, platform, count=20):
            return []

    return TrendingService(rsshub_adapter=_Adapter())


def test_long_fields_are_truncated_to_dto_limits():
    """Given RSSHub item 含超长 url/description/content，
    When 转换，Then 各字段都不超过 DTO 契约上限且可被 TrendingTopic 校验通过。"""
    service = _service()
    long_url = "https://example.com/" + "x" * 3000
    long_content = "内容" * 5000  # 10000 字符
    item = {
        "title": "测试话题",
        "source_url": long_url,
        "content": long_content,
    }
    topic = service._convert_to_topic(item, "weibo", 1)

    assert len(topic["url"]) <= 2048
    assert len(topic["description"]) <= 4000
    assert len(topic["content"]) <= 8000
    # 截断后必须能通过 DTO 校验（此前超长数据导致 string_too_long → 500）
    validated = TrendingTopic(**topic)
    assert validated.url == topic["url"]
    assert validated.description == topic["description"]


def test_normal_fields_unchanged():
    """Given 正常长度的字段，When 转换，Then 原样保留不截断。"""
    service = _service()
    item = {
        "title": "正常话题",
        "source_url": "https://example.com/post/1",
        "content": "一段正常长度的内容",
    }
    topic = service._convert_to_topic(item, "zhihu", 3)
    assert topic["url"] == "https://example.com/post/1"
    assert topic["description"] == "一段正常长度的内容"
    assert topic["rank"] == 3