"""BE-R2c · A-S5 / A-G6 内容质量分必须由输入内容算出（不得恒定）。

走查残留：内容质量分对「4 段全文」与「1 行短文本」**都是 85**，是固定占位分。
验收：两者得到**不同**分数，且分数由输入内容计算，⛔ 不得写死常量。

根因（两处，本卡修后端侧）：
  1. 前端 `Workspace/index.vue` 曾把 `score: 85` 写死（已由 FE-R1d 改为调用真实接口）；
  2. 后端 `content_audit.audit_content` 原为「100 分起扣」——只要不含敏感词、
     AI 风格不超阈值就恒拿 100 分，与内容长短无关 ⇒ 4 段全文与 1 行短文本同分。
     现改为五维加权（长度 25 / 结构 25 / 可读性 20 / AI 风格 15 / 风险 15）。

鉴别力（变异 → 打红 → 还原 → 转绿）：
  把 `audit_content` 的 `final_score` 改回常量 85 ⇒ 本文件 3 条用例全部打红。
"""

from __future__ import annotations

import pytest

from backend.services.content_audit import (
    AuditMode,
    ContentAuditRequest,
    audit_content,
)

#: 走查用的 4 段全文
LONG_TEXT = (
    "人工智能正在改变内容创作的底层逻辑。首先，生成式模型可以在几秒钟内产出结构完整的初稿。"
    "其次，检索增强让模型能够引用外部权威来源。因此，内容团队需要重新定义自己的价值。"
    "总而言之，人的判断力仍然是决定内容质量的关键。\n"
    "搜索引擎优化不再只是关键词堆砌。值得注意的是，现代检索系统更看重语义相关性和实体覆盖。"
    "从技术角度来看，结构化数据和清晰的信息层级显著影响抓取效率。\n"
    "因此，品牌需要建立长期的内容资产库。此外，跨平台的分发策略也决定了内容能否被更多模型引用。\n"
    "最后，衡量标准应从曝光量转向被引用次数。"
)

#: 走查用的 1 行短文本
SHORT_TEXT = "这是一句很短的话。"


def _score(content: str, mode: AuditMode = AuditMode.STANDARD):
    return audit_content(ContentAuditRequest(content=content, mode=mode))


def test_long_and_short_text_get_different_scores():
    """A-S5 核心：4 段全文 ≠ 1 行短文本。"""
    long_score = _score(LONG_TEXT).score
    short_score = _score(SHORT_TEXT).score

    assert long_score != short_score, (
        f"4 段全文与 1 行短文本得到同一个分（{long_score}）——仍是占位分"
    )
    # 更长的正文信息量更大，分数必须更高（不是靠随机抖动区分）
    assert long_score > short_score


def test_score_is_not_a_constant_across_inputs():
    """A-S5：三种差异明显的输入给出三个不同的分，杜绝任何写死常量。"""
    inputs = [
        SHORT_TEXT,
        "我们做了一个东西。它很好用。",  # 两句话，无结构
        LONG_TEXT,
    ]
    scores = [_score(text).score for text in inputs]
    assert len(set(scores)) == len(scores), f"分数出现重复（疑似常量）: {scores}"
    assert 85 not in scores or len(set(scores)) == len(scores)


def test_score_dimensions_are_returned_and_sum_to_score():
    """A-S5：响应带五维打分口径，且各维之和等于总分（可复核，不是黑盒常量）。"""
    result = _score(LONG_TEXT)
    stats = result.statistics
    dims = stats["quality_dimensions"]
    caps = stats["quality_dimension_max"]

    assert set(dims) == {"length", "structure", "readability", "ai_style", "risk"}
    assert sum(caps.values()) == 100
    assert sum(dims.values()) == result.score

    # 每一项都不得超过自己的满分
    for key, value in dims.items():
        assert 0 <= value <= caps[key], f"{key} 超出区间: {value}/{caps[key]}"

    assert "score_basis" in stats and "非占位常量" in stats["score_basis"]


def test_short_text_is_penalized_on_length_and_structure():
    """A-S5：短文本必须在长度/结构维度上被真实扣分（不是靠随机差异拉开）。"""
    long_dims = _score(LONG_TEXT).statistics["quality_dimensions"]
    short_dims = _score(SHORT_TEXT).statistics["quality_dimensions"]

    assert short_dims["length"] < long_dims["length"], "短文本的长度分不应高于全文"
    assert short_dims["structure"] < long_dims["structure"], "短文本的结构分不应高于全文"
    assert short_dims["length"] == 0, "9 字短文本的信息量分应为 0"


def test_sensitive_word_reduces_score_via_risk_dimension():
    """A-S5：风险维度由真实检测驱动 —— 含敏感词的内容分数必须更低。"""
    clean = "这是一段用于对比的普通正文。内容结构完整。语气平和。没有风险词汇。"
    risky = clean + "这里提到赌博相关内容。"

    clean_result = _score(clean)
    risky_result = _score(risky)

    assert risky_result.score < clean_result.score
    assert risky_result.statistics["quality_dimensions"]["risk"] < 15
    assert any(i.type == "sensitive_word" for i in risky_result.issues)


@pytest.mark.parametrize("mode", [AuditMode.STRICT, AuditMode.STANDARD, AuditMode.LENIENT])
def test_score_in_valid_range_for_all_modes(mode):
    """三种审核模式都必须给出 0-100 的分，且短文本不拿满分。"""
    short = _score(SHORT_TEXT, mode)
    assert 0 <= short.score <= 100
    assert short.score < 100, f"{mode} 模式下 1 行短文本不该拿满分"
