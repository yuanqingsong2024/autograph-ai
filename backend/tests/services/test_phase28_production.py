"""Synthetic project fixtures: no providers, customer data or external accounts."""

from types import SimpleNamespace

from backend.services import geo_ballot, geo_summary
from backend.services.geo_verification import develop
from backend.services.sampling.adapters import local_draft
from backend.tests.services import test_phase27_production as prev

db, site, monthly, deep_case = prev.db, prev.site, prev.monthly, prev.deep_case
deep, ok = prev.deep, prev.ok


def test_version_bound_internal_evaluation(db, deep_case):
    c, _, _ = deep_case
    job, path = deep.create(db, deep_case)
    deep.process(db, job)
    row = ok(c.get(path))["items"][0]
    base = f"{path}/jobs/{job.id}"
    url = base + "/editor/evaluation"
    data = {
        "version_id": row["version_id"],
        "previous": 0,
        "fidelity": 2,
        "clarity": 5,
        "substance": 1,
        "note": "需逐段对照原始资料",
    }
    assert c.post(url, json=dict(data, clarity=6)).status_code == 422
    assert (
        c.post(url, json=dict(data, version_id=data["version_id"] + 1)).status_code
        == 409
    )
    result = ok(c.post(url, json=data))
    assert len(result["actions"]) == 2 and not result["ready"]
    assert c.post(url, json=data).status_code == 409
    assert c.post(url, json=dict(data, previous=1)).status_code == 409
    db.refresh(job)
    assert "_editor_reviews" not in geo_ballot.public(job.quality_report)
    new = ok(
        c.post(
            base + "/review",
            json={
                "version_id": row["version_id"],
                "action": "save",
                "title": "说明已修订",
                "content": row["draft"],
            },
        )
    )["items"][0]
    revised = dict(
        data,
        version_id=new["version_id"],
        previous=1,
        fidelity=5,
        substance=4,
        note="复核完毕",
    )
    assert ok(c.post(url, json=revised))["ready"]
    resp = c.get(url, params={"version_id": new["version_id"]})
    assert resp.headers["Cache-Control"] == "no-store"
    assert [x["revision"] for x in ok(resp)["history"]] == [2, 1]
    assert ok(c.get(path))["items"][0]["approval"] == "draft"


def test_failed_chapter_repair_is_atomic(db, deep_case, monkeypatch):
    c, _, _ = deep_case
    job, path = deep.create(db, deep_case)
    original = local_draft._chat

    async def fail(port, body):
        if "只写本章《核实》" in body["messages"][0]["content"]:
            raise RuntimeError("synthetic failure")
        return await original(port, body)

    monkeypatch.setattr(local_draft, "_chat", fail)
    deep.process(db, job)
    row = ok(c.get(path))["items"][0]
    assert row["completed_chapters"] == 2 and "保留" in row["diagnosis"]["action"]
    chapters = job.quality_report["_resume"]["chapters"]
    item = {"job": job.id, "attempt": 1, "keep": 1}

    def submit(*items):
        return c.post(path + "/repair-failed", json={"items": items})

    assert submit(item, item).status_code == 422
    assert submit(dict(item, keep=3)).status_code == 409
    assert submit(item, dict(item, job=job.id + 100)).status_code == 404
    db.refresh(job)
    assert (
        job.status == "failed" and job.quality_report["_resume"]["chapters"] == chapters
    )
    assert submit(item).status_code == 202
    assert submit(item).status_code == 409
    db.refresh(job)
    assert job.quality_report["_resume"]["chapters"] == chapters[:1]
    monkeypatch.setattr(local_draft, "_chat", original)
    deep.process(db, job)
    recovered = ok(c.get(path))["items"][0]
    assert recovered["writing"]["resumed"] == 1
    assert chapters[0] in recovered["draft"] and chapters[1] not in recovered["draft"]


def test_report_design(db, deep_case):
    c, root, _ = deep_case
    url = root + "/studio/publication"
    layout = {
        "hide_metrics": True,
        "catalog_title": "<资料>",
        "closing": "<结束>",
        "page_catalog": True,
        "per_page": 2,
    }
    assert (
        c.put(url, json={"rules": {}, "layout": dict(layout, per_page=99)}).status_code
        == 422
    )
    assert c.put(url, json={"rules": {}, "layout": layout}).status_code == 200
    loaded = ok(c.get(url))["layout"]
    assert all(loaded[k] == v for k, v in layout.items())

    def render():
        return geo_summary.report(
            {"label": "样例", "items": [{"title": str(i)} for i in range(5)]},
            SimpleNamespace(created=100, state="pending"),
            [
                {
                    "name": "隐藏项",
                    "count": 5,
                    "value": 50,
                    "change": 1,
                    "period": "本期",
                }
            ],
            "acceptance",
            loaded,
        ).body.decode()

    html = render()
    assert "隐藏项" not in html and html.count("data-report-sheet=") == 4
    assert "&lt;资料&gt;" in html and "&lt;结束&gt;" in html and "<结束>" not in html
    loaded["hide_metrics"] = False
    assert "隐藏项" in render() and render().count("data-report-sheet=") == 5


