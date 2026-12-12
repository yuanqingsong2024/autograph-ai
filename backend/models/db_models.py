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
    Boolean, BigInteger, Float, UniqueConstraint, Index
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
    organization_id = Column(Integer, nullable=True)  # 所属组织（迁移 add_organizations）
    bio = Column(Text, nullable=True)  # QA R5 BUG-030: 个人简介（auth/user_profile 原始 SQL）
    preferences = Column(Text, nullable=True)  # QA R5 BUG-030: JSON 偏好设置
    
    # 关系
    collected_data = relationship("CollectedData", back_populates="user")
    generated_contents = relationship("GeneratedContentRecord", back_populates="user")  # BUG-040: 统一到复数表
    publish_records = relationship("PublishRecord", back_populates="user")
    user_configs = relationship("UserConfig", back_populates="user")
    notifications = relationship("Notification", back_populates="user")
    chat_sessions = relationship("ChatSession", back_populates="user")


class PasswordResetToken(Base):
    """密码重置一次性令牌（OBS-1）

    安全设计：
    - ⛔ **只存哈希**（`token_hash` = sha256(明文 token)），明文 token 仅出现在重置邮件链接里，
      库中被拖也无法直接用于重置。
    - **一次性**：`used_at` 非空即已消费，重置端点必须拒绝已用 token。
    - **有效期**：`expires_at`，过期 token 一律拒绝。
    - 每次申请插入新行（保留审计轨迹），重置成功后把该用户其余未用 token 一并作废，
      防止旧链接在改密后仍可用。
    """

    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)  # sha256 hex
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)  # 非空=已消费
    created_at = Column(DateTime, default=func.now())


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
    is_read = Column(String(10), default='0')  # 文本 '0'/'1'（历史数据可能为 'false'/'true'）
    # QA R5 BUG-028: /notification/create 写入的列
    priority = Column(String(20), default='normal', nullable=True)
    extra_data = Column(Text, nullable=True)  # JSON
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=True)
    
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
    organization_id = Column(Integer, nullable=True)  # P1a 决策18：组织级 ownership（存量回填见迁移）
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


class GeneratedContentRecord(Base):
    """统一内容表 generated_contents（BUG-040：合并原 generated_content）。

    内容管理 / AI 生成 / 发布 / 统计 / 推荐 / 版本均读写此表。
    is_deleted 用整数 0/1；legacy_content_id 记录合并前单数表 id（幂等键，观察期保留）。
    """
    __tablename__ = 'generated_contents'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)  # BUG-040: 补 FK 供 ORM 关系
    title = Column(String(500), nullable=True)
    content = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    content_type = Column(String(50), nullable=True)
    platform = Column(String(50), nullable=True)
    target_platform = Column(String(50), nullable=True)
    style = Column(String(50), nullable=True)
    tags = Column(Text, nullable=True)
    keywords = Column(Text, nullable=True)
    extracted_keywords = Column(Text, nullable=True)
    source_data_ids = Column(Text, nullable=True)
    generation_params = Column(Text, nullable=True)
    word_count = Column(Integer, default=0)
    char_count = Column(Integer, default=0)
    sentence_count = Column(Integer, default=0)
    paragraph_count = Column(Integer, default=0)
    quality_score = Column(Float, nullable=True)
    quality_details = Column(Text, nullable=True)
    seo_score = Column(Float, nullable=True)
    seo_details = Column(Text, nullable=True)
    status = Column(String(20), default='draft', index=True)
    is_deleted = Column(Integer, default=0, nullable=True)
    legacy_content_id = Column(Integer, nullable=True, unique=True, index=True)  # BUG-040 合并来源
    organization_id = Column(Integer, nullable=True, index=True)  # P1a 决策18：组织级 ownership（BUG-040 落统一表；存量回填见 unify 迁移）
    created_at = Column(DateTime, default=func.now(), index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="generated_contents")
    publish_records = relationship("PublishRecord", back_populates="content")


# BUG-040：兼容别名（旧代码仍可能 import GeneratedContent）
GeneratedContent = GeneratedContentRecord


