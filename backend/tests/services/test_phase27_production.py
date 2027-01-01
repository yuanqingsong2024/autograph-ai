"""Synthetic regression cases for evidence checks, scheduling and delivery."""

from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from backend.services import geo_depth, geo_inspection, geo_summary
from backend.services.geo_revision_report import style_report
from backend.services.geo_revision_suggestions import review
from backend.tests.services import test_phase26_workflow as prev
from backend.workers import geo_generation_worker as worker

db, site, monthly, deep_case = prev.db, prev.site, prev.monthly, prev.deep_case
deep, ok = prev.deep, prev.ok


def test_evidence_questions_preserve_quotes_and_advice():
    phrase = "如何确保信息仍然有效？"
    assert "记录" in geo_depth.evidence_question(phrase)
    for text in ["保修期为两年。", "如何确保“预约”仍然有效？", "请核对合同是否有效？"]:
        assert geo_depth.evidence_question(text) == text
    assert geo_depth.reader_voice("请问保修期是否有效？") == "保修期是否有效？"
    assert geo_depth.reader_voice("务必停止操作。") == "务必停止操作。"


def test_only_mask_simple_quantities_in_prompt():
    fact = "R12件号，扬程为18.5米，保修24个月。"
    assert (
        geo_depth.quantity_context(fact)
        == "R12件号，扬程为〔数值见原文〕米，保修〔数值见原文〕个月。"
    )
    warning = "如果发现异常，应立即停止使用。"
    assert geo_depth.evidence_question(warning) == warning
    assert "核对哪些材料" in geo_depth.evidence_question("如果发生变化，应如何处理？")


def test_review_blocks_facts_inventions_and_distant_repeats():
    fact = "松桥水泵的保修期为24个月。"
    refs = [
        {"content": fact, "entry_type": "fact", "source_ids": [1], "revision_id": 2}
    ]
    repeated = "现场查验前可以先核实设备使用条件。"
    rows = review(
        f"{fact}\n众所周知，松桥水泵的保修期为36个月。\n{repeated}\n众所周知，实测结果表明性能更优。是否需要比较？\n{repeated}\n是否需要提供内部报告？",
        refs,
        {},
    )
    risks = {r["line"]: " ".join(r["reasons"]) for r in rows}
    assert 1 not in risks and 2 in risks and "实测结果" in risks[4]
    assert "第 3 行" in risks[5] and 6 not in risks
    assert all(r["after"] is None for r in rows)


def test_style_score_only_considers_explicit_preferences():
    quote = "旧版禁止修改。"
    rules = {"avoid": ["禁止"], "standards": {"旧版": "新版"}, "ending": "question"}
    assert style_report(quote, rules, [quote]) == {"checks": [], "score": None}
    assert style_report(quote + "\n新版可以预约吗？", rules, [quote])["score"] == 100
    bad = style_report("旧版禁止预约。", rules)
    assert bad["score"] == 0 and all(r["hint"] for r in bad["checks"])


def test_pinned_style_version(db, deep_case):
    c, base, _ = deep_case
    assert (
        c.put(
            base + "/studio/publication",
            json={
                "rules": {"ending": "question", "guidance": "面向新用户"},
                "layout": {},
            },
        ).status_code
        == 200
    )
    job, path = deep.create(db, deep_case)
    deep.process(db, job)
    item = ok(c.get(path))["items"][0]
    url = f"{path}/jobs/{job.id}/editor/style"
    payload = {"content": "本次预约时间尚待核实。", "version_id": item["version_id"]}
    res = c.post(url, json=payload)
    assert res.headers["Cache-Control"] == "no-store"
    assert any(not r["passed"] and "收尾" in r["name"] for r in ok(res)["checks"])
    assert (
        c.post(url, json=dict(payload, version_id=item["version_id"] + 1)).status_code
        == 409
    )


async def test_retry_paragraph_preserves_rules_without_adjacent_prose(monkeypatch):
    from backend.services import geo_chapters

    calls = []

    async def reply(port, payload):
        calls.append(payload["messages"][0]["content"])
        assert list(payload["format"]["properties"]) == ["p0"]
        out = (
            "扬程标注为特定值米，具体依据还需确认。"
            if len(calls) == 1
            else "如果规格有变，如何核对参数和适用范围？"
        )
        return {"p0": out}, "", 21

    monkeypatch.setattr(geo_depth.local, "_chat", reply)
    rules = {"上文": "前段测试标识", "下文": "后段测试标识", "avoid": ["不可用词"]}
    result = await geo_chapters.propose(
        "paragraph",
        "核实条件",
        "请确认原始的设备参数是否与现有规格一致？",
        [],
        rules,
        [],
    )
    assert len(calls) == 2 and "核对参数" in result
    assert "不可用词" in calls[1] and "前段测试标识" not in calls[1]
    assert rules["上文"] in calls[0] and rules["下文"] in calls[0]


def test_weighted_eta_and_priority(monkeypatch):
    for k, v in {
        "GEO_LOCAL_ADAPTIVE": "1",
        "GEO_LOCAL_SLOTS": "2",
        "GEO_GENERATION_MODE": "ollama",
        "GEO_LOCAL_MULTI_MODEL": "1",
    }.items():
        monkeypatch.setenv(k, v)

    def job(priority=0, depth=2000):
        return SimpleNamespace(
            generation_type="article",
            status="queued",
            created_at=datetime.now(UTC),
            quality_report={},
            input_params={"_priority": priority, "depth": depth},
        )

    big = job(1, 4000)
    small = job(1)
    later = job()
    assert geo_inspection.eta([big, small, later]) == {
        "seconds": 360,
        "pending": 3,
        "fallback": 3,
        "slots": 2,
        "serial_seconds": 480,
        "delayed": 0,
    }
    later.input_params["_not_before"] = datetime.now(UTC).timestamp() + 600
    assert geo_inspection.eta([later, small])["seconds"] >= 719
    rows = [big, small, later]
    monkeypatch.setattr(
        worker,
        "_queue",
        lambda db: SimpleNamespace(
            limit=lambda n: SimpleNamespace(all=lambda: rows[:n])
        ),
    )
    monkeypatch.setattr(geo_depth, "capacity", lambda opts: nullcontext(True))
    with worker._dispatch(None) as picked:
        assert picked is small
    big.created_at -= timedelta(minutes=3)
    with worker._dispatch(None) as picked:
        assert picked is big
    big.created_at = datetime.now(UTC)
    small.input_params["_priority"] = 0
    with worker._dispatch(None) as picked:
        assert picked is big


def test_paginated_delivery_preserves_order_escape_and_pdf_breaks(monkeypatch):
    from backend.services import geo_documents

    doc = {
        "label": "合成",
        "items": [{"title": f"<稿{i}>", "content": "文"} for i in range(9)],
    }
    ticket = SimpleNamespace(created=100, expires=999, state="pending")
    html = geo_summary.report(doc, ticket, None, "acceptance").body.decode()
    assert html.count("data-report-sheet=") == 4 and "<稿" not in html
    assert html.index("&lt;稿8&gt;</b>") > html.index('data-report-sheet="4"')
    assert "验收人：" in html.split('data-report-sheet="4"')[1]
    captured = []

    def capture(rows):
        captured.extend(rows)
        return b"pdf"

    monkeypatch.setattr(geo_documents, "pdf", capture)
    geo_summary.pdf_report(html, "#075c5a", None)
    assert captured.count(("break", "")) == 3
