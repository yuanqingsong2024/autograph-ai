#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竞争对手分析 Repository

提供竞争对手分析相关的数据访问操作。
"""
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, or_

try:
    from backend.repositories.base import BaseRepository
except ImportError:
    from repositories.base import BaseRepository

# 从 db_models 导入 ORM 模型
from backend.models.db_models import CompetitorProfile


class CompetitorAnalysisRepository:
    """
    竞争对手分析数据访问层
    
    提供竞争对手档案、比较记录、差距分析等数据访问操作。
    """
    
    def __init__(self, db: Session):
        """
        初始化 Repository
        
        Args:
            db: SQLAlchemy 会话
        """
        self.db = db
    
    # =========================================================================
    # 竞争对手档案
    # =========================================================================
    
    def save_competitor(
        self,
        user_id: int,
        domain: str,
        seo_score: float = 0,
        geo_score: float = 0,
        backlink_count: int = 0,
        domain_authority: float = 0,
        notes: Optional[str] = None
    ) -> int:
        """
        保存竞争对手档案
        
        Args:
            user_id: 用户 ID
            domain: 竞争对手域名
            seo_score: SEO 得分
            geo_score: GEO 得分
            backlink_count: 反向链接数
            domain_authority: 域名权威度
            notes: 备注
            
        Returns:
            竞争对手 ID
        """
        # 检查是否已存在
        existing = self.db.query(CompetitorProfile).filter(
            and_(
                CompetitorProfile.user_id == user_id,
                CompetitorProfile.domain == domain
            )
        ).first()
        
        if existing:
            # 更新现有记录
            existing.seo_score = seo_score
            existing.geo_score = geo_score
            existing.backlink_count = backlink_count
            existing.domain_authority = domain_authority
            existing.last_analyzed_at = datetime.now()
            if notes:
                existing.notes = notes
            self.db.commit()
            return existing.id
        
        # 创建新记录
        competitor = CompetitorProfile(
            user_id=user_id,
            domain=domain,
            seo_score=seo_score,
            geo_score=geo_score,
            backlink_count=backlink_count,
            domain_authority=domain_authority,
            notes=notes,
            first_analyzed_at=datetime.now(),
            last_analyzed_at=datetime.now()
        )
        self.db.add(competitor)
        self.db.commit()
        self.db.refresh(competitor)
        return competitor.id
    
    def get_competitors(
        self,
        user_id: int,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        获取竞争对手列表
        
        Args:
            user_id: 用户 ID
            search: 域名搜索
            limit: 返回数量
            offset: 偏移量
            
        Returns:
            竞争对手列表
        """
        query = self.db.query(CompetitorProfile).filter(
            CompetitorProfile.user_id == user_id
        )
        
        if search:
            query = query.filter(CompetitorProfile.domain.like(f"%{search}%"))
        
        competitors = query.order_by(
            desc(CompetitorProfile.last_analyzed_at)
        ).offset(offset).limit(limit).all()
        
        return [c.to_dict() for c in competitors]
    
    def get_competitor_by_domain(
        self,
        user_id: int,
        domain: str
    ) -> Optional[Dict[str, Any]]:
        """根据域名获取竞争对手"""
        competitor = self.db.query(CompetitorProfile).filter(
            and_(
                CompetitorProfile.user_id == user_id,
                CompetitorProfile.domain == domain
            )
        ).first()
        
        return competitor.to_dict() if competitor else None
    
    def delete_competitor(
        self,
        competitor_id: int,
        user_id: int
    ) -> bool:
        """删除竞争对手"""
        competitor = self.db.query(CompetitorProfile).filter(
            and_(
                CompetitorProfile.id == competitor_id,
                CompetitorProfile.user_id == user_id
            )
        ).first()
        
        if competitor:
            self.db.delete(competitor)
            self.db.commit()
            return True
        return False
    
    # =========================================================================
    # 竞争对手比较
    # =========================================================================
    
    def save_comparison(
        self,
        user_id: int,
        target_domain: str,
        competitor_domains: List[str],
        comparison_data: Dict[str, Any],
        seo_gap: float = 0,
        geo_gap: float = 0
    ) -> int:
        """
        保存比较记录
        
        Args:
            user_id: 用户 ID
            target_domain: 目标域名
            competitor_domains: 竞争对手域名列表
            comparison_data: 比较数据
            seo_gap: SEO 差距
            geo_gap: GEO 差距
            
        Returns:
            比较记录 ID
        """
        from backend.models.db_models import Base
        from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
        from sqlalchemy.orm import relationship
        from sqlalchemy.sql import func
        
        # 动态创建或使用现有模型
        class ComparisonRecord(Base):
            __tablename__ = 'competitor_comparison_records'
            
            id = Column(Integer, primary_key=True, autoincrement=True)
            user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
            target_domain = Column(String(500), nullable=False)
            competitor_domains = Column(Text)  # JSON
            comparison_data = Column(Text)  # JSON
            seo_gap = Column(Float, default=0)
            geo_gap = Column(Float, default=0)
            created_at = Column(DateTime, default=func.now())
        
        record = ComparisonRecord(
            user_id=user_id,
            target_domain=target_domain,
            competitor_domains=json.dumps(competitor_domains),
            comparison_data=json.dumps(comparison_data),
            seo_gap=seo_gap,
            geo_gap=geo_gap
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record.id
    
    def get_comparison_history(
        self,
        user_id: int,
        target_domain: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """获取比较历史"""
        # 动态创建模型
        from backend.models.db_models import Base
        from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
        from sqlalchemy.sql import func
        
        class ComparisonRecord(Base):
            __tablename__ = 'competitor_comparison_records'
            
            id = Column(Integer, primary_key=True, autoincrement=True)
            user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
            target_domain = Column(String(500), nullable=False)
            competitor_domains = Column(Text)
            comparison_data = Column(Text)
            seo_gap = Column(Float, default=0)
            geo_gap = Column(Float, default=0)
            created_at = Column(DateTime, default=func.now())
        
        query = self.db.query(ComparisonRecord).filter(
            ComparisonRecord.user_id == user_id
        )
        
        if target_domain:
            query = query.filter(ComparisonRecord.target_domain == target_domain)
        
        records = query.order_by(
            desc(ComparisonRecord.created_at)
        ).limit(limit).all()
        
        return [
            {
                "id": r.id,
                "target_domain": r.target_domain,
                "competitor_domains": json.loads(r.competitor_domains) if r.competitor_domains else [],
                "seo_gap": r.seo_gap,
                "geo_gap": r.geo_gap,
                "created_at": r.created_at.isoformat() if r.created_at else None
            }
            for r in records
        ]
    
    # =========================================================================
    # 内容差距
    # =========================================================================
    
    def save_content_gap(
        self,
        user_id: int,
        target_domain: str,
        competitor_domains: List[str],
        gap_keywords: List[str],
        priority_gaps: List[Dict[str, Any]]
    ) -> int:
        """
        保存内容差距分析
        
        Args:
            user_id: 用户 ID
            target_domain: 目标域名
            competitor_domains: 竞争对手域名
            gap_keywords: 差距关键词列表
            priority_gaps: 优先差距列表
            
        Returns:
            差距分析记录 ID
        """
        from backend.models.db_models import Base
        from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
        from sqlalchemy.sql import func
        
        class ContentGapRecord(Base):
            __tablename__ = 'content_gap_records'
            
            id = Column(Integer, primary_key=True, autoincrement=True)
            user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
            target_domain = Column(String(500), nullable=False)
            competitor_domains = Column(Text)  # JSON
            gap_keywords = Column(Text)  # JSON
            priority_gaps = Column(Text)  # JSON
            created_at = Column(DateTime, default=func.now())
        
        record = ContentGapRecord(
            user_id=user_id,
            target_domain=target_domain,
            competitor_domains=json.dumps(competitor_domains),
            gap_keywords=json.dumps(gap_keywords),
            priority_gaps=json.dumps(priority_gaps)
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record.id
    
    def get_content_gap_history(
        self,
        user_id: int,
        target_domain: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """获取内容差距历史"""
        from backend.models.db_models import Base
        from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
        from sqlalchemy.sql import func
        
        class ContentGapRecord(Base):
            __tablename__ = 'content_gap_records'
            
            id = Column(Integer, primary_key=True, autoincrement=True)
            user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
            target_domain = Column(String(500), nullable=False)
            competitor_domains = Column(Text)
            gap_keywords = Column(Text)
            priority_gaps = Column(Text)
            created_at = Column(DateTime, default=func.now())
        
        query = self.db.query(ContentGapRecord).filter(
            ContentGapRecord.user_id == user_id
        )
        
        if target_domain:
            query = query.filter(ContentGapRecord.target_domain == target_domain)
        
        records = query.order_by(
            desc(ContentGapRecord.created_at)
        ).limit(limit).all()
        
        return [
            {
                "id": r.id,
                "target_domain": r.target_domain,
                "competitor_domains": json.loads(r.competitor_domains) if r.competitor_domains else [],
                "gap_count": len(json.loads(r.gap_keywords)) if r.gap_keywords else 0,
                "created_at": r.created_at.isoformat() if r.created_at else None
            }
            for r in records
        ]
    
    # =========================================================================
    # 统计
    # =========================================================================
    
    def get_competitor_stats(
        self,
        user_id: int
    ) -> Dict[str, Any]:
        """获取竞争对手统计"""
        total = self.db.query(CompetitorProfile).filter(
            CompetitorProfile.user_id == user_id
        ).count()
        
        # 平均 SEO 得分
        avg_seo = self.db.query(
            func.avg(CompetitorProfile.seo_score)
        ).filter(
            CompetitorProfile.user_id == user_id
        ).scalar()
        
        # 平均 GEO 得分
        avg_geo = self.db.query(
            func.avg(CompetitorProfile.geo_score)
        ).filter(
            CompetitorProfile.user_id == user_id
        ).scalar()
        
        return {
            "total_competitors": total,
            "avg_seo_score": float(avg_seo) if avg_seo else 0,
            "avg_geo_score": float(avg_geo) if avg_geo else 0
        }


class CompetitorProfile:
    """竞争对手档案模型（简化版）"""
    
    def __init__(self, **kwargs):
        self.id = kwargs.get("id")
        self.user_id = kwargs.get("user_id")
        self.domain = kwargs.get("domain", "")
        self.seo_score = kwargs.get("seo_score", 0)
        self.geo_score = kwargs.get("geo_score", 0)
        self.backlink_count = kwargs.get("backlink_count", 0)
        self.domain_authority = kwargs.get("domain_authority", 0)
        self.notes = kwargs.get("notes")
        self.first_analyzed_at = kwargs.get("first_analyzed_at")
        self.last_analyzed_at = kwargs.get("last_analyzed_at")
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "domain": self.domain,
            "seo_score": self.seo_score,
            "geo_score": self.geo_score,
            "backlink_count": self.backlink_count,
            "domain_authority": self.domain_authority,
            "notes": self.notes,
            "first_analyzed_at": self.first_analyzed_at.isoformat() if self.first_analyzed_at else None,
            "last_analyzed_at": self.last_analyzed_at.isoformat() if self.last_analyzed_at else None
        }
