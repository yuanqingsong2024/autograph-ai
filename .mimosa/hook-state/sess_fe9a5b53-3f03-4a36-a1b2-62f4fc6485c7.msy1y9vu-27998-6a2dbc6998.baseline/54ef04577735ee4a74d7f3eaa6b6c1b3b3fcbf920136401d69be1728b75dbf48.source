#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
全局限流器（slowapi）

main.py 将 limiter 挂到 app.state.limiter 并注册 RateLimitExceeded handler。
当前路由未直接使用 @limiter 装饰器，此处仅提供单例供框架装配。

Note: 限流装饰器待 MVP 稳定后按需添加，建议在 /auth、/content-optimization/optimize
等敏感路由上配置。Phase 6 考虑 Redis-backed 分布式限流。
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)