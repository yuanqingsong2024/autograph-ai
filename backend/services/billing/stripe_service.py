#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Stripe 支付服务

提供订阅管理、支付处理和 webhook 处理
"""

import os
import sys
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import stripe
from backend.models.organization_models import Organization
from backend.core.database import SessionLocal


class BillingService:
    """Stripe 支付服务"""

    def __init__(self):
        stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
        self.webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")
        self.frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")

        self.price_ids = {
            "free": None,
            "pro": os.getenv("STRIPE_PRICE_PRO"),
            "agency": os.getenv("STRIPE_PRICE_AGENCY"),
            "enterprise": os.getenv("STRIPE_PRICE_ENTERPRISE"),
        }

    def _get_db(self):
        return SessionLocal()

    async def create_or_get_customer(self, org: Organization, user_email: str) -> str:
        """获取或创建 Stripe Customer"""
        if org.stripe_customer_id:
            return org.stripe_customer_id

        customer = stripe.Customer.create(
            email=user_email,
            name=org.name,
            metadata={"org_id": str(org.id)}
        )

        db = self._get_db()
        try:
            org.stripe_customer_id = customer.id
            db.commit()
        finally:
            db.close()

        return customer.id

    async def create_subscription(
        self,
        org_id: int,
        plan: str,
        payment_method_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """创建订阅"""
        db = self._get_db()
        try:
            org = db.query(Organization).filter(Organization.id == org_id).first()
            if not org:
                raise ValueError(f"Organization {org_id} not found")

            customer_id = await self.create_or_get_customer(org, "")

            price_id = self.price_ids.get(plan)
            if not price_id:
                raise ValueError(f"Invalid plan: {plan}")

            if payment_method_id:
                stripe.PaymentMethod.attach(
                    payment_method_id,
                    customer=customer_id
                )
                stripe.Customer.modify(
                    customer_id,
                    invoice_settings={"default_payment_method": payment_method_id}
                )

            subscription = stripe.Subscription.create(
                customer=customer_id,
                items=[{"price": price_id}],
                payment_behavior="default_incomplete",
                expand=["latest_invoice.payment_intent"],
                metadata={"org_id": str(org_id), "plan": plan}
            )

            org.stripe_subscription_id = subscription.id
            org.plan = plan
            db.commit()

            return {
                "subscription_id": subscription.id,
                "client_secret": subscription.latest_invoice.payment_intent.client_secret,
                "status": subscription.status,
            }
        finally:
            db.close()

    async def cancel_subscription(self, org_id: int) -> Dict[str, Any]:
        """取消订阅"""
        db = self._get_db()
        try:
            org = db.query(Organization).filter(Organization.id == org_id).first()
            if not org or not org.stripe_subscription_id:
                raise ValueError("No active subscription")

            subscription = stripe.Subscription.delete(org.stripe_subscription_id)

            org.plan = "free"
            org.stripe_subscription_id = None
            db.commit()

            return {"status": subscription.status, "canceled_at": subscription.canceled_at}
        finally:
            db.close()

    async def create_portal_session(self, org_id: int) -> str:
        """创建客户门户会话"""
        db = self._get_db()
        try:
            org = db.query(Organization).filter(Organization.id == org_id).first()
            if not org or not org.stripe_customer_id:
                raise ValueError("No billing account")

            session = stripe.billing_portal.Session.create(
                customer=org.stripe_customer_id,
                return_url=f"{self.frontend_url}/settings/billing"
            )
            return session.url
        finally:
            db.close()

    async def handle_webhook(self, payload: bytes, signature: str) -> Dict[str, Any]:
        """处理 Stripe Webhook"""
        if not self.webhook_secret:
            raise ValueError("STRIPE_WEBHOOK_SECRET not configured")

        try:
            event = stripe.Webhook.construct_event(
                payload, signature, self.webhook_secret
            )
        except ValueError:
            raise ValueError("Invalid signature")

        handlers = {
            "customer.subscription.created": self._handle_subscription_created,
            "customer.subscription.updated": self._handle_subscription_updated,
            "customer.subscription.deleted": self._handle_subscription_deleted,
            "invoice.payment_succeeded": self._handle_invoice_paid,
            "invoice.payment_failed": self._handle_invoice_failed,
        }

        handler = handlers.get(event["type"])
        if handler:
            await handler(event["data"]["object"])

        return {"received": True}

    async def _handle_subscription_created(self, subscription: dict):
        """处理订阅创建"""
        org_id = subscription.get("metadata", {}).get("org_id")
        if not org_id:
            return

        db = self._get_db()
        try:
            org = db.query(Organization).filter(Organization.id == int(org_id)).first()
            if org:
                org.stripe_subscription_id = subscription["id"]
                # 安全默认（P1 商业漏洞修复 + PM 决策 8b）：
                # - metadata 缺 plan / 空串 → 保持原值 + 告警（不得默认 pro）
                # - 未知 plan 值 → 按 free 归一化 + 告警（降级但不沉默）
                from backend.services.org_context import _normalize_plan
                new_plan = subscription.get("metadata", {}).get("plan")
                if not new_plan:
                    logger.warning(
                        "Stripe webhook 订阅事件缺 metadata.plan（subscription=%s），"
                        "org_id=%s 套餐保持原值并记录——不再默认 pro",
                        subscription.get("id"), org_id,
                    )
                else:
                    normalized = _normalize_plan(new_plan)
                    if normalized != str(new_plan).strip():
                        logger.warning(
                            "Stripe webhook 收到未知 plan %r，已按 free 归一化处理"
                            "（subscription=%s, org_id=%s）—— PM 决策 8b",
                            new_plan, subscription.get("id"), org_id,
                        )
                    org.plan = normalized
                db.commit()
        finally:
            db.close()

    async def _handle_subscription_updated(self, subscription: dict):
        """处理订阅更新"""
        org_id = subscription.get("metadata", {}).get("org_id")
        if not org_id:
            return

        db = self._get_db()
        try:
            org = db.query(Organization).filter(Organization.id == int(org_id)).first()
            if org:
                new_plan = subscription.get("metadata", {}).get("plan")
                if new_plan:
                    # PM 决策 8b：未知 plan 归一化为 free + 告警（不得原样写入脏值）
                    from backend.services.org_context import _normalize_plan
                    normalized = _normalize_plan(new_plan)
                    if normalized != str(new_plan).strip():
                        logger.warning(
                            "Stripe webhook 订阅更新收到未知 plan %r，已按 free 归一化"
                            "（subscription=%s, org_id=%s）—— PM 决策 8b",
                            new_plan, subscription.get("id"), org_id,
                        )
                    org.plan = normalized
                    db.commit()
        finally:
            db.close()

    async def _handle_subscription_deleted(self, subscription: dict):
        """处理订阅删除"""
        org_id = subscription.get("metadata", {}).get("org_id")
        if not org_id:
            return

        db = self._get_db()
        try:
            org = db.query(Organization).filter(Organization.id == int(org_id)).first()
            if org:
                org.plan = "free"
                org.stripe_subscription_id = None
                db.commit()
        finally:
            db.close()

    async def _handle_invoice_paid(self, invoice: dict):
        """处理支付成功"""
        pass

    async def _handle_invoice_failed(self, invoice: dict):
        """处理支付失败"""
        pass


def get_billing_service() -> BillingService:
    return BillingService()
