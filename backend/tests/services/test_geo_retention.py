"""第三阶段：真实 ORM、采样和报告消费者；外部模型仅使用本地响应。"""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.geo_trusted_models import (
    GEOMonthlyIssue, GEOPublicationExecution, GEOReportJob, GEOSamplingResult, GEOSamplingRun,
)
from backend.routers.geo_promotion import router
from backend.schemas.geo_trusted import MonitoringRunCreate, MonitoringScheduleCreate
from backend.services.geo_monitoring_service import GEOMonitoringService, next_month
from backend.services.geo_monthly import reconcile_monthly, retry_monthly
from backend.services.geo_report_service import GEOReportService
from backend.services.geo_sampling_service import GEOSamplingService
from backend.services.sampling.adapters.model_api import ModelAPIAdapter
from backend.tests.services.test_geo_workers import _due_schedule, db
from backend.workers.geo_report_worker import _process_report
from backend.workers.geo_sampling_worker import _process_run, registry


@pytest.fixture
def monthly(db):
    ctx, old, baseline, now = _due_schedule(db)
    version = old.asset_version_id
    db.delete(old)
    db.add(GEOSamplingResult(
        user_id=baseline.user_id, run_id=baseline.id, question_id=ctx["question_id"], source_type="model_api",
        provider="p", model="m", status="succeeded", answer_text="未提及", brand_mentioned=False,
        parser_version="model-api-v2-local", sampled_at=baseline.window_start,
        raw_metadata={"model": "m", "evidence_complete": True},
    ))
    db.commit()
    service = GEOMonitoringService(db)
    schedule = service.create_schedule(baseline.user_id, MonitoringScheduleCreate(
        asset_version_id=version, baseline_run_id=baseline.id, interval_rule="monthly",
        source_types=["model_api"], modified_on=now.date(),
    ), now=now)
    schedule.next_run_at = now
    db.commit()

    def trigger():
        return service.trigger_retest(baseline.user_id, schedule.id, MonitoringRunCreate(),
                                      claimed_until=schedule.next_run_at, next_due=now + timedelta(days=30))
    run = trigger()
    assert trigger().id == run.id
    return db.query(GEOMonthlyIssue).one()


def sample(db, issue, monkeypatch, model="m"):
    class Model:
        async def generate_text(self, **kwargs):
            assert kwargs["model"] == "m"
            return {"model": model, "text": "W品牌", "cost_usd": "0.0123"}
    monkeypatch.setitem(registry._adapters, "model_api", ModelAPIAdapter(ai_manager=Model()))
    _process_run(db, GEOSamplingService(db), db.get(GEOSamplingRun, issue.run_id), "monthly-test")
    reconcile_monthly(db)
    db.expire_all()


def render(db, issue):
    job = db.get(GEOReportJob, issue.report_id)
    _process_report(db, GEOReportService(db), job)
    db.expire_all()
    assert job.status == "succeeded", job.error_summary
    return job


def client_for(db, uid):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: {"id": uid}
    return TestClient(app)


def test_calendar_anchor():
    jan = datetime(2028, 1, 31, 8, tzinfo=timezone.utc)
    feb = next_month(jan, 31)
    assert feb.day == 29 and next_month(feb, 31).day == 31
    assert next_month(jan.replace(month=12), 31).year == 2029