class DocumentVersion(Base):
    """文章版本和草稿记录模型"""
    __tablename__ = 'document_versions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    # QA R5 BUG-033: 版本属于 generated_contents（ai_generation 的内容表），而非 generated_content
    content_id = Column(Integer, ForeignKey('generated_contents.id'), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    version_name = Column(String(100))
    content = Column(Text, nullable=False)
    title = Column(String(500))
    summary = Column(Text)
    saved_at = Column(DateTime, default=func.now())
    is_auto_save = Column(Boolean, default=False)
    
    content_ref = relationship("GeneratedContentRecord")
    user = relationship("User")


class PublishRecord(Base):
    """发布记录模型"""
    __tablename__ = 'publish_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    organization_id = Column(Integer, nullable=True)  # P1a 决策14：按组织计数（存量回填见迁移）
    content_id = Column(Integer, ForeignKey('generated_contents.id'))  # BUG-040
    batch_id = Column(Integer, nullable=True)  # P1a PM 拍板：批次标识（INTEGER，batch 入口 NULL content_id 时按批次去重计数）
    platform = Column(String(50))
    platform_post_id = Column(String(100))
    # P1-9-BE：真实内容 URL（如微博 https://weibo.com/{uid}/{bid}）。
    # 仅存可信的内容详情页；头条/小红书的创作中心管理页 URL 不得写入本列（判定见路由层白名单）。
    publish_url = Column(String(500), nullable=True)
    status = Column(String(20), default='pending')
    publish_time = Column(DateTime)
    # 语义：publisher 原始响应的可选 JSON 快照（诊断用），**不是** URL 载体。
    # P1-9-BE 修正：历史 bug 曾把 publish_url 错位写入本列，现已分离。
    response_data = Column(Text)
    error_message = Column(Text)
    created_at = Column(DateTime, default=func.now())
    
    user = relationship("User", back_populates="publish_records")
    content = relationship("GeneratedContentRecord", back_populates="publish_records")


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
# 关键词研究与竞争分析模型
# =============================================================================

class SavedKeyword(Base):
    """用户保存的关键词。"""
    __tablename__ = "saved_keywords"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    organization_id = Column(Integer, nullable=True, index=True)  # P1b §3.2：组织级 ownership（决策 18）
    project_id = Column(Integer, nullable=True, index=True)
    keyword = Column(String(255), nullable=False, index=True)
    search_volume = Column(Integer, nullable=True)
    difficulty = Column(Float, nullable=True)
    cpc = Column(Float, nullable=True)
    competition = Column(Float, nullable=True)
    intent = Column(String(50), nullable=True, index=True)
    tags = Column(Text, nullable=True)
    location_code = Column(String(32), nullable=True)
    location_name = Column(String(128), nullable=True)
    language_code = Column(String(16), nullable=True)
    created_at = Column(DateTime, default=datetime.now, index=True)

    def to_dict(self):
        """返回与关键词仓库兼容的字典表示。"""
        import json

        return {
            "id": self.id,
            "user_id": self.user_id,
            "project_id": self.project_id,
            "keyword": self.keyword,
            "search_volume": self.search_volume,
            "difficulty": self.difficulty,
            "cpc": self.cpc,
            "competition": self.competition,
            "intent": self.intent,
            "tags": json.loads(self.tags) if self.tags else [],
            "location_code": self.location_code,
            "location_name": self.location_name,
            "language_code": self.language_code,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CitationTrack(Base):
    """AI 引用追踪任务。"""
    __tablename__ = "citation_tracks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    content_title = Column(String(500), nullable=False)
    content_url = Column(String(1000), nullable=True)
    content_hash = Column(String(128), nullable=True, index=True)
    tracking_keywords = Column(Text, nullable=True)
    platform = Column(String(64), nullable=False, index=True)
    platform_name = Column(String(128), nullable=True)
    citation_status = Column(String(32), nullable=False, default="pending", index=True)
    citation_url = Column(String(1000), nullable=True)
    citation_snippet = Column(Text, nullable=True)
    citation_position = Column(Integer, nullable=True)
    citation_relevance = Column(Float, nullable=True)
    citation_count = Column(Integer, nullable=False, default=0)
    first_cited_at = Column(DateTime, nullable=True)
    last_cited_at = Column(DateTime, nullable=True, index=True)
    last_scan_at = Column(DateTime, nullable=True)
    scan_error = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    created_at = Column(DateTime, default=datetime.now, index=True)
    # F8: 人工验证字段
    verification_status = Column(String(32), nullable=False, default="unverified", index=True)  # unverified/user_verified/rejected
    verification_platform = Column(String(64), nullable=True)
    verification_evidence_url = Column(String(1000), nullable=True)
    verification_evidence_note = Column(Text, nullable=True)
    verified_at = Column(DateTime, nullable=True)


class CitationHistory(Base):
    """AI 引用扫描历史。"""
    __tablename__ = "citation_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    citation_track_id = Column(Integer, ForeignKey("citation_tracks.id"), nullable=False, index=True)
    was_cited = Column(Boolean, nullable=False, default=False)
    citation_url = Column(String(1000), nullable=True)
    citation_snippet = Column(Text, nullable=True)
    citation_position = Column(Integer, nullable=True)
    citation_relevance = Column(Float, nullable=True)
    search_query = Column(String(500), nullable=True)
    platform = Column(String(64), nullable=True)
    error_message = Column(Text, nullable=True)
    scanned_at = Column(DateTime, default=datetime.now, index=True)


class Brand(Base):
    """品牌档案模型。"""
    __tablename__ = "brands"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    domain = Column(String(500), nullable=True)
    logo_url = Column(String(1000), nullable=True)
    description = Column(Text, nullable=True)  # 品牌简介（用于 GEO 引用识别）
    social_links = Column(Text, nullable=True)  # JSON: {weibo, wechat, twitter, ...}
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        import json
        social = {}
        if self.social_links:
            try:
                social = json.loads(self.social_links)
            except (json.JSONDecodeError, TypeError):
                pass
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "domain": self.domain,
            "logo_url": self.logo_url,
            "description": self.description,
            "social_links": social,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class CompetitorProfile(Base):
    """竞争对手档案模型。"""
    __tablename__ = "competitor_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    domain = Column(String(500), nullable=False, index=True)
    # BE-R2b / B-S4·N9：用户自定义名称。此前无此列 ⇒ 添加竞品时传的 name 被丢弃，
    # 列表只能回落显示域名（走查「自定义名称被丢弃」的根因）。
    name = Column(String(255), nullable=True)
    seo_score = Column(Float, default=0)
    geo_score = Column(Float, default=0)
    backlink_count = Column(Integer, default=0)
    domain_authority = Column(Float, default=0)
    notes = Column(Text, nullable=True)
    first_analyzed_at = Column(DateTime, nullable=True)
    last_analyzed_at = Column(DateTime, nullable=True, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "domain": self.domain,
            "name": self.name,
            "seo_score": self.seo_score,
            "geo_score": self.geo_score,
            "backlink_count": self.backlink_count,
            "domain_authority": self.domain_authority,
            "notes": self.notes,
            "first_analyzed_at": self.first_analyzed_at.isoformat() if self.first_analyzed_at else None,
            "last_analyzed_at": self.last_analyzed_at.isoformat() if self.last_analyzed_at else None,
        }


class ComparisonRecord(Base):
    """竞争对手比较历史。"""
    __tablename__ = "competitor_comparison_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_domain = Column(String(500), nullable=False)
    competitor_domains = Column(Text)
    comparison_data = Column(Text)
    seo_gap = Column(Float, default=0)
    geo_gap = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.now)


class ContentGapRecord(Base):
    """竞争对手内容差距历史。"""
    __tablename__ = "content_gap_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_domain = Column(String(500), nullable=False)
    competitor_domains = Column(Text)
    gap_keywords = Column(Text)
    priority_gaps = Column(Text)
    created_at = Column(DateTime, default=datetime.now)


class AIProvider(Base):
    """AI 供应商模型。"""
    __tablename__ = "ai_providers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    provider_key = Column(String(50), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=False)
    api_key = Column(Text, nullable=False, default="")
    secret_key = Column(Text, nullable=True)
    base_url = Column(String(500), nullable=True)
    icon_url = Column(String(500), nullable=True)
    website = Column(String(500), nullable=True)
    docs_url = Column(String(500), nullable=True)
    is_enabled = Column(Boolean, nullable=False, default=True)
    is_builtin = Column(Boolean, nullable=False, default=True)
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    models = relationship(
        "AIProviderModel",
        back_populates="provider",
        cascade="all, delete-orphan",
        order_by="AIProviderModel.sort_order",
    )


class AIProviderModel(Base):
    """AI 供应商下的模型元数据。"""
    __tablename__ = "ai_provider_models"

    id = Column(Integer, primary_key=True, autoincrement=True)
    provider_id = Column(
        Integer,
        ForeignKey("ai_providers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_id = Column(String(100), nullable=False)
    display_name = Column(String(200), nullable=False)
    group_name = Column(String(50), nullable=True)
    capabilities = Column(Text, default='["chat"]')
    context_length = Column(Integer, default=4096)
    max_output = Column(Integer, default=2048)
    input_price = Column(Float, default=0.0)
    output_price = Column(Float, default=0.0)
    default_temperature = Column(Float, default=0.7)
    is_enabled = Column(Boolean, nullable=False, default=True)
    is_default = Column(Boolean, nullable=False, default=False)
    is_builtin = Column(Boolean, nullable=False, default=True)
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    provider = relationship("AIProvider", back_populates="models")


class AIModelConfig(Base):
    """兼容旧配置中心的 AI 模型配置。"""
    __tablename__ = "ai_model_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(100), unique=True, nullable=False, index=True)
    display_name = Column(String(200), nullable=False)
    provider = Column(String(50), nullable=False, index=True)
    api_key = Column(Text, nullable=False)
    secret_key = Column(Text, nullable=True)
    base_url = Column(String(500), nullable=True)
    model_type = Column(String(50), nullable=False)
    max_tokens = Column(Integer, default=2000)
    temperature = Column(Float, default=0.7)
    cost_per_1k_tokens = Column(Float, default=0.0)
    is_default = Column(Boolean, default=False, index=True)
    is_enabled = Column(Boolean, default=True, index=True)
    is_available = Column(Boolean, default=True)
    total_requests = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    total_cost = Column(Float, default=0.0)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# =============================================================================
# 服务层模型（原散落在 services/ 中，统一归集于此）
# =============================================================================

class TrendingTopicModel(Base):
    __tablename__ = 'trending_topics'
    __table_args__ = (UniqueConstraint('source', 'source_id'),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(Text, nullable=False)
    description = Column(Text, default='')
    category = Column(String(100), default='')
    source = Column(String(50), nullable=False)
    source_url = Column(Text, default='')
    source_id = Column(String(255), nullable=False)
    heat_index = Column(Float, default=0)
    rank_position = Column(Integer, default=0)
    trend = Column(String(20), default='stable')
    status = Column(String(20), default='active')
    trending_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    # QA R5 BUG-030: 推荐/爬虫原始 SQL 读写的 JSON 文本列
    keywords = Column(Text, nullable=True)
    related_topics = Column(Text, nullable=True)
    tags = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class UsageRecordModel(Base):
    """AI 使用记录数据模型"""
    __tablename__ = 'ai_usage_records'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    provider = Column(String(50), nullable=False, index=True)
    model = Column(String(100), nullable=False)
    request_type = Column(String(50), nullable=False)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    duration_ms = Column(Integer, default=0)
    status = Column(String(20), default='success')
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now, index=True)


class QuotaModel(Base):
    """AI 配额管理数据模型"""
    __tablename__ = 'ai_quotas'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, unique=True, index=True)
    daily_limit = Column(Integer, default=10000)
    monthly_limit = Column(Integer, default=300000)
    daily_cost_limit = Column(Float, default=10.0)
    monthly_cost_limit = Column(Float, default=300.0)
    alert_threshold = Column(Float, default=0.8)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class APIKeyModel(Base):
    """API 密钥数据模型"""
    __tablename__ = 'api_keys'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    provider = Column(String(50), nullable=False)
    key_name = Column(String(100), nullable=False)
    encrypted_api_key = Column(Text, nullable=False)
    encrypted_secret_key = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    last_used_at = Column(DateTime, nullable=True)


class OptimizationHistoryModel(Base):
    """内容优化历史数据模型"""
    __tablename__ = 'optimization_history'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    content_id = Column(Integer, nullable=True)
    original_content = Column(Text, nullable=False)
    optimized_content = Column(Text, nullable=False)
    optimization_type = Column(String(50), nullable=False)
    before_score = Column(Integer, default=0)
    before_seo_score = Column(Integer, default=0)
    before_readability_score = Column(Integer, default=0)
    after_score = Column(Integer, default=0)
    after_seo_score = Column(Integer, default=0)
    after_readability_score = Column(Integer, default=0)
    improvement_score = Column(Integer, default=0)
    model_used = Column(String(100), nullable=True)
    tokens_used = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.now)


class SEOQuotaModel(Base):
    """SEO 按次配额数据模型"""
    __tablename__ = "seo_quota"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, unique=True, index=True)
    plan = Column(String(32), nullable=False, default="free")
    daily_optimize_limit = Column(Integer, nullable=False, default=1)
    daily_optimize_used = Column(Integer, nullable=False, default=0)
    monthly_optimize_limit = Column(Integer, nullable=False, default=1)
    monthly_optimize_used = Column(Integer, nullable=False, default=0)
    last_daily_reset_at = Column(DateTime, default=datetime.now)
    last_monthly_reset_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# =============================================================================
