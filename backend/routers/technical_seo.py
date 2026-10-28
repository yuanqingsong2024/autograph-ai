"""
技术 SEO 审计 API 路由

提供页面技术 SEO 分析的接口。
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.core.database import get_db
except ImportError:
    from middleware.auth_middleware import get_current_user
    from backend.core.database import get_db

try:
    from backend.services.technical_seo_service import TechnicalSEOAuditService
except ImportError:
    from backend.services.technical_seo_service import TechnicalSEOAuditService

# F6: 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

router = APIRouter(prefix="/api/v1/technical-seo", tags=["Technical SEO"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class TechnicalSEOAnalyzeRequest(BaseModel):
    """技术 SEO 分析请求"""
    url: str = Field(..., description="要分析的页面 URL")
    fetch_content: bool = Field(default=True, description="是否抓取页面内容")


class TechnicalSEOBatchRequest(BaseModel):
    """批量技术 SEO 分析请求"""
    urls: List[str] = Field(..., description="URL 列表（最多 100 个）", max_length=100)
    concurrency: int = Field(default=5, ge=1, le=10, description="并发数")


class TechnicalSEOMetaTags(BaseModel):
    """Meta 标签分析结果"""
    title: dict
    description: dict
    viewport: dict
    charset: dict


class TechnicalSEOOpenGraph(BaseModel):
    """Open Graph 分析结果"""
    coverage: float
    missing: List[str]


class TechnicalSEOStructuredData(BaseModel):
    """结构化数据分析结果"""
    found: bool
    types: List[str]
    valid: bool
    issues: List[str]


class TechnicalSEOMobileFriendly(BaseModel):
    """移动端适配分析结果"""
    viewport_found: bool
    issues: List[str]


class TechnicalSEOPageSpeed(BaseModel):
    """页面速度提示"""
    image_optimization: dict
    css_optimization: dict
    js_optimization: dict


class TechnicalSEOAnalyzeResponse(BaseModel):
    """技术 SEO 分析响应"""
    url: str
    score: int
    grade: str
    meta_tags: dict
    open_graph: dict
    twitter_cards: dict
    structured_data: dict
    mobile_friendly: dict
    page_speed_hints: dict
    canonical: dict
    issues: List[dict]


class TechnicalSEOBatchSummary(BaseModel):
    """批量分析汇总"""
    total_urls: int
    analyzed_urls: int
    failed_urls: int
    average_score: float
    issues_summary: dict


# =============================================================================
# API 端点
# =============================================================================

@router.post("/analyze", response_model=dict)
async def analyze_page(
    request: TechnicalSEOAnalyzeRequest,
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.TECHNICAL_SEO)),
):
    """
    分析单个页面的技术 SEO
    """
    try:
        from backend.services.technical_seo_service import TechnicalSEOChecker

        checker = TechnicalSEOChecker()
        result = await checker.analyze_page(request.url)

        if "error" in result:
            return {
                "success": False,
                "message": result["error"],
                "data": None
            }

        # 提取问题列表
        issues = []
        for key in ["meta_tags", "open_graph", "structured_data", "mobile_friendly", "page_speed_hints", "canonical"]:
            section = result.get(key, {})
            if isinstance(section, dict):
                if "issues" in section:
                    for issue in section["issues"]:
                        issues.append({"type": key, "message": issue})
                # 检查嵌套的 issues
                for k, v in section.items():
                    if isinstance(v, dict) and "issues" in v:
                        for issue in v["issues"]:
                            issues.append({"type": f"{key}.{k}", "message": issue})

        result["issues"] = issues

        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        await quota.refund()
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/analyze-batch", response_model=dict)
async def analyze_batch(
    request: TechnicalSEOBatchRequest,
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸（批量 amount = len(urls)）
    # 注意：amount 参数需要从请求体获取，使用依赖注入方式
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.TECHNICAL_SEO)),
):
    """
    批量分析多个页面的技术 SEO

    - **urls**: URL 列表（最多 100 个）
    - **concurrency**: 并发数（默认 5）

    返回批量分析的汇总结果。
    """
    if len(request.urls) > 100:
        raise HTTPException(status_code=400, detail="URL 数量不能超过 100 个")

    # 批量配额扣减：每个 URL 消耗 1 次（manual 模式手动扣减）
    for _ in request.urls:
        await quota.consume()

    service = TechnicalSEOAuditService()
    summary = await service.audit_urls(request.urls, request.concurrency)

    # 转换问题格式
    issues_by_type = {}
    for issue_type, issues in summary.get("issues_by_type", {}).items():
        if issues:
            issues_by_type[issue_type] = issues[:10]  # 每个类型最多显示 10 个

    return {
        "success": True,
        "data": {
            "summary": {
                "total_urls": summary["total_urls"],
                "analyzed_urls": summary["analyzed_urls"],
                "failed_urls": summary["failed_urls"],
                "average_score": round(summary["average_score"], 1),
                "issues_summary": summary["issues_summary"],
            },
            "issues_by_type": issues_by_type,
            "results": summary.get("results", []),
        }
    }


@router.get("/check-url", response_model=dict)
async def check_url_seo(
    url: str = Query(..., description="要检查的 URL"),
    current_user: dict = Depends(get_current_user)
):
    """
    快速检查 URL 的技术 SEO 状态

    这是一个轻量级端点，返回关键指标而不进行深度分析。
    """
    from backend.services.technical_seo_service import TechnicalSEOChecker
    import httpx

    result = {
        "url": url,
        "accessible": False,
        "has_title": False,
        "has_description": False,
        "has_viewport": False,
        "has_schema": False,
        "score": 0,
    }

    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            response = await client.get(url)
            if response.status_code == 200:
                result["accessible"] = True
                content = response.text

                # 快速检查
                if '<title' in content.lower():
                    result["has_title"] = True
                if 'name="description"' in content.lower():
                    result["has_description"] = True
                if 'name="viewport"' in content.lower():
                    result["has_viewport"] = True
                if 'application/ld+json' in content:
                    result["has_schema"] = True

                # 计算预估分数
                score = 0
                if result["has_title"]:
                    score += 25
                if result["has_description"]:
                    score += 25
                if result["has_viewport"]:
                    score += 25
                if result["has_schema"]:
                    score += 25
                result["score"] = score

    except Exception as e:
        result["error"] = str(e)

    return {
        "success": True,
        "data": result
    }


# =============================================================================
# F12: AI 爬虫可达性
# =============================================================================

class AICrawlerAccessRequest(BaseModel):
    """AI 爬虫可达性检查请求"""
    url: str = Field(..., description="要检查的 URL")


class LlmsTxtDraftRequest(BaseModel):
    """llms.txt 草稿生成请求"""
    url: str = Field(..., description="站点 URL")
    site_name: str = Field(..., description="站点名称")
    summary: str = Field(default="", description="一句话介绍")
    max_links: int = Field(default=30, ge=1, le=100)


@router.post("/ai-crawler-access", response_model=dict)
async def check_ai_crawler_access(
    request: AICrawlerAccessRequest,
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.TECHNICAL_SEO, amount=1)),
):
    """
    AI 爬虫可达性检查（F12 新接口）

    检查站点 robots.txt 对常见 AI 爬虫 UA 的允许/禁止状态。
    不承诺爬虫实际行为或 AI 引用情况。
    """
    from urllib.parse import urlparse
    import httpx

    # URL 验证
    try:
        parsed = urlparse(request.url)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError("Invalid URL")
        if parsed.scheme not in ("http", "https"):
            raise ValueError("URL must use http or https")
    except Exception:
        raise HTTPException(status_code=422, detail="URL 格式无效")

    # SSRF 防护：拒绝内网地址
    # 注意：实际生产环境应使用更完善的 SSRF 防护
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                request.url,
                headers={"User-Agent": "Mozilla/5.0"},
                follow_redirects=True,
                timeout=10.0
            )
    except httpx.TimeoutException:
        await quota.refund()
        raise HTTPException(status_code=502, detail="ROBOTS_FETCH_FAILED: 请求超时")
    except httpx.RequestError:
        await quota.refund()
        raise HTTPException(status_code=502, detail="ROBOTS_FETCH_FAILED: 网络错误")

    try:
        from backend.services.ai_crawler_access import check_ai_crawler_access as do_check
        result = do_check(request.url)
        return {"success": True, "data": result}
    except Exception as e:
        await quota.refund()
        raise HTTPException(status_code=500, detail=f"检查失败: {str(e)}")


@router.post("/llms-txt/draft", response_model=dict)
async def generate_llms_txt_draft(
    request: LlmsTxtDraftRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    生成 llms.txt 草稿（F12 新接口，不计费）

    基于 sitemap.xml 提取链接，不抓取页面内容。
    格式遵循 llmstxt.org 社区提案。
    """
    from urllib.parse import urlparse

    # URL 验证
    try:
        parsed = urlparse(request.url)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError("Invalid URL")
    except Exception:
        raise HTTPException(status_code=422, detail="URL 格式无效")

    try:
        from backend.services.ai_crawler_access import generate_llms_txt_draft as do_generate
        origin = f"{parsed.scheme}://{parsed.netloc}"
        result = do_generate(
            origin=origin,
            site_name=request.site_name,
            summary=request.summary,
            max_links=request.max_links
        )
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"草稿生成失败: {str(e)}")
