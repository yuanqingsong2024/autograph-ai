"""每分钟运行一次；非零退出码供调度器告警。输出只含聚合计数。"""
import json
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, or_

from backend.core.database import SessionLocal
from backend.models.delivery_models import BillingOrder
from backend.models.geo_trusted_models import GEOGenerationJob, GEOMonitoringSchedule, GEOReportJob, GEOSamplingRun
from backend.services.billing.stripe_service import expire_entitlements
from backend.services.billing.pilot import mismatches, unresolved
from backend.services.geo_report_service import cleanup_expired_reports
from backend.services.geo_monthly import reconcile_monthly
from backend.models.geo_trusted_models import GEOMonthlyIssue


def delivery_counts(db, now):
    cutoff = now - timedelta(minutes=15)
    result = {"schedule_late": db.query(GEOMonitoringSchedule).filter(
        GEOMonitoringSchedule.status == "active", GEOMonitoringSchedule.next_run_at < cutoff).count()}
    for key, model in (("sampling", GEOSamplingRun), ("report", GEOReportJob), ("generation", GEOGenerationJob)):
        stale = model.updated_at < cutoff if key == "report" else or_(
            model.lease_expires_at < now,
            and_(model.lease_expires_at.is_(None), model.updated_at < cutoff),
        )
        result[key + "_late"] = db.query(model).filter(or_(
            and_(model.status == "queued", model.created_at < cutoff),
            and_(model.status == "running", stale),
        )).count()
        result[key + "_failed"] = db.query(model).filter(
            model.status.in_(("failed", "partial_failed")), model.updated_at >= cutoff).count()
    result["monthly_failed"] = db.query(GEOMonthlyIssue).filter(
        GEOMonthlyIssue.status.in_(("report_failed", "sample_failed"))).count()
    return result


def check(db, now):
    result = delivery_counts(db, now)
    result["billing_review"] = unresolved(db).count()
    result["entitlement_mismatch"] = mismatches(db, int(now.timestamp())).count()
    result["billing_late"] = db.query(BillingOrder).filter(
        BillingOrder.open_org.isnot(None),
        or_(BillingOrder.status.in_(("overdue", "past_due", "failed")),
            and_(BillingOrder.status == "pending", BillingOrder.created < int(now.timestamp()) - 86400)),
    ).count()
    return result


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read-only", action="store_true", help="只检查交付告警，不运行清理、计费或月报")
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.read_only:
            counts = delivery_counts(db, datetime.now(timezone.utc))
            print(json.dumps(counts))
            return 1 if any(counts.values()) else 0
        expire_entitlements(db, int(time.time()))
        reconcile_monthly(db)
        cleanup_expired_reports(db)
        counts = check(db, datetime.now(timezone.utc))
        print(json.dumps(counts))
        return 1 if any(counts.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
