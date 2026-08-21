#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
引用追踪 Repository

提供 AI 引用追踪相关的数据访问操作。
"""
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, or_

try:
    from backend.models.db_models import CitationTrack, CitationHistory
except ImportError:
    from models.db_models import CitationTrack, CitationHistory


class CitationRepository:
    """
    引用追踪数据访问层
    
    提供 AI 引用追踪、扫描历史等数据访问操作。
    """
    
    def __init__(self, db: Session):
        """
        初始化 Repository
        
        Args:
            db: SQLAlchemy 会话
        """
        self.db = db
    
    # =========================================================================
    # 引用追踪
    # =========================================================================
    
    def create_citation_track(
        self,
        user_id: int,
        content_title: str,
        content_url: Optional[str] = None,
        platform: str = "chatgpt",
        tracking_keywords: Optional[List[str]] = None,
        notes: Optional[str] = None
    ) -> int:
        """
        创建引用追踪任务
        
        Args:
            user_id: 用户 ID
            content_title: 内容标题
            content_url: 内容 URL
            platform: AI 平台
            tracking_keywords: 追踪关键词
            notes: 备注
            
        Returns:
            追踪任务 ID
        """
        track = CitationTrack(
            user_id=user_id,
            content_title=content_title,
            content_url=content_url,
            platform=platform,
            tracking_keywords=json.dumps(tracking_keywords) if tracking_keywords else None,
            notes=notes,
            citation_status="pending",
            is_active=True
        )
        self.db.add(track)
        self.db.commit()
        self.db.refresh(track)
        return track.id
    
    def get_citation_tracks(
        self,
        user_id: int,
        platform: Optional[str] = None,
        status: Optional[str] = None,
        is_active: Optional[bool] = True,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        获取引用追踪列表
        
        Args:
            user_id: 用户 ID
            platform: 平台过滤
            status: 状态过滤
            is_active: 是否活跃
            limit: 返回数量
            offset: 偏移量
            
        Returns:
            追踪列表
        """
        query = self.db.query(CitationTrack).filter(
            CitationTrack.user_id == user_id
        )
        
        if platform:
            query = query.filter(CitationTrack.platform == platform)
        
        if status:
            query = query.filter(CitationTrack.citation_status == status)
        
        if is_active is not None:
            query = query.filter(CitationTrack.is_active == is_active)
        
        tracks = query.order_by(
            desc(CitationTrack.created_at)
        ).offset(offset).limit(limit).all()
        
        return [self._track_to_dict(t) for t in tracks]
    
    def update_citation_result(
        self,
        track_id: int,
        status: str,
        citation_url: Optional[str] = None,
        citation_snippet: Optional[str] = None,
        citation_position: Optional[int] = None,
        citation_relevance: Optional[float] = None,
        error_message: Optional[str] = None
    ) -> bool:
        """
        更新引用追踪结果
        
        Args:
            track_id: 追踪 ID
            status: 状态
            citation_url: 引用 URL
            citation_snippet: 引用片段
            citation_position: 引用位置
            citation_relevance: 相关性
            error_message: 错误信息
            
        Returns:
            是否更新成功
        """
        track = self.db.query(CitationTrack).filter(
            CitationTrack.id == track_id
        ).first()
        
        if not track:
            return False
        
        track.citation_status = status
        track.last_scan_at = datetime.now()
        
        if status == "cited":
            track.citation_url = citation_url
            track.citation_snippet = citation_snippet
            track.citation_position = citation_position
            track.citation_relevance = citation_relevance
            track.citation_count = (track.citation_count or 0) + 1
            if not track.first_cited_at:
                track.first_cited_at = datetime.now()
            track.last_cited_at = datetime.now()
        
        if error_message:
            track.scan_error = error_message
        
        self.db.commit()
        return True
    
    def delete_citation_track(
        self,
        track_id: int,
        user_id: int
    ) -> bool:
        """删除引用追踪"""
        track = self.db.query(CitationTrack).filter(
            and_(
                CitationTrack.id == track_id,
                CitationTrack.user_id == user_id
            )
        ).first()
        
        if track:
            track.is_active = False
            self.db.commit()
            return True
        return False
    
    # =========================================================================
    # 扫描历史
    # =========================================================================
    
    def save_scan_history(
        self,
        track_id: int,
        was_cited: bool,
        citation_url: Optional[str] = None,
        citation_snippet: Optional[str] = None,
        citation_position: Optional[int] = None,
        citation_relevance: Optional[float] = None,
        search_query: Optional[str] = None,
        platform: Optional[str] = None,
        error_message: Optional[str] = None
    ) -> int:
        """
        保存扫描历史
        
        Args:
            track_id: 追踪 ID
            was_cited: 是否被引用
            ... 其他参数
            
        Returns:
            历史记录 ID
        """
        history = CitationHistory(
            citation_track_id=track_id,
            was_cited=was_cited,
            citation_url=citation_url,
            citation_snippet=citation_snippet,
            citation_position=citation_position,
            citation_relevance=citation_relevance,
            search_query=search_query,
            platform=platform,
            error_message=error_message
        )
        self.db.add(history)
        self.db.commit()
        self.db.refresh(history)
        return history.id
    
    def get_scan_history(
        self,
        track_id: int,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        获取扫描历史
        
        Args:
            track_id: 追踪 ID
            limit: 返回数量
            
        Returns:
            历史记录列表
        """
        histories = self.db.query(CitationHistory).filter(
            CitationHistory.citation_track_id == track_id
        ).order_by(
            desc(CitationHistory.scanned_at)
        ).limit(limit).all()
        
        return [
            {
                "id": h.id,
                "was_cited": h.was_cited,
                "citation_url": h.citation_url,
                "citation_snippet": h.citation_snippet,
                "citation_position": h.citation_position,
                "citation_relevance": h.citation_relevance,
                "search_query": h.search_query,
                "platform": h.platform,
                "scanned_at": h.scanned_at.isoformat() if h.scanned_at else None
            }
            for h in histories
        ]
    
    # =========================================================================
    # 统计
    # =========================================================================
    
    def get_citation_stats(
        self,
        user_id: int,
        platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """获取引用统计"""
        query = self.db.query(CitationTrack).filter(
            CitationTrack.user_id == user_id,
            CitationTrack.is_active == True
        )
        
        if platform:
            query = query.filter(CitationTrack.platform == platform)
        
        total = query.count()
        
        # 被引用数
        cited = query.filter(
            CitationTrack.citation_status == "cited"
        ).count()
        
        # 平台分布
        platform_stats = self.db.query(
            CitationTrack.platform,
            func.count(CitationTrack.id).label('count')
        ).filter(
            CitationTrack.user_id == user_id,
            CitationTrack.is_active == True
        ).group_by(CitationTrack.platform).all()
        
        return {
            "total_tracks": total,
            "cited_count": cited,
            "not_cited_count": total - cited,
            "citation_rate": round(cited / total * 100, 2) if total > 0 else 0,
            "platform_distribution": {p.platform: p.count for p in platform_stats}
        }
    
    def get_recent_citations(
        self,
        user_id: int,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """获取最近的引用"""
        tracks = self.db.query(CitationTrack).filter(
            CitationTrack.user_id == user_id,
            CitationTrack.citation_status == "cited",
            CitationTrack.is_active == True
        ).order_by(
            desc(CitationTrack.last_cited_at)
        ).limit(limit).all()
        
        return [self._track_to_dict(t) for t in tracks]
    
    # =========================================================================
    # 辅助方法
    # =========================================================================
    
    def _track_to_dict(self, track: CitationTrack) -> Dict[str, Any]:
        """将追踪对象转换为字典"""
        return {
            "id": track.id,
            "content_title": track.content_title,
            "content_url": track.content_url,
            "platform": track.platform,
            "platform_name": track.platform_name,
            "citation_status": track.citation_status,
            "citation_url": track.citation_url,
            "citation_snippet": track.citation_snippet,
            "citation_position": track.citation_position,
            "citation_count": track.citation_count,
            "first_cited_at": track.first_cited_at.isoformat() if track.first_cited_at else None,
            "last_cited_at": track.last_cited_at.isoformat() if track.last_cited_at else None,
            "last_scan_at": track.last_scan_at.isoformat() if track.last_scan_at else None,
            "scan_error": track.scan_error,
            "created_at": track.created_at.isoformat() if track.created_at else None
        }
