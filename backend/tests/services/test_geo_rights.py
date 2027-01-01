"""Delivery acceptance: real ORM, HTTP and workers, no payment or model network."""
import base64
from io import BytesIO
import time

import pytest
from PIL import Image

from backend.core.month_window import utc_month_key
from backend.models.db_models import QuotaUsage
from backend.models.geo_trusted_models import (
    GEOClientKey, GEODraftBatch, GEOGenerationJob, GEOKnowledgeSnapshot, GEOQuestion,
)
from backend.models.organization_models import Organization, OrganizationMember
from backend.services.geo_generation_job_service import GEOGenerationJobService
from backend.services.geo_report_service import GEOReportService
from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter
from backend.tests.services.test_geo_retention import db, monthly, client_for, sample, render
from backend.workers import geo_generation_worker as worker

OPEN = "/api/v1/geo-promotion/open/v1"


@pytest.fixture
def site(db, monthly):
    org = Organization(name="demo", plan="agency")
    db.add(org)
    db.flush()
    db.add(OrganizationMember(user_id=monthly.user_id, organization_id=org.id, role="owner"))
    db.commit()
    root = f"/api/v1/geo-promotion/campaigns/{monthly.campaign_id}/delivery"
    return client_for(db, monthly.user_id), root, org


def issue(site, write=False):
    client, root, _ = site
    res = client.post(root + "/keys", json={"name": "CRM", "can_generate": write})
    assert res.status_code == 201 and res.headers["cache-control"] == "no-store"
    data = res.json()["data"]
    assert data["key"] not in client.get(root).text
    return {"X-Project-Key": data["key"]}


def batch(db):
    return dict(request_id="delivery-example", knowledge_snapshot_id=db.query(GEOKnowledgeSnapshot).one().id,
                question_ids=[db.query(GEOQuestion).one().id], types=["article", "faq"])


@pytest.mark.parametrize("plan,role,white,api,generate", [
    ("agency", "owner", True, True, True), ("enterprise", "admin", True, False, True),
    ("agency", "viewer", False, False, False), ("agency", "member", False, False, True),
    ("free", "owner", False, False, False), ("pro", "owner", False, False, False),
])
def test_rights(site, db, monthly, plan, role, white, api, generate):
    client, root, org = site
    org.plan = plan
    db.query(OrganizationMember).one().role = role
    db.commit()
    assert (client.put(root + "/branding", json={"publisher": "甲"}).status_code == 200) == white
    assert (client.post(root + "/keys", json={"name": "demo"}).status_code == 201) == api
    assert (client.post(root + "/batches", json=batch(db)).status_code == 202) == generate
    assert client_for(db, monthly.user_id + 1).get(root).status_code == 404


def test_branding_snapshot_and_private_report_download(site, db, monthly, monkeypatch):
    client, root, org = site
    key = issue(site)
    image = BytesIO()
    Image.new("RGB", (20, 20)).save(image, "PNG")
    logo = base64.b64encode(image.getvalue()).decode()
    endpoint = root + "/branding"
    for attrs in ({"logo": "notpng"}, {"color": "blue"}, {"publisher": "  "}):
        assert client.put(endpoint, json={"publisher": "甲", **attrs}).status_code == 422
    assert client.put(endpoint, json={"publisher": "甲<社>", "color": "#225566",
                                     "logo": logo, "footer": "仅供甲"}).status_code == 200
    sample(db, monthly, monkeypatch)
    assert client.put(endpoint, json={"publisher": "乙公司"}).status_code == 200
    job = render(db, monthly)
    assert "乙公司" not in job.content.decode()
    assert "甲&lt;社&gt;" in job.content.decode() and "仅供甲" in job.content.decode()
    assert b"data:image/png;base64" in job.content and b"#225566" in job.content
    assert "校样" not in job.content.decode()
    rows = client.get(OPEN + "/reports", headers=key)
    assert rows.json()["data"][0]["id"] == job.id and job.download_token not in rows.text
    path = OPEN + f"/reports/{job.id}"
    assert client.get(path, headers=key).content == job.content
    from backend.models.geo_trusted_models import GEOProjectEvent
    assert db.query(GEOProjectEvent).filter_by(kind="download", report_id=job.id).count() == 1
    from backend.schemas.geo_trusted import ReportCreate
    service = GEOReportService(db)
    req = ReportCreate(run_ids=job.run_ids, format="html")
    second = service.create_report(job.user_id, job.campaign_id, req)
    assert second.id != job.id and second.report_branding["publisher"] == "乙公司"
    service.revoke(job.user_id, job.id)
    assert client.get(path, headers=key).status_code == 404
    assert client.delete(endpoint).status_code == 200
    assert not client.get(root).json()["data"]["branding"]


