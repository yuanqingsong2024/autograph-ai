#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sentry 监控配置

为后端 FastAPI 应用配置 Sentry 监控，支持：
- 异常追踪
- 性能监控
- 请求链路追踪
"""

import os
from typing import Optional


def init_sentry() -> Optional[object]:
    """
    初始化 Sentry SDK
    
    如果未配置 SENTRY_DSN，返回 None（不启用 Sentry）
    """
    sentry_dsn = os.getenv("SENTRY_DSN")
    
    if not sentry_dsn:
        return None
    
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlAlchemyIntegration
    from sentry_sdk.integrations.redis import RedisIntegration
    from sentry_sdk.integrations.aiohttp import AioHttpIntegration
    
    environment = os.getenv("ENVIRONMENT", "development")
    
    sentry_sdk.init(
        dsn=sentry_dsn,
        environment=environment,
        release=os.getenv("APP_VERSION", "1.0.0"),
        integrations=[
            FastApiIntegration(
                transaction_style="url",
                middleware_spans=True,
            ),
            SqlAlchemyIntegration(),
            RedisIntegration(),
            AioHttpIntegration(),
        ],
        traces_sample_rate=0.1 if environment == "production" else 1.0,
        profiles_sample_rate=0.1 if environment == "production" else 1.0,
        send_default_pii=False,
        max_breadcrumbs=100,
        before_send=_before_send,
        before_breadcrumb=_before_breadcrumb,
    )
    
    return sentry_sdk


def _before_send(event: dict, hint: dict) -> Optional[dict]:
    """
    发送前钩子 - 用于过滤敏感信息
    """
    if event.get("user"):
        user = event["user"]
        user.pop("email", None)
        user.pop("username", None)
        if "id" in user:
            user["id"] = str(user["id"])[:8] + "..."
    
    if event.get("request"):
        request = event["request"]
        request.pop("cookies", None)
        if request.get("headers"):
            request["headers"].pop("authorization", None)
            request["headers"].pop("cookie", None)
    
    return event


def _before_breadcrumb(crumb: dict, hint: dict) -> Optional[dict]:
    """
    面包屑前钩子 - 过滤敏感日志
    """
    sensitive_keys = {"password", "token", "secret", "api_key", "authorization"}
    
    if crumb.get("data"):
        for key in list(crumb["data"].keys()):
            if any(s in key.lower() for s in sensitive_keys):
                crumb["data"][key] = "***"
    
    return crumb


def capture_exception_with_context(exc: Exception, **context) -> Optional[str]:
    """
    上报异常并附加上下文信息
    
    返回 event_id 用于追踪
    """
    try:
        import sentry_sdk
        with sentry_sdk.push_scope() as scope:
            for key, value in context.items():
                scope.set_extra(key, value)
            event_id = sentry_sdk.capture_exception(exc)
            return event_id
    except Exception:
        return None


def add_user_context(user_id: int, email: str = None, role: str = None) -> None:
    """
    添加用户上下文到当前 scope
    """
    try:
        import sentry_sdk
        sentry_sdk.set_user({
            "id": user_id,
            "email": email,
            "role": role,
        })
    except Exception:
        pass
