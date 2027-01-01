"""Synthetic production and editorial acceptance, no real clients or model calls."""

import time

import httpx
import pytest

from backend.models.geo_trusted_models import GEOHandoff
from backend.schemas.geo_trusted import KnowledgeEntryCreate, RevisionCreate
from backend.services import geo_depth
from backend.services.geo_generation_snapshot import generation_snapshot
from backend.services.geo_knowledge_service import GEOKnowledgeService
from backend.services.geo_usage_history import combine
from backend.tests.services import test_phase23_consistency as prev

db, site, monthly, manuscript, deep_case = (
    prev.db,
    prev.site,
    prev.monthly,
    prev.manuscript,
    prev.deep_case,
)
ok, studio, handoff, deep = prev.ok, prev.studio, prev.handoff, prev.prior.f.deep
PORTFOLIO = "/api/v1/geo-promotion/portfolio"


def test_conflict_revalidation(db, monthly, deep_case):
    c, base, body = deep_case
    uid = monthly.user_id
    snap = generation_snapshot(
        db, uid, monthly.campaign_id, body["knowledge_snapshot_id"]
    )
    sources = next(
        m["source_ids"] for m in snap.member_manifest["members"] if m.get("source_ids")
    )
    service = GEOKnowledgeService(db)
    ids = []
    for months in (12, 24):
        e = service.create_entry(
            uid,
            snap.knowledge_base_id,
            KnowledgeEntryCreate(
                entry_key=f"fix-{months}", entry_type="service", title=f"条款{months}"
            ),
        )
        rev = service.create_revision(
            e.id,
            uid,
            RevisionCreate(content=f"云石泵保修{months}个月。", source_ids=sources),
        )
        service.submit_revision_by_id(rev.id, uid)
        service.review_revision(rev.id, uid, "approve", "核对依据")
        ids.append(rev.id)
    path = base + "/studio/hub/conflicts"

    def status():
        return ok(c.get(path))["items"]

    endpoint = path + "/correction"
    pin = {"revision": ids[1], "latest": ids[1], "other": ids[0]}
    assert len(status()) == 1
    detail = ok(c.post(endpoint, json=pin))
    assert detail["sources"] == sorted(sources)
    assert handoff.client_for(db, uid + 999).post(endpoint, json=pin).status_code == 404
    assert c.post(endpoint, json={**pin, "other": 999999}).status_code == 409
    assert (
        c.post(endpoint, json={**pin, "content": detail["original"]}).status_code == 422
    )
    proposal = {**pin, "content": "云石泵保修12个月。"}
    fix = ok(c.post(endpoint, json=proposal))["revision"]
    assert c.post(endpoint, json=proposal).status_code == 409
    assert service.get_revision(uid, fix).review_status == "draft"
    assert status()[0]["left"]["latest"] == fix
    assert (
        ok(c.post(endpoint, json={**pin, "latest": fix}))["proposed"]
        == proposal["content"]
    )
    service.submit_revision_by_id(fix, uid)
    assert status()[0]["left"]["review"] == "pending_review"
    service.review_revision(fix, uid, "approve", "复核原件")
    assert not status()
    assert c.post(endpoint, json=pin).status_code == 409


def test_preview_matches_saved_quality(manuscript):
    c, root, url, vid = manuscript
    item = ok(
        c.post(
            url,
            json={
                "action": "save",
                "version_id": vid,
                "title": "核对稿",
                "content": handoff.FACT
                + "\n\n首先，核实当前约定的日期再决定是否提交资料。",
            },
        )
    )["items"][0]
    cmd = {
        "action": "repair",
        "items": [{"job": item["id"], "version": item["version_id"]}],
    }
    endpoint = root + "/bulk"
    scores = ok(c.post(endpoint, json=cmd))["preview"][0]["quality"]
    assert scores["before"] == item["scores"]["overall"]
    assert scores["delta"] == scores["after"] - scores["before"]
    assert ok(c.get(root))["items"][0]["version_id"] == item["version_id"]
    saved = ok(c.post(endpoint, json={**cmd, "apply": True}))["batch"]["items"][0]
    assert scores["after"] == saved["scores"]["overall"]
    assert scores["passed"] == saved["quality_passed"]


