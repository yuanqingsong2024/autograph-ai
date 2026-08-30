"""
采样适配器注册表初始化

在应用启动或 worker 启动时调用 register_sampling_adapters()，
把三个真实/受控采样适配器注册到全局 registry，供 worker 领取后分发。
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from backend.services.sampling.registry import registry

logger = logging.getLogger(__name__)

_registered = False


def register_sampling_adapters(
    *,
    model_provider_stub: Optional[dict] = None,
    browser_platform_stub: Optional[dict] = None,
    ai_manager: Any = None,
) -> None:
    """注册采样适配器到全局 registry。

    - model_api：注入真实 ai_manager 时调用供应商；否则使用 stub（CI/测试）
    - manual_import：始终可用
    - browser_automation：使用受控平台 stub（真实浏览器仅生产独立 worker 启用）
    """
    global _registered
    if _registered:
        return

    from backend.services.sampling.adapters.manual_import import ManualImportAdapter
    from backend.services.sampling.adapters.model_api import ModelAPIAdapter
    from backend.services.sampling.adapters.browser_automation import BrowserAutomationAdapter

    registry.register("model_api", ModelAPIAdapter(provider_stub=model_provider_stub, ai_manager=ai_manager))
    registry.register("manual_import", ManualImportAdapter())
    registry.register("browser_automation", BrowserAutomationAdapter(platform_stub=browser_platform_stub))
    _registered = True
    logger.info("采样适配器已注册: model_api / manual_import / browser_automation")


def reset_registration() -> None:
    """重置注册状态（测试用）。"""
    global _registered
    for source_type in list(registry._adapters.keys()):
        registry.unregister(source_type)
    _registered = False