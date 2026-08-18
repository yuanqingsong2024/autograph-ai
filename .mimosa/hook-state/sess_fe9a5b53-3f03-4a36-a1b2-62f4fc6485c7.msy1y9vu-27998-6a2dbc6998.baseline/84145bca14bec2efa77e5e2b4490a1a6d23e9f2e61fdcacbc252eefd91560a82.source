#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
用户事件追踪模型

用于记录用户行为事件，支持 PostHog 兼容的事件分析。
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey,
    Boolean, Index
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

try:
    from backend.models.db_models import Base
except ImportError:
    from models.db_models import Base


class UserEvent(Base):
    """用户事件记录模型"""
    __tablename__ = 'user_events'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # 事件标识（PostHog 兼容）
    distinct_id = Column(String(100))  # 用于 PostHog 兼容
    organization_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    # 事件信息
    event_name = Column(String(100), nullable=False)  # 事件名称
    event_category = Column(String(50))  # 事件分类 (seo, content, auth 等)
    
    # 事件属性（JSON 格式）
    event_properties = Column(Text)  # JSON: {key: value, ...}
    
    # 会话信息
    session_id = Column(String(100))  # 会话 ID
    ip_address = Column(String(50))   # IP 地址
    user_agent = Column(String(500))  # User Agent
    
    # 时间戳
    timestamp = Column(DateTime, default=func.now(), index=True)
    
    # 关联用户
    user = relationship("User", foreign_keys=[user_id])
    
    # 索引
    __table_args__ = (
        Index('idx_event_user_time', 'user_id', 'timestamp'),
        Index('idx_event_name_time', 'event_name', 'timestamp'),
        Index('idx_event_category', 'event_category', 'timestamp'),
    )


class FeatureUsage(Base):
    """功能使用统计模型
    
    用于统计各功能的使用情况。
    """
    __tablename__ = 'feature_usage'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # 功能标识
    feature_name = Column(String(100), nullable=False)  # 功能名称
    feature_category = Column(String(50))  # 功能分类
    
    # 使用统计
    usage_count = Column(Integer, default=0)  # 使用次数
    success_count = Column(Integer, default=0)  # 成功次数
    error_count = Column(Integer, default=0)  # 失败次数
    
    # 消耗统计
    tokens_used = Column(Integer, default=0)  # 消耗的 tokens
    api_calls = Column(Integer, default=0)  # API 调用次数
    api_cost = Column(String(50), default='0')  # API 成本
    
    # 时间范围
    period_start = Column(DateTime, nullable=False)  # 统计周期开始
    period_end = Column(DateTime, nullable=False)    # 统计周期结束
    
    # 时间戳
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # 关联用户
    user = relationship("User")
    
    # 索引
    __table_args__ = (
        Index('idx_feature_user_period', 'user_id', 'feature_name', 'period_start'),
        Index('idx_feature_category_period', 'feature_category', 'period_start'),
    )


class APIUsageLog(Base):
    """API 使用日志模型
    
    记录所有 API 调用，用于计费和监控。
    """
    __tablename__ = 'api_usage_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # API 信息
    api_name = Column(String(100), nullable=False)  # API 名称
    api_endpoint = Column(String(500))  # API 端点
    api_provider = Column(String(50))   # API 提供商 (openai, anthropic, dataforseo 等)
    
    # 请求信息
    request_method = Column(String(10))  # HTTP 方法
    request_params = Column(Text)        # 请求参数（JSON）
    request_body = Column(Text)          # 请求体（JSON）
    
    # 响应信息
    response_status = Column(Integer)    # 响应状态码
    response_time_ms = Column(Integer)   # 响应时间（毫秒）
    response_size_bytes = Column(Integer) # 响应大小（字节）
    
    # 消耗信息
    tokens_used = Column(Integer, default=0)  # 消耗 tokens
    cost_usd = Column(String(20), default='0')  # 成本（美元）
    
    # 错误信息
    error_message = Column(Text)
    
    # 时间戳
    timestamp = Column(DateTime, default=func.now(), index=True)
    
    # 关联用户
    user = relationship("User")
    
    # 索引
    __table_args__ = (
        Index('idx_api_user_time', 'user_id', 'timestamp'),
        Index('idx_api_name_time', 'api_name', 'timestamp'),
        Index('idx_api_provider', 'api_provider', 'timestamp'),
    )


