#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
全局限流器（slowapi）

main.py 将 limiter 挂到 app.state.limiter 并注册 RateLimitExceeded handler。
当前路由未直接使用 @limiter 装饰器，此处仅提供单例供框架装配。
# TODO: 按需在敏感路由（/auth、/content-optimization/optimize）上加 @limiter.limit。
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)