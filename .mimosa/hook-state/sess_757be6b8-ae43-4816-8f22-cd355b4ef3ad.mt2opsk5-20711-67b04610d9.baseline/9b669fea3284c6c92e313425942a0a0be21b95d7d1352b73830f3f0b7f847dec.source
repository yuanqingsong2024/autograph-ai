from typing import Any

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.exc import IntegrityError

from backend.middleware.auth_middleware import get_current_user
from backend.models.geo_trusted_models import GEOKnowledgeSource
from backend.routers.geo_promotion_support import (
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
    KnowledgeSourceList,
    KnowledgeSourceResponse,
    SnapshotCreate,
    SnapshotDetail,
    SnapshotResponse,
    SourceCreate,
)
from backend.services.geo_knowledge_service import (
    GEOKnowledgeService,
    KnowledgeResourceNotFoundError,
    SnapshotIneligibleRevisionError,
    get_geo_knowledge_service,
)

router = APIRouter()


def source_response(source: GEOKnowledgeSource) -> KnowledgeSourceResponse:
    return KnowledgeSourceResponse(
        id=source.id,
        knowledge_base_id=source.knowledge_base_id,
        source_type=source.source_type,
        title=source.title,
        publisher=source.publisher,
        source_url=source.source_url,
        content_hash=source.content_hash,
        created_at=source.created_at,
    )


@router.post("/knowledge-bases/{base_id}/sources", response_model=BaseResponse, status_code=201)
async def create_source(
    base_id: int,
    payload: SourceCreate,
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
        source.content_hash == payload.content_hash
        for source in service.list_sources(owner_id, base_id)
    )
    if duplicate:
        return error(409, "来源内容已存在", GEOErrorCode.INVALID_SOURCE_TYPE)
    try:
        source = service.create_source(owner_id, base_id, payload)
    except IntegrityError:
        return error(409, "来源内容已存在", GEOErrorCode.INVALID_SOURCE_TYPE)
    if source is None:
        return not_found("知识库不存在")
    body = response("知识来源创建成功", source_response(source).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 201, body)
    return body


@router.get("/knowledge-bases/{base_id}/sources", response_model=BaseResponse)
async def list_sources(
    base_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    source_type: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    if service.get_knowledge_base(owner_id, base_id) is None:
        return not_found("知识库不存在")
    sources = [
        source
        for source in service.list_sources(owner_id, base_id)
        if source_type is None or source.source_type == source_type
    ]
    data = KnowledgeSourceList(
        items=[source_response(item) for item in sources[offset : offset + limit]],
        total=len(sources),
        limit=limit,
        offset=offset,
    ).model_dump(mode="json")
    return response("知识来源列表获取成功", data)


@router.post("/knowledge-bases/{base_id}/snapshots", response_model=BaseResponse, status_code=201)
async def create_snapshot(
    base_id: int,
    payload: SnapshotCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    request_hash = payload_hash({"base_id": base_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    try:
        snapshot = service.create_snapshot(base_id, owner_id, payload.revision_ids)
    except KnowledgeResourceNotFoundError:
        return not_found("知识库或知识修订不存在")
    except SnapshotIneligibleRevisionError:
        return error(
            409,
            "快照只能包含同库、已批准且未过期的唯一条目修订",
            GEOErrorCode.SNAPSHOT_INELIGIBLE_REVISION,
        )
    data = SnapshotResponse(
        id=snapshot.id,
        campaign_id=snapshot.campaign_id,
        knowledge_base_id=snapshot.knowledge_base_id,
        snapshot_hash=snapshot.snapshot_hash,
        member_count=snapshot.member_count,
        created_by=snapshot.created_by,
        created_at=snapshot.created_at,
    ).model_dump(mode="json")
    body = response("知识快照创建成功", data)
    remember_response(owner_id, idempotency_key, request_hash, 201, body)
    return body


@router.get("/knowledge/snapshots/{snapshot_id}", response_model=BaseResponse)
async def get_snapshot(
    snapshot_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    snapshot = service.get_snapshot(user_id(current_user), snapshot_id)
    if snapshot is None:
        return not_found("知识快照不存在")
    data = SnapshotDetail(
        id=snapshot.id,
        campaign_id=snapshot.campaign_id,
        knowledge_base_id=snapshot.knowledge_base_id,
        snapshot_hash=snapshot.snapshot_hash,
        member_count=snapshot.member_count,
        member_manifest=snapshot.member_manifest,
        created_by=snapshot.created_by,
        created_at=snapshot.created_at,
    ).model_dump(mode="json")
    return response("知识快照详情获取成功", data)
