from typing import Any, Optional
from .base_publisher import BasePublisher
import logging

logger = logging.getLogger(__name__)


class PublisherFactory:
    """发布适配器工厂"""

    _publishers: dict[str, type[Any]] = {}

    @classmethod
    def register(cls, platform: str, publisher_class: type[Any]) -> None:
        cls._publishers[platform] = publisher_class

    @classmethod
    def get_publisher(cls, platform: str) -> Optional[BasePublisher]:
        publisher_class = cls._publishers.get(platform)
        if publisher_class:
            return publisher_class()
        logger.warning(f"未找到平台 {platform} 的发布适配器")
        return None

    @classmethod
    def get_supported_platforms(cls) -> list[str]:
        return list(cls._publishers.keys())


# 自动注册已实现的发布器
def _auto_register():
    try:
        from .wechat_publisher import WeChatPublisher

        PublisherFactory.register("wechat", WeChatPublisher)
    except ImportError:
        pass
    try:
        from .weibo_publisher import WeiboPublisher

        PublisherFactory.register("weibo", WeiboPublisher)
    except ImportError:
        pass

    try:
        from .xiaohongshu_playwright import XiaohongshuPlaywrightPublisher
        PublisherFactory.register("xiaohongshu", XiaohongshuPlaywrightPublisher)
    except ImportError:
        pass

    try:
        from .toutiao_playwright import ToutiaoPlaywrightPublisher
        PublisherFactory.register("toutiao", ToutiaoPlaywrightPublisher)
    except ImportError:
        pass

_auto_register()
