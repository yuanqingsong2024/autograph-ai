"""
竞争对手分析 API 路由

提供竞争对手发现、对比分析、内容差距识别等功能。
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.core.database import get_db
except ImportError:
    from middleware.auth_middleware import get_current_user
    from backend.core.database import get_db

try:
    from backend.services.competitor_analysis_service import CompetitorAnalysisService
except ImportError:
    from backend.services.competitor_analysis_service import CompetitorAnalysisService

router = APIRouter(prefix="/api/v1/competitors", tags=["竞争对手分析"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class DiscoverCompetitorsRequest(BaseModel):
    """竞争对手发现请求"""
    url: str = Field(..., description="目标网站 URL")
    keywords: List[str] = Field(..., description="核心关键词列表", max_length=20)
    max_competitors: int = Field(default=10, ge=1, le=50, description="最大竞争对手数量")


class CompareSitesRequest(BaseModel):
    """网站对比请求"""
    target_url: str = Field(..., description="目标网站 URL")
    competitor_urls: List[str] = Field(..., description="竞争对手 URL 列表", max_length=10)


class ContentGapRequest(BaseModel):
    """内容差距分析请求"""
    target_url: str = Field(..., description="目标网站 URL")
    competitor_urls: List[str] = Field(..., description="竞争对手 URL 列表", max_length=10)


class BacklinkAnalysisRequest(BaseModel):
    """反向链接分析请求"""
    url: str = Field(..., description="要分析的 URL")


# =============================================================================
# API 端点
# =============================================================================

@router.post("/discover", response_model=dict)
async def discover_competitors(
    request: DiscoverCompetitorsRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    发现竞争对手

    基于关键词搜索结果发现竞争对手网站。

    - **url**: 目标网站 URL
    - **keywords**: 核心关键词列表
    - **max_competitors**: 最大竞争对手数量
    """
    service = CompetitorAnalysisService()
    result = await service.discover_competitors(
        url=request.url,
        keywords=request.keywords,
        max_competitors=request.max_competitors
    )

    return {
        "success": True,
        "data": result
    }


@router.post("/compare", response_model=dict)
async def compare_sites(
    request: CompareSitesRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    网站对比分析

    对比目标网站与竞争对手的各项 SEO/GEO 指标。

    - **target_url**: 目标网站 URL
    - **competitor_urls**: 竞争对手 URL 列表
    """
    service = CompetitorAnalysisService()
    result = await service.compare_sites(
        target_url=request.target_url,
        competitor_urls=request.competitor_urls
    )

    return {
        "success": True,
        "data": result
    }


@router.post("/content-gaps", response_model=dict)
async def find_content_gaps(
    request: ContentGapRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    内容差距分析

    发现竞争对手有但目标网站没有覆盖的关键词/主题。

    - **target_url**: 目标网站 URL
    - **competitor_urls**: 竞争对手 URL 列表
    """
    service = CompetitorAnalysisService()
    result = await service.find_content_gaps(
        target_url=request.target_url,
        competitor_urls=request.competitor_urls
    )

    return {
        "success": True,
        "data": result
    }


@router.post("/backlinks", response_model=dict)
async def analyze_backlinks(
    request: BacklinkAnalysisRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    反向链接分析

    分析网站的外链情况。
    注意：完整的反向链接分析需要第三方 API（如 Ahrefs、Moz、SEMrush）。

    - **url**: 要分析的 URL
    """
    service = CompetitorAnalysisService()
    result = await service.analyze_backlinks(url=request.url)

    return {
        "success": True,
        "data": result
    }


@router.get("/quick-check", response_model=dict)
async def quick_competitor_check(
    url: str = Query(..., description="目标网站 URL"),
    competitor_url: str = Query(..., description="竞争对手 URL"),
    current_user: dict = Depends(get_current_user)
):
    """
    快速竞争对手对比

    快速对比两个网站的 SEO 基本指标。

    - **url**: 目标网站 URL
    - **competitor_url**: 竞争对手 URL
    """
    service = CompetitorAnalysisService()
    result = await service.compare_sites(
        target_url=url,
        competitor_urls=[competitor_url]
    )

    # 简化返回
    if result.get("competitors"):
        comp = result["competitors"][0]
        return {
            "success": True,
            "data": {
                "target": {
                    "url": result["target"]["url"],
                    "seo_score": result["target"]["seo_score"],
                    "geo_score": result["target"]["geo_score"],
                },
                "competitor": {
                    "url": comp["url"],
                    "seo_score": comp["analysis"]["seo_score"],
                    "geo_score": comp["analysis"]["geo_score"],
                },
                "gaps": result.get("gaps", [])[:3],
            }
        }

    return {
        "success": False,
        "message": "无法获取分析结果"
    }