def test_monthly_delivery_is_locked_and_recoverable(db, monthly, monkeypatch):
    issue = monthly
    args = (db, issue.user_id, issue.campaign_id, issue.id)
    db.query(GEOPublicationExecution).one().publish_url = "https://changed.example"
    db.commit()
    sample(db, issue, monkeypatch, "wrong-model")
    assert issue.status == "sample_failed" and issue.report_id is None
    old = issue.run_id
    retry_monthly(*args)
    retry_monthly(*args)
    assert issue.attempts == 2 and issue.run_id != old
    sample(db, issue, monkeypatch)
    assert issue.status == "rendering"
    job = db.get(GEOReportJob, issue.report_id)
    job.status = "failed"
    db.commit()
    reconcile_monthly(db)
    assert issue.status == "report_failed"
    retry_monthly(*args)
    job = render(db, issue)
    content = job.content.decode()
    assert "https://pub/1" in content and "changed.example" not in content and "修改日期" in content
    assert issue.status == "delivered"
    delivered = issue.delivered_at
    retry_monthly(*args)
    reconcile_monthly(db)
    assert issue.attempts == 3 and db.query(GEOReportJob).count() == db.query(GEOMonthlyIssue).count() == 1
    client = client_for(db, issue.user_id)
    path = f"/api/v1/geo-promotion/campaigns/{issue.campaign_id}/monthly"
    assert client.get(path).json()["data"][0]["status"] == "delivered"
    assert client_for(db, issue.user_id + 1).get(path).status_code == 404
    job.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    db.commit()
    renew = f"{path}/{issue.id}/renew"
    assert client.post(renew).status_code == 200
    assert client.post(renew).status_code == 409
    render(db, issue)
    assert issue.delivered_at == delivered
    GEOReportService(db).revoke(issue.user_id, job.id)
    assert client.post(renew).status_code == 409


def test_project_metrics_and_adoption(db, monthly, monkeypatch):
    from backend.models.geo_trusted_models import GEOCampaign
    issue = monthly
    client = client_for(db, issue.user_id)
    root = f"/api/v1/geo-promotion/campaigns/{issue.campaign_id}"
    assert client.patch(root + "/client", json={"client_name": " "}).status_code == 422
    assert client.patch(root + "/client", json={"client_name": " 客户乙 "}).status_code == 200
    assert db.get(GEOCampaign, issue.campaign_id).settings["client_name"] == "客户乙"
    assert client.get(root + "/publications").json()["data"][0]["publish_url"] == "https://pub/1"
    assert client_for(db, issue.user_id + 1).get(root + "/outcomes").status_code == 404
    sample(db, issue, monkeypatch)
    job = render(db, issue)
    assert "客户乙" not in job.content.decode()
    adopt = root + f"/reports/{job.id}/adopt"
    assert client.post(adopt).status_code == 409
    url = f"/api/v1/geo-promotion/reports/{job.id}/download"
    for _ in range(2):
        assert client.get(url, params={"token": job.download_token}).content == job.content
        assert client.post(adopt).status_code == 200
    data = client.get(root + "/outcomes").json()["data"]
    assert data["downloads"] == data["adoptions"] == data["reports"] == 1
    assert data["coverage"] == 1 and data["expected"] == 2
    assert data["first_delivery_seconds"] is not None
    assert data["next_month_cny_minor"] is None and data["cost_usd"] is None
    assert float(data["known_cost_usd"]) == 0.0123
    assert client.get(root + "/reports").json()["data"][0]["adopted"] is True


