#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ORM 模型定义

包含所有 SQLAlchemy ORM 模型定义，从 core.database 分离以提高可维护性。

使用方法:
    from models.db_models import User, GeneratedContent, ...
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey,
    Boolean, BigInteger, UniqueConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

# 基类
Base = declarative_base()


# =============================================================================
# 用户相关模型
# =============================================================================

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
    
    user = relationship("User", back_populates="user_configs")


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
    
    user = relationship("User", back_populates="notifications")


# =============================================================================
# 内容相关模型
# =============================================================================

class CollectedData(Base):
    """采集数据模型"""
    __tablename__ = 'collected_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(500), nullable=False)
    content = Column(Text)
    platform = Column(String(50))
    url = Column(String(1000))
    engagement = Column(Integer, default=0)
    keywords = Column(Text)
    tags = Column(Text)
    status = Column(String(20), default='success')
    collected_at = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())
    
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
    
    user = relationship("User", back_populates="generated_content")
    publish_records = relationship("PublishRecord", back_populates="content")
    versions = relationship("DocumentVersion", back_populates="content", cascade="all, delete-orphan", order_by="desc(DocumentVersion.saved_at)")


class DocumentVersion(Base):
    """文章版本和草稿记录模型"""
    __tablename__ = 'document_versions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    content_id = Column(Integer, ForeignKey('generated_content.id'), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    version_name = Column(String(100))
    content = Column(Text, nullable=False)
    title = Column(String(500))
    summary = Column(Text)
    saved_at = Column(DateTime, default=func.now())
    is_auto_save = Column(Boolean, default=False)
    
    content_ref = relationship("GeneratedContent", back_populates="versions")
    user = relationship("User")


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
    
    user = relationship("User", back_populates="publish_records")
    content = relationship("GeneratedContent", back_populates="publish_records")


# =============================================================================
# 系统设置相关模型
# =============================================================================

class SystemSettings(Base):
    """系统设置表模型"""
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(100), unique=True, nullable=False, index=True)
    setting_value = Column(Text)
    setting_type = Column(String(50), default="string")
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PlatformSettings(Base):
    """平台设置表模型"""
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


class SecuritySettings(Base):
    """安全设置表模型"""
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


class DatabaseSettings(Base):
    """数据库设置表模型"""
    __tablename__ = "database_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(100), unique=True, nullable=False, index=True)
    setting_value = Column(Text)
    setting_type = Column(String(50), default="string")
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class BackupRecords(Base):
    """备份记录表模型"""
    __tablename__ = "backup_records"
    
    id = Column(Integer, primary_key=True, index=True)
    backup_type = Column(String(50), nullable=False)
    backup_path = Column(Text)
    file_size = Column(BigInteger)
    status = Column(String(20), default="pending")
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)


# =============================================================================
# 工作流相关模型
# =============================================================================

class Workflow(Base):
    """工作流定义模型"""
    __tablename__ = 'workflows'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    dag_config = Column(Text)  # JSON: {nodes: [...], edges: [...]}
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # 关系
    user = relationship("User")
    runs = relationship("WorkflowRun", back_populates="workflow", cascade="all, delete-orphan")


class WorkflowRun(Base):
    """工作流执行记录模型"""
    __tablename__ = 'workflow_runs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    workflow_id = Column(Integer, ForeignKey('workflows.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    status = Column(String(20), default='pending')  # pending/running/success/failed/cancelled
    current_node = Column(String(100))
    results = Column(Text)   # JSON: 各节点执行结果
    error = Column(Text)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=func.now())

    # 关系
    workflow = relationship("Workflow", back_populates="runs")
    user = relationship("User")


# =============================================================================
# 导出
# =============================================================================

__all__ = [
    "Base",
    "User",
    "UserConfig",
    "Notification",
    "CollectedData",
    "GeneratedContent",
    "PublishRecord",
    "SystemSettings",
    "PlatformSettings",
    "SecuritySettings",
    "DatabaseSettings",
    "BackupRecords",
    "DocumentVersion",
    "Workflow",
    "WorkflowRun",
]
