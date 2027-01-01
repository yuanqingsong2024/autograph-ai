import base64
import json
from io import BytesIO

import pytest
from fastapi import HTTPException, Response
from PIL import Image

from backend.routers import geo_editor
from backend.scripts.geo_sector_report import SAMPLES, summarize
from backend.services import geo_depth, geo_documents, geo_summary
from backend.services.sampling.adapters import local_draft
from backend.tests.services import test_phase12_publication as f

db, site, monthly, manuscript = f.db, f.site, f.monthly, f.manuscript


def bundle(manuscript):
    client, _, review, v = manuscript
    return (
        client,
        review.replace("/review", "/editor"),
        {"version_id": v, "content": f.fixtures.FACT, "title": "草稿"},
    )


def test_recovery_and_restore(manuscript):
    c, p, body = bundle(manuscript)
    draft = dict(body, serial=0, edition={"keywords": ["草稿"]})
    assert c.put(p + "/buffer", json=draft).json()["data"] == 1
    assert c.put(p + "/buffer", json=draft).status_code == 409
    vid = body["version_id"]
    assert (
        c.get(p, params={"version_id": vid}).json()["data"]["recovery"]["title"]
        == "草稿"
    )
    assert (
        c.delete(p + "/buffer", params={"version_id": vid, "serial": 2}).status_code
        == 409
    )
    assert (
        c.delete(p + "/buffer", params={"version_id": vid, "serial": 1}).status_code
        == 200
    )
    assert c.put(p + "/buffer", json=draft).status_code == 200
    review = p.replace("/editor", "/review")
    saved = c.post(review, json=dict(body, action="save", title="新标题"))
    new = saved.json()["data"]["items"][0]["version_id"]
    assert c.put(p + "/buffer", json=draft).status_code == 409
    data = c.get(p, params={"version_id": new}).json()["data"]
    assert not data["recovery"] and data["history"][0]["id"] == vid
    assert c.get(p + f"/history/{new}", params={"version_id": new}).status_code == 404
    old = c.get(p + f"/history/{vid}", params={"version_id": new}).json()["data"]
    assert old["title"] == "旧稿"
    restored = c.post(review, json={**old, "version_id": new, "action": "save"})
    assert restored.json()["data"]["items"][0]["revision"] == 3


def test_paragraphs(manuscript):
    c, p, body = bundle(manuscript)
    r = c.post(
        p + "/proof",
        json=dict(
            body,
            content=body["content"] + "\n\n核对用户日志。\n价格为999元。\n不做断言。",
        ),
    )
    rows = r.json()["data"]
    assert [r["line"] for r in rows] == [1, 3, 4, 5]
    assert rows[0]["status"] == "quoted" and rows[0]["refs"][0]["sources"]
    assert rows[1]["status"] == "check" and rows[2]["flags"]
    assert rows[-1]["status"] == "unbound"


def test_shared_assets_and_approved_projection(site, manuscript):
    c, root, _ = site
    _, detail, review, v = manuscript
    url = root + "/studio/library"
    topic = {"kind": "topic", "label": "主题", "body": "团队选题"}
    assert c.post(url, json=topic).status_code == 200
    assert c.post(url, json=topic).status_code == 409
    assert c.post(url, json=dict(topic, kind="image")).status_code == 422
    out = BytesIO()
    Image.new("RGB", (12, 12), "blue").save(out, "PNG")
    data = base64.b64encode(out.getvalue()).decode()
    cover = c.post(url, json={"label": "封面", "kind": "image", "body": data}).json()[
        "data"
    ]
    assert len(c.get(url).json()["data"]) == 2
    edition = {
        "summary": "测试稿件",
        "keywords": ["写作"],
        "cover_id": cover,
        "channels": {"qa": "问答\n" + f.fixtures.FACT},
    }
    res = c.post(
        review,
        json={
            "version_id": v,
            "action": "save",
            "title": "新版",
            "content": f.fixtures.FACT,
            "edition": edition,
        },
    )
    row = res.json()["data"]["items"][0]
    assert row["quality_passed"] and row["edition"]["cover"]["png"]
    assert c.delete(url + "/" + str(cover)).status_code == 200
    for action in ["submit", "approve"]:
        assert (
            c.post(
                review,
                json={
                    "version_id": row["version_id"],
                    "action": action,
                    "reason": "已核对",
                },
            ).status_code
            == 200
        )
    result = c.post(detail + "/export", json={"versions": [row["version_id"]]}).json()[
        "data"
    ]
    doc = geo_documents.projection(result, "交付", {})
    assert "cover_id" not in doc["items"][0]["edition"]
    assert "测试稿件" in geo_documents.download(doc, "md").body.decode()
    ticket = f.SimpleNamespace(state="pending", created=100)
    for template in ("summary", "manuscript"):
        html = geo_summary.report(doc, ticket, [], template).body.decode()
        assert ("data:image/png" in html) == (template == "manuscript")
        assert ("测试稿件" in html) == (template == "manuscript")


