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
