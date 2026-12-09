"""
网站 GEO 审计 API 路由

提供网站级 GEO 批量审计、引用检测、竞品对比等功能。

F9: 新增修复清单 fix_list，删通用填充，计费。
F8: /citations 返回 410。
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.models.schemas import BaseResponse

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.middleware.quota_middleware import require_quota, QuotaInfo
except ImportError:
    from middleware.auth_middleware import get_current_user
    from middleware.quota_middleware import require_quota, QuotaInfo

try:
    from backend.services.quota_engine import QuotaFeature
    from backend.services.website_geo_audit_service import WebsiteGEOAuditService
    from backend.services.geo_optimizer_engine import GEOOptimizerEngine
    from backend.services.ai_citation_detector import AICitationDetector, detect_content_citations
    from backend.services.competitor_geo_monitor import CompetitorGEOMonitor
    from backend.services.geo_audit_fix_list import build_fix_list, compute_dimension_avgs, get_ranking_rule_description
except ImportError:
    from backend.services.quota_engine import QuotaFeature
    from backend.services.website_geo_audit_service import WebsiteGEOAuditService
    from backend.services.geo_optimizer_engine import GEOOptimizerEngine
    from backend.services.ai_citation_detector import AICitationDetector, detect_content_citations
    from backend.services.competitor_geo_monitor import CompetitorGEOMonitor
    from backend.services.geo_audit_fix_list import build_fix_list, compute_dimension_avgs, get_ranking_rule_description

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
    current_user: dict = Depends(get_current_user),
    # F9: 计费（固定 1 次，不按页数）
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.WEBSITE_AUDIT, amount=1)),
):
    """
    网站 GEO 批量审计（F9）

    对整个网站进行系统化的 GEO 分析，生成完整的审计报告。
    新增 fix_list 修复清单（替代 prioritized_suggestions/common_issues 的通用填充）。

    - **url**: 网站 URL
    - **max_pages**: 最大审计页面数（默认 50，上限 50）
    - **content_type**: 内容类型（默认 article）

    返回：
    - **summary**: 审计摘要
    - **fix_list**: 修复清单（真实建议，带证据页面）
    - **ranking_rule**: 排序规则说明
    - **pages**: 各页面详细分析
    """
    # F9: max_pages 上限降为 50
    if request.max_pages > 50:
        raise HTTPException(status_code=422, detail="max_pages 上限为 50")

    try:
        service = WebsiteGEOAuditService()
        report = await service.audit_website(
            url=request.url,
            max_pages=request.max_pages,
            content_type=request.content_type,
            target_platforms=request.target_platforms
        )

        # F9: 构建修复清单（替代通用填充）
        page_dicts = [
            {
                "url": p.url,
                "status": p.status,
                "geo_score": p.geo_score,
                "structure_score": p.structure_score,
                "citation_score": p.citation_score,
                "entity_score": p.entity_score,
                "readability_score": p.readability_score,
                "suggestions": p.suggestions,
            }
            for p in report.page_results
        ]

        dimension_avgs = compute_dimension_avgs(page_dicts)
        fix_list = build_fix_list(page_dicts, dimension_avgs)

        # 构建响应
        report_dict = service.report_to_dict(report)

        return {
            "success": True,
            "data": {
                "summary": {
                    "pages_analyzed": report.analyzed_pages,
                    "total_pages": report.total_pages,
                    "pages_failed": report.total_pages - report.analyzed_pages,
                    "avg_geo_score": round(report.overall_geo_score, 1),
                    "dimension_avgs": {
                        "structure": round(report.avg_structure_score, 1),
                        "answerability": round(report.avg_citation_score, 1),  # 用引用分代理可答性
                        "eeat": round(report.avg_entity_score, 1),  # 用实体分代理 E-E-A-T
                        "readability": round(report.avg_readability_score, 1),
                    },
                    # 严重问题数口径：fix_list 中 priority == "high" 的条目数
                    # （与 /report PDF 分支 issues_critical 同口径；非页面级 issue 统计）
                    "issues_summary": {
                        "critical": sum(1 for f in fix_list if f.get("priority") == "high"),
                    },
                },
                "fix_list": fix_list,
                "ranking_rule": get_ranking_rule_description(),
                # 兼容字段（由 fix_list 派生）
                "prioritized_suggestions": [],
                "common_issues": [],
                "pages": report_dict.get("page_results", []),
            }
        }
    except Exception as e:
        await quota.refund()
        raise HTTPException(status_code=500, detail=f"网站审计失败: {str(e)}")


@router.post("/report")
async def generate_audit_report(
    request: WebsiteAuditRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    生成 GEO 审计报告 PDF（F9）

    基于 /website 审计结果生成可下载的 PDF 报告。

    返回：PDF 文件流
    """
    from fastapi.responses import StreamingResponse
    from backend.services.website_geo_audit_service import WebsiteGEOAuditService
    from backend.services.report_export_service import export_to_pdf
    from backend.services.geo_audit_fix_list import build_fix_list, compute_dimension_avgs
    import io

    # 检查 max_pages 限制
    if request.max_pages > 50:
        raise HTTPException(status_code=422, detail="max_pages 上限为 50")

    try:
        service = WebsiteGEOAuditService()
        report = await service.audit_website(
            url=request.url,
            max_pages=request.max_pages,
            content_type=request.content_type,
            target_platforms=request.target_platforms
        )

        # 构建页面字典
        page_dicts = []
        for p in report.page_results:
            page_dicts.append({
                "url": p.url,
                "title": p.title,
                "geo_score": p.geo_score,
                "citation_score": p.citation_score,
                "entity_score": p.entity_score,
                "readability_score": p.readability_score,
                "suggestions": p.suggestions,
            })

        # 计算维度平均分和 fix_list
        dimension_avgs = compute_dimension_avgs(page_dicts)
        fix_list = build_fix_list(page_dicts, dimension_avgs)

        # 构建审计数据
        audit_data = {
            "url": request.url,
            "total_pages": report.total_pages,
            "analyzed_pages": report.analyzed_pages,
            "seo_score_avg": round(report.overall_geo_score * 0.3, 1),  # 估算
            "geo_score_avg": round(report.overall_geo_score, 1),
            "avg_structure_score": round(report.avg_structure_score, 1),
            "avg_citation_score": round(report.avg_citation_score, 1),
            "avg_entity_score": round(report.avg_entity_score, 1),
            "avg_readability_score": round(report.avg_readability_score, 1),
            "dimension_avgs": dimension_avgs,
            "fix_list": fix_list,
            "pages": page_dicts,
            # 估算问题数量
            "issues_critical": sum(1 for f in fix_list if f.get("priority") == "high"),
            "issues_warning": sum(1 for f in fix_list if f.get("priority") == "medium"),
            "issues_suggestion": sum(1 for f in fix_list if f.get("priority") == "low"),
        }

        # 生成 PDF
        pdf_bytes = export_to_pdf(audit_data)

        # 返回 PDF 流
        buffer = io.BytesIO(pdf_bytes)
        buffer.seek(0)

        filename = f"geo_audit_{request.url.replace('https://', '').replace('http://', '').replace('/', '_')[:50]}.pdf"

        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{filename}"
            }
        )
    except ImportError as e:
        raise HTTPException(
            status_code=503,
            detail=f"PDF 导出功能不可用: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"报告生成失败: {str(e)}"
        )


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
    AI 引用检测（已下线）

    F8: 此端点已废弃，返回 410 Gone。
    请使用 /geo/citation-tracker 的网页检索观察 + 人工验证。
    """
    # F8: 返回 410 Gone
    raise HTTPException(
        status_code=410,
        detail={
            "code": "ENDPOINT_RETIRED",
            "detail": "自动 AI 引用检测不可用：本系统不提供官方平台引用数据。"
                       "请使用 /geo/citation-tracker 的网页检索观察 + 人工验证。"
        }
    )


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