def test_pdf_and_window(db, manuscript, monkeypatch):
    from backend.services import geo_documents

    c, root, url, vid = manuscript
    r = ok(c.get(PORTFOLIO))["items"][0]["production"]
    assert r["jobs"] == r["checked"] == r["passed"] == 1 and r["score"] > 0
    handoff.approve(c, url, vid)
    handoff.send(c, root, vid)
    ticket = db.query(GEOHandoff).one()
    person = studio.User(
        username="phase24-seat", password_hash="hash", is_active="true"
    )
    db.add(person)
    db.commit()
    seat = ok(
        c.post(
            root + "/seats",
            json={
                "username": person.username,
                "role": "reader",
                "ticket_id": ticket.id,
            },
        )
    )
    other = handoff.client_for(db, person.id)
    assert not ok(other.get(PORTFOLIO))["items"]
    path = studio.SPACE + f"/{seat}/brief?fmt=pdf"
    assert other.get(path).status_code == 422
    path += "&template=delivery"
    assert c.get(path).status_code == 404
    lines = []
    render = geo_documents.pdf

    def inspect(rows):
        lines.extend(text for _, text in rows)
        return render(rows)

    monkeypatch.setattr(geo_documents, "pdf", inspect)
    pdf = other.get(path)
    assert (
        pdf.content.startswith(b"%PDF") and pdf.headers["cache-control"] == "no-store"
    )
    text = "".join(lines)
    assert "交付核验报告" in text and "非空白字符" in text and handoff.FACT not in text
    assert "内部核准" not in text and "default-src" not in text
    ticket.expires = int(time.time()) - 2
    db.commit()
    assert other.get(path).status_code != 200


@pytest.mark.parametrize("recover", [True, False])
def test_read_timeout_and_failure_meter(monkeypatch, db, deep_case, recover):
    original = geo_depth.local._chat
    attempts = []
    reads = []
    if recover:
        monkeypatch.delenv("GEO_DEEP_READ_SECONDS", raising=False)
    else:
        monkeypatch.setenv("GEO_DEEP_READ_SECONDS", "45")

    async def interrupt(port, body):
        attempts.append(body["model"])
        reads.append(body["_read_seconds"])
        if not recover or len(attempts) == 1:
            raise httpx.ReadTimeout("synthetic")
        return await original(port, body)

    monkeypatch.setattr(geo_depth.local, "_chat", interrupt)
    job, _ = deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    deep.process(db, job)
    db.refresh(job)
    meta = job.quality_report["generation_metadata"]
    meter = meta["route"]["meter"] if recover else meta["cost_summary"]
    assert job.status == ("succeeded" if recover else "failed")
    assert meter["requests"] == len(attempts) and meter["tokens"] is None
    assert meter["read_timeouts"] == (1 if recover else len(attempts))
    if recover:
        assert reads[:3] == [180, 270, 180]
        assert meter["known_tokens"] > 0 and attempts[0] == attempts[1]
    else:
        assert set(reads) == {45}
        assert len(set(attempts)) == 2 and len(attempts) == 4
        p = ok(deep_case[0].get(PORTFOLIO))["items"][0]["production"]
        assert p["failed"] == p["incomplete"] == 1 and p["requests"] == len(attempts)


def test_route_and_partial_counts(monkeypatch):
    from types import SimpleNamespace

    from backend.workers.geo_generation_worker import _forecast

    monkeypatch.setenv("GEO_LOCAL_ADAPTIVE", "1")
    for n in (2, 3, 4, 6):
        p = {"depth": 2000, "_rules": {"auto_route": True}, "_evidence_count": n}
        job = SimpleNamespace(input_params=p, quality_report={})
        assert _forecast(job) == geo_depth.local.MODELS[1 + int(n >= 4)]
        assert geo_depth.slot_weight(p, 3) == 1 + int(n >= 4)
    data = combine(
        {"requests": 1, "tokens": None, "known_tokens": 5},
        {"tokens": 2, "requests": 2, "raw": "private"},
    )
    assert (
        data["requests"] == 3
        and data["known_tokens"] == 7
        and data["tokens"] is None
        and "raw" not in data
    )


async def test_read_budget_is_internal_and_invalid_output_still_metered(monkeypatch):
    captured = []

    class Client:
        def __init__(self, **kw):
            captured.append(kw["timeout"].read)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json):
            assert "_read_seconds" not in json
            return httpx.Response(
                200,
                request=httpx.Request("POST", url),
                json={
                    "model": json["model"],
                    "done": True,
                    "done_reason": "length",
                    "prompt_eval_count": 120,
                    "eval_count": 30,
                },
            )

    monkeypatch.setattr(httpx, "AsyncClient", Client)
    request = {"model": "geo-qwen:7b", "options": {"num_ctx": 8192}}
    for body in [request, {**request, "_read_seconds": 180}]:
        with pytest.raises(ValueError) as error:
            await geo_depth.local._chat(12345, body)
        assert error.value.local_tokens == 150
    assert captured == [90, 180]


def test_strict_field_selection_preserves_setup_and_concrete_details():
    lines = [
        "假设接手人首次办理。",
        "请核实预约时间与材料。",
        "这有助于做出明智的选择。",
        "核对确认函中的场地条件。",
    ]
    assert geo_depth.field_sentences("".join(lines), True) == [
        lines[0],
        lines[1],
        lines[3],
    ]
    assert geo_depth.field_sentences("".join(lines), False) == lines
