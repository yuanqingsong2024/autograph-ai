"""订阅事件不再授予权益。仅使用隔离本地订单及 Stripe SDK 的合成通知。"""
import asyncio
import hashlib
import hmac
import json
import time
from types import SimpleNamespace

import pytest
import stripe
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.delivery_models import BillingEvent, BillingOrder
from backend.models.organization_models import Organization, OrganizationMember
from backend.services.billing.pricing_service import get_pricing_service
from backend.services.billing.stripe_service import BillingService, expire_entitlements
from backend.services.org_context import get_user_org_by_db


@pytest.fixture
def sandbox(monkeypatch):
    engine = create_engine("sqlite://")
    for model in (Organization, OrganizationMember, BillingOrder, BillingEvent):
        model.__table__.create(engine)
    factory = sessionmaker(engine)
    with factory() as db:
        db.add(Organization(id=10, plan="free", name="本地验收"))
        db.add(OrganizationMember(user_id=1, organization_id=10, role="owner"))
        db.commit()
    service = BillingService()
    monkeypatch.setenv("BILLING_PILOT_MODE", "test")
    monkeypatch.setenv("BILLING_PILOT_ORGS", "10")
    service.key = "sk_test_local-fixture"
    service.webhook_secret = "local-fixture"
    service.price_ids = {"pro": "price_test", "agency": "price_second"}
    monkeypatch.setattr(service, "_get_db", factory)
    monkeypatch.setattr(stripe.Customer, "create", lambda **kw: SimpleNamespace(id="cus_test"))
    monkeypatch.setattr(service, "_price", lambda _: {
        "active": True, "currency": "cny", "unit_amount": get_pricing_service().get_plan_price("pro")*100,
        "recurring": {"interval": "month", "interval_count": 1, "usage_type": "licensed"},
    })
    calls = []
    def checkout(**kw):
        calls.append(kw)
        return SimpleNamespace(id="cs_test", url="checkout-fixture")
    monkeypatch.setattr(stripe.checkout.Session, "create", checkout)
    monkeypatch.setattr(stripe.Subscription, "modify", lambda *a, **kw: SimpleNamespace(cancel_at_period_end=True))
    result = asyncio.run(service.create_subscription(10, "pro"))
    assert result["status"] == "pending" and result["url"] == "checkout-fixture"
    assert service.status(10)["plan"] == "free"
    assert calls[0]["subscription_data"]["metadata"]["order_id"] == result["order_id"]
    service.meta = calls[0]["metadata"]
    service.calls = calls
    yield service
    engine.dispose()


def event(s, kind, key="one", created=None, **fields):
    row = {"customer": "cus_test", "id": "sub_test", "metadata": s.meta, **fields}
    return {"object": "event", "id": "evt_" + key, "type": kind,
            "created": created or int(time.time()), "data": {"object": row}}


def invoice(s, key, end, paid=True, **attrs):
    obj = dict(id="in_"+key, amount_paid=get_pricing_service().get_plan_price("pro")*100 if paid else 0,
               currency="cny", status="paid" if paid else "open",
               parent={"subscription_details": {"subscription": "sub_test", "metadata": s.meta}},
               lines={"data": [{"pricing": {"price_details": {"price": "price_test"}}, "period": {"end": end}}]})
    obj.update(attrs)
    return event(s, "invoice.payment_succeeded" if paid else "invoice.payment_failed", key, **obj)


def check(s, plan, count):
    with s._get_db() as db:
        org = get_user_org_by_db(db, 1)
        assert org["plan"] == plan
        pricing = get_pricing_service()
        assert pricing.get_plan_limits(org["plan"]) == pricing.get_plan_limits(plan)
        assert db.query(BillingEvent).filter(BillingEvent.receipt.isnot(None)).count() == count
        assert db.query(BillingOrder).count() == 1


@pytest.mark.parametrize("kind", ["customer.subscription.created", "customer.subscription.updated"])
@pytest.mark.parametrize("plan", [None, "", "wrong", "pro", "agency"])
def test_metadata_never_activates(sandbox, kind, plan, caplog):
    meta = dict(sandbox.meta)
    if plan is None:
        meta.pop("plan")
    else:
        meta["plan"] = plan
    sandbox.record(event(sandbox, kind, metadata=meta))
    check(sandbox, "free", 0)
    if plan not in ("pro",):
        assert "billing_review" in caplog.text


