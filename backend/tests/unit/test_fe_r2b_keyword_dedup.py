"""FE-R2b · N10 扩展问题「去空格后相同即判重」回归测试。

缺陷（走查原始记录）：GEO 问题扩展同时产出
「如何QA走查-B-搜索引擎优化」（`_expand_from_semantic` 模板 `f"如何{keyword}"`）
与「如何 QA走查-B-搜索引擎优化」（`_expand_long_tail` 模板 `"如何 {kw}"`），
两者仅差一个空格，精确字符串判重当成两条不同问题 ⇒ 列表里出现近重复问题。

修复口径：`expand_keywords` 的唯一性签名改为 `_dedup_signature()` ——
去掉**全部空白字符**（含全角空格）+ 统一小写。

鉴别力：
- 把签名改回 `kw` 精确比较 ⇒ `test_howto_variants_with_space_deduped` 转红；
- 只去半角空格、不去全角/制表符 ⇒ `test_fullwidth_space_also_deduped` 转红；
- 误删正常的不同问题（去重过头）⇒ `test_distinct_questions_are_kept` 转红。
"""

import asyncio

import pytest

from backend.services.keyword_research_service import KeywordResearchService


def _service(monkeypatch, semantic_kws, longtail_kws) -> KeywordResearchService:
    """把三个扩展策略替换为固定返回，隔离外部网络与随机性。"""
    svc = KeywordResearchService(allow_related_search=False)

    async def related(seed, lang):
        return {"keywords": []}

    async def semantic(seed, lang):
        return {"keywords": list(semantic_kws)}

    async def longtail(seed, lang):
        return {"keywords": list(longtail_kws)}

    monkeypatch.setattr(svc, "_expand_from_related_search", related)
    monkeypatch.setattr(svc, "_expand_from_semantic", semantic)
    monkeypatch.setattr(svc, "_expand_long_tail", longtail)
    return svc


def _expand(svc: KeywordResearchService, seed: str, max_results: int = 200):
    return asyncio.run(svc.expand_keywords(seed, max_results=max_results, language="zh"))


def test_howto_variants_with_space_deduped(monkeypatch) -> None:
    """核心缺陷：`如何X` 与 `如何 X` 只差一个空格 ⇒ 只能留一条。"""
    svc = _service(
        monkeypatch,
        semantic_kws=["如何QA走查-B-搜索引擎优化"],
        longtail_kws=["如何 QA走查-B-搜索引擎优化"],
    )
    res = _expand(svc, "QA走查-B-搜索引擎优化")
    keywords = res["keywords"]

    signatures = {svc._dedup_signature(k) for k in keywords}
    assert len(signatures) == len(keywords), f"扩展结果仍有仅差空格的近重复：{keywords}"
    matching = [k for k in keywords if svc._dedup_signature(k) == "如何qa走查-b-搜索引擎优化"]
    assert len(matching) == 1, f"应只保留一条「如何…」变体，实际：{matching}"


def test_fullwidth_space_also_deduped(monkeypatch) -> None:
    """全角空格（U+3000）与制表符同样算空白 —— 只去半角空格的实现会漏。"""
    svc = _service(
        monkeypatch,
        semantic_kws=["如何\u3000QA走查"],
        longtail_kws=["如何\tQA走查"],
    )
    keywords = _expand(svc, "QA走查")["keywords"]
    matching = [k for k in keywords if svc._dedup_signature(k) == "如何qa走查"]
    assert len(matching) == 1, f"全角空格/制表符变体未被判重：{keywords}"


def test_case_insensitive_deduped(monkeypatch) -> None:
    """英文大小写变体（`How to X` / `how to x`）同样判重。"""
    svc = _service(
        monkeypatch,
        semantic_kws=["How To GEO Audit"],
        longtail_kws=["how to geo audit"],
    )
    keywords = _expand(svc, "GEO Audit", max_results=200)["keywords"]
    assert len(keywords) == 1, f"大小写变体未判重：{keywords}"


def test_distinct_questions_are_kept(monkeypatch) -> None:
    """去重不得过头：语义不同的扩展问题必须全部保留。"""
    distinct = ["QA走查是什么", "QA走查怎么做", "QA走查多少钱", "QA走查 对比"]
    svc = _service(monkeypatch, semantic_kws=distinct, longtail_kws=[])
    keywords = _expand(svc, "QA走查", max_results=200)["keywords"]
    for item in distinct:
        assert item in keywords, f"不同问题被误删：{item}（结果：{keywords}）"


def test_signature_strips_all_whitespace(monkeypatch) -> None:
    """签名本身的口径断言（变异锚点：改回精确比较 ⇒ 两串签名不同，转红）。"""
    svc = _service(monkeypatch, [], [])
    a = svc._dedup_signature("如何QA走查-B-搜索引擎优化")
    b = svc._dedup_signature("如何 QA走查-B-搜索引擎优化")
    c = svc._dedup_signature("  如何\tQA走查-B-搜索引擎优化\u3000")
    assert a == b == c


def test_dedup_keeps_first_occurrence_order(monkeypatch) -> None:
    """判重保留首次出现的那条（顺序稳定，便于页面展示不跳动）。"""
    svc = _service(
        monkeypatch,
        semantic_kws=["如何QA走查"],
        longtail_kws=["如何 QA走查"],
    )
    keywords = _expand(svc, "QA走查")["keywords"]
    assert keywords[0] == "如何QA走查", f"应保留首次出现形式，实际首条：{keywords[0]}"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("a b", "ab"),
        ("a\u3000b", "ab"),
        ("a\tb\nc", "abc"),
        ("AB", "ab"),
    ],
)
def test_dedup_signature_normalization(monkeypatch, raw, expected) -> None:
    svc = _service(monkeypatch, [], [])
    assert svc._dedup_signature(raw) == expected
