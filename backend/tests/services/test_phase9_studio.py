import json
import time

import pytest

from backend.models.db_models import User
from backend.models.geo_trusted_models import GEOGenerationJob, GEOProductionPlan
from backend.services import geo_studio, geo_production
from backend.tests.services.test_phase6_delivery import manuscript, db, monthly, site, FACT, batch
from backend.tests.services.test_phase8_handoff import approve, send, PORTAL
from backend.tests.services.test_geo_retention import client_for, sample, render, reconcile_monthly

SPACE = "/api/v1/geo-promotion/client-space"


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["timeout", "invalid", "insufficient"])
async def test_local_switch(failure):
    calls = []

    async def fake(*args, model, style):
        calls.append((model, style))
        if len(calls) == 1:
            if failure == "timeout":
                raise TimeoutError
            if failure == "invalid":
                return {"text": "bad"}
            return {"text": json.dumps(dict(title="标题", entities=["品牌"], content="无证据"))}
        return {"text": json.dumps(dict(title="标题", entities=["品牌"], content=FACT))}

    result = await geo_production.adaptive(fake, "article", "", [{"content": FACT}], None)
    assert calls == [("geo-qwen:7b", "briefing"), ("geo-qwen:14b", "briefing")]
    assert len(result["route"]["prior"]) == 1
    calls.clear()
    with pytest.raises(ValueError):
        await geo_production.adaptive(fake, "article", "", [{"content": FACT}, {"content": "其他"}], "travel")
    assert calls == [("geo-qwen:14b", "guided"), ("geo-qwen:7b", "briefing")]


def test_revision_protects_sources():
    extra = "先核对需求与适用条件，然后逐项确认。"
    facts = [{"content": FACT}, {"content": "其他领域"}]
    assert geo_production.rank(facts, {"terms":["领域"]}, [])[0] == facts[1]
    body, count = geo_production.distinct("\n\n".join([FACT, extra]*2), facts)
    assert count == 1 and body.count(FACT) == 2
    title, result = geo_production.tailor("甲", body, dict(tone="expert", audience="读者"), ["怎么选"])
    assert "读者" in title and "怎么选" in result and body in result


def test_schedule_and_quota_boundary(db, site, monthly):
    client, root, org = site
    url = root+"/studio"
    plan = url+"/plans"
    assert client.get(url).json()["data"]["plans"] == []
    profile = dict(tone="expert", audience="采购", industry="software", terms=["指南","指南"])
    assert client.put(url+"/voice", json=profile).json()["data"]["terms"] == ["指南"]
    assert client.put(url+"/voice", json=dict(terms=[" "])).status_code == 422
    now = int(time.time())+120
    body = dict(recipe=batch(db), days=1, runs=2, due=now)
    assert client.post(root+"/batches", json=dict(batch(db), request_id="schedule-test")).status_code == 422
    assert client.post(plan, json=dict(body, runs=31)).status_code == 422
    pid = client.post(plan, json=body).json()["data"]["id"]
    assert client.post(plan, json=body).status_code == 409
    url = plan+"/"+str(pid)
    assert client_for(db, monthly.user_id+100).post(url,json=dict(action="pause")).status_code == 404
    assert client.post(url, json=dict(action="pause")).status_code == 200
    assert not geo_studio.tick(db, now)["queued"]
    assert client.post(url, json=dict(action="resume")).status_code == 200
    now += 3*86400
    assert geo_studio.tick(db, now)["queued"] == 1
    assert not geo_studio.tick(db, now)["queued"]
    row = db.get(GEOProductionPlan, pid)
    assert row.remaining == 1 and row.due == now+86400
    assert db.query(GEOGenerationJob).order_by(GEOGenerationJob.id.desc()).first().input_params["_voice"]["tone"] == "expert"
    org.plan = "free"
    db.commit()
    assert geo_studio.tick(db, now+86400)["blocked"] == 1
    assert row.remaining == 1
    org.plan = "agency"
    db.commit()
    assert client.post(url, json=dict(action="resume")).status_code == 200
    assert geo_studio.tick(db, now+86400)["queued"] == 1 and row.state == "finished"
    assert client.post(url, json=dict(action="resume")).status_code == 409


def test_client_space(manuscript, db):
    client, root, url, vid = manuscript
    approve(client, url, vid)
    headers = send(client, root, vid)
    customer = User(username="client-nine", password_hash="hash", is_active="true")
    db.add(customer)
    db.commit()
    other = client_for(db, customer.id)
    ticket = client.get(root+"/workspace").json()["data"]["receipts"][0]
    body = dict(username=customer.username, role="reader", ticket_id=ticket["id"])
    grant = root+"/seats"
    assert client.post(grant, json=dict(body, include_metrics=True)).status_code == 409
    assert client.post(grant, json=dict(body, ticket_id=9999)).status_code == 409
    sid = client.post(grant, json=body).json()["data"]
    assert client.get(PORTAL, headers=headers).status_code == 404
    target = SPACE+"/"+str(sid)
    assert client.get(target).status_code == 404
    assert other.get(SPACE).json()["data"][0]["available"]
    preview = other.get(target)
    assert FACT in preview.text and "内部核准" not in preview.text and "org_id" not in preview.text
    assert other.get(target+"/file/pdf").content.startswith(b"%PDF")
    verdict = dict(decision="accepted", rating=4)
    assert other.post(target+"/decision",json=verdict).status_code == 403
    assert client.post(grant, json=dict(body, role="approver")).json()["data"] == sid
    assert other.post(target+"/decision",json=verdict).status_code == 200
    assert client.get(root+"/workspace").json()["data"]["seats"][0]["signed"]
    send(client, root, vid)
    assert not other.get(SPACE).json()["data"][0]["available"]
    assert other.get(target).status_code == 404
    assert client.delete(grant+"/"+str(sid)).status_code == 200
    assert other.get(SPACE).json()["data"] == []


