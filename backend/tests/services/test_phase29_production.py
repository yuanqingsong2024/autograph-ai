"""Phase 29: synthetic drafts only. Exercise the same paths as the editor."""

import pytest

from backend.services import geo_chapters, geo_depth
from backend.services.geo_narrative import (
    ProseGuard,
    questions,
    time_marks,
    unknown_times,
)
from backend.services.geo_revision_suggestions import review
from backend.tests.services import test_phase28_production as prev

db, site, monthly, deep_case = prev.db, prev.site, prev.monthly, prev.deep_case
deep, ok = prev.deep, prev.ok


@pytest.mark.parametrize(
    "label",
    [
        "周日下午三点半",
        "周五",
        "上午９点",
        "十五分钟",
        "星期一",
        "三个月",
        "两天",
        "六月三日",
        "十二点一刻",
        "2026-11-15",
        "19:26",
        "2026年8月2日",
        "七个工作日",
        "凌晨",
        "半小时",
    ],
)
def test_source_times_in_questions_and_hypotheses(label):
    body = f"假设{label}开放，是否需要预约？"
    assert unknown_times(body, [])
    assert unknown_times(body, [f"已核实{label}开放。"]) == []
    assert ProseGuard(["只接受电话预约。"]).reject(body)


def test_times_preserve_units_and_context():
    assert time_marks("合同的第一点和这一点是否一致？") == ()
    assert time_marks("2026-11-15 19:26") == ("2026-11-15", "19:26")
    assert unknown_times("下午九点", ["上午九点开放。"]) == ["下午九点"]
    assert unknown_times("周日下午三点", ["周日上午三点", "周三下午三点"]) == [
        "周日下午三点"
    ]
    assert unknown_times("提前3个月", ["提前3天"]) == ["3个月"]
    assert questions("能否入场？是否预约？另行核实。如何调整？") == (3, 2)


def test_reject_false_premise_without_changing_the_gate():
    guard = ProseGuard(["云页协作区可以导出CSV文件。"])
    assert guard.reject("假设某一场景中云页协作区不支持导出CSV文件功能，如何判断？")
    assert guard.reject("如果提前三天预约，是否仍能提交？")
    assert not guard.reject("云页协作区可以导出CSV文件吗？")
    assert guard.cuts == {"time": 1, "claim": 1}


def test_editor_keeps_quoted_text_and_avoids_inventing_an_answer():
    quote = "周四上午九点开放。"
    members = [
        {"entry_type": "fact", "content": quote, "source_ids": [1], "revision_id": 11},
        {
            "entry_type": "prohibited_claim",
            "content": "下午十点",
            "source_ids": [2],
            "revision_id": 12,
        },
        {
            "entry_type": "fact",
            "content": "下午十点",
            "source_ids": [],
            "revision_id": 13,
        },
    ]
    lines = [
        quote,
        "若下午十点才到，应该向谁核实？",
        "场地是否变更？材料是否齐备？",
        "怎么办？问谁？看哪里？",
        "“通知是否修改？申请是否恢复？”",
    ]
    result = review("\n".join(lines), members, {})
    assert [x["line"] for x in result] == [2, 3, 4]
    a, b, c = result
    assert a["after"] is None and a["missing_times"] == ["下午十点"]
    assert a["references"] == [{"revision": 11, "text": quote}]
    assert b["after"] == "可分别核实场地是否变更，以及材料是否齐备。"
    assert c["after"] is None and c["question_run"] == 3


def test_review_uses_current_snapshot(db, deep_case):
    c, _, _ = deep_case
    job, path = deep.create(db, deep_case)
    deep.process(db, job)
    row = ok(c.get(path))["items"][0]
    cmd = {
        "version_id": row["version_id"],
        "content": "如果周四下午三点半开放，该如何进行核实？",
    }
    url = f"{path}/jobs/{job.id}/editor/suggestions"
    resp = c.post(url, json=cmd)
    assert resp.headers["cache-control"] == "no-store"
    risk = ok(resp)[0]
    assert (
        risk["after"] is None
        and risk["references"]
        and risk["missing_times"] == ["周四下午三点半"]
    )
    assert (
        c.post(url, json=dict(cmd, version_id=cmd["version_id"] + 1)).status_code == 409
    )


