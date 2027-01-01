import base64
import json
import random
from io import BytesIO
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
from fastapi import HTTPException, Response

from backend.models.geo_trusted_models import GEOSharedItem
from backend.routers import geo_editor
from backend.services import geo_copydesk, geo_depth, geo_documents, geo_writing
from backend.services.sampling.adapters import local_draft
from backend.tests.services import test_phase9_studio as f

db, site, monthly, manuscript = f.db, f.site, f.monthly, f.manuscript
PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="


def test_scoped_library(site, db):
    client, root, org = site
    url = root + "/studio/library"
    item = {"kind": "topic", "label": "写作要求", "body": "条件分析"}
    private = client.post(url, json=item).json()["data"]
    assert client.post(url, json=item).status_code == 409
    assert client.post(url, json=dict(item, scope="team")).status_code == 200
    assert client.post(url, json=dict(item, scope="other")).status_code == 422
    assert {r["scope"] for r in client.get(url).json()["data"]} == {"team", "project"}
    entry = db.get(GEOSharedItem, private)
    ctx = {
        "org_id": org.id,
        "campaign_id": entry.project_id + 1,
        "user_id": entry.user_id,
    }
    assert [r["scope"] for r in geo_editor.library(Response(), ctx, db).data] == [
        "team"
    ]
    with pytest.raises(HTTPException) as err:
        geo_editor.remove(private, ctx, db)
    assert err.value.status_code == 404
    assert geo_editor.library(Response(), dict(ctx, org_id=org.id + 1), db).data == []


def test_other_project_cover_is_not_selectable(site, db, manuscript):
    client, root, _ = site
    _, _, review, vid = manuscript
    cover = client.post(
        root + "/studio/library", json={"kind": "image", "body": PNG, "label": "封面"}
    ).json()["data"]
    db.get(GEOSharedItem, cover).project_id += 1
    db.commit()
    data = {
        "action": "save",
        "version_id": vid,
        "title": "定稿",
        "content": f.FACT,
        "edition": {"cover_id": cover},
    }
    assert client.post(review, json=data).status_code == 409


def test_named_feedback(db, manuscript):
    client, root, review, vid = manuscript
    f.approve(client, review, vid)
    f.send(client, root, vid)
    user = f.User(username="annotator", password_hash="hash", is_active="true")
    db.add(user)
    db.commit()
    other = f.client_for(db, user.id)
    ticket = client.get(root + "/workspace").json()["data"]["receipts"][0]
    grant = {"username": user.username, "role": "reader", "ticket_id": ticket["id"]}
    seat = client.post(root + "/seats", json=grant).json()["data"]
    path = f.SPACE + "/" + str(seat)
    url = path + "/annotations"
    data = {"item": 0, "line": 1, "message": "请确认原文"}
    assert other.post(url, json=data).status_code == 403
    assert (
        client.post(root + "/seats", json=dict(grant, role="approver")).status_code
        == 200
    )
    assert other.post(url, json=dict(data, item=1)).status_code == 422
    assert other.post(url, json=dict(data, line=9)).status_code == 422
    assert other.post(url, json=dict(data, message=" ")).status_code == 422
    result = other.post(url, json=data).json()["data"]
    assert result["quote"] == f.FACT
    assert other.post(url, json=data).json()["data"] == result
    assert len(client.get(root + "/workspace").json()["data"]["annotations"]) == 1
    reply = root + f"/annotations/{result['id']}/reply"
    assert client.post(reply, json={"message": "已复核"}).status_code == 200
    assert client.post(reply, json={"message": "不同回复"}).status_code == 409
    doc = other.get(path).json()["data"]
    assert doc["decision"] == "pending" and doc["annotations"][0]["answer"] == "已复核"
    assert "请确认原文" not in other.get(path + "/file/md").text
    assert (
        other.post(
            path + "/decision", json={"decision": "accepted", "rating": 5}
        ).status_code
        == 200
    )
    assert other.post(url, json=data).status_code == 409
    assert client.delete(root + "/seats/" + str(seat)).status_code == 200
    assert other.get(path).status_code == 404
    assert other.post(url, json=data).status_code == 404


def test_cover_exports():
    item = {
        "title": "项目",
        "content": "第一章：核对\n正文",
        "structure": {},
        "edition": {"cover": {"alt": "封面甲", "png": PNG}},
    }
    doc = {
        "label": "批准交付",
        "publisher": "",
        "items": [item, dict(item, edition={}), item],
    }
    with ZipFile(BytesIO(geo_documents.download(doc, "docx").body)) as z:
        assert z.read("word/media/cover1.png") == base64.b64decode(PNG)
        assert len(ElementTree.fromstring(z.read("word/_rels/document.xml.rels"))) == 2
        root = ElementTree.fromstring(z.read("word/document.xml"))
        assert len(root.findall(".//{*}drawing")) == 2
        assert len(root.findall(".//{*}br")) == 2
    pdf = geo_documents.download(doc, "pdf").body
    assert pdf.startswith(b"%PDF") and b"/Subtype /Image" in pdf
    md = geo_documents.download(doc, "md").body.decode()
    assert "封面说明：封面甲" in md and PNG not in md


