"""Offline stage 25: synthetic tenants, blind grades, isolated preview and cancellation."""

from types import SimpleNamespace

from backend.services import (
    geo_ballot,
    geo_chapters,
    geo_depth,
    geo_inspection,
    geo_summary,
)
from backend.tests.services import test_phase18_production as control
from backend.tests.services import test_phase24_delivery as f
from backend.tests.services.test_phase15_delivery import PNG

db, site, monthly, deep_case = f.db, f.site, f.monthly, f.deep_case
deep, ok = f.deep, f.ok


def test_paragraph_preview_pinned(db, deep_case, monkeypatch, tmp_path):
    c, _, _ = deep_case
    job, path = deep.create(db, deep_case)
    deep.process(db, job)
    row = ok(c.get(path))["items"][0]
    _, headings, chapters = geo_chapters.split(row["draft"], 2000)
    paragraphs = chapters[0].split("\n\n")
    body = {
        "chapter": 0,
        "heading": headings[0],
        "mode": "paragraph",
        "paragraph": 1,
        "text": paragraphs[1],
        "version_id": row["version_id"],
    }
    monkeypatch.setattr(geo_depth, "gettempdir", lambda: str(tmp_path))
    calls = []

    async def respond(port, data):
        prompt = data["messages"][0]["content"]
        calls.append(prompt)
        assert paragraphs[0][-70:] in prompt and paragraphs[2][:70] in prompt
        return (
            {
                "p0": "假设双方的约定不同，交接前可以向负责人核实书面材料的日期和适用范围。",
                "p1": "如果约定时间发生了变化，收件人能否根据最初的确认单核对双方记录？",
            },
            "",
            12,
        )

    monkeypatch.setattr(geo_depth.local, "_chat", respond)

    def post(**updates):
        return c.post(path + f"/jobs/{job.id}/rewrite", json={**body, **updates})

    for update in [
        {"paragraph": 0},
        {"heading": "改过"},
        {"text": "这不是已保存的段落。"},
        {"version_id": 99999},
    ]:
        assert post(**update).status_code == 409
    assert not calls
    result = ok(post())
    assert "\n" not in result["text"] and "假设双方" in result["text"]
    assert ok(c.get(path))["items"][0]["draft"] == row["draft"]


def test_targeted_cancel_and_progress(site, monthly, db):
    c, root, _ = site
    batch = ok(c.post(root + "/batches", json=control.f.f.batch(db)))
    detail = root + f"/batches/{batch['id']}"
    path = root + f"/studio/hub/batches/{batch['id']}/control"
    response = c.get(detail)
    assert response.headers["cache-control"] == "no-store"
    data = ok(response)
    assert data["progress"]["expected_at"] > 0
    target = {"action": "cancel", "job": data["items"][0]["id"], "attempt": 0}
    assert c.post(path, json=dict(target, attempt=1)).status_code == 409
    assert c.post(path, json=dict(target, job=None, attempt=None)).status_code == 422
    assert c.post(path, json=dict(target, action="pause")).status_code == 422
    assert ok(c.post(path, json=target)) == 1
    assert c.post(path, json=target).status_code == 409
    data = ok(c.get(detail))
    assert [i["status"] for i in data["items"]] == ["cancelled", "queued"]
    assert data["progress"]["percent"] == 50
    assert ok(c.post(path, json={"action": "pause"})) == 1
    assert ok(c.get(detail))["progress"]["expected_at"] is None
    assert ok(c.post(path, json={"action": "cancel"})) == 1
    assert ok(c.get(detail))["progress"]["percent"] == 100


def test_checkpoint():
    job = SimpleNamespace(
        status="running",
        input_params={"depth": 2000},
        quality_report={"_resume": {"chapters": ["x"] * 2}},
    )
    assert geo_inspection.progress([job], {"seconds": 90})["percent"] == 33


def vote(choice):
    g = {"fidelity": 4, "clarity": 5, "substance": 3}
    return {"choice": choice, "grades": [g, g], "note": "不公开评语"}


