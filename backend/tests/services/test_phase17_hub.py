import json
import os
import sys
import time
from datetime import UTC, datetime, timedelta

import pytest

from backend.models.geo_trusted_models import GEOGenerationJob as Job
from backend.models.geo_trusted_models import GEOHandoff as Handoff
from backend.models.geo_trusted_models import GEOKnowledgeRevision as Revision
from backend.scripts import geo_cross_trials as matrix
from backend.services import geo_depth as depth
from backend.services.sampling.adapters import local_draft
from backend.tests.services import test_phase13_editor as deep
from backend.tests.services import test_phase16_delivery as f

db, site, monthly, deep_case, manuscript = (
    f.db,
    f.site,
    f.monthly,
    f.deep_case,
    f.manuscript,
)
ok = f.ok


def test_knowledge_due(site, db, monthly):
    c, root, org = site
    url = root + "/studio/hub/knowledge"
    data = ok(c.get(url))
    assert data["counts"]["all"] > 0 and data["production"] and data["delivery"]
    item = data["items"][0]
    assert "content" not in item
    rev = db.get(Revision, item["revision"])
    db.query(Revision).filter_by(id=rev.id).update(
        {
            "valid_from": datetime.now(UTC) - timedelta(days=2),
            "expires_at": datetime.now(UTC) + timedelta(days=2),
        }
    )
    db.commit()
    result = c.get(url + "?filter_by=soon")
    assert result.headers["cache-control"] == "no-store"
    assert item["id"] in [r["id"] for r in ok(result)["items"]]
    db.query(Revision).filter_by(id=rev.id).update(
        {
            "valid_from": datetime.now(UTC) - timedelta(days=10),
            "expires_at": datetime.now(UTC) - timedelta(days=1),
        }
    )
    db.commit()
    assert ok(c.get(url + "?filter_by=expired"))["items"][0]["id"] == item["id"]
    org.plan = "free"
    db.commit()
    assert not ok(c.get(url))["production"]
    assert c.get(root + "/studio/hub/runs").status_code == 403
    assert c.get(root + "/studio/hub/deliveries").status_code == 403
    assert f.f.client_for(db, monthly.user_id + 100).get(url).status_code == 404


def test_pinned_group_recovery(site, db, monthly):
    c, root, _ = site
    url = root + "/studio/hub"
    for index in range(2):
        ok(
            c.post(
                root + "/batches",
                json=dict(f.f.batch(db), request_id=f"project-batch-{index}"),
            )
        )
    jobs = db.query(Job).order_by(Job.id).all()
    assert len(jobs) == 4
    for job in jobs:
        job.status = "failed"
        job.attempt_count = 1
    db.commit()
    page = ok(c.get(url + "/runs?filter_by=failed"))
    assert page["counts"]["failed"] == 4 and len(page["items"]) == 4
    pins = [{k: row[k] for k in ("batch", "id", "attempt")} for row in page["items"]]
    assert len({p["batch"] for p in pins}) == 2
    assert "quality_report" not in str(page)
    assert c.post(url + "/retry", json={"items": pins + pins}).status_code == 422
    jobs[-1].attempt_count = 2
    db.commit()
    assert c.post(url + "/retry", json={"items": pins}).status_code == 409
    assert ok(c.get(url + "/runs"))["counts"]["failed"] == 4
    pins[0]["attempt"] = 2
    assert ok(c.post(url + "/retry", json={"items": pins})) == 4
    assert c.post(url + "/retry", json={"items": pins}).status_code == 409
    assert ok(c.get(url + "/runs?filter_by=failed"))["items"] == []
    assert ok(c.get(url + "/runs?filter_by=active"))["counts"]["active"] == 4


def test_workload_and_delivery(manuscript, site, db):
    c, root, review, vid = manuscript
    url = site[1] + "/studio/hub"
    assert ok(c.get(url + "/runs"))["counts"]["review"] == 1
    f.f.approve(c, review, vid)
    assert ok(c.get(url + "/runs"))["counts"]["approved"] == 1
    f.f.send(c, root, vid)
    ticket = db.query(Handoff).one()
    ticket.expires = int(time.time()) + 4800
    db.commit()
    out = ok(c.get(url + "/deliveries?filter_by=due"))
    assert out["counts"]["pending"] == 1 and out["items"][0]["state"] == "pending"
    assert "digest" not in str(out)
    ticket.expires = 1
    db.commit()
    out = ok(c.get(url + "/deliveries?filter_by=closed"))
    assert out["counts"]["pending"] == 0 and out["items"][0]["state"] == "expired"
    assert not ok(c.get(url + "/deliveries?before=" + str(ticket.id)))["items"]


