import time

from backend.models.geo_trusted_models import GEOGenerationJob as Job
from backend.models.geo_trusted_models import GEOHandoff as Handoff
from backend.services import geo_copydesk
from backend.services.geo_generation_job_service import GEOGenerationJobService
from backend.tests.services import test_phase17_hub as fixture
from backend.workers import geo_generation_worker as worker

db, site, monthly, manuscript, deep_case = (
    fixture.db,
    fixture.site,
    fixture.monthly,
    fixture.manuscript,
    fixture.deep_case,
)
deep, ok, f = fixture.deep, fixture.ok, fixture.f


def test_topic_increment_and_logic():
    paragraph = "首先，甲方拍照。其次，乙方复核。最后，比较现场记录与发货凭据。" * 3
    body = "外星海洋\n\n" + "\n\n".join(
        f"第{n}章：产品采购{n}\n\n" + ("因此，完全无关。\n" if i else "") + paragraph
        for i, n in enumerate("一二三四五")
    )
    report = geo_copydesk.inspect_copy("外星海洋", body, 2000)
    assert report["title_matches"] == 0
    assert report["sections"][1]["novelty"] < 55
    assert "堆叠" in str(report) and "衔接" in str(report)
    assert "总标题" in report["alerts"][0]
    assert geo_copydesk.inspect_copy("发货凭据", body, 2000)["title_matches"] > 0


def test_batch_control(site, monthly, db):
    c, root, _ = site
    batch = ok(c.post(root + "/batches", json=f.f.batch(db)))
    url = root + "/studio/hub"
    path = url + f"/batches/{batch['id']}/control"

    def act(action):
        return c.post(path, json={"action": action})

    assert act("resume").status_code == 409
    assert ok(act("pause")) == 2
    assert act("pause").status_code == 409
    assert worker._next_queued_job(db) is None
    assert ok(c.get(url + "/runs?filter_by=paused"))["counts"]["paused"] == 2
    assert ok(act("resume")) == 2
    assert worker._next_queued_job(db)
    assert ok(act("cancel")) == 2
    assert act("resume").status_code == 409
    assert all(j.status == "cancelled" for j in db.query(Job))
    assert (
        c.post(url + "/batches/9999/control", json={"action": "cancel"}).status_code
        == 404
    )


def test_interrupt_retains_only_checkpoint(db, deep_case, monkeypatch):
    c, root, _ = deep_case
    j, path = deep.create(db, deep_case, strict=True)
    url = root + "/studio/hub/batches/" + path.split("/")[-1] + "/control"
    orig = fixture.local_draft._chat

    async def interrupt(port, body):
        if "只写本章《核实》" in body["messages"][0]["content"]:
            assert ok(c.post(url, json={"action": "pause"})) == 1
        return await orig(port, body)

    monkeypatch.setattr(fixture.local_draft, "_chat", interrupt)
    deep.process(db, j)
    assert j.error_code == "USER_PAUSED" and j.asset_id is None
    assert len(j.quality_report["_resume"]["chapters"]) == 2
    paused=ok(c.get(path))["items"][0]
    assert paused["status"]=="paused" and paused["completed_chapters"]==2
    assert GEOGenerationJobService(db).claim_job(j.user_id, j.id, "stale") is None
    assert ok(c.get(root + "/studio/hub/runs"))["items"][0]["saved"] == 2
    assert ok(c.post(url, json={"action": "resume"})) == 1
    monkeypatch.setattr(fixture.local_draft, "_chat", orig)
    deep.process(db, j)
    row = ok(c.get(path))["items"][0]
    assert row["writing"]["resumed"] == 2 and j.attempt_count == 1
    assert len(row["writing"]["copy_review"]["sections"]) == 5
    assert ok(c.get(root + "/studio/hub/runs"))["items"][0]["requests"] > 0
    assert c.post(url, json={"action": "cancel"}).status_code == 409