def test_key_lifetime_scope_quota_and_revocation(site, db):
    client, root, org = site
    key = issue(site)
    row = db.query(GEOClientKey).one()
    assert row.digest != key["X-Project-Key"]
    path = OPEN + "/project"
    assert client.get(path).status_code == 401
    assert client.post(OPEN + "/batches", headers=key, json=batch(db)).status_code == 403
    assert client.get(OPEN + "/inputs", headers=key).json()["data"]["questions"]
    row.expires = 1
    db.commit()
    assert client.get(path, headers=key).status_code == 401
    row.expires = int(time.time()) + 300
    org.plan = "pro"
    db.commit()
    assert client.get(path, headers=key).status_code == 403
    org.plan = "agency"
    db.commit()
    from unittest.mock import patch
    with patch("backend.routers.geo_delivery.time") as clock:
        clock.time.return_value = 1000
        for i in range(60):
            assert client.get(path, headers=key).status_code == 200
        assert client.get(path, headers=key).status_code == 429
        clock.time.return_value = 1060
        assert client.get(path, headers=key).status_code == 200
    assert client.delete(root + f"/keys/{row.id}").status_code == 200
    assert client.get(path, headers=key).status_code == 401


def test_atomicity_and_budget(site, db):
    client, root, org = site
    url = root + "/batches"
    body = batch(db)
    for attrs in ({"question_ids": [99999]}, {"types": ["faq", "faq"]},
                  {"question_ids": list(range(11))}, {"knowledge_snapshot_id": 99999}):
        assert client.post(url, json={**body, **attrs}).status_code == 422
    assert not db.query(GEODraftBatch).count() and not db.query(QuotaUsage).count()
    db.add(QuotaUsage(subject_type="org", subject_id=org.id, month=utc_month_key(),
                      feature="ai_generation", usage_count=4999))
    db.commit()
    assert client.post(url, json=body).status_code == 429
    assert not db.query(GEOGenerationJob).count()
    assert db.query(QuotaUsage).one().usage_count == 4999


def test_batch_end_to_end(site, db, monkeypatch):
    client, root, _ = site
    headers = issue(site, True)
    body = batch(db)
    res = client.post(OPEN + "/batches", headers=headers, json=body)
    assert res.status_code == 202, res.text
    data = res.json()["data"]
    assert len(data["items"]) == 2
    assert client.post(root + "/batches", json=body).json()["data"] == data
    assert client.post(root + "/batches", json={**body, "style": "brief"}).status_code == 409
    assert db.query(QuotaUsage).one().usage_count == 2
    assert client.get(OPEN + "/batches", headers=headers).json()["data"][0]["count"] == 2
    detail = OPEN + "/batches/" + str(data["id"])
    jobs = db.query(GEOGenerationJob).order_by(GEOGenerationJob.id).all()
    prompts = []

    class Local:
        async def generate_text(self, prompt, **kwargs):
            prompts.append(prompt)
            return {} if len(prompts) == 2 else {"text": "真实草稿路径", "cost_usd": 0.013}

    monkeypatch.setattr(worker, "make_generation_adapter", lambda: ModelManagerGenerationAdapter(Local()))
    service = GEOGenerationJobService(db)
    for job in jobs:
        worker._process_job(db, service, job, "test")
    assert db.query(GEOQuestion).one().question_text in prompts[0]
    assert "W品牌提供内容创作服务。" in prompts[0] and "百分百保证收录" not in prompts[0]
    assert all("content" not in member for member in db.query(GEOKnowledgeSnapshot).one().member_manifest["members"])
    items = client.get(detail, headers=headers).json()["data"]["items"]
    assert items[0]["draft"] == "真实草稿路径" and float(items[0]["cost_usd"]) == 0.013
    assert items[1]["retryable"] and "draft" not in items[1]
    url = detail + f"/jobs/{jobs[1].id}/retry?attempt=1"
    assert client.post(url, headers=headers).status_code == 202
    assert client.post(url, headers=headers).status_code == 409
    worker._process_job(db, service, jobs[1], "test")
    assert [job.status for job in jobs] == ["succeeded", "succeeded"]
    assert db.query(QuotaUsage).one().usage_count == 3


