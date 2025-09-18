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
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./autograph.db')

# SQLAlchemy配置
Base = declarative_base()
engine = create_engine(
    DATABASE_URL, 
    echo=False, 
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith('sqlite') else {}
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
class CollectedData(Base):
    """采集数据模型"""
    __tablename__ = 'collected_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)  # 添加用户ID字段
    title = Column(String, nullable=False)
    content = Column(Text)
    platform = Column(String)
    url = Column(String)
    engagement = Column(Integer, default=0)
    keywords = Column(String)
    collected_at = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())

class GeneratedContent(Base):
    """生成内容模型"""
    __tablename__ = 'generated_content'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)  # 添加用户ID字段
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    summary = Column(Text)
    tags = Column(String)
    platform = Column(String)
    content_type = Column(String)
    style = Column(String)
    status = Column(String, default='draft')
    source_data_ids = Column(String)
    word_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # 关系
    publish_records = relationship("PublishRecord", back_populates="content")

class PublishRecord(Base):
    """发布记录模型"""
    __tablename__ = 'publish_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)  # 添加用户ID字段
    content_id = Column(Integer, ForeignKey('generated_content.id'))
    platform = Column(String)
    platform_post_id = Column(String)
    status = Column(String, default='pending')
    publish_time = Column(DateTime)
    response_data = Column(Text)
    error_message = Column(Text)
    created_at = Column(DateTime, default=func.now())
    
    # 关系
    content = relationship("GeneratedContent", back_populates="publish_records")

class UserConfig(Base):
    """用户配置模型"""
    __tablename__ = 'user_config'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)  # 添加用户ID字段
    config_key = Column(String, nullable=False)  # 移除unique约束，因为不同用户可以有相同的配置键
    config_value = Column(Text)
    description = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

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