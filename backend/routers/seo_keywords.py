"""SEO keyword endpoints."""
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Body, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from backend.middleware.auth_middleware import get_current_user
from backend.core.database import get_db
from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.models.db_models import SavedKeyword

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/seo/keywords", tags=["关键词研究"])


def _user_id(user: dict) -> int:
    return int(user["id"])


# =============================================================================
# 可测试的辅助函数（供测试和其他模块调用）
# =============================================================================

async def _add_tracked_keyword(keyword: str, user_id: int, db: Session) -> Dict[str, Any]:
    """添加追踪关键词（核心逻辑）

    P1b §3.2/§11：写入 organization_id（Session 语境解析组织归属，用
    get_user_org_by_session —— 直接调 get_user_org_by_db 会静默失败恒 None）。
    解析失败抛错（禁 except→None 静默降级 → 组织级额度失效无感知）。
    """
    from backend.services.org_context import get_user_org_by_session

    org_info = get_user_org_by_session(db, user_id)
    organization_id = int(org_info["id"]) if org_info else None
    row = SavedKeyword(user_id=user_id, organization_id=organization_id, keyword=keyword.strip(), tags="[]")
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "keyword": row.keyword, "target_url": None, "added_at": (row.created_at or datetime.now()).isoformat()}


async def _get_tracked_keywords(user_id: int, db: Session) -> Dict[str, List]:
    """获取追踪关键词列表（核心逻辑）—— P1b §3.3 按 organization_id 过滤（组织级）。

    ⚠️ 只加列不改查询 = 额度绕过口：若仍按 user_id 过滤，「组织级 5 个」
    退化成「每人各 5 个」。用户归属组织 → 按组织过滤；无组织（个人用户）
    保持按 user_id 过滤（既有语义）。
    """
    from backend.services.org_context import get_user_org_by_session

    org_info = get_user_org_by_session(db, user_id)
    if org_info:
        org_id = int(org_info["id"])
        rows = (
            db.query(SavedKeyword)
            .filter(SavedKeyword.organization_id == org_id)
            .order_by(SavedKeyword.created_at.desc())
            .all()
        )
    else:
        rows = (
            db.query(SavedKeyword)
            .filter(SavedKeyword.user_id == user_id)
            .order_by(SavedKeyword.created_at.desc())
            .all()
        )
    return {"keywords": [{"id": row.id, "keyword": row.keyword, "target_url": None, "search_volume": row.search_volume, "current_rank": None, "previous_rank": None, "change": None, "last_updated": None} for row in rows]}


async def _remove_tracked_keyword(keyword_id: int, user_id: int, db: Session) -> bool:
    """移除追踪关键词（核心逻辑）—— 组织级（决策 18：同组织任意成员可管理本组织记录）。"""
    from backend.services.org_context import get_user_org_by_session

    org_info = get_user_org_by_session(db, user_id)
    if org_info:
        org_id = int(org_info["id"])
        row = (
            db.query(SavedKeyword)
            .filter(SavedKeyword.id == keyword_id, SavedKeyword.organization_id == org_id)
            .first()
        )
    else:
        row = db.query(SavedKeyword).filter(SavedKeyword.id == keyword_id, SavedKeyword.user_id == user_id).first()
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


# =============================================================================
# API 端点
# =============================================================================

async def _expand_keywords_core(seed_keyword: str, limit: int, user_id: int) -> Dict[str, Any]:
    """关键词发现/研究/建议三个端点的共用内核。

    BE-1 B-S2：此前三个端点是硬编码占位桩（恒返回「provider 未配置」），
    实际上关键词研究完全不依赖外部 AI provider —— 复用与 /keywords/expand
    同一套 KeywordResearchService（规则扩展：相关搜索 + 语义 + 长尾），
    无需任何 API 密钥即可运行。占位桩让功能从未真正可用。

    provider 字段如实标注为 builtin，告知调用方数据来源是内置研究引擎
    （非外部 AI 供应商），避免「0 provider = 不可用」的误读。
    """
    from backend.services.keyword_research_service import KeywordResearchService

    service = KeywordResearchService()
    result = await service.expand_keywords(
        seed_keyword=seed_keyword,
        max_results=limit,
        user_id=user_id,
    )
    return result


