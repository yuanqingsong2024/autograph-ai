"""可信 GEO 问题集冻结路由（真实 GEOQuestionService）。"""

from typing import Any

from fastapi import APIRouter, Depends

from backend.middleware.auth_middleware import get_current_user
from backend.routers.geo_promotion_support import error, not_found, response, user_id
from backend.schemas.geo_trusted import BaseResponse, GEOErrorCode, QuestionSetFreeze, QuestionSetResponse
from backend.services.geo_question_service import (
    GEOQuestionService,
    QuestionSetHashConflictError,
    QuestionSetImmutableError,
    get_geo_question_service,
)
from backend.repositories.geo_sampling_repository import GEOStateError


router = APIRouter()


def question_set_response(question_set: Any) -> QuestionSetResponse:
    return QuestionSetResponse(
        id=question_set.id,
        campaign_id=question_set.campaign_id,
        brand_profile_id=question_set.brand_profile_id,
        name=question_set.name,
        locale=question_set.locale,
        version=question_set.version,
        status=question_set.status,
        set_hash=question_set.set_hash,
        created_at=question_set.created_at,
    )


@router.post("/question-sets/{set_id}/freeze", response_model=BaseResponse)
async def freeze_question_set(
    set_id: int,
    payload: QuestionSetFreeze,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOQuestionService = Depends(get_geo_question_service),
) -> BaseResponse | Any:
    """冻结非空问题集并生成稳定哈希。"""
    owner_id = user_id(current_user)
    try:
        question_set = service.freeze_question_set(owner_id, set_id)
    except QuestionSetHashConflictError as exc:
        # 内容完全相同 ⇒ set_hash 唯一约束冲突（uq_question_set_hash），转业务语义 409。
        # 必须先于 GEOStateError 捕获：它是 GEOStateError 子类，否则会被通用分支盖掉错误码。
        return error(409, str(exc), GEOErrorCode.QUESTION_SET_HASH_CONFLICT)
    except QuestionSetImmutableError as exc:
        return error(409, str(exc), GEOErrorCode.QUESTION_SET_IMMUTABLE)
    except GEOStateError as exc:
        return error(409, str(exc), GEOErrorCode.EMPTY_QUESTION_SET)
    if question_set is None:
        return not_found("问题集不存在")
    return response("问题集冻结成功", question_set_response(question_set).model_dump(mode="json"))


@router.delete("/question-sets/{set_id}", response_model=BaseResponse)
async def delete_or_archive_question_set(
    set_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOQuestionService = Depends(get_geo_question_service),
) -> BaseResponse | Any:
    """删除 / 归档问题集（C-G2）。

    同一个端点承载两种语义，按状态分派，保证前端两个按钮都**真的能用**：

    - `draft`    → **硬删**（草稿还没被任何采样/生成/监测引用，删掉不留垃圾）
    - `frozen`   → **归档**（软删）：仓储 `update_status` 只允许 frozen→archived
      这一条迁移；已冻结集可能被采样运行/生成任务/监测计划引用，那些外键是
      `ondelete="RESTRICT"`，硬删会被 DB 拒绝，因此只能归档以保留可追溯性。
    - `archived` → 409（已归档无需重复操作，⛔ 不谎报成功）

    返回 404 = 问题集不存在（不属于当前用户）；409 = 状态不允许该操作。
    """
    owner_id = user_id(current_user)
    existing = service.get_question_set_detail(owner_id, set_id)
    if existing is None:
        return not_found("问题集不存在")

    try:
        if existing.status == "draft":
            service.delete_draft_question_set(owner_id, set_id)
            return response("问题集已删除", {"id": set_id, "status": "deleted"})

        question_set = service.archive_question_set(owner_id, set_id)
        if question_set is None:
            return not_found("问题集不存在")
        return response("问题集已归档", question_set_response(question_set).model_dump(mode="json"))
    except QuestionSetImmutableError as exc:
        return error(409, str(exc), GEOErrorCode.QUESTION_SET_IMMUTABLE)
    except GEOStateError as exc:
        return error(409, str(exc), GEOErrorCode.QUESTION_SET_IMMUTABLE)