def test_improvement_requires_new_measurement(site, db, monthly, monkeypatch):
    client, root, _ = site
    url = root+"/studio"
    sample(db, monthly, monkeypatch)
    render(db, monthly)
    reconcile_monthly(db)
    metrics = client.get(url).json()["data"]["observations"]
    assert metrics
    metric = metrics[0]
    body = dict(issue_id=metric["issue"], metric=metric["metric"])
    tid = client.post(url+"/tasks", json=body).json()["data"]["id"]
    assert client.post(url+"/tasks", json=body).json()["data"]["id"] == tid
    task = url+"/tasks/"+str(tid)
    assert client.post(task, json=dict(action="execute")).status_code == 422
    assert client.post(task, json=dict(action="execute", note="补充来源")).status_code == 200
    assert client.post(task, json=dict(action="review")).status_code == 409
    later = dict(metric, issue=metric["issue"]+1, sampled=int(time.time())+200, value=metric["value"]-8)
    monkeypatch.setattr(geo_studio, "observations", lambda *_:[later])
    result = client.post(task, json=dict(action="review")).json()["data"]
    assert result["state"] == "reviewed" and result["review"]["improvement"] == -8


def test_resources_and_backlog(site, db):
    from backend.workers.geo_studio_health import inspect, unhealthy
    client, root, _ = site
    now = int(time.time()) + 100
    assert client.post(root+"/studio/plans", json=dict(recipe=batch(db), days=7, runs=1, due=now)).status_code == 200
    assert not unhealthy(inspect(db, {"GEO_MIN_DISK_BYTES":"0"}, now))
    assert unhealthy(inspect(db, {"GEO_MIN_DISK_BYTES":"0"}, now+601))
    assert unhealthy(inspect(db, {"GEO_MIN_DISK_BYTES":str(2**62)}, now))


def test_shared_metric_projection(manuscript, db, monthly, monkeypatch):
    client, root, url, vid = manuscript
    sample(db, monthly, monkeypatch)
    render(db, monthly)
    reconcile_monthly(db)
    approve(client, url, vid)
    send(client, root, vid)
    customer = User(username="metrics-nine", password_hash="hash", is_active="true")
    db.add(customer)
    db.commit()
    ticket = client.get(root+"/workspace").json()["data"]["receipts"][0]
    body = dict(username=customer.username, role="reader", ticket_id=ticket["id"], include_metrics=True)
    sid = client.post(root+"/seats", json=body).json()["data"]
    summary = client_for(db, customer.id).get(SPACE+"/"+str(sid)).json()["data"]["metrics"]
    assert set(summary[0]) == {"period","name","value","change","count"}


def test_candidate_quality_gate_switch_and_bounded_usage(monkeypatch):
    from types import SimpleNamespace
    from backend.services.sampling.adapters import local_draft
    from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter
    monkeypatch.setenv("GEO_GENERATION_MODE", "ollama")
    monkeypatch.setenv("GEO_LOCAL_STYLE", "auto")
    snapshot = SimpleNamespace(snapshot_hash="example", member_manifest={"members":[
        dict(entry_type="fact", revision_id=1, content=FACT, source_ids=[1]),
        dict(entry_type="prohibited_claim", revision_id=2, content="绝对保证", source_ids=[2]),
    ]})
    models = []

    async def local(*args, model, style):
        models.append(model)
        data = dict(title="绝对保证" if len(models)==1 else "服务范围", entities=["W品牌"], content=FACT)
        return dict(text=json.dumps(data, ensure_ascii=False), tokens_used=12, model=model)

    monkeypatch.setattr(local_draft, "generate_local", local)
    result = ModelManagerGenerationAdapter().generate("article",snapshot,[1],dict(
        questions=["有什么服务？"], _voice=dict(tone="practical",audience="新用户")))
    assert models == ["geo-qwen:7b","geo-qwen:14b"]
    assert "绝对保证" not in result["title"] and "新用户" in result["title"]
    assert len(result["metadata"]["route"]["prior"]) == 1
    usage = result["metadata"]["cost_summary"]
    assert (usage["requests"],usage["tokens"],usage["provider_retries"]) == (2,24,1)
    binding = result["structured_fields"]["facts"][0]
    assert result["content"].splitlines()[binding["paragraph"]-1] == FACT


def test_plan_validation_failure_is_atomic(site, db, monkeypatch):
    from backend.services.geo_generation_job_service import GEOGenerationJobService, GenerationJobValidationError
    from backend.models.geo_trusted_models import GEODraftBatch
    from sqlalchemy import text
    client, root, _ = site
    now = int(time.time()) + 100
    body = dict(recipe=batch(db), days=7, runs=1, due=now)
    pid = client.post(root+"/studio/plans", json=body).json()["data"]["id"]
    def counters():
        return (db.query(GEODraftBatch).count(), db.query(GEOGenerationJob).count(),
                db.execute(text("SELECT SUM(usage_count) FROM quota_usage")).scalar())
    before = counters()
    original = GEOGenerationJobService.create_job
    def fail(self, uid, payload, **kw):
        if payload.generation_type == "faq":
            raise GenerationJobValidationError("第二项输入无效")
        return original(self, uid, payload, **kw)
    monkeypatch.setattr(GEOGenerationJobService, "create_job", fail)
    assert geo_studio.tick(db, now)["blocked"] == 1
    assert counters() == before
    assert db.get(GEOProductionPlan,pid).remaining == 1
    url = root+"/studio/plans/"+str(pid)
    assert client.post(url, json=dict(action="cancel")).json()["data"]["state"] == "finished"
    assert not geo_studio.tick(db, now+86400)["queued"]
