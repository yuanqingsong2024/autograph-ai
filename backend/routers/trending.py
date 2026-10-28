"""
热门话题 API 路由

提供热门话题数据的 RESTful API 接口

集成多数据源：
- Google Trends: 搜索趋势
- Reddit RSS: 社区讨论
- 微博热搜: 微博热点
- 知乎热榜: 知乎热门
"""
import logging
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Query, HTTPException, Depends
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.services.collectors.unified_trending_adapter import (
        get_unified_adapter,
        init_unified_adapter,
        DataSource,
        TrendingTopic as AdapterTopic,
    )
    from backend.services.hot_topic_analysis_service import (
        get_hot_topic_analysis_service,
        HotTopicAnalysisResponse,
    )
except ImportError:
    from middleware.auth_middleware import get_current_user
    from backend.services.collectors.unified_trending_adapter import (
        get_unified_adapter,
        init_unified_adapter,
        DataSource,
        TrendingTopic as AdapterTopic,
    )
    from backend.services.hot_topic_analysis_service import (
        get_hot_topic_analysis_service,
        HotTopicAnalysisResponse,
    )

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trending", tags=["热门话题"])


# ==================== 数据模型 ====================

class TrendingTopicResponse(BaseModel):
    """热门话题响应模型"""
    id: str
    title: str
    source: str
    platform: str
    url: str
    rank: int
    score: int = 0
    heat_index: int = 0
    description: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    published_at: Optional[str] = None


class TrendingTopicsData(BaseModel):
    """热门话题数据"""
    topics: List[TrendingTopicResponse]
    total: int
    last_updated: str
    sources: List[str]
    source: Optional[str] = None


class TrendingTopicsResponse(BaseModel):
    """热门话题 API 响应"""
    status: str
    data: TrendingTopicsData
    message: Optional[str] = None


class SourceStatus(BaseModel):
    """数据源状态"""
    source: str
    enabled: bool
    count: int = 0


class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    status: str
    sources: List[SourceStatus]
    last_check: str


class HotTopicAnalysisRequest(BaseModel):
    """热门话题 AI 分析请求"""
    topics: List[TrendingTopicResponse] = Field(..., max_length=20)
    model: Optional[str] = Field(default=None, max_length=100)


class KeywordTrendsRequest(BaseModel):
    """关键词趋势请求"""
    keyword: str
    limit: int = Field(default=10, ge=1, le=50)


# ==================== API 路由 ====================

