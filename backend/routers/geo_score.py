"""
GEO Citability Score API 路由

提供 GEO 可引用性评分的 HTTP API 接口。
F5: 增加评分历史和对比功能 [AG-OPT-001]
F6: 配额闸迁移到 Depends(require_quota(...))，修复 B9（org_id/plan 缺失、PLAN_LIMITS 缺键）
"""
import time
import logging
from typing import Any, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

# F6: 配额依赖（不再用内联 consume_or_raise）
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

# 导入 SDK 分析器
try:
    from autograph_content_sdk.analyzers.geo_citability import GEOCitabilityScorer
    from autograph_content_sdk.analyzers.answer_block import AnswerBlockAnalyzer
except ImportError:
    from backend.services.sdk_bridge import GEOCitabilityScorer, AnswerBlockAnalyzer

# F5: 评分历史服务
try:
    from backend.services.citability_history_service import CitabilityHistoryService
except ImportError:
    from backend.services.citability_history_service import CitabilityHistoryService

# C-S7：等级/指标名文案映射（唯一映射来源，响应不得再出 poor / Citability Score）
from backend.services.geo_label_map import (
    CROSS_SCORE_NOTE,
    citability_grade_label,
    citability_score_meta,
)

# 数据库依赖
try:
    from backend.core.database import get_db
except ImportError:
    from backend.core.database import get_db
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/v1/geo-score", tags=["GEO 评分"])
logger = logging.getLogger(__name__)


# =============================================================================
# 请求/响应模型
# =============================================================================

class GEOScoreRequest(BaseModel):
    """GEO 评分请求"""
    url: str = Field(..., description="要分析的 URL")
    include_sentences: bool = Field(True, description="是否包含可引用句子")
    # F5: 新增字段
    force_refresh: bool = Field(False, description="强制刷新，绕过缓存")
    label: Optional[str] = Field(None, description="标签，用于正文模式复测对比")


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
    # F5: 新增字段
    label: Optional[str] = Field(None, description="标签，用于复测对比")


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
# F5: 缓存 key 改为 (user_id, url_normalized) 以实现用户隔离
# =============================================================================
_geo_score_cache: dict = {}
_geo_cache_ttl = 3600  # 1 小时


def _get_cache_key(user_id: int, url_normalized: str) -> str:
    """生成用户隔离的缓存 key"""
    return f"{user_id}:{url_normalized}"


def _normalize_url_for_cache(url: str) -> str:
    """标准化 URL 用于缓存 key"""
    from backend.services.citability_history_service import normalize_url
    return normalize_url(url)


# =============================================================================
# API 端点
# =============================================================================

