"""自助新开通的试点边界。存量订阅的取消、通知、对账不受开关限制。"""
import os
import time

from sqlalchemy import and_, or_

from backend.models.delivery_models import BillingEvent, BillingOrder
from backend.models.organization_models import Organization
from backend.services.billing.entitlements import eligible_plan

APPROVALS = {"B03", "D01", "D02", "C05", "RETENTION"}


def unresolved(db):
    return db.query(BillingEvent).filter(
        BillingEvent.outcome.like("review%"), BillingEvent.reviewed_at.is_(None),
    )


def mismatches(db, now):
    """只检查本系统的有效付费订单；不以免费用户或线下合同推测异常。"""
    return db.query(BillingOrder).outerjoin(Organization, Organization.id == BillingOrder.org_id).filter(
        BillingOrder.open_org.isnot(None),
        or_(
            Organization.id.is_(None),
            BillingOrder.open_org != BillingOrder.org_id,
            and_(BillingOrder.paid_until > now, or_(
                Organization.plan != BillingOrder.plan,
                Organization.stripe_subscription_id.is_(None),
                Organization.stripe_subscription_id != BillingOrder.subscription,
                Organization.stripe_customer_id.is_(None),
                Organization.stripe_customer_id != BillingOrder.customer,
            )),
            and_(BillingOrder.paid_until > 0, BillingOrder.paid_until <= now,
                 Organization.plan == BillingOrder.plan),
        ),
    )


def gate(db, org_id, key):
    mode = os.getenv("BILLING_PILOT_MODE", "off")
    if mode not in ("test", "live"):
        return "暂未开放自助订阅"
    if not key.startswith("sk_" + mode + "_"):
        return "支付环境待核对"
    ids = {v.strip() for v in os.getenv("BILLING_PILOT_ORGS", "").split(",") if v.strip()}
    if not 1 <= len(ids) <= 5 or not all(i.isascii() and i.isdecimal() and not i.startswith("0") for i in ids):
        return "试点名单待核对"
    if str(org_id) not in ids:
        return "当前组织暂未参与试点"
    if mode == "live":
        approvals = {v.strip() for v in os.getenv("BILLING_PILOT_APPROVALS", "").split(",")}
        if not APPROVALS.issubset(approvals):
            return "尚未完成试点验收"
    if unresolved(db).first() or mismatches(db, int(time.time())).first():
        return "账单或权益待对账，已暂停新开通"
    return None


def require_pilot(db, org_id, plan, key):
    if not eligible_plan(plan):
        raise ValueError("该方案不在自助试点范围，请联系销售")
    reason = gate(db, org_id, key)
    if reason:
        raise ValueError(reason)


def payment_intent(obj):
    direct = obj.get("payment_intent")
    if direct:
        return direct if isinstance(direct, str) else direct.get("id")
    payments = obj.get("payments") or {}
    lines = payments.get("data") or []
    if len(lines) == 1 and not payments.get("has_more"):
        value = (lines[0].get("payment") or {}).get("payment_intent")
        return value if isinstance(value, str) else None
    return None


def apply_refund(db, entry, obj):
    """只认累计退款快照；不根据退款自动变更存量合同。"""
    entry.payment_intent = payment_intent(obj)
    entry.invoice = obj.get("invoice")
    entry.amount = obj.get("amount_refunded")
    entry.currency = obj.get("currency")
    query = db.query(BillingEvent).filter_by(outcome="paid", live_mode=entry.live_mode)
    if entry.invoice:
        query = query.filter_by(receipt=entry.invoice)
    elif entry.payment_intent:
        query = query.filter_by(payment_intent=entry.payment_intent)
    else:
        return "review_refund_unmatched"
    matches = query.with_for_update().limit(2).all()
    if len(matches) != 1:
        return "review_refund_unmatched"
    paid = matches[0]
    order = db.get(BillingOrder, paid.order_id)
    if (not order or order.customer != obj.get("customer") or entry.currency != "cny"
            or paid.currency != entry.currency or obj.get("amount") != paid.amount
            or (paid.payment_intent and paid.payment_intent != entry.payment_intent)
            or type(entry.amount) is not int or not 0 < entry.amount <= paid.amount):
        return "review_refund_mismatch"
    entry.order_id, entry.invoice = order.id, paid.receipt
    if entry.amount <= (paid.refunded or 0):
        return "stale"
    paid.refunded = entry.amount
    return "review_refund"


