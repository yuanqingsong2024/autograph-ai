from types import SimpleNamespace

import pytest

from backend.models.geo_trusted_models import GEODraftBatch, GEOGenerationJob
from backend.services.geo_features import DESKS
from backend.services.geo_longform import apply_style, chapters, learn
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.geo_summary import report
from backend.tests.services import test_phase6_delivery as fixture
from backend.tests.services.test_geo_retention import client_for
from backend.tests.services.test_phase6_delivery import FACT, batch
from backend.tests.services.test_phase8_handoff import approve

db, monthly, site, manuscript = (
    fixture.db,
    fixture.monthly,
    fixture.site,
    fixture.manuscript,
)
BASE = "/api/v1/geo-promotion/production"
PROSE = "如何更好地规划这次试用？请让需要交接的同事列出自己负责的工作。分别记录需要保留的材料、审批环节以及尚未确定的事项。结束后请对照原来的记录确认所有需求是否得到答复。"


@pytest.mark.parametrize("industry", list(DESKS))
def test_chapters_and_rhythm(industry):
    quotes = [FACT, "样本包含两条可核对的内容。"]
    draft, count = chapters(industry, quotes, PROSE)
    style = learn(PROSE + FACT, quotes)
    assert style["questions"] and FACT not in str(style)
    assert count == 5 and all(draft.count(q) == 1 for q in quotes)
    assert PROSE in draft and "五、" in draft
    styled = apply_style(draft, quotes, dict(style, compact=True))
    assert styled != draft and all(q in styled for q in quotes)
    with pytest.raises(ValueError):
        learn(FACT, quotes)


@pytest.mark.parametrize(
    "change", [{"paragraph": 1}, {"text": ""}, {"source_ids": [1, 9]}]
)
def test_binding_identity(change):
    snap = SimpleNamespace(
        member_manifest={
            "members": [{"content": FACT, "revision_id": 4, "source_ids": [1]}]
        }
    )
    fields = {
        "entities": ["W品牌"],
        "requires_grounding": True,
        "facts": [{"revision_id": 4, "text": FACT, "paragraph": 2, "source_ids": [1]}],
    }
    data = {
        "title": "文章",
        "content": PROSE + "\n" + FACT,
        "structured_fields": fields,
    }
    gate = GEOQualityGateService()
    ok = gate.evaluate(snap, data, "article")
    assert ok["overall_passed"] and ok["scores"]["citation"] == 100
    fields["facts"][0].update(change)
    bad = gate.evaluate(snap, data, "article")
    assert (
        not bad["overall_passed"]
        and bad["scores"]["citation"] == 0
        and bad["scores"]["overall"] < 60
    )


def test_learn_approved_only_and_reset(db, manuscript, site):
    client, root, post, vid = manuscript
    job = db.query(GEOGenerationJob).one()
    save = client.post(
        post,
        json={
            "action": "save",
            "version_id": vid,
            "title": "试用准备",
            "content": FACT + "\n" + PROSE,
        },
    )
    current = save.json()["data"]["items"][0]["version_id"]
    sample = {"job_id": job.id, "version_id": current}
    assert client.post(root + "/rhythm", json=sample).status_code == 409
    approve(client, post, current)
    res = client.post(root + "/rhythm", json=sample)
    assert res.status_code == 200, res.text
    path = site[1] + "/rhythm"
    style = client.get(path).json()["data"]
    assert style["questions"] and "试用" not in str(style)
    assert (
        client.post(root + "/rhythm", json=dict(sample, version_id=vid)).status_code
        == 409
    )
    body = dict(batch(db), request_id="brand-sample")
    assert client.post(site[1] + "/batches", json=body).status_code == 202
    other = db.query(GEOGenerationJob).filter(GEOGenerationJob.id != job.id).all()
    assert len(other) == 2
    for j in other:
        assert j.input_params.get("_rhythm") == (
            style if j.generation_type == "article" else None
        )
    assert client.delete(path).status_code == 200
    assert client.get(path).json()["data"] == {}
    assert "_rhythm" in next(
        j.input_params for j in other if j.generation_type == "article"
    )


