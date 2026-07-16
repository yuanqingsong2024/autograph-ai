#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
FastAPI数据库操作模块

基于原有数据库模块，提供FastAPI应用的数据库操作功能
"""

import json
import os
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime
from typing import List, Dict, Optional, Any, AsyncGenerator
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Boolean, BigInteger, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.sql import func
import redis
from contextlib import contextmanager, asynccontextmanager

import logging
logger = logging.getLogger(__name__)

# 加载环境变量（确保脚本或子模块直接导入也能获取 .env 配置）
load_dotenv()

# 数据库类型选择：与 core/database_config.py 保持一致，默认 sqlite，
# 避免本地无 psycopg2/asyncpg 时模块导入即崩。云端部署设 DATABASE_TYPE=postgresql。
DATABASE_TYPE = os.getenv('DATABASE_TYPE', 'sqlite').lower()

# 从统一模型文件导入所有 ORM 模型（消除重复定义）
from backend.models.db_models import (
    Base,
    User, Notification, CollectedData, GeneratedContent,
    PublishRecord, UserConfig, SystemSettings, PlatformSettings,
    SecuritySettings, BackupRecords, DatabaseSettings,
)

if DATABASE_TYPE == 'sqlite':
    # SQLite 模式：本地开发/测试默认路径，零外部依赖
    SQLITE_DATABASE_FILE = os.getenv(
        'SQLITE_DATABASE_FILE',
        str(Path(__file__).resolve().parent.parent.parent / 'database' / 'autograph_ai.db')
    )
    os.makedirs(os.path.dirname(SQLITE_DATABASE_FILE), exist_ok=True)
    DATABASE_URL = f"sqlite:///{SQLITE_DATABASE_FILE}"
    ASYNC_DATABASE_URL = f"sqlite+aiosqlite:///{SQLITE_DATABASE_FILE}"

    engine = create_engine(
        DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False}
    )
    async_engine = create_async_engine(
        ASYNC_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False}
    )
else:
    # PostgreSQL 模式：云端部署，需 psycopg2 / asyncpg
    DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/autograph')
    ASYNC_DATABASE_URL = DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://')

    engine = create_engine(
        DATABASE_URL,
        echo=False,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=3600
    )
    async_engine = create_async_engine(
        ASYNC_DATABASE_URL,
        echo=False,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=3600
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
AsyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=async_engine, class_=AsyncSession)

# Redis配置（已禁用 - 直接从数据库查询）
# 强制禁用 Redis 缓存，避免连接错误
REDIS_ENABLED = False  # 原配置: os.getenv('REDIS_ENABLE', os.getenv('REDIS_ENABLED', 'true')).lower() == 'true'
# 主机与端口
REDIS_HOST = os.getenv('REDIS_HOST', '101.43.140.188')
REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))
# 数据库编号：优先 REDIS_DB_NAME，其次 REDIS_DB，默认 12
REDIS_DB = int(os.getenv('REDIS_DB_NAME', os.getenv('REDIS_DB', '12')))
# 用户与密码
REDIS_USERNAME = os.getenv('REDIS_USER', os.getenv('REDIS_USERNAME', ''))
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')

# Redis连接（根据开关启用，连接失败不阻塞服务）
if REDIS_ENABLED:
    try:
        # username 为空字符串时改为 None，避免 Redis ACL 误用
        username_arg = REDIS_USERNAME if REDIS_USERNAME else None
        redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            username=username_arg,
            password=REDIS_PASSWORD if REDIS_PASSWORD else None,
            decode_responses=True,
            socket_timeout=5,
            socket_connect_timeout=5
        )
        redis_client.ping()
        REDIS_AVAILABLE = True
    except (redis.ConnectionError, redis.TimeoutError, Exception):
        redis_client = None
        REDIS_AVAILABLE = False
else:
    redis_client = None
    REDIS_AVAILABLE = False

# 数据库依赖项
def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """获取异步数据库会话"""
    async_session = AsyncSessionLocal()
    try:
        yield async_session
    finally:
        await async_session.close()


@contextmanager
def get_db_session():
    """获取数据库会话上下文管理器"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_database():
    """初始化PostgreSQL数据库"""
    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        logger.info(f"✅ PostgreSQL数据库初始化成功")
        logger.info(f"📍 数据库连接: {DATABASE_URL}")
        return True
    except Exception as e:
        logger.error(f"❌ PostgreSQL数据库初始化失败: {e}")
        return False


# 缓存操作
def cache_content(key: str, content: Any, expire_seconds: int = 3600) -> bool:
    """缓存内容"""
    if not REDIS_AVAILABLE:
        return False
    try:
        redis_client.setex(key, expire_seconds, json.dumps(content, ensure_ascii=False))
        return True
    except Exception:
        return False

def get_cached_content(key: str) -> Any:
    """获取缓存内容"""
    if not REDIS_AVAILABLE:
        return None
    try:
        content = redis_client.get(key)
        return json.loads(content) if content else None
    except Exception:
        return None

def delete_cache(key: str) -> bool:
    """删除缓存"""
    if not REDIS_AVAILABLE:
        return False
    try:
        redis_client.delete(key)
        return True
    except Exception:
        return False

def clear_all_cache() -> bool:
    """清空所有缓存"""
    if not REDIS_AVAILABLE:
        return False
    try:
        redis_client.flushdb()
        return True
    except Exception:
        return False