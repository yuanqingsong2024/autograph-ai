#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
FastAPI数据库操作模块

提供数据库会话和依赖注入。
所有数据库会话从 db_manager 统一获取，复用单一连接池。
"""

from contextlib import contextmanager
from typing import AsyncGenerator

import logging
logger = logging.getLogger(__name__)

# =============================================================================
# 统一数据库管理 - 从 database_config 导入
# =============================================================================

# 从统一数据库配置导入（复用单一连接池）
from backend.core.database_config import db_manager

# 暴露 engine 和 SessionLocal 供需要直接引用的模块使用
engine = db_manager.engine
SessionLocal = db_manager.SessionLocal
AsyncSessionLocal = db_manager.AsyncSessionLocal

# =============================================================================
# ORM 模型 - 从统一模型文件导入
# =============================================================================

# 从统一模型文件导入所有 ORM 模型
from backend.models.db_models import (
    Base,
    User, Notification, CollectedData, GeneratedContent,
    PublishRecord, UserConfig, SystemSettings, PlatformSettings,
    SecuritySettings, BackupRecords, DatabaseSettings,
    UsageRecordModel, QuotaModel, APIKeyModel,
    TrendingTopicModel,
)

# =============================================================================
# 依赖注入函数
# =============================================================================

def get_db():
    """获取数据库会话（FastAPI 依赖注入）"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_db() -> AsyncGenerator:
    """获取异步数据库会话"""
    from backend.core.database_config import db_manager as dm
    
    async with dm.AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# =============================================================================
# 兼容性函数
# =============================================================================

@contextmanager
def get_db_session():
    """获取数据库会话上下文管理器"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_database():
    """初始化数据库（创建所有表）"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("✅ 数据库初始化成功")
        logger.info(f"📍 数据库连接: {engine.url}")
        return True
    except Exception as e:
        logger.error(f"❌ 数据库初始化失败: {e}")
        return False