@pytest.mark.asyncio
async def test_paragraph_proposal_rejects_new_times_even_on_retry(monkeypatch):
    async def reply(port, body):
        fields = body["format"]["properties"]
        return (
            dict.fromkeys(fields, "假设周四下午三点开放，需核对变更后的凭证。"),
            "",
            15,
        )

    monkeypatch.setattr(geo_depth.local, "_chat", reply)
    with pytest.raises(ValueError):
        await geo_chapters.propose(
            "paragraph",
            "出行说明",
            "假设情况临时有变，可联系现场人员核对材料。",
            ["周三开放。", "凭票入场。"],
            {},
            [],
        )


def test_ineligible_checkpoint_content_is_not_reused():
    sources = ["每周三开放。", "凭票入场。"]
    guard = ProseGuard(sources)
    assert guard.reject("核对预约条件。假设在周四到达，如何核实？")
    assert not guard.reject("可以对照周三的开放安排和预约条件。")


def test_generalising_a_scenario_never_changes_a_directive():
    guard = ProseGuard(["周末上午9点开门。"])
    assert guard.reason("周末开放时间是否有变？") is None
    check = "如果访客在周五上午十点完成预约，应核实什么条件？"
    clean = guard.generalise(check)
    assert clean == "如果访客在某个时段完成预约，应核实什么条件？"
    assert not guard.reason(clean)
    for line in (
        "周五上午十点办理预约。",
        "若必须在周五完成预约，请向谁确认？",
        "假设周五和周三有差异，应如何判断？",
    ):
        assert guard.generalise(line) == line
        assert guard.reject(line)


def test_indirect_speech_remains_an_open_check():
    from backend.services.geo_narrative import clean_question, narrate

    a = "如果规格有变化，您的订单是否仍然有效？"
    revised = narrate(a)
    assert revised.startswith("如果规格有变化，") and "您的订单是否仍然有效" in revised
    assert revised.endswith("。")
    for sentence in (
        "现场是否必须立即停止使用设备？",
        "是否确认“已提交”的含义？",
        "如果您的申请被退回，您觉得应该如何处理？",
        "已签收全部材料。",
    ):
        assert narrate(sentence) == sentence
    assert (
        clean_question("名额不足时是否还能申请呢外，还要提交哪些证明？")
        == "名额不足时是否还能申请呢？"
    )


@pytest.mark.asyncio
async def test_dual_diagnostics_do_not_include_rejected_body(monkeypatch):
    import asyncio

    async def draft(*args, secondary=False, **kw):
        return {
            "writing": {"rank_score": 97, "review_cuts": {"time": 2, "claim": 1}},
            "title": "保留" if not secondary else "拒绝",
        }

    def validate(row):
        if row["title"] == "拒绝":
            raise ValueError("保密：被拒正文不应回传")
        return row["title"], "首稿正文", {}

    monkeypatch.setattr(geo_depth, "compose", draft)
    result = await geo_depth.choose(
        ([], [], 2000, {}, {"compare": True}, [], "", None, None, None),
        "geo-qwen:7b",
        {},
        validate,
        asyncio.get_running_loop().time() + 60,
    )
    comparison = result["writing"]["comparison"]
    assert comparison["qualified"] == 1 and comparison["scores"] == [97]
    assert comparison["guarded"] == [{"time": 2, "claim": 1}]
    assert "保留已合格首稿" in comparison["reason"]
    assert "保密" not in str(result) and "_candidates" not in result


def test_comparison_library_never_supplies_a_calendar_fact():
    from backend.services.geo_verification import CONTRASTS, develop

    guard = ProseGuard(["某展馆接受预约。"])
    for _, primary, alternative in CONTRASTS:
        for hint in (primary, alternative):
            assert not time_marks(hint)
            assert not guard.reason(hint)
    line = "如果工作日安排变化，是否还要确认开放条件？"
    expanded = develop(line, [], [], [], False)
    assert expanded != line and not guard.reason(expanded)


def test_calendar_exception_and_effective_date_share_one_comparison():
    from backend.services.geo_verification import develop

    # Isolate the calendar topic: a sentence mentioning a version or a plan
    # can legitimately use that separate comparison instead.
    line = "如果工作日有变化，新的开放时间是什么？"
    date = "请问该事项的生效日期是否有变化？"
    first = develop(date, [], [], [], False)
    assert first != date
    assert develop(line, [], [first], [], False) == line
    other_chapter = develop(line, [first], [], [], False)
    assert other_chapter != line
    assert develop(date, [], [], [other_chapter], True) == date
    assert develop(line, [first, other_chapter], [], [], False) == line
