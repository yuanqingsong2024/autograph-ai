import json
from datetime import datetime, timezone, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.tests.services.test_geo_rights import site, batch, monthly, db, worker, OPEN, issue
from backend.models.geo_trusted_models import GEOGenerationJob, GEOAssetVersion, GEOKnowledgeRevision
from backend.models.delivery_models import ProductFeedback
from backend.services.geo_generation_job_service import GEOGenerationJobService
from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter
from backend.services.sampling.adapters import local_draft
from backend.routers import geo_operations as ops
from backend.middleware.auth_middleware import get_current_user
from backend.scripts.compare_geo_models import grade

FACT = "W品牌提供内容创作服务。"


@pytest.fixture
def manuscript(site, db):
    client, root, _ = site
    body = batch(db)
    body["types"] = ["article"]
    record = client.post(root + "/batches", json=body).json()["data"]
    job = db.query(GEOGenerationJob).one()

    class Generator:
        async def generate_text(self, *args, **kwargs):
            return {"text": json.dumps(dict(title="旧稿", content=FACT, entities=["W品牌"]))}

    worker._process_job(db, GEOGenerationJobService(db), job, "test", adapter=ModelManagerGenerationAdapter(Generator()))
    detail = root + "/batches/" + str(record["id"])
    return client, detail, detail + f"/jobs/{job.id}/review", job.asset_version_id


def test_batch_review_uses_approved_current_version_only(site, db, manuscript):
    client, root, post, vid = manuscript
    key = issue(site, True)
    remote = OPEN + "/batches/" + root.split("/")[-1]
    assert client.post(root + "/export", json={"versions": [vid]}).status_code == 409
    def action(version, name, **kw):
        return client.post(post, json=dict(action=name, version_id=version, **kw))

    assert action(vid, "approve", reason="x").status_code == 409
    assert action(vid, "submit").status_code == 200
    assert action(vid, "reject", reason=" ").status_code == 422
    rejected = action(vid, "reject", reason="改标题").json()["data"]["items"][0]
    assert rejected["approval"] == "draft" and rejected["reason"] == "改标题"
    assert action(vid, "save", title="新", content=FACT).status_code == 409
    draft = action(rejected["version_id"], "save", title="新", content=FACT).json()["data"]["items"][0]
    current = draft["version_id"]
    assert draft["quality_passed"] and current != vid
    assert action(current, "submit").status_code == 200
    assert action(current, "approve", reason="人工核对").status_code == 200
    assert action(current, "save", title="覆盖", content=FACT).status_code == 409
    assert client.post(root + "/export", json={"versions": [vid]}).status_code == 409
    result = client.post(root + "/export", json={"versions": [current]}).json()["data"]
    assert result["items"][0]["title"] == "新"
    assert result["items"][0]["sources"][0]["text"] == FACT
    assert db.get(GEOAssetVersion, vid).approval_status == "rejected"
    old = client.get(remote, headers=key).json()["data"]["items"][0]
    assert old["title"] == "旧稿" and "reason" not in old
    db.query(GEOKnowledgeRevision).update({
        "valid_from": datetime.now(timezone.utc)-timedelta(days=2),
        "expires_at": datetime.now(timezone.utc)-timedelta(days=1),
    })
    db.commit()
    assert client.post(root + "/export", json={"versions": [current]}).status_code == 409


@pytest.mark.parametrize("text", ["凭空承诺", FACT + "百分百保证收录"])
def test_edit_rechecks_quality_and_rebuilds_sources(manuscript, text):
    client, root, url, vid = manuscript
    payload = dict(action="save", version_id=vid, content=text, title="草稿")
    assert client.post(url, json={**payload, "structure": {"facts": []}}).status_code == 422
    row = client.post(url, json=payload).json()["data"]["items"][0]
    assert not row["quality_passed"] and row["review_notes"]
    assert client.post(url, json={"action": "submit", "version_id": row["version_id"]}).status_code == 409


