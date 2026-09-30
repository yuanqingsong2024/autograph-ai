"""
GEO Brief API 路由

提供 GEO Brief 的 CRUD、导出和转创作中心功能。
F2 GEO Brief 持久化与编辑 [AG-OPT-003]
"""
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.middleware.auth_middleware import get_current_user
from backend.core.database import get_db
from backend.models.schemas import BaseResponse
from backend.services.geo_brief_service import GeoBriefService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/geo/briefs", tags=["GEO Brief"])

# =============================================================================
# Request/Response Models
# =============================================================================

class BriefQuestion(BaseModel):
    """Brief 问题项"""
    id: str = Field(..., description="问题 ID")
    text: str = Field(..., min_length=1, max_length=300, description="问题文本")
    source: str = Field(..., description="来源：keyword_expand / manual / question_set")
    notes: Optional[str] = Field(None, description="要点/答案草稿")
    order: int = Field(..., description="排序")


class CreateBriefRequest(BaseModel):
    """创建 Brief 请求"""
    title: str = Field(..., min_length=1, max_length=300, description="Brief 标题")
    seed_keyword: str = Field(..., min_length=1, max_length=255, description="种子关键词")
    target_platform: Optional[str] = Field(None, description="目标平台：wechat/weibo/xiaohongshu/toutiao")
    questions: List[BriefQuestion] = Field(..., min_length=1, max_length=50, description="问题列表")
    guidelines: Optional[List[str]] = Field(None, description="内容指南")
    notes: Optional[str] = Field(None, description="备注")


class UpdateBriefRequest(BaseModel):
    """更新 Brief 请求"""
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    seed_keyword: Optional[str] = Field(None, min_length=1, max_length=255)
    target_platform: Optional[str] = Field(None, description="空字符串清除平台")
    status: Optional[str] = Field(None, pattern="^(draft|ready|used)$")
    questions: Optional[List[BriefQuestion]] = Field(None)
    guidelines: Optional[List[str]] = Field(None)
    notes: Optional[str] = Field(None)
    if_updated_at: Optional[str] = Field(None, description="乐观锁时间戳")


class BriefResponse(BaseModel):
    """Brief 响应"""
    id: int
    title: str
    seed_keyword: str
    target_platform: Optional[str]
    status: str
    questions: List[Dict[str, Any]]
    guidelines: List[str]
    notes: Optional[str]
    question_source_meta: Optional[Dict[str, Any]]
    question_set_id: Optional[int]
    last_generated_content_id: Optional[int]
    created_at: str
    updated_at: str


class BriefSummary(BaseModel):
    """Brief 摘要（列表用）"""
    id: int
    title: str
    seed_keyword: str
    target_platform: Optional[str]
    status: str
    question_count: int
    updated_at: str


def _brief_to_dict(brief, include_full: bool = False) -> Dict[str, Any]:
    """将 GeoBrief 模型转为字典"""
    import json
    questions = json.loads(brief.questions_json) if brief.questions_json else []
    guidelines = json.loads(brief.guidelines_json) if brief.guidelines_json else []

    data = {
        "id": brief.id,
        "title": brief.title,
        "seed_keyword": brief.seed_keyword,
        "target_platform": brief.target_platform,
        "status": brief.status,
        "question_count": len(questions),
        "guidelines": guidelines,
        "notes": brief.notes,
        "question_source_meta": json.loads(brief.question_source_meta_json) if brief.question_source_meta_json else None,
        "question_set_id": brief.question_set_id,
        "last_generated_content_id": brief.last_generated_content_id,
        "created_at": brief.created_at.isoformat() if brief.created_at else None,
        "updated_at": brief.updated_at.isoformat() if brief.updated_at else None,
    }

    if include_full:
        data["questions"] = questions
    else:
        data["questions"] = []  # 列表接口不返回完整 questions

    return data


# =============================================================================
# Endpoints
# =============================================================================