# 疑问词前缀：出现即判为信息型（informational）
_QUESTION_PREFIXES = ("如何", "怎么", "什么", "为什么", "哪个", "哪些", "是否", "how ", "what ", "why ", "which ")
# 交易型信号：明确指向「买/价/优惠」
_TRANSACTIONAL_MARKERS = ("多少钱", "价格", "报价", "购买", "下载", "优惠", "免费", "price", "buy", "download", "discount")
# 商业型信号：选购比较
_COMMERCIAL_MARKERS = ("哪个好", "对比", "评测", "推荐", "排行", "替代", "vs", "review", "best ", "compare")


def _derive_intent(keyword: str, seed_keyword: str) -> str:
    """由关键词形态**确定性推导**搜索意图（非猜测、非随机填充）。

    推导依据（纯规则，可复现）：
      - 与种子词完全相同 → navigational（导航型：用户直接找该对象）
      - 含疑问词 → informational（信息型）
      - 含价格/购买类词 → transactional（交易型）
      - 含对比/评测类词 → commercial（商业型）
      - 其余 → informational（信息型兜底：扩展词都是围绕主题的了解型查询）

    返回值集合与前端 getIntentLabel 的映射一致：
    navigational / informational / transactional / commercial。
    """
    kw = (keyword or "").strip().lower()
    seed = (seed_keyword or "").strip().lower()
    if kw and kw == seed:
        return "navigational"
    if any(marker in kw for marker in _TRANSACTIONAL_MARKERS):
        return "transactional"
    if any(marker in kw for marker in _COMMERCIAL_MARKERS):
        return "commercial"
    if kw.startswith(_QUESTION_PREFIXES):
        return "informational"
    return "informational"


def _build_keyword_rows(
    keywords: List[str],
    metrics: Dict[str, Dict[str, Any]],
    seed_keyword: str,
) -> List[Dict[str, Any]]:
    """把「关键词字符串 + 已校验指标」组装成前端契约要求的对象行。

    契约（FE-R2a 依赖）：{keyword, search_volume, competition, intent, cpc,
    search_volume_unit, cpc_currency}

    ⛔ 只输出**指标齐全**的关键词：没有真实搜索量/竞争度/CPC 的词直接丢弃，
    绝不补 0 / 补空串凑数 —— 那正是 B-S2 的「20 行空壳」根因。
    """
    rows: List[Dict[str, Any]] = []
    for kw in keywords:
        metric = metrics.get(kw)
        if not metric:
            continue
        volume = metric.get("search_volume")
        competition = metric.get("competition")
        cpc = metric.get("cpc")
        if volume is None or not competition or cpc is None:
            continue
        rows.append(
            {
                "keyword": kw,
                "search_volume": volume,
                # 单位随值下发，前端不再拼「/月」到空值后面
                "search_volume_unit": "/月",
                "competition": competition,
                "intent": _derive_intent(kw, seed_keyword),
                "cpc": cpc,
                "cpc_currency": metric.get("currency") or "CNY",
            }
        )
    return rows


