"""可信 GEO 问题集和问题路由（真实 GEOQuestionService）。"""

from typing import Any

from fastapi import APIRouter, Depends, Header, Query

from backend.middleware.auth_middleware import get_current_user
from backend.routers.geo_promotion_brand import get_brand
from backend.routers.geo_promotion_support import error, not_found, response, user_id
from backend.schemas.geo_trusted import (
    BaseResponse,
    GEOErrorCode,
    QuestionCreate,
    QuestionPatch,
    QuestionResponse,
    QuestionSetCreate,
    QuestionSetDetail,
    QuestionSetList,
    QuestionSetResponse,
)
from backend.services.geo_question_service import (
    GEOQuestionService,
    QuestionSetImmutableError,
    get_geo_question_service,
)
from backend.services.geo_knowledge_service import GEOKnowledgeService, get_geo_knowledge_service
from backend.repositories.geo_sampling_repository import GEOStateError


router = APIRouter()


def question_response(question: Any) -> QuestionResponse:
    return QuestionResponse(
        id=question.id,
        question_set_id=question.question_set_id,
        position=question.position,
        question_text=question.question_text,
        question_hash=question.question_hash,
        locale=question.locale,
        intent=question.intent,
        target_entity=question.target_entity,
        is_active=question.is_active,
        created_at=question.created_at,
    )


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


@router.post("/brands/{brand_id}/question-sets", response_model=BaseResponse, status_code=201)
async def create_question_set(
    brand_id: int,
    payload: QuestionSetCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOQuestionService = Depends(get_geo_question_service),
    knowledge_service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    """为品牌创建草稿问题集。"""
    owner_id = user_id(current_user)
    found = get_brand(brand_id, owner_id, knowledge_service)
    if found is None:
        return not_found("品牌不存在")
    brand, campaign = found
    try:
        question_set = service.create_question_set(owner_id, campaign.id, brand_id, payload)
    except GEOStateError as exc:
        return error(409, str(exc), GEOErrorCode.QUESTION_SET_CONFLICT)
    return response("问题集创建成功", question_set_response(question_set).model_dump(mode="json"))


@router.get("/brands/{brand_id}/question-sets", response_model=BaseResponse)
async def list_question_sets(
    brand_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOQuestionService = Depends(get_geo_question_service),
    knowledge_service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    """分页列出品牌问题集。"""
    owner_id = user_id(current_user)
    if get_brand(brand_id, owner_id, knowledge_service) is None:
        return not_found("品牌不存在")
    sets, total = service.list_question_sets(
        owner_id, brand_profile_id=brand_id, status=status, limit=limit, offset=offset
    )
    data = QuestionSetList(
        items=[question_set_response(item) for item in sets],
        total=total,
        limit=limit,
        offset=offset,
    ).model_dump(mode="json")
    return response("问题集列表获取成功", data)


@router.get("/question-sets/{set_id}", response_model=BaseResponse)
async def get_question_set(
    set_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    include_questions: bool = Query(default=True),
    service: GEOQuestionService = Depends(get_geo_question_service),
) -> BaseResponse | Any:
    """获取问题集详情。"""
    owner_id = user_id(current_user)
    question_set = service.get_question_set_detail(owner_id, set_id)
    if question_set is None:
        return not_found("问题集不存在")
    questions = sorted(question_set.questions, key=lambda q: q.position)
    data = QuestionSetDetail(
        id=question_set.id,
        campaign_id=question_set.campaign_id,
        name=question_set.name,
        locale=question_set.locale,
        version=question_set.version,
        status=question_set.status,
        set_hash=question_set.set_hash,
        frozen_by=question_set.frozen_by,
        frozen_at=question_set.frozen_at,
        created_at=question_set.created_at,
        questions=[question_response(q).model_dump(mode="json") for q in questions] if include_questions else [],
    ).model_dump(mode="json")
    return response("问题集详情获取成功", data)


@router.post("/question-sets/{set_id}/questions", response_model=BaseResponse, status_code=201)
async def create_question(
    set_id: int,
    payload: QuestionCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOQuestionService = Depends(get_geo_question_service),
) -> BaseResponse | Any:
    """向草稿问题集添加问题。"""
    owner_id = user_id(current_user)
    try:
        question = service.add_question(owner_id, set_id, payload)
    except QuestionSetImmutableError as exc:
        return error(409, str(exc), GEOErrorCode.QUESTION_SET_IMMUTABLE)
    except GEOStateError as exc:
        return not_found(str(exc))
    return response("问题创建成功", question_response(question).model_dump(mode="json"))


@router.patch("/questions/{question_id}", response_model=BaseResponse)
async def update_question(
    question_id: int,
    payload: QuestionPatch,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOQuestionService = Depends(get_geo_question_service),
) -> BaseResponse | Any:
    """更新草稿问题。"""
    owner_id = user_id(current_user)
    try:
        updated = service.update_question(owner_id, question_id, payload)
    except QuestionSetImmutableError as exc:
        return error(409, str(exc), GEOErrorCode.QUESTION_SET_IMMUTABLE)
    if updated is None:
        return not_found("问题不存在")
    return response("问题更新成功", question_response(updated).model_dump(mode="json"))
