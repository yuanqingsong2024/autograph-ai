from datetime import UTC, datetime, timedelta
from io import BytesIO
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from backend.services import geo_ballot, geo_depth, geo_inspection
from backend.tests.services import test_phase7_workspace as team
from backend.tests.services import test_phase19_enterprise as f

db, site, monthly, manuscript, deep_case = (
    f.db,
    f.site,
    f.monthly,
    f.manuscript,
    f.deep_case,
)
ok = f.ok


def test_blind_inbox_separate_from_approval(db, deep_case, site):
    c, base, _ = deep_case
    job, path = f.deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    initial = ok(c.get(path))
    assert initial["estimate"] == {"seconds": 240, "pending": 1, "fallback": 1}
    f.deep.process(db, job)
    detail = ok(c.get(path))
    assert "estimate" not in detail and "_ballot" not in str(detail)
    assert len(job.quality_report["_ballot"]["pair"]) == 2
    assert "_ballot" not in geo_ballot.public(job.quality_report)
    vid = job.asset_version_id
    assert "_ballot" not in db.get(team.GEOAssetVersion, vid).quality_report
    pin = {"batch": detail["id"], "job": job.id, "version": vid}
    pairs = base + "/studio/hub/candidates"
    assert c.post(pairs, json=dict(pin, version=99999)).status_code == 409
    before = ok(c.post(pairs, json=pin))
    assert not before["feedback"] and all(
        len(r["content"]) > 1900 for r in before["candidates"]
    )
    member = team.User(username="independent", password_hash="test")
    db.add(member)
    db.flush()
    db.add(
        team.OrganizationMember(
            user_id=member.id, organization_id=site[2].id, role="member"
        )
    )
    db.commit()
    review = path + f"/jobs/{job.id}/"
    ok(c.post(review + "review", json={"version_id": vid, "action": "submit"}))
    ok(
        c.post(
            review + "collaborate",
            json={"version_id": vid, "action": "assign", "reviewer_id": member.id},
        )
    )
    editor = team.client_for(db, member.id)
    url = team.INBOX + f"/{vid}/blind"
    assert c.get(url).status_code == 404
    assert editor.post(pairs, json=pin).status_code == 404
    inbox = ok(editor.get(team.INBOX))[0]["item"]
    assert inbox["blind"] and "draft" not in inbox
    texts = ok(editor.get(url))
    assert texts == ok(editor.get(url)) and all(
        set(r) == {"title", "content"} for r in texts
    )
    assert editor.post(url, json={"choice": "A"}).status_code == 422
    grade = {"fidelity": 4, "clarity": 3, "substance": 5}
    payload = {
        "choice": "A",
        "a": grade,
        "b": dict(grade, clarity=1),
        "note": "甲稿更具体",
    }
    ok(editor.post(url, json=payload))
    assert editor.post(url, json=payload).status_code == 409
    assert ok(editor.get(team.INBOX))[0]["item"]["draft"]
    response = ok(c.post(pairs, json=pin))
    vote = response["feedback"][0]
    index = vote["choice"] - 1
    assert response["candidates"][index]["content"] == texts[0]["content"]
    assert vote["grades"][index] == grade
    assert db.get(team.GEOAssetVersion, vid).approval_status == "pending_review"


def test_estimate_median_and_weight(monkeypatch):
    now = datetime.now(UTC)

    def row(seconds):
        return SimpleNamespace(
            generation_type="article",
            input_params={},
            status="succeeded" if seconds else "queued",
            started_at=now,
            completed_at=now + timedelta(seconds=seconds),
        )

    assert geo_inspection.eta([row(4), row(8), row(0)]) == {
        "seconds": 6,
        "pending": 1,
        "fallback": 0,
    }
    monkeypatch.setenv("GEO_LOCAL_ADAPTIVE", "1")
    assert (
        geo_depth.slot_weight(
            {
                "depth": 2000,
                "_voice": {"tone": "expert"},
                "_rules": {"auto_route": True, "compare": True},
            },
            4,
        )
        == 3
    )


def test_density_and_conflict():
    issue = geo_inspection.analyse(
        "第一章：期限\n\n松桥水泵保修期为36个月。", ["松桥水泵保修期为24个月。"]
    )
    assert "冲突" in issue["chapters"][0]["fixes"][0]
    result = geo_inspection.analyse(
        "第一章：确认\n\n综上所述这具有重要的意义。\n\n第二章：时间\n\n请核对活动开始时间并查阅原文。"
    )
    assert result["density"] == 50
    assert result["chapters"][0]["fixes"] and not result["chapters"][1]["fixes"]
    assert (
        geo_inspection.analyse("第一章：样例\n\n众所周知所有流程都很重要。", [], 20)[
            "penalty"
        ]
        >= 4
    )


