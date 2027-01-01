"""
品牌档案路由

提供品牌档案的 CRUD、版本发布与归档接口。
档案创建后可自动注入 AI 生成请求的品牌上下文（/api/ai/generate 的 brand_context）。
"""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

from backend.models.schemas import BaseResponse
from backend.services import brand_profile_service

router = APIRouter(prefix="/api/v1/brand-profiles", tags=["品牌档案"])


class BrandProfileCreateRequest(BaseModel):
    """创建档案请求。

    D-G3：允许创建时一并携带初始内容，v1 即为真实资料，避免前端
    「create 空 v1 → 再 publish 补内容 → 凭空多出 v2」。
    """
    name: str = ""
    organization_id: Optional[int] = None
    change_note: str = "初始资料填写"
    one_liner: str = ""
    what_it_does: str = ""
    category: str = ""
    business_model: str = ""
    target_audience: str = ""
    personas: List[str] = []
    pain_points: List[str] = []
    competitors: List[str] = []
    differentiators: List[str] = []
    objections: List[str] = []
    customer_language: List[str] = []
    brand_voice: Dict[str, Any] = {}
    proof_points: List[str] = []
    goals: Dict[str, Any] = {}


class BrandProfileVersionRequest(BaseModel):
    """发布新版本请求"""
    change_note: str = ""
    name: str = ""
    one_liner: str = ""
    what_it_does: str = ""
    category: str = ""
    business_model: str = ""
    target_audience: str = ""
    personas: List[str] = []
    pain_points: List[str] = []
    competitors: List[str] = []
    differentiators: List[str] = []
    objections: List[str] = []
    customer_language: List[str] = []
    brand_voice: Dict[str, Any] = {}
    proof_points: List[str] = []
    goals: Dict[str, Any] = {}


def _not_found(exc: KeyError) -> HTTPException:
    """把服务层 KeyError 转为 404。"""
    return HTTPException(status_code=404, detail=str(exc))


@router.get("", response_model=BaseResponse)
async def list_brand_profiles(current_user: dict = Depends(get_current_user)):
    """列出当前用户全部品牌档案（含当前版本号）。"""
    profiles = brand_profile_service.list_profiles(int(current_user["id"]))
    return BaseResponse(message="获取成功", data=profiles)


@router.post("", response_model=BaseResponse)
async def create_brand_profile(
    request: BrandProfileCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    """创建品牌档案（自动生成初始版本 v1）。创建前校验网站额度（P1a）。"""
    user_id = int(current_user["id"])
    # P1a：创建前校验网站数量额度（组织维度优先；无组织个人按 user 计）
    from backend.core.database_config import db_manager
    from backend.services.resource_quota import check_and_raise

    check_and_raise(
        db_manager,
        feature="website",
        user_id=user_id,
        org_id=request.organization_id,
        delta=1,
    )

    # D-G3：把初始内容一并传给 service，v1 即携带真实资料，前端无需再 publish 一次。
    initial_fields = {
        "one_liner": request.one_liner,
        "what_it_does": request.what_it_does,
        "category": request.category,
        "business_model": request.business_model,
        "target_audience": request.target_audience,
        "personas": request.personas,
        "pain_points": request.pain_points,
        "competitors": request.competitors,
        "differentiators": request.differentiators,
        "objections": request.objections,
        "customer_language": request.customer_language,
        "brand_voice": request.brand_voice,
        "proof_points": request.proof_points,
        "goals": request.goals,
    }
    # 仅在有非空内容时才注入，避免空建档也塞一堆空字段。
    has_content = any(
        v not in (None, "", [], {}) for v in initial_fields.values()
    )

    profile = brand_profile_service.create_profile(
        user_id=user_id,
        name=request.name,
        organization_id=request.organization_id,
        initial_fields=initial_fields if has_content else None,
        change_note=request.change_note or "初始版本",
    )
    return BaseResponse(message="创建成功", data=profile)


@router.get("/{profile_id}", response_model=BaseResponse)
async def get_brand_profile(
    profile_id: int,
    current_user: dict = Depends(get_current_user),
):
    """返回档案详情（含最新版本内容）。"""
    try:
        profile = brand_profile_service.get_profile(profile_id, int(current_user["id"]))
    except KeyError as exc:
        raise _not_found(exc)
    return BaseResponse(message="获取成功", data=profile)


@router.get("/{profile_id}/versions", response_model=BaseResponse)
async def list_brand_profile_versions(
    profile_id: int,
    current_user: dict = Depends(get_current_user),
):
    """返回档案全部历史版本（最新在前）。"""
    try:
        versions = brand_profile_service.list_versions(profile_id, int(current_user["id"]))
    except KeyError as exc:
        raise _not_found(exc)
    return BaseResponse(message="获取成功", data=versions)


@router.post("/{profile_id}/versions", response_model=BaseResponse)
async def publish_brand_profile_version(
    profile_id: int,
    request: BrandProfileVersionRequest,
    current_user: dict = Depends(get_current_user),
):
    """发布新版本：递增版本号并记录变更日志。"""
    fields = request.model_dump(exclude={"change_note"})
    try:
        profile = brand_profile_service.publish_version(
            profile_id=profile_id,
            user_id=int(current_user["id"]),
            fields=fields,
            change_note=request.change_note,
        )
    except KeyError as exc:
        raise _not_found(exc)
    return BaseResponse(message="版本发布成功", data=profile)


@router.delete("/{profile_id}", response_model=BaseResponse)
async def archive_brand_profile(
    profile_id: int,
    current_user: dict = Depends(get_current_user),
):
    """归档品牌档案（软删除）。"""
    try:
        brand_profile_service.archive_profile(profile_id, int(current_user["id"]))
    except KeyError as exc:
        raise _not_found(exc)
    return BaseResponse(message="归档成功", data={"id": profile_id})


class AutoDraftRequest(BaseModel):
    """自动草拟请求"""
    site_url: str = ""


@router.post("/{profile_id}/auto-draft", response_model=BaseResponse)
async def auto_draft_brand_profile(
    profile_id: int,
    request: AutoDraftRequest,
    current_user: dict = Depends(get_current_user),
):
    """从站点自动草拟档案内容。

    复用 Jina Reader 抓取用户站点，由 LLM 按档案 14 字段结构草拟并保存为新版本。
    无 site_url 或抓取/AI 失败时降级为仅保存基础摘要草稿。
    """
    try:
        result = await brand_profile_service.auto_draft_profile(
            profile_id,
            int(current_user["id"]),
            site_url=request.site_url or "",
        )
        return BaseResponse(message="自动草拟完成", data=result)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"自动草拟失败: {str(e)}") from e