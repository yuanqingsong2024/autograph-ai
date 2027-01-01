import json
from io import BytesIO
from zipfile import ZipFile

import pytest

from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOGenerationJob,
    GEOHandoff,
)
from backend.services import geo_copydesk
from backend.services.sampling.adapters import local_draft
from backend.tests.services import test_phase6_delivery as g
from backend.tests.services import test_phase9_studio as f
from backend.tests.services import test_phase13_editor as deep
from backend.tests.services.test_phase11_production import PROSE

db, site, monthly, manuscript, deep_case = (
    f.db,
    f.site,
    f.monthly,
    f.manuscript,
    deep.deep_case,
)


def ok(result):
    assert result.is_success, result.text[:320]
    return result.json()["data"]


@pytest.fixture
def pair(db, site):
    client, root, _ = site
    bid = ok(client.post(root + "/batches", json=f.batch(db)))["id"]

    class Writer:
        async def generate_text(self, *args, **kwargs):
            return {
                "text": json.dumps(
                    {
                        "title": "旧稿",
                        "entities": ["W品牌"],
                        "content": f.FACT,
                        "faq": [{"question": "提供什么服务？", "answer": f.FACT}],
                    }
                )
            }

    pins = []
    for job in db.query(GEOGenerationJob).order_by(GEOGenerationJob.id):
        g.worker._process_job(
            db,
            g.GEOGenerationJobService(db),
            job,
            "test",
            adapter=g.ModelManagerGenerationAdapter(Writer()),
        )
        assert job.status == "succeeded", job.error_message
        pins.append({"job": job.id, "version": job.asset_version_id})
    assert len(pins) == 2
    return client, root + f"/batches/{bid}", pins


def test_multiple_review_and_archive(pair):
    client, root, items = pair
    cmd = {"items": items, "action": "save", "prefix": "校订"}
    url = root + "/bulk"
    rows = ok(client.post(url, json=cmd))["preview"]
    assert len(rows) == 2 and all(r["title"].startswith("校订") for r in rows)
    assert all(r["revision"] == 1 for r in ok(client.get(root))["items"])

    def apply(**kw):
        return client.post(url, json=dict(kw, apply=True))

    assert apply(action="submit", items=items * 2).status_code == 422
    edited = ok(apply(**cmd))["batch"]["items"]
    assert all(i["revision"] == 2 for i in edited)
    assert apply(action="submit", items=items).status_code == 409
    pins = [{"job": i["id"], "version": i["version_id"]} for i in edited]
    ok(apply(items=pins, action="submit"))
    assert apply(items=pins, action="approve", reason=" ").status_code == 422
    pack = {"items": pins, "formats": ["md", "docx", "pdf"]}
    assert client.post(root + "/archive", json=pack).status_code == 409
    result = ok(apply(items=pins, action="approve", reason="核对通过"))
    assert all(i["approval"] == "approved" for i in result["batch"]["items"])
    assert apply(items=pins, action="reject", reason="重复处理").status_code == 409
    res = client.post(root + "/archive", json=pack)
    assert res.status_code == 200 and res.headers["cache-control"] == "no-store"
    with ZipFile(BytesIO(res.content)) as files:
        assert len(files.namelist()) == 6 and not files.testzip()
        for name in files.namelist():
            if name.endswith(".md"):
                assert "校订" in files.read(name).decode()


def test_second_quality_failure_rolls_back_first(pair, db):
    client, root, items = pair
    before = db.query(GEOAssetVersion).count()
    v = db.get(GEOAssetVersion, items[-1]["version"])
    report = v.quality_report
    fields = {**report["structured_fields"], "editorial_rules": {"avoid": ["校订"]}}
    v.quality_report = {**report, "structured_fields": fields}
    db.commit()
    res = client.post(
        root + "/bulk",
        json={"items": items, "action": "save", "prefix": "校订", "apply": True},
    )
    assert res.status_code == 409 and f"#{items[-1]['job']}" in res.text, res.text[:256]
    db.expire_all()
    assert db.query(GEOAssetVersion).count() == before
    assert all(r["revision"] == 1 for r in ok(client.get(root))["items"])


