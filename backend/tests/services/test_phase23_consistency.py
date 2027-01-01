import time
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from backend.models.geo_trusted_models import GEOHandoff
from backend.schemas.geo_trusted import KnowledgeEntryCreate, RevisionCreate
from backend.services import geo_consistency, geo_depth
from backend.services.geo_knowledge_service import GEOKnowledgeService
from backend.tests.services import test_phase22_production as prior

db, site, monthly, manuscript, deep_case = (
    prior.db,
    prior.site,
    prior.monthly,
    prior.manuscript,
    prior.deep_case,
)
handoff, studio, ok = prior.handoff, prior.studio, prior.ok


def test_unsupported_features_only_when_missing():
    assert "权限" not in geo_depth.unsupported_terms(["管理员权限与角色分开。"])
    assert "日志" in geo_depth.unsupported_terms(["明桥馆支持导出。"])


def test_screen_current_sources(db, monthly, deep_case, monkeypatch):
    c, base, body = deep_case
    from backend.services.geo_generation_snapshot import generation_snapshot

    uid = monthly.user_id
    snapshot = generation_snapshot(
        db, uid, monthly.campaign_id, body["knowledge_snapshot_id"]
    )
    service = GEOKnowledgeService(db)
    member = next(
        m
        for m in snapshot.member_manifest["members"]
        if m["entry_type"] != "prohibited_claim"
    )
    later = datetime.now(UTC) + timedelta(days=1)
    for index, statement in enumerate(
        ("云石泵保修12个月。", "云石泵保修24个月。", "云石泵保修1个月。")
    ):
        entry = service.create_entry(
            uid,
            snapshot.knowledge_base_id,
            KnowledgeEntryCreate(
                entry_key=f"warranty-{index}",
                entry_type="service",
                title=f"核查{index}",
            ),
        )
        rev = service.create_revision(
            entry.id,
            uid,
            RevisionCreate(
                content=statement,
                source_ids=member["source_ids"],
                valid_from=later - timedelta(days=2) if index == 1 else None,
                expires_at=later if index == 1 else None,
            ),
        )
        if index < 2:
            service.submit_revision_by_id(rev.id, uid)
            service.review_revision(rev.id, uid, "approve", "人工核对")
    path = base + "/studio/hub/conflicts"
    resp = c.get(path)
    assert resp.headers["cache-control"] == "no-store"
    items = ok(resp)["items"]
    assert len(items) == 1 and {items[0][k]["value"] for k in ("left", "right")} == {
        "12月",
        "24月",
    }
    assert "content" not in resp.text
    assert handoff.client_for(db, uid + 879).get(path).status_code == 404
    from backend.routers import geo_hub

    monkeypatch.setattr(geo_hub, "datetime", SimpleNamespace(now=lambda tz: later))
    assert not ok(c.get(path))["items"]


def test_claim_identity_and_negation():
    def detect(*texts):
        return geo_consistency.conflicts(
            [
                SimpleNamespace(id=i, revision=i, title="题目", content=t)
                for i, t in enumerate(texts)
            ]
        )

    result = detect(
        "明桥馆支持导出CSV。",
        "明桥馆不支持导出CSV。",
        "明桥馆不支持导出PDF。",
        "明桥馆不支持导出CSV？",
    )
    assert len(result["items"]) == 1
    assert not detect(
        "云海泵保修12个月。",
        "云海泵保修12.0月。",
        "云海泵保修12天。",
        "别家泵保修18个月。",
    )["items"]
    assert detect(*(f"明桥馆保修{i}个月。" for i in range(1001)))["truncated"]


def test_preserve_quotes_and_protect_canonical_terms():
    line = "首先，核实约定的交付日期再决定是否安排出行。"
    fields = {
        "facts": [{"text": "旧称对外名称。"}],
        "editorial_rules": {"standards": {"旧称": "旧称新版"}},
    }
    text = "旧称对外名称。\n旧称新版与旧称。\n" + line + line
    result, edits = geo_consistency.repair(text, fields)
    assert result == "旧称对外名称。\n旧称新版与旧称新版。\n" + line[3:]
    assert len(edits) == 3 and not geo_consistency.repair(result, fields)[1]


def test_batch_preview_version_and_approval(manuscript):
    c, root, url, vid = manuscript
    content = handoff.FACT + "\n\n首先，核实当前约定的日期再决定是否提交资料。"
    item = ok(
        c.post(
            url,
            json={
                "action": "save",
                "version_id": vid,
                "title": "评估稿",
                "content": content,
            },
        )
    )["items"][0]
    action = {
        "items": [{"job": item["id"], "version": item["version_id"]}],
        "action": "repair",
    }
    endpoint = root + "/bulk"
    assert c.post(endpoint, json={**action, "prefix": "意外"}).status_code == 422
    preview = ok(c.post(endpoint, json=action))["preview"][0]
    assert preview["replacements"] == 1 and "首先" not in preview["content"]
    assert (
        handoff.FACT in preview["content"]
        and ok(c.get(root))["items"][0]["version_id"] == item["version_id"]
    )
    action["apply"] = True
    updated = ok(c.post(endpoint, json=action))["batch"]["items"][0]
    assert (
        updated["approval"] == "draft" and updated["version_id"] != item["version_id"]
    )
    assert c.post(endpoint, json=action).status_code == 409
    action["items"][0]["version"] = updated["version_id"]
    assert c.post(endpoint, json=action).status_code == 422
    handoff.approve(c, url, updated["version_id"])
    assert c.post(endpoint, json=action).status_code == 409