# 网站审计模型
# =============================================================================

class WebsiteAuditReport(Base):
    """网站审计报告模型"""
    __tablename__ = 'website_audit_reports'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    url = Column(String(500), nullable=False)
    domain = Column(String(255), nullable=False, index=True)
    status = Column(String(32), nullable=False, default='pending')  # pending, running, completed, failed
    total_pages = Column(Integer, default=0)
    analyzed_pages = Column(Integer, default=0)
    seo_score_avg = Column(Float, nullable=True)
    geo_score_avg = Column(Float, nullable=True)
    issues_critical = Column(Integer, default=0)
    issues_warning = Column(Integer, default=0)
    issues_suggestion = Column(Integer, default=0)
    report_data = Column(Text, nullable=True)  # JSON 格式的报告数据
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class AuditPage(Base):
    """审计页面模型"""
    __tablename__ = 'audit_pages'

    id = Column(Integer, primary_key=True, autoincrement=True)
    report_id = Column(Integer, ForeignKey('website_audit_reports.id'), nullable=False, index=True)
    url = Column(String(500), nullable=False)
    status = Column(String(32), nullable=False, default='pending')  # pending, analyzed, failed
    http_status = Column(String(16), nullable=True)
    title = Column(String(255), nullable=True)
    seo_score = Column(Float, nullable=True)
    geo_score = Column(Float, nullable=True)
    word_count = Column(Integer, default=0)
    issues = Column(Text, nullable=True)  # JSON 格式的问题列表
    # QA R4 BUG-023: 服务写入、路由读取的字段此前未映射（/pages 500）
    seo_result = Column(Text, nullable=True)  # JSON
    geo_result = Column(Text, nullable=True)  # JSON
    error_message = Column(Text, nullable=True)
    crawled_at = Column(DateTime, nullable=True)
    analyzed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    report = relationship("WebsiteAuditReport", backref="pages")


