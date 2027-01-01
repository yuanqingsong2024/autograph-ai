"""Stripe 托管结账。权益唯一写入点是已核对账单和到期回收。"""
import asyncio
import logging
import os
import time
import uuid

import stripe
from sqlalchemy.exc import IntegrityError

from backend.core.database import SessionLocal
from backend.models.delivery_models import BillingEvent, BillingOrder
from backend.models.organization_models import Organization
from backend.services.billing.pricing_service import get_pricing_service
from backend.services.org_context import _normalize_plan
from backend.services.billing.entitlements import eligible_plan
from backend.services.billing.pilot import apply_refund, gate, payment_intent, require_pilot

logger = logging.getLogger(__name__)
PAID = {"invoice.paid", "invoice.payment_succeeded"}
SUPPORTED = PAID | {
    "charge.refunded",
    "invoice.payment_failed", "customer.subscription.created", "customer.subscription.updated",
    "customer.subscription.deleted", "checkout.session.expired", "checkout.session.completed",
}


def _plain(obj):
    if hasattr(obj, "to_dict_recursive"):
        return obj.to_dict_recursive()
    return obj.to_dict() if hasattr(obj, "to_dict") else obj


def _order(db, org_id):
    return db.query(BillingOrder).filter_by(open_org=org_id).with_for_update().first()


def expire_entitlements(db, now):
    """仅回收本系统订单，保留原有手工合同。由独立 worker 周期执行。"""
    candidates = db.query(BillingOrder).filter(
        BillingOrder.open_org.isnot(None), BillingOrder.paid_until > 0,
        BillingOrder.paid_until <= now, BillingOrder.status != "overdue",
    ).with_for_update().all()
    for order in candidates:
        org = db.get(Organization, order.org_id)
        if org and org.stripe_subscription_id == order.subscription and org.plan == order.plan:
            org.plan = "free"
            if order.cancel_pending:
                org.stripe_subscription_id = None
        if order.cancel_pending:
            order.status, order.open_org = "expired", None
        else:
            order.status = "overdue"
            logger.warning("billing_reconciliation_due order=%s", order.id)
    db.commit()
    return len(candidates)


