#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
排名追踪 API 路由

提供关键词排名追踪的 RESTful API。
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from backend.services.rank_tracking_service import RankTrackingService
except ImportError:
    from backend.services.rank_tracking_service import RankTrackingService

router = APIRouter(prefix="/api/v1/rank-tracking", tags=["排名追踪"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class CreateConfigRequest(BaseModel):
    """创建配置请求"""
    domain: str = Field(..., description="追踪域名", min_length=1, max_length=500)
    name: Optional[str] = Field(default=None, description="配置名称")
    location_code: Optional[str] = Field(default=None, description="地理位置代码")
    location_name: Optional[str] = Field(default=None, description="地理位置名称")
    language_code: str = Field(default="en", description="语言代码")
    devices: str = Field(default="both", pattern="^(desktop|mobile|both)$", description="设备类型")
    serp_depth: int = Field(default=100, ge=10, le=500, description="SERP 深度")
    schedule_interval: str = Field(default="weekly", pattern="^(daily|weekly|monthly)$", description="调度间隔")
    notes: Optional[str] = Field(default=None, description="备注")


class UpdateConfigRequest(BaseModel):
    """更新配置请求"""
    name: Optional[str] = Field(default=None, description="配置名称")
    location_code: Optional[str] = Field(default=None, description="地理位置代码")
    location_name: Optional[str] = Field(default=None, description="地理位置名称")
    language_code: Optional[str] = Field(default=None, description="语言代码")
    devices: Optional[str] = Field(default=None, pattern="^(desktop|mobile|both)$", description="设备类型")
    serp_depth: Optional[int] = Field(default=None, ge=10, le=500, description="SERP 深度")
    schedule_interval: Optional[str] = Field(default=None, pattern="^(daily|weekly|monthly)$", description="调度间隔")
    is_active: Optional[bool] = Field(default=None, description="是否启用")
    notes: Optional[str] = Field(default=None, description="备注")


class AddKeywordsRequest(BaseModel):
    """添加关键词请求"""
    keywords: List[str] = Field(..., description="关键词列表", max_length=100)
    tags: Optional[List[str]] = Field(default=None, description="标签列表")


class RemoveKeywordsRequest(BaseModel):
    """移除关键词请求"""
    keyword_ids: List[int] = Field(..., description="要移除的关键词 ID 列表", max_length=500)


class UpdateKeywordTagsRequest(BaseModel):
    """更新关键词标签请求"""
    keyword_id: int = Field(..., description="关键词 ID")
    tags: List[str] = Field(..., description="新标签列表")


class TriggerCheckRequest(BaseModel):
    """触发检查请求"""
    keyword_ids: Optional[List[int]] = Field(default=None, description="要检查的关键词 ID 列表（None 表示全部）")


class GetResultsRequest(BaseModel):
    """获取结果请求"""
    config_id: int = Field(..., description="配置 ID")
    device: str = Field(default="desktop", pattern="^(desktop|mobile)$", description="设备类型")


class GetTrendRequest(BaseModel):
    """获取趋势请求"""
    config_id: int = Field(..., description="配置 ID")
    device: str = Field(default="desktop", pattern="^(desktop|mobile)$", description="设备类型")
    since_days: int = Field(default=30, ge=7, le=365, description="历史天数")


class GetMatrixRequest(BaseModel):
    """获取位置矩阵请求"""
    config_id: int = Field(..., description="配置 ID")
    device: str = Field(default="desktop", pattern="^(desktop|mobile)$", description="设备类型")
    run_limit: int = Field(default=5, ge=1, le=20, description="最多显示的运行次数")


class GetKeywordHistoryRequest(BaseModel):
    """获取关键词历史请求"""
    keyword_id: int = Field(..., description="关键词 ID")
    device: str = Field(default="desktop", pattern="^(desktop|mobile)$", description="设备类型")
    since_days: int = Field(default=90, ge=7, le=365, description="历史天数")


class EstimateCostRequest(BaseModel):
    """成本估算请求"""
    config_id: int = Field(..., description="配置 ID")


# =============================================================================
# 配置管理 API
# =============================================================================

@router.get("/configs", response_model=dict)
async def get_configs(
    is_active: Optional[bool] = Query(default=None, description="是否只返回活跃配置"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取排名追踪配置列表
    
    - **is_active**: 是否只返回活跃配置
    """
    service = RankTrackingService()
    configs = service.get_configs(
        user_id=current_user["id"],
        is_active=is_active
    )
    
    return {
        "success": True,
        "data": {
            "configs": configs,
            "count": len(configs)
        }
    }


@router.get("/configs/{config_id}", response_model=dict)
async def get_config_detail(
    config_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    获取配置详情
    
    - **config_id**: 配置 ID
    """
    service = RankTrackingService()
    config = service.get_config_detail(
        config_id=config_id,
        user_id=current_user["id"]
    )
    
    if not config:
        return {
            "success": False,
            "message": "配置不存在或无权限"
        }
    
    return {
        "success": True,
        "data": config
    }


@router.post("/configs", response_model=dict)
async def create_config(
    request: CreateConfigRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    创建排名追踪配置
    
    - **domain**: 追踪域名
    - **name**: 配置名称（可选）
    - **location_code**: 地理位置代码
    - **location_name**: 地理位置名称
    - **language_code**: 语言代码（默认 en）
    - **devices**: 设备类型（desktop/mobile/both）
    - **serp_depth**: SERP 深度（默认 100）
    - **schedule_interval**: 调度间隔（daily/weekly/monthly）
    - **notes**: 备注
    """
    service = RankTrackingService()
    result = service.create_config(
        user_id=current_user["id"],
        domain=request.domain,
        name=request.name,
        location_code=request.location_code,
        location_name=request.location_name,
        language_code=request.language_code,
        devices=request.devices,
        serp_depth=request.serp_depth,
        schedule_interval=request.schedule_interval,
        notes=request.notes
    )
    
    return {
        "success": True,
        "data": result
    }


@router.put("/configs/{config_id}", response_model=dict)
async def update_config(
    config_id: int,
    request: UpdateConfigRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    更新排名追踪配置
    
    - **config_id**: 配置 ID
    """
    service = RankTrackingService()
    
    # 过滤掉 None 值
    updates = {k: v for k, v in request.model_dump().items() if v is not None}
    
    result = service.update_config(
        config_id=config_id,
        user_id=current_user["id"],
        **updates
    )
    
    if not result:
        return {
            "success": False,
            "message": "配置不存在或无权限"
        }
    
    return {
        "success": True,
        "data": result
    }


@router.delete("/configs/{config_id}", response_model=dict)
async def delete_config(
    config_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    删除排名追踪配置
    
    - **config_id**: 配置 ID
    """
    service = RankTrackingService()
    success = service.delete_config(
        config_id=config_id,
        user_id=current_user["id"]
    )
    
    return {
        "success": success,
        "message": "配置删除成功" if success else "配置不存在或无权限"
    }


# =============================================================================
# 关键词管理 API
# =============================================================================

@router.post("/keywords/add", response_model=dict)
async def add_keywords(
    config_id: int,
    request: AddKeywordsRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    添加追踪关键词
    
    - **config_id**: 配置 ID
    - **keywords**: 关键词列表
    - **tags**: 标签列表（可选）
    """
    service = RankTrackingService()
    result = service.add_keywords(
        config_id=config_id,
        user_id=current_user["id"],
        keywords=request.keywords,
        tags=request.tags
    )
    
    return {
        "success": result.get("success", False),
        "data": result
    }


@router.post("/keywords/remove", response_model=dict)
async def remove_keywords(
    request: RemoveKeywordsRequest,
    config_id: int = Query(..., description="配置 ID"),
    current_user: dict = Depends(get_current_user)
):
    """
    移除追踪关键词
    
    - **config_id**: 配置 ID
    - **keyword_ids**: 要移除的关键词 ID 列表
    """
    service = RankTrackingService()
    result = service.remove_keywords(
        config_id=config_id,
        user_id=current_user["id"],
        keyword_ids=request.keyword_ids
    )
    
    return {
        "success": result.get("success", False),
        "data": result
    }


@router.put("/keywords/tags", response_model=dict)
async def update_keyword_tags(
    request: UpdateKeywordTagsRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    更新关键词标签
    
    - **keyword_id**: 关键词 ID
    - **tags**: 新标签列表
    """
    service = RankTrackingService()
    result = service.update_keyword_tags(
        keyword_id=request.keyword_id,
        user_id=current_user["id"],
        tags=request.tags
    )
    
    return {
        "success": result.get("success", False),
        "data": result
    }


# =============================================================================
# 排名检查 API
# =============================================================================

@router.post("/check", response_model=dict)
async def trigger_rank_check(
    request: TriggerCheckRequest,
    config_id: int = Query(..., description="配置 ID"),
    current_user: dict = Depends(get_current_user)
):
    """
    触发排名检查
    
    - **config_id**: 配置 ID
    - **keyword_ids**: 要检查的关键词 ID 列表（可选，为空表示全部）
    """
    service = RankTrackingService()
    result = service.trigger_check(
        config_id=config_id,
        user_id=current_user["id"],
        keyword_ids=request.keyword_ids
    )
    
    return {
        "success": result.get("success", False),
        "data": result,
        "message": result.get("error", "检查已触发")
    }


# =============================================================================
# 结果查询 API
# =============================================================================

@router.post("/results", response_model=dict)
async def get_latest_results(
    request: GetResultsRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    获取最新排名结果
    
    - **config_id**: 配置 ID
    - **device**: 设备类型（desktop/mobile）
    """
    service = RankTrackingService()
    result = service.get_latest_results(
        config_id=request.config_id,
        user_id=current_user["id"],
        device=request.device
    )
    
    return {
        "success": result.get("success", False),
        "data": result
    }


@router.post("/trend", response_model=dict)
async def get_trend_data(
    request: GetTrendRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    获取排名趋势数据
    
    - **config_id**: 配置 ID
    - **device**: 设备类型
    - **since_days**: 历史天数（默认 30）
    """
    service = RankTrackingService()
    result = service.get_trend_data(
        config_id=request.config_id,
        user_id=current_user["id"],
        device=request.device,
        since_days=request.since_days
    )
    
    return {
        "success": result.get("success", False),
        "data": result
    }


@router.post("/matrix", response_model=dict)
async def get_position_matrix(
    request: GetMatrixRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    获取位置矩阵
    
    - **config_id**: 配置 ID
    - **device**: 设备类型
    - **run_limit**: 最多显示的运行次数（默认 5）
    """
    service = RankTrackingService()
    result = service.get_position_matrix(
        config_id=request.config_id,
        user_id=current_user["id"],
        device=request.device,
        run_limit=request.run_limit
    )
    
    return {
        "success": result.get("success", False),
        "data": result
    }


@router.post("/keyword-history", response_model=dict)
async def get_keyword_history(
    request: GetKeywordHistoryRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    获取关键词排名历史
    
    - **keyword_id**: 关键词 ID
    - **device**: 设备类型
    - **since_days**: 历史天数（默认 90）
    """
    service = RankTrackingService()
    result = service.get_keyword_history(
        keyword_id=request.keyword_id,
        user_id=current_user["id"],
        device=request.device,
        since_days=request.since_days
    )
    
    return {
        "success": result.get("success", False),
        "data": result
    }


# =============================================================================
# 成本估算 API
# =============================================================================

@router.post("/estimate-cost", response_model=dict)
async def estimate_check_cost(
    request: EstimateCostRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    预估排名检查成本
    
    - **config_id**: 配置 ID
    """
    service = RankTrackingService()
    result = service.estimate_cost(
        config_id=request.config_id,
        user_id=current_user["id"]
    )
    
    return {
        "success": result.get("success", False),
        "data": result
    }
