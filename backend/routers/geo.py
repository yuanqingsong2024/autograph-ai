"""
GEO（生成式引擎优化）API 路由

针对 AI 搜索/对话平台的优化分析接口。
"""
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import io
import json
import logging

logger = logging.getLogger(__name__)

from backend.middleware.auth_middleware import get_current_user, require_admin
from backend.models.schemas import BaseResponse

# F6: 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

# SDK 导入（从 backend 运行，需要添加项目根路径）
try:
    from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
    from autograph_content_sdk.analyzers.geo_config import ContentTypeConfig
except ImportError:
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent
    sdk_path = project_root / "autograph-content-sdk"
    if str(sdk_path) not in sys.path:
        sys.path.insert(0, str(sdk_path))
    from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
    from autograph_content_sdk.analyzers.geo_config import ContentTypeConfig

# 报告生成器导入
from backend.services.geo_report import GEOReportGenerator

router = APIRouter(prefix="/api/v1/geo", tags=["GEO"])


# =============================================================================
# 请求/响应模型
# =============================================================================


class GEOAnalyzeRequest(BaseModel):
    """GEO 分析请求"""
    content: str
    title: Optional[str] = ""
    platform: Optional[str] = None  # 指定目标平台，如 'doubao', 'chatgpt'
    content_type: Optional[str] = "article"  # 内容类型


class GEOAnalyzeResponse(BaseModel):
    """GEO 分析响应"""
    score: int
    grade: str
    entity_score: Dict[str, Any]
    citation_score: Dict[str, Any]
    structure_score: Dict[str, Any]
    readability_score: Dict[str, Any]
    platform_scores: Dict[str, Any]
    suggestions: List[Dict[str, Any]]
    summary: str


class GEOBatchAnalyzeRequest(BaseModel):
    """批量 GEO 分析请求"""
    contents: List[str]
    titles: Optional[List[str]] = None


# =============================================================================
# GEO 分析端点
# =============================================================================

# 全局分析器实例（无状态，可复用）
_geo_analyzer: Optional[GEOAnalyzer] = None


def get_geo_analyzer(content_type: str = "article") -> GEOAnalyzer:
    """获取 GEO 分析器实例"""
    global _geo_analyzer
    if _geo_analyzer is None or _geo_analyzer.content_type != content_type:
        _geo_analyzer = GEOAnalyzer(content_type=content_type)
    return _geo_analyzer


@router.post("/analyze", response_model=BaseResponse)
async def analyze_geo(
    request: GEOAnalyzeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    GEO 内容分析

    分析内容在 AI 搜索/对话平台（如豆包、ChatGPT、Claude、Gemini 等）中的引用潜力。

    - **content**: 待分析内容（必填）
    - **title**: 标题（可选）
    - **platform**: 目标平台（可选，如不指定则返回所有平台得分）
    - **content_type**: 内容类型（默认 article，可选 post/ad/email/script/summary）

    返回：
    - **score**: 综合评分 0-100
    - **grade**: 等级 A/B/C/D/F
    - **entity_score**: 实体识别得分详情
    - **citation_score**: 引用友好度得分详情
    - **structure_score**: 结构化程度得分详情
    - **readability_score**: 可读性得分详情
    - **platform_scores**: 各平台适配得分
    - **suggestions**: 优化建议列表
    - **summary**: 总体评价
    """
    try:
        content_type = request.content_type or "article"
        analyzer = get_geo_analyzer(content_type=content_type)

        result = analyzer.analyze(
            content=request.content,
            title=request.title or "",
            platform=request.platform,
            content_type=content_type
        )

        # C-G5：同一份内容在「可引用性评分」与「GEO 分析」两处会出现不同分数
        # （走查：可引用性 32 vs GEO 分析 74）。两者是**不同分析器的不同口径**，
        # 分数本来就该不同 —— 因此随响应返回口径说明，而不是把分数强行改成一致。
        from backend.services.geo_label_map import CROSS_SCORE_NOTE, SCORE_SCOPES

        _geo_scope = SCORE_SCOPES["GEO"]
        result["score_label"] = _geo_scope["label"]
        result["scoring_scope"] = "GEO"
        result["score_basis"] = _geo_scope["basis"]
        result["cross_score_note"] = CROSS_SCORE_NOTE

        # 持久化到 geo_analyses 表 + 工作台导入快照
        try:
            from backend.routers.workspace_import import save_analysis_snapshot
            from backend.core.database_config import db_manager
            db_manager.execute_update(
                """
                INSERT INTO geo_analyses (
                    user_id, title, content, total_score, grade,
                    entity_score, citation_score, structure_score, readability_score,
                    entity_count, suggestions, platform_scores
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    current_user["id"], request.title or "", request.content,
                    result.get("score", 0), result.get("grade", "F"),
                    json.dumps(result.get("entity_score", {}), ensure_ascii=False),
                    json.dumps(result.get("citation_score", {}), ensure_ascii=False),
                    json.dumps(result.get("structure_score", {}), ensure_ascii=False),
                    json.dumps(result.get("readability_score", {}), ensure_ascii=False),
                    result.get("entity_score", {}).get("total_entities", 0),
                    json.dumps(result.get("suggestions", []), ensure_ascii=False),
                    json.dumps(result.get("platform_scores", {}), ensure_ascii=False),
                ],
            )
            save_analysis_snapshot(
                current_user["id"], "geo", result, source_content=request.content
            )
        except Exception as persist_err:
            logger.warning(f"GEO 分析结果持久化失败（不影响返回）: {persist_err}")

        return BaseResponse(
            message="GEO 分析成功",
            data=result,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"GEO 分析失败: {str(e)}")