class SearchQueryLog(Base):
    """搜索查询日志模型
    
    记录用户的所有搜索查询，用于分析搜索行为。
    """
    __tablename__ = 'search_query_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # 查询信息
    query_type = Column(String(50), nullable=False)  # 查询类型 (keyword_research, competitor_analysis 等)
    query_text = Column(String(500), nullable=False)  # 查询文本
    
    # 结果信息
    results_count = Column(Integer, default=0)  # 返回结果数
    results_sampled = Column(Text)  # 结果样本（JSON）
    
    # 消耗信息
    api_calls = Column(Integer, default=0)  # API 调用次数
    cost_usd = Column(String(20), default='0')  # 成本（美元）
    
    # 时间戳
    timestamp = Column(DateTime, default=func.now())
    
    # 关联用户
    user = relationship("User")
    
    # 索引
    __table_args__ = (
        Index('idx_search_user_time', 'user_id', 'timestamp'),
        Index('idx_search_type', 'query_type', 'timestamp'),
    )


# =============================================================================
# 预定义事件常量
# =============================================================================

class EventNames:
    """事件名称常量"""
    # 排名追踪
    RANK_TRACKING_CONFIG_CREATE = "rank_tracking:config_create"
    RANK_TRACKING_CONFIG_UPDATE = "rank_tracking:config_update"
    RANK_TRACKING_CONFIG_DELETE = "rank_tracking:config_delete"
    RANK_TRACKING_CHECK_TRIGGER = "rank_tracking:check_trigger"
    RANK_TRACKING_CHECK_COMPLETE = "rank_tracking:check_complete"
    RANK_TRACKING_KEYWORDS_ADD = "rank_tracking:keywords_add"
    RANK_TRACKING_KEYWORDS_REMOVE = "rank_tracking:keywords_remove"
    RANK_TRACKING_METRICS_REFRESH = "rank_tracking:metrics_refresh"
    
    # 关键词研究
    KEYWORD_RESEARCH_START = "keyword_research:start"
    KEYWORD_RESEARCH_COMPLETE = "keyword_research:complete"
    KEYWORD_SAVE = "keyword_research:save"
    KEYWORD_EXPORT = "keyword_research:export"
    
    # 竞争对手分析
    COMPETITOR_DISCOVER = "competitor:discover"
    COMPETITOR_COMPARE = "competitor:compare"
    COMPETITOR_GAP_ANALYSIS = "competitor:gap_analysis"
    COMPETITOR_BACKLINKS = "competitor:backlinks"
    
    # GEO 分析
    GEO_ANALYSIS_START = "geo:analysis_start"
    GEO_ANALYSIS_COMPLETE = "geo:analysis_complete"
    GEO_OPTIMIZE = "geo:optimize"
    
    # 引用追踪
    CITATION_SCAN = "citation:scan"
    CITATION_FOUND = "citation:found"
    
    # 内容生成
    CONTENT_GENERATE = "content:generate"
    CONTENT_OPTIMIZE = "content:optimize"
    CONTENT_PUBLISH = "content:publish"


class EventCategories:
    """事件分类常量"""
    RANK_TRACKING = "rank_tracking"
    KEYWORD_RESEARCH = "keyword_research"
    COMPETITOR = "competitor"
    GEO = "geo"
    CITATION = "citation"
    CONTENT = "content"
    AUTH = "auth"
    SYSTEM = "system"


# =============================================================================
# 导出
# =============================================================================

__all__ = [
    "UserEvent",
    "FeatureUsage",
    "APIUsageLog",
    "SearchQueryLog",
    "EventNames",
    "EventCategories",
]
