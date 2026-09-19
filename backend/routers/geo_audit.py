"""
网站 GEO 审计 API 路由

提供网站级 GEO 批量审计、引用检测、竞品对比等功能。
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.models.schemas import BaseResponse

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from backend.services.website_geo_audit_service import WebsiteGEOAuditService
    from backend.services.geo_optimizer_engine import GEOOptimizerEngine
    from backend.services.ai_citation_detector import AICitationDetector, detect_content_citations
    from backend.services.competitor_geo_monitor import CompetitorGEOMonitor
except ImportError:
    from services.website_geo_audit_service import WebsiteGEOAuditService
    from services.geo_optimizer_engine import GEOOptimizerEngine
    from services.ai_citation_detector import AICitationDetector, detect_content_citations
    from services.competitor_geo_monitor import CompetitorGEOMonitor

router = APIRouter(prefix="/api/v1/geo-audit", tags=["GEO 审计"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class WebsiteAuditRequest(BaseModel):
    """网站 GEO 审计请求"""
    url: str = Field(..., description="网站 URL")
    max_pages: int = Field(default=50, ge=1, le=500, description="最大页面数")
    content_type: str = Field(default="article", description="内容类型")
    target_platforms: Optional[List[str]] = Field(
        None,
        description="目标平台列表"
    )


class ContentOptimizeRequest(BaseModel):
    """内容优化请求"""
    content: str = Field(..., description="待优化内容")
    target_platforms: Optional[List[str]] = Field(None, description="目标平台")


class CitationCheckRequest(BaseModel):
    """引用检测请求"""
    content: str = Field(..., description="待检测内容")
    url: Optional[str] = Field(None, description="内容来源 URL")
    platforms: Optional[List[str]] = Field(None, description="检测平台")


class CompetitorCompareRequest(BaseModel):
    """竞品对比请求"""
    your_url: str = Field(..., description="你的网站 URL")
    competitor_urls: List[str] = Field(..., description="竞争对手 URLs")
    max_pages: int = Field(default=30, ge=1, le=200, description="每个站点最大页面数")


# =============================================================================
# API 端点
# =============================================================================

@router.post("/website", response_model=dict)
async def audit_website_geo(
    request: WebsiteAuditRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    网站 GEO 批量审计

    对整个网站进行系统化的 GEO 分析，生成完整的审计报告。

    - **url**: 网站 URL
    - **max_pages**: 最大审计页面数（默认 50）
    - **content_type**: 内容类型（默认 article）
    - **target_platforms**: 目标平台列表（可选）

    返回：
    - **summary**: 审计摘要（GEO 分数、各维度得分、问题统计）
    - **common_issues**: 常见问题汇总
    - **top_issues**: 问题最多的页面
    - **prioritized_suggestions**: 优先级排序的优化建议
    - **platform_recommendations**: 平台适配建议
    - **pages**: 各页面详细分析
    """
    try:
        service = WebsiteGEOAuditService()
        report = await service.audit_website(
            url=request.url,
            max_pages=request.max_pages,
            content_type=request.content_type,
            target_platforms=request.target_platforms
        )

        return {
            "success": True,
            "data": service.report_to_dict(report)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"网站审计失败: {str(e)}")


