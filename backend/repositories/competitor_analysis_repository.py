#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竞争对手分析 Repository

提供竞争对手分析相关的数据访问操作。
"""
import json
from datetime import datetime
from typing import List, Optional, Dict, Any, NamedTuple
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, or_

try:
    from backend.repositories.base import BaseRepository
except ImportError:
    from repositories.base import BaseRepository

# 从 db_models 导入 ORM 模型
from backend.models.db_models import (
    CompetitorProfile,
    ComparisonRecord,
    ContentGapRecord,
)


class CompetitorUpsertOutcome(NamedTuple):
    """竞品写入结果：区分「新建 / 已存在未写入 / 已覆盖」。

    B-S4·N9 契约：HTTP 层必须能据此区分「已存在」与「新建」，
    「已添加/已更新」成功信号只在 created 或 updated 为真时产生。
    """

    competitor_id: int
    existed: bool
    created: bool
    updated: bool
    name: str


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
    
    def upsert_competitor(
        self,
        user_id: int,
        domain: str,
        name: Optional[str] = None,
        overwrite: bool = False,
    ) -> "CompetitorUpsertOutcome":
        """按 (user_id, domain) 新增或按需覆盖，返回可区分「新建 / 已存在 / 已更新」的结果。

        B-S4·N9：此前路由无条件调用 save_competitor（按 URL 静默合并）且恒返回
        「竞品添加成功」，前端无法区分「新建」与「已存在」，自定义名称也被丢弃。

        - 不存在 ⇒ 新建一行（含自定义名称），created=True
        - 已存在且 overwrite=False ⇒ **不写库**，existed=True（路由据此返回 409）
        - 已存在且 overwrite=True ⇒ 覆盖名称，updated=True（其它字段（评分/分析时间）不动）

        ⚠️ 覆盖只改名称，不刷新 last_analyzed_at —— 分析时间只能由分析流程写入，
        否则「最后分析时间」会被一次重命名污染。
        """
        cleaned_name = (name or "").strip() or None
        existing = self.db.query(CompetitorProfile).filter(
            and_(
                CompetitorProfile.user_id == user_id,
                CompetitorProfile.domain == domain,
            )
        ).first()

        if existing:
            if not overwrite:
                return CompetitorUpsertOutcome(
                    competitor_id=existing.id,
                    existed=True,
                    created=False,
                    updated=False,
                    name=existing.name or existing.domain,
                )
            if cleaned_name is not None:
                existing.name = cleaned_name
            self.db.commit()
            return CompetitorUpsertOutcome(
                competitor_id=existing.id,
                existed=True,
                created=False,
                updated=True,
                name=existing.name or existing.domain,
            )

        competitor = CompetitorProfile(
            user_id=user_id,
            domain=domain,
            name=cleaned_name,
            first_analyzed_at=datetime.now(),
        )
        self.db.add(competitor)
        self.db.commit()
        self.db.refresh(competitor)
        return CompetitorUpsertOutcome(
            competitor_id=competitor.id,
            existed=False,
            created=True,
            updated=False,
            name=competitor.name or competitor.domain,
        )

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
    
    def count_competitors(
        self,
        user_id: int,
        search: Optional[str] = None,
    ) -> int:
        """统计竞品总数（与 get_competitors 同一过滤口径，不受分页影响）。"""
        query = self.db.query(CompetitorProfile).filter(
            CompetitorProfile.user_id == user_id
        )
        if search:
            query = query.filter(CompetitorProfile.domain.like(f"%{search}%"))
        return query.count()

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
