import random
import time
from io import BytesIO
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from backend.models.db_models import Notification, User
from backend.models.geo_trusted_models import (
    GEOGenerationJob,
    GEOKnowledgeBase,
    GEOKnowledgeRevision,
)
from backend.models.organization_models import OrganizationMember
from backend.services import geo_depth, geo_sources
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.geo_summary import report
from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter
from backend.tests.services import test_phase6_delivery as fixtures
from backend.tests.services.test_geo_retention import client_for
from backend.tests.services.test_phase7_workspace import INBOX

db, site, monthly, manuscript = (
    fixtures.db,
    fixtures.site,
    fixtures.monthly,
    fixtures.manuscript,
)


def word(text):
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        z.writestr(
            "word/document.xml",
            f'<w:document xmlns:w="urn:test"><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>',
        )
    return buf.getvalue()


def test_documents(site, db):
    from openpyxl import Workbook
    from reportlab.pdfgen.canvas import Canvas

    client, root, _ = site
    path = (
        root
        + "/studio/knowledge/"
        + str(db.query(GEOKnowledgeBase).one().id)
        + "/documents"
    )
    book = Workbook()
    book.active.append(["样本", "材料"])
    x = BytesIO()
    book.save(x)
    pdf = BytesIO()
    canvas = Canvas(pdf)
    canvas.drawString(50, 100, "Demo text")
    canvas.save()
    files = [
        ("files", ("a.docx", word("内部测试资料"))),
        ("files", ("b.xlsx", x.getvalue())),
        ("files", ("c.pdf", pdf.getvalue())),
    ]
    before = db.query(GEOKnowledgeRevision).count()
    assert (
        client.post(
            path, files=[*files, ("files", ("bad.docx", b"broken"))]
        ).status_code
        == 422
    )
    assert db.query(GEOKnowledgeRevision).count() == before
    res = client.post(path, files=files)
    assert res.status_code == 200, res.text
    ids = res.json()["data"]["drafts"]
    assert len(ids) == 3
    assert {db.get(GEOKnowledgeRevision, i).content for i in ids} == {
        "内部测试资料",
        "样本｜材料",
        "Demo text",
    }
    assert all(db.get(GEOKnowledgeRevision, i).review_status == "draft" for i in ids)
    assert client.post(path, files=files).json()["data"] == {"drafts": [], "skipped": 3}
    assert (
        client.post(
            path.replace("/1/documents", "/99/documents"), files=files
        ).status_code
        == 404
    )
    book.active.append(["=1+1"])
    x = BytesIO()
    book.save(x)
    with pytest.raises(ValueError):
        geo_sources.prepare([("a.xlsx", x.getvalue())])


def test_move_plan(site, db):
    client, root, _ = site
    base = root + "/studio/plans"
    due = int(time.time()) + 3600
    res = client.post(
        base, json={"recipe": fixtures.batch(db), "days": 7, "runs": 3, "due": due}
    )
    path = base + "/" + str(res.json()["data"]["id"]) + "/move"
    change = {"previous": due, "due": due + 3600}
    assert client.post(path, json=dict(change, due=1)).status_code == 422
    moved = client.post(path, json=change).json()["data"]
    assert moved["due"] == due + 3600 and moved["remaining"] == 3
    assert client.post(path, json=change).status_code == 409
    assert not db.query(GEOGenerationJob).count()


def test_rules(site, db, monkeypatch):
    monkeypatch.delenv("GEO_GENERATION_MODE", raising=False)
    client, root, _ = site
    path = root + "/studio/publication"
    body = fixtures.batch(db)
    saved = client.get(path).json()["data"]
    assert not saved["offline"]
    assert (
        client.post(root + "/batches", json=dict(body, depth=2000)).status_code == 422
    )
    rules = {
        "guidance": "先核实条件",
        "snapshot": body["knowledge_snapshot_id"],
        "avoid": ["包过"],
    }
    layout = {
        "accent": "#234567",
        "headline": "<b>品牌交付</b>",
        "order": "catalog",
        "compact": True,
    }
    assert client.put(path, json={"rules": rules, "layout": layout}).status_code == 200
    assert client.get(path).json()["data"]["rules"] == rules
    assert (
        client.put(
            path, json={"rules": rules, "layout": dict(layout, accent="bad")}
        ).status_code
        == 422
    )
    html = report(
        {"label": "标题", "items": []},
        SimpleNamespace(created=100, state="pending"),
        None,
        layout=layout,
    ).body.decode()
    assert (
        "#234567" in html
        and "&lt;b&gt;" in html
        and html.index("交付目录") < html.index("<main>")
    )
    monkeypatch.setenv("GEO_GENERATION_MODE", "ollama")
    assert client.get(path).json()["data"]["offline"]
    assert (
        client.post(root + "/batches", json=dict(body, depth=2000)).status_code == 422
    )
    assert client.post(root + "/batches", json=body).status_code == 202
    job = db.query(GEOGenerationJob).filter_by(generation_type="article").one()
    assert job.input_params["_rules"] == rules


