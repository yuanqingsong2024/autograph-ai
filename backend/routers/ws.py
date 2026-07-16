#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
WebSocket 路由（占位实现）

# TODO(phase-6): 实现全局 WebSocket 推送路由（实时进度、通知、Redis PubSub 广播）。
# 当前为 M1 阻断修复引入的最小占位，仅暴露空 router 让 main.py 能启动。
# 真正的 WebSocket 逻辑由 services/ws_manager.py + Redis 监听器承担（见 main.py lifespan）。
"""
import logging

from fastapi import APIRouter

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSockets"])