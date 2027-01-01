"""独立内存账本，支付 SDK 由 sandbox 夹具替换，不访问支付网络。"""
import asyncio
import time
import pytest

from backend.models.organization_models import Organization
from backend.services.billing.pilot import close_review, finance_summary, gate, post_cost
from backend.tests.unit.test_p1a_stripe_webhook import sandbox, invoice, event


def test_gate_fails_closed_and_existing_management_remains(sandbox, monkeypatch):
    s = sandbox
    assert s.status(10)["pilot_plans"] == ["pro"]
    with pytest.raises(ValueError, match="范围"):
        asyncio.run(s.create_subscription(10, "agency"))
    for bad in ("", "11", "1,2,3,4,5,10", "bad,10"):
        monkeypatch.setenv("BILLING_PILOT_ORGS", bad)
        with pytest.raises(ValueError):
            asyncio.run(s.create_subscription(10, "pro"))
    monkeypatch.setenv("BILLING_PILOT_ORGS", "10")
    monkeypatch.delenv("BILLING_PILOT_MODE")
    with pytest.raises(ValueError, match="暂未开放"):
        asyncio.run(s.create_subscription(10, "pro"))
    assert len(s.calls) == 1
    assert s.record(invoice(s, "paid", int(time.time()) + 3600))["outcome"] == "paid"
    assert s.status(10)["plan"] == "pro"
    assert asyncio.run(s.cancel_subscription(10))["status"] == "cancel_pending"


def test_live_requires_signoff_and_matching_environment(sandbox, monkeypatch):
    monkeypatch.setenv("BILLING_PILOT_MODE", "live")
    monkeypatch.delenv("BILLING_PILOT_APPROVALS", raising=False)
    with sandbox._get_db() as db:
        assert gate(db, 10, sandbox.key)
        assert gate(db, 10, "sk_live_fixture")
        monkeypatch.setenv("BILLING_PILOT_APPROVALS", "B03,D01,D02,C05,RETENTION")
        assert gate(db, 10, "sk_live_fixture") is None


def test_rights_drift_and_unreviewed_events_pause_new_orders(sandbox):
    s = sandbox
    s.record(invoice(s, "paid", int(time.time()) + 3600))
    with s._get_db() as db:
        db.get(Organization, 10).plan = "free"
        db.commit()
    assert not s.status(10)["pilot_plans"]
    with s._get_db() as db:
        db.get(Organization, 10).plan = "pro"
        db.commit()
    assert s.record(invoice(s, "wrong", int(time.time()) + 7200, amount_paid=1))["outcome"] == "review_amount"
    assert not s.status(10)["pilot_plans"]
    with s._get_db() as db:
        close_review(db, "evt_wrong", "QA-001 模拟差额已核对")
        db.commit()
    assert s.status(10)["pilot_plans"] == ["pro"]


def test_refund_snapshots_and_real_only_margins(sandbox):
    s = sandbox
    now = int(time.time())
    for index in range(3):
        payload = invoice(s, str(index), now + (index + 1) * 3600, payment_intent="pi_" + str(index))
        payload["livemode"] = index > 0
        amount = payload["data"]["object"]["amount_paid"]
        assert s.record(payload)["outcome"] == "paid"
    with s._get_db() as db:
        result = finance_summary(db, 10)
        assert result["gross_fen"] == amount * 2 and result["margin_fen"] is None
        assert result["second_payments"] == 1
        with pytest.raises(ValueError):
            post_cost(db, "in_0", 5, 20, 10, "no")
        for index in (1, 1, 2):
            post_cost(db, "in_" + str(index), 30, 1000, 100, "qa-" + str(index))
        db.commit()
    for key, refund, status in (("r", 200, "review_refund"), ("r2", 100, "stale"), ("r3", 200, "stale")):
        payload = event(s, "charge.refunded", key, payment_intent="pi_2", amount=amount,
                        amount_refunded=refund, currency="cny")
        assert s.record(dict(payload, livemode=True))["outcome"] == status
    assert not s.status(10)["pilot_plans"]
    with s._get_db() as db:
        result = finance_summary(db, 10)
        assert result["refunded_fen"] == 200 and result["minutes"] == 60
        assert result["margin_fen"] == amount * 2 - 1400
        assert result["pending_review"] == 1
        close_review(db, "evt_r", "QA-002 退款已核对")
        db.commit()
    assert s.status(10)["pilot_plans"] == ["pro"]


def test_early_full_refund_needs_invoice_and_reduces_second_payments(sandbox):
    s = sandbox
    end = int(time.time()) + 3600
    amount = invoice(s, "one", end)["data"]["object"]["amount_paid"]
    refund = event(s, "charge.refunded", "early", payment_intent="pi_later", amount=amount,
                   amount_refunded=amount, currency="cny")
    assert s.record(dict(refund, livemode=True))["outcome"] == "review_refund_unmatched"
    for index in ("first", "later"):
        s.record(dict(invoice(s, index, end, payment_intent="pi_" + index), livemode=True))
    with s._get_db() as db:
        with pytest.raises(ValueError):
            close_review(db, "evt_early", "finance-001 对账", "in_first")
        close_review(db, "evt_early", "finance-001 对账", "in_later")
        db.commit()
        summary = finance_summary(db, 10)
        assert summary["second_payments"] == 0 and summary["net_fen"] == amount
        assert summary["margin_fen"] is None


@pytest.mark.parametrize("mode", [None, True, "false", 0])
def test_unknown_or_different_environment_never_books(sandbox, monkeypatch, mode):
    import stripe

    data = invoice(sandbox, "unconfirmed", int(time.time()) + 3600)
    if mode is not None:
        data["livemode"] = mode
    monkeypatch.setattr(stripe.Webhook, "construct_event", lambda *args: data)
    with pytest.raises(ValueError, match="账单环境"):
        asyncio.run(sandbox.handle_webhook(b"", "fixture"))
    assert sandbox.status(10)["plan"] == "free"


def test_read_only_sandbox_check(sandbox, monkeypatch):
    from backend.scripts.pilot_operations import sandbox_check
    from backend.services.billing.stripe_service import expire_entitlements

    s = sandbox
    monkeypatch.setenv("STRIPE_SECRET_KEY", s.key)
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", s.webhook_secret)
    monkeypatch.setenv("STRIPE_PRICE_PRO", "price_test")
    end = int(time.time()) + 3600

    def check(status, plan, count):
        with s._get_db() as db:
            return sandbox_check(db, s.meta["order_id"], status, plan, count, 0)

    assert check("pending", "free", 0)["matches"]
    assert not check("active", "pro", 1)["matches"]
    s.record(invoice(s, "decline", end, False))
    assert check("failed", "free", 0)["matches"]
    success = invoice(s, "success", end)
    s.record(success)
    s.record(success)
    s.record(invoice(s, "early", end, False))
    active = check("active", "pro", 1)
    assert active["matches"] and active["catalog_limits"]["max_seats"] == 0
    assert "cus_test" not in str(active)
    s.record(invoice(s, "later", end+3600, False))
    assert check("past_due", "pro", 1)["matches"]
    monkeypatch.setattr(time, "time", lambda: end)
    with s._get_db() as db:
        expire_entitlements(db, end)
    assert check("overdue", "free", 1)["matches"]
    s.record(dict(invoice(s, "other", end+3600), livemode=True))
    with pytest.raises(ValueError, match="正式或来源未知"):
        check("active", "pro", 2)
    monkeypatch.setenv("BILLING_PILOT_MODE", "live")
    with pytest.raises(ValueError, match="隔离测试"):
        check("active", "pro", 2)