@router.get("/topics", response_model=TrendingTopicsResponse)
async def get_trending_topics(
    source: Optional[str] = Query(
        None,
        description="数据源: google_trends, reddit, weibo, mixed（默认 mixed）"
    ),
    limit: int = Query(
        20,
        ge=1,
        le=100,
        description="返回数量，默认 20，最大 100"
    ),
    current_user: dict = Depends(get_current_user),
):
    """
    获取热门话题

    从多个数据源获取热门话题：
    - **google_trends**: Google 搜索趋势
    - **reddit**: Reddit 社区热门帖子
    - **weibo**: 微博热搜
    - **mixed**: 混合所有来源（默认）

    Returns:
        热门话题列表
    """
    try:
        adapter = get_unified_adapter()

        # 确定数据源
        if source == "mixed" or source is None:
            topics = await adapter.get_mixed_trending(limit=limit)
            sources = ["google_trends", "reddit", "weibo"]
        elif source == "google_trends":
            data = await adapter.get_all_trending([DataSource.GOOGLE_TRENDS], limit=limit)
            topics = data.get("google_trends", [])
            sources = ["google_trends"]
        elif source == "reddit":
            data = await adapter.get_all_trending([DataSource.REDDIT], limit=limit)
            topics = data.get("reddit", [])
            sources = ["reddit"]
        elif source == "weibo":
            data = await adapter.get_all_trending([DataSource.WEIBO], limit=limit)
            topics = data.get("weibo", [])
            sources = ["weibo"]
        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的数据源: {source}"
            )

        # 转换为响应模型
        topic_responses = [
            TrendingTopicResponse(
                id=t.id,
                title=t.title,
                source=t.source.value,
                platform=t.platform,
                url=t.url,
                rank=t.rank,
                score=t.score,
                heat_index=t.heat_index,
                description=t.description,
                tags=t.tags or [],
                published_at=t.published_at.isoformat() if t.published_at else None,
            )
            for t in topics
        ]

        return TrendingTopicsResponse(
            status="success",
            data=TrendingTopicsData(
                topics=topic_responses,
                total=len(topic_responses),
                last_updated=datetime.now().isoformat(),
                sources=sources,
                source=source or "mixed",
            ),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取热门话题失败: {e}")
        return TrendingTopicsResponse(
            status="error",
            data=TrendingTopicsData(
                topics=[],
                total=0,
                last_updated=datetime.now().isoformat(),
                sources=[],
            ),
            message=str(e),
        )


@router.get("/sources", response_model=List[SourceStatus])
async def get_available_sources(current_user: dict = Depends(get_current_user)):
    """
    获取可用的数据源

    Returns:
        数据源列表及状态
    """
    adapter = get_unified_adapter()

    sources = [
        SourceStatus(
            source="google_trends",
            enabled=adapter.google_adapter.initialized,
            count=0,
        ),
        SourceStatus(
            source="reddit",
            enabled=adapter.reddit_adapter.initialized,
            count=0,
        ),
        SourceStatus(
            source="weibo",
            enabled=adapter.weibo_adapter.initialized,
            count=0,
        ),
    ]

    return sources


@router.get("/health", response_model=HealthCheckResponse)
async def health_check(current_user: dict = Depends(get_current_user)):
    """
    健康检查

    检查所有数据源状态

    Returns:
        健康状态
    """
    adapter = get_unified_adapter()

    sources = [
        SourceStatus(
            source="google_trends",
            enabled=adapter.google_adapter.initialized,
        ),
        SourceStatus(
            source="reddit",
            enabled=adapter.reddit_adapter.initialized,
        ),
        SourceStatus(
            source="weibo",
            enabled=adapter.weibo_adapter.initialized,
        ),
    ]

    return HealthCheckResponse(
        status="healthy" if any(s.enabled for s in sources) else "degraded",
        sources=sources,
        last_check=datetime.now().isoformat(),
    )


@router.post("/analyze", response_model=dict)
async def analyze_topics(
    request: HotTopicAnalysisRequest,
    service: "HotTopicAnalysisService" = Depends(get_hot_topic_analysis_service),
    current_user: dict = Depends(get_current_user),
):
    """
    AI 分析热门话题

    使用 AI 分析选定的热门话题，生成内容创作建议

    Returns:
        分析结果
    """
    try:
        topics = [
            {"title": t.title, "url": t.url, "platform": t.platform}
            for t in request.topics
        ]
        result = await service.analyze_topics(topics, model=request.model)
        return {"status": "success", "data": result}
    except Exception as e:
        logger.error(f"话题分析失败: {e}")
        return {"status": "error", "message": str(e)}


@router.post("/refresh")
async def refresh_trending_topics(
    platform: Optional[str] = Query(None, description="指定平台刷新，为空则全部"),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    """
    手动刷新热门话题

    立即从所有数据源获取最新热门话题并返回（同步刷新）
    """
    try:
        adapter = get_unified_adapter()
        if platform == "weibo":
            data = await adapter.get_all_trending([DataSource.WEIBO], limit=limit)
            topics = data.get("weibo", [])
        elif platform == "google_trends":
            data = await adapter.get_all_trending([DataSource.GOOGLE_TRENDS], limit=limit)
            topics = data.get("google_trends", [])
        elif platform == "reddit":
            data = await adapter.get_all_trending([DataSource.REDDIT], limit=limit)
            topics = data.get("reddit", [])
        else:
            topics = await adapter.get_mixed_trending(limit=limit)

        return {
            "status": "success",
            "message": f"刷新完成，获取 {len(topics)} 个话题",
            "data": {"count": len(topics), "platform": platform or "mixed"},
        }
    except Exception as e:
        logger.error(f"刷新热门话题失败: {e}")
        return {"status": "error", "message": str(e)}


@router.get("/trends/{keyword}")
async def get_keyword_trends(keyword: str, limit: int = Query(10, ge=1, le=50), current_user: dict = Depends(get_current_user)):
    """
    获取关键词相关趋势

    获取与指定关键词相关的趋势数据

    Returns:
        关键词趋势数据
    """
    try:
        adapter = get_unified_adapter()
        result = await adapter.get_trending_by_keyword(keyword, limit=limit)

        return {
            "status": "success",
            "data": result,
            "keyword": keyword,
        }
    except Exception as e:
        logger.error(f"获取关键词趋势失败: {e}")
        return {"status": "error", "message": str(e)}