@pytest.mark.parametrize(
    "edition",
    [
        {"channels": {"social": "没有引用"}},
        {"summary": "售价888元"},
        {"summary": "点击按钮即可完成"},
    ],
)
def test_bad_copy_stops_review(manuscript, edition):
    c, p, body = bundle(manuscript)
    review = p.replace("/editor", "/review")
    row = c.post(review, json=dict(body, action="save", edition=edition)).json()[
        "data"
    ]["items"][0]
    assert not row["quality_passed"]
    assert (
        c.post(
            review, json={"version_id": row["version_id"], "action": "submit"}
        ).status_code
        == 409
    )


@pytest.mark.parametrize("mode", ["seo", "qa", "wechat", "social"])
def test_suggest_does_not_save(manuscript, monkeypatch, tmp_path, mode):
    c, p, body = bundle(manuscript)
    payload = dict(body, mode=mode)
    assert c.post(p + "/suggest", json=payload).status_code == 422
    monkeypatch.setenv("GEO_GENERATION_MODE", "ollama")
    monkeypatch.setattr(geo_depth, "gettempdir", lambda: str(tmp_path))

    async def generate(port, request):
        return (
            {
                key: "建议" + chr(0x5080 + i) + "。"
                for i, key in enumerate(request["format"]["properties"])
            },
            "",
            1,
        )

    monkeypatch.setattr(local_draft, "_chat", generate)
    with geo_depth.capacity():
        assert c.post(p + "/suggest", json=payload).status_code == 429
    res = c.post(p + "/suggest", json=payload)
    assert res.status_code == 200, res.text
    proposal = res.json()["data"]
    if mode == "seo":
        assert len(proposal["keywords"]) == 3
    else:
        assert body["content"] in proposal["text"]
    assert (
        c.get(p, params={"version_id": body["version_id"]}).json()["data"]["history"]
        == []
    )


def test_team_visibility(site, db):
    client, root, _ = site
    item = {"scope": "team", "kind": "excerpt", "label": "交接", "body": "合成资料"}
    assert client.post(root + "/studio/library", json=item).status_code == 200
    record = db.query(geo_editor.GEOSharedItem).one()
    peer = {"campaign_id": 100, "user_id": record.user_id + 1, "org_id": record.org_id}
    assert geo_editor.library(Response(), peer, db).data == [
        dict(item, id=record.id, mine=False)
    ]
    with pytest.raises(HTTPException) as err:
        geo_editor.remove(record.id, peer, db)
    assert err.value.status_code == 404
    assert (
        geo_editor.library(Response(), dict(peer, org_id=record.org_id + 1), db).data
        == []
    )


def test_sector_summary():
    rows = [
        {
            "index": i,
            "case": i // 2,
            "sector": SAMPLES[i // 2][0],
            "long": i % 2 == 0,
            "passed": True,
            "ms": i + 1,
            "hits": 2,
            "new_numbers": [],
            "irrelevant": False,
            "repeated": False,
            "prohibited": False,
            "sample": "原文",
        }
        for i in range(len(SAMPLES) * 2)
    ]
    rows[0] = {
        "index": 0,
        "case": 0,
        "sector": SAMPLES[0][0],
        "long": True,
        "passed": False,
        "ms": 1000,
        "error": "Timeout",
    }
    rows.append({"total": len(rows), "passed": len(rows) - 1})
    result = summarize(map(json.dumps, rows))
    assert len(result["groups"]) == 12 and result["groups"][0]["missing_grade"] == 1
    assert result["groups"][0]["p95_ms"] == 1000
    assert "原文" not in str(result)
    for invalid in (rows[:-1], rows[1:], [rows[1], *rows[1:]]):
        with pytest.raises(ValueError):
            summarize(map(json.dumps, invalid))