@router.post("/optimize", response_model=dict)
async def generate_optimization_suggestions(
    request: ContentOptimizeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    生成 GEO 优化建议

    基于内容分析结果，生成具体、可执行的优化建议。

    - **content**: 待优化内容
    - **target_platforms**: 目标平台列表（可选）

    返回：
    - **suggestions**: 优化建议列表（按优先级排序）
    - **content_outline**: 建议的内容大纲
    """
    try:
        from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer

        # 分析内容
        analyzer = GEOAnalyzer()
        geo_result = analyzer.analyze(
            content=request.content,
            content_type="article"
        )

        # 生成优化建议
        engine = GEOOptimizerEngine()
        suggestions = engine.generate_suggestions(
            geo_result=geo_result,
            target_platforms=request.target_platforms
        )

        # 生成内容大纲
        content_outline = engine.generate_content_outline(
            target_platforms=request.target_platforms or ["doubao", "chatgpt"],
            content_topic="内容优化",
            word_count=len(request.content)
        )

        return {
            "success": True,
            "data": {
                "original_score": geo_result.get("score", 0),
                "grade": geo_result.get("grade", "F"),
                "dimension_scores": {
                    "entity": geo_result.get("entity_score", {}).get("score", 0),
                    "citation": geo_result.get("citation_score", {}).get("score", 0),
                    "structure": geo_result.get("structure_score", {}).get("score", 0),
                    "readability": geo_result.get("readability_score", {}).get("score", 0),
                },
                "suggestions": [
                    {
                        "priority": s.priority.value,
                        "category": s.category.value,
                        "title": s.title,
                        "description": s.description,
                        "current_issue": s.current_issue,
                        "recommended_action": s.recommended_action,
                        "example_before": s.example_before,
                        "example_after": s.example_after,
                        "estimated_impact": s.estimated_impact,
                        "effort": s.effort,
                    }
                    for s in suggestions
                ],
                "content_outline": content_outline,
                "suggestions_markdown": engine.suggestions_to_markdown(suggestions)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成优化建议失败: {str(e)}")


@router.post("/citations", response_model=dict)
async def check_ai_citations(
    request: CitationCheckRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    检测 AI 平台引用

    检测内容是否被各大 AI 平台引用或提及。

    - **content**: 待检测内容
    - **url**: 内容来源 URL（可选）
    - **platforms**: 检测平台列表（可选）

    返回：
    - **summary**: 检测摘要
    - **results**: 各平台检测结果
    - **recommendations**: 提升引用率的建议
    """
    try:
        results = await detect_content_citations(
            content=request.content,
            url=request.url,
            platforms=request.platforms
        )

        return {
            "success": True,
            "data": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"检测引用失败: {str(e)}")


@router.post("/competitor-compare", response_model=dict)
async def compare_with_competitors(
    request: CompetitorCompareRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    竞品 GEO 对比

    对比你和竞争对手的 GEO 表现，发现内容差距和市场机会。

    - **your_url**: 你的网站 URL
    - **competitor_urls**: 竞争对手 URLs
    - **max_pages**: 每个站点最大页面数

    返回：
    - **comparison_summary**: 对比摘要
    - **content_gaps**: 内容差距
    - **opportunities**: 市场机会
    - **recommendations**: 优化建议
    """
    try:
        monitor = CompetitorGEOMonitor()
        result = await monitor.compare_with_competitors(
            your_url=request.your_url,
            competitor_urls=request.competitor_urls,
            max_pages_per_site=request.max_pages
        )

        return {
            "success": True,
            "data": {
                "your_site": {
                    "url": result.your_site.url,
                    "domain": result.your_site.domain,
                    "geo_score": result.your_site.geo_score,
                    "top_pages": result.your_site.top_pages
                },
                "competitors": [
                    {
                        "url": c.url,
                        "domain": c.domain,
                        "geo_score": c.geo_score,
                        "top_pages": c.top_pages
                    }
                    for c in result.competitors
                ],
                "comparison_summary": result.comparison_summary,
                "content_gaps": result.content_gaps,
                "opportunities": result.opportunities,
                "recommendations": result.recommendations
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"竞品对比失败: {str(e)}")


@router.post("/quick-compare", response_model=dict)
async def quick_competitor_compare(
    your_url: str = Query(..., description="你的网站 URL"),
    competitor_url: str = Query(..., description="竞争对手 URL"),
    current_user: dict = Depends(get_current_user)
):
    """
    快速竞品对比（简化版）

    快速对比两个网站的 GEO 表现。
    """
    try:
        from backend.services.competitor_geo_monitor import quick_geo_comparison

        result = await quick_geo_comparison(your_url, competitor_url)

        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"快速对比失败: {str(e)}")


@router.get("/platforms", response_model=BaseResponse)
async def get_supported_platforms(
    current_user: dict = Depends(get_current_user)
):
    """
    获取支持的 GEO 分析平台

    返回所有支持的 AI 平台及其配置信息。
    """
    from backend.routers.geo import list_platforms
    from fastapi import Request

    # 直接调用 geo.py 中的函数
    request = Request
    result = await list_platforms(current_user)
    return result


@router.get("/content-types", response_model=dict)
async def get_content_types(
    current_user: dict = Depends(get_current_user)
):
    """
    获取支持的内容类型

    返回所有支持的内容类型及其权重配置。
    """
    try:
        from autograph_content_sdk.analyzers.geo_config import ContentTypeConfig

        content_types = ContentTypeConfig.get_content_types()

        return {
            "success": True,
            "data": {
                "content_types": content_types,
                "total": len(content_types)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取内容类型失败: {str(e)}")
