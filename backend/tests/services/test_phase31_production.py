"""Editorial signals are not facts or an alternate path around the quality gate."""

import pytest

from backend.services.geo_depth import advisory, safe
from backend.services.geo_field_notes import METHODS, angle, enrich, methods
from backend.services.geo_narrative import time_marks
from backend.services.geo_verification import develop


@pytest.mark.parametrize("rule", METHODS)
def test_conditional_methods_do_not_invent_times(rule):
    for note in rule[2:]:
        assert safe(note) and advisory(note)
        assert not time_marks(note)
        assert note.endswith("。")


def test_notes_need_both_anchors_budget_and_clearance():
    text = "导出后的表格是否还保留原有字段？"
    opts = methods(["可导出CSV。"])

    def add(source, line=text, cap=100, allow=True, past=()):
        paragraphs = [line]
        return enrich(source, paragraphs, past, cap, False, lambda _: allow)

    assert not add(methods(["营业地点以通知为准。"]))
    assert not add(opts, "应向谁核对座位数量？")
    assert not add(opts, "禁止导出表格。")
    assert not add(opts, cap=5)
    assert not add(opts, allow=False)
    a = add(opts)
    b = add(opts, past=[a])
    assert a and b and a != b and not add(opts, past=[a, b])
    lines = [text, a]
    assert not enrich(opts, lines, [], 100, True, lambda _: True)
    assert lines == [text, a]


def test_angle_preserves_scope_and_disagreement():
    a = angle("可查阅原文，进一步厘清文件是否按原格式保存。")
    assert a and a == angle("请问文件按原格式保存吗？")
    for s in (
        "文件不能按原格式保存吗？",
        "若授权到期，文件按原格式保存吗？",
        "副本按原格式保存吗？",
    ):
        assert a != angle(s)


def test_no_second_frame_around_an_indirect_question():
    sentence = "判断前应先确认会议室是否有可用名额。"
    assert develop(sentence, [], [], [], False) == sentence