def test_strict_boundaries():
    def body(n):
        return (
            "依据" * 1000
            + "\n\n"
            + "\n\n".join(
                f"第{i}章：问题{i}\n\n" + "篇" * n + "。 ——！" for i in "一二三四五"
            )
        )

    assert depth.count_prose(body(400), 2000) == 2000
    assert depth.length_ok(body(400), 2000, True)
    assert depth.length_ok(body(448), 2000, True)
    for n in (399, 449):
        assert not depth.length_ok(body(n), 2000, True)
    assert not depth.length_ok(body(420), 2000, True, ["篇" * 120])
    assert not depth.length_ok("长" * 5000, 5000, True)


def test_strict_auto_route_and_revise(deep_case, db, monkeypatch):
    c, _, _ = deep_case
    orig = local_draft._chat
    models = []

    async def flaky(port, payload):
        models.append(payload["model"])
        if payload["model"] == "geo-qwen:7b":
            raise TimeoutError
        return await orig(port, payload)

    monkeypatch.setattr(local_draft, "_chat", flaky)
    job, path = deep.create(db, deep_case, strict=True, routing="auto")
    deep.process(db, job)
    row = ok(c.get(path))["items"][0]
    assert job.status == "succeeded" and row["quality_passed"], row
    assert models[:2] == ["geo-qwen:7b"] * 2 and set(models[2:]) == {"geo-qwen:14b"}
    assert (
        row["route"]["selected"] == "geo-qwen:14b" and len(row["route"]["prior"]) == 1
    )
    assert 2000 <= row["writing"]["prose_units"] <= 2240
    text = row["draft"]
    end = text.index("第二章：")
    start = text.index("\n\n", text.index("第一章："))
    edited = text[:start] + "\n\n请核对来源。\n\n" + text[end:]
    saved = ok(
        c.post(
            path + f"/jobs/{job.id}/review",
            json={
                "version_id": row["version_id"],
                "title": row["title"],
                "action": "save",
                "content": edited,
            },
        )
    )["items"][0]
    assert not saved["quality_passed"] and saved["writing"]["prose_units"] < 2000
    assert (
        c.post(
            path + f"/jobs/{job.id}/review",
            json={"version_id": saved["version_id"], "action": "submit"},
        ).status_code
        == 409
    )


@pytest.mark.asyncio
async def test_route_bounded_and_resume(monkeypatch):
    seen = []

    async def bad(*args, model, usage):
        seen.append(model)
        raise ValueError("bad")

    monkeypatch.setattr(depth, "compose", bad)
    args = ([{}, {}], [], 5000, {}, {}, [], "", None, None, None)
    with pytest.raises(ValueError):
        await depth.routed(args, lambda r: r)
    assert seen == ["geo-qwen:14b", "geo-qwen:7b"]
    seen.clear()
    with pytest.raises(ValueError):
        await depth.routed(
            (*args[:8], ({"target": 5000, "model": "geo-qwen:7b"}, None, 2), None),
            lambda r: r,
        )
    assert seen == ["geo-qwen:7b", "geo-qwen:14b"]


def test_non_deep_refuses_policy(site, db, monthly):
    c, root, _ = site
    for data in ({"routing": "auto"}, {"strict": True}, {"routing": "external"}):
        assert (
            c.post(root + "/batches", json={**f.f.batch(db), **data}).status_code == 422
        )
    assert db.query(Job).count() == 0


def test_matrix_pairing_restore(monkeypatch, capsys):
    monkeypatch.setenv("GEO_LOCAL_SLOTS", "2")
    monkeypatch.setenv("GEO_GENERATION_MODE", "provider")
    monkeypatch.delenv("GEO_DEEP_MODEL", raising=False)
    monkeypatch.setattr(sys, "argv", ["cross", "--workers", "2"])

    def synthetic(i, n, strict):
        return {
            "passed": i != 5,
            "model": os.environ["GEO_DEEP_MODEL"],
            "case": i,
            "target": n,
            "strict": strict,
        }

    monkeypatch.setattr(matrix, "run", synthetic)
    assert matrix.main() == 1
    rows = [json.loads(l) for l in capsys.readouterr().out.splitlines()]
    assert len(rows) == 24 and all(r["strict"] for r in rows)
    for i in range(6):
        group = [r for r in rows if r["case"] == i]
        assert len({r["target"] for r in group}) == 2
        for rnd in (1, 2):
            assert {r["model"] for r in group if r["round"] == rnd} == set(
                matrix.MODELS
            )
    assert os.getenv("GEO_GENERATION_MODE") == "provider" and not os.getenv(
        "GEO_DEEP_MODEL"
    )


