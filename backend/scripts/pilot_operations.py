"""内部财务命令。默认只读，写入需独立命令和核对凭据；不调用支付接口。"""
import argparse
import json
import os
import time

from backend.core.database import SessionLocal
from backend.models.delivery_models import BillingOrder, BillingEvent
from backend.models.organization_models import Organization
from backend.services.billing.pricing_service import get_pricing_service
from backend.models.geo_trusted_models import GEOCampaign, GEOCostAttempt
from backend.services.billing.pilot import close_review, finance_summary, mismatches, post_cost, unresolved
from backend.services.geo_budget import breakdown, period


def report(db, month):
    active = db.query(GEOCostAttempt.campaign_id).filter_by(period=month)
    projects = db.query(GEOCampaign).filter(GEOCampaign.id.in_(active))
    costs = [breakdown(db, project, month) for project in projects]
    return {
        "period": month,
        "usage": sorted(costs, key=lambda r: r["total"]["requests"], reverse=True),
        "review": [{"event": e.id, "order": e.order_id, "reason": e.outcome} for e in unresolved(db)],
        "entitlement_mismatch": [r.org_id for r in mismatches(db, int(time.time()))],
    }


def sandbox_check(db, order_id, expected_status, expected_plan, paid_count, refunded_fen):
    """对照测试渠道已知结果，仅返回脱敏的本地快照。不得改变订单或开通状态。"""
    if (os.getenv("BILLING_PILOT_MODE") != "test"
            or not os.getenv("STRIPE_SECRET_KEY", "").startswith("sk_test_")
            or not os.getenv("STRIPE_WEBHOOK_SECRET") or not os.getenv("STRIPE_PRICE_PRO")):
        raise ValueError("仅允许已配置通知和价格的隔离测试环境")
    if db.query(BillingEvent.id).filter(BillingEvent.live_mode.is_not(False)).first():
        raise ValueError("存在正式或来源未知事件，请使用独立沙箱库")
    order = db.get(BillingOrder, order_id)
    if not order or order.plan != "pro" or not order.checkout:
        raise ValueError("未找到专业版托管结账订单")
    org = db.get(Organization, order.org_id)
    if not org:
        raise ValueError("未找到测试组织")
    pricing = get_pricing_service()
    expected_price = pricing.get_plan_price("pro") * 100
    events = db.query(BillingEvent).filter_by(order_id=order_id).all()
    paid = [event for event in events if event.outcome == "paid"]
    checks = {
        "order": order.status == expected_status,
        "plan": org.plan == expected_plan,
        "price": order.amount == expected_price and order.price == os.environ["STRIPE_PRICE_PRO"],
        "customer": bool(order.customer) and order.customer == org.stripe_customer_id,
        "receipts": len(paid) == paid_count and all(
            row.receipt and row.currency == "cny" and row.amount == expected_price
            and 0 <= (row.refunded or 0) <= expected_price for row in paid
        ),
        "refunds": sum(row.refunded or 0 for row in paid) == refunded_fen,
        "no_pending_review": unresolved(db).first() is None,
        "entitlements": mismatches(db, int(time.time())).first() is None,
    }
    return {
        "matches": all(checks.values()), "checks": checks, "status": order.status, "plan": org.plan,
        "catalog_limits": pricing.get_plan_limits(org.plan), "paid_count": len(paid),
        "refunded_fen": sum(row.refunded or 0 for row in paid),
        "events": sorted((row.kind, row.outcome) for row in events),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("review").add_argument("--month", default=period())
    commands.add_parser("finance").add_argument("org", type=int)
    sandbox = commands.add_parser("sandbox", help="只读核对一张托管测试订单")
    sandbox.add_argument("order")
    sandbox.add_argument("--status", required=True, choices=[
        "pending", "active", "failed", "past_due", "overdue", "expired",
    ])
    sandbox.add_argument("--plan", required=True, choices=["free", "pro"])
    sandbox.add_argument("--paid-count", type=int, required=True)
    sandbox.add_argument("--refunded-fen", type=int, default=0)
    book = commands.add_parser("cost")
    book.add_argument("invoice")
    for name in ("minutes", "hourly-fen", "direct-fen"):
        book.add_argument("--" + name, type=int, required=True)
    book.add_argument("--reference", required=True)
    close = commands.add_parser("resolve")
    close.add_argument("event")
    close.add_argument("--note", required=True)
    close.add_argument("--invoice")
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.action == "review":
            data = report(db, args.month)
        elif args.action == "finance":
            data = finance_summary(db, args.org)
        elif args.action == "sandbox":
            try:
                data = sandbox_check(db, args.order, args.status, args.plan, args.paid_count, args.refunded_fen)
            except ValueError as exc:
                parser.error(str(exc))
        elif args.action == "cost":
            post_cost(db, args.invoice, args.minutes, args.hourly_fen, args.direct_fen, args.reference)
            db.commit()
            data = {"cost_recorded": True}
        else:
            close_review(db, args.event, args.note, args.invoice)
            db.commit()
            data = {"review_recorded": True}
        print(json.dumps(data, ensure_ascii=False, indent=2))
        if args.action == "sandbox" and not data["matches"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