# =============================================================================
# GSC 历史数据存储模型
# =============================================================================

class GSCSnapshot(Base):
    """GSC 每日快照"""
    __tablename__ = 'gsc_snapshots'

    id = Column(Integer, primary_key=True, autoincrement=True)
    property_url = Column(String(500), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)

    # 汇总数据
    clicks = Column(Integer, default=0)
    impressions = Column(Integer, default=0)
    ctr = Column(Float, default=0.0)
    avg_position = Column(Float, default=0.0)

    # 元数据
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        UniqueConstraint('property_url', 'date', name='_gsc_snapshot_uc'),
    )


class GSCKeywordSnapshot(Base):
    """GSC 关键词快照"""
    __tablename__ = 'gsc_keyword_snapshots'

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_id = Column(Integer, ForeignKey('gsc_snapshots.id'), nullable=False, index=True)
    property_url = Column(String(500), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)

    keyword = Column(String(500), nullable=False, index=True)
    clicks = Column(Integer, default=0)
    impressions = Column(Integer, default=0)
    ctr = Column(Float, default=0.0)
    position = Column(Float, default=0.0)

    __table_args__ = (
        UniqueConstraint('snapshot_id', 'keyword', name='_gsc_kw_snapshot_uc'),
    )


class TrafficAlert(Base):
    """流量告警记录"""
    __tablename__ = 'traffic_alerts'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    property_url = Column(String(500), nullable=False, index=True)

    alert_type = Column(String(32), nullable=False)  # surge/drop/trend_change
    severity = Column(String(16), nullable=False)  # info/warning/critical
    metric_name = Column(String(32), nullable=False)  # clicks/impressions/ctr/position
    current_value = Column(Float, default=0)
    previous_value = Column(Float, default=0)
    change_percent = Column(Float, default=0)
    change_absolute = Column(Float, default=0)

    period = Column(String(32))  # 周期标识
    compared_period = Column(String(32))  # 对比周期
    possible_causes = Column(Text)  # JSON
    recommended_actions = Column(Text)  # JSON

    status = Column(String(16), default='active')  # active/acknowledged/resolved
    notes = Column(Text)
    created_at = Column(DateTime, default=func.now())
    resolved_at = Column(DateTime, nullable=True)

    user = relationship("User")