def test_multi_operations(site, manuscript):
    c, _, review, vid = manuscript
    base = site[1] + "/studio/hub"
    row = ok(c.get(base + "/assets"))["items"][0]
    pin = {k: row[k] for k in ("batch", "version", "job")}
    payload = {"items": [pin], "category": "春季"}
    assert (
        c.put(base + "/categories", json=dict(payload, items=[pin, pin])).status_code
        == 422
    )
    assert (
        c.put(
            base + "/categories", json=dict(payload, items=[pin, dict(pin, job=9999)])
        ).status_code
        == 404
    )
    assert not ok(c.get(base + "/assets"))["items"][0]["category"]
    assert ok(c.put(base + "/categories", json=payload)) == 1

    def report():
        response = c.post(base + "/inspection", json={"items": [pin]})
        assert response.headers["cache-control"] == "no-store"
        return ok(response)[0]

    assert report()["blockers"]
    f.f.f.approve(c, review, vid)
    out = report()
    assert out["approved"] and not out["blockers"] and len(out["platforms"]) == 3
    for fmt, suffixes in (("editorial", {"md"}), ("office", {"docx", "pdf"})):
        res = c.post(base + "/package", json={"items": [pin], "format": fmt})
        assert res.status_code == 200
        with ZipFile(BytesIO(res.content)) as z:
            assert {
                n.rsplit(".", 1)[-1] for n in z.namelist() if "manuscript." in n
            } == suffixes


def test_brand_and_delivery_template(site):
    c, root, _ = site
    base = root + "/studio"

    def save(headline, avoid):
        ok(
            c.put(
                base + "/publication",
                json={
                    "rules": {"guidance": headline, "avoid": [avoid]},
                    "layout": {"headline": headline},
                },
            )
        )

    save("初始简报", "禁词")
    ok(c.post(base + "/presets", json={"label": "配套模板", "include_layout": True}))
    preset = ok(c.get(base + "/presets"))[0]
    save("另一份", "保留此词")
    ok(c.post(base + "/presets/" + preset["id"] + "/apply"))
    config = ok(c.get(base + "/publication"))
    assert config["layout"]["headline"] == config["rules"]["guidance"] == "初始简报"
    assert config["rules"]["avoid"] == ["保留此词"]


@pytest.mark.asyncio
async def test_tail_retry_without_primary_checkpoint_changes(monkeypatch):
    saved = []
    calls = []

    async def run(*args, **kwargs):
        index = len(calls)
        calls.append(args[8])
        if index == 1:
            args[8][1]({"chapters": ["甲", "乙", "丙"]})
            raise ValueError("章节篇幅不足或近似，需调整选题")
        if index == 2:
            assert args[8][0]["chapters"] == ["甲", "乙", "丙"]
            assert args[8][1] is None
        return {
            "_plan": {"title": "同一依据"},
            "writing": {"rank_score": 82 + index, "sections": 5},
            "n": index,
        }

    monkeypatch.setattr(geo_depth, "compose", run)
    result = await geo_depth.choose(
        (
            [],
            [],
            2000,
            {},
            {"compare": True},
            [],
            "",
            None,
            ({}, saved.append, 1),
            None,
        ),
        "geo-qwen:7b",
        {},
        lambda r: ("标题", "文字" + str(r["n"]), {}),
        float("inf"),
    )
    assert not saved and len(calls) == 3
    assert result["writing"]["comparison"]["tail_retry"]
    assert result["writing"]["comparison"]["selected"] == 2
    assert [c["content"] for c in result["_candidates"]] == ["文字0", "文字2"]


@pytest.mark.asyncio
async def test_repair_proposal_rechecks_filler(monkeypatch):
    from backend.services import geo_chapters

    async def stub(port, body):
        assert "修复目标" in body["messages"][0]["content"]
        return {"p0": "综上所述核对时间与交接记录十分有用。"}, "", 1

    monkeypatch.setattr(geo_chapters.local_draft, "_chat", stub)
    with pytest.raises(ValueError):
        await geo_chapters.propose(
            "repair",
            "时间",
            "请先核对具体的预约时间和交接记录。",
            ["展馆周末开放。"],
            {},
            [],
        )
