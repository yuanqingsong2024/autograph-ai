"""爬虫适配器注册与状态管理。"""

from typing import Any, Dict, List, Optional


class CrawlerAdapterRegistry:
    """维护平台到适配器及状态的映射。"""

    def __init__(self) -> None:
        self.adapters: Dict[str, Any] = {}
        self.statuses: Dict[str, Any] = {}

    def register(self, platform: str, adapter: Any, status: Any) -> None:
        self.adapters[platform] = adapter
        self.statuses[platform] = status

    def remove(self, platform: str) -> bool:
        if platform not in self.adapters and platform not in self.statuses:
            return False
        self.adapters.pop(platform, None)
        self.statuses.pop(platform, None)
        return True

    def get(self, platform: str) -> Optional[Any]:
        return self.adapters.get(platform)

    def get_status(self, platform: str) -> Optional[Any]:
        return self.statuses.get(platform)

    def names(self) -> List[str]:
        return list(self.adapters.keys())
