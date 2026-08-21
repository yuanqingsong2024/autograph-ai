#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
排名追踪数据库模型

提供关键词排名追踪相关的数据库表定义。
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey,
    Boolean, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

try:
    from backend.models.db_models import Base
except ImportError:
    from models.db_models import Base


class RankTrackingConfig(Base):
    """排名追踪配置表"""
    __tablename__ = 'rank_tracking_configs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # 追踪目标
    domain = Column(String(500), nullable=False)  # 追踪域名
    location_code = Column(String(20))             # 地理位置代码 (如 "2840" 表示美国)
    location_name = Column(String(100))            # 地理位置名称 (如 "United States")
    language_code = Column(String(10))            # 语言代码 (如 "en", "zh")
    
    # 追踪设置
    devices = Column(String(20), default='both')   # desktop/mobile/both
    serp_depth = Column(Integer, default=100)      # SERP 深度（检查前多少条结果）
    schedule_interval = Column(String(20), default='weekly')  # daily/weekly/monthly
    
    # 状态
    is_active = Column(Boolean, default=True)
    
    # 时间戳
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_run_at = Column(DateTime)                 # 上次检查时间
    next_run_at = Column(DateTime)                 # 下次检查时间
    
    # 元数据
    name = Column(String(200))                     # 配置名称（可选）
    notes = Column(Text)                           # 备注
    
    # 关系
    user = relationship("User")
    keywords = relationship("TrackedKeyword", back_populates="config", cascade="all, delete-orphan")
    rank_runs = relationship("RankTrackingRun", back_populates="config", cascade="all, delete-orphan")
    
    # 索引
    __table_args__ = (
        Index('idx_rank_config_user_active', 'user_id', 'is_active'),
    )


class TrackedKeyword(Base):
    """追踪关键词表"""
    __tablename__ = 'tracked_keywords'

    id = Column(Integer, primary_key=True, autoincrement=True)
    config_id = Column(Integer, ForeignKey('rank_tracking_configs.id'), nullable=False)
    
    # 关键词信息
    keyword = Column(String(500), nullable=False)
    
    # 标签（用于分组）
    tags = Column(Text)  # JSON: ["品牌词", "产品词"]
    
    # 状态
    is_active = Column(Boolean, default=True)
    
    # 创建时间
    created_at = Column(DateTime, default=func.now())
    
    # 最后一次检查结果
    last_position_desktop = Column(Integer)        # 上次桌面端排名
    last_position_mobile = Column(Integer)         # 上次移动端排名
    last_checked_at = Column(DateTime)             # 上次检查时间
    last_found_url = Column(String(1000))          # 上次发现的 URL
    
    # 搜索量估算（可选）
    estimated_volume = Column(Integer)             # 月搜索量估算
    
    # 关系
    config = relationship("RankTrackingConfig", back_populates="keywords")
    history = relationship("RankHistory", back_populates="keyword", cascade="all, delete-orphan")
    
    # 索引
    __table_args__ = (
        Index('idx_tracked_keyword_config', 'config_id'),
        UniqueConstraint('config_id', 'keyword', name='_config_keyword_uc'),
    )


class RankHistory(Base):
    """排名历史记录表"""
    __tablename__ = 'rank_history'

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey('rank_tracking_runs.id'), nullable=False)
    keyword_id = Column(Integer, ForeignKey('tracked_keywords.id'), nullable=False)
    config_id = Column(Integer, ForeignKey('rank_tracking_configs.id'), nullable=False)
    
    # 检查信息
    device = Column(String(20), nullable=False)    # desktop/mobile
    position = Column(Integer)                     # 排名位置（null 表示未上榜）
    found_url = Column(String(1000))               # 发现的 URL
    
    # 检查时间
    checked_at = Column(DateTime, default=func.now())
    
    # SERP 特征
    is_new = Column(Boolean, default=False)        # 是否是新上榜
    is_top3 = Column(Boolean, default=False)       # 是否在 TOP 3
    is_top10 = Column(Boolean, default=False)      # 是否在 TOP 10
    is_top20 = Column(Boolean, default=False)      # 是否在 TOP 20
    
    # 变化
    position_change = Column(Integer, default=0)   # 相比上次的变化（正数上升，负数下降）
    
    # 关系
    keyword = relationship("TrackedKeyword", back_populates="history")
    run = relationship("RankTrackingRun", back_populates="rank_results")
    
    # 索引
    __table_args__ = (
        Index('idx_rank_history_keyword_checked', 'keyword_id', 'checked_at'),
        Index('idx_rank_history_config_checked', 'config_id', 'checked_at'),
    )


class RankTrackingRun(Base):
    """排名追踪执行记录表"""
    __tablename__ = 'rank_tracking_runs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    config_id = Column(Integer, ForeignKey('rank_tracking_configs.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # 执行状态
    status = Column(String(20), default='pending')  # pending/running/completed/failed
    started_at = Column(DateTime, default=func.now())
    completed_at = Column(DateTime)
    
    # 统计
    total_keywords = Column(Integer, default=0)    # 总关键词数
    top3_count = Column(Integer, default=0)        # TOP 3 数量
    top4to10_count = Column(Integer, default=0)    # 4-10 名数量
    top11to20_count = Column(Integer, default=0)   # 11-20 名数量
    not_ranking_count = Column(Integer, default=0) # 未上榜数量
    
    # 错误信息
    error_message = Column(Text)
    
    # 关系
    config = relationship("RankTrackingConfig", back_populates="rank_runs")
    user = relationship("User")
    rank_results = relationship("RankHistory", back_populates="run", cascade="all, delete-orphan")
    
    # 索引
    __table_args__ = (
        Index('idx_rank_run_config_time', 'config_id', 'started_at'),
    )


# =============================================================================
# 导出
# =============================================================================

__all__ = [
    "RankTrackingConfig",
    "TrackedKeyword",
    "RankHistory",
    "RankTrackingRun",
]
