from datetime import UTC, datetime, timedelta

import pytest

from backend.models.geo_trusted_models import GEOGenerationJob
from backend.services import geo_chapters, geo_depth
from backend.services.sampling.adapters import local_draft
from backend.tests.services import test_phase12_publication as f

db, site, monthly, deep_case = f.db, f.site, f.monthly, f.deep_case


def create(db, case, **updates):
    client, root, body = case
    result = client.post(root + "/batches", json={**body, **updates})
    assert result.status_code == 202, result.text
    job = db.query(GEOGenerationJob).order_by(GEOGenerationJob.id.desc()).first()
    return job, root + "/batches/" + str(result.json()["data"]["id"])


def process(db, job):
    f.fixtures.worker._process_job(
        db,
        f.fixtures.GEOGenerationJobService(db),
        job,
        "local",
        adapter=f.ModelManagerGenerationAdapter(),
    )
    db.expire_all()


def test_resume_after_crash(db, deep_case, monkeypatch):
    client, _, _ = deep_case
    job, path = create(db, deep_case)
    calls = []
    original = local_draft._chat

    async def fail(port, body):
        calls.append(body["messages"][0]["content"])
        if "只写本章《核实》" in calls[-1]:
            raise RuntimeError("interrupted")
        return await original(port, body)

    monkeypatch.setattr(local_draft, "_chat", fail)
    process(db, job)
    row = client.get(path).json()["data"]["items"][0]
    assert (
        job.status == "failed" and row["completed_chapters"] == 2 and "draft" not in row
    )
    saved = job.quality_report["_resume"]["chapters"]
    assert client.post(path + f"/jobs/{job.id}/retry?attempt=1").status_code == 202
    monkeypatch.setattr(local_draft, "_chat", original)
    process(db, job)
    row = client.get(path).json()["data"]["items"][0]
    assert row["writing"]["resumed"] == 2
    assert saved[0] in row["draft"] and saved[1] in row["draft"]
    assert "_resume" not in job.quality_report


def test_priority_and_aging(db, deep_case):
    low, _ = create(db, deep_case, priority="low")
    normal, _ = create(db, deep_case, request_id="normal-batch")
    high, _ = create(db, deep_case, priority="high", request_id="priority-batch")
    assert f.fixtures.worker._next_queued_job(db).id == high.id
    high.status = "cancelled"
    db.commit()
    assert f.fixtures.worker._next_queued_job(db).id == normal.id
    low.created_at = datetime.now(UTC) - timedelta(minutes=35)
    db.commit()
    assert f.fixtures.worker._next_queued_job(db).id == low.id


@pytest.mark.parametrize("mode", ["polish", "rewrite", "repair"])
def test_proposal_is_not_a_save(db, deep_case, monkeypatch, tmp_path, mode):
    client, _, _ = deep_case
    job, path = create(db, deep_case)
    process(db, job)
    row = client.get(path).json()["data"]["items"][0]
    base = path + f"/jobs/{job.id}"
    version = row["version_id"]
    payload = {
        "version_id": version,
        "chapter": 0,
        "mode": mode,
        "heading": "测试",
        "text": "先核实这项条件是否适用于本项目。",
    }
    monkeypatch.setattr(geo_depth, "gettempdir", lambda: str(tmp_path))

    async def respond(port, body):
        assert (payload["text"] in body["messages"][0]["content"]) == (mode != "rewrite")
        return {"p0": "请核实这些条件是否适用于本项目。"}, "", 8

    monkeypatch.setattr(local_draft, "_chat", respond)
    assert (
        client.post(base + "/rewrite", json=dict(payload, chapter=9)).status_code == 422
    )
    with geo_depth.capacity():
        assert client.post(base + "/rewrite", json=payload).status_code == 429
    res = client.post(base + "/rewrite", json=payload)
    assert res.status_code == 200 and "请核实" in res.json()["data"]["text"]
    assert client.get(path).json()["data"]["items"][0]["version_id"] == version
    assert client.get(base + f"/previous?version_id={version}").status_code == 404
    body = {"action": "save", "title": row["title"], "version_id": version}
    for invalid in (
        "错误依据" + row["draft"],
        row["draft"].replace("第一章：", "第二章："),
    ):
        assert (
            client.post(base + "/review", json=dict(body, content=invalid)).status_code
            == 422
        )
    updated = row["draft"].replace("第一章：前提", "第一章：进场前提")
    res = client.post(base + "/review", json=dict(body, content=updated))
    assert res.status_code == 200, res.text
    new = res.json()["data"]["items"][0]
    assert new["writing"]["outline"][0] == "进场前提"
    assert client.post(base + "/rewrite", json=payload).status_code == 409
    assert client.get(base + f"/previous?version_id={version}").status_code == 409
    assert (
        client.get(base + f"/previous?version_id={new['version_id']}").json()["data"][
            "content"
        ]
        == row["draft"]
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad", ["点击按钮就能取得资料。", "这是品牌禁用词。", "这项服务费用为十元。"]
)
async def test_inventions(monkeypatch, bad):
    async def unsafe(*args):
        return {"p0": bad}, "", 6

    monkeypatch.setattr(local_draft, "_chat", unsafe)
    with pytest.raises(ValueError):
        await geo_chapters.propose(
            "rewrite", "核实", "先核实适用范围。", [], {"avoid": ["禁用词"]}, []
        )


def test_quality_regressions():
    assert not geo_depth.advisory("导出功能主要应用于需要批量获取成员信息的场景。")
    assert geo_depth.prose_sentence("b.校验样本。") == "校验样本。"
    assert not geo_depth.advisory("}不完整的句子。")
    outline = ["人数", "规模", "小组", "项目", "团队"]
    result = geo_depth.cover_question(
        outline,
        ["云页协作区的容量和导出能力？"],
        ["云页协作区支持席位。", "云页协作区可以导出CSV文件。"],
    )
    assert "导出" in result[-1]
    assert (
        geo_depth.cover_question(
            result,
            ["云页协作区的容量和导出能力？"],
            ["云页协作区支持席位。", "云页协作区可以导出CSV文件。"],
        )
        == result
    )


def test_review_flags_unverified_assumptions():
    from backend.services.geo_writing import audit

    text = "问题\n已知权限。\n" + "评估建议。" * 400 + "核对用户管理日志。"
    report = {"scores": {"consistency": 100}}
    audit(report, text, [], {"depth": 2000, "facts": [{"text": "已知权限。"}]})
    notes = report["semantic_review"]["uncertain"]
    assert any("日志" in note for note in notes)
    assert not any("权限" in note for note in notes)