@router.post("/batch-analyze", response_model=BaseResponse)
async def batch_analyze_geo(
    request: GEOBatchAnalyzeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    批量 GEO 内容分析

    一次性分析多条内容，适合内容库批量评估。

    - **contents**: 内容列表
    - **titles**: 标题列表（可选，与 contents 一一对应）
    """
    try:
        analyzer = get_geo_analyzer()

        results = []
        titles = request.titles or []

        for i, content in enumerate(request.contents):
            title = titles[i] if i < len(titles) else ""
            result = analyzer.analyze(content=content, title=title)
            results.append({
                "index": i,
                "title": title,
                "score": result["score"],
                "grade": result["grade"],
                "summary": result["summary"],
            })

        return BaseResponse(
            message=f"批量分析完成，共 {len(results)} 条",
            data={
                "results": results,
                "total": len(results),
                "avg_score": sum(r["score"] for r in results) / len(results) if results else 0,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量分析失败: {str(e)}")


@router.get("/platforms", response_model=BaseResponse)
async def list_platforms(
    current_user: dict = Depends(get_current_user)
):
    """
    获取支持的 AI 平台列表

    返回所有支持的 AI 搜索/对话平台及其基本信息。
    """
    platforms = {
        # ----- 国内主流 AI 助手 -----
        "doubao": {
            "id": "doubao",
            "name": "豆包",
            "provider": "字节跳动",
            "description": "字节跳动大模型，国内月活第一",
            "region": "CN",
            "tier": "essential",
            "weights": {"entity": 0.35, "structure": 0.30, "citation": 0.20, "readability": 0.15},
        },
        "wenxin": {
            "id": "wenxin",
            "name": "文心一言",
            "provider": "百度",
            "description": "百度大语言模型",
            "region": "CN",
            "tier": "recommended",
            "weights": {"entity": 0.35, "structure": 0.25, "citation": 0.25, "readability": 0.15},
        },
        "kimi": {
            "id": "kimi",
            "name": "Kimi",
            "provider": "月之暗面",
            "description": "支持超长上下文的大模型",
            "region": "CN",
            "tier": "recommended",
            "weights": {"entity": 0.30, "readability": 0.30, "citation": 0.25, "structure": 0.15},
        },
        "qwen": {
            "id": "qwen",
            "name": "通义千问",
            "provider": "阿里",
            "description": "阿里云大模型",
            "region": "CN",
            "tier": "recommended",
            "weights": {"entity": 0.30, "citation": 0.30, "structure": 0.20, "readability": 0.20},
        },
        "yuanbao": {
            "id": "yuanbao",
            "name": "腾讯元宝",
            "provider": "腾讯",
            "description": "腾讯混元大模型",
            "region": "CN",
            "tier": "recommended",
            "weights": {"entity": 0.30, "citation": 0.25, "structure": 0.25, "readability": 0.20},
        },
        "spark": {
            "id": "spark",
            "name": "讯飞星火",
            "provider": "科大讯飞",
            "description": "讯飞认知大模型",
            "region": "CN",
            "tier": "extended",
            "weights": {"entity": 0.30, "citation": 0.25, "structure": 0.25, "readability": 0.20},
        },
        "tiangong": {
            "id": "tiangong",
            "name": "天工 AI",
            "provider": "昆仑万维",
            "description": "国产大语言模型",
            "region": "CN",
            "tier": "extended",
            "weights": {"entity": 0.30, "citation": 0.30, "structure": 0.20, "readability": 0.20},
        },
        "hailuoai": {
            "id": "hailuoai",
            # N15：此处原为 name="Claude" / provider="字节跳动" —— 把 Anthropic 的
            # Claude 挂到字节跳动名下，与同表里 id=claude 的条目（provider=Anthropic）
            # 并列出现，页面因此出现「Claude 字节跳动 即将上线」+「Claude Anthropic 可用」。
            # hailuoai 的真实归属是 MiniMax（海螺 AI），字节跳动的产品是豆包（doubao）。
            "name": "海螺 AI",
            "provider": "MiniMax",
            "description": "MiniMax 海螺 AI，主打创意与长文生成",
            "region": "CN",
            "tier": "extended",
            "weights": {"entity": 0.25, "readability": 0.35, "citation": 0.20, "structure": 0.20},
        },
        "metaso": {
            "id": "metaso",
            "name": "秘塔搜索",
            "provider": "秘塔科技",
            "description": "AI 搜索引擎",
            "region": "CN",
            "tier": "extended",
            "weights": {"entity": 0.35, "citation": 0.30, "structure": 0.20, "readability": 0.15},
        },
        "deepseek": {
            "id": "deepseek",
            "name": "DeepSeek",
            "provider": "深度求索",
            "description": "专注通用人工智能",
            "region": "CN",
            "tier": "essential",
            "weights": {"entity": 0.30, "citation": 0.30, "structure": 0.20, "readability": 0.20},
        },
        # ----- 国际主流 AI 助手 -----
        "chatgpt": {
            "id": "chatgpt",
            "name": "ChatGPT",
            "provider": "OpenAI",
            "description": "全球领先的 AI 对话助手",
            "region": "GLOBAL",
            "tier": "essential",
            "weights": {"entity": 0.25, "citation": 0.30, "readability": 0.25, "structure": 0.20},
        },
        "claude": {
            "id": "claude",
            "name": "Claude",
            "provider": "Anthropic",
            "description": "安全且有能力的 AI 助手",
            "region": "GLOBAL",
            "tier": "essential",
            "weights": {"entity": 0.30, "readability": 0.30, "citation": 0.25, "structure": 0.15},
        },
        "gemini": {
            "id": "gemini",
            "name": "Gemini",
            "provider": "Google",
            "description": "Google 下一代 AI 模型",
            "region": "GLOBAL",
            "tier": "essential",
            "weights": {"entity": 0.30, "citation": 0.25, "structure": 0.25, "readability": 0.20},
        },
        "perplexity": {
            "id": "perplexity",
            "name": "Perplexity",
            "provider": "Perplexity AI",
            "description": "AI 搜索引擎，专注实时信息",
            "region": "GLOBAL",
            "tier": "recommended",
            "weights": {"entity": 0.35, "citation": 0.35, "structure": 0.15, "readability": 0.15},
        },
        "youcom": {
            "id": "youcom",
            "name": "You.com",
            "provider": "You.com",
            "description": "AI 搜索引擎，知识图谱增强",
            "region": "GLOBAL",
            "tier": "extended",
            "weights": {"entity": 0.30, "citation": 0.30, "structure": 0.20, "readability": 0.20},
        },
    }

    # 按分类和优先级排序
    tier_order = {"essential": 0, "recommended": 1, "extended": 2}
    sorted_platforms = sorted(
        platforms.values(),
        key=lambda x: (x["region"], tier_order.get(x["tier"], 2))
    )

    return BaseResponse(
        message="获取平台列表成功",
        data={
            "platforms": sorted_platforms,
            "total": len(sorted_platforms),
            "categories": {
                "CN": ["doubao", "wenxin", "kimi", "qwen", "yuanbao", "spark", "tiangong", "hailuoai", "metaso", "deepseek"],
                "GLOBAL": ["chatgpt", "claude", "gemini", "perplexity", "youcom"],
            },
        },
    )


@router.post("/preview", response_model=BaseResponse)
async def preview_platform(
    content: str,
    platform: str,
    current_user: dict = Depends(get_current_user)
):
    """
    模拟内容在指定 AI 平台的展示效果

    - **content**: 内容文本
    - **platform**: 目标平台 ID（如 'doubao', 'chatgpt'）

    返回模拟的展示格式和优化建议。
    """
    try:
        analyzer = get_geo_analyzer()
        result = analyzer.analyze(content=content, platform=platform)

        # 根据平台生成预览格式
        preview_templates = {
            "doubao": {
                "style": "简洁列表式",
                "strengths": ["结构清晰", "数据引用"],
                "tips": ["使用更多列表结构", "增加数据支撑"],
            },
            "chatgpt": {
                "style": "段落+列表混合",
                "strengths": ["逻辑清晰", "引用丰富"],
                "tips": ["增加 FAQ 结构", "添加来源标注"],
            },
            "claude": {
                "style": "详细分析式",
                "strengths": ["解释充分", "上下文完整"],
                "tips": ["增加术语解释", "拆分长段落"],
            },
            "gemini": {
                "style": "结构化+多媒体",
                "strengths": ["标题清晰", "层次分明"],
                "tips": ["考虑添加图片", "增加代码示例"],
            },
            "perplexity": {
                "style": "事实导向",
                "strengths": ["数据准确", "来源可靠"],
                "tips": ["添加具体数据", "标注信息来源"],
            },
            "kimi": {
                "style": "长文本友好",
                "strengths": ["内容详尽", "分析深入"],
                "tips": ["扩充内容", "增加案例"],
            },
        }

        platform_info = preview_templates.get(
            platform,
            {"style": "通用格式", "strengths": [], "tips": []}
        )

        return BaseResponse(
            message=f"生成 {platform_info['name'] if 'name' in platform_info else platform} 预览成功",
            data={
                "platform": platform,
                "geo_score": result["score"],
                "grade": result["grade"],
                "preview_style": platform_info.get("style", "通用格式"),
                "strengths": platform_info.get("strengths", []),
                "tips": platform_info.get("tips", []),
                "entity_count": result["entity_score"]["total_entities"],
                "citation_count": result["citation_score"]["faq_count"],
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"预览生成失败: {str(e)}")


@router.get("/compare", response_model=BaseResponse)
async def compare_platforms(
    content: str,
    platforms: str,  # 逗号分隔的平台 ID
    current_user: dict = Depends(get_current_user)
):
    """
    多平台对比分析

    - **content**: 内容文本
    - **platforms**: 逗号分隔的平台 ID 列表（如 'doubao,chatgpt,claude'）

    返回各平台得分对比和建议。
    """
    try:
        analyzer = get_geo_analyzer()

        platform_ids = [p.strip() for p in platforms.split(",") if p.strip()]
        results = []

        for platform_id in platform_ids:
            result = analyzer.analyze(content=content, platform=platform_id)
            results.append({
                "platform": platform_id,
                "name": result["platform_scores"].get(platform_id, {}).get("name", platform_id),
                "score": result["score"],
                "grade": result["grade"],
                "fit": result["platform_scores"].get(platform_id, {}).get("fit", "unknown"),
            })

        # 按得分排序
        results.sort(key=lambda x: x["score"], reverse=True)

        # 生成对比总结
        if results:
            best = results[0]
            avg_score = sum(r["score"] for r in results) / len(results)
            summary = f"在 {len(results)} 个平台中，{best['name']} 适配度最高（{best['score']}分），" \
                     f"平均适配度为 {avg_score:.1f} 分。"
        else:
            summary = "未提供有效的平台进行对比"

        return BaseResponse(
            message="平台对比分析完成",
            data={
                "results": results,
                "summary": summary,
                "best_platform": results[0]["platform"] if results else None,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"平台对比失败: {str(e)}")


@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {
        "status": "healthy",
        "service": "geo",
        "version": "1.0.0",
    }


# =============================================================================
# 品牌提及监控 API
# =============================================================================


class BrandMonitorRequest(BaseModel):
    """品牌监控请求"""
    brand_name: str
    platforms: List[str] = []  # 空则监控所有平台
    keywords: List[str] = []  # 相关关键词


class BrandMentionAddRequest(BaseModel):
    """添加品牌提及记录"""
    brand_name: str
    platform: str
    mention_type: str = "direct"  # direct | indirect | related
    context: Optional[str] = ""
    source_url: Optional[str] = ""
    sentiment: str = "neutral"  # positive | neutral | negative


@router.post("/brand/add", response_model=BaseResponse)
async def add_brand_mention(
    request: BrandMentionAddRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    添加品牌提及记录

    用于手动录入品牌在 AI 平台中的提及情况。
    """
    try:
        from backend.core.database_config import db_manager
        import json
        from datetime import datetime

        # 插入记录
        db_manager.execute_update(
            """
            INSERT INTO geo_brand_mentions
            (user_id, brand_name, platform, mention_type, context, source_url, sentiment, mentioned_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                current_user["id"],
                request.brand_name,
                request.platform,
                request.mention_type,
                request.context or "",
                request.source_url or "",
                request.sentiment or "neutral",  # QA R7: 之前接收但未落库
                datetime.now().isoformat(),
                datetime.now().isoformat(),
            ]
        )

        return BaseResponse(
            message="品牌提及记录添加成功",
            data={"brand_name": request.brand_name, "platform": request.platform},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加失败: {str(e)}")


@router.get("/brand/mentions", response_model=BaseResponse)
async def get_brand_mentions(
    brand_name: str,
    platform: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: dict = Depends(get_current_user)
):
    """
    获取品牌提及记录

    - **brand_name**: 品牌名称
    - **platform**: 平台筛选（可选）
    - **limit**: 返回数量
    - **offset**: 偏移量
    """
    try:
        from backend.core.database_config import db_manager

        query = """
            SELECT id, brand_name, platform, mention_type, context, source_url,
                   mentioned_at, score, created_at
            FROM geo_brand_mentions
            WHERE user_id = ? AND brand_name = ?
        """
        params = [current_user["id"], brand_name]

        if platform:
            query += " AND platform = ?"
            params.append(platform)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        mentions = db_manager.execute_query(query, params)

        # 格式化日期
        for m in mentions:
            if m.get("mentioned_at"):
                m["mentioned_at"] = m["mentioned_at"].isoformat() if hasattr(m["mentioned_at"], "isoformat") else str(m["mentioned_at"])
            if m.get("created_at"):
                m["created_at"] = m["created_at"].isoformat() if hasattr(m["created_at"], "isoformat") else str(m["created_at"])

        return BaseResponse(
            message="获取品牌提及记录成功",
            data={
                "mentions": mentions,
                "total": len(mentions),
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.get("/brand/stats", response_model=BaseResponse)
async def get_brand_stats(
    brand_name: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取品牌统计信息

    返回品牌在各平台的提及统计数据。
    """
    try:
        from backend.core.database_config import db_manager

        # 按平台统计
        stats_query = """
            SELECT
                platform,
                COUNT(*) as mention_count,
                SUM(CASE WHEN sentiment = 'positive' THEN 1 ELSE 0 END) as positive_count,
                SUM(CASE WHEN sentiment = 'neutral' THEN 1 ELSE 0 END) as neutral_count,
                SUM(CASE WHEN sentiment = 'negative' THEN 1 ELSE 0 END) as negative_count,
                AVG(score) as avg_score
            FROM geo_brand_mentions
            WHERE user_id = ? AND brand_name = ?
            GROUP BY platform
            ORDER BY mention_count DESC
        """
        platform_stats = db_manager.execute_query(stats_query, [current_user["id"], brand_name])

        # 总览统计
        total_query = """
            SELECT
                COUNT(*) as total_mentions,
                COUNT(DISTINCT platform) as platform_count,
                AVG(score) as avg_score
            FROM geo_brand_mentions
            WHERE user_id = ? AND brand_name = ?
        """
        total_stats = db_manager.execute_query(total_query, [current_user["id"], brand_name])

        return BaseResponse(
            message="获取品牌统计成功",
            data={
                "brand_name": brand_name,
                "total": total_stats[0] if total_stats else {},
                "by_platform": platform_stats,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计失败: {str(e)}")


@router.delete("/brand/mentions/{mention_id}", response_model=BaseResponse)
async def delete_brand_mention(
    mention_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    删除品牌提及记录
    """
    try:
        from backend.core.database_config import db_manager

        # 验证归属
        existing = db_manager.execute_query(
            "SELECT id FROM geo_brand_mentions WHERE id = ? AND user_id = ?",
            [mention_id, current_user["id"]]
        )
        if not existing:
            raise HTTPException(status_code=404, detail="记录不存在")

        db_manager.execute_update(
            "DELETE FROM geo_brand_mentions WHERE id = ?",
            [mention_id]
        )

        return BaseResponse(
            message="删除成功",
            data={"id": mention_id},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.get("/brand/list", response_model=BaseResponse)
async def list_monitored_brands(
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户监控的品牌列表
    """
    try:
        from backend.core.database_config import db_manager

        query = """
            SELECT DISTINCT brand_name, COUNT(*) as mention_count,
                   MAX(created_at) as last_update
            FROM geo_brand_mentions
            WHERE user_id = ?
            GROUP BY brand_name
            ORDER BY mention_count DESC
        """
        brands = db_manager.execute_query(query, [current_user["id"]])

        # 格式化日期
        for b in brands:
            if b.get("last_update"):
                b["last_update"] = b["last_update"].isoformat() if hasattr(b["last_update"], "isoformat") else str(b["last_update"])

        return BaseResponse(
            message="获取品牌列表成功",
            data={"brands": brands},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


# =============================================================================
# 品牌追踪（tracked brands）API
# 与品牌提及（/brand/*）不同：追踪是用户主动添加待监控的品牌列表
# =============================================================================


@router.get("/tracked-brands", response_model=BaseResponse)
async def list_tracked_brands(
    current_user: dict = Depends(get_current_user)
):
    """获取用户追踪的品牌列表（含提及统计）"""
    try:
        from backend.core.database_config import db_manager

        query = """
            SELECT t.id, t.name, t.website, t.status, t.updated_at,
                   COUNT(m.id) as mentions_count,
                   MAX(m.created_at) as last_checked
            FROM geo_tracked_brands t
            LEFT JOIN geo_brand_mentions m
                   ON m.user_id = t.user_id AND m.brand_name = t.name
            WHERE t.user_id = ?
            GROUP BY t.id
            ORDER BY t.created_at DESC
        """
        brands = db_manager.execute_query(query, [current_user["id"]])
        for b in brands:
            if b.get("last_checked"):
                b["last_checked"] = str(b["last_checked"])
            if b.get("updated_at"):
                b["updated_at"] = str(b["updated_at"])

        return BaseResponse(message="获取追踪品牌成功", data={"brands": brands})
    except Exception as e:
        logger.error(f"获取追踪品牌失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取追踪品牌失败: {str(e)}")


@router.post("/tracked-brands", response_model=BaseResponse)
async def add_tracked_brand(
    name: str = Query(..., min_length=1, max_length=200, description="品牌名称"),
    website: Optional[str] = Query(None, max_length=500, description="品牌官网"),
    current_user: dict = Depends(get_current_user)
):
    """添加追踪品牌"""
    try:
        from backend.core.database_config import db_manager

        name = name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="品牌名称不能为空")

        db_manager.execute_update(
            """
            INSERT INTO geo_tracked_brands (user_id, name, website, status)
            VALUES (?, ?, ?, 'active')
            """,
            [current_user["id"], name, website or ""],
        )
        return BaseResponse(message="追踪品牌添加成功", data={"name": name})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加追踪品牌失败: {e}")
        raise HTTPException(status_code=500, detail=f"添加追踪品牌失败: {str(e)}")


@router.delete("/tracked-brands/{brand_id}", response_model=BaseResponse)
async def remove_tracked_brand(
    brand_id: int,
    current_user: dict = Depends(get_current_user)
):
    """移除追踪品牌"""
    try:
        from backend.core.database_config import db_manager

        rows = db_manager.execute_update(
            "DELETE FROM geo_tracked_brands WHERE id = ? AND user_id = ?",
            [brand_id, current_user["id"]],
        )
        if rows == 0:
            raise HTTPException(status_code=404, detail="追踪品牌不存在")
        return BaseResponse(message="追踪品牌已移除")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"移除追踪品牌失败: {e}")
        raise HTTPException(status_code=500, detail=f"移除追踪品牌失败: {str(e)}")


@router.get("/tracked-brands/{brand_id}/trend", response_model=BaseResponse)
async def get_tracked_brand_trend(
    brand_id: int,
    days: int = Query(7, ge=1, le=90),
    current_user: dict = Depends(get_current_user)
):
    """获取追踪品牌提及趋势（按日聚合）"""
    try:
        from backend.core.database_config import db_manager

        brand_rows = db_manager.execute_query(
            "SELECT name FROM geo_tracked_brands WHERE id = ? AND user_id = ?",
            [brand_id, current_user["id"]],
        )
        if not brand_rows:
            raise HTTPException(status_code=404, detail="追踪品牌不存在")
        brand_name = brand_rows[0]["name"]

        from backend.core.sql_time import utc_ago
        rows = db_manager.execute_query(
            """
            SELECT created_at
            FROM geo_brand_mentions
            WHERE user_id = ? AND brand_name = ?
              AND created_at >= ?
            """,
            [current_user["id"], brand_name, utc_ago(days=days)],
        )
        # QA R7 BUG-043: substr(timestamp, ...) 在 PG 上不可用；在 Python 中按日聚合（两种方言一致）
        from collections import Counter
        counts = Counter(str(r["created_at"])[:10] for r in rows if r.get("created_at") is not None)
        trend = [{"date": d, "mentions": n} for d, n in sorted(counts.items())]
        return BaseResponse(message="获取趋势成功", data={"trend": trend, "brand": brand_name})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取品牌趋势失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取品牌趋势失败: {str(e)}")


# =============================================================================
# GEO AI 优化 API
# =============================================================================


class GEOOptimizeRequest(BaseModel):
    """GEO AI 优化请求"""
    content: str
    title: Optional[str] = ""
    target_platform: Optional[str] = None  # 目标平台
    mode: str = "local"  # local: 本地优化, ai: AI 优化
    enable_enhancement: bool = True  # 是否启用增强分析器（E-E-A-T / Schema / 主题集群等）


class GEOOptimizeWithAIRequest(BaseModel):
    """GEO AI 优化请求（强制 AI 模式）"""
    content: str
    title: Optional[str] = ""
    target_platform: Optional[str] = None
    enable_enhancement: bool = True  # 是否启用增强分析器


def get_geo_optimizer_with_adapter() -> "GEOOptimizer":
    """获取配置了 AI 适配器的 GEO 优化器"""
    from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer
    from backend.services.sdk_bridge import ModelManagerAIAdapter

    # 惰性创建 AI 适配器
    ai_adapter = ModelManagerAIAdapter()
    return GEOOptimizer(ai_adapter=ai_adapter)


@router.post("/optimize", response_model=BaseResponse)
async def optimize_geo(
    request: GEOOptimizeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    GEO 优化分析

    生成详细的优化建议，估算优化后的得分。

    - **content**: 待优化内容
    - **title**: 标题（可选）
    - **target_platform**: 目标平台（可选）
    - **mode**: 优化模式
        - 'local': 本地分析模式，返回优化建议（无需 AI API）
        - 'ai': AI 优化模式，生成优化后的内容（需要配置 AI API）
    - **enable_enhancement**: 是否启用增强分析器（默认 True），关闭可提升性能

    返回：
    - **original_score**: 原始 GEO 得分
    - **optimized_score**: 优化后估算得分
    - **improvement**: 提升幅度
    - **suggestions**: 优化建议列表（基础 + 增强）
    - **before_after**: 优化前后对比
    - **platform_specific**: 平台特定建议
    - **enhancement**: 增强分析结果（E-E-A-T / Schema / 主题集群 / 权威性 / 时效性 / 语义关键词 / 多媒体）
    """
    try:
        # 导入优化器
        try:
            from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer
        except ImportError:
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent
            sdk_path = project_root / "autograph-content-sdk"
            if str(sdk_path) not in sys.path:
                sys.path.insert(0, str(sdk_path))
            from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer

        if request.mode == "ai":
            # AI 优化模式
            optimizer = get_geo_optimizer_with_adapter()
            result = await optimizer.optimize_with_ai(
                content=request.content,
                title=request.title or "",
                target_platform=request.target_platform
            )
        else:
            # 本地优化模式
            optimizer = GEOOptimizer(enable_enhancement=request.enable_enhancement)
            result = optimizer.optimize(
                content=request.content,
                title=request.title or "",
                target_platform=request.target_platform
            )

        if not result.get("success", False):
            raise HTTPException(status_code=400, detail=result.get("error", "优化失败"))

        return BaseResponse(
            message="GEO 优化分析完成",
            data={
                "mode": request.mode,
                "original_score": result["original_score"],
                "optimized_score": result["optimized_score"],
                # C-G5：optimized_score/improvement 是「按建议加分」的预测值，
                # 内容尚未被修改；随响应显式标注，避免页面按已达分呈现。
                "optimized_score_is_predicted": True,
                "optimized_score_applied": False,
                "optimized_score_note": (
                    "预测分：按优化建议估算的分数，内容尚未实际修改，不代表已达分"
                ),
                "improvement": result["improvement"],
                "improvement_is_predicted": True,
                "scoring_scope": "GEO",
                "score_basis": result.get("score_basis"),
                "suggestions": result.get("suggestions", []),
                "before_after": result.get("before_after", {}),
                "platform_specific": result.get("platform_specific"),
                "enhancement": result.get("enhancement", {}),
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"GEO 优化失败: {str(e)}")


@router.post("/optimize/ai", response_model=BaseResponse)
async def optimize_geo_with_ai(
    request: GEOOptimizeWithAIRequest,
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.AI_GENERATION)),
):
    """
    GEO AI 优化（强制 AI 模式）

    使用 AI 模型生成优化后的内容，需要配置 AI API 密钥。

    - **content**: 待优化内容
    - **title**: 标题（可选）
    - **target_platform**: 目标平台（可选）
    - **enable_enhancement**: 是否启用增强分析器（默认 True）
    """
    try:
        # 导入优化器
        try:
            from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer
        except ImportError:
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent
            sdk_path = project_root / "autograph-content-sdk"
            if str(sdk_path) not in sys.path:
                sys.path.insert(0, str(sdk_path))
            from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer

        from backend.services.sdk_bridge import ModelManagerAIAdapter

        # 检查是否有可用的 AI 模型
        try:
            from backend.services.ai_model_manager import get_model_manager
            manager = get_model_manager()
            if not manager.has_available_model():
                raise HTTPException(
                    status_code=503,
                    detail="尚未配置可用的 AI 模型供应商，请到 设置 → AI 模型 添加供应商（填写 API Key）并设为默认模型后重试",
                )
        except Exception as model_check_error:
            if isinstance(model_check_error, HTTPException):
                raise
            # 模型管理器初始化失败，继续尝试（可能在第一次调用时才初始化）
            pass

        # 创建带适配器的优化器
        ai_adapter = ModelManagerAIAdapter()
        optimizer = GEOOptimizer(
            ai_adapter=ai_adapter,
            enable_enhancement=request.enable_enhancement,
        )

        result = await optimizer.optimize_with_ai(
            content=request.content,
            title=request.title or "",
            target_platform=request.target_platform
        )

        if not result.get("success", False):
            raise HTTPException(status_code=400, detail=result.get("error", "AI 优化失败"))

        return BaseResponse(
            message="GEO AI 优化完成",
            data={
                "original_score": result["original_score"],
                "optimized_score": result["optimized_score"],
                # C-G5：同上 —— 分数是预测值，内容是否真正改写由 optimized_content 决定，
                # 但 optimized_score 并不等于对 optimized_content 的重新评分。
                "optimized_score_is_predicted": True,
                "optimized_score_applied": False,
                "optimized_score_note": (
                    "预测分：按优化建议估算的分数，不代表对返回内容重新评分的结果"
                ),
                "improvement": result["improvement"],
                "improvement_is_predicted": True,
                "scoring_scope": "GEO",
                "score_basis": result.get("score_basis"),
                "optimized_content": result.get("optimized_content", ""),
                "analysis": result.get("analysis", {}),
                "tokens_used": result.get("tokens_used", 0),
                "cost": result.get("cost", 0.0),
                "model": result.get("model", "unknown"),
                "enhancement": result.get("enhancement", {}),
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"GEO AI 优化失败: {str(e)}")


@router.post("/optimize/local", response_model=BaseResponse)
async def optimize_geo_local(
    request: GEOOptimizeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    GEO 本地优化分析（无需 AI）

    纯本地分析生成优化建议，不调用 AI API。

    - **content**: 待优化内容
    - **title**: 标题（可选）
    - **target_platform**: 目标平台（可选）
    - **focus_areas**: 优先优化领域（如 ['entity', 'citation']）
    - **enable_enhancement**: 是否启用增强分析器（默认 True）
    """
    try:
        # 导入优化器
        try:
            from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer
        except ImportError:
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent
            sdk_path = project_root / "autograph-content-sdk"
            if str(sdk_path) not in sys.path:
                sys.path.insert(0, str(sdk_path))
            from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer

        optimizer = GEOOptimizer(enable_enhancement=request.enable_enhancement)
        result = optimizer.optimize(
            content=request.content,
            title=request.title or "",
            target_platform=request.target_platform
        )

        if not result.get("success", False):
            raise HTTPException(status_code=400, detail=result.get("error", "优化失败"))

        return BaseResponse(
            message="GEO 本地优化分析完成",
            data={
                "original_score": result["original_score"],
                "optimized_score": result["optimized_score"],
                # C-G5：预测分显式标注（本地模式同样不改写内容）
                "optimized_score_is_predicted": True,
                "optimized_score_applied": False,
                "optimized_score_note": (
                    "预测分：按优化建议估算的分数，内容尚未实际修改，不代表已达分"
                ),
                "improvement": result["improvement"],
                "improvement_is_predicted": True,
                "scoring_scope": "GEO",
                "score_basis": result.get("score_basis"),
                "suggestions": result.get("suggestions", []),
                "before_after": result.get("before_after", {}),
                "analysis": result.get("analysis", {}),
                "platform_specific": result.get("platform_specific"),
                "enhancement": result.get("enhancement", {}),
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"GEO 本地优化失败: {str(e)}")


# =============================================================================
# 报告生成 API
# =============================================================================


class GEOReportRequest(BaseModel):
    """GEO 报告生成请求"""
    content: str
    title: Optional[str] = ""
    content_type: Optional[str] = "article"
    platform: Optional[str] = None


class GEOAnalysisReportRequest(BaseModel):
    """GEO 详细分析报告请求"""
    content: str
    title: Optional[str] = ""
    content_type: Optional[str] = "article"
    platform: Optional[str] = None
    include_raw_data: bool = False


@router.post("/report/pdf")
async def generate_geo_pdf_report(
    request: GEOReportRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    生成 GEO 分析 PDF 报告

    - **content**: 内容文本
    - **title**: 内容标题
    - **content_type**: 内容类型（默认 article）
    - **platform**: 目标平台（可选）
    """
    try:
        content_type = request.content_type or "article"
        analyzer = GEOAnalyzer(content_type=content_type)

        # 执行分析
        result = analyzer.analyze(
            content=request.content,
            title=request.title or "",
            platform=request.platform,
            content_type=content_type
        )

        # 生成 PDF
        generator = GEOReportGenerator()
        pdf_bytes = generator.generate(
            analysis_result=result,
            content=request.content,
            title=request.title,
            content_type=content_type
        )

        # 返回 PDF 文件
        from datetime import datetime
        filename = f"geo_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(len(pdf_bytes)),
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"报告生成失败: {str(e)}")


@router.post("/report/detailed", response_model=BaseResponse)
async def generate_geo_detailed_report(
    request: GEOAnalysisReportRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    生成 GEO 详细分析报告（JSON 格式）

    包含完整的分析数据、评分理由和可操作的优化建议。

    - **content**: 内容文本
    - **title**: 内容标题
    - **content_type**: 内容类型
    - **platform**: 目标平台
    - **include_raw_data**: 是否包含原始评分数据
    """
    try:
        content_type = request.content_type or "article"
        analyzer = GEOAnalyzer(content_type=content_type)

        # 执行分析
        result = analyzer.analyze(
            content=request.content,
            title=request.title or "",
            platform=request.platform,
            content_type=content_type
        )

        # 构建详细报告
        report = {
            "metadata": {
                "title": request.title,
                "content_type": content_type,
                "target_platform": request.platform,
                "content_length": len(request.content),
                "generated_at": datetime.now().isoformat(),
            },
            "summary": {
                "score": result["score"],
                "grade": result["grade"],
                "summary": result["summary"],
            },
            "dimensions": {
                "entity": {
                    "score": result["entity_score"].get("score", 0),
                    "details": {
                        "total_entities": result["entity_score"].get("total_entities", 0),
                        "entity_types": result["entity_score"].get("entity_types", {}),
                    },
                    "issues": result["entity_score"].get("issues", []),
                    "tips": result["entity_score"].get("tips", []),
                },
                "citation": {
                    "score": result["citation_score"].get("score", 0),
                    "details": {
                        "faq_count": result["citation_score"].get("faq_count", 0),
                        "data_references": result["citation_score"].get("data_references", 0),
                    },
                    "issues": result["citation_score"].get("issues", []),
                    "tips": result["citation_score"].get("tips", []),
                },
                "structure": {
                    "score": result["structure_score"].get("score", 0),
                    "details": {
                        "heading_count": result["structure_score"].get("heading_count", 0),
                        "list_items": result["structure_score"].get("list_items", 0),
                    },
                    "issues": result["structure_score"].get("issues", []),
                    "tips": result["structure_score"].get("tips", []),
                },
                "readability": {
                    "score": result["readability_score"].get("score", 0),
                    "details": {
                        "avg_sentence_length": result["readability_score"].get("avg_sentence_length", 0),
                    },
                    "issues": result["readability_score"].get("issues", []),
                    "tips": result["readability_score"].get("tips", []),
                },
            },
            "platform_scores": result.get("platform_scores", {}),
            "suggestions": result.get("suggestions", []),
        }

        # 可选：添加原始数据
        if request.include_raw_data:
            report["raw_data"] = result

        return BaseResponse(
            message="详细报告生成成功",
            data=report,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"报告生成失败: {str(e)}")


@router.get("/report/template/{content_type}")
async def get_report_template(
    content_type: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取指定内容类型的报告模板

    - **content_type**: 内容类型（article/post/ad/email/script/summary）

    返回该类型内容的标准结构和评分要点。
    """
    try:
        config = ContentTypeConfig.get_config(content_type)
        if not config:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的内容类型: {content_type}"
            )

        return BaseResponse(
            message="模板获取成功",
            data={
                "content_type": content_type,
                "name": config.name,
                "description": config.description,
                "weight_distribution": {
                    "entity": config.weights.entity,
                    "citation": config.weights.citation,
                    "structure": config.weights.structure,
                    "readability": config.weights.readability,
                },
                "scoring_criteria": {
                    "entity": {
                        "excellent": "≥ 5 个实体，包含多类型",
                        "good": "3-4 个实体，单类型为主",
                        "poor": "< 3 个实体",
                    },
                    "citation": {
                        "excellent": "≥ 2 个 FAQ，数据引用 ≥ 2 处",
                        "good": "1 个 FAQ 或 1 处数据引用",
                        "poor": "无 FAQ 和数据引用",
                    },
                    "structure": {
                        "excellent": "标题层级清晰，列表丰富",
                        "good": "有标题或列表",
                        "poor": "纯段落，无结构",
                    },
                    "readability": {
                        "excellent": "句子平均长度 ≤ 25 字",
                        "good": "句子平均长度 25-35 字",
                        "poor": "句子平均长度 > 35 字",
                    },
                },
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模板失败: {str(e)}")
