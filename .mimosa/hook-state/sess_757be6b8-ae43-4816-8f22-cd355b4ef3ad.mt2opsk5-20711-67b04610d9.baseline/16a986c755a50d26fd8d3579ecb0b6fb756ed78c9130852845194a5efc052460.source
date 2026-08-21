from typing import Any

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.exc import IntegrityError

from backend.middleware.auth_middleware import get_current_user
from backend.models.geo_trusted_models import GEOKnowledgeEntry, GEOKnowledgeRevision
from backend.routers.geo_promotion_support import (
    check_if_match,
    error,
    not_found,
    payload_hash,
    remember_response,
    replay_or_conflict,
    response,
    user_id,
)
from backend.schemas.geo_trusted import (
    BaseResponse,
    GEOErrorCode,
    KnowledgeEntryCreate,
    KnowledgeEntryDetail,
    KnowledgeEntryList,
    KnowledgeEntryPatch,
    KnowledgeEntryResponse,
    RevisionCreate,
    RevisionResponse,
)
from backend.services.geo_knowledge_service import (
    GEOKnowledgeService,
    get_geo_knowledge_service,
)

router = APIRouter()


def entry_response(entry: GEOKnowledgeEntry) -> KnowledgeEntryResponse:
    return KnowledgeEntryResponse(
        id=entry.id,
        knowledge_base_id=entry.knowledge_base_id,
        entry_key=entry.entry_key,
        entry_type=entry.entry_type,
        title=entry.title,
        is_active=entry.is_active,
        created_at=entry.created_at,
    )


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


@router.post("/knowledge-bases/{base_id}/entries", response_model=BaseResponse, status_code=201)
async def create_entry(
    base_id: int,
    payload: KnowledgeEntryCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    if service.get_knowledge_base(owner_id, base_id) is None:
        return not_found("知识库不存在")
    request_hash = payload_hash({"base_id": base_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    duplicate = any(
        entry.entry_key == payload.entry_key
        for entry in service.list_entries(owner_id, base_id)
    )
    if duplicate:
        return error(409, "知识条目已存在", GEOErrorCode.KNOWLEDGE_INVALID_STATE)
    try:
        entry = service.create_entry(owner_id, base_id, payload)
    except IntegrityError:
        return error(409, "知识条目已存在", GEOErrorCode.KNOWLEDGE_INVALID_STATE)
    if entry is None:
        return not_found("知识库不存在")
    body = response("知识条目创建成功", entry_response(entry).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 201, body)
    return body


@router.get("/knowledge-bases/{base_id}/entries", response_model=BaseResponse)
async def list_entries(
    base_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    entry_type: str | None = Query(default=None),
    review_status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    if service.get_knowledge_base(owner_id, base_id) is None:
        return not_found("知识库不存在")
    entries = [
        entry
        for entry in service.list_entries(owner_id, base_id)
        if entry_type is None or entry.entry_type == entry_type
    ]
    if review_status is not None:
        entries = [
            entry
            for entry in entries
            if any(
                revision.review_status == review_status
                for revision in service.list_revisions(owner_id, entry.id)
            )
        ]
    data = KnowledgeEntryList(
        items=[entry_response(item) for item in entries[offset : offset + limit]],
        total=len(entries),
        limit=limit,
        offset=offset,
    ).model_dump(mode="json")
    return response("知识条目列表获取成功", data)


@router.get("/knowledge/entries/{entry_id}", response_model=BaseResponse)
async def get_entry_detail(
    entry_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    include_revisions: bool = Query(default=True),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    entry = service.get_entry(owner_id, entry_id)
    if entry is None:
        return not_found("知识条目不存在")
    revisions = service.list_revisions(owner_id, entry_id) if include_revisions else []
    data = KnowledgeEntryDetail(
        entry=entry_response(entry),
        revisions=[revision_response(item).model_dump(mode="json") for item in revisions],
    ).model_dump(mode="json")
    return response("知识条目详情获取成功", data)


@router.patch("/knowledge/entries/{entry_id}", response_model=BaseResponse)
async def update_entry(
    entry_id: int,
    payload: KnowledgeEntryPatch,
    current_user: dict[str, Any] = Depends(get_current_user),
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    entry = service.get_entry(owner_id, entry_id)
    if entry is None:
        return not_found("知识条目不存在")
    request_hash = payload_hash({"entry_id": entry_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    precondition = check_if_match(
        {"version": int(entry.updated_at.timestamp() * 1_000_000)},
        if_match,
    )
    if precondition is not None:
        return precondition
    updated = service.update_entry(owner_id, entry_id, payload)
    if updated is None:
        return not_found("知识条目不存在")
    body = response("知识条目更新成功", entry_response(updated).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 200, body)
    return body


@router.post("/knowledge/entries/{entry_id}/revisions", response_model=BaseResponse, status_code=201)
async def create_revision(
    entry_id: int,
    payload: RevisionCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    if service.get_entry(owner_id, entry_id) is None:
        return not_found("知识条目不存在")
    request_hash = payload_hash({"entry_id": entry_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    try:
        revision = service.create_revision(entry_id, owner_id, payload)
    except IntegrityError:
        return error(409, "修订内容已存在", GEOErrorCode.KNOWLEDGE_INVALID_STATE)
    if revision is None:
        return error(409, "修订来源不属于该知识库", GEOErrorCode.EVIDENCE_REQUIRED)
    body = response("知识修订创建成功", revision_response(revision).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 201, body)
    return body
