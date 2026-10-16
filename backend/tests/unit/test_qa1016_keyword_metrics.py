"""QA-1016 回归：BUG-007（KW-01）意图分布 ≤100%；BUG-008（KW-02）无 SERP 数据不输出 0/极易。"""
import asyncio

from backend.services.keyword_research_service import KeywordResearchService


def test_intent_distribution_never_exceeds_100(monkeypatch):
    svc = KeywordResearchService()
    many = [f"AI写作相关词{i}" for i in range(30)]

    async def related(seed, lang):
        return {"keywords": many}

    async def empty(seed, lang):
        return {"keywords": []}

    monkeypatch.setattr(svc, "_expand_from_related_search", related)
    monkeypatch.setattr(svc, "_expand_from_semantic", empty)
    monkeypatch.setattr(svc, "_expand_long_tail", empty)
    res = asyncio.run(svc.expand_keywords("AI写作", max_results=10))
    dist = res["intent_distribution"]
    assert all(0 <= v <= 100 for v in dist.values()), dist
    assert sum(dist.values()) <= 100.0 + 1e-6
    assert dist["related"] == 100.0


def test_difficulty_without_serp_data_is_unknown(monkeypatch):
    svc = KeywordResearchService()

    async def no_results(keyword, num=10):
        return []

    monkeypatch.setattr(svc, "_get_search_results", no_results)
    res = asyncio.run(svc.analyze_keyword_difficulty("AI写作工具"))
    assert res["difficulty_score"] is None
    assert res["difficulty_level"] == "未知"
    assert res["data_available"] is False


def test_difficulty_with_serp_data_scores(monkeypatch):
    svc = KeywordResearchService()

    async def some(keyword, num=10):
        return [{"domain": "zhihu.com", "url": "https://zhihu.com/q/1"}] * 5

    monkeypatch.setattr(svc, "_get_search_results", some)
    res = asyncio.run(svc.analyze_keyword_difficulty("AI写作工具"))
    assert res["data_available"] is True
    assert isinstance(res["difficulty_score"], int)