# =============================================================================
# 品牌档案模型（营销内容上下文，供所有 AI 生成/优化功能自动注入）
# =============================================================================

class BrandProfile(Base):
    """品牌档案主表（每用户一个或多个档案，含当前版本指针语义）"""
    __tablename__ = 'brand_profiles'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    organization_id = Column(Integer, nullable=True)
    name = Column(String(255), nullable=False, default='')
    status = Column(String(20), nullable=False, default='active')  # active/archived
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    versions = relationship(
        "BrandProfileVersion",
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="desc(BrandProfileVersion.version_no)",
    )
    user = relationship("User")


class BrandProfileVersion(Base):
    """品牌档案内容版本（version_no 递增 + change_note 变更日志）"""
    __tablename__ = 'brand_profile_versions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    profile_id = Column(Integer, ForeignKey('brand_profiles.id'), nullable=False, index=True)
    version_no = Column(Integer, nullable=False)
    change_note = Column(Text, nullable=False, default='')
    one_liner = Column(Text, nullable=False, default='')
    what_it_does = Column(Text, nullable=False, default='')
    category = Column(Text, nullable=False, default='')
    business_model = Column(Text, nullable=False, default='')
    target_audience = Column(Text, nullable=False, default='')
    personas = Column(Text, nullable=False, default='[]')
    pain_points = Column(Text, nullable=False, default='[]')
    competitors = Column(Text, nullable=False, default='[]')
    differentiators = Column(Text, nullable=False, default='[]')
    objections = Column(Text, nullable=False, default='[]')
    customer_language = Column(Text, nullable=False, default='[]')
    brand_voice = Column(Text, nullable=False, default='{}')
    proof_points = Column(Text, nullable=False, default='[]')
    goals = Column(Text, nullable=False, default='{}')
    created_at = Column(DateTime, default=func.now())

    profile = relationship("BrandProfile", back_populates="versions")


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
    "SavedKeyword",
    "CitationTrack",
    "CitationHistory",
    "CompetitorProfile",
    "AIProvider",
    "AIProviderModel",
    "AIModelConfig",
    "ComparisonRecord",
    "ContentGapRecord",
    "UsageRecordModel",
    "QuotaModel",
    "APIKeyModel",
    "OptimizationHistoryModel",
    "SEOQuotaModel",
    "WebsiteAuditReport",
    "AuditPage",
    "GSCSnapshot",
    "GSCKeywordSnapshot",
    "TrafficAlert",
    "BrandProfile",
    "BrandProfileVersion",
    "ReportShareLink",
    "ScheduledAudit",
    "ScheduledAuditRun",
    "GEOEEATChecklist",
]


