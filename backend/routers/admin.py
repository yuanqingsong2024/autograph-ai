#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Admin 管理后台 API 路由
"""

from typing import Dict, List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
import sys
import os

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.models.db_models import User
from backend.models.organization_models import Organization, OrganizationMember
from backend.core.database import SessionLocal
from backend.middleware.auth_middleware import get_current_user
from backend.services.org_context import _normalize_plan

router = APIRouter(prefix="/api/v1/admin", tags=["管理后台"])


class AdminUserResponse(BaseModel):
    id: int
    username: str
    email: str
    organization_id: Optional[int] = None
    plan: str = "free"
    is_active: str
    created_at: Optional[str] = None
    last_login: Optional[str] = None


class AdminOrgResponse(BaseModel):
    id: int
    name: str
    plan: str
    member_count: int
    created_at: Optional[str] = None


def _is_admin_flag(value) -> bool:
    """兼容 is_admin 为 str/bool/int 的多种存储形态"""
    if value is True or value == 1:
        return True
    if isinstance(value, str) and value.strip().lower() in {"true", "1", "yes"}:
        return True
    return False


def get_admin_user(current_user: dict = Depends(get_current_user)):
    """验证管理员权限（依赖真实 JWT 用户）"""
    if not current_user:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    # get_current_user 已映射 role；同时兼容直接带 is_admin 的注入
    if current_user.get("role") == "admin" or _is_admin_flag(current_user.get("is_admin")):
        return current_user
    if "admin" in (current_user.get("permissions") or []):
        return current_user
    raise HTTPException(status_code=403, detail="需要管理员权限")


def get_db():
    return SessionLocal()


@router.get("/users", response_model=List[AdminUserResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: str = None,
    admin: dict = Depends(get_admin_user),
):
    """列出所有用户（分页、搜索）"""
    db = get_db()
    try:
        query = db.query(User)
        if search:
            query = query.filter(
                (User.username.ilike(f"%{search}%")) |
                (User.email.ilike(f"%{search}%"))
            )
        users = query.offset(skip).limit(limit).all()
        
        result = []
        for u in users:
            org = None
            plan = "free"
            if u.organization_id:
                org = db.query(Organization).filter(Organization.id == u.organization_id).first()
                if org:
                    plan = _normalize_plan(org.plan)
            result.append(AdminUserResponse(
                id=u.id,
                username=u.username,
                email=u.email or "",
                organization_id=u.organization_id,
                plan=plan,
                is_active=u.is_active,
                created_at=str(u.created_at) if u.created_at else None,
                last_login=str(u.last_login) if u.last_login else None,
            ))
        return result
    finally:
        db.close()


@router.patch("/users/{user_id}/suspend")
async def suspend_user(
    user_id: int,
    admin: dict = Depends(get_admin_user),
):
    """暂停用户"""
    db = get_db()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        
        user.is_active = 'false'
        db.commit()
        return {"message": "用户已暂停"}
    finally:
        db.close()


@router.patch("/users/{user_id}/activate")
async def activate_user(
    user_id: int,
    admin: dict = Depends(get_admin_user),
):
    """激活用户"""
    db = get_db()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        
        user.is_active = 'true'
        db.commit()
        return {"message": "用户已激活"}
    finally:
        db.close()


@router.get("/organizations", response_model=List[AdminOrgResponse])
async def list_organizations(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin: dict = Depends(get_admin_user),
):
    """列出所有组织"""
    db = get_db()
    try:
        orgs = db.query(Organization).offset(skip).limit(limit).all()
        
        result = []
        for org in orgs:
            member_count = db.query(OrganizationMember).filter(
                OrganizationMember.organization_id == org.id
            ).count()
            result.append(AdminOrgResponse(
                id=org.id,
                name=org.name,
                plan=_normalize_plan(org.plan),
                member_count=member_count,
                created_at=str(org.created_at) if org.created_at else None,
            ))
        return result
    finally:
        db.close()


@router.get("/analytics/overview")
async def get_analytics_overview(
    admin: dict = Depends(get_admin_user),
):
    """获取分析概览"""
    db = get_db()
    try:
        total_users = db.query(User).count()
        total_orgs = db.query(Organization).count()
        
        active_orgs = db.query(Organization).filter(
            Organization.plan != "free"
        ).count()
        
        return {
            "total_users": total_users,
            "total_organizations": total_orgs,
            "active_subscriptions": active_orgs,
            "free_tier_conversion_rate": (
                (total_orgs - active_orgs) / total_orgs * 100
                if total_orgs > 0 else 0
            ),
        }
    finally:
        db.close()