@router.post("", response_model=BaseResponse, status_code=201)
async def create_brief(
    request: CreateBriefRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    创建 GEO Brief。

    - **title**: Brief 标题（必填，1-300 字）
    - **seed_keyword**: 种子关键词（必填）
    - **target_platform**: 目标平台（可选：wechat/weibo/xiaohongshu/toutiao）
    - **questions**: 问题列表（1-50 条，每条 1-300 字）
    - **guidelines**: 内容指南（可选）
    - **notes**: 备注（可选）
    """
    try:
        service = GeoBriefService(db)
        brief = service.create(
            user_id=int(current_user["id"]),
            title=request.title,
            seed_keyword=request.seed_keyword,
            questions=[q.model_dump() for q in request.questions],
            target_platform=request.target_platform,
            guidelines=request.guidelines,
            notes=request.notes,
            question_source_meta={"engine": "keyword_research_service.expand_keywords"},
        )

        return BaseResponse(
            success=True,
            message="Brief 已创建",
            data=_brief_to_dict(brief, include_full=True)
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"创建 Brief 失败: {e}")
        raise HTTPException(status_code=500, detail="创建 Brief 失败")


@router.get("", response_model=BaseResponse)
async def list_briefs(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    q: Optional[str] = Query(None, description="搜索关键词"),
    status: Optional[str] = Query(None, pattern="^(draft|ready|used)$", description="状态过滤"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    列出用户的 GEO Brief。

    - **page**: 页码（默认 1）
    - **page_size**: 每页数量（默认 20，最大 100）
    - **q**: 搜索标题或种子关键词
    - **status**: 按状态过滤（draft/ready/used）
    """
    service = GeoBriefService(db)
    briefs, total = service.list(
        user_id=int(current_user["id"]),
        page=page,
        page_size=page_size,
        q=q,
        status=status,
    )

    return BaseResponse(
        success=True,
        message="查询成功",
        data={
            "items": [_brief_to_dict(b) for b in briefs],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/{brief_id}", response_model=BaseResponse)
async def get_brief(
    brief_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取 GEO Brief 详情。

    - **brief_id**: Brief ID
    """
    service = GeoBriefService(db)
    brief = service.get(brief_id, int(current_user["id"]))
    if not brief:
        raise HTTPException(status_code=404, detail="BRIEF_NOT_FOUND")

    return BaseResponse(
        success=True,
        message="查询成功",
        data=_brief_to_dict(brief, include_full=True)
    )


@router.patch("/{brief_id}", response_model=BaseResponse)
async def update_brief(
    brief_id: int,
    request: UpdateBriefRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    更新 GEO Brief。

    支持部分更新。以下字段可选：
    - **title**: 标题
    - **seed_keyword**: 种子关键词
    - **target_platform**: 目标平台（空字符串清除）
    - **status**: 状态（draft/ready/used）
    - **questions**: 问题列表
    - **guidelines**: 内容指南
    - **notes**: 备注
    - **if_updated_at**: 乐观锁时间戳（ISO 格式），不一致时返回 409

    返回 409 BRIEF_CONFLICT 表示数据已被其他请求修改。
    """
    try:
        # 过滤掉 None 值
        update_data = {k: v for k, v in request.model_dump().items() if v is not None}
        if "questions" in update_data:
            update_data["questions"] = [q for q in update_data["questions"]]

        service = GeoBriefService(db)
        brief = service.update(
            brief_id=brief_id,
            user_id=int(current_user["id"]),
            **update_data
        )
        if not brief:
            raise HTTPException(status_code=404, detail="BRIEF_NOT_FOUND")

        return BaseResponse(
            success=True,
            message="更新成功",
            data=_brief_to_dict(brief, include_full=True)
        )
    except ValueError as e:
        error_msg = str(e)
        if error_msg == "BRIEF_CONFLICT":
            raise HTTPException(status_code=409, detail="BRIEF_CONFLICT")
        raise HTTPException(status_code=422, detail=error_msg)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新 Brief 失败: {e}")
        raise HTTPException(status_code=500, detail="更新 Brief 失败")


@router.delete("/{brief_id}", status_code=204)
async def delete_brief(
    brief_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    删除 GEO Brief。

    - **brief_id**: Brief ID
    """
    service = GeoBriefService(db)
    deleted = service.delete(brief_id, int(current_user["id"]))
    if not deleted:
        raise HTTPException(status_code=404, detail="BRIEF_NOT_FOUND")
    return None


@router.get("/{brief_id}/export")
async def export_brief(
    brief_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    导出 GEO Brief 为 Markdown 文件。

    - **brief_id**: Brief ID
    - **format**: 固定为 md

    返回 text/markdown 格式文件。
    """
    service = GeoBriefService(db)
    brief = service.get(brief_id, int(current_user["id"]))
    if not brief:
        raise HTTPException(status_code=404, detail="BRIEF_NOT_FOUND")

    markdown = service.render_markdown(brief)

    # 生成文件名（ASCII 安全）
    filename = f"brief-{brief_id}.md"

    from fastapi.responses import Response
    return Response(
        content=markdown.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}"
        }
    )


@router.post("/{brief_id}/generation-seed", response_model=BaseResponse)
async def generate_seed(
    brief_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取创作中心生成所需的 Seed。

    返回适合写入 workflow store 的 seed 对象，包含：
    - **suggestedTitle**: 建议标题
    - **summary**: 摘要
    - **keywords**: 关键词
    - **geoSuggestions**: GEO 建议
    - **additionalRequirements**: Brief Markdown（限制 4000 字符）
    - **briefId**: Brief ID
    - **sourceTopic**: 来源信息

    - **brief_id**: Brief ID
    """
    service = GeoBriefService(db)
    brief = service.get(brief_id, int(current_user["id"]))
    if not brief:
        raise HTTPException(status_code=404, detail="BRIEF_NOT_FOUND")

    seed = service.build_generation_seed(brief)

    return BaseResponse(
        success=True,
        message="生成 Seed 成功",
        data=seed
    )
