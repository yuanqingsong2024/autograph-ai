import time
from types import SimpleNamespace

import pytest

from backend.models.geo_trusted_models import GEOHandoff, GEOAssetVersion, GEOGenerationJob
from backend.services.geo_insights import costs, reconcile
from backend.services.geo_writing import semantics, shingles, overlap, TEMPLATES
from backend.tests.services.test_phase6_delivery import manuscript, db, monthly, site, FACT
from backend.tests.services.test_phase7_workspace import PORTAL
from backend.tests.services.test_geo_rights import batch
from backend.tests.services.test_geo_retention import client_for
from backend.scripts.geo_soak import trial


def approve(client, url, vid):
    for action in ("submit", "approve"):
        result = client.post(url, json=dict(action=action, version_id=vid, reason="内部核准"))
        assert result.status_code == 200, result.text


def send(client, root, vid):
    data = client.post(root+"/release", json=dict(versions=[vid], label="合成交付"))
    assert data.status_code == 200, data.text
    return {"X-Delivery-Link": data.json()["data"]["token"]}


def test_customer_cycle(manuscript, db, monthly, site):
    client, root, url, vid = manuscript
    approve(client, url, vid)
    key = send(client, root, vid)
    decision = PORTAL+"/decision"
    assert client.get(PORTAL, headers=key).json()["data"]["decision"] == "pending"
    body = dict(decision="changes", item=0, rating=3, note="修改标题")
    assert client.post(decision, json=body).status_code == 404
    for patch in (dict(note=" "), dict(item=3), dict(rating=0)):
        assert client.post(decision, json={**body, **patch}, headers=key).status_code == 422
    for _ in range(2):
        assert client.post(decision, json=body, headers=key).json()["data"] == "changes"
    assert client.post(decision, json=dict(decision="accepted", rating=4), headers=key).status_code == 409
    assert "修改标题" not in client.get(PORTAL, headers=key).text
    assert client.post(root+"/release", json=dict(versions=[vid], label="跳过")).status_code == 409
    ticket = client.get(root+"/workspace").json()["data"]["receipts"][0]
    assert ticket["note"] == body["note"] and ticket["rating"] == 3
    start = root + "/tickets/" + str(ticket["id"]) + "/start"
    assert client_for(db, monthly.user_id+10).post(start).status_code == 404
    draft = client.post(start).json()["data"]
    assert client.post(start).status_code == 409
    assert client.get(PORTAL, headers=key).status_code == 404
    assert db.get(GEOAssetVersion, vid).approval_status == "approved"
    assert client.post(url, json=dict(action="submit", version_id=draft)).status_code == 409
    original = dict(action="save", version_id=draft, content=FACT, title="旧稿")
    assert client.post(url, json=original).status_code == 409
    result = client.post(url, json={**original, "title":"客户修订稿"})
    current = result.json()["data"]["items"][0]["version_id"]
    compare = url.removesuffix("review")+"compare"
    change = client.get(compare, params={"before":vid, "after":current}).json()["data"]
    assert change["changes"] == [dict(field="title", old="旧稿", new="客户修订稿")]
    assert client.get(compare, params={"before":9999}).status_code == 404
    approve(client, url, current)
    new = send(client, root, current)
    assert client.post(decision, headers=key, json=body).status_code == 404
    assert client.post(decision, headers=new, json=dict(decision="accepted", rating=5)).status_code == 200
    assert [r.state for r in db.query(GEOHandoff).order_by(GEOHandoff.id)] == ["resubmitted","accepted"]
    assert client.get(site[1]+"/queue").json()["data"] == []
    assert db.query(GEOGenerationJob).count() == 1


def test_scheduled_tick_and_knowledge(manuscript, site, db):
    client, root, url, vid = manuscript
    approve(client, url, vid)
    key = send(client, root, vid)
    row = db.query(GEOHandoff).one()
    now = int(time.time())
    assert reconcile(db, now+3*86400) == dict(expired=0, reminded=1)
    assert reconcile(db, now+3*86400) == dict(expired=0, reminded=0)
    assert client.get(site[1]+"/queue").json()["data"][0]["overdue"]
    assert reconcile(db, row.expires) == dict(expired=1, reminded=0)
    assert client.get(PORTAL, headers=key).status_code == 404
    path = site[1]+"/knowledge/"+str(db.get(GEOAssetVersion,vid).knowledge_snapshot_id)
    records = client.get(path, params={"q":"创作"}).json()["data"]["items"]
    assert records[0]["sources"] and FACT == records[0]["text"]
    assert not client.get(path, params={"q":"不存在"}).json()["data"]["items"]
    assert client.get(site[1]+"/knowledge/9999").status_code == 409


def test_industry_input(site, db):
    client, root, _ = site
    body = batch(db)
    body.update(industry="software")
    assert client.post(root+"/batches", json={**body,"types":["faq"]}).status_code == 422
    assert client.post(root+"/batches", json=body).status_code == 202
    assert client.post(root+"/batches", json=body).status_code == 202
    assert client.post(root+"/batches", json={**body,"industry":"travel"}).status_code == 409
    jobs = db.query(GEOGenerationJob).all()
    assert len(jobs) == 2
    for job in jobs:
        assert ("industry" in job.input_params) == (job.generation_type == "article")


@pytest.mark.parametrize("line", ["质保期为18个月", "额定扬程为24米", "扬程为18个月", "不支持导出CSV"])
def test_semantic_mismatch(line):
    facts = [dict(content=t) for t in ("保修期为24个月。", "扬程为18米。", "支持导出CSV。")]
    assert semantics(line, facts)["conflicts"]
    assert not semantics("质保为24个月。", facts)["conflicts"]


