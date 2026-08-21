"""可信 GEO 问题集和问题路由。"""

import hashlib
from typing import Any

from fastapi import APIRouter, Depends, Header, Query

from backend.middleware.auth_middleware import get_current_user
from backend.routers.geo_promotion_brand import get_brand
from backend.routers.geo_promotion_support import check_if_match, error, not_found, payload_hash, remember_response, replay_or_conflict, response, user_id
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
from backend.services.geo_promotion_stub import store


router = APIRouter()


def question_response(question: dict[str, Any]) -> QuestionResponse:
    """将问题存储记录转换为 DTO。"""
    return QuestionResponse(
        id=question["id"],
        question_set_id=question["question_set_id"],
        position=question["position"],
        question_text=question["question_text"],
        question_hash=question["question_hash"],
        locale=question["locale"],
        intent=question["intent"],
        target_entity=question.get("target_entity"),
        is_active=question["is_active"],
        created_at=question["created_at"],
    )


def question_set_response(question_set: dict[str, Any]) -> QuestionSetResponse:
    """将问题集存储记录转换为 DTO。"""
    return QuestionSetResponse(
        id=question_set["id"],
        campaign_id=question_set["campaign_id"],
        brand_profile_id=question_set["brand_profile_id"],
        name=question_set["name"],
        locale=question_set["locale"],
        version=question_set["set_version"],
        status=question_set["status"],
        set_hash=question_set.get("set_hash"),
        created_at=question_set["created_at"],
    )


@router.post("/brands/{brand_id}/question-sets", response_model=BaseResponse, status_code=201)
async def create_question_set(
    brand_id: int,
    payload: QuestionSetCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> BaseResponse | Any:
    """为品牌创建草稿问题集。"""
    owner_id = user_id(current_user)
    found = get_brand(brand_id, current_user)
    if found is None:
        return not_found("品牌不存在")
    request_hash = payload_hash({"brand_id": brand_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    campaign = found[1]
    existing, _ = store.list("question_set", owner_id, limit=10000, offset=0, campaign_id=campaign["id"])
    question_set = store.create(
        "question_set",
        owner_id,
        campaign_id=campaign["id"],
        brand_profile_id=brand_id,
        name=payload.name,
        locale=payload.locale,
        set_version=len(existing) + 1,
        status="draft",
        set_hash=None,
        frozen_by=None,
        frozen_at=None,
    )
    body = response("问题集创建成功", question_set_response(question_set).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 201, body)
    return body


@router.get("/brands/{brand_id}/question-sets", response_model=BaseResponse)
async def list_question_sets(
    brand_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> BaseResponse | Any:
    """分页列出品牌问题集。"""
    if get_brand(brand_id, current_user) is None:
        return not_found("品牌不存在")
    sets, total = store.list(
        "question_set",
        user_id(current_user),
        limit=limit,
        offset=offset,
        brand_profile_id=brand_id,
        status=status,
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
) -> BaseResponse | Any:
    """获取问题集详情。"""
    owner_id = user_id(current_user)
    question_set = store.get("question_set", set_id, owner_id)
    if question_set is None:
        return not_found("问题集不存在")
    questions, _ = store.list("question", owner_id, limit=10000, offset=0, question_set_id=set_id)
    questions.sort(key=lambda item: item["position"])
    data = QuestionSetDetail(
        id=question_set["id"],
        campaign_id=question_set["campaign_id"],
        name=question_set["name"],
        locale=question_set["locale"],
        version=question_set["set_version"],
        status=question_set["status"],
        set_hash=question_set.get("set_hash"),
        frozen_by=question_set.get("frozen_by"),
        frozen_at=question_set.get("frozen_at"),
        created_at=question_set["created_at"],
        questions=[question_response(item).model_dump(mode="json") for item in questions] if include_questions else [],
    ).model_dump(mode="json")
    return response("问题集详情获取成功", data)


@router.post("/question-sets/{set_id}/questions", response_model=BaseResponse, status_code=201)
async def create_question(
    set_id: int,
    payload: QuestionCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> BaseResponse | Any:
    """向草稿问题集添加问题。"""
    owner_id = user_id(current_user)
    question_set = store.get("question_set", set_id, owner_id)
    if question_set is None:
        return not_found("问题集不存在")
    if question_set["status"] != "draft":
        return error(409, "冻结问题集不可编辑", GEOErrorCode.QUESTION_SET_IMMUTABLE)
    request_hash = payload_hash({"set_id": set_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    question_hash = hashlib.sha256(payload.text.strip().encode("utf-8")).hexdigest()
    question = store.create(
        "question",
        owner_id,
        question_set_id=set_id,
        position=payload.position,
        question_text=payload.text,
        question_hash=question_hash,
        locale=payload.locale,
        intent=payload.intent,
        target_entity=payload.target_entity,
        is_active=True,
    )
    body = response("问题创建成功", question_response(question).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 201, body)
    return body


@router.patch("/questions/{question_id}", response_model=BaseResponse)
async def update_question(
    question_id: int,
    payload: QuestionPatch,
    current_user: dict[str, Any] = Depends(get_current_user),
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> BaseResponse | Any:
    """按 If-Match 更新草稿问题。"""
    owner_id = user_id(current_user)
    question = store.get("question", question_id, owner_id)
    if question is None:
        return not_found("问题不存在")
    question_set = store.get("question_set", question["question_set_id"], owner_id)
    if question_set is None:
        return not_found("问题集不存在")
    if question_set["status"] != "draft":
        return error(409, "冻结问题集不可编辑", GEOErrorCode.QUESTION_SET_IMMUTABLE)
    fields = payload.model_dump(exclude_unset=True)
    if "text" in fields:
        fields["question_text"] = fields.pop("text")
        fields["question_hash"] = hashlib.sha256(fields["question_text"].strip().encode("utf-8")).hexdigest()
    request_hash = payload_hash({"question_id": question_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    precondition = check_if_match(question, if_match)
    if precondition is not None:
        return precondition
    updated = store.update("question", question_id, owner_id, **fields)
    if updated is None:
        return not_found("问题不存在")
    body = response("问题更新成功", question_response(updated).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 200, body)
    return body
