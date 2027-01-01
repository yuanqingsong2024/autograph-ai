from typing import Any

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.exc import IntegrityError

from backend.middleware.auth_middleware import get_current_user
from backend.models.geo_trusted_models import GEOBrandProfile, GEOCampaign, GEOKnowledgeBase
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
    BrandCreate,
    BrandDetail,
    BrandList,
    BrandPatch,
    CampaignBrief,
    GEOErrorCode,
    KnowledgeBaseCreate,
    KnowledgeBaseList,
    KnowledgeBaseResponse,
)
from backend.services.geo_knowledge_service import (
    GEOKnowledgeService,
    get_geo_knowledge_service,
)

router = APIRouter()


def brand_detail(brand: GEOBrandProfile, campaign: GEOCampaign) -> BrandDetail:
    aliases = brand.aliases.get("aliases", []) if brand.aliases else []
    return BrandDetail(
        campaign=CampaignBrief(
            client_name=(campaign.settings or {}).get("client_name"),
            id=campaign.id,
            name=campaign.name,
            status=campaign.status,
            locale=campaign.locale,
            created_at=campaign.created_at,
        ),
        brand={
            "id": brand.id,
            "user_id": brand.user_id,
            "canonical_name": brand.canonical_name,
            "website_url": brand.website_url,
            "locale": brand.locale,
            "aliases": aliases,
            "industry": brand.industry,
            "description": brand.description,
            "version": int(brand.updated_at.timestamp() * 1_000_000),
            "created_at": brand.created_at,
            "updated_at": brand.updated_at,
        },
    )


def knowledge_base_response(knowledge_base: GEOKnowledgeBase) -> KnowledgeBaseResponse:
    return KnowledgeBaseResponse(
        id=knowledge_base.id,
        campaign_id=knowledge_base.campaign_id,
        brand_profile_id=knowledge_base.brand_profile_id,
        name=knowledge_base.name,
        locale=knowledge_base.locale,
        status=knowledge_base.status,
        created_at=knowledge_base.created_at,
    )


def get_brand(
    brand_id: int,
    owner_id: int,
    service: GEOKnowledgeService,
) -> tuple[GEOBrandProfile, GEOCampaign] | None:
    brand = service.get_brand_profile(owner_id, brand_id)
    campaign = service.get_campaign(owner_id, brand_id)
    if brand is None or campaign is None:
        return None
    return brand, campaign


@router.post("/brands", response_model=BaseResponse, status_code=201)
async def create_brand(
    payload: BrandCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    request_hash = payload_hash(payload)
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    duplicate = any(
        brand.canonical_name == payload.canonical_name and brand.locale == payload.locale
        for brand in service.list_brand_profiles(owner_id)
    )
    if duplicate:
        return error(409, "品牌已存在", GEOErrorCode.BRAND_CONFLICT)
    try:
        brand = service.create_brand_profile(owner_id, payload)
    except IntegrityError:
        return error(409, "品牌已存在", GEOErrorCode.BRAND_CONFLICT)
    campaign = service.get_campaign(owner_id, brand.id)
    if campaign is None:
        return not_found("品牌活动不存在")
    body = response("品牌创建成功", brand_detail(brand, campaign).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 201, body)
    return body


@router.get("/brands", response_model=BaseResponse)
async def list_brands(
    current_user: dict[str, Any] = Depends(get_current_user),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse:
    owner_id = user_id(current_user)
    details = []
    for brand in service.list_brand_profiles(owner_id):
        campaign = service.get_campaign(owner_id, brand.id)
        if campaign is not None and (status is None or campaign.status == status):
            details.append(brand_detail(brand, campaign))
    data = BrandList(
        items=details[offset : offset + limit],
        total=len(details),
        limit=limit,
        offset=offset,
    ).model_dump(mode="json")
    return response("品牌列表获取成功", data)


@router.get("/brands/{brand_id}", response_model=BaseResponse)
async def get_brand_detail(
    brand_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    found = get_brand(brand_id, user_id(current_user), service)
    if found is None:
        return not_found("品牌不存在")
    return response("品牌详情获取成功", brand_detail(*found).model_dump(mode="json"))


@router.patch("/brands/{brand_id}", response_model=BaseResponse)
async def update_brand(
    brand_id: int,
    payload: BrandPatch,
    current_user: dict[str, Any] = Depends(get_current_user),
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    found = get_brand(brand_id, owner_id, service)
    if found is None:
        return not_found("品牌不存在")
    brand, campaign = found
    request_hash = payload_hash({"brand_id": brand_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    precondition = check_if_match(
        {"version": int(brand.updated_at.timestamp() * 1_000_000)},
        if_match,
    )
    if precondition is not None:
        return precondition
    try:
        updated = service.update_brand_profile(owner_id, brand_id, payload)
    except IntegrityError:
        return error(409, "品牌已存在", GEOErrorCode.BRAND_CONFLICT)
    if updated is None:
        return not_found("品牌不存在")
    body = response("品牌更新成功", brand_detail(updated, campaign).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 200, body)
    return body


@router.post("/brands/{brand_id}/knowledge-bases", response_model=BaseResponse, status_code=201)
async def create_knowledge_base(
    brand_id: int,
    payload: KnowledgeBaseCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    found = get_brand(brand_id, owner_id, service)
    if found is None:
        return not_found("品牌不存在")
    request_hash = payload_hash({"brand_id": brand_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    existing = service.list_knowledge_bases(owner_id, brand_id)
    if any(base.locale == payload.locale and base.status == "active" for base in existing):
        return error(409, "同活动和语言已存在 active 知识库", GEOErrorCode.KNOWLEDGE_BASE_CONFLICT)
    try:
        knowledge_base = service.create_knowledge_base(owner_id, found[1].id, brand_id, payload)
    except IntegrityError:
        return error(409, "同活动和语言已存在 active 知识库", GEOErrorCode.KNOWLEDGE_BASE_CONFLICT)
    if knowledge_base is None:
        return not_found("品牌不存在")
    body = response("知识库创建成功", knowledge_base_response(knowledge_base).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 201, body)
    return body


@router.get("/brands/{brand_id}/knowledge-bases", response_model=BaseResponse)
async def list_knowledge_bases(
    brand_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    status: str | None = Query(default=None),
    locale: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOKnowledgeService = Depends(get_geo_knowledge_service),
) -> BaseResponse | Any:
    owner_id = user_id(current_user)
    if get_brand(brand_id, owner_id, service) is None:
        return not_found("品牌不存在")
    knowledge_bases = [
        item
        for item in service.list_knowledge_bases(owner_id, brand_id)
        if (status is None or item.status == status) and (locale is None or item.locale == locale)
    ]
    data = KnowledgeBaseList(
        items=[knowledge_base_response(item) for item in knowledge_bases[offset : offset + limit]],
        total=len(knowledge_bases),
        limit=limit,
        offset=offset,
    ).model_dump(mode="json")
    return response("知识库列表获取成功", data)