def test_overlap_and_cost_boundaries():
    assert overlap(shingles("云页协作软件导出说明"), shingles("云页协作软件导出说明！")) == 100
    assert overlap(shingles("这是一段产品说明文字"), shingles("完全不同的其他内容")) == 0
    jobs = [SimpleNamespace(quality_report={"generation_metadata":{"model_version":"local","cost_summary":u}},
                            attempt_count=1) for u in ({"cost_usd":"0.15","tokens":12}, {"estimated_cost":"0.2"}, {})]
    row = costs(jobs)[0]
    assert row["known_usd"] == "0.15" and row["estimated_usd"] == "0.2"
    assert row["unknown"] == 2 and row["missing_tokens"] == 2 and row["tokens"] == 12


def test_guide_templates_without_network(monkeypatch):
    from backend.services.sampling.adapters import local_draft
    import json
    monkeypatch.setenv("GEO_GENERATION_MODE","ollama")
    monkeypatch.setenv("GEO_LOCAL_STYLE","briefing")

    async def mock(kind, prompt, facts, **kwargs):
        assert kwargs["style"] == "briefing"
        return {"text": json.dumps(dict(title="使用说明", content=facts[0]["content"]+facts[2]["content"],
                                        entities=["对象"])), "tokens_used":23, "model":"geo-qwen:7b"}

    monkeypatch.setattr(local_draft, "generate_local", mock)
    for i in range(len(TEMPLATES)):
        assert trial(i)["passed"]


def test_subject_and_negation_with_literal_substrings():
    facts = [dict(content=t) for t in ("甲型水泵额定扬程为18米。", "乙型水泵额定扬程为24米。", "系统不支持导出CSV。")]
    assert semantics("甲型水泵的扬程为24米。", facts)["conflicts"]
    assert semantics("支持导出CSV。", facts)["conflicts"]
    assert not semantics("乙型水泵的扬程为24米。", facts)["conflicts"]


def test_feature_conflict_keeps_grounded_draft_out_of_review():
    from backend.services.geo_quality_gate_service import GEOQualityGateService
    facts = [dict(entry_type="fact", content="系统不支持导出CSV。", revision_id=3, source_ids=[1])]
    fields = dict(requires_grounding=True, entities=["系统"], facts=[
        dict(text=facts[0]["content"],revision_id=3,source_ids=[1])])
    report = GEOQualityGateService().evaluate(SimpleNamespace(member_manifest={"members":facts}),
        dict(content="系统不支持导出CSV。系统支持导出CSV。", title="说明", structured_fields=fields), "article")
    assert report["semantic_review"]["conflicts"] and not report["overall_passed"]


def test_portal_preflight_rejects_missing_or_old_bundle(tmp_path):
    from backend.scripts.geo_preflight import check_portal
    with pytest.raises(RuntimeError):
        check_portal(tmp_path)
    (tmp_path / "index.html").write_text("home")
    (tmp_path / "client-delivery.html").write_text("client-delivery.js")
    (tmp_path / "client-delivery.js").write_text("preview")
    with pytest.raises(RuntimeError):
        check_portal(tmp_path)
    (tmp_path / "client-delivery.js").write_text("/decision")
    check_portal(tmp_path)


def test_repeated_history_scoped_to_campaign(manuscript, site, db):
    import json

    from backend.services.geo_generation_job_service import GEOGenerationJobService
    from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter
    from backend.workers.geo_generation_worker import _process_job

    class Generator:
        async def generate_text(self, *args, **kwargs):
            return {"text": json.dumps(dict(title="另稿", content=FACT, entities=["W品牌"])), "tokens_used":26}

    client, root, _, _ = manuscript
    body = {**batch(db), "types":["article"], "request_id":"repeat-stage"}
    result = client.post(site[1]+"/batches", json=body).json()["data"]
    job = db.get(GEOGenerationJob, result["items"][0]["id"])
    _process_job(db, GEOGenerationJobService(db), job, "test", adapter=ModelManagerGenerationAdapter(Generator()))
    info = client.get(root+"/workspace").json()["data"]["insights"]
    assert info["duplicates"][0]["percent"] == 100 and info["duplicates"][0]["similar"] == job.id
    new_root = site[1] + "/batches/" + str(result["id"])
    assert client.get(new_root+"/workspace").json()["data"]["insights"]["costs"][0]["tokens"] == 26


def test_guided_industry_retains_inference_and_explicit_citations(monkeypatch):
    import json
    from backend.services.sampling.adapters import local_draft
    monkeypatch.setenv("GEO_GENERATION_MODE", "ollama")
    monkeypatch.setenv("GEO_LOCAL_STYLE", "guided")
    monkeypatch.setenv("GEO_OLLAMA_MODEL", "geo-qwen:14b")

    async def guided(kind, prompt, facts, **kwargs):
        assert not kwargs
        body = facts[0]["content"] + "请先核对在用席位。" + facts[2]["content"]
        return {"text":json.dumps(dict(title="使用说明",content=body,entities=["产品"])),
                "writing":{"steps":["选材"]},"request_count":2,"tokens_used":49}

    monkeypatch.setattr(local_draft, "generate_local", guided)
    sample = trial(0)
    assert sample["passed"] and sample["tokens"] == 49 and "请先核对在用席位。" in sample["sample"]