@router.post("/analyze", response_model=dict)
async def analyze_geo_score(
    request: GEOScoreRequest,
    current_user: dict = Depends(get_current_user),
    # F6: manual 模式配额依赖（缓存命中时不扣费，端点自行调用 quota.consume()）
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.GEO_SCORE, mode="manual")),
):
    """
    分析 URL 的 GEO 可引用性评分

    基于 Princeton/Georgia Tech/IIT Delhi 2024 研究，
    评估内容被 AI 搜索引擎引用的可能性。

    F5: 支持 force_refresh 绕过缓存，评分结果落库用于历史对比
    F6: 配额闸（manual 模式，缓存命中不扣费）
    """
    user_id = current_user.get('id') or 1
    url_normalized = _normalize_url_for_cache(request.url)
    cache_key = _get_cache_key(user_id, url_normalized)

    # F5: 检查缓存（忽略 force_refresh，强制刷新时先删缓存）
    cached_result = None
    if request.force_refresh:
        # 强制刷新时删除旧缓存
        if cache_key in _geo_score_cache:
            del _geo_score_cache[cache_key]
    else:
        if cache_key in _geo_score_cache:
            cached = _geo_score_cache[cache_key]
            if time.time() - cached['timestamp'] < _geo_cache_ttl:
                cached_result = cached['data']

    # 缓存命中且非强制刷新：直接返回（不扣费）
    if cached_result and not request.force_refresh:
        return {
            "success": True,
            "data": cached_result,
            "cached": True
        }

    # 真正执行分析（需扣费）
    try:
        # 使用 SDK 分析器
        scorer = GEOCitabilityScorer()

        # 获取内容
        content = _fetch_content(request.url)

        if not content:
            raise HTTPException(
                status_code=422,
                detail="无法获取页面内容。请确保 URL 可访问，或使用「文本分析」模式直接粘贴内容。"
            )

        # 分析
        result = scorer.score(
            content=content,
            url=request.url
        )

        # 构建响应
        # C-S7「影响 500%/1000%/300% 超 100%」根因：impact 语义是「预估提升分数」(0-10)，
        # 前端误当百分比渲染。后端显式标注单位，前端应按「+N 分」展示，⛔ 不得当百分比。
        suggestions_list = [
            {
                "category": s.category,
                "priority": s.priority,
                "impact": s.impact,
                "impact_unit": "score_points",
                "title": s.title,
                "description": s.description,
                "example": s.example
            }
            for s in result.suggestions
        ]

        response_data = {
            "url": result.url,
            "score": result.score,
            # C-S7：等级走文案映射（中文），指标名与口径说明随响应返回；
            # 机器码只写入历史表（下方 record_run(grade=result.grade)），不进响应。
            **citability_score_meta(result.grade),
            "grade": citability_grade_label(result.grade),
            "breakdown": result.breakdown,
            "suggestions": suggestions_list,
            "impact_unit": "score_points",
            "impact_note": "impact 为预估提升分数（0-10 分），非百分比；展示请用「+{impact} 分」",
            "quotable_sentences": result.quotable_sentences,
            "analyzed_at": result.analyzed_at,
            "word_count": result.word_count
        }

        # F5: 记录评分历史
        run_id = None
        previous_run_id = None
        try:
            from backend.core.database import get_db
            db = next(get_db())
            history_service = CitabilityHistoryService(db, user_id)
            # 获取上次记录
            previous_run = history_service.get_previous_run(
                input_type='url',
                url_normalized=url_normalized
            )
            if previous_run:
                previous_run_id = previous_run.id
            # 记录本次
            run_id = history_service.record_run(
                input_type='url',
                url=request.url,
                label=None,
                score=result.score,
                grade=result.grade,
                breakdown=result.breakdown,
                suggestions=suggestions_list,
                word_count=result.word_count,
                content=content,
                source="citability_page"
            )
            response_data['run_id'] = run_id
            response_data['previous_run_id'] = previous_run_id
        except Exception as e:
            # QA R5 BUG-029: 历史写入失败要显式报错（外层会回退配额），不能返回 200 而库里 0 行
            logger.error(f"记录评分历史失败: {e}")
            raise HTTPException(status_code=500, detail=f"评分完成但保存历史失败: {e}")

        # 更新缓存
        _geo_score_cache[cache_key] = {
            'data': response_data,
            'timestamp': time.time()
        }

        # F6: 手动扣费（仅在实际执行分析时）
        await quota.consume()

        return {
            "success": True,
            "data": response_data,
            "cached": False
        }

    except HTTPException:
        raise
    except Exception as e:
        # F6: 分析失败时回退配额
        await quota.refund()
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/analyze/text", response_model=dict)
async def analyze_text_geo_score(
    request: ContentAnalyzeRequest,
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸（自动扣费）
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.GEO_SCORE)),
):
    """
    直接分析内容文本的 GEO 可引用性评分

    适用于未发布的内容或无法获取 URL 的情况。
    F5: 支持 label 用于复测对比，评分结果落库
    F6: 配额闸
    """
    user_id = current_user.get('id') or 1

    try:
        scorer = GEOCitabilityScorer()

        result = scorer.score(
            content=request.content,
            url=request.url or "",
            title=request.title or "",
            author_name=request.author_name,
            date_modified=request.date_modified
        )

        suggestions_list = [
            {
                "category": s.category,
                "priority": s.priority,
                "impact": s.impact,
                "impact_unit": "score_points",
                "title": s.title,
                "description": s.description,
                "example": s.example
            }
            for s in result.suggestions
        ]

        response_data = {
            "url": request.url,
            "score": result.score,
            # C-S7：同 URL 模式，等级走文案映射，机器码只进历史表。
            **citability_score_meta(result.grade),
            "grade": citability_grade_label(result.grade),
            "breakdown": result.breakdown,
            "suggestions": suggestions_list,
            "impact_unit": "score_points",
            "impact_note": "impact 为预估提升分数（0-10 分），非百分比；展示请用「+{impact} 分」",
            "quotable_sentences": result.quotable_sentences,
            "analyzed_at": result.analyzed_at,
            "word_count": result.word_count
        }

        # F5: 记录评分历史（正文模式）
        run_id = None
        previous_run_id = None
        try:
            from backend.core.database import get_db
            db = next(get_db())
            history_service = CitabilityHistoryService(db, user_id)
            # 使用 label 或生成默认 label
            label = request.label or (request.title or request.content[:20])
            # 获取上次记录
            previous_run = history_service.get_previous_run(
                input_type='text',
                label=label
            )
            if previous_run:
                previous_run_id = previous_run.id
            # 记录本次（正文模式不存全文，只存摘要）
            run_id = history_service.record_run(
                input_type='text',
                url=request.url,
                label=label,
                score=result.score,
                grade=result.grade,
                breakdown=result.breakdown,
                suggestions=suggestions_list,
                word_count=result.word_count,
                content=request.content,  # 用于计算 hash，不直接存储
                source="citability_page"
            )
            response_data['run_id'] = run_id
            response_data['previous_run_id'] = previous_run_id
        except Exception as e:
            # QA R5 BUG-029: 历史写入失败要显式报错（外层会回退配额），不能返回 200 而库里 0 行
            logger.error(f"记录评分历史失败: {e}")
            raise HTTPException(status_code=500, detail=f"评分完成但保存历史失败: {e}")

        return {
            "success": True,
            "data": response_data
        }

    except Exception as e:
        # F6: 分析失败时回退配额
        await quota.refund()
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/answer-blocks/analyze", response_model=dict)
async def analyze_answer_blocks(
    request: AnswerBlockAnalyzeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    分析 Answer Block

    检测内容中 Answer Block 的质量，并提供优化建议。
    不计配额（纯规则分析，无外部成本）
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
    不计配额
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
    不计配额（批量分析由调用方自行控制）。
    G0-12: 缓存按用户隔离
    """
    import time

    user_id = current_user.get('id', 1)
    url_list = [u.strip() for u in urls.split(',') if u.strip()]

    if len(url_list) > 50:
        raise HTTPException(status_code=400, detail="最多支持 50 个 URL")

    results = []
    failed = 0

    scorer = GEOCitabilityScorer()

    for url in url_list:
        try:
            # G0-12: 使用用户隔离的缓存 key
            url_normalized = _normalize_url_for_cache(url)
            cache_key = _get_cache_key(user_id, url_normalized)

            # 检查缓存
            if cache_key in _geo_score_cache:
                cached = _geo_score_cache[cache_key]
                if time.time() - cached['timestamp'] < _geo_cache_ttl:
                    results.append({
                        "url": url,
                        "score": cached['data']['score'],
                        # C-S7：批量结果同样走文案映射（缓存里存的是机器码）
                        "grade": citability_grade_label(cached['data']['grade']),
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
                "grade": citability_grade_label(result.grade),
                "error": None,
                "cached": False
            })

            # G0-12: 使用用户隔离的缓存 key
            _geo_score_cache[cache_key] = {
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


def _localize_grade_fields(payload: Any) -> Any:
    """把响应体里出现的等级机器码翻成中文（C-S7 / C-M2）。

    历史上库内按机器码存 `grade`（poor/fair/good/excellent），读接口若直接透出，
    页面就会显示 `poor`。这里统一在**出口**做映射，不改库内值（历史对比与迁移不受影响）。

    ⚠️ 不再附带回 `grade_code`：验收要求「接口响应不得出现 poor」，
    机器码留在库里即可，响应侧一律只出中文。
    覆盖三种形态：dict 的 `grade` 键、嵌套 dict、list 逐项递归。
    """
    if isinstance(payload, list):
        return [_localize_grade_fields(item) for item in payload]
    if not isinstance(payload, dict):
        return payload

    localized = {}
    for key, value in payload.items():
        if key == "grade" and isinstance(value, str):
            localized[key] = citability_grade_label(value)
        elif isinstance(value, (dict, list)):
            localized[key] = _localize_grade_fields(value)
        else:
            localized[key] = value
    return localized


# =============================================================================
# 历史与对比 API（F5）
# =============================================================================

@router.get("/history", response_model=dict)
async def list_history(
    content_hash: Optional[str] = Query(None, description="按内容 hash 过滤"),
    url: Optional[str] = Query(None, description="按 URL 过滤"),
    label: Optional[str] = Query(None, description="按标签过滤"),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    列出 GEO 评分历史记录

    F5: 支持按 content_hash 过滤
    """
    user_id = current_user.get('id', 1)
    history_service = CitabilityHistoryService(db, user_id)

    # QA-1016 BUG-006: list_runs 已返回 dict 列表，不能再走 _run_to_dict（期望 ORM 对象）
    runs, total = history_service.list_runs(
        url=url,
        label=label,
        content_hash=content_hash,
        limit=limit
    )

    # C-S7：历史列表同样不得出现机器码等级
    localized_runs = _localize_grade_fields(runs)

    return {
        "success": True,
        "data": {
            "runs": localized_runs,
            "items": localized_runs,  # 前端 seoGrowth.history 读取 data.items
            "total": total,
            "limit": limit
        }
    }


@router.get("/compare", response_model=dict)
async def compare_runs(
    base_run_id: int = Query(..., description="基准 run ID"),
    target_run_id: int = Query(..., description="目标 run ID"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    对比两次 GEO 评分

    F5: 返回五维差值
    """
    user_id = current_user.get('id', 1)
    history_service = CitabilityHistoryService(db, user_id)

    base_run = history_service.get_run(base_run_id)
    target_run = history_service.get_run(target_run_id)

    if not base_run or not target_run:
        raise HTTPException(status_code=404, detail="历史记录不存在")

    # 验证所有权
    if base_run.user_id != user_id or target_run.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权访问该历史记录")

    comparison = history_service.compute_compare(
        base_run_id=base_run_id,
        target_run_id=target_run_id
    )

    return {
        "success": True,
        "data": _localize_grade_fields(comparison)
    }


@router.delete("/history/{run_id}", response_model=dict)
async def delete_history_run(
    run_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    删除 GEO 评分历史记录

    F5: 仅删除自己的记录
    """
    user_id = current_user.get('id', 1)
    history_service = CitabilityHistoryService(db, user_id)

    # 验证所有权
    run = history_service.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="历史记录不存在")

    if run.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权删除该历史记录")

    success = history_service.delete_run(run_id)

    return {
        "success": success,
        "message": "历史记录已删除" if success else "删除失败"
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