def test_develop_never_repeats_same_comparison():
    question = "不同版本的生效日期是否有变化？"
    first = develop(question, [], [], [], False)
    assert first.endswith(question) and first != question
    assert first != develop(question, [first], [], [], False)
    assert (
        develop("紧急情况是否必须停止设备运行？", [], [], [], False)
        == "紧急情况是否必须停止设备运行？"
    )


def test_underlying_issue_and_distinct_conditional_checks():
    from backend.services.geo_verification import issue_key

    raw = "请问该版本的生效日期是否有变化？"
    first = develop(raw, [], [], [], False)
    assert issue_key(first) == issue_key("该版本的生效日期有变化吗？")
    assert issue_key(first) != issue_key("该版本的生效日期有延误吗？")
    assert issue_key("请问？") == ""
    other = "若周末时间有变如何查询新的开放时间？"
    assert develop(other, [], [first], [], False) == other
    second = develop(other, [first], [], [], False)
    assert second != other
    assert develop(other, [first, second], [], [], False) == other
    assert develop("《公告》明确的生效日期是否有变化？", [], [], [], False).startswith(
        "《公告》"
    )


def test_template_input_and_editor_limits(db, deep_case):
    c, root, _ = deep_case
    url = root + "/studio/publication"
    for extra in (
        {"per_page": 11},
        {"per_page": 1},
        {"per_page": True},
        {"closing": "甲" * 181},
        {"catalog_title": "甲" * 37},
    ):
        assert c.put(url, json={"rules": {}, "layout": extra}).status_code == 422
    job, path = deep.create(db, deep_case)
    deep.process(db, job)
    version = ok(c.get(path))["items"][0]["version_id"]
    base = f"{path}/jobs/{job.id}/editor/evaluation"
    data = {
        "version_id": version,
        "previous": 0,
        "clarity": 4,
        "substance": 3,
        "fidelity": 3,
        "note": "   ",
    }
    assert c.post(base, json=data).status_code == 422
    assert c.post(base, json=dict(data, note="合成", fidelity=True)).status_code == 422
    assert not ok(c.get(base, params={"version_id": version}))["history"]


def test_learned_style_and_new_layout_survive_named_template(site):
    c, root, _ = site
    base = root + "/studio"
    url = base + "/publication"
    prefs = {"cadence": "brief", "perspective": "team", "ending": "action"}
    layout = {
        "catalog_title": "项目目录",
        "closing": "签收说明",
        "per_page": 3,
        "hide_metrics": False,
        "page_catalog": True,
    }
    ok(c.put(url, json={"rules": prefs, "layout": layout}))
    ok(c.post(base + "/presets", json={"label": "团队简报", "include_layout": True}))
    preset = ok(c.get(base + "/presets"))[0]
    ok(
        c.put(
            url,
            json={
                "rules": {"avoid": ["原禁词"]},
                "layout": {"catalog_title": "临时目录"},
            },
        )
    )
    ok(c.post(base + "/presets/" + preset["id"] + "/apply"))
    restored = ok(c.get(url))
    for key, value in prefs.items():
        assert restored["rules"][key] == value
    assert restored["rules"]["avoid"] == ["原禁词"]
    for key, value in layout.items():
        assert restored["layout"][key] == value


def test_multiple_repairs_pin_attempts_and_charge_once(site, db, monthly):
    from sqlalchemy import text

    from backend.models.geo_trusted_models import GEOGenerationJob
    from backend.tests.services.test_phase6_delivery import batch

    c, root, _ = site
    group = ok(c.post(root + "/batches", json=batch(db)))
    url = f"{root}/batches/{group['id']}/repair-failed"
    jobs = db.query(GEOGenerationJob).order_by(GEOGenerationJob.id).all()
    assert len(jobs) == 2
    for job in jobs:
        job.status = "failed"
        job.error_code = "LEASE_EXPIRED"
        job.attempt_count = 1
        job.quality_report = {"_resume": {"chapters": ["开篇", "正文"]}, "other": True}
    db.commit()

    def used():
        return db.execute(
            text(
                "SELECT SUM(usage_count) FROM quota_usage WHERE feature='ai_generation'"
            )
        ).scalar()

    initial = used()
    first = {"job": jobs[0].id, "attempt": 1, "keep": 1}
    second = {"job": jobs[1].id, "attempt": 1, "keep": 0}

    def submit(last):
        return c.post(url, json={"items": [first, last]}).status_code

    assert submit(dict(second, attempt=2)) == 409
    assert submit(dict(second, keep=3)) == 409
    jobs[1].error_code = "LOCAL_INPUT_TOO_LARGE"
    db.commit()
    assert submit(second) == 422
    assert used() == initial
    for job in jobs:
        db.refresh(job)
        assert (
            job.status == "failed"
            and len(job.quality_report["_resume"]["chapters"]) == 2
        )
    jobs[1].error_code = "LEASE_EXPIRED"
    db.commit()
    assert submit(second) == 202
    assert submit(second) == 409
    assert used() == initial + 2
    for job in jobs:
        db.refresh(job)
        assert job.status == "queued"
    assert jobs[0].quality_report["_resume"]["chapters"] == ["开篇"]
    assert jobs[1].quality_report == {"other": True}