def test_equal_weight_calibration():
    rows = [
        SimpleNamespace(
            first_score=90,
            second_score=80,
            votes={"1": vote(1), "2": vote("tie"), "3": {"choice": "skip"}},
        )
        for _ in range(4)
    ]
    assert geo_ballot.calibration(rows)["preview"] is None
    rows.append(SimpleNamespace(first_score=70, second_score=80, votes={"3": vote(1)}))
    metrics = geo_ballot.calibration(rows)
    assert (
        metrics["agree"] == 4 and metrics["comparable"] == 5 and metrics["count"] == 9
    )
    # The minority job disagrees: cross-validation must not train on its own grades.
    assert metrics["held_out_mae"] == 6
    assert metrics["preview"] == 80 and metrics["delta"] == 3 and metrics["mae"] == 5


def test_private_metrics(db, deep_case):
    c, root, _ = deep_case
    job, _ = deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    deep.process(db, job)
    ballot = job.quality_report["_ballot"]
    job.quality_report = {
        **job.quality_report,
        "_ballot": dict(ballot, votes={"88": vote(2)}),
    }
    db.commit()
    data = ok(c.get(root + "/studio/hub/performance"))
    assert data["calibration"]["jobs"] == 1
    assert "不公开评语" not in str(data) and "_ballot" not in str(data)


def test_brand_report():
    doc = {
        "label": "示例",
        "publisher": "出品",
        "logo": PNG,
        "items": [{"title": "稿件", "content": "正文"}],
    }
    ticket = SimpleNamespace(state="accepted", created=1, expires=100)

    def report(fmt):
        return geo_summary.report(
            doc, ticket, [], "delivery", {"accent": "#156876"}, fmt=fmt
        ).body

    assert b"#156876" in report("html") and PNG.encode() in report("html")
    assert b"/Subtype /Image" in report("pdf")


def test_polish_preserves_clauses():
    lines = ["建议核对时间。", "建议记录地点。", "建议检查清单。"]
    assert geo_depth.polish_paragraphs(lines) == [lines[0], lines[1] + lines[2]]
    assert geo_depth.field_sentences("核实时间；比较材料。", True) == [
        "核实时间。",
        "比较材料。",
    ]


def test_cancel_during_inference(db, deep_case, monkeypatch):
    c, root, _ = deep_case
    job, path = deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    url = root + "/studio/hub/batches/" + path.split("/")[-1] + "/control"
    original = geo_depth.local._chat
    calls = []

    async def cancel(port, request):
        calls.append(request)
        if len(calls) == 1:
            assert (
                ok(c.post(url, json={"action": "cancel", "job": job.id, "attempt": 1}))
                == 1
            )
        return await original(port, request)

    monkeypatch.setattr(geo_depth.local, "_chat", cancel)
    deep.process(db, job)
    assert len(calls) == 1 and job.status == "cancelled" and not job.asset_id


def test_topic_overlap():
    topics = ["松桥水泵的额定扬程是多少？"]
    assert not geo_depth.distinct_topic(
        "如何验证松桥水泵的实际扬程与额定扬程？", topics
    )
    assert geo_depth.distinct_topic("保修期从何时开始？", topics)


def test_remove_orphan_separators():
    assert geo_depth.field_sentences("；核实时间。；比较材料。", True) == [
        "核实时间。",
        "比较材料。",
    ]
    assert geo_depth.field_sentences("若资料不齐；则暂缓判断。", True) == [
        "若资料不齐；则暂缓判断。"
    ]


def test_structured_section_no_tables_or_digits():
    import re

    pattern = geo_depth.section_schema(["核实对象"], 2)["properties"]["核实对象"][
        "pattern"
    ]
    assert re.fullmatch(
        pattern, "应向谁核对适用条件与证明材料？如果资料不同，如何比较两份说明？"
    )
    assert not re.fullmatch(pattern, "|核实|依据|。访客可于9点直接前往现场。")