def test_only_attributed_live_receipts_count(db, monthly, monkeypatch):
    from backend.models.delivery_models import BillingEvent, BillingOrder
    from backend.models.organization_models import Organization, OrganizationMember
    from backend.models.geo_trusted_models import GEOCampaign
    from backend.services.geo_retention import outcomes, record_event
    issue = monthly
    sample(db, issue, monkeypatch)
    job = render(db, issue)
    campaign = db.get(GEOCampaign, issue.campaign_id)
    client = client_for(db, issue.user_id)
    path = f"/api/v1/geo-promotion/campaigns/{campaign.id}/reports/{job.id}/payment"
    org = Organization(name="test")
    db.add(org)
    db.flush()
    member = OrganizationMember(organization_id=org.id, user_id=issue.user_id, role="member")
    date = datetime(2024, 12, 31, tzinfo=timezone.utc)
    event = BillingEvent(id="test", kind="invoice.paid", order_id="test", receipt="test",
                         outcome="paid", amount=100, currency="cny", created=int(date.timestamp()))
    db.add_all([member, event, BillingOrder(id="test", org_id=org.id, customer="test", plan="test",
                                           price="test", amount=100, status="active", created=1)])
    db.commit()
    body = {"receipt": "test"}
    assert client.post(path, json=body).status_code == 404
    member.role = "admin"
    db.commit()
    assert client.post(path, json=body).status_code == 404
    event.live_mode = True
    db.commit()
    for _ in range(2):
        assert client.post(path, json=body).status_code == 200
    assert outcomes(db, campaign, date + timedelta(days=1))["next_month_cny_minor"] is None
    assert outcomes(db, campaign, date + timedelta(days=50))["next_month_cny_minor"] == 0
    from types import SimpleNamespace
    other = SimpleNamespace(id=job.id + 1, campaign_id=campaign.id, user_id=job.user_id)
    with pytest.raises(ValueError):
        record_event(db, other, "payment", receipt="test", amount=100)
    record_event(db, other, "payment", receipt="second", at=date + timedelta(days=1), amount=150)
    now = date + timedelta(days=2)
    assert outcomes(db, campaign, now)["next_month_cny_minor"] is None
    renewal = BillingEvent(id="renewal", kind="invoice.paid", order_id="test", receipt="second",
                           live_mode=True, outcome="paid", amount=150, currency="cny",
                           created=int((date + timedelta(days=1)).timestamp()))
    db.add(renewal)
    db.commit()
    assert outcomes(db, campaign, now)["next_month_cny_minor"] == 150
    renewal.refunded = 40
    db.commit()
    assert outcomes(db, campaign, now)["next_month_cny_minor"] == 110
    renewal.refunded = 150
    event.refunded = 100
    db.commit()
    assert outcomes(db, campaign, now)["next_month_cny_minor"] == 0
    assert outcomes(db, campaign, now)["paid_reports"] == 0
    assert client.post(path, json=body).status_code == 404


def test_manual_backfill_and_project_snapshots(db, monthly):
    client = client_for(db, monthly.user_id)
    root = "/api/v1/geo-promotion"
    project = f"{root}/campaigns/{monthly.campaign_id}"
    assert client.get(project + "/snapshots").json()["data"][0]["campaign_id"] == monthly.campaign_id
    assert client_for(db, monthly.user_id + 1).get(project + "/snapshots").status_code == 404
    pub = db.query(GEOPublicationExecution).one()
    pub.channel = "manual"
    pub.publish_url = None
    db.commit()
    path = f"{root}/publication-executions/{pub.id}/confirm"
    body = {"url": "https://example.com/page", "modified_on": "2024-01-02"}
    assert client.post(path, json={"url": "not a URL"}).status_code == 422
    assert client.post(path, json=body).json()["data"]["publish_url"] == body["url"]
    assert pub.receipt_metadata["modified_on"] == body["modified_on"]
    assert client.post(path, json=body).status_code == 200
    assert client.post(path, json={"url": "https://example.com/other"}).status_code == 409
    path = f"{root}/monitoring/schedules/{monthly.schedule_id}"
    assert client.patch(path, json={"status": "active", "interval_rule": "daily"}).status_code == 409
    assert client.patch(path, json={"status": "paused"}).status_code == 200


def test_four_weeks_require_complete_evidence():
    from datetime import date
    from backend.scripts.review_geo_entries import decide
    row = dict(route="/workspace", start="2026-11-30", week1="0", week2="0", week3="1", week4="0",
               orgs_28d="1", deliveries="0", contract="no", maintenance_hours="1.5")
    end = date(2026, 12, 27)
    assert decide(row, False, end).startswith("可折叠")
    assert decide(row, True, end).startswith("保留")
    assert decide(dict(row, contract="yes"), False, end).startswith("保留")
    assert decide(dict(row, deliveries="1"), False, end).startswith("保留")
    assert decide(dict(row, week4=""), False, end) == "待核对"
    assert decide(dict(row, contract=""), False, end) == "待核对"
    assert decide(dict(row, orgs_28d="0"), False, end) == "数据异常"
    assert decide(row, False, date(2026, 12, 26)) == "数据异常"
