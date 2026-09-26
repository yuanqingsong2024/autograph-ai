"""
SEO 仪表盘 API
提供 SEO 整体数据概览

无真实数据时返回空态（alerts=[] / competitors=0 / distribution=[]），
禁止返回「竞品A」等样例 JSON。
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse
from backend.models.db_models import GeneratedContent, CompetitorProfile, OptimizationHistoryModel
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


def _content_seo_score(content) -> Optional[float]:
    """GeneratedContent 可能尚无 seo_score 列；安全读取。"""
    raw = getattr(content, "seo_score", None)
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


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
    scores = [s for s in (_content_seo_score(c) for c in contents) if s is not None]
    # 若内容表无评分，回退优化历史 after_seo_score
    if not scores:
        hist = (
            db.query(OptimizationHistoryModel.after_seo_score)
            .filter(OptimizationHistoryModel.user_id == user_id)
            .all()
        )
        scores = [float(r[0] or 0) for r in hist if r[0] is not None]
    high = sum(s >= 80 for s in scores)
    medium = sum(60 <= s < 80 for s in scores)
    low = sum(s < 60 for s in scores)
    overview = SEOOverviewStats(
        total_content=len(contents),
        avg_seo_score=round(sum(scores) / len(scores), 1) if scores else 0.0,
        high_quality_count=high,
        medium_quality_count=medium,
        low_quality_count=low,
    )
    return BaseResponse(
        message="获取成功",
        data={
            "overview": overview.model_dump(),
            "trend": [],
            "top_keywords": [],
        },
    )


@router.get("/alerts", response_model=BaseResponse)
async def get_seo_alerts(
    limit: int = 10,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取 SEO 告警列表

    基于用户真实内容/优化历史生成；无数据时返回空列表。
    """
    user_id = current_user.get("id")
    alerts: List[dict] = []
    alert_id = 1

    contents = (
        db.query(GeneratedContent)
        .filter(GeneratedContent.user_id == user_id)
        .order_by(GeneratedContent.updated_at.desc())
        .limit(200)
        .all()
    )
    low_score_items = []
    for c in contents:
        score = _content_seo_score(c)
        if score is not None and score < 60:
            low_score_items.append(c)

    for c in low_score_items[: max(0, limit)]:
        alerts.append(
            {
                "id": alert_id,
                "type": "score_low",
                "severity": "high",
                "message": f"文章《{c.title or '未命名'}》SEO评分低于60分",
                "content_id": c.id,
                "content_title": c.title,
            }
        )
        alert_id += 1

    # 优化历史中 after < 60 且尚无内容告警时补充
    if len(alerts) < limit:
        hist_rows = (
            db.query(OptimizationHistoryModel)
            .filter(
                OptimizationHistoryModel.user_id == user_id,
                OptimizationHistoryModel.after_seo_score < 60,
            )
            .order_by(OptimizationHistoryModel.created_at.desc())
            .limit(limit - len(alerts))
            .all()
        )
        for h in hist_rows:
            alerts.append(
                {
                    "id": alert_id,
                    "type": "score_low",
                    "severity": "medium",
                    "message": f"近期优化结果 SEO 评分仍低于60分（内容ID={h.content_id or 'N/A'}）",
                    "content_id": h.content_id,
                    "content_title": None,
                }
            )
            alert_id += 1

    return BaseResponse(
        message="获取成功",
        data={"alerts": alerts[:limit]},
    )


@router.get("/competitor-overview", response_model=BaseResponse)
async def get_competitor_overview(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取竞品分析概览（来自 competitor_profiles；空库返回零值与 null）
    """
    user_id = current_user.get("id")
    competitors = (
        db.query(CompetitorProfile)
        .filter(CompetitorProfile.user_id == user_id)
        .all()
    )
    week_ago = datetime.utcnow() - timedelta(days=7)
    analyzed_this_week = sum(
        1
        for c in competitors
        if c.last_analyzed_at and c.last_analyzed_at >= week_ago
    )
    authorities = [float(c.domain_authority or 0) for c in competitors]
    avg_da = round(sum(authorities) / len(authorities), 1) if authorities else 0.0

    top_competitor = None
    if competitors:
        top = max(competitors, key=lambda c: float(c.domain_authority or 0))
        top_competitor = {
            "name": top.domain,
            "url": f"https://{top.domain}" if top.domain and "://" not in top.domain else top.domain,
            "domain_authority": float(top.domain_authority or 0),
            "backlinks": int(top.backlink_count or 0),
        }

    return BaseResponse(
        message="获取成功",
        data={
            "total_competitors": len(competitors),
            "analyzed_this_week": analyzed_this_week,
            "avg_domain_authority": avg_da,
            "top_competitor": top_competitor,
        },
    )


@router.get("/score-distribution", response_model=BaseResponse)
async def get_score_distribution(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取 SEO 评分分布；无评分数据时 distribution=[]。
    """
    user_id = current_user.get("id")
    ranges = [
        ("90-100", 90, 100.01),
        ("80-89", 80, 90),
        ("70-79", 70, 80),
        ("60-69", 60, 70),
        ("50-59", 50, 60),
        ("0-49", 0, 50),
    ]

    contents = db.query(GeneratedContent).filter(GeneratedContent.user_id == user_id).all()
    scores = [s for s in (_content_seo_score(c) for c in contents) if s is not None]
    if not scores:
        hist = (
            db.query(OptimizationHistoryModel.after_seo_score)
            .filter(OptimizationHistoryModel.user_id == user_id)
            .all()
        )
        scores = [float(r[0]) for r in hist if r[0] is not None]

    if not scores:
        return BaseResponse(message="获取成功", data={"distribution": []})

    total = len(scores)
    distribution = []
    for label, lo, hi in ranges:
        count = sum(1 for s in scores if lo <= s < hi)
        distribution.append(
            {
                "range": label,
                "count": count,
                "percentage": round(count * 100.0 / total, 1) if total else 0.0,
            }
        )

    return BaseResponse(message="获取成功", data={"distribution": distribution})