def test_keys_cannot_cross_projects(site, db, monthly, monkeypatch):
    from backend.models.geo_trusted_models import GEOBrandProfile, GEOCampaign
    client, root, org = site
    sample(db, monthly, monkeypatch)
    report = render(db, monthly)
    item = client.post(root + "/batches", json=batch(db)).json()["data"]
    brand = GEOBrandProfile(user_id=monthly.user_id, canonical_name="另一个项目", locale="zh-CN")
    db.add(brand)
    db.flush()
    another = GEOCampaign(name="另一个客户", brand_profile_id=brand.id, locale="zh-CN", user_id=monthly.user_id)
    db.add(another)
    db.commit()
    other = f"/api/v1/geo-promotion/campaigns/{another.id}/delivery"
    headers = issue((client, other, org), True)
    assert client.get(OPEN + "/reports", headers=headers).json()["data"] == []
    assert client.get(OPEN + f"/reports/{report.id}", headers=headers).status_code == 404
    assert client.get(OPEN + f"/batches/{item['id']}", headers=headers).status_code == 404
    assert client.post(OPEN + "/batches", headers=headers, json=batch(db)).status_code == 422
    for _ in range(4):
        issue((client, other, org))
    assert client.post(other + "/keys", json={"name": "extra"}).status_code == 422


def test_lost_worker_lease_is_not_replayed(site, db):
    from datetime import datetime, timedelta, timezone
    from backend.services.geo_generation_job_service import GenerationJobValidationError
    client, root, _ = site
    item = client.post(root + "/batches", json={**batch(db), "types": ["faq"]}).json()["data"]
    service = GEOGenerationJobService(db)
    job = worker._next_queued_job(db)
    service.claim_job(job.user_id, job.id, "old")
    job.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    assert worker._next_queued_job(db) is None
    assert job.status == "failed" and job.error_code == "LEASE_EXPIRED"
    retry = root + f"/batches/{item['id']}/jobs/{job.id}/retry?attempt=1"
    assert client.post(retry).status_code == 202
    service.claim_job(job.user_id, job.id, "new")
    with pytest.raises(GenerationJobValidationError):
        service.complete_success(job.user_id, job.id, {"title": "late", "content": "late"}, lease_owner="old")
    db.rollback()
    assert job.status == "running" and job.lease_owner == "new"


def test_expired_snapshot_before_admission_and_after_queue(site, db):
    from backend.models.geo_trusted_models import GEOKnowledgeRevision
    from backend.services.geo_knowledge_service import GEOKnowledgeService

    client, root, _ = site
    body = batch(db)
    created = client.post(root + "/batches", json=body).json()["data"]
    rev = db.query(GEOKnowledgeRevision).first()
    GEOKnowledgeService(db).expire_revision(rev.id, rev.user_id, "资料已过有效期")

    class NeverCall:
        def generate(self, *args):
            pytest.fail("过期快照不应调用模型")

    job = db.get(GEOGenerationJob, created["items"][0]["id"])
    worker._process_job(db, GEOGenerationJobService(db), job, "expired", adapter=NeverCall())
    assert job.status == "failed" and job.asset_version_id is None
    assert client.post(root + "/batches", json={**body, "request_id": "another-id"}).status_code == 422
    retry = f"{root}/batches/{created['id']}/jobs/{job.id}/retry?attempt=1"
    assert client.post(retry).status_code == 422
    assert db.query(QuotaUsage).one().usage_count == 2
    assert db.query(GEODraftBatch).count() == 1


def test_worker_ignores_generated_sources_and_checks_script(site, db):
    import json
    from backend.models.geo_trusted_models import GEOAssetVersion

    client, root, _ = site
    body = {**batch(db), "types": ["video_script"]}
    assert client.post(root + "/batches", json=body).status_code == 202
    job = db.query(GEOGenerationJob).one()

    class Model:
        async def generate_text(self, **kwargs):
            return {"text": json.dumps({
                "title": "验收脚本", "content": "W品牌提供内容创作服务。", "entities": ["W品牌"],
                "script": "百分百保证收录", "storyboard": [{"visual": "图", "voiceover": "介绍"}],
                "material_suggestions": ["品牌图"], "facts": [{"revision_id": 999, "source_ids": [888]}],
            })}

    worker._process_job(db, GEOGenerationJobService(db), job, "check", adapter=ModelManagerGenerationAdapter(Model()))
    version = db.get(GEOAssetVersion, job.asset_version_id)
    gates = version.quality_report["gates"]
    assert not version.quality_report["overall_passed"] and not gates["prohibited_claim"]["passed"]
    assert gates["source_coverage"]["passed"] and gates["geo_structure"]["passed"]
    source = db.query(GEOKnowledgeSnapshot).one().member_manifest["members"][0]
    assert version.quality_report["structured_fields"]["facts"][0]["source_ids"] == source["source_ids"]
    assert version.quality_report["structured_fields"]["facts"][0]["revision_id"] == source["revision_id"]