@router.get("/discover", response_model=BaseResponse)
async def discover_keywords(seed_keyword: str = Query(..., min_length=1), limit: int = Query(20, ge=1, le=200), current_user: dict = Depends(get_current_user)):
    """关键词发现：内置规则扩展 + 真实指标数据源（B-S2 / N7）。

    修复前：`expand_keywords()` 的字符串数组被原样透传，前端按对象属性取值
    全为 undefined ⇒ 渲染成「/月」「¥」空壳。

    修复后：
      1. 关键词由内置研究引擎产出（真实，非占位）；
      2. 搜索量 / 竞争度 / CPC 必须来自**已配置的指标数据源**（DataForSEO，
         复用既有 `DATAFORSEO_API_KEY` 通道），未配置时返回**可读错误**
         （结构化写明缺哪个配置项、去哪配），⛔ 不返回空壳行；
      3. 每条结果的五个字段均非空，且带单位/币种。

    响应契约（FE-R2a 依赖，稳定）：
      data.keywords: [{keyword, search_volume, search_volume_unit, competition,
                       intent, cpc, cpc_currency}]
      data.provider: 关键词来源，恒为 "builtin"（内置引擎，非外部 AI 供应商）
      data.metrics_provider: "dataforseo" | "not_configured" | "unavailable"
      data.metrics_available: bool（是否带真实指标；False 时 keywords 恒为空）
      data.missing_config: [str]（缺哪些配置项；仅在未配置时非空）
      data.next_action: str（去哪配；仅在未配置时非空）
    """
    from backend.services.keyword_metrics_provider import (
        DATAFORSEO_KEY_ENV,
        KeywordMetricsInvalidError,
        KeywordMetricsNotConfiguredError,
        KeywordMetricsProvider,
    )

    def _payload(**extra: Any) -> Dict[str, Any]:
        base = {
            "keywords": [],
            "groups": {},
            "intent_distribution": {},
            # 关键词来源恒为内置引擎：修复的是「字段为空」，不是「引擎不可用」
            "provider": "builtin",
            "metrics_provider": None,
            "metrics_available": False,
            "missing_config": [],
            "next_action": "",
        }
        base.update(extra)
        return base

    try:
        result = await _expand_keywords_core(seed_keyword, limit, _user_id(current_user))
        keywords = [kw for kw in result.get("keywords", []) if isinstance(kw, str) and kw.strip()]

        provider = KeywordMetricsProvider()
        metrics = await provider.fetch_metrics(keywords, language="zh")
        rows = _build_keyword_rows(keywords, metrics, seed_keyword)

        if not rows:
            # 指标源可用但一条都对不上 ⇒ 如实报错，不回空壳
            return BaseResponse(
                success=False,
                message=(
                    f"关键词发现未返回可用结果：指标数据源未覆盖本次扩展出的 {len(keywords)} 个关键词，"
                    "请更换种子词或稍后重试"
                ),
                data=_payload(
                    groups=result.get("categories", {}),
                    intent_distribution=result.get("intent_distribution", {}),
                    metrics_provider="dataforseo",
                    candidate_count=len(keywords),
                ),
            )

        return BaseResponse(
            message=f"关键词发现完成，共 {len(rows)} 条（含搜索量/竞争度/意图/CPC）",
            data=_payload(
                keywords=rows,
                groups=result.get("categories", {}),
                intent_distribution=result.get("intent_distribution", {}),
                metrics_provider="dataforseo",
                metrics_available=True,
                candidate_count=len(keywords),
            ),
        )
    except KeywordMetricsNotConfiguredError as e:
        # 未配置数据源：可读、可操作、不返回空壳
        logger.warning("关键词发现被阻断（指标数据源未配置）: %s", e)
        return BaseResponse(
            success=False,
            message=str(e),
            data=_payload(
                metrics_provider="not_configured",
                missing_config=[DATAFORSEO_KEY_ENV],
                next_action="设置 → API 服务 → 配置 DataForSEO API Key",
            ),
        )
    except KeywordMetricsInvalidError as e:
        logger.warning("关键词发现失败（指标数据源异常）: %s", e)
        return BaseResponse(
            success=False,
            message=str(e),
            data=_payload(metrics_provider="unavailable"),
        )
    except Exception as e:
        logger.warning("关键词发现失败: %s", e)
        return BaseResponse(
            success=False,
            message="关键词发现失败：内置研究引擎暂时不可用，请稍后重试；若持续失败请联系管理员检查服务日志",
            data=_payload(),
        )