def test_pinned_replacement(manuscript, db):
    client, root, review, vid = manuscript
    saved = ok(
        client.post(
            review,
            json={
                "version_id": vid,
                "title": "试用",
                "content": f.FACT + "\n" + PROSE,
                "action": "save",
            },
        )
    )["items"][0]
    pin = {"job": saved["id"], "version": saved["version_id"]}

    def replace(find, replacement):
        return client.post(
            root + "/bulk",
            json={
                "items": [pin],
                "action": "save",
                "apply": True,
                "find": find,
                "replacement": replacement,
            },
        )

    assert replace("内容创作", "模型").status_code == 422
    assert replace("没找到", "").status_code == 422
    row = ok(replace("如何更好地", "怎样"))["batch"]["items"][0]
    assert "怎样规划" in row["draft"] and f.FACT in row["draft"]


def test_project_templates(site):
    c, root, _ = site
    url = root + "/studio"
    voice = {"tone": "expert", "audience": "团队", "terms": ["服务"]}
    ok(c.put(url + "/voice", json=voice))
    ok(
        c.put(
            url + "/publication",
            json={"rules": {"preferred": ["采购"], "guidance": "简明"}},
        )
    )
    path = url + "/presets"
    record = ok(c.post(path, json={"label": "评估"}))
    assert c.post(path, json={"label": "评估"}).status_code == 409
    ok(c.put(url + "/voice", json={"tone": "neutral"}))
    key = path + "/" + record["id"]
    ok(c.put(url + "/publication", json={"rules": {"avoid": ["采购"]}}))
    assert c.post(key + "/apply").status_code == 409
    ok(c.put(url + "/publication", json={"rules": {"avoid": ["第一"]}}))
    ok(c.post(key + "/apply"))
    assert ok(c.get(url))["voice"]["tone"] == "expert"
    rules = ok(c.get(url + "/publication"))["rules"]
    assert rules["avoid"] == ["第一"] and rules["preferred"] == ["采购"]
    ok(c.delete(key))
    assert c.post(key + "/apply").status_code == 404


def test_example_is_approved_and_no_full_text(site, manuscript):
    client, root, review, vid = manuscript
    row = ok(
        client.post(
            review,
            json={
                "action": "save",
                "version_id": vid,
                "title": "试用准备",
                "content": f.FACT + "\n" + PROSE,
            },
        )
    )["items"][0]
    ref = {
        "batch": int(root.split("/")[-1]),
        "job": row["id"],
        "version": row["version_id"],
    }
    url = site[1] + "/studio"
    assert client.post(url + "/examples", json=ref).status_code == 409
    f.approve(client, review, ref["version"])
    item = ok(client.post(url + "/examples", json=ref))
    assert client.post(url + "/examples", json=ref).status_code == 409
    assert PROSE not in str(ok(client.get(url + "/presets")))
    ok(client.post(url + "/presets/" + item["id"] + "/apply"))
    assert ok(client.get(site[1] + "/rhythm"))["questions"]


def test_board_progress(site, db, manuscript):
    client, root, review, vid = manuscript
    f.approve(client, review, vid)
    f.send(client, root, vid)
    user = f.User(username="new_reader", password_hash="hash", is_active="true")
    db.add(user)
    db.commit()
    other = f.client_for(db, user.id)
    ticket = db.query(GEOHandoff).one()
    seat = ok(
        client.post(
            root + "/seats",
            json={
                "username": user.username,
                "ticket_id": ticket.id,
                "role": "approver",
            },
        )
    )
    note = ok(
        other.post(
            f.SPACE + f"/{seat}/annotations",
            json={"item": 0, "line": 1, "message": "核对"},
        )
    )

    def current():
        row = ok(client.get(site[1] + "/studio/review-board"))[0]
        assert "digest" not in row and "versions" not in row
        return row

    assert current()["unanswered"] == 1
    ok(
        client.post(
            root + f"/annotations/{note['id']}/reply", json={"message": "已确认"}
        )
    )
    assert current()["unanswered"] == 0
    ticket.expires = 1
    db.commit()
    assert current()["state"] == "expired"


@pytest.mark.parametrize(
    "left,right",
    [("支持导出PDF", "不支持导出PDF"), ("最多支持12个席位", "最多支持20个席位")],
)
def test_continuity(left, right):
    body = "第一章：说明\n云页协作区" + left + "。\n第二章：实施\n"
    assert geo_copydesk.continuity(body + "云页协作区" + right + "。")[0]
    for text in (
        "另一个产品" + right + "。",
        "如果云页协作区" + right + "？",
        "云页协作区" + left + "。",
    ):
        assert not geo_copydesk.continuity(body + text)[0]


