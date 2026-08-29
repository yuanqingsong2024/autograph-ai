"""
SEO 仪表盘 API
提供 SEO 整体数据概览
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, case

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse
from backend.models.db_models import GeneratedContent
from backend.core.database import get_db


router = APIRouter(prefix="/api/v1/seo/dashboard", tags=["SEO 仪表盘"])


class SEOOverviewStats(BaseModel):
    """SEO 概览统计"""
    total_content: int = 0
    avg_seo_score: float = 0.0
    high_quality_count: int = 0  # 80分以上
    medium_quality_count: int = 0  # 60-80分
    low_quality_count: int = 0  # 60分以下
    improved_this_week: int = 0
    declined_this_week: int = 0


class SEOScoreTrend(BaseModel):
    """SEO 评分趋势"""
    date: str
    avg_score: float
    content_count: int


class TopKeyword(BaseModel):
    """热门关键词"""
    keyword: str
    count: int
    avg_score: float


class SEOAlert(BaseModel):
    """SEO 告警"""
    id: int
    type: str  # score_low, no_keywords, etc.
    severity: str  # high, medium, low
    message: str
    content_id: Optional[int] = None
    content_title: Optional[str] = None


class CompetitorOverview(BaseModel):
    """竞品概览"""
    total_competitors: int
    analyzed_this_week: int
    avg_domain_authority: float
    top_competitor: Optional[dict] = None


@router.get("/overview", response_model=BaseResponse)
async def get_seo_overview(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取 SEO 概览统计
    
    返回整体 SEO 状况的关键指标
    """
    user_id = current_user.get("id")
    query = db.query(GeneratedContent).filter(GeneratedContent.user_id == user_id)
    contents = query.all()
    scores = [float(c.seo_score or 0) for c in contents]
    high = sum(s >= 80 for s in scores)
    medium = sum(60 <= s < 80 for s in scores)
    low = sum(s < 60 for s in scores)
    overview = SEOOverviewStats(total_content=len(contents), avg_seo_score=round(sum(scores) / len(scores), 1) if scores else 0, high_quality_count=high, medium_quality_count=medium, low_quality_count=low)
    return BaseResponse(
        message="获取成功",
        data={
            "overview": overview.model_dump(),
            "trend": [],
            "top_keywords": [],
        }
    )


@router.get("/alerts", response_model=BaseResponse)
async def get_seo_alerts(
    limit: int = 10,
    current_user: dict = Depends(get_current_user)
):
    """
    获取 SEO 告警列表
    
    返回需要关注的 SEO 问题
    """
    # TODO: 从数据库获取真实告警
    return BaseResponse(
        message="获取成功",
        data={
            "alerts": [
                {
                    "id": 1,
                    "type": "score_low",
                    "severity": "high",
                    "message": "文章《XX指南》SEO评分低于60分",
                    "content_id": 101,
                    "content_title": "XX指南",
                },
                {
                    "id": 2,
                    "type": "no_keywords",
                    "severity": "medium",
                    "message": "3篇文章未设置关键词",
                    "content_id": None,
                    "content_title": None,
                },
                {
                    "id": 3,
                    "type": "keyword_stuffed",
                    "severity": "low",
                    "message": "2篇文章关键词密度过高",
                    "content_id": None,
                    "content_title": None,
                },
            ]
        }
    )


@router.get("/competitor-overview", response_model=BaseResponse)
async def get_competitor_overview(
    current_user: dict = Depends(get_current_user)
):
    """
    获取竞品分析概览
    """
    # TODO: 从数据库获取真实竞品数据
    return BaseResponse(
        message="获取成功",
        data={
            "total_competitors": 5,
            "analyzed_this_week": 3,
            "avg_domain_authority": 45.2,
            "top_competitor": {
                "name": "竞品A",
                "url": "https://example.com",
                "domain_authority": 72.5,
                "backlinks": 12500,
            }
        }
    )


@router.get("/score-distribution", response_model=BaseResponse)
async def get_score_distribution(
    current_user: dict = Depends(get_current_user)
):
    """
    获取 SEO 评分分布
    """
    # TODO: 从数据库获取真实数据
    return BaseResponse(
        message="获取成功",
        data={
            "distribution": [
                {"range": "90-100", "count": 12, "percentage": 7.7},
                {"range": "80-89", "count": 33, "percentage": 21.2},
                {"range": "70-79", "count": 48, "percentage": 30.8},
                {"range": "60-69", "count": 35, "percentage": 22.4},
                {"range": "50-59", "count": 18, "percentage": 11.5},
                {"range": "0-49", "count": 10, "percentage": 6.4},
            ]
        }
    )