@router.get("/research", response_model=BaseResponse)
async def research_keyword(keyword: str = Query(..., min_length=1), current_user: dict = Depends(get_current_user)):
    """关键词研究：扩展 + 竞争度 + 语义分组。"""
    try:
        from backend.services.keyword_research_service import KeywordResearchService

        uid = _user_id(current_user)
        result = await _expand_keywords_core(keyword, 50, uid)

        # 竞争度分析（尽力而为：SERP 抓取失败时 analyze 返回 data_available=False，不抛错）
        service = KeywordResearchService()
        try:
            difficulty = await service.analyze_keyword_difficulty(keyword)
        except Exception as de:
            logger.warning("关键词竞争度分析失败: %s", de)
            difficulty = None

        # 语义分组（尽力而为）
        try:
            grouping = await service.group_keywords(result.get("keywords", []), strategy="semantic")
        except Exception as ge:
            logger.warning("关键词分组失败: %s", ge)
            grouping = {"groups": [], "ungrouped": []}

        return BaseResponse(
            message="关键词研究完成",
            data={
                "keyword": keyword,
                "basic_info": difficulty,
                "suggestions": result.get("keywords", []),
                "groups": grouping.get("groups", []),
                "intent_distribution": result.get("intent_distribution", {}),
                "provider": "builtin",
            },
        )
    except Exception as e:
        logger.warning("关键词研究失败: %s", e)
        return BaseResponse(
            success=False,
            message="关键词研究失败：内置研究引擎暂时不可用，请稍后重试；若持续失败请联系管理员检查服务日志",
            data={"keyword": keyword, "basic_info": None, "suggestions": [], "provider": None},
        )


@router.get("/track", response_model=BaseResponse)
async def get_tracked_keywords(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    data = await _get_tracked_keywords(_user_id(current_user), db)
    return BaseResponse(message="获取成功", data=data)


@router.post("/track", response_model=BaseResponse)
async def add_tracked_keyword(
    request: Optional[Any] = Body(None),
    keyword: Optional[str] = Query(None),
    target_url: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 支持 Query、Body(dict) 和直接传值(str) 三种参数格式
    if isinstance(request, str):
        actual_keyword = request
    else:
        actual_keyword = keyword or (request.get("keyword") if request else None)
    if not actual_keyword:
        raise HTTPException(status_code=400, detail="缺少 keyword 参数")

    # P1b §3.4：关键词额度校验（资源总量型 403 PLAN_LIMIT_EXCEEDED）——
    # 插在入参解析之后、写入之前；限额取 limits.max_keywords（禁 keyword_expand）。
    # 解析组织归属（Session 兼容）→ 无组织个人用户按 free 5 个兜底（既有语义）。
    from backend.services.resource_quota import check_and_raise
    from backend.services.org_context import get_user_org_by_session

    uid = _user_id(current_user)
    org_info = get_user_org_by_session(db, uid)
    check_and_raise(
        db_manager,
        feature="keyword",
        user_id=uid,
        org_id=int(org_info["id"]) if org_info else None,
        delta=1,
    )

    data = await _add_tracked_keyword(actual_keyword, uid, db)
    return BaseResponse(message="关键词已添加追踪", data=data)


@router.delete("/track/{keyword_id}", response_model=BaseResponse)
async def remove_tracked_keyword(keyword_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    success = await _remove_tracked_keyword(keyword_id, _user_id(current_user), db)
    if not success:
        return BaseResponse(success=False, message="关键词不存在")
    return BaseResponse(message="关键词已移除追踪")


@router.get("/suggestions", response_model=BaseResponse)
async def get_keyword_suggestions(content: str = Query(..., min_length=1), limit: int = Query(10, ge=1, le=100), current_user: dict = Depends(get_current_user)):
    """基于内容生成关键词建议：复用内置研究引擎（规则扩展，无需 AI provider）。"""
    try:
        # 截断超长 content 作为种子（规则扩展以 content 为主体词，避免超长查询）
        seed = content.strip()[:40] or content.strip()
        result = await _expand_keywords_core(seed, limit, _user_id(current_user))
        suggestions = result.get("keywords", [])[:limit]
        return BaseResponse(
            message="关键词建议生成完成" if suggestions else "未能生成关键词建议，请提供更具体的内容",
            data={"suggestions": suggestions, "provider": "builtin"},
        )
    except Exception as e:
        logger.warning("关键词建议生成失败: %s", e)
        return BaseResponse(
            success=False,
            message="关键词建议生成失败：内置研究引擎暂时不可用，请稍后重试；若持续失败请联系管理员检查服务日志",
            data={"suggestions": [], "provider": None},
        )