def test_portfolio_horizon_and_delivery_report(manuscript, db):
    c, root, url, vid = manuscript
    handoff.approve(c, url, vid)
    handoff.send(c, root, vid)
    path = "/api/v1/geo-promotion/portfolio"

    def overview():
        return ok(c.get(path))["items"][0]

    ticket = db.query(GEOHandoff).one()
    assert not overview()["expiring"]
    ticket.expires = int(time.time()) + 3600
    db.commit()
    r = overview()
    assert r["expiring"] == 1 and r["deadline"] == ticket.expires and r["pending"] == 1
    person = studio.User(
        username="phase23-seat", password_hash="hash", is_active="true"
    )
    db.add(person)
    db.commit()
    sid = ok(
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
    assert not ok(other.get(path))["items"]
    report = studio.SPACE + f"/{sid}/brief?template=delivery"
    assert c.get(report).status_code == 404
    response = other.get(report)
    assert (
        response.status_code == 200 and response.headers["cache-control"] == "no-store"
    )
    assert all(
        s in response.text
        for s in ("交付核验报告", "首次交付", "非空白字符", "配套渠道")
    )
    assert "内部核准" not in response.text and handoff.FACT not in response.text
    ticket.expires = int(time.time()) - 10
    db.commit()
    assert not overview()["expiring"] and not overview()["deadline"]
    assert other.get(report).status_code != 200


def test_bounded_primary_fills_before_switch(monkeypatch, db, deep_case):
    orig = geo_depth.local._chat
    seen = []

    async def clipped(port, body):
        seed = body["options"]["seed"]
        seen.append((seed, body["model"]))
        if 2 <= len(seen) <= 6:
            return (
                {
                    next(
                        iter(body["format"]["properties"])
                    ): "对照项目资料确认是否需要复核适用条件。"
                }
                if len(seen) == 2
                else {},
                "",
                5,
            )
        return await orig(port, body)

    monkeypatch.setattr(geo_depth.local, "_chat", clipped)
    job, path = prior.f.deep.create(
        db, deep_case, compare=True, routing="auto", strict=True
    )
    prior.f.deep.process(db, job)
    record = ok(deep_case[0].get(path))["items"][0]
    assert (
        record["quality_passed"] and len(record["writing"]["comparison"]["scores"]) == 2
    )
    assert seen[6][0] == seen[1][0] + 5 and len({m for _, m in seen}) == 1
    assert seen.count(seen[0]) == 1


def test_distinct_opening_across_fills(monkeypatch, db, deep_case):
    orig = geo_depth.local._chat

    calls = 0

    async def openings(port, body):
        nonlocal calls
        calls += 1
        if 2 <= calls <= 3:
            text = (
                "核实申请前请向交接人员询问是否需要携带书面凭证。核实申请前请审阅双方提出的截止日期是否一致。"
                if calls == 2
                else "核实申请前请区分名额和实际到场人数。"
            )
            return {next(iter(body["format"]["properties"])): text}, "", 3
        return await orig(port, body)

    monkeypatch.setattr(geo_depth.local, "_chat", openings)
    job, _ = prior.f.deep.create(
        db, deep_case, compare=False, routing="auto", strict=True
    )
    prior.f.deep.process(db, job)
    from backend.models.geo_trusted_models import GEOAssetVersion

    doc = db.get(GEOAssetVersion, job.asset_version_id)
    assert doc.content.count("核实申请前请") == 2


@pytest.mark.parametrize("chapter", [1, 5])
def test_secondary_opening_and_telemetry_survive_continuation(
    monkeypatch, db, deep_case, chapter
):
    original = geo_depth.local._chat
    compose = geo_depth.compose
    trace = []
    calls = 0
    seed = 10072 + (chapter - 1) * 7

    async def clipped(port, body):
        nonlocal calls
        n = body["options"]["seed"]
        if n >= 10072:
            calls += 1
        if seed <= n <= seed + 4:
            text = "对照资料确认交接日期与可核对的凭据。"
            return (
                {next(iter(body["format"]["properties"])): text} if n == seed else {},
                "",
                1,
            )
        return await original(port, body)

    async def observe(*args, **kw):
        result = await compose(*args, **kw)
        if kw.get("secondary"):
            trace.extend(result["writing"]["chapter_stats"])
        return result

    monkeypatch.setattr(geo_depth.local, "_chat", clipped)
    monkeypatch.setattr(geo_depth, "compose", observe)
    job, path = prior.f.deep.create(
        db, deep_case, compare=True, routing="auto", strict=True
    )
    prior.f.deep.process(db, job)
    info = ok(deep_case[0].get(path))["items"][0]["writing"]["comparison"]
    assert len(info["scores"]) == 2
    assert [s["chapter"] for s in trace] == list(range(1, 6))
    assert sum(s["calls"] for s in trace) == calls
    if chapter == 1:
        assert 1 <= info["secondary_fills"] <= 2
    else:
        assert info["tail_retry"] and trace[-1]["carried"] > 0
    assert "_prior_stats" not in str(job.quality_report)
