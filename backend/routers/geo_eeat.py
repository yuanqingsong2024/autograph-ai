"""
E-E-A-T 清单 API 路由

提供 E-E-A-T 分析和清单 CRUD 功能。
F1 E-E-A-T 真清单与 Dashboard 去假 [AG-OPT-004]
"""
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse
from backend.core.database import get_db
from backend.services.eeat_checklist_service import EEATChecklistService

# G0-5: F6 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/geo/eeat", tags=["E-E-A-T 清单"])

# =============================================================================
# Request/Response Models
# =============================================================================

class EEATMetadata(BaseModel):
    """E-E-A-T 分析元数据"""
    author: Optional[str] = Field(None, description="作者姓名")
    author_bio: Optional[str] = Field(None, description="作者简介")
    publish_date: Optional[str] = Field(None, description="发布日期 YYYY-MM-DD")
    update_date: Optional[str] = Field(None, description="更新日期 YYYY-MM-DD")
    organization: Optional[str] = Field(None, description="所属机构")
    organization_info: Optional[str] = Field(None, description="机构信息")


class EEATAnalyzeRequest(BaseModel):
    """E-E-A-T 分析请求"""
    content: str = Field(..., min_length=1, max_length=50000, description="正文内容（必填）")
    title: Optional[str] = Field(None, max_length=500, description="文章标题")
    url: Optional[str] = Field(None, max_length=1000, description="文章 URL")
    html: Optional[str] = Field(None, max_length=500000, description="页面 HTML（可选，粘贴后直接解析 JSON-LD）")
    metadata: Optional[EEATMetadata] = Field(None, description="元数据")


class ItemStateUpdate(BaseModel):
    """清单项状态更新"""
    state: str = Field(..., pattern="^(todo|done|na)$", description="状态：todo/done/na")
    note: Optional[str] = Field(None, description="备注")


class CreateChecklistRequest(BaseModel):
    """创建清单请求"""
    content: str = Field(..., min_length=1, max_length=50000, description="正文内容")
    title: Optional[str] = Field(None, max_length=500, description="标题")
    url: Optional[str] = Field(None, max_length=1000, description="URL")
    metadata: Optional[EEATMetadata] = Field(None, description="元数据")
    source: str = Field("manual", description="来源：manual/geo_optimize/post_generate/generated_content")
    content_id: Optional[int] = Field(None, description="关联的 generated_content id")


class UpdateChecklistRequest(BaseModel):
    """更新清单请求"""
    title: Optional[str] = Field(None, max_length=500)
    item_states: Optional[Dict[str, ItemStateUpdate]] = Field(None, description="项状态字典")


class ReanalyzeRequest(BaseModel):
    """重新分析请求"""
    content: Optional[str] = Field(None, min_length=1, max_length=50000)
    metadata: Optional[EEATMetadata] = Field(None)


# =============================================================================
# Endpoints
# =============================================================================