def test_notices(site, db, manuscript):
    client, _, url, vid = manuscript
    user = User(username="collaborator", password_hash="test")
    db.add(user)
    db.flush()
    db.add(
        OrganizationMember(user_id=user.id, organization_id=site[2].id, role="member")
    )
    db.commit()
    owner = db.query(GEOGenerationJob).one().user_id
    assert (
        client.post(url, json={"action": "submit", "version_id": vid}).status_code
        == 200
    )
    for _ in range(2):
        assert (
            client.post(
                url.replace("/review", "/collaborate"),
                json={"action": "assign", "version_id": vid, "reviewer_id": user.id},
            ).status_code
            == 200
        )
    notices = db.query(Notification).filter_by(type="geo_review")
    assert notices.filter_by(user_id=user.id).count() == 1
    editor = client_for(db, user.id)
    for action in ["comment", "approve"]:
        res = editor.post(
            INBOX + "/" + str(vid), json={"action": action, "message": "内部意见"}
        )
        assert res.status_code == 200, res.text
    assert notices.filter_by(user_id=owner).count() == 2
    assert all("内部意见" not in notice.content for notice in notices)


@pytest.mark.parametrize("target,chapters", [(2000, 5), (3500, 7), (5000, 10)])
def test_deep(monkeypatch, target, chapters):
    from backend.services.sampling.adapters import local_draft

    monkeypatch.setenv("GEO_GENERATION_MODE", "ollama")
    rng = random.Random(111)

    def para():
        return "".join(chr(rng.randrange(0x4E00, 0x6600)) for _ in range(27)) + "。"

    similar = "".join(para() for _ in range(40))
    calls = []

    async def chat(port, body):
        calls.append(body)
        fields = body["format"]["properties"]
        if len(calls) == 1:
            return (
                dict(
                    title="评估方法",
                    subject="项目",
                    first=1,
                    second=2,
                    **{
                        f"part{i}": "如何核实" + chr(0x7530 + i)
                        for i in range(chapters)
                    },
                ),
                "",
                7,
            )
        if len(calls) == 2:
            return (
                {k: similar[j * 112 : j * 112 + 112] for j, k in enumerate(fields)},
                "",
                8,
            )
        return {k: "".join(para() for _ in range(4)) for k in fields}, "", 10

    monkeypatch.setattr(local_draft, "_chat", chat)
    facts = [
        {"entry_type": "brand_fact", "revision_id": i, "source_ids": [i], "content": q}
        for i, q in enumerate(["资料甲。", "资料乙。"], 1)
    ]
    snap = SimpleNamespace(
        snapshot_hash="synthetic", member_manifest={"members": facts}
    )
    params = {
        "questions": ["如何核实？"],
        "depth": target,
        "_history": [geo_depth.fragments(similar)],
    }
    draft = ModelManagerGenerationAdapter().generate("article", snap, [1], params)
    writing = draft["metadata"]["writing"]
    assert writing["sections"] == chapters and writing["rewrites"] >= 1
    assert 2000 <= len(draft["content"]) <= 5000
    assert draft["structured_fields"]["previous_overlap"] < 25
    gate = GEOQualityGateService()
    assert gate.evaluate(snap, draft, "article")["overall_passed"]
    draft["structured_fields"]["editorial_rules"] = {"avoid": ["评估方法"]}
    assert not gate.evaluate(snap, draft, "article")["overall_passed"]
    draft["structured_fields"].pop("editorial_rules")
    draft["content"] += "点击菜单设置用户权限。"
    assert not gate.evaluate(snap, draft, "article")["overall_passed"]