class ReportShareLink(Base):
    """SEO 审计报告分享链接"""
    __tablename__ = 'report_share_links'

    id = Column(Integer, primary_key=True, autoincrement=True)
    report_id = Column(Integer, ForeignKey('website_audit_reports.id'), nullable=True)
    share_token = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    password = Column(String(255), nullable=True)
    expires_at = Column(DateTime, nullable=True)
    allow_download = Column(String(5), default='true')
    view_count = Column(Integer, default=0)
    is_active = Column(String(5), default='true')
    created_at = Column(DateTime, default=func.now())


class ScheduledAudit(Base):
    """定时网站审计任务"""
    __tablename__ = 'scheduled_audits'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    name = Column(String(200), nullable=False)
    url = Column(String(500), nullable=False)
    domain = Column(String(200), nullable=True)
    max_pages = Column(Integer, default=50)
    schedule_type = Column(String(20), nullable=False)
    schedule_cron = Column(String(100), nullable=True)
    next_run_at = Column(DateTime, nullable=True)
    last_run_at = Column(DateTime, nullable=True)
    run_count = Column(Integer, default=0)
    is_active = Column(String(5), default='true')
    created_at = Column(DateTime, default=func.now())


class ScheduledAuditRun(Base):
    """定时审计执行记录"""
    __tablename__ = 'scheduled_audit_runs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey('scheduled_audits.id'), nullable=False)
    status = Column(String(20), default='running')
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)


# =============================================================================
# E-E-A-T 清单模型
# =============================================================================

class GEOEEATChecklist(Base):
    """E-E-A-T 检测清单"""
    __tablename__ = 'geo_eeat_checklists'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    title = Column(String(500), nullable=True)
    url = Column(String(1000), nullable=True)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=True, index=True)
    metadata_json = Column(Text, nullable=True)
    source = Column(String(30), nullable=False, default="manual")  # manual / geo_optimize / post_generate / generated_content
    content_id = Column(Integer, nullable=True)
    analysis_json = Column(Text, nullable=False)
    overall_score = Column(Integer, nullable=True)
    experience_score = Column(Integer, nullable=True)
    expertise_score = Column(Integer, nullable=True)
    authoritativeness_score = Column(Integer, nullable=True)
    trustworthiness_score = Column(Integer, nullable=True)
    item_states_json = Column(Text, nullable=False, default="{}")
    done_count = Column(Integer, nullable=False, default=0)
    total_items = Column(Integer, nullable=False, default=0)
    analyzed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        # 复合索引（列表查询用）
    )


# =============================================================================
# GEO Brief 模型
# =============================================================================

class GeoBrief(Base):
    """GEO 内容 Brief"""
    __tablename__ = 'geo_briefs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    title = Column(String(300), nullable=False)
    seed_keyword = Column(String(255), nullable=False, index=True)
    target_platform = Column(String(50), nullable=True)  # wechat / weibo / xiaohongshu / toutiao
    status = Column(String(20), nullable=False, default="draft")  # draft / ready / used
    questions_json = Column(Text, nullable=False)
    guidelines_json = Column(Text, nullable=False, default="[]")
    notes = Column(Text, nullable=True)
    question_source_meta_json = Column(Text, nullable=True)
    question_set_id = Column(Integer, nullable=True)
    last_generated_content_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        # 复合索引（列表查询用）
        Index('idx_geo_briefs_user_updated', 'user_id', 'updated_at'),
    )


# =============================================================================
# GEO Citability Run 模型 (F5)
# =============================================================================

class GeoCitabilityRun(Base):
    """GEO Citability 评分历史记录"""
    __tablename__ = 'geo_citability_runs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    input_type = Column(String(10), nullable=False)  # url / text
    url = Column(String(1000), nullable=True)
    url_normalized = Column(String(1000), nullable=True, index=True)
    label = Column(String(200), nullable=True, index=True)
    content_hash = Column(String(64), nullable=True, index=True)
    excerpt = Column(String(500), nullable=True)  # text 模式前 200 字
    score = Column(Float, nullable=False)
    grade = Column(String(20), nullable=False)  # QA R5 BUG-029: 评分器会写 'poor' 等词级等级
    breakdown_json = Column(Text, nullable=False)
    answer_block_score = Column(Float, nullable=True)
    self_containment_score = Column(Float, nullable=True)
    structure_score = Column(Float, nullable=True)
    statistics_score = Column(Float, nullable=True)
    authority_score = Column(Float, nullable=True)
    suggestions_json = Column(Text, nullable=True)
    word_count = Column(Integer, nullable=True)
    scorer_version = Column(String(50), nullable=True)
    source = Column(String(30), nullable=False, default="citability_page")  # citability_page / post_generate / api
    analyzed_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        # 复合索引
        Index('idx_geo_citability_runs_user_url_analyzed', 'user_id', 'url_normalized', 'analyzed_at'),
        Index('idx_geo_citability_runs_user_label_analyzed', 'user_id', 'label', 'analyzed_at'),
    )


