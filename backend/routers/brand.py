#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
品牌档案 API 路由

提供品牌的 CRUD 操作。
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.core.database import get_db
except ImportError:
    from middleware.auth_middleware import get_current_user
    from backend.core.database import get_db

try:
    from backend.models.db_models import Brand
except ImportError:
    from models.db_models import Brand

router = APIRouter(prefix="/api/v1/brands", tags=["品牌管理"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class CreateBrandRequest(BaseModel):
    """创建品牌请求"""
    name: str = Field(..., description="品牌名称", min_length=1, max_length=200)
    domain: Optional[str] = Field(None, description="品牌域名")
    logo_url: Optional[str] = Field(None, description="Logo URL")
    description: Optional[str] = Field(None, description="品牌简介")
    social_links: Optional[dict] = Field(None, description="社交媒体链接")


class UpdateBrandRequest(BaseModel):
    """更新品牌请求"""
    name: Optional[str] = Field(None, description="品牌名称")
    domain: Optional[str] = Field(None, description="品牌域名")
    logo_url: Optional[str] = Field(None, description="Logo URL")
    description: Optional[str] = Field(None, description="品牌简介")
    social_links: Optional[dict] = Field(None, description="社交媒体链接")
    is_active: Optional[bool] = Field(None, description="是否启用")


# =============================================================================
# API 端点
# =============================================================================

@router.get("")
async def list_brands(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取品牌列表

    返回当前用户的所有品牌。
    """
    brands = db.query(Brand).filter(
        Brand.user_id == current_user["id"],
        Brand.is_active == True
    ).order_by(Brand.updated_at.desc()).all()

    return {
        "success": True,
        "data": [b.to_dict() for b in brands]
    }


@router.post("")
async def create_brand(
    request: CreateBrandRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    创建品牌

    创建新的品牌档案。
    """
    import json
    from datetime import datetime

    # P1a：创建前校验网站数量额度（brand 无 organization_id，按 user 维度计）
    from backend.core.database_config import db_manager
    from backend.services.resource_quota import check_and_raise, get_user_org_id

    _real_org = get_user_org_id(db_manager, int(current_user["id"]))
    check_and_raise(
        db_manager,
        feature="website",
        user_id=int(current_user["id"]),
        org_id=_real_org,
        delta=1,
    )

    social_json = json.dumps(request.social_links) if request.social_links else None

    brand = Brand(
        user_id=current_user["id"],
        name=request.name,
        domain=request.domain,
        logo_url=request.logo_url,
        description=request.description,
        social_links=social_json,
        is_active=True,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
    db.add(brand)
    db.commit()
    db.refresh(brand)

    return {
        "success": True,
        "message": "品牌创建成功",
        "data": brand.to_dict()
    }


@router.get("/{brand_id}")
async def get_brand(
    brand_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取品牌详情
    """
    brand = db.query(Brand).filter(
        Brand.id == brand_id,
        Brand.user_id == current_user["id"]
    ).first()

    if not brand:
        raise HTTPException(status_code=404, detail="品牌不存在")

    return {
        "success": True,
        "data": brand.to_dict()
    }


@router.put("/{brand_id}")
async def update_brand(
    brand_id: int,
    request: UpdateBrandRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    更新品牌
    """
    import json
    from datetime import datetime

    brand = db.query(Brand).filter(
        Brand.id == brand_id,
        Brand.user_id == current_user["id"]
    ).first()

    if not brand:
        raise HTTPException(status_code=404, detail="品牌不存在")

    # 更新字段
    if request.name is not None:
        brand.name = request.name
    if request.domain is not None:
        brand.domain = request.domain
    if request.logo_url is not None:
        brand.logo_url = request.logo_url
    if request.description is not None:
        brand.description = request.description
    if request.social_links is not None:
        brand.social_links = json.dumps(request.social_links)
    if request.is_active is not None:
        brand.is_active = request.is_active

    brand.updated_at = datetime.now()
    db.commit()
    db.refresh(brand)

    return {
        "success": True,
        "message": "品牌更新成功",
        "data": brand.to_dict()
    }


@router.delete("/{brand_id}")
async def delete_brand(
    brand_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    删除品牌（软删除）

    将品牌 is_active 设为 False。
    """
    from datetime import datetime

    brand = db.query(Brand).filter(
        Brand.id == brand_id,
        Brand.user_id == current_user["id"]
    ).first()

    if not brand:
        raise HTTPException(status_code=404, detail="品牌不存在")

    brand.is_active = False
    brand.updated_at = datetime.now()
    db.commit()

    return {
        "success": True,
        "message": "品牌已删除"
    }