def test_project_rules(site):
    client, root, _ = site
    url = root + "/studio/publication"
    rules = {"cadence": "analysis", "preferred": ["交接"], "avoid": ["免费"]}
    assert client.put(url, json={"rules": rules}).status_code == 200
    saved = client.get(url).json()["data"]["rules"]
    assert saved["preferred"] == ["交接"] and saved["cadence"] == "analysis"
    assert (
        client.put(url, json={"rules": dict(rules, preferred=["免费试用"])}).status_code
        == 422
    )
    assert (
        client.put(url, json={"rules": dict(rules, cadence="other")}).status_code == 422
    )
    report = {}
    geo_writing.audit(report, "检查", [], {"editorial_rules": rules})
    assert "交接" in str(report["semantic_review"]["uncertain"])
    assert not report["semantic_review"]["conflicts"]


def test_quality_review_only_on_prose():
    sentence = "核对交接材料和文档的标题与正文并确认接收人签收信息。"
    assert geo_copydesk.similar(
        geo_copydesk.fingerprint(sentence + "另"), [geo_copydesk.fingerprint(sentence)]
    )
    assert not geo_copydesk.similar(geo_copydesk.fingerprint("短句"), [])
    assert geo_copydesk.notes(sentence * 2 + "值得一提的是这里有套话。")
    claim = "系统保存操作记录。"

    def check(extra):
        report = {"scores": {"consistency": 100}}
        geo_writing.audit(
            report,
            "标题\n" + claim + "\n" + "审阅" * 1020 + extra,
            [],
            {"depth": 2000, "facts": [{"text": claim}]},
        )
        return report["semantic_review"]

    assert not check("。")["conflicts"]
    assert check("。系统生成名单。")["conflicts"]
    assert not check("。系统生成名单？")["conflicts"]


@pytest.mark.asyncio
@pytest.mark.parametrize("industry", geo_copydesk.LENSES)
async def test_industry_brief_and_bounded_repair(monkeypatch, industry):
    rng = random.Random(515)
    captured = []

    async def fake(port, body):
        fields = body["format"]["properties"]
        captured.append(body["messages"][0]["content"])
        if "title" in fields:
            return (
                dict(
                    title="核对条件",
                    subject="测试",
                    first=1,
                    second=2,
                    **{f"part{i}": "自动创建账号" for i in range(5)},
                ),
                "",
                1,
            )
        return (
            {
                k: "".join(
                    "".join(chr(rng.randrange(0x4E00, 0x6500)) for _ in range(25))
                    + "。"
                    for _ in range(5)
                )
                for k in fields
            },
            "",
            1,
        )

    monkeypatch.setattr(local_draft, "_chat", fake)
    out = await geo_depth.compose(
        [{"content": q, "source_ids": [1]} for q in ("原文一。", "原文二。")],
        [],
        2000,
        {},
        {"cadence": "brief"},
        [],
        "",
        None,
        industry=industry,
    )
    assert all(geo_copydesk.LENSES[industry] in prompt for prompt in captured)
    assert out["writing"]["repaired"] == 5 and len(set(out["writing"]["outline"])) == 5
    assert json.loads(out["text"])["content"].startswith(
        "原文依据\n\n原文一。\n\n原文二。"
    )


def test_heading_numbers_do_not_eat_the_first_glyph():
    assert geo_depth.clean_heading("一线执行者需记录事项") == "一线执行者需记录事项"
    assert geo_depth.clean_heading("第三章：二手设备的验收") == "二手设备的验收"
    assert geo_depth.clean_heading("二、课程安排") == "课程安排"


@pytest.mark.asyncio
async def test_partial_chapter_requests_only_missing_space(monkeypatch):
    rng = random.Random(15)
    sizes = []

    async def fake(port, body):
        fields = body["format"]["properties"]
        if "title" in fields:
            return (
                dict(
                    title="核查要点",
                    subject="服务",
                    first=1,
                    second=2,
                    **{f"part{i}": "核对" + chr(0x4E10 + i) for i in range(5)},
                ),
                "",
                1,
            )
        sizes.append(len(fields))
        # A full first call returns 364 usable characters plus paragraph breaks.
        return (
            {
                k: "".join(
                    "".join(chr(rng.randrange(0x4E00, 0x6500)) for _ in range(25))
                    + "。"
                    for _ in range(2)
                )
                for k in fields
            },
            "",
            1,
        )

    monkeypatch.setattr(local_draft, "_chat", fake)
    result = await geo_depth.compose(
        [{"content": q, "source_ids": [1]} for q in ("资料甲。", "资料乙。")],
        [],
        2000,
        {},
        {},
        [],
        "",
        None,
    )
    assert sizes[0] == 7 and 3 <= sizes[1] < 7
    assert sum(sizes) < 7 * len(sizes)
    assert len(json.loads(result["text"])["content"]) >= 2000
