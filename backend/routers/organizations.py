#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
组织管理 API 路由

提供组织创建、成员管理等功能
"""

from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import sys
import os

_current_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_current_dir)
_backend_dir = os.path.dirname(_project_root)

for _p in [_backend_dir, _project_root]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.core.organization_deps import (
    get_current_user,
    get_current_organization,
    get_organization_member,
    require_role,
    require_owner,
    Role,
    Organization as OrgModel,
    OrganizationMember,
    User,
    get_db,
)

router = APIRouter(prefix="/api/v1/organizations", tags=["组织管理"])


class CreateOrganizationRequest(BaseModel):
    name: str


class InviteMemberRequest(BaseModel):
    email: str
    role: str = "member"


class MemberResponse(BaseModel):
    id: int
    user_id: int
    username: str
    email: str
    role: str
    joined_at: str


class OrganizationResponse(BaseModel):
    id: int
    name: str
    plan: str
    created_at: str


@router.post("/", response_model=OrganizationResponse)
async def create_organization(
    request: CreateOrganizationRequest,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """创建新组织（创建者自动成为 owner）"""
    if current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": "E2207", "message": "用户已属于其他组织"}
        )

    org = OrgModel(name=request.name, plan="free")
    db.add(org)
    db.flush()

    member = OrganizationMember(
        organization_id=org.id,
        user_id=current_user.id,
        role=Role.OWNER.value
    )
    db.add(member)

    current_user.organization_id = org.id
    db.commit()
    db.refresh(org)

    return OrganizationResponse(
        id=org.id,
        name=org.name,
        plan=org.plan,
        created_at=org.created_at.isoformat() if org.created_at else ""
    )


@router.get("/me", response_model=OrganizationResponse)
async def get_my_organization(
    org: OrgModel = Depends(get_current_organization)
):
    """获取当前用户所属组织"""
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        plan=org.plan,
        created_at=org.created_at.isoformat() if org.created_at else ""
    )


@router.get("/members", response_model=List[MemberResponse])
async def list_members(
    org: OrgModel = Depends(get_current_organization),
    db=Depends(get_db)
):
    """列出组织所有成员"""
    members = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == org.id
    ).all()

    result = []
    for m in members:
        user = db.query(User).filter(User.id == m.user_id).first()
        if user:
            result.append(MemberResponse(
                id=m.id,
                user_id=m.user_id,
                username=user.username,
                email=user.email or "",
                role=m.role,
                joined_at=m.joined_at.isoformat() if m.joined_at else ""
            ))
    return result


@router.post("/members/invite")
async def invite_member(
    request: InviteMemberRequest,
    org: OrgModel = Depends(get_current_organization),
    member: OrganizationMember = Depends(get_organization_member),
    db=Depends(get_db)
):
    """邀请成员加入组织（邀请前校验席位额度，P1a）"""
    if member.role not in [Role.OWNER.value, Role.ADMIN.value]:
        raise HTTPException(status_code=403, detail={"error_code": "E2203", "message": "需要管理员或所有者权限"})

    # P1a：邀请前校验席位额度（(成员行数 - 排除OWNER数) > max_seats 则拒绝）
    from backend.core.database_config import db_manager
    from backend.services.resource_quota import check_and_raise

    check_and_raise(
        db_manager,
        feature="seat",
        user_id=member.user_id,
        org_id=org.id,
        delta=1,
    )

    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error_code": "USER_NOT_FOUND", "message": "用户不存在"})

    if user.organization_id:
        raise HTTPException(status_code=400, detail={"error_code": "E2208", "message": "用户已属于其他组织"})

    existing = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == user.id,
        OrganizationMember.organization_id == org.id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail={"error_code": "E2209", "message": "用户已是组织成员"})

    new_role = request.role if request.role in [r.value for r in Role] else Role.MEMBER.value
    new_member = OrganizationMember(
        organization_id=org.id,
        user_id=user.id,
        role=new_role,
        invited_by=member.user_id
    )
    db.add(new_member)
    user.organization_id = org.id
    db.commit()

    return {"message": "邀请成功"}


@router.delete("/members/{user_id}")
async def remove_member(
    user_id: int,
    org: OrgModel = Depends(get_current_organization),
    member: OrganizationMember = Depends(get_organization_member),
    db=Depends(get_db)
):
    """移除组织成员（仅 owner 可执行）"""
    if member.role != Role.OWNER.value:
        raise HTTPException(status_code=403, detail={"error_code": "E2206", "message": "仅组织所有者可执行此操作"})

    target = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == user_id,
        OrganizationMember.organization_id == org.id
    ).first()
    if not target:
        raise HTTPException(status_code=404, detail={"error_code": "MEMBER_NOT_FOUND", "message": "成员不存在"})

    if target.role == Role.OWNER.value:
        raise HTTPException(status_code=400, detail={"error_code": "E2210", "message": "无法移除所有者"})

    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.organization_id = None

    db.delete(target)
    db.commit()
    return {"message": "成员已移除"}


@router.patch("/members/{user_id}/role")
async def change_member_role(
    user_id: int,
    new_role: str,
    org: OrgModel = Depends(get_current_organization),
    member: OrganizationMember = Depends(get_organization_member),
    db=Depends(get_db)
):
    """修改成员角色（仅 owner 可执行）"""
    if member.role != Role.OWNER.value:
        raise HTTPException(status_code=403, detail={"error_code": "E2206", "message": "仅组织所有者可执行此操作"})

    if new_role not in [r.value for r in Role]:
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_ROLE", "message": "无效的角色"})

    target = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == user_id,
        OrganizationMember.organization_id == org.id
    ).first()
    if not target:
        raise HTTPException(status_code=404, detail={"error_code": "MEMBER_NOT_FOUND", "message": "成员不存在"})

    if target.role == Role.OWNER.value:
        raise HTTPException(status_code=400, detail={"error_code": "E2211", "message": "无法修改所有者角色"})

    target.role = new_role
    db.commit()
    return {"message": f"角色已更新为 {new_role}"}
