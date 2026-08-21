"""可信 GEO 问题集冻结路由。"""

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Header

from backend.middleware.auth_middleware import get_current_user
from backend.routers.geo_promotion_support import check_if_match, error, not_found, payload_hash, remember_response, replay_or_conflict, response, user_id
from backend.schemas.geo_trusted import BaseResponse, GEOErrorCode, QuestionSetFreeze, QuestionSetResponse
from backend.services.geo_promotion_stub import store


router = APIRouter()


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


@router.post("/question-sets/{set_id}/freeze", response_model=BaseResponse)
async def freeze_question_set(
    set_id: int,
    payload: QuestionSetFreeze,
    current_user: dict[str, Any] = Depends(get_current_user),
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> BaseResponse | Any:
    """冻结非空问题集并生成稳定哈希。"""
    owner_id = user_id(current_user)
    question_set = store.get("question_set", set_id, owner_id)
    if question_set is None:
        return not_found("问题集不存在")
    request_hash = payload_hash({"set_id": set_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    if question_set["status"] == "frozen":
        body = response("问题集已冻结", question_set_response(question_set).model_dump(mode="json"))
        remember_response(owner_id, idempotency_key, request_hash, 200, body)
        return body
    precondition = check_if_match(question_set, if_match)
    if precondition is not None:
        return precondition
    questions, _ = store.list("question", owner_id, limit=10000, offset=0, question_set_id=set_id, is_active=True)
    if not questions:
        return error(409, "空问题集不能冻结", GEOErrorCode.EMPTY_QUESTION_SET)
    questions.sort(key=lambda item: item["position"])
    canonical = {
        "locale": question_set["locale"],
        "questions": [{"position": item["position"], "question_hash": item["question_hash"]} for item in questions],
    }
    set_hash = hashlib.sha256(
        json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    updated = store.update(
        "question_set",
        set_id,
        owner_id,
        status="frozen",
        set_hash=set_hash,
        frozen_by=owner_id,
        frozen_at=datetime.now(timezone.utc),
    )
    if updated is None:
        return not_found("问题集不存在")
    body = response("问题集冻结成功", question_set_response(updated).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 200, body)
    return body
