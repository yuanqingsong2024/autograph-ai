"""
GEO Citability Score API 路由

提供 GEO 可引用性评分的 HTTP API 接口。
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

# 配额检查
try:
    from backend.middleware.quota_middleware import require_quota, QuotaFeature
except ImportError:
    from middleware.quota_middleware import require_quota, QuotaFeature

# 导入 SDK 分析器
try:
    from autograph_content_sdk.analyzers.geo_citability import GEOCitabilityScorer
    from autograph_content_sdk.analyzers.answer_block import AnswerBlockAnalyzer
except ImportError:
    from backend.services.sdk_bridge import GEOCitabilityScorer, AnswerBlockAnalyzer

router = APIRouter(prefix="/api/v1/geo-score", tags=["GEO 评分"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class GEOScoreRequest(BaseModel):
    """GEO 评分请求"""
    url: str = Field(..., description="要分析的 URL")
    include_sentences: bool = Field(True, description="是否包含可引用句子")


class GEOScoreBreakdown(BaseModel):
    """分项得分"""
    answerBlock: dict
    selfContainment: dict
    structure: dict
    statistics: dict
    authority: dict


class GEOScoreSuggestion(BaseModel):
    """优化建议"""
    category: str
    priority: str
    impact: float
    title: str
    description: str
    example: Optional[dict] = None


class GEOScoreResponse(BaseModel):
    """GEO 评分响应"""
    url: str
    score: float
    grade: str
    breakdown: GEOScoreBreakdown
    suggestions: list[GEOScoreSuggestion]
    quotable_sentences: list[str]
    analyzed_at: str
    word_count: int


class ContentAnalyzeRequest(BaseModel):
    """内容分析请求"""
    content: str = Field(..., description="内容文本")
    url: Optional[str] = Field(None, description="内容 URL")
    title: Optional[str] = Field(None, description="内容标题")
    author_name: Optional[str] = Field(None, description="作者名")
    date_modified: Optional[str] = Field(None, description="最后修改日期")


class OptimizeRequest(BaseModel):
    """优化请求"""
    heading: str = Field(..., description="标题")
    current_content: str = Field(..., description="当前内容")
    target_word_count: Optional[int] = Field(None, description="目标词数")


class AnswerBlockAnalyzeRequest(BaseModel):
    """Answer Block 分析请求"""
    content: str = Field(..., description="要分析的内容")
    url: Optional[str] = Field(None, description="内容 URL")
    title: Optional[str] = Field(None, description="内容标题")


class AnswerBlockQuality(BaseModel):
    """Answer Block 质量"""
    word_count: int
    has_definition: bool
    has_statistics: bool
    first_sentence_complete: bool
    readability_score: float
    has_list: bool
    has_source: bool


class AnswerBlockDetail(BaseModel):
    """Answer Block 详情"""
    id: str
    heading: str
    content: str
    quality: str
    metrics: AnswerBlockQuality
    issues: list[str]
    suggestions: list[str]


class AnswerBlockResponse(BaseModel):
    """Answer Block 分析响应"""
    url: str
    score: float
    statistics: dict
    blocks: list[AnswerBlockDetail]
    recommendations: list[dict]


# =============================================================================
# 缓存（简单内存缓存，生产环境应使用 Redis）
# =============================================================================

_geo_score_cache: dict = {}
_geo_cache_ttl = 3600  # 1 小时


# =============================================================================
# API 端点
# =============================================================================

@router.post("/analyze", response_model=dict)
async def analyze_geo_score(
    request: GEOScoreRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    分析 URL 的 GEO 可引用性评分

    基于 Princeton/Georgia Tech/IIT Delhi 2024 研究，
    评估内容被 AI 搜索引擎引用的可能性。
    """
    # 配额检查
    try:
        from backend.services.quota_engine import QuotaEngine, QuotaExceededError
        org_id = current_user.get('org_id') or current_user.get('user_id', 1)
        plan = current_user.get('plan', 'free')
        engine = QuotaEngine()
        quota_info = await engine.consume_or_raise(org_id, plan, "geo_score")
    except QuotaExceededError as e:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "配额不足",
                "message": "您的 Citability 评分配额已用完，请升级套餐或等待下月重置",
                "quota_type": "geo_score",
                "limit": e.limit,
                "current": e.current
            }
        )
    except Exception:
        # 非配额错误，继续执行
        quota_info = None

    import time

    # 检查缓存
    cache_key = request.url
    if cache_key in _geo_score_cache:
        cached = _geo_score_cache[cache_key]
        if time.time() - cached['timestamp'] < _geo_cache_ttl:
            return {
                "success": True,
                "data": cached['data'],
                "cached": True
            }

    try:
        # 使用 SDK 分析器
        scorer = GEOCitabilityScorer()

        # 简单模拟获取内容（实际应使用爬虫或 Jina Reader）
        # 这里需要 URL 获取逻辑
        content = _fetch_content(request.url)

        if not content:
            raise HTTPException(status_code=422, detail="无法获取页面内容")

        # 分析
        result = scorer.score(
            content=content,
            url=request.url
        )

        # 构建响应
        response_data = {
            "url": result.url,
            "score": result.score,
            "grade": result.grade,
            "breakdown": result.breakdown,
            "suggestions": [
                {
                    "category": s.category,
                    "priority": s.priority,
                    "impact": s.impact,
                    "title": s.title,
                    "description": s.description,
                    "example": s.example
                }
                for s in result.suggestions
            ],
            "quotable_sentences": result.quotable_sentences,
            "analyzed_at": result.analyzed_at,
            "word_count": result.word_count
        }

        # 更新缓存
        _geo_score_cache[cache_key] = {
            'data': response_data,
            'timestamp': time.time()
        }

        return {
            "success": True,
            "data": response_data,
            "cached": False
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/analyze/text", response_model=dict)
async def analyze_text_geo_score(
    request: ContentAnalyzeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    直接分析内容文本的 GEO 可引用性评分

    适用于未发布的内容或无法获取 URL 的情况。
    """
    try:
        scorer = GEOCitabilityScorer()

        result = scorer.score(
            content=request.content,
            url=request.url or "",
            title=request.title or "",
            author_name=request.author_name,
            date_modified=request.date_modified
        )

        return {
            "success": True,
            "data": {
                "url": request.url,
                "score": result.score,
                "grade": result.grade,
                "breakdown": result.breakdown,
                "suggestions": [
                    {
                        "category": s.category,
                        "priority": s.priority,
                        "impact": s.impact,
                        "title": s.title,
                        "description": s.description,
                        "example": s.example
                    }
                    for s in result.suggestions
                ],
                "quotable_sentences": result.quotable_sentences,
                "analyzed_at": result.analyzed_at,
                "word_count": result.word_count
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/answer-blocks/analyze", response_model=dict)
async def analyze_answer_blocks(
    request: AnswerBlockAnalyzeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    分析 Answer Block

    检测内容中 Answer Block 的质量，并提供优化建议。
    """
    try:
        analyzer = AnswerBlockAnalyzer()

        result = analyzer.analyze(
            content=request.content,
            url=request.url or "",
            title=request.title or ""
        )

        return {
            "success": True,
            "data": {
                "url": request.url,
                "score": result.score,
                "statistics": result.statistics,
                "blocks": [
                    {
                        "id": b.id,
                        "heading": b.heading,
                        "content": b.content,
                        "quality": b.quality,
                        "metrics": {
                            "word_count": b.metrics.word_count,
                            "has_definition": b.metrics.has_definition,
                            "has_statistics": b.metrics.has_statistics,
                            "first_sentence_complete": b.metrics.first_sentence_complete,
                            "readability_score": b.metrics.readability_score,
                            "has_list": b.metrics.has_list,
                            "has_source": b.metrics.has_source
                        },
                        "issues": b.issues,
                        "suggestions": b.suggestions
                    }
                    for b in result.blocks
                ],
                "recommendations": [
                    {
                        "type": r.type,
                        "target_heading": r.target_heading,
                        "priority": r.priority,
                        "effort": r.effort,
                        "description": r.description,
                        "example": r.example
                    }
                    for r in result.recommendations
                ]
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/answer-blocks/optimize", response_model=dict)
async def optimize_answer_block(
    request: OptimizeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    生成优化后的块内容建议

    返回优化建议和需要修改的部分。
    """
    try:
        analyzer = AnswerBlockAnalyzer()

        result = analyzer.optimize_block(
            heading=request.heading,
            current_content=request.current_content,
            target_word_count=request.target_word_count
        )

        return {
            "success": True,
            "data": result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"优化失败: {str(e)}")


@router.get("/batch", response_model=dict)
async def batch_analyze(
    urls: str = Query(..., description="URL 列表，逗号分隔"),
    current_user: dict = Depends(get_current_user)
):
    """
    批量分析多个 URL 的 GEO 评分

    最多支持 50 个 URL。
    """
    import time

    url_list = [u.strip() for u in urls.split(',') if u.strip()]

    if len(url_list) > 50:
        raise HTTPException(status_code=400, detail="最多支持 50 个 URL")

    results = []
    failed = 0

    scorer = GEOCitabilityScorer()

    for url in url_list:
        try:
            # 检查缓存
            if url in _geo_score_cache:
                cached = _geo_score_cache[url]
                if time.time() - cached['timestamp'] < _geo_cache_ttl:
                    results.append({
                        "url": url,
                        "score": cached['data']['score'],
                        "grade": cached['data']['grade'],
                        "error": None,
                        "cached": True
                    })
                    continue

            # 获取内容
            content = _fetch_content(url)
            if not content:
                results.append({
                    "url": url,
                    "score": None,
                    "grade": None,
                    "error": "FETCH_FAILED",
                    "cached": False
                })
                failed += 1
                continue

            # 分析
            result = scorer.score(content=content, url=url)

            results.append({
                "url": url,
                "score": result.score,
                "grade": result.grade,
                "error": None,
                "cached": False
            })

            # 更新缓存
            _geo_score_cache[url] = {
                'data': {
                    'score': result.score,
                    'grade': result.grade,
                    'breakdown': result.breakdown
                },
                'timestamp': time.time()
            }

        except Exception as e:
            results.append({
                "url": url,
                "score": None,
                "grade": None,
                "error": str(e),
                "cached": False
            })
            failed += 1

    # 计算汇总
    valid_results = [r for r in results if r['score'] is not None]
    avg_score = sum(r['score'] for r in valid_results) / len(valid_results) if valid_results else 0

    return {
        "success": True,
        "data": {
            "results": results,
            "summary": {
                "total": len(url_list),
                "analyzed": len(valid_results),
                "failed": failed,
                "average_score": round(avg_score, 1)
            }
        }
    }


# =============================================================================
# 辅助函数
# =============================================================================

def _fetch_content(url: str) -> Optional[str]:
    """
    获取 URL 内容

    实际生产环境应使用爬虫或 Jina Reader。
    这里提供简化实现。
    """
    try:
        import httpx
        # 简单实现，实际应添加错误处理、重试等
        response = httpx.get(url, timeout=10)
        if response.status_code == 200:
            # 简单提取正文（实际应使用更复杂的提取逻辑）
            return response.text
    except Exception:
        pass
    return None
