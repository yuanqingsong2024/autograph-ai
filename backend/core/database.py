#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
FastAPI数据库操作模块

基于原有数据库模块，提供FastAPI应用的数据库操作功能
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Any
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from sqlalchemy.sql import func
import redis
from contextlib import contextmanager

# 数据库配置
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://autograph_user:autograph_pass@localhost:5432/autograph_db')

# SQLAlchemy配置
Base = declarative_base()

# PostgreSQL连接配置
if DATABASE_URL.startswith('postgresql'):
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=3600
    )
else:
    # 兼容SQLite（开发环境）
    engine = create_engine(
        DATABASE_URL, 
        echo=False, 
        connect_args={"check_same_thread": False}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Redis配置
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
REDIS_DB = int(os.getenv('REDIS_DB', 0))
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', None)

# Redis连接
try:
    redis_client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        password=REDIS_PASSWORD,
        decode_responses=True,
        socket_timeout=5,
        socket_connect_timeout=5
    )
    redis_client.ping()
    REDIS_AVAILABLE = True
except (redis.ConnectionError, redis.TimeoutError, Exception):
    redis_client = None
    REDIS_AVAILABLE = False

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

class CollectedData(Base):
    """采集数据模型"""
    __tablename__ = 'collected_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(500), nullable=False)
    content = Column(Text)
    platform = Column(String(50))
    url = Column(String(1000))
    engagement = Column(Integer, default=0)
    keywords = Column(Text)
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
def get_db() -> Session:
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@contextmanager
def get_db_session():
    """获取数据库会话上下文管理器"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_database():
    """初始化数据库"""
    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        print("✅ 数据库初始化成功")
        return True
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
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