def test_flow_hints_not_claims():
    from backend.services.geo_copydesk import continuity

    bad = "第一章：比较\n如上文提到，请确认您和你的进度。\n第二章：结束\n下一章继续。"
    conflicts, hints = continuity(bad)
    assert not conflicts and len(hints) == 3
    assert not continuity("上一章仅是引文。\n第一章：核实\n请联系团队。")[1]


def test_classify_duplicates_without_mutating_latest_or_masking_expiry(
    db, site, monthly
):
    from backend.schemas.geo_trusted import KnowledgeEntryCreate, RevisionCreate
    from backend.services.geo_generation_snapshot import generation_snapshot
    from backend.services.geo_knowledge_service import GEOKnowledgeService

    client, root, _ = site
    uid = monthly.user_id
    old = generation_snapshot(
        db, uid, monthly.campaign_id, f.f.batch(db)["knowledge_snapshot_id"]
    )
    member = next(
        m
        for m in old.member_manifest["members"]
        if m["entry_type"] != "prohibited_claim"
    )
    kb = GEOKnowledgeService(db)
    duplicate = kb.create_entry(
        uid,
        old.knowledge_base_id,
        KnowledgeEntryCreate(
            entry_key="duplicate", entry_type="service", title="服务说明"
        ),
    )
    newer = kb.create_revision(
        duplicate.id,
        uid,
        RevisionCreate(content=member["content"], source_ids=member["source_ids"]),
    )
    url = root + "/studio/hub/knowledge"
    page = ok(client.get(url + "?filter_by=duplicate"))
    assert page["counts"]["duplicate"] == 2
    assert {i["id"] for i in page["items"]} == {member["entry_id"], duplicate.id}
    assert all(i["copies"] == 2 for i in page["items"])
    assert db.get(Revision, newer.id).review_status == "draft"
    db.query(Revision).filter_by(id=member["revision_id"]).update(
        {
            "valid_from": datetime.now(UTC) - timedelta(days=3),
            "expires_at": datetime.now(UTC) + timedelta(days=4),
        }
    )
    db.commit()
    replacement = kb.create_revision(
        member["entry_id"],
        uid,
        RevisionCreate(content="另一条说明。", source_ids=member["source_ids"]),
    )
    page = ok(client.get(url + "?filter_by=soon"))
    assert page["counts"]["duplicate"] == 0
    assert page["items"][0]["revision"] == replacement.id
    assert page["items"][0]["pending"] and page["items"][0]["soon"]


@pytest.mark.asyncio
async def test_quality_fallback_accounts_for_both_attempts(monkeypatch):
    tried = []

    async def candidate(*args, model, usage):
        tried.append(model)
        usage["calls"] += 1
        usage["tokens"] += 10
        usage["responses"] += 1
        return {"model": model, "writing": {}}

    def validate(result):
        if len(tried) == 1:
            raise ValueError("quality failed")
        return "ok"

    monkeypatch.setattr(depth, "compose", candidate)
    result = await depth.routed(
        ([{}, {}], [], 3500, {}, {}, [], "", None, None, None), validate
    )
    assert (
        result["request_count"] == 2
        and result["tokens_used"] == 20
        and result["retry_count"] == 1
    )
    assert (
        result["route"]["selected"] == "geo-qwen:7b" and result["final_draft"] == "ok"
    )
    assert tried == ["geo-qwen:14b", "geo-qwen:7b"]


@pytest.mark.parametrize("empty_until", [3, 100])
def test_strict_chapter_rescue_has_article_limit(
    deep_case, db, monkeypatch, empty_until
):
    c, _, _ = deep_case
    orig = local_draft._chat
    count = 0

    async def clipped(port, body):
        nonlocal count
        if "first" not in body["format"]["properties"]:
            count += 1
            if count <= empty_until:
                return {}, "", 1
        return await orig(port, body)

    monkeypatch.setattr(local_draft, "_chat", clipped)
    job, path = deep.create(db, deep_case, strict=True)
    deep.process(db, job)
    if empty_until == 3:
        row = ok(c.get(path))["items"][0]
        assert row["writing"]["chapter_rescues"] == 1
        assert row["writing"]["prose_units"] >= 2000 and row["quality_passed"]
    else:
        assert job.status == "failed" and count == 5
