"""Phase 26, synthetic project data only."""

from types import SimpleNamespace

import httpx
import pytest

from backend.services import geo_copydesk, geo_summary
from backend.services.geo_revision_suggestions import review
from backend.tests.services import test_phase25_production as prev
from backend.workers import geo_generation_worker as worker

db, site, monthly, deep_case = prev.db, prev.site, prev.monthly, prev.deep_case
deep, ok = prev.deep, prev.ok


def test_line_review_preserves_sources_quotes_and_caution():
    lines = [
        "众所周知，旧称应先核实材料。。",
        "核实对方的条件。核实对方的条件。",
        "众所周知，来源",
        "跨行旧称",
        "“众所周知，旧称",
        "旧称”",
        "旧称自动生效。",
    ]
    result = review(
        "\n".join(lines),
        [
            {
                "content": "来源\n跨行旧称",
                "entry_type": "fact",
                "source_ids": [1],
                "revision_id": 2,
            }
        ],
        {"standards": {"旧称": "新名"}},
    )
    assert [(r["line"], r["after"]) for r in result] == [
        (1, "新名应先核实材料。"),
        (2, "核实对方的条件。"),
        (7, None),
    ]


def test_pinned_review_endpoint(db, deep_case):
    c, _, _ = deep_case
    job, path = deep.create(db, deep_case)
    deep.process(db, job)
    row = ok(c.get(path))["items"][0]
    body = {"content": "众所周知，先核对材料。", "version_id": row["version_id"]}
    url = f"{path}/jobs/{job.id}/editor/suggestions"
    result = c.post(url, json=body)
    assert ok(result)[0]["after"] == "先核对材料。"
    assert result.headers["Cache-Control"] == "no-store"
    assert (
        c.post(url, json=dict(body, version_id=body["version_id"] + 1)).status_code
        == 409
    )
    assert ok(c.get(path))["items"][0]["draft"] == row["draft"]


def test_project_defaults_frozen_and_print(db, deep_case):
    c, base, _ = deep_case
    path = base + "/studio/publication"
    rules = {"perspective": "advisor", "ending": "comparison"}
    layout = {"introduction": "<客户导语>", "signoff": True}
    assert c.put(path, json={"rules": rules, "layout": layout}).status_code == 200
    assert ok(c.get(path))["rules"]["ending"] == "comparison"
    job, _ = deep.create(db, deep_case)
    assert c.put(path, json={"rules": {}}).status_code == 200
    assert job.input_params["_rules"]["perspective"] == "advisor"
    assert "顾问" in geo_copydesk.brand_voice(job.input_params["_rules"])
    assert c.put(path, json={"rules": {"ending": "bad"}}).status_code == 422
    page = geo_summary.report(
        {"label": "合成", "items": []},
        SimpleNamespace(created=100, state="pending"),
        None,
        layout=layout,
    ).body.decode()
    assert "&lt;客户导语&gt;" in page and "接收人：" in page


def test_deferred_claim(db, deep_case):
    job, path = deep.create(db, deep_case, delay_minutes=15)
    row = ok(deep_case[0].get(path))["items"][0]
    from backend.services.geo_inspection import eta

    assert eta([job])["seconds"] >= 900
    assert row["not_before"] == job.input_params["_not_before"]
    assert worker._queue(db).filter_by(id=job.id).first() is None
    deep.process(db, job)
    assert job.attempt_count == 0


@pytest.mark.parametrize(
    "opt,transient,queued",
    [(True, True, True), (False, True, False), (True, False, False)],
)
def test_bounded_retry(monkeypatch, db, deep_case, opt, transient, queued):
    job, _ = deep.create(db, deep_case, auto_retry=opt)

    def fail(*args, **kwargs):
        if transient:
            raise httpx.ConnectError("offline")
        raise ValueError("bad input")

    monkeypatch.setattr(worker.GEOGenerationService, "generate_article", fail)
    deep.process(db, job)
    assert job.status == ("queued" if queued else "failed")
    if queued:
        assert job.error_code == "AUTO_RETRY"
        deep.process(db, job)
        assert job.attempt_count == 1
        job.input_params = {**job.input_params, "_not_before": 0}
        db.commit()
        deep.process(db, job)
        assert job.attempt_count == 2 and job.status == "failed"


def test_repeat_questions_preserve_conditions_and_fenced_text():
    text = "请核实合同是否有效。若缺失，请联系负责人。\n请问您是否会出席？\n请核对信息。\n~~~\n请确认材料是否齐全。\n~~~"
    rows = review(text, [], {})
    assert [r["after"] for r in rows] == [
        "合同是否有效？若缺失，请联系负责人。",
        "您是否会出席？",
        None,
    ]
    assert not review("请确认合同是否有效。", [], {})
