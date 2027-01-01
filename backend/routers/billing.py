#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Stripe 计费 API 路由
"""

from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
import sys
import os
import logging

logger = logging.getLogger(__name__)

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.middleware.auth_middleware import get_current_user
from backend.services.billing.pricing_service import get_pricing_service
from backend.services.billing.stripe_service import get_billing_service, BillingService

router = APIRouter(prefix="/api/v1/billing", tags=["计费管理"])

def _resolve_org_id(current_user: dict) -> int:
    """从 OrganizationMember / User.organization_id 解析真实 org_id（禁止用 user.id 冒充）"""
    user_id = current_user.get("id")
    if user_id is None:
        raise HTTPException(
            status_code=400,
            detail={"error_code": "ORG_REQUIRED", "message": "无法识别当前用户"},
        )

    from backend.core.database import SessionLocal
    from backend.models.organization_models import OrganizationMember
    from backend.models.db_models import User

    db = SessionLocal()
    try:
        member = (
            db.query(OrganizationMember)
            .filter(OrganizationMember.user_id == user_id)
            .order_by(OrganizationMember.joined_at.asc())
            .first()
        )
        if member and member.organization_id:
            return int(member.organization_id)

        user = db.query(User).filter(User.id == user_id).first()
        org_id = getattr(user, "organization_id", None) if user is not None else None
        if org_id:
            return int(org_id)

        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "ORG_REQUIRED",
                "message": "用户未加入任何组织，无法进行计费操作",
            },
        )
    finally:
        db.close()



def _billing_ready() -> bool:
    """检查支付基础设施是否就绪（Stripe key + organizations 表）"""
    if not os.getenv("STRIPE_SECRET_KEY") or not os.getenv("STRIPE_WEBHOOK_SECRET"):
        return False
    try:
        from sqlalchemy import inspect
        from backend.core.database import SessionLocal
        db = SessionLocal()
        try:
            tables = inspect(db.get_bind()).get_table_names()
            return {"organizations", "billing_orders", "billing_events"}.issubset(tables)
        finally:
            db.close()
    except Exception:
        return False


def _require_billing_ready():
    if not _billing_ready():
        raise HTTPException(
            status_code=503,
            detail={
                "error_code": "BILLING_NOT_CONFIGURED",
                "message": "支付功能尚未配置（需要 Stripe Key 与组织数据），请联系管理员",
            },
        )


def _can_manage(org_id, user_id):
    from backend.core.database import SessionLocal
    from backend.models.organization_models import OrganizationMember

    with SessionLocal() as db:
        return db.query(OrganizationMember.id).filter(
            OrganizationMember.organization_id == org_id, OrganizationMember.user_id == user_id,
            OrganizationMember.role.in_(("admin", "owner")),
        ).first() is not None


def _managed_org(user):
    org_id = _resolve_org_id(user)
    if not _can_manage(org_id, user["id"]):
        raise HTTPException(status_code=403, detail="请由组织所有者或管理员管理账单")
    return org_id


@router.get("/status")
def billing_status(current_user: dict = Depends(get_current_user),
                   billing: BillingService = Depends(get_billing_service)):
    from backend.services.org_context import get_user_org_by_db
    from backend.core.database import SessionLocal

    with SessionLocal() as db:
        org = get_user_org_by_db(db, current_user["id"])
    if not org:
        return {"organization_id": None, "plan": None, "can_manage": False, "status": "no_org"}
    state = billing.status(org["id"])
    state["can_manage"] = _can_manage(org["id"], current_user["id"])
    state["configured"] = _billing_ready()
    return state


class CreateCheckoutRequest(BaseModel):
    plan: str
    payment_method_id: str = None


@router.post("/checkout")
async def create_checkout_session(
    request: CreateCheckoutRequest,
    current_user: dict = Depends(get_current_user),
    billing: BillingService = Depends(get_billing_service)
) -> Dict[str, Any]:
    """创建结账会话"""
    _require_billing_ready()
    try:
        result = await billing.create_subscription(
            org_id=_managed_org(current_user),
            plan=request.plan,
            payment_method_id=request.payment_method_id
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error_code": "BILLING_ERROR", "message": str(e)})


@router.post("/portal")
async def create_portal(
    current_user: dict = Depends(get_current_user),
    billing: BillingService = Depends(get_billing_service)
) -> Dict[str, str]:
    """创建客户门户会话"""
    _require_billing_ready()
    try:
        url = await billing.create_portal_session(org_id=_managed_org(current_user))
        return {"url": url}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error_code": "BILLING_ERROR", "message": str(e)})


@router.post("/cancel")
async def cancel_subscription(
    current_user: dict = Depends(get_current_user),
    billing: BillingService = Depends(get_billing_service)
) -> Dict[str, Any]:
    """取消订阅"""
    _require_billing_ready()
    try:
        result = await billing.cancel_subscription(org_id=_managed_org(current_user))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error_code": "BILLING_ERROR", "message": str(e)})


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    billing: BillingService = Depends(get_billing_service)
) -> Dict[str, Any]:
    """Stripe Webhook 端点"""
    payload = await request.body()
    signature = request.headers.get("stripe-signature", "")

    try:
        result = await billing.handle_webhook(payload, signature)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error_code": "WEBHOOK_ERROR", "message": str(e)})


@router.get("/plans")
async def list_plans() -> Dict[str, list]:
    """
    获取可用套餐列表

    定价数据来自仓库根目录 pricing.json（唯一事实源），不硬编码。
    pricing.json 缺失或解析失败时服务启动即失败（fail-fast，见 main.py lifespan），
    不会静默回退旧价。

    公开端点（无需登录）：异常时不得泄露内部细节（堆栈/SQL/表名/异常原文）。
    """
    try:
        pricing = get_pricing_service()
        return {"plans": pricing.get_plans()}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("获取套餐列表失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail="服务暂时不可用")
