"""SEO keyword endpoints."""
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Body, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from backend.middleware.auth_middleware import get_current_user
from backend.core.database import get_db
from backend.models.schemas import BaseResponse
from backend.models.db_models import SavedKeyword

router = APIRouter(prefix="/api/v1/seo/keywords", tags=["关键词研究"])


def _user_id(user: dict) -> int:
    return int(user["id"])


# =============================================================================
# 可测试的辅助函数（供测试和其他模块调用）
# =============================================================================

async def _add_tracked_keyword(keyword: str, user_id: int, db: Session) -> Dict[str, Any]:
    """添加追踪关键词（核心逻辑）"""
    row = SavedKeyword(user_id=user_id, keyword=keyword.strip(), tags="[]")
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "keyword": row.keyword, "target_url": None, "added_at": (row.created_at or datetime.now()).isoformat()}


async def _get_tracked_keywords(user_id: int, db: Session) -> Dict[str, List]:
    """获取追踪关键词列表（核心逻辑）"""
    rows = db.query(SavedKeyword).filter(SavedKeyword.user_id == user_id).order_by(SavedKeyword.created_at.desc()).all()
    return {"keywords": [{"id": row.id, "keyword": row.keyword, "target_url": None, "search_volume": row.search_volume, "current_rank": None, "previous_rank": None, "change": None, "last_updated": None} for row in rows]}


async def _remove_tracked_keyword(keyword_id: int, user_id: int, db: Session) -> bool:
    """移除追踪关键词（核心逻辑）"""
    row = db.query(SavedKeyword).filter(SavedKeyword.id == keyword_id, SavedKeyword.user_id == user_id).first()
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


# =============================================================================
# API 端点
# =============================================================================

@router.get("/discover", response_model=BaseResponse)
async def discover_keywords(seed_keyword: str = Query(..., min_length=1), limit: int = Query(20, ge=1, le=200), current_user: dict = Depends(get_current_user)):
    return BaseResponse(message="关键词发现 provider 未配置", data={"keywords": [], "groups": [], "provider": None})


@router.get("/research", response_model=BaseResponse)
async def research_keyword(keyword: str = Query(..., min_length=1), current_user: dict = Depends(get_current_user)):
    return BaseResponse(message="关键词研究 provider 未配置", data={"keyword": keyword, "basic_info": None, "suggestions": [], "provider": None})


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

    data = await _add_tracked_keyword(actual_keyword, _user_id(current_user), db)
    return BaseResponse(message="关键词已添加追踪", data=data)


@router.delete("/track/{keyword_id}", response_model=BaseResponse)
async def remove_tracked_keyword(keyword_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    success = await _remove_tracked_keyword(keyword_id, _user_id(current_user), db)
    if not success:
        return BaseResponse(success=False, message="关键词不存在")
    return BaseResponse(message="关键词已移除追踪")


@router.get("/suggestions", response_model=BaseResponse)
async def get_keyword_suggestions(content: str = Query(..., min_length=1), limit: int = Query(10, ge=1, le=100), current_user: dict = Depends(get_current_user)):
    return BaseResponse(message="关键词建议 provider 未配置", data={"suggestions": [], "provider": None})