def finance_summary(db, org_id):
    """仅正式人民币实收；同一订阅至少两张独立到账发票才算二次付款。"""
    rows = db.query(BillingEvent).join(BillingOrder, BillingOrder.id == BillingEvent.order_id).filter(
        BillingOrder.org_id == org_id, BillingEvent.live_mode.is_(True),
        BillingEvent.outcome == "paid", BillingEvent.currency == "cny",
        BillingEvent.amount > 0, BillingEvent.receipt.isnot(None),
    ).order_by(BillingEvent.created, BillingEvent.id).all()
    gross = sum(row.amount for row in rows)
    refunds = sum(row.refunded or 0 for row in rows)
    net = gross - refunds
    invoices = {}
    for row in rows:
        if row.amount > (row.refunded or 0):
            invoices.setdefault(row.order_id, []).append(row)
    missing = sum(not row.finance_ref for row in rows)
    complete = bool(rows) and not missing
    labor = sum((r.minutes * r.hourly_cny_minor + 30) // 60 for r in rows) if complete else None
    direct = sum(r.direct_cny_minor for r in rows) if complete else None
    margin = net - labor - direct if complete else None
    return {
        "org_id": org_id, "paid_invoices": len(rows),
        "second_payments": sum(len(v) >= 2 for v in invoices.values()),
        "gross_fen": gross, "refunded_fen": refunds, "net_fen": net,
        "unpriced_invoices": missing, "minutes": sum(r.minutes for r in rows) if complete else None,
        "labor_fen": labor, "direct_fen": direct, "margin_fen": margin,
        "margin_pct": round(100 * margin / net, 2) if net > 0 and complete else None,
        "pending_review": unresolved(db).count(),
    }


def post_cost(db, receipt, minutes, hourly_fen, direct_fen, reference):
    """财务核对后，一张正式发票记录一次完整交付工时与直接费用。"""
    fields = (minutes, hourly_fen, direct_fen)
    if any(type(n) is not int or not 0 <= n <= 10**9 for n in fields) or not 1 <= len(reference.strip()) <= 120:
        raise ValueError("费用和工时须为非负整数，并填写核算凭据")
    row = db.query(BillingEvent).filter_by(
        receipt=receipt, outcome="paid", currency="cny", live_mode=True,
    ).with_for_update().one_or_none()
    if not row or row.amount is None or row.amount <= 0:
        raise ValueError("未找到正式人民币到账记录")
    if row.finance_ref:
        if (row.minutes, row.hourly_cny_minor, row.direct_cny_minor, row.finance_ref) == (*fields, reference.strip()):
            return
        raise ValueError("该发票已核算，不得重复覆盖")
    row.minutes, row.hourly_cny_minor, row.direct_cny_minor = fields
    row.finance_ref = reference.strip()
    db.flush()


def close_review(db, event_id, note, receipt=None):
    if not 5 <= len(note.strip()) <= 255:
        raise ValueError("请填写核对人、工单号和处理结论（5–255 字）")
    event = unresolved(db).filter(BillingEvent.id == event_id).with_for_update().first()
    if not event:
        raise ValueError("未找到待复核事件")
    if event.outcome in ("review_refund_unmatched", "review_refund_mismatch"):
        if not receipt:
            raise ValueError("请核对退款原发票")
        paid = db.query(BillingEvent).filter_by(
            receipt=receipt, outcome="paid", live_mode=event.live_mode, currency="cny",
        ).with_for_update().one_or_none()
        if (not paid or not event.amount or event.currency != "cny" or not 0 < event.amount <= paid.amount
                or (event.invoice and event.invoice != receipt)
                or (paid.payment_intent and event.payment_intent and paid.payment_intent != event.payment_intent)):
            raise ValueError("退款归属或金额不一致")
        paid.refunded = max(paid.refunded or 0, event.amount)
        event.order_id, event.invoice = paid.order_id, receipt
    event.reviewed_at, event.review_note = int(time.time()), note.strip()
    db.flush()
