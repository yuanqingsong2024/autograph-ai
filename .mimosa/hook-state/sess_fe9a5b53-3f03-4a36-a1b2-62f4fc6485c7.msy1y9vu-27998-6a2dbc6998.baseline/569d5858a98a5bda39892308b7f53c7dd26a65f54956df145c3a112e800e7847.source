#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
关键词研究 Repository

提供关键词研究相关的数据访问操作。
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
from backend.models.db_models import SavedKeyword


class KeywordResearchRepository:
    """
    关键词研究数据访问层
    
    提供关键词保存、分组、标签等数据访问操作。
    """
    
    def __init__(self, db: Session):
        """
        初始化 Repository
        
        Args:
            db: SQLAlchemy 会话
        """
        self.db = db
    
    # =========================================================================
    # 关键词保存相关操作
    # =========================================================================
    
    def save_keywords(
        self,
        user_id: int,
        project_id: Optional[int],
        keywords: List[Dict[str, Any]],
        tags: Optional[List[str]] = None,
        market: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        保存关键词到项目
        
        Args:
            user_id: 用户 ID
            project_id: 项目 ID
            keywords: 关键词列表
            tags: 标签列表
            market: 市场信息（location_code, location_name, language_code）
            
        Returns:
            保存结果
        """
        saved_count = 0
        saved_ids = []
        
        for kw_data in keywords:
            # 检查是否已存在
            existing = self.db.query(SavedKeyword).filter(
                and_(
                    SavedKeyword.user_id == user_id,
                    SavedKeyword.keyword == kw_data.get("keyword"),
                    SavedKeyword.project_id == project_id
                )
            ).first()
            
            if not existing:
                keyword = SavedKeyword(
                    user_id=user_id,
                    project_id=project_id,
                    keyword=kw_data.get("keyword", ""),
                    search_volume=kw_data.get("search_volume"),
                    difficulty=kw_data.get("difficulty"),
                    cpc=kw_data.get("cpc"),
                    competition=kw_data.get("competition"),
                    intent=kw_data.get("intent"),
                    tags=json.dumps(tags) if tags else None,
                    location_code=market.get("location_code") if market else None,
                    location_name=market.get("location_name") if market else None,
                    language_code=market.get("language_code") if market else None,
                )
                self.db.add(keyword)
                self.db.flush()
                saved_ids.append(keyword.id)
                saved_count += 1
        
        self.db.commit()
        
        return {
            "saved": saved_count,
            "saved_ids": saved_ids,
            "total": len(keywords)
        }
    
    def get_saved_keywords(
        self,
        user_id: int,
        project_id: Optional[int] = None,
        tags: Optional[List[str]] = None,
        search: Optional[str] = None,
        intent: Optional[str] = None,
        difficulty_min: Optional[float] = None,
        difficulty_max: Optional[float] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        获取保存的关键词列表
        
        Args:
            user_id: 用户 ID
            project_id: 项目 ID
            tags: 标签过滤
            search: 关键词搜索
            intent: 意图过滤
            difficulty_min: 难度最小值
            difficulty_max: 难度最大值
            limit: 返回数量限制
            offset: 偏移量
            
        Returns:
            关键词列表
        """
        query = self.db.query(SavedKeyword).filter(
            SavedKeyword.user_id == user_id
        )
        
        if project_id:
            query = query.filter(SavedKeyword.project_id == project_id)
        
        if search:
            query = query.filter(SavedKeyword.keyword.like(f"%{search}%"))
        
        if intent:
            query = query.filter(SavedKeyword.intent == intent)
        
        if difficulty_min is not None:
            query = query.filter(SavedKeyword.difficulty >= difficulty_min)
        
        if difficulty_max is not None:
            query = query.filter(SavedKeyword.difficulty <= difficulty_max)
        
        keywords = query.order_by(
            desc(SavedKeyword.created_at)
        ).offset(offset).limit(limit).all()
        
        return [kw.to_dict() for kw in keywords]
    
    def update_keyword_tags(
        self,
        keyword_id: int,
        user_id: int,
        tags: List[str]
    ) -> bool:
        """更新关键词标签"""
        keyword = self.db.query(SavedKeyword).filter(
            and_(
                SavedKeyword.id == keyword_id,
                SavedKeyword.user_id == user_id
            )
        ).first()
        
        if keyword:
            keyword.tags = json.dumps(tags)
            self.db.commit()
            return True
        return False
    
    def delete_keywords(
        self,
        keyword_ids: List[int],
        user_id: int
    ) -> int:
        """删除关键词"""
        count = self.db.query(SavedKeyword).filter(
            and_(
                SavedKeyword.id.in_(keyword_ids),
                SavedKeyword.user_id == user_id
            )
        ).delete(synchronize_session=False)
        self.db.commit()
        return count
    
    # =========================================================================
    # 统计和分析
    # =========================================================================
    
    def get_keyword_stats(
        self,
        user_id: int,
        project_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """获取关键词统计"""
        query = self.db.query(SavedKeyword).filter(
            SavedKeyword.user_id == user_id
        )
        
        if project_id:
            query = query.filter(SavedKeyword.project_id == project_id)
        
        total = query.count()
        
        # 按意图统计
        intent_stats = self.db.query(
            SavedKeyword.intent,
            func.count(SavedKeyword.id).label('count')
        ).filter(
            SavedKeyword.user_id == user_id,
            SavedKeyword.intent.isnot(None)
        ).group_by(SavedKeyword.intent).all()
        
        # 平均难度
        avg_difficulty = self.db.query(
            func.avg(SavedKeyword.difficulty)
        ).filter(
            SavedKeyword.user_id == user_id,
            SavedKeyword.difficulty.isnot(None)
        ).scalar()
        
        return {
            "total_keywords": total,
            "intent_distribution": {stat.intent: stat.count for stat in intent_stats},
            "avg_difficulty": float(avg_difficulty) if avg_difficulty else None
        }
    
    def get_keywords_by_tag(
        self,
        user_id: int,
        tag: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """按标签获取关键词"""
        keywords = self.db.query(SavedKeyword).filter(
            and_(
                SavedKeyword.user_id == user_id,
                SavedKeyword.tags.like(f"%\"{tag}\"%")
            )
        ).limit(limit).all()
        
        return [kw.to_dict() for kw in keywords]
    
    def get_all_tags(
        self,
        user_id: int,
        project_id: Optional[int] = None
    ) -> List[str]:
        """获取用户的所有标签"""
        query = self.db.query(SavedKeyword).filter(
            SavedKeyword.user_id == user_id,
            SavedKeyword.tags.isnot(None)
        )
        
        if project_id:
            query = query.filter(SavedKeyword.project_id == project_id)
        
        keywords = query.all()
        
        tags_set = set()
        for kw in keywords:
            if kw.tags:
                try:
                    tags_list = json.loads(kw.tags)
                    tags_set.update(tags_list)
                except:
                    pass
        
        return list(tags_set)


class SavedKeyword:
    """保存的关键词模型（简化版）"""
    
    def __init__(self, **kwargs):
        self.id = kwargs.get("id")
        self.user_id = kwargs.get("user_id")
        self.project_id = kwargs.get("project_id")
        self.keyword = kwargs.get("keyword", "")
        self.search_volume = kwargs.get("search_volume")
        self.difficulty = kwargs.get("difficulty")
        self.cpc = kwargs.get("cpc")
        self.competition = kwargs.get("competition")
        self.intent = kwargs.get("intent")
        self.tags = kwargs.get("tags")
        self.location_code = kwargs.get("location_code")
        self.location_name = kwargs.get("location_name")
        self.language_code = kwargs.get("language_code")
        self.created_at = kwargs.get("created_at", datetime.now())
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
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
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
