#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
组织权限依赖注入

提供组织上下文获取和基于角色的权限检查
"""

from enum import Enum
from typing import Optional, List
from fastapi import Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
import jwt
import sys
import os

_current_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_current_dir)
_backend_dir = os.path.dirname(_project_root)

for _p in [_backend_dir, _current_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.core.database import SessionLocal
from backend.models.db_models import User
from backend.models.organization_models import Organization, OrganizationMember


class Role(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


ROLE_PERMISSIONS = {
    Role.OWNER: ["*"],
    Role.ADMIN: ["read", "write", "manage_members", "manage_billing"],
    Role.MEMBER: ["read", "write"],
    Role.VIEWER: ["read"],
}

PERMISSION_GROUPS = {
    "read": ["read_content", "read_keywords", "read_seo", "read_geo"],
    "write": ["read", "write_content", "write_keywords", "write_seo", "write_geo"],
    "manage_members": ["read", "write", "invite_member", "remove_member", "change_role"],
    "manage_billing": ["read", "write", "manage_members", "view_billing", "change_plan"],
}


def get_db() -> Session:
    db = SessionLocal()
    try:
        return db
    finally:
        pass


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> User:
    """获取当前登录用户"""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "UNAUTHORIZED", "message": "未提供认证令牌"}
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "UNAUTHORIZED", "message": "无效的认证令牌格式"}
        )

    token = authorization[7:]
    from backend.core.settings import settings

    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="无效的令牌")

        user = db.query(User).filter(User.id == int(user_id)).first()
        if not user:
            raise HTTPException(status_code=401, detail="用户不存在")

        if user.is_active != 'true':
            raise HTTPException(status_code=403, detail="用户已被禁用")

        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail={"error_code": "TOKEN_EXPIRED", "message": "登录已过期"})
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail={"error_code": "UNAUTHORIZED", "message": "无效的令牌"})


def get_current_organization(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Organization:
    """获取当前用户所属组织"""
    if not current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error_code": "E2201",
                "message": "用户未加入任何组织",
                "type": "https://autograph.ai/errors/E2201"
            }
        )

    org = db.query(OrgModel).filter(OrgModel.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail={"error_code": "ORG_NOT_FOUND", "message": "组织不存在"})

    return org


def get_organization_member(
    current_user: User = Depends(get_current_user),
    current_org: Organization = Depends(get_current_organization),
    db: Session = Depends(get_db)
) -> OrganizationMember:
    """获取当前用户在组织中的成员信息"""
    member = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == current_org.id,
        OrganizationMember.user_id == current_user.id
    ).first()

    if not member:
        raise HTTPException(status_code=403, detail={"error_code": "E2202", "message": "您不是组织成员"})

    return member


def require_role(*allowed_roles: Role):
    """角色权限检查装饰器"""
    def dependency(
        member: OrganizationMember = Depends(get_organization_member)
    ):
        if member.role not in [r.value for r in allowed_roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error_code": "E2203",
                    "message": f"需要 {', '.join([r.value for r in allowed_roles])} 角色"
                }
            )
        return member
    return Depends(dependency)


def require_permission(*required_permissions: str):
    """细粒度权限检查"""
    def dependency(
        member: OrganizationMember = Depends(get_organization_member)
    ):
        role = Role(member.role)
        role_permissions = ROLE_PERMISSIONS.get(role, [])

        if "*" in role_permissions:
            return member

        all_permissions = set()
        for perm in role_permissions:
            all_permissions.update(PERMISSION_GROUPS.get(perm, [perm]))

        for req_perm in required_permissions:
            if req_perm not in all_permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail={
                        "error_code": "E2204",
                        "message": f"缺少权限: {req_perm}"
                    }
                )
        return member
    return Depends(dependency)


def require_owner_or_admin(
    member: OrganizationMember = Depends(get_organization_member)
):
    """仅允许所有者或管理员"""
    if member.role not in [Role.OWNER.value, Role.ADMIN.value]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error_code": "E2205", "message": "需要管理员或所有者权限"}
        )
    return member


def require_owner(
    member: OrganizationMember = Depends(get_organization_member)
):
    """仅允许所有者"""
    if member.role != Role.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error_code": "E2206", "message": "仅组织所有者可执行此操作"}
        )
    return member
