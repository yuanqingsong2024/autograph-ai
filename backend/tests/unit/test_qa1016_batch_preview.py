"""QA-1016 BUG-014 回归（PUB-02）：批量发布预览不再因 PlatformLimit.get 500；只预览，不发布。"""
import asyncio

from backend.services.batch_publish_service import BatchPublishService


def test_preview_zhihu_wechat_returns_previews():
    svc = BatchPublishService()
    res = asyncio.run(svc.preview_adapted_content(
        content={"title": "QA", "content": "<p>QA 预览内容</p>", "summary": None},
        platforms=["zhihu", "wechat"],
        platform_configs={},
    ))
    assert set(res) == {"zhihu", "wechat"}
    for data in res.values():
        assert isinstance(data["warnings"], list)


def test_preview_warns_on_long_title():
    svc = BatchPublishService()
    limit = svc.content_adapter.get_platform_info("zhihu")["title_max"]
    res = asyncio.run(svc.preview_adapted_content(
        content={"title": "长" * (limit + 50), "content": "正文"},
        platforms=["zhihu"], platform_configs={},
    ))
    # adapt 可能已截断标题；未截断时必须给出警告
    title = res["zhihu"]["title"]
    assert len(title) <= limit or res["zhihu"]["warnings"]