def test_reuse_and_history(db, site, manuscript):
    c, root, review, vid = manuscript
    row = ok(c.get(root))["items"][0]
    url = site[1] + "/studio/hub/batches/" + root.split("/")[-1]
    addr = url + f"/reuse/{row['id']}?version="
    assert c.get(addr + str(vid)).status_code == 409
    f.f.approve(c, review, vid)
    assert c.get(addr + "99999").status_code == 409
    variants = ok(c.get(addr + str(vid)))
    assert set(variants) == {"social", "script", "article"}
    assert all(f.f.FACT in text for text in variants.values())
    f.f.send(c, root, vid)
    a = db.query(Handoff).one()
    b = Handoff(
        batch_id=a.batch_id,
        versions=[vid],
        state="withdrawn",
        digest="b" * 64,
        label="复送",
        created=a.created + 1,
        expires=a.expires,
    )
    db.add(b)
    db.commit()
    for rounds in [[a.id, a.id], [a.id, 999999]]:
        assert c.post(url + "/compare", json={"rounds": rounds}).status_code == 409
    out = ok(c.post(url + "/compare", json={"rounds": [b.id, a.id]}))
    assert [r["round"] for r in out] == [a.id, b.id]
    assert out[-1]["changes"] == [] and "digest" not in str(out)


def test_style_and_portfolio(db, site, monthly, monkeypatch):
    from backend.routers import geo_desk

    c, root, _ = site
    plan = {
        "recipe": f.f.batch(db),
        "days": 7,
        "runs": 3,
        "due": int(time.time()) + 3600,
    }
    key = ok(c.post(root + "/studio/plans", json=plan))["id"]
    rows = ok(c.get("/api/v1/geo-promotion/portfolio"))["items"]
    event = next(p for r in rows for p in r["calendar"] if p["id"] == key)
    assert event["days"] == 7 and event["remaining"] == 3 and "recipe" not in event
    entries = [{"id": k, "kind": "example", "source": i} for i, k in enumerate("abc")]
    monkeypatch.setattr(geo_desk, "library", lambda *_: entries)
    monkeypatch.setattr(
        geo_desk,
        "source",
        lambda db, ctx, i: (
            None,
            {"sentence_chars": [21, 25, 78][i], "compact": i != 0, "questions": i == 1},
        ),
    )
    url = root + "/studio/blend"
    assert c.post(url, json={"keys": ["a", "a"]}).status_code == 422
    data = {"keys": ["a", "b", "c"]}
    assert ok(c.post(url, json=data)) == {
        "sentence_chars": 25,
        "compact": True,
        "questions": False,
    }
    assert not ok(c.get(root + "/rhythm"))
    assert ok(c.post(url, json=dict(data, apply=True))) == ok(c.get(root + "/rhythm"))


def test_low_increment_rewrites_one_chapter_then_passes(db, deep_case, monkeypatch):
    original = geo_copydesk.increment
    rejected = []

    def limited(section, prior):
        if not rejected:
            rejected.append(section)
            return 5
        return original(section, prior)

    monkeypatch.setattr(geo_copydesk, "increment", limited)
    job, path = deep.create(db, deep_case, strict=True, routing="auto")
    deep.process(db, job)
    row = ok(deep_case[0].get(path))["items"][0]
    assert row["writing"]["quality_rewrites"] == 1
    assert not row["route"]["prior"] and rejected[0] not in row["draft"]


def test_quality_switch_for_persistent_low_increment(db, deep_case, monkeypatch):
    original = fixture.local_draft._chat
    models = []

    async def chat(port, payload):
        models.append(payload["model"])
        return await original(port, payload)

    monkeypatch.setattr(fixture.local_draft, "_chat", chat)
    monkeypatch.setattr(
        geo_copydesk, "increment", lambda *_: 5 if models[-1].endswith(":7b") else 100
    )
    job, path = deep.create(db, deep_case, strict=True, routing="auto")
    deep.process(db, job)
    row = ok(deep_case[0].get(path))["items"][0]
    assert row["route"]["selected"] == "geo-qwen:14b"
    assert row["route"]["prior"] == [{"model": "geo-qwen:7b", "reason": "输出校验失败"}]
    assert row["writing"]["resumed"] == 0 and row["quality_passed"]
