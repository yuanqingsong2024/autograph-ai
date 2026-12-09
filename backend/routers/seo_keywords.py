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


@router.get("/discover", response_model=BaseResponse)
async def discover_keywords(seed_keyword: str = Query(..., min_length=1), limit: int = Query(20, ge=1, le=200), current_user: dict = Depends(get_current_user)):
    """关键词发现：基于种子词规则扩展 + 按意图分组。"""
    try:
        result = await _expand_keywords_core(seed_keyword, limit, _user_id(current_user))
        keywords = result.get("keywords", [])
        return BaseResponse(
            message="关键词发现完成" if keywords else "未发现相关关键词，请尝试其他种子词",
            data={
                "keywords": keywords,
                "groups": result.get("categories", {}),
                "intent_distribution": result.get("intent_distribution", {}),
                "provider": "builtin",
            },
        )
    except Exception as e:
        logger.warning("关键词发现失败: %s", e)
        return BaseResponse(
            success=False,
            message="关键词发现失败：内置研究引擎暂时不可用，请稍后重试；若持续失败请联系管理员检查服务日志",
            data={"keywords": [], "groups": {}, "provider": None},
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
