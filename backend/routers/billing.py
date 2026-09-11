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

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.core.organization_deps import get_current_organization, Organization as OrgModel
from backend.services.billing.stripe_service import get_billing_service, BillingService

router = APIRouter(prefix="/api/v1/billing", tags=["计费管理"])


class CreateCheckoutRequest(BaseModel):
    plan: str
    payment_method_id: str = None


@router.post("/checkout")
async def create_checkout_session(
    request: CreateCheckoutRequest,
    org: OrgModel = Depends(get_current_organization),
    billing: BillingService = Depends(get_billing_service)
) -> Dict[str, Any]:
    """创建结账会话"""
    try:
        result = await billing.create_subscription(
            org_id=org.id,
            plan=request.plan,
            payment_method_id=request.payment_method_id
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error_code": "BILLING_ERROR", "message": str(e)})


@router.post("/portal")
async def create_portal(
    org: OrgModel = Depends(get_current_organization),
    billing: BillingService = Depends(get_billing_service)
) -> Dict[str, str]:
    """创建客户门户会话"""
    try:
        url = await billing.create_portal_session(org_id=org.id)
        return {"url": url}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error_code": "BILLING_ERROR", "message": str(e)})


@router.post("/cancel")
async def cancel_subscription(
    org: OrgModel = Depends(get_current_organization),
    billing: BillingService = Depends(get_billing_service)
) -> Dict[str, Any]:
    """取消订阅"""
    try:
        result = await billing.cancel_subscription(org_id=org.id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error_code": "BILLING_ERROR", "message": str(e)})


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    billing: BillingService = Depends(get_billing_service)
) -> Dict[str, str]:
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
    """获取可用套餐列表"""
    return {
        "plans": [
            {"id": "free", "name": "免费版", "price": 0, "features": ["5 关键词/天", "1 AI 生成/天"]},
            {"id": "pro", "name": "专业版", "price": 19, "features": ["不限关键词", "100 AI 生成/月", "GEO 追踪"]},
            {"id": "agency", "name": "团队版", "price": 99, "features": ["不限一切", "5 团队成员", "白标"]},
            {"id": "enterprise", "name": "企业版", "price": 499, "features": ["不限一切", "SSO", "SLA", "私有部署"]},
        ]
    }
