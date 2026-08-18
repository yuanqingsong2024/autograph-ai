#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
WebSocket 连接管理器（占位实现）

# TODO(phase-6): 实现真正的 WebSocket 连接管理 + Redis PubSub 广播。
# 当前为 M1 阻断修复引入的最小占位，提供 main.py lifespan 所需的 `manager` 对象。
# main.py 在 try/except 中调用 manager.start_redis_listener()，此处安全降级为 no-op。
"""
import logging

logger = logging.getLogger(__name__)


class _PlaceholderWSManager:
    """占位 WebSocket 管理器：所有方法为 no-op，保证启动不报错。"""

    async def start_redis_listener(self) -> None:
        logger.warning("ws_manager 为占位实现，Redis PubSub 监听未启用")


# main.py 期望的全局单例
manager = _PlaceholderWSManager()