def test_admission_and_recovery(site, db, monthly):
    client, root, org = site
    data = batch(db)
    assert (
        client.post(root + "/batches", json=dict(data, longform=True)).status_code
        == 422
    )
    assert not db.query(GEODraftBatch).count()
    result = client.post(root + "/batches", json=data).json()["data"]
    jobs = db.query(GEOGenerationJob).order_by(GEOGenerationJob.id).all()
    for job in jobs:
        job.status = "failed"
        job.attempt_count = 1
    db.commit()
    row = client.get(BASE).json()["data"]["items"][0]
    assert (
        row["failed"] == 2
        and len(row["attempts"]) == 2
        and "quality_report" not in str(row)
    )
    assert client_for(db, monthly.user_id + 100).get(BASE).json()["data"]["items"] == []
    url = root + "/batches/" + str(result["id"]) + "/recover"
    payload = {"attempts": row["attempts"]}
    jobs[-1].attempt_count = 2
    db.commit()
    assert client.post(url, json=payload).status_code == 409
    assert db.query(GEOGenerationJob).filter_by(status="failed").count() == 2
    jobs[-1].error_code = "SNAPSHOT_NOT_FOUND"
    db.commit()
    payload["attempts"][str(jobs[-1].id)] = 2
    assert client.post(url, json=payload).status_code == 422
    jobs[-1].error_code = None
    db.commit()
    assert client.post(url, json=payload).status_code == 200
    assert client.post(url, json=payload).status_code == 409
    assert db.query(GEOGenerationJob).filter_by(status="queued").count() == 2
    jobs[0].status = "cancelled"
    jobs[1].status = "needs_user_action"
    db.commit()
    row = client.get(BASE).json()["data"]["items"][0]
    assert row["cancelled"] == row["blocked"] == 1 and not row["failed"]
    org.plan = "free"
    db.commit()
    assert not client.get(BASE).json()["data"]["items"]


def test_page_tenant_cursor(db, site, monthly):
    client, _, org = site
    for i in range(24):
        db.add(
            GEODraftBatch(
                user_id=monthly.user_id,
                campaign_id=monthly.campaign_id,
                org_id=org.id if i < 23 else org.id + 1,
                request_id=str(i),
                fingerprint="f",
                created=i,
                job_ids=[100 + i],
            )
        )
    db.commit()
    data = client.get(BASE).json()["data"]
    assert len(data["items"]) == 20 and data["items"][0]["created"] == 22
    last = client.get(BASE, params={"before": data["next"]}).json()["data"]
    assert [r["created"] for r in last["items"]] == [2, 1, 0] and not last["next"]


def test_report_boundaries():
    doc = {"label": "客户", "items": [{"title": "标题", "content": "<b>批准正文</b>"}]}
    ticket = SimpleNamespace(created=1, state="pending")
    acceptance = report(doc, ticket, None, "acceptance").body.decode()
    assert "验收人" in acceptance and "批准正文" not in acceptance
    book = report(doc, ticket, None, "manuscript").body.decode()
    assert "&lt;b&gt;批准正文" in book and "<b>批准正文" not in book


def test_multichapter_admission_to_worker(site, monthly, db, monkeypatch):
    import json

    from backend.schemas.geo_trusted import KnowledgeEntryCreate, RevisionCreate
    from backend.services.geo_generation_snapshot import generation_snapshot
    from backend.services.geo_knowledge_service import GEOKnowledgeService

    client, root, _ = site
    body = dict(batch(db), industry="software", longform=True, types=["article"])
    assert client.post(root + "/batches", json=body).status_code == 422
    old = generation_snapshot(
        db, monthly.user_id, monthly.campaign_id, body["knowledge_snapshot_id"]
    )
    member = next(
        m
        for m in old.member_manifest["members"]
        if m["entry_type"] != "prohibited_claim"
    )
    kb = GEOKnowledgeService(db)
    uid = monthly.user_id
    quote = "W品牌可以导出文档。"
    entry = kb.create_entry(
        uid,
        old.knowledge_base_id,
        KnowledgeEntryCreate(entry_key="export", entry_type="service", title="文档"),
    )
    rev = kb.create_revision(
        entry.id, uid, RevisionCreate(content=quote, source_ids=member["source_ids"])
    )
    kb.submit_revision_by_id(rev.id, uid)
    kb.review_revision(rev.id, uid, "approve", "原文已核对")
    snapshot = kb.create_snapshot(
        old.knowledge_base_id, uid, [member["revision_id"], rev.id]
    )
    body["knowledge_snapshot_id"] = snapshot.id
    created = client.post(root + "/batches", json=body)
    assert created.status_code == 202, created.text
    job = db.query(GEOGenerationJob).one()
    assert job.input_params["longform"]

    class Generator:
        async def generate_text(self, *args, **kwargs):
            return {
                "text": json.dumps(
                    {
                        "title": "场景推演",
                        "content": FACT + "\n\n" + PROSE + "\n\n" + quote,
                        "entities": ["W品牌"],
                    }
                )
            }

    monkeypatch.setenv("GEO_GENERATION_MODE", "provider")
    fixture.worker._process_job(
        db,
        fixture.GEOGenerationJobService(db),
        job,
        "test",
        adapter=fixture.ModelManagerGenerationAdapter(Generator()),
    )
    row = client.get(root + "/batches/" + str(created.json()["data"]["id"])).json()[
        "data"
    ]["items"][0]
    assert row["quality_passed"] and row["writing"]["sections"] == 5
    assert (
        row["scores"]["citation"] == 100
        and row["draft"].count(quote) == 1
        and PROSE in row["draft"]
    )
    assert client.get(BASE).json()["data"]["items"][0]["review"] == 1
