#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
FastAPI数据库操作模块

基于原有数据库模块，提供FastAPI应用的数据库操作功能
"""

import json
import os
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

# 加载环境变量（确保脚本或子模块直接导入也能获取 .env 配置）
load_dotenv()

# PostgreSQL 数据库配置
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/autograph')
ASYNC_DATABASE_URL = DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://')

# SQLAlchemy配置
Base = declarative_base()

# 创建PostgreSQL引擎
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600
)

# 创建异步PostgreSQL引擎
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

# Redis配置（支持用户指定的变量名与默认值）
# 启用开关：优先 REDIS_ENABLE，其次 REDIS_ENABLED，默认启用
REDIS_ENABLED = os.getenv('REDIS_ENABLE', os.getenv('REDIS_ENABLED', 'true')).lower() == 'true'
# 主机与端口
REDIS_HOST = os.getenv('REDIS_HOST', '101.43.140.188')
REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))
# 数据库编号：优先 REDIS_DB_NAME，其次 REDIS_DB，默认 12
REDIS_DB = int(os.getenv('REDIS_DB_NAME', os.getenv('REDIS_DB', '12')))
# 用户与密码
REDIS_USERNAME = os.getenv('REDIS_USER', os.getenv('REDIS_USERNAME', ''))
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', 'QingYuan2025.')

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

# 数据模型定义
class User(Base):
    """用户模型"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    avatar_url = Column(String(255), nullable=True)
    is_active = Column(String(10), default='true')
    is_admin = Column(String(10), default='false')
    github_id = Column(String(50), nullable=True)
    google_id = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_login = Column(DateTime, nullable=True)
    
    # 关系
    collected_data = relationship("CollectedData", back_populates="user")
    generated_content = relationship("GeneratedContent", back_populates="user")
    publish_records = relationship("PublishRecord", back_populates="user")
    user_configs = relationship("UserConfig", back_populates="user")
    notifications = relationship("Notification", back_populates="user")

class Notification(Base):
    """通知消息模型"""
    __tablename__ = 'notifications'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    type = Column(String(50), default='info')  # info, success, warning, error
    is_read = Column(String(10), default='false')
    created_at = Column(DateTime, default=func.now())
    
    # 关系
    user = relationship("User", back_populates="notifications")

class CollectedData(Base):
    """采集数据模型"""
    __tablename__ = 'collected_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)  # 添加编码字段
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(500), nullable=False)
    content = Column(Text)
    platform = Column(String(50))
    url = Column(String(1000))
    engagement = Column(Integer, default=0)
    keywords = Column(Text)
    status = Column(String(20), default='success')  # 添加状态字段
    collected_at = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())
    
    # 关系
    user = relationship("User", back_populates="collected_data")

class GeneratedContent(Base):
    """生成内容模型"""
    __tablename__ = 'generated_content'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    summary = Column(Text)
    tags = Column(Text)
    platform = Column(String(50))
    content_type = Column(String(50))
    style = Column(String(50))
    status = Column(String(20), default='draft')
    source_data_ids = Column(Text)
    word_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # 关系
    user = relationship("User", back_populates="generated_content")
    publish_records = relationship("PublishRecord", back_populates="content")

class PublishRecord(Base):
    """发布记录模型"""
    __tablename__ = 'publish_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    content_id = Column(Integer, ForeignKey('generated_content.id'))
    platform = Column(String(50))
    platform_post_id = Column(String(100))
    status = Column(String(20), default='pending')
    publish_time = Column(DateTime)
    response_data = Column(Text)
    error_message = Column(Text)
    created_at = Column(DateTime, default=func.now())
    
    # 关系
    user = relationship("User", back_populates="publish_records")
    content = relationship("GeneratedContent", back_populates="publish_records")

class UserConfig(Base):
    """用户配置模型"""
    __tablename__ = 'user_config'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    config_key = Column(String(100), nullable=False)
    config_value = Column(Text)
    description = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # 关系
    user = relationship("User", back_populates="user_configs")

# 数据库依赖
def get_db():
    """获取数据库会话"""
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.orm import sessionmaker
    
    # 获取异步数据库URL
    async_database_url = os.getenv('DATABASE_URL', 'postgresql://postgres:enNf57zrsrik@101.43.140.188:5432/autograph').replace('postgresql://', 'postgresql+asyncpg://')
    
    # 创建异步引擎
    async_engine = create_async_engine(
        async_database_url,
        echo=False,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=3600
    )
    
    # 创建异步会话
    AsyncSessionLocal = sessionmaker(
        class_=AsyncSession,
        autocommit=False,
        autoflush=False,
        bind=async_engine
    )
    
    async def get_async_db():
        async with AsyncSessionLocal() as db:
            try:
                yield db
            finally:
                await db.close()
    
    return get_async_db()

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
        print(f"✅ PostgreSQL数据库初始化成功")
        print(f"📍 数据库连接: {DATABASE_URL}")
        return True
    except Exception as e:
        print(f"❌ PostgreSQL数据库初始化失败: {e}")
        return False

# 系统设置表模型
class SystemSettings(Base):
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(100), unique=True, nullable=False, index=True)
    setting_value = Column(Text)
    setting_type = Column(String(50), default="string")
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# 平台设置表模型
class PlatformSettings(Base):
    __tablename__ = "platform_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    platform_name = Column(String(50), nullable=False)
    setting_key = Column(String(100), nullable=False)
    setting_value = Column(Text)
    is_encrypted = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (UniqueConstraint('platform_name', 'setting_key', name='_platform_setting_uc'),)

# 安全设置表模型
class SecuritySettings(Base):
    __tablename__ = "security_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(100), unique=True, nullable=False, index=True)
    setting_value = Column(Text)
    setting_type = Column(String(50), default="string")
    is_sensitive = Column(Boolean, default=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# 备份记录表模型
class BackupRecords(Base):
    __tablename__ = "backup_records"
    
    id = Column(Integer, primary_key=True, index=True)
    backup_type = Column(String(50), nullable=False)
    backup_path = Column(Text)
    file_size = Column(BigInteger)
    status = Column(String(20), default="pending")
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)

# 数据库设置表模型
class DatabaseSettings(Base):
    __tablename__ = "database_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(100), unique=True, nullable=False, index=True)
    setting_value = Column(Text)
    setting_type = Column(String(50), default="string")
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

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