class BillingService:
    def __init__(self):
        self.key = os.getenv("STRIPE_SECRET_KEY", "")
        self.webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")
        self.frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8455").rstrip("/")
        self.price_ids = {p: os.getenv("STRIPE_PRICE_" + p.upper()) for p in ("pro", "agency")}

    def _get_db(self):
        return SessionLocal()

    def status(self, org_id):
        with self._get_db() as db:
            org = db.get(Organization, org_id)
            if not org:
                raise ValueError("未找到组织")
            order = db.query(BillingOrder).filter_by(org_id=org_id).order_by(
                BillingOrder.open_org.isnot(None).desc(), BillingOrder.created.desc()).first()
            reason = gate(db, org_id, self.key)
            if not eligible_plan("pro") or not self.price_ids.get("pro") or not self.webhook_secret:
                reason = "试点支付尚未配置"
            return {
                "pilot_reason": reason, "pilot_plans": [] if reason else ["pro"],
                "organization_id": org_id, "plan": _normalize_plan(org.plan),
                "portal": bool(org.stripe_customer_id), "subscribed": bool(org.stripe_subscription_id),
                "status": order.status if order else "none",
                "requested_plan": order.plan if order and order.open_org else None,
                "paid_until": order.paid_until if order else None,
                "cancel_pending": bool(order and order.open_org and order.cancel_pending),
            }

    def _price(self, price_id):
        return _plain(stripe.StripeClient(self.key).v1.prices.retrieve(price_id))

    async def create_subscription(self, org_id, plan, payment_method_id=None):
        with self._get_db() as db:
            require_pilot(db, org_id, plan, self.key)
        if not self.webhook_secret:
            raise ValueError("账单通知尚未配置")
        price = self.price_ids.get(plan)
        if not price or payment_method_id:
            raise ValueError("请使用已配置的托管结账方案")
        amount = get_pricing_service().get_plan_price(plan) * 100
        remote = await asyncio.to_thread(self._price, price)
        recurring = remote.get("recurring") or {}
        if (not remote.get("active") or remote.get("currency") != "cny"
                or remote.get("unit_amount") != amount or not amount
                or recurring.get("interval") != "month" or recurring.get("interval_count") != 1
                or recurring.get("usage_type") != "licensed"):
            raise ValueError("支付价格与平台月费不一致，请联系管理员核对")
        with self._get_db() as db:
            require_pilot(db, org_id, plan, self.key)
            org = db.query(Organization).filter_by(id=org_id).with_for_update().one()
            if org.stripe_subscription_id or _normalize_plan(org.plan) != "free":
                raise ValueError("已有订阅或合同，请通过账单门户管理")
            if not org.stripe_customer_id:
                customer = await asyncio.to_thread(
                    stripe.Customer.create,
                    name=org.name, metadata={"org_id": str(org.id)}, api_key=self.key,
                    idempotency_key=f"ag-customer-{org.id}",
                )
                org.stripe_customer_id = customer.id
            order = _order(db, org_id)
            if order is None:
                order = BillingOrder(
                    id=uuid.uuid4().hex, org_id=org_id, open_org=org_id,
                    customer=org.stripe_customer_id, plan=plan, amount=amount, price=price,
                    status="pending", created=int(time.time()),
                )
                db.add(order)
            elif (order.plan != plan or order.status != "pending" or order.subscription
                  or order.amount != amount or order.price != price or order.customer != org.stripe_customer_id
                  or int(time.time()) - order.created >= 86400):
                raise ValueError("存在未完成订单，请处理原订单或等待其过期")
            try:
                db.commit()
            except IntegrityError as exc:
                raise ValueError("已有订单，请刷新账单") from exc
            require_pilot(db, org_id, plan, self.key)
            meta = {"order_id": order.id, "org_id": str(org_id), "plan": plan}
            session = await asyncio.to_thread(
                stripe.checkout.Session.create,
                api_key=self.key, idempotency_key=f"ag-checkout-{order.id}",
                mode="subscription", customer=order.customer,
                line_items=[{"price": order.price, "quantity": 1}],
                metadata=meta, subscription_data={"metadata": meta},
                success_url=f"{self.frontend_url}/pricing?checkout=return",
                cancel_url=f"{self.frontend_url}/pricing?checkout=cancel",
            )
            order.checkout = session.id
            db.commit()
            return {"url": session.url, "order_id": order.id, "status": "pending"}

    async def cancel_subscription(self, org_id):
        with self._get_db() as db:
            order = _order(db, org_id)
            if not order or not order.subscription or not order.paid_until:
                raise ValueError("没有可取消的已付订阅，存量合同请使用账单门户")
            result = await asyncio.to_thread(
                stripe.Subscription.modify, order.subscription, cancel_at_period_end=True, api_key=self.key,
            )
            if not result.cancel_at_period_end:
                raise ValueError("支付方未确认取消，请刷新账单")
            order.cancel_pending = True
            order.changed = int(time.time())
            db.commit()
            return {"status": "cancel_pending", "paid_until": order.paid_until}

    async def create_portal_session(self, org_id):
        with self._get_db() as db:
            org = db.get(Organization, org_id)
            if not org or not org.stripe_customer_id:
                raise ValueError("尚未建立账单账户")
            session = await asyncio.to_thread(
                stripe.billing_portal.Session.create,
                customer=org.stripe_customer_id, api_key=self.key,
                return_url=f"{self.frontend_url}/pricing?checkout=return",
            )
            return session.url

    async def handle_webhook(self, payload, signature):
        if not self.webhook_secret:
            raise ValueError("未配置账单通知")
        try:
            event = stripe.Webhook.construct_event(payload, signature, self.webhook_secret)
        except (ValueError, stripe.SignatureVerificationError) as exc:
            raise ValueError("账单通知无效") from exc
        data = _plain(event)
        # 停开试点仍要处理存量通知，但不能将未知环境推定为沙箱。
        live = self.key.startswith(("sk_live_", "rk_live_"))
        test = self.key.startswith(("sk_test_", "rk_test_"))
        if not (live or test) or data.get("livemode") is not live:
            raise ValueError("账单环境不符")
        return self.record(data)

    def record(self, event):
        kind = event["type"]
        if kind not in SUPPORTED:
            return {"received": True}
        with self._get_db() as db:
            if db.get(BillingEvent, event["id"]):
                return {"received": True, "outcome": "duplicate"}
            entry = BillingEvent(id=event["id"], kind=kind, created=event["created"])
            entry.live_mode = event.get("livemode") is True
            entry.outcome = self._apply(db, entry, event["data"]["object"])
            db.add(entry)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                if db.get(BillingEvent, event["id"]):
                    return {"received": True, "outcome": "duplicate"}
                raise
            if entry.outcome.startswith("review"):
                logger.warning("billing_review event=%s reason=%s", entry.id, entry.outcome)
            return {"received": True, "outcome": entry.outcome}

    def _apply(self, db, entry, obj):
        kind = entry.kind
        if kind == "charge.refunded":
            return apply_refund(db, entry, obj)
        invoice = kind.startswith("invoice.")
        details = (obj.get("parent") or {}).get("subscription_details") or obj.get("subscription_details") or {}
        meta = (details if invoice else obj).get("metadata") or {}
        sub = details.get("subscription") or obj.get("subscription")
        if kind.startswith("customer.subscription."):
            sub = obj["id"]
        if invoice:
            entry.invoice, entry.amount, entry.currency = obj["id"], obj.get("amount_paid"), obj.get("currency")
        if not meta.get("order_id") and not sub:
            return "review_unmatched"
        query = db.query(BillingOrder)
        query = query.filter_by(id=meta["order_id"]) if meta.get("order_id") else query.filter_by(subscription=sub)
        order = query.with_for_update().first()
        if not order:
            return "review_unmatched"
        entry.order_id = order.id
        if order.open_org is None:
            return "review_closed" if kind in PAID else "stale"
        org = db.get(Organization, order.org_id)
        if (not org or obj.get("customer") != order.customer or org.stripe_customer_id != order.customer
                or (sub and order.subscription not in (None, sub))
                or (meta.get("org_id") and str(order.org_id) != meta["org_id"])
                or (meta.get("plan") and order.plan != meta["plan"])):
            return "review_mismatch"
        if kind.startswith("checkout.session."):
            if order.checkout and order.checkout != obj["id"]:
                return "review_checkout"
            if kind == "checkout.session.expired" and not order.subscription:
                order.status, order.open_org = "expired", None
            elif sub:
                order.subscription = sub
            return "checkout"
        if not sub or org.stripe_subscription_id not in (None, sub):
            return "review_subscription"
        if not invoice:
            if not meta.get("plan") and kind != "customer.subscription.deleted":
                return "review_metadata"
            if entry.created < order.changed:
                return "stale"
            order.changed, order.subscription = entry.created, sub
            if kind == "customer.subscription.deleted" or obj.get("status") in ("canceled", "incomplete_expired"):
                order.cancel_pending = True
                if order.paid_until <= int(time.time()):
                    order.status, order.open_org = "expired", None
                    if org.stripe_subscription_id == sub:
                        if org.plan == order.plan:
                            org.plan = "free"
                        org.stripe_subscription_id = None
                return "ended"
            order.cancel_pending = bool(obj.get("cancel_at_period_end"))
            return "subscription"
        lines = (obj.get("lines") or {}).get("data") or []
        if len(lines) != 1 or obj["lines"].get("has_more"):
            return "review_lines"
        line = lines[0]
        price = ((line.get("pricing") or {}).get("price_details") or {}).get("price") or (line.get("price") or {}).get("id")
        end = (line.get("period") or {}).get("end")
        if price != order.price or entry.currency != "cny" or not end:
            return "review_price"
        if db.query(BillingEvent).filter_by(receipt=entry.invoice).first():
            return "duplicate_invoice"
        if kind == "invoice.payment_failed":
            if end <= order.paid_until:
                return "stale"
            order.subscription, order.failed_until = sub, max(end, order.failed_until)
            order.status = "past_due" if order.paid_until else "failed"
            return "failed"
        if entry.amount != order.amount or obj.get("status") != "paid" or obj.get("paid_out_of_band"):
            return "review_amount"
        if org.plan not in ("free", order.plan):
            return "review_contract"
        entry.payment_intent = payment_intent(obj)
        entry.receipt = entry.invoice
        order.subscription = sub
        order.paid_until = max(order.paid_until, end)
        if order.paid_until > int(time.time()):
            org.plan, org.stripe_subscription_id = order.plan, sub
            order.status = "active" if order.paid_until >= order.failed_until else "past_due"
        else:
            order.status = "overdue"
        return "paid"


def get_billing_service():
    return BillingService()