@router.post("/analyze", response_model=BaseResponse)
async def analyze_eeat(
    request: EEATAnalyzeRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
    # G0-5: F6 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.EEAT_ANALYZE)),
):
    """
    分析正文 E-E-A-T（只检测不落库）

    # QUOTA: eeat_analyze (F6)
    """
    try:
        service = EEATChecklistService(db)
        metadata_dict = request.metadata.model_dump() if request.metadata else None

        # P1-7: 解析 JSON-LD 机构/作者信号（仅展示，不参与评分）
        # 优先级：粘贴 HTML > 抓取 URL > 无（降级为「未检出」）
        from backend.services.jsonld_signal_extractor import (
            extract_signals_from_html,
            extract_signals_from_url,
        )
        if request.html:
            jsonld_signals = extract_signals_from_html(request.html)
        elif request.url:
            jsonld_signals = await extract_signals_from_url(request.url)
        else:
            jsonld_signals = {"status": "not_found", "reason": "未提供 HTML 或 URL"}

        result = service.analyze(
            content=request.content,
            title=request.title,
            url=request.url,
            metadata=metadata_dict,
        )
        result["jsonld_signals"] = jsonld_signals

        return BaseResponse(
            success=True,
            message="检测完成",
            data=result,
        )

    except Exception as e:
        logger.error(f"E-E-A-T 分析失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="EEAT_ANALYZE_FAILED")


@router.post("/checklists", response_model=BaseResponse, status_code=201)
async def create_checklist(
    request: CreateChecklistRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
):
    """保存 E-E-A-T 清单"""
    try:
        user_id = int(current_user["id"])
        service = EEATChecklistService(db)
        metadata_dict = request.metadata.model_dump() if request.metadata else None

        checklist = service.create(
            user_id=user_id,
            content=request.content,
            title=request.title,
            url=request.url,
            metadata=metadata_dict,
            source=request.source,
            content_id=request.content_id,
        )

        return BaseResponse(
            success=True,
            message="已保存",
            data={
                "id": checklist.id,
                "overall_score": checklist.overall_score,
                "done_count": checklist.done_count,
                "total_items": checklist.total_items,
                "updated_at": checklist.updated_at.isoformat() if checklist.updated_at else None,
            },
        )

    except Exception as e:
        logger.error(f"创建清单失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="CREATE_CHECKLIST_FAILED")


@router.get("/checklists", response_model=BaseResponse)
async def list_checklists(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: Optional[str] = Query(None, description="搜索标题"),
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
):
    """列出用户的清单"""
    user_id = int(current_user["id"])
    service = EEATChecklistService(db)

    result = service.list_checklists(
        user_id=user_id,
        page=page,
        page_size=page_size,
        q=q,
    )

    return BaseResponse(success=True, message="获取成功", data=result)


@router.get("/checklists/{checklist_id}", response_model=BaseResponse)
async def get_checklist(
    checklist_id: int,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
):
    """获取单个清单详情"""
    user_id = int(current_user["id"])
    service = EEATChecklistService(db)

    checklist = service.get_checklist(checklist_id, user_id)
    if not checklist:
        raise HTTPException(status_code=404, detail="EEAT_CHECKLIST_NOT_FOUND")

    return BaseResponse(
        success=True,
        message="获取成功",
        data=service._to_dict(checklist, include_content=True),
    )


@router.patch("/checklists/{checklist_id}", response_model=BaseResponse)
async def update_checklist(
    checklist_id: int,
    request: UpdateChecklistRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
):
    """更新清单（标题、勾选状态）"""
    user_id = int(current_user["id"])
    service = EEATChecklistService(db)

    # 转换 item_states
    item_states = None
    if request.item_states is not None:
        item_states = {
            k: {
                "state": v.state,
                "note": v.note or "",
                "updated_at": "",
            }
            for k, v in request.item_states.items()
        }

    checklist = service.update_checklist(
        checklist_id=checklist_id,
        user_id=user_id,
        title=request.title,
        item_states=item_states,
    )

    if not checklist:
        raise HTTPException(status_code=404, detail="EEAT_CHECKLIST_NOT_FOUND")

    return BaseResponse(success=True, message="更新成功", data=service._to_dict(checklist))


@router.post("/checklists/{checklist_id}/reanalyze", response_model=BaseResponse)
async def reanalyze_checklist(
    checklist_id: int,
    request: ReanalyzeRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
    # G0-5: F6 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.EEAT_ANALYZE)),
):
    """
    重新分析：保留人工勾选状态，重新计算自动项

    # QUOTA: eeat_analyze (F6)
    """
    user_id = int(current_user["id"])
    service = EEATChecklistService(db)

    metadata_dict = request.metadata.model_dump() if request.metadata else None

    checklist = service.reanalyze(
        checklist_id=checklist_id,
        user_id=user_id,
        content=request.content,
        metadata=metadata_dict,
    )

    if not checklist:
        raise HTTPException(status_code=404, detail="EEAT_CHECKLIST_NOT_FOUND")

    return BaseResponse(
        success=True,
        message="重新分析完成",
        data=service._to_dict(checklist, include_content=True),
    )


@router.delete("/checklists/{checklist_id}", status_code=204)
async def delete_checklist(
    checklist_id: int,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
):
    """删除清单"""
    user_id = int(current_user["id"])
    service = EEATChecklistService(db)

    success = service.delete_checklist(checklist_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="EEAT_CHECKLIST_NOT_FOUND")

    return None


@router.get("/summary", response_model=BaseResponse)
async def get_summary(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
):
    """获取 Dashboard 摘要（最近检测均值）"""
    user_id = int(current_user["id"])
    service = EEATChecklistService(db)

    summary = service.get_summary(user_id)
    return BaseResponse(success=True, message="获取成功", data=summary)