def test_overlap():
    assert geo_copydesk.continuity(
        "第一章：说明\n" + PROSE + "\n第二章：实施\n" + PROSE
    )[1]


@pytest.mark.parametrize("persistent", [False, True])
def test_bounded_recovery(db, deep_case, monkeypatch, persistent):
    job, path = deep.create(db, deep_case)
    orig = local_draft._chat
    calls = []

    async def chat(port, body):
        calls.append(body)
        if len(calls) == 1 or persistent:
            raise TimeoutError
        return await orig(port, body)

    monkeypatch.setattr(local_draft, "_chat", chat)
    deep.process(db, job)
    assert calls[0] == calls[1]
    if persistent:
        assert len(calls) == 2 and job.status == "failed"
    else:
        row = ok(deep_case[0].get(path))["items"][0]
        assert row["writing"]["recoveries"] == 1 and job.status == "succeeded"


def test_buffer_and_assignment_block_bulk(site, db, manuscript):
    from backend.models.organization_models import OrganizationMember

    client, root, review, vid = manuscript
    job = db.query(GEOGenerationJob).one()
    body = {
        "version_id": vid,
        "serial": 0,
        "edition": {},
        "title": "暂存",
        "content": f.FACT,
    }
    buffer = review.replace("/review", "/editor/buffer")
    serial = ok(client.put(buffer, json=body))
    cmd = {
        "action": "submit",
        "items": [{"job": job.id, "version": vid}],
        "apply": True,
    }
    assert client.post(root + "/bulk", json=cmd).status_code == 409
    ok(client.delete(buffer, params={"version_id": vid, "serial": serial}))
    ok(client.post(root + "/bulk", json=cmd))
    user = f.User(username="assigned", password_hash="test")
    db.add(user)
    db.flush()
    db.add(
        OrganizationMember(user_id=user.id, organization_id=site[2].id, role="member")
    )
    db.commit()
    ok(
        client.post(
            review.replace("/review", "/collaborate"),
            json={"action": "assign", "version_id": vid, "reviewer_id": user.id},
        )
    )
    for name in ("approve", "reject"):
        assert (
            client.post(
                root + "/bulk", json=dict(cmd, action=name, reason="评审")
            ).status_code
            == 409
        )
    assert ok(client.get(root))["items"][0]["approval"] == "pending_review"


def test_bulk_rejection_creates_new_drafts(pair):
    c, root, items = pair
    url = root + "/bulk"
    ok(c.post(url, json={"action": "submit", "items": items, "apply": True}))
    result = ok(
        c.post(
            url,
            json={
                "action": "reject",
                "items": items,
                "reason": "请订正",
                "apply": True,
            },
        )
    )["batch"]["items"]
    assert len(result) == 2 and all(
        row["approval"] == "draft" and row["revision"] == 2 for row in result
    )
    assert c.post(url, json={"action": "submit", "items": items}).status_code == 409


def test_compare_records_all_failures_and_restores_model(monkeypatch, capsys):
    import os
    import sys

    from backend.scripts import geo_industry_soak as soak

    monkeypatch.delenv("GEO_GENERATION_MODE", raising=False)
    monkeypatch.setenv("GEO_LOCAL_STYLE", "briefing")
    monkeypatch.setenv("GEO_DEEP_MODEL", "geo-qwen:14b")
    monkeypatch.setattr(sys, "argv", ["soak", "--compare"])

    def fake(i, n):
        return {
            "model": os.environ["GEO_DEEP_MODEL"],
            "case": i,
            "target": n,
            "passed": bool(i),
        }

    monkeypatch.setattr(soak, "run", fake)
    assert soak.main() == 1
    assert "GEO_GENERATION_MODE" not in os.environ
    assert os.environ["GEO_LOCAL_STYLE"] == "briefing"
    assert os.environ["GEO_DEEP_MODEL"] == "geo-qwen:14b"
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [(r["model"], r["case"], r["target"]) for r in rows] == [
        (m, i, n)
        for m in ("geo-qwen:7b", "geo-qwen:14b")
        for i, n in ((0, 3500), (1, 5000))
    ]


def test_reordered_topics_are_hints_not_blocking_claims():
    text = "第一章：如何核实泵的实际工况与额定参数是否一致？\n请去现场核实。\n第二章：如何区分额定参数与实际工况中的差异？\n请记录测量结果。"
    conflicts, hints = geo_copydesk.continuity(text)
    assert not conflicts and len(hints) == 1 and "第一章与第二章" in hints[0]
