from typing import Any, assert_never

from fastapi import APIRouter, Depends, Header

from backend.middleware.auth_middleware import get_current_user
from backend.models.geo_trusted_models import GEOKnowledgeRevision
from backend.repositories.geo_knowledge_repository import InvalidRevisionTransitionError
from backend.routers.geo_promotion_support import (
    check_if_match,
    invalid_state,
    not_found,
    payload_hash,
    remember_response,
    replay_or_conflict,
    response,
    user_id,
)
from backend.schemas.geo_trusted import (
    BaseResponse,
    KnowledgeSourceResponse,
    RevisionDetail,
    RevisionExpire,
    RevisionResponse,
    RevisionReview,
    ReviewSubmit,
)
from backend.services.geo_knowledge_service import (
    GEOKnowledgeService,
    KnowledgeResourceNotFoundError,
    get_geo_knowledge_service,
)

router = APIRouter()


def revision_response(revision: GEOKnowledgeRevision) -> RevisionResponse:
    return RevisionResponse(
        id=revision.id,
        entry_id=revision.entry_id,
        revision_no=revision.revision_no,
        content_hash=revision.content_hash,
        review_status=revision.review_status,
        valid_from=revision.valid_from,
        expires_at=revision.expires_at,
        created_at=revision.created_at,
    )


@router.get("/knowledge/revisions/{revision_id}", response_model=BaseResponse)
async def get_revision_detail(
    revision_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    revision = service.get_revision(owner_id, revision_id)
    if revision is None:
        return not_found("知识修订不存在")
    sources = service.list_revision_sources(owner_id, revision_id)
    data = RevisionDetail(
        id=revision.id,
        entry_id=revision.entry_id,
        revision_no=revision.revision_no,
        content=revision.content,
        content_hash=revision.content_hash,
        review_status=revision.review_status,
        valid_from=revision.valid_from,
        expires_at=revision.expires_at,
        submitted_by=revision.submitted_by,
        reviewed_by=revision.reviewed_by,
        submitted_at=revision.submitted_at,
        reviewed_at=revision.reviewed_at,
        review_reason=revision.review_reason,
        created_by=revision.created_by,
        created_at=revision.created_at,
        sources=[
            KnowledgeSourceResponse(
                id=source.id,
                knowledge_base_id=source.knowledge_base_id,
                source_type=source.source_type,
                title=source.title,
                publisher=source.publisher,
                source_url=source.source_url,
                content_hash=source.content_hash,
                created_at=source.created_at,
            ).model_dump(mode="json")
            for source in sources
        ],
    ).model_dump(mode="json")
    return response("知识修订详情获取成功", data)


def transition_revision(
    revision_id: int,
    payload: ReviewSubmit | RevisionReview | RevisionExpire,
    owner_id: int,
    if_match: str | None,
    idempotency_key: str | None,
    service: GEOKnowledgeService,
) -> BaseResponse | Any:
    revision = service.get_revision(owner_id, revision_id)
    if revision is None:
        return not_found("知识修订不存在")
    request_hash = payload_hash({"revision_id": revision_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    precondition = check_if_match(
        {"version": revision.revision_no, "content_hash": revision.content_hash},
        if_match,
    )
    if precondition is not None:
        return precondition
    try:
        match payload:
            case ReviewSubmit():
                updated = service.submit_revision_by_id(revision_id, owner_id)
            case RevisionReview():
                updated = service.review_revision(
                    revision_id,
                    owner_id,
                    payload.decision,
                    payload.reason,
                )
            case RevisionExpire():
                updated = service.expire_revision(revision_id, owner_id, payload.reason)
            case unreachable:
                assert_never(unreachable)
    except (InvalidRevisionTransitionError, KnowledgeResourceNotFoundError):
        return invalid_state("当前修订状态不允许该操作")
    body = response("知识修订状态更新成功", revision_response(updated).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 200, body)
    return body


@router.post("/knowledge/revisions/{revision_id}/submit", response_model=BaseResponse)
async def submit_revision(
    revision_id: int,
    payload: ReviewSubmit,
    current_user: dict[str, Any] = Depends(get_current_user),
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    return transition_revision(
        revision_id,
        payload,
        user_id(current_user),
        if_match,
        idempotency_key,
        service,
    )


@router.post("/knowledge/revisions/{revision_id}/review", response_model=BaseResponse)
async def review_revision(
    revision_id: int,
    payload: RevisionReview,
    current_user: dict[str, Any] = Depends(get_current_user),
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    return transition_revision(
        revision_id,
        payload,
        user_id(current_user),
        if_match,
        idempotency_key,
        service,
    )


@router.post("/knowledge/revisions/{revision_id}/expire", response_model=BaseResponse)
async def expire_revision(
    revision_id: int,
    payload: RevisionExpire,
    current_user: dict[str, Any] = Depends(get_current_user),
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    return transition_revision(
        revision_id,
        payload,
        user_id(current_user),
        if_match,
        idempotency_key,
        service,
    )