def test_local_slots(monkeypatch, tmp_path):
    monkeypatch.setattr(geo_depth, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setenv("GEO_LOCAL_SLOTS", "1")
    with geo_depth.capacity() as first, geo_depth.capacity() as second:
        assert first and not second
    with geo_depth.capacity() as third:
        assert third
    monkeypatch.setenv("GEO_LOCAL_SLOTS", "10")
    with pytest.raises(ValueError):
        geo_depth.limits()


def test_final_copy_preserves_sources_and_trims_broken_heading():
    from backend.services.geo_depth import advisory, finish

    assert not advisory("请点击按钮。")
    quotes = ["云页协作区无法导出。", "云页协作区允许用户提问。"]
    heading = "云页面协作区如何核实（未完成"
    header = "原文依据\n\n" + "\n\n".join(quotes) + "\n\n"
    body = (
        header
        + "第一章："
        + heading
        + "\n\n如果无法导出请切换账号。"
        + "核实" * 1000
        + "。"
    )
    writing = {"steps": [], "sections": 1, "outline": [heading], "target": 2000}
    title, article, entities = finish(
        heading, body, ["云页面协作区"], writing, quotes, ["云页协作区如何核实？"]
    )
    assert article.startswith(header + "第一章：云页协作区如何核实\n")
    assert title == "云页协作区如何核实" and writing["outline"] == [title]
    assert "切换账号" not in article and entities == ["云页协作区"]


@pytest.fixture
def deep_case(site, monthly, db, monkeypatch):
    from backend.services.sampling.adapters import local_draft

    monkeypatch.setenv("GEO_GENERATION_MODE", "ollama")
    from backend.schemas.geo_trusted import KnowledgeEntryCreate, RevisionCreate
    from backend.services.geo_generation_snapshot import generation_snapshot
    from backend.services.geo_knowledge_service import GEOKnowledgeService

    client, root, _ = site
    body = {**fixtures.batch(db), "depth": 2000, "types": ["article"]}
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

    assert (
        client.put(
            root + "/studio/publication",
            json={"rules": {"snapshot": snapshot.id, "guidance": "面向新用户"}},
        ).status_code
        == 200
    )
    rng = random.Random(21)

    async def reply(port, payload):
        prompt = payload["messages"][0]["content"]
        assert "面向新用户" in prompt
        keys = payload["format"]["properties"]
        if "first" in keys:
            return (
                {
                    "first": 1,
                    "second": 2,
                    "title": "评估建议",
                    "subject": "W品牌",
                    **{
                        f"part{i}": head
                        for i, head in enumerate(
                            ["前提", "场景", "核实", "比较", "复盘"]
                        )
                    },
                },
                "",
                12,
            )
        return (
            {
                k: "".join(
                    "".join(chr(rng.randrange(0x4E00, 0x6600)) for _ in range(27))
                    + "。"
                    for _ in range(4)
                )
                for k in keys
            },
            "",
            16,
        )

    monkeypatch.setattr(local_draft, "_chat", reply)
    return client,root,body


def test_deep_batch_worker_and_revision(deep_case, db):
    client, root, body = deep_case
    for round_no in (1, 2):
        body["request_id"] = f"deep-check-{round_no}"
        created = client.post(root + "/batches", json=body)
        assert created.status_code == 202, created.text
        job = db.query(GEOGenerationJob).order_by(GEOGenerationJob.id.desc()).first()
        assert len(geo_depth.corpus(db, job)) == round_no - 1
        fixtures.worker._process_job(
            db,
            fixtures.GEOGenerationJobService(db),
            job,
            "local",
            adapter=ModelManagerGenerationAdapter(),
        )
        detail = root + "/batches/" + str(created.json()["data"]["id"])
        row = client.get(detail).json()["data"]["items"][0]
        assert row["quality_passed"] and row["writing"]["sections"] == 5, row
        for action in ("submit", "approve"):
            res = client.post(
                detail + f"/jobs/{job.id}/review",
                json={
                    "action": action,
                    "version_id": job.asset_version_id,
                    "reason": "已核对",
                },
            )
            assert res.status_code == 200, res.text