def test_checkout_retry_and_cancel_without_payment(sandbox):
    s = sandbox
    asyncio.run(s.create_subscription(10, "pro"))
    assert s.calls[0]["idempotency_key"] == s.calls[1]["idempotency_key"]
    s.record(event(s, "checkout.session.expired", id="cs_test"))
    assert s.status(10)["status"] == "expired"
    check(s, "free", 0)


def test_signed_payment_out_of_order_and_duplicate(sandbox):
    s = sandbox
    now = int(time.time())
    paid = dict(invoice(s, "paid", now+3600), livemode=False)
    payload = json.dumps(paid).encode()
    sig = hmac.new(s.webhook_secret.encode(), str(now).encode()+b"."+payload, hashlib.sha256).hexdigest()
    for outcome in ("paid", "duplicate"):
        result = asyncio.run(s.handle_webhook(payload, f"t={now},v1={sig}"))
        assert result["outcome"] == outcome
    assert s.record(dict(paid, id="evt_two", type="invoice.paid"))["outcome"] == "duplicate_invoice"
    s.record(event(s, "customer.subscription.created", "created", created=now-20))
    s.record(invoice(s, "old", now+3600, False))
    assert s.status(10)["status"] == "active"
    check(s, "pro", 1)


def test_failure_renewal_and_recovery(sandbox):
    s = sandbox
    end = int(time.time())+3600
    s.record(invoice(s, "bad", end, False))
    check(s, "free", 0)
    s.record(invoice(s, "first", end))
    s.record(invoice(s, "renew", end+3600, False))
    assert s.status(10)["status"] == "past_due"
    check(s, "pro", 1)
    with s._get_db() as db:
        assert expire_entitlements(db, end) == 1
    check(s, "free", 1)
    s.record(invoice(s, "next", end+3600))
    check(s, "pro", 2)


def test_cancel_at_end_and_late_notification(sandbox):
    s = sandbox
    end = int(time.time())+3600
    s.record(invoice(s, "first", end))
    asyncio.run(s.cancel_subscription(10))
    s.record(event(s, "customer.subscription.updated", created=end-7200, cancel_at_period_end=False))
    assert s.status(10)["cancel_pending"]
    check(s, "pro", 1)
    with s._get_db() as db:
        assert expire_entitlements(db, end) == 1
    s.record(invoice(s, "late", end))
    check(s, "free", 1)


@pytest.mark.parametrize("changes", [{"amount_paid": 1}, {"currency": "usd"}, {"customer": "other"}])
def test_requires_reconciliation(sandbox, changes):
    result = sandbox.record(invoice(sandbox, "diff", int(time.time())+1000, **changes))
    assert result["outcome"].startswith("review")
    check(sandbox, "free", 0)


def test_checkout_stops_before_redirect_on_wrong_price(sandbox, monkeypatch):
    monkeypatch.setattr(sandbox, "_price", lambda _: {"active": True, "currency": "usd"})
    with pytest.raises(ValueError, match="月费不一致"):
        asyncio.run(sandbox.create_subscription(10, "pro"))
    assert len(sandbox.calls) == 1
    check(sandbox, "free", 0)


def test_billing_status_and_real_quota_follow_the_same_order(sandbox, monkeypatch):
    from backend.routers.billing import billing_status
    from backend.services.quota_engine import QuotaEngine

    monkeypatch.setattr("backend.core.database.SessionLocal", sandbox._get_db)
    monkeypatch.setattr("backend.routers.billing._billing_ready", lambda: True)
    with sandbox._get_db() as db:
        db.add(OrganizationMember(user_id=2, organization_id=10, role="member"))
        db.commit()
    engine = QuotaEngine(redis_enabled=False, environment="test")
    end = int(time.time()) + 3600

    def verify(status, expected_plan, expected_limit):
        owner = billing_status({"id": 1}, sandbox)
        member = billing_status({"id": 2}, sandbox)
        assert owner["can_manage"] and not member["can_manage"]
        assert owner["status"] == member["status"] == status
        assert owner["plan"] == member["plan"] == expected_plan
        assert owner["organization_id"] == member["organization_id"] == 10
        usage = asyncio.run(engine.get_usage("org:10", owner["plan"], "ai_generation"))
        assert usage["limit"] == expected_limit and usage["remaining"] == expected_limit - usage["used"]
        assert usage["reset_at"]

    verify("pending", "free", 30)
    sandbox.record(invoice(sandbox, "paid", end))
    verify("active", "pro", 1000)
    sandbox.record(invoice(sandbox, "renew_failed", end + 3600, False))
    verify("past_due", "pro", 1000)
    with sandbox._get_db() as db:
        expire_entitlements(db, end)
    verify("overdue", "free", 30)
    check(sandbox, "free", 1)