def test_follow_up_no_side_effects(manuscript, db, monthly):
    app = FastAPI()
    app.include_router(ops.router)
    app.dependency_overrides[ops.get_db] = lambda: db
    principal = {"role": "user", "id": monthly.user_id}
    app.dependency_overrides[get_current_user] = lambda: principal
    db.add_all([ProductFeedback(user_id=monthly.user_id, request_id=str(i), message="样本", source="preferences",
                                created_at=datetime.now(timezone.utc)) for i in range(26)])
    db.commit()
    with TestClient(app) as client:
        root = "/api/v1/operations"
        assert client.get(root).status_code == 403
        principal["role"] = "admin"
        for kind in ops.SOURCES:
            assert client.get(root, params={"kind": kind}).status_code == 200
        page = client.get(root).json()["data"]
        assert len(page["items"]) == 25 and "user_id" not in page["items"][0]
        assert len(client.get(root, params={"before": page["next"]}).json()["data"]["items"]) == 1
        path = root + "/feedback/1"
        body = dict(state="working", revision=0, note="核对")
        assert client.post(path, json=body).status_code == 200
        assert client.post(path, json=body).status_code == 409
        assert client.post(path, json=dict(state="closed", revision=1, note="完成")).status_code == 200
        assert len(client.get(path).json()["data"]) == 2
        assert len(client.get(root, params={"state":"closed"}).json()["data"]["items"]) == 1
        assert db.query(GEOGenerationJob).one().status == "succeeded"


@pytest.mark.asyncio
async def test_7b_prioritizes_reviewed_quotes_and_deduplicates(monkeypatch):
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return dict(model="geo-qwen:7b", done=True, done_reason="stop", eval_count=20, prompt_eval_count=30,
                        message={"content":json.dumps({"content":["乙","乙","甲"], "entities":["产品"]})})

    async def post(self, url, json):
        assert url.startswith("http://127.0.0.1:") and json["model"] == "geo-qwen:7b"
        return Response()

    monkeypatch.setattr(local_draft.httpx.AsyncClient, "post", post)
    facts = [dict(content=s) for s in ["甲", "乙", "丙"]]
    result = await local_draft.generate_local("article", "问题", facts, model="geo-qwen:7b", style="briefing")
    assert json.loads(result["text"])["content"] == "乙\n\n甲"
    with pytest.raises(ValueError):
        await local_draft.generate_local("article", "问题", facts, model="unknown")
    scored = grade("甲\n甲\n丙99", ("甲","乙"), "丙")
    assert scored["hits"] == 1 and scored["new_numbers"] == ["99"] and scored["irrelevant"] and scored["repeated"]


def test_restore_refuses_existing_name_and_wrong_digest(tmp_path, monkeypatch):
    from backend.scripts import geo_backup
    env = dict(PGHOST="localhost", PGPORT="5432", PGUSER="test", PGDATABASE="geo_restore_source")
    path = tmp_path / "archive"
    path.write_bytes(b"sample")
    monkeypatch.setattr(geo_backup.subprocess, "run", lambda *a, **kw: pytest.fail("unexpected DB call"))
    for name in ["geo_restore_source", "postgres", "geo_restore_new"]:
        with pytest.raises(ValueError):
            geo_backup.restore_new(path, name, "wrong", env)


def test_edited_draft_hints_and_previous_submission_blocked(db, manuscript):
    from backend.services.geo_asset_review_service import AssetReviewError, GEOAssetReviewService
    client, root, url, old = manuscript
    payload = dict(action="save", version_id=old, content=FACT + "\n" + FACT, title="两段")
    item = client.post(url, json=payload).json()["data"]["items"][0]
    assert "重复" in item["review_notes"][0] and item["question"]
    original = db.get(GEOAssetVersion, old)
    with pytest.raises(AssetReviewError):
        GEOAssetReviewService(db).submit_for_review(original.asset_id, old, original.user_id)