# =============================================================================
# 内容标签模型
# =============================================================================

class ContentTag(Base):
    """内容标签模型"""
    __tablename__ = "content_tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    color = Column(String(20), nullable=True)  # 如 #FF5722
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index('idx_content_tags_user_name', 'user_id', 'name', unique=True),
    )


class ContentTagRelation(Base):
    """内容-标签关联模型"""
    __tablename__ = "content_tag_relations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    content_id = Column(Integer, nullable=False, index=True)
    tag_id = Column(Integer, ForeignKey('content_tags.id', ondelete='CASCADE'), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index('idx_content_tag_relations_content_tag', 'content_id', 'tag_id', unique=True),
    )


# =============================================================================
# Agent 智能助手会话模型
# =============================================================================

class ChatSession(Base):
    """Agent 智能助手会话模型"""
    __tablename__ = "chat_sessions"

    id = Column(String(36), primary_key=True)  # UUID
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    organization_id = Column(Integer, nullable=True)
    title = Column(String(200), nullable=False, default="新会话")
    scope = Column(String(32), nullable=False, default="global_agent")
    status = Column(String(16), nullable=False, default="active")  # active, archived, deleted
    route_context = Column(Text, nullable=False, default="{}")  # JSON
    message_count = Column(Integer, nullable=False, default=0)
    last_message_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # 关系
    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan", order_by="ChatMessage.created_at")

    __table_args__ = (
        Index('idx_chat_sessions_user_updated', 'user_id', 'updated_at'),
        Index('idx_chat_sessions_org_updated', 'organization_id', 'updated_at'),
    )


class ChatMessage(Base):
    """Agent 智能助手消息模型"""
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True)  # UUID
    session_id = Column(String(36), ForeignKey('chat_sessions.id', ondelete='CASCADE'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    role = Column(String(16), nullable=False)  # user, assistant, system, tool
    content = Column(Text, nullable=False)
    message_type = Column(String(16), nullable=False, default="text")  # text, tool_call, tool_result, error
    intent = Column(String(64), nullable=True)  # 意图分类
    model = Column(String(128), nullable=True)  # 使用的模型
    provider = Column(String(64), nullable=True)  # 模型供应商
    tool_calls = Column(Text, nullable=False, default="[]")  # JSON 数组
    attachments = Column(Text, nullable=False, default="[]")  # JSON 数组
    suggestions = Column(Text, nullable=False, default="[]")  # JSON 数组
    citations = Column(Text, nullable=False, default="[]")  # JSON 数组
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    status = Column(String(16), nullable=False, default="completed")  # pending, completed, failed
    error_code = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=func.now())

    # 关系
    user = relationship("User")
    session = relationship("ChatSession", back_populates="messages")

    __table_args__ = (
        Index('idx_chat_messages_session_created', 'session_id', 'created_at'),
        Index('idx_chat_messages_user_created', 'user_id', 'created_at'),
    )


# =============================================================================
# QA R5 BUG-030: 原始 SQL 引用、但此前没有任何迁移创建的表（布尔语义列用 Integer 0/1，
# 与原始 SQL 中 "= 1 / = 0" 的写法保持 SQLite/PostgreSQL 通用）
# =============================================================================

class ContentVersion(Base):
    """generated_contents 的版本历史（services/version_service.py）。"""
    __tablename__ = 'content_versions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    content_id = Column(Integer, nullable=False, index=True)
    version = Column(Integer, nullable=False)
    title = Column(String(500), nullable=True)
    content = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    content_type = Column(String(50), nullable=True)
    target_platform = Column(String(50), nullable=True)
    writing_style = Column(String(50), nullable=True)
    word_count = Column(Integer, default=0)
    change_summary = Column(Text, nullable=True)
    change_type = Column(String(30), nullable=True)
    changed_fields = Column(Text, nullable=True)  # JSON
    is_current = Column(Integer, default=0)
    is_published = Column(Integer, default=0)
    parent_version_id = Column(Integer, nullable=True)
    created_by = Column(Integer, nullable=True)
    created_at = Column(String(64), nullable=True)  # 代码写入 ISO 字符串

    __table_args__ = (Index('idx_content_versions_content_version', 'content_id', 'version'),)


class VersionComparison(Base):
    """版本对比缓存（services/version_service.py）。"""
    __tablename__ = 'version_comparisons'

    id = Column(Integer, primary_key=True, autoincrement=True)
    content_id = Column(Integer, nullable=False)
    version_from = Column(Integer, nullable=False)
    version_to = Column(Integer, nullable=False)
    diff_data = Column(Text, nullable=True)  # JSON
    diff_summary = Column(Text, nullable=True)
    additions_count = Column(Integer, default=0)
    deletions_count = Column(Integer, default=0)
    modifications_count = Column(Integer, default=0)
    created_at = Column(String(64), nullable=True)  # 代码写入 ISO 字符串

    __table_args__ = (Index('idx_version_comparisons_key', 'content_id', 'version_from', 'version_to'),)


class ContentStatistic(Base):
    """内容质量统计（recommendation_service 按 content_id 关联 generated_contents 求平均质量）。"""
    __tablename__ = 'content_statistics'

    id = Column(Integer, primary_key=True, autoincrement=True)
    content_id = Column(Integer, nullable=False, index=True)
    quality_score = Column(Float, nullable=True)
    seo_score = Column(Float, nullable=True)
    readability_score = Column(Float, nullable=True)
    word_count = Column(Integer, default=0)
    details = Column(Text, nullable=True)  # JSON
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class CollectedContent(Base):
    """采集内容（routers/statistics.py 统计计数）。"""
    __tablename__ = 'collected_contents'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True, index=True)
    title = Column(String(500), nullable=True)
    content = Column(Text, nullable=True)
    source = Column(String(50), nullable=True)
    source_url = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())


