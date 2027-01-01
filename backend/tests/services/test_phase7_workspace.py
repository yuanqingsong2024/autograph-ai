from io import BytesIO
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from backend.models.db_models import User
from backend.models.geo_trusted_models import GEOAssetVersion, GEOClientRelease
from backend.models.organization_models import OrganizationMember
from backend.services.sampling.adapters.local_draft import compose, valid_config
from backend.tests.services.test_geo_retention import client_for
from backend.tests.services.test_phase6_delivery import manuscript, db, monthly, site, FACT

BASE = "/api/v1/geo-promotion"
INBOX = BASE + "/review-inbox"
PORTAL = BASE + "/client-delivery"


def test_review_assignment_and_membership(db, manuscript, site):
    client, root, url, vid = manuscript
    member = User(username="editor", password_hash="test")
    db.add(member)
    db.commit()
    editor = client_for(db, member.id)
    post = url.removesuffix("review") + "collaborate"
    action = dict(version_id=vid, action="assign", reviewer_id=member.id)
    assert client.post(post, json=action).status_code == 409
    assert client.post(url, json=dict(version_id=vid, action="submit")).status_code == 200
    assert client.post(post, json=action).status_code == 422
    link = OrganizationMember(user_id=member.id, organization_id=site[2].id, role="member")
    db.add(link)
    db.commit()
    assert client.post(post, json=action).status_code == 200
    assert client.post(post, json=dict(action="comment", message="请核对", version_id=vid)).status_code == 200
    assert client.post(url, json=dict(version_id=vid, action="approve", reason="核对")).status_code == 409
    assert editor.get(root).status_code == 404
    current = editor.get(INBOX).json()["data"][0]
    assert current["item"]["draft"] == FACT and current["comments"][0]["message"] == "请核对"
    reply = INBOX + f"/{vid}"
    assert editor.post(reply, json=dict(action="comment", message="已核对")).status_code == 200
    assert "已核对" in client.get(root + "/workspace").text
    link.role = "viewer"
    db.commit()
    assert not editor.get(INBOX).json()["data"]
    review = dict(action="approve", message="同意")
    assert editor.post(reply, json=review).status_code == 409
    link.role = "admin"
    db.commit()
    assert editor.post(reply, json=review).status_code == 200
    assert not editor.get(INBOX).json()["data"]
    assert db.get(GEOAssetVersion, vid).approved_by == member.id
    assert editor.post(reply, json=review).status_code == 404


def test_release_and_files(db, manuscript, site):
    client, root, url, vid = manuscript
    share = root + "/release"
    selected = dict(versions=[vid], label="客户 & <交付>")
    assert client.post(share, json=selected).status_code == 409
    for action in ("submit", "approve"):
        assert client.post(url, json=dict(version_id=vid, action=action, reason="内部审核")).status_code == 200

    def issue():
        data = client.post(share, json=selected)
        assert data.headers["cache-control"] == "no-store"
        return {"X-Delivery-Link": data.json()["data"]["token"]}

    old = issue()
    headers = issue()
    assert client.get(PORTAL, headers=old).status_code == 404
    response = client.get(PORTAL, headers=headers)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert FACT in response.text and "内部审核" not in response.text and "source_ids" not in response.text
    assert headers["X-Delivery-Link"] not in client.get(root + "/workspace").text
    for fmt in ("docx", "pdf", "md"):
        assert client.post(root + "/document/" + fmt, json=selected).status_code == 200
        data = client.get(PORTAL + "/" + fmt, headers=headers)
        assert data.status_code == 200 and data.headers["cache-control"] == "no-store"
        if fmt == "docx":
            doc = ZipFile(BytesIO(data.content))
            assert doc.testzip() is None
            text = "".join(ElementTree.fromstring(doc.read("word/document.xml")).itertext())
            assert FACT in text and selected["label"] in text
        elif fmt == "pdf":
            assert data.content.startswith(b"%PDF") and data.content.rstrip().endswith(b"%%EOF")
        else:
            assert FACT in data.text and "<交付>" not in data.text
    site[2].plan = "free"
    db.commit()
    assert client.get(PORTAL, headers=headers).status_code == 403
    assert client.delete(share).status_code == 200
    site[2].plan = "agency"
    db.commit()
    assert client.get(PORTAL, headers=headers).status_code == 404
    headers = issue()
    db.query(GEOClientRelease).update({"expires": 1})
    db.commit()
    assert client.get(PORTAL + "/docx", headers=headers).status_code == 404
    headers = issue()
    db.query(GEOAssetVersion).filter_by(id=vid).update({"content": "错稿"})
    db.commit()
    assert client.get(PORTAL, headers=headers).status_code == 409


def test_guided_limits_and_recheck(manuscript):
    client, root, url, vid = manuscript
    old = client.get(root).json()["data"]["items"][0]["scores"]
    assert old["consistency"] == 100 and old["originality"] == 0
    report = client.post(url, json=dict(action="save", version_id=vid, title="新题",
                                        content=FACT + "请确认是否支持999人使用。")).json()["data"]["items"][0]["scores"]
    assert report["consistency"] < 100 and report["originality"] > 0
    assert valid_config("geo-qwen:14b", "guided") and not valid_config("geo-qwen:7b", "guided")
    sections = dict(section0=dict(question="如何准备", advice="甲" * 300))
    assert compose({}, [FACT], sections, [FACT]).count(FACT) == 1
    sections["section0"]["risk"] = "避免仅凭口头承诺"
    assert "承诺" not in compose({}, [FACT], sections, [FACT])
    for extra in ("99", "保证", FACT, "甲" * 210):
        sections["section0"]["advice"] = "甲" * 300 + extra
        with pytest.raises(ValueError):
            compose({}, [FACT], sections, [FACT])


def test_guided_adapter_accounts_for_both_calls(monkeypatch):
    from types import SimpleNamespace
    import json
    from backend.services.sampling.adapters import local_draft
    from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter

    monkeypatch.setenv("GEO_GENERATION_MODE", "ollama")
    monkeypatch.setenv("GEO_OLLAMA_MODEL", "geo-qwen:14b")
    monkeypatch.setenv("GEO_LOCAL_STYLE", "guided")
    quotes = [FACT, "W品牌接受线上预约。"]
    facts = [dict(entry_type="fact", revision_id=i, content=text, source_ids=[i]) for i, text in enumerate(quotes, 1)]
    snapshot = SimpleNamespace(snapshot_hash="mock", member_manifest={"members":facts})

    async def chat(port, body):
        if "title" in body["format"]["properties"]:
            value = dict(title="指南", entities=["W品牌"], content=quotes)
        else:
            value = {f"section{i}": dict(question=name + "如何准备", **{
                k: name + k + "需要确认相关材料是否符合要求。" for k in local_draft.GUIDE
            }) for i, name in enumerate(("创作", "预约"))}
        return value, json.dumps(value, ensure_ascii=False), 25

    monkeypatch.setattr(local_draft, "_chat", chat)
    result = ModelManagerGenerationAdapter().generate("article", snapshot, [1], {})
    assert len(result["structured_fields"]["facts"]) == 2
    assert result["metadata"]["writing"]["style"] == "guided"
    cost = result["metadata"]["cost_summary"]
    assert cost["requests"] == 2 and cost["tokens"] == 50
