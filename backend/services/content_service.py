#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容服务层

处理内容相关的业务逻辑
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database.models.content import GeneratedContent
from autograph_content_sdk import ContentStatsCalculator
from backend.models.schemas import (
    ContentStatsResponse, 
    ContentSaveRequest, 
    GeneratedContentResponse,
    GeneratedContentList
)


class ContentService:
    """内容服务类"""
    
    def __init__(self, db: Session):
        self.db = db
        self.stats_calculator = ContentStatsCalculator()
    
    async def analyze_content_stats(self, content: str, title: str = "", keywords: List[str] = None) -> ContentStatsResponse:
        """分析内容统计数据"""
        try:
            # 计算所有统计数据
            stats = self.stats_calculator.calculate_all_stats(content, title, keywords or [])
            
            return ContentStatsResponse(
                word_count=stats['word_count'],
                char_count=stats['char_count'],
                sentence_count=stats['sentence_count'],
                paragraph_count=stats['paragraph_count'],
                quality_score=stats['quality_score'],
                quality_details=stats['quality_details'],
                seo_score=stats['seo_score'],
                seo_details=stats['seo_details'],
                basic_stats=stats['basic_stats']
            )
        except Exception as e:
            # 返回默认值而不是抛出异常
            return ContentStatsResponse(
                word_count=len(content.split()) if content else 0,
                char_count=len(content) if content else 0,
                sentence_count=0,
                paragraph_count=0,
                quality_score=0.0,
                quality_details={},
                seo_score=0.0,
                seo_details={},
                basic_stats={}
            )
    
    async def save_generated_content(self, request: ContentSaveRequest, user_id: int = 1) -> GeneratedContentResponse:
        """保存生成的内容"""
        try:
            # 计算统计数据
            stats = self.stats_calculator.calculate_all_stats(
                request.content, 
                request.title, 
                request.keywords
            )
            
            # P1a 决策 18：新数据落组织归属（无组织 → 留 NULL，不猜测）
            from backend.models.db_models import User
            _u = self.db.query(User).filter(User.id == user_id).first()
            _org_id = _u.organization_id if _u else None

            # 创建数据库记录
            db_content = GeneratedContent(
                user_id=user_id,
                organization_id=_org_id,
                title=request.title,
                content=request.content,
                content_type=request.content_type,
                target_platform=request.target_platform,
                
                # 统计数据
                word_count=stats['word_count'],
                char_count=stats['char_count'],
                sentence_count=stats['sentence_count'],
                paragraph_count=stats['paragraph_count'],
                
                # 评分数据
                quality_score=stats['quality_score'],
                quality_details=stats['quality_details'],
                seo_score=stats['seo_score'],
                seo_details=stats['seo_details'],
                
                # 关键词
                keywords=request.keywords,
                extracted_keywords=stats['seo_details'].get('details', {}).get('primary_keywords', []),
                
                # 生成参数
                source_data_ids=request.source_data_ids,
                generation_params=request.generation_params,
                
                # 状态
                status='completed',
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(db_content)
            self.db.commit()
            self.db.refresh(db_content)
            
            # 转换为响应模型
            return self._convert_to_response(db_content, user_id)
            
        except Exception as e:
            self.db.rollback()
            raise Exception(f"保存内容失败: {str(e)}")
    
    async def get_content_list(self, page: int = 1, page_size: int = 20, user_id: int = 1) -> GeneratedContentList:
        """获取内容列表"""
        try:
            offset = (page - 1) * page_size
            
            # 查询总数
            total = self.db.query(GeneratedContent).filter(
                GeneratedContent.is_deleted == False
            ).count()
            
            # 查询数据
            contents = self.db.query(GeneratedContent).filter(
                GeneratedContent.is_deleted == False
            ).order_by(desc(GeneratedContent.created_at)).offset(offset).limit(page_size).all()
            
            # 转换为响应模型
            items = [self._convert_to_response(content, user_id) for content in contents]
            
            return GeneratedContentList(
                items=items,
                total=total,
                page=page,
                page_size=page_size
            )
            
        except Exception as e:
            raise Exception(f"获取内容列表失败: {str(e)}")
    
    async def get_content_by_id(self, content_id: int, user_id: int = 1) -> Optional[GeneratedContentResponse]:
        """根据ID获取内容"""
        try:
            content = self.db.query(GeneratedContent).filter(
                GeneratedContent.id == content_id,
                GeneratedContent.is_deleted == False
            ).first()
            
            if not content:
                return None
                
            return self._convert_to_response(content, user_id)
            
        except Exception as e:
            raise Exception(f"获取内容失败: {str(e)}")
    
    async def update_content_stats(self, content_id: int, content: str, title: str = "", keywords: List[str] = None) -> GeneratedContentResponse:
        """更新内容统计数据"""
        try:
            # 查找内容
            db_content = self.db.query(GeneratedContent).filter(
                GeneratedContent.id == content_id,
                GeneratedContent.is_deleted == False
            ).first()
            
            if not db_content:
                raise Exception(f"内容不存在: {content_id}")
            
            # 重新计算统计数据
            stats = self.stats_calculator.calculate_all_stats(content, title, keywords or [])
            
            # 更新数据库记录
            db_content.content = content
            if title:
                db_content.title = title
            
            db_content.word_count = stats['word_count']
            db_content.char_count = stats['char_count']
            db_content.sentence_count = stats['sentence_count']
            db_content.paragraph_count = stats['paragraph_count']
            db_content.quality_score = stats['quality_score']
            db_content.quality_details = stats['quality_details']
            db_content.seo_score = stats['seo_score']
            db_content.seo_details = stats['seo_details']
            
            if keywords:
                db_content.keywords = keywords
            db_content.extracted_keywords = stats['seo_details'].get('details', {}).get('primary_keywords', [])
            
            db_content.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(db_content)
            
            return self._convert_to_response(db_content, 1)
            
        except Exception as e:
            self.db.rollback()
            raise Exception(f"更新内容统计失败: {str(e)}")
    
    def _convert_to_response(self, db_content: GeneratedContent, user_id: int) -> GeneratedContentResponse:
        """转换数据库模型为响应模型"""
        return GeneratedContentResponse(
            id=db_content.id,
            user_id=user_id,
            title=db_content.title,
            content=db_content.content,
            summary=db_content.summary,
            content_type=db_content.content_type,
            platform=db_content.target_platform,
            status=db_content.status,
            
            # 统计数据
            word_count=db_content.word_count or 0,
            char_count=getattr(db_content, 'char_count', 0) or 0,
            sentence_count=getattr(db_content, 'sentence_count', 0) or 0,
            paragraph_count=getattr(db_content, 'paragraph_count', 0) or 0,
            
            # 评分数据
            quality_score=getattr(db_content, 'quality_score', 0.0) or 0.0,
            quality_details=getattr(db_content, 'quality_details', {}) or {},
            seo_score=db_content.seo_score or 0.0,
            seo_details=getattr(db_content, 'seo_details', {}) or {},
            
            # 关键词
            keywords=getattr(db_content, 'keywords', []) or [],
            extracted_keywords=getattr(db_content, 'extracted_keywords', []) or [],
            
            source_data_ids=str(db_content.source_data_ids) if db_content.source_data_ids else None,
            created_at=db_content.created_at,
            updated_at=db_content.updated_at
        )


class ContentRepository:
    """内容数据访问层"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_content(self, content_data: Dict[str, Any]) -> GeneratedContent:
        """创建内容记录"""
        # P1a 决策 18：若调用方未传 organization_id，尝试按 user 补查
        # （新数据不留 NULL，保证组织级过滤对新记录生效）
        if content_data.get("organization_id") is None:
            from backend.models.db_models import User
            _uid = content_data.get("user_id")
            if _uid:
                _u = self.db.query(User).filter(User.id == _uid).first()
                if _u and _u.organization_id is not None:
                    content_data = dict(content_data)
                    content_data["organization_id"] = _u.organization_id
        db_content = GeneratedContent(**content_data)
        self.db.add(db_content)
        self.db.commit()
        self.db.refresh(db_content)
        return db_content
    
    def get_content_by_id(self, content_id: int) -> Optional[GeneratedContent]:
        """根据ID获取内容"""
        return self.db.query(GeneratedContent).filter(
            GeneratedContent.id == content_id,
            GeneratedContent.is_deleted == False
        ).first()
    
    def get_content_list(self, page: int = 1, page_size: int = 20) -> tuple:
        """获取内容列表"""
        offset = (page - 1) * page_size
        
        total = self.db.query(GeneratedContent).filter(
            GeneratedContent.is_deleted == False
        ).count()
        
        contents = self.db.query(GeneratedContent).filter(
            GeneratedContent.is_deleted == False
        ).order_by(desc(GeneratedContent.created_at)).offset(offset).limit(page_size).all()
        
        return contents, total
    
    def update_content(self, content_id: int, update_data: Dict[str, Any]) -> Optional[GeneratedContent]:
        """更新内容"""
        db_content = self.get_content_by_id(content_id)
        if not db_content:
            return None
            
        for key, value in update_data.items():
            if hasattr(db_content, key):
                setattr(db_content, key, value)
        
        db_content.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(db_content)
        return db_content
    
    def delete_content(self, content_id: int) -> bool:
        """软删除内容"""
        db_content = self.get_content_by_id(content_id)
        if not db_content:
            return False
            
        db_content.is_deleted = True
        db_content.updated_at = datetime.utcnow()
        self.db.commit()
        return True