class TemplateCategory(Base):
    """模板分类（recommendation_service 分类偏好）。"""
    __tablename__ = 'template_categories'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())


class ContentTemplate(Base):
    """内容模板（routers/templates.py）。"""
    __tablename__ = 'content_templates'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    template_content = Column(Text, nullable=True)
    variables = Column(Text, nullable=True)  # JSON
    content_type = Column(String(50), nullable=True, index=True)
    platform = Column(String(50), nullable=True)
    style = Column(String(50), nullable=True)
    category_id = Column(Integer, nullable=True)
    is_active = Column(Integer, default=1)
    is_system = Column(Integer, default=0)
    usage_count = Column(Integer, default=0)
    success_rate = Column(Float, default=0)
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class TemplateUsageLog(Base):
    """模板使用记录（recommendation_service 分类偏好）。"""
    __tablename__ = 'template_usage_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    template_id = Column(Integer, nullable=False)
    content_id = Column(Integer, nullable=True)
    success = Column(Integer, default=1)
    used_at = Column(DateTime, default=func.now())


class TopicUsageLog(Base):
    """热点话题使用记录（recommendation_service）。"""
    __tablename__ = 'topic_usage_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    topic_id = Column(Integer, nullable=True, index=True)
    content_id = Column(Integer, nullable=True)
    usage_type = Column(String(30), nullable=True)
    success = Column(Integer, default=1)
    used_at = Column(String(64), nullable=True)  # 代码写入 ISO 字符串


class RecommendationLog(Base):
    """推荐日志（recommendation_service）。"""
    __tablename__ = 'recommendation_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    topic_id = Column(Integer, nullable=True)
    topic_title = Column(Text, nullable=True)
    recommendation_type = Column(String(50), nullable=True)
    score = Column(Float, nullable=True)
    position = Column(Integer, nullable=True)
    reason = Column(Text, nullable=True)
    recommended_at = Column(String(64), nullable=True)  # 代码写入 ISO 字符串


class UserActivity(Base):
    """用户活动流水（routers/user_profile.py）。"""
    __tablename__ = 'user_activities'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    activity_type = Column(String(50), nullable=True)
    title = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    metadata_json = Column('metadata', Text, nullable=True)  # 列名 metadata；属性名避开 Declarative 保留字
    created_at = Column(DateTime, default=func.now())


class KeywordQuickWin(Base):
    """GSC Quick-Win 关键词（services/dashboard_summary_service.py）。"""
    __tablename__ = 'keyword_quick_wins'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    keyword = Column(String(500), nullable=False)
    page_url = Column(Text, nullable=True)
    position = Column(Float, nullable=True)
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    ctr = Column(Float, nullable=True)
    detected_date = Column(String(10), nullable=True, index=True)  # 'YYYY-MM-DD'，代码以字符串比较
    created_at = Column(DateTime, default=func.now())


class QuotaUsage(Base):
    """频次型配额持久化权威源（P1b 决策 24）。

    双写挂 quota_engine.consume_or_raise（memory/redis 均写，消费成功才写）。
    唯一键 (subject_type, subject_id, feature, month)：冲突时原子自增 usage_count。
    subject_type: 'org' / 'user'；subject_id: 对应 id；month: 'YYYY-MM'。
    """

    __tablename__ = 'quota_usage'

    id = Column(Integer, primary_key=True, autoincrement=True)
    subject_type = Column(String(10), nullable=False)
    subject_id = Column(Integer, nullable=False)
    feature = Column(String(50), nullable=False)
    month = Column(String(7), nullable=False)  # 'YYYY-MM'
    usage_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint('subject_type', 'subject_id', 'feature', 'month', name='uq_quota_usage_subject_feature_month'),
    )
