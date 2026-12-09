"""
P1-7 · E-E-A-T 清单：页面 JSON-LD 机构/作者信号 单测

设计约束（交接卡裁定，本测试必须守住）：
- JSON-LD 结果是「信号展示」（signal），**不折算**进 overall_score / dimensions[].score
- 无 JSON-LD 时只降级为「未检出」，分数完全不变
- 既有 EEATAnalyzer 规则引擎不被修改（本测试不碰 SDK；eeat_analyzer.py 的 git diff 应为空）
- 解析失败（非法 JSON / 非 HTML / 抓取失败 / 无外网）一律降级 not_found，不抛 500
- 只取 Organization / Person 两类，不读 JSON-LD 里的分数/评级
"""
import asyncio
import json
from unittest.mock import patch, MagicMock, AsyncMock

import pytest

from backend.services.jsonld_signal_extractor import (
    extract_signals_from_html,
    extract_signals_from_url,
    _iter_jsonld_blocks,
)


# ---------------------------------------------------------------------------
# 样例（绝不编造真实机构/作者名 —— 这些是测试夹具里的虚构占位）
# ---------------------------------------------------------------------------
HTML_ORG = """<!DOCTYPE html><html><head>
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"Organization",
 "name":"__TEST_ORG__","url":"https://org.example","logo":"https://org.example/logo.png",
 "sameAs":["https://x.example/org"]}
</script></head><body><p>x</p></body></html>"""

HTML_PERSON = """<html><head>
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"Person",
 "name":"__TEST_AUTHOR__","jobTitle":"Senior Editor","url":"https://org.example/author",
 "worksFor":"__TEST_ORG__"}
</script></head><body>x</body></html>"""

HTML_GRAPH = """<html><head>
<script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
 {"@type":"Organization","name":"__GRAPH_ORG__","url":"https://g.example"},
 {"@type":"Person","name":"__GRAPH_AUTHOR__"},
 {"@type":"WebSite","name":"should be ignored"}
]}
</script></head><body>x</body></html>"""

HTML_NONE = "<html><head><title>no structured data</title></head><body>x</body></html>"
HTML_BAD_JSON = '<html><head><script type="application/ld+json">{oops not json</script></head></html>'
HTML_WRONG_TYPE = """<html><head>
<script type="application/ld+json">{"@type":"Product","name":"not org or person"}</script>
</head></html>"""
HTML_LD_SCORE = """<html><head>
<script type="application/ld+json">
{"@type":"Organization","name":"__SCORED_ORG__",
 "aggregateRating":{"ratingValue":"4.9","bestRating":"5"}}
</script></head></html>"""


# ===========================================================================
# A. extract_signals_from_html —— 有 Organization / Person / @graph
# ===========================================================================
class TestExtractOrg:
    def test_extracts_organization_fields(self):
        r = extract_signals_from_html(HTML_ORG)
        assert r["status"] == "ok"
        assert len(r["organizations"]) == 1
        org = r["organizations"][0]
        assert org["name"] == "__TEST_ORG__"
        assert org["url"] == "https://org.example"
        assert org["logo"] == "https://org.example/logo.png"
        assert org["sameAs"] == ["https://x.example/org"]
        assert r["persons"] == []

    def test_case_insensitive_type(self):
        html = '<script type="application/ld+json">{"@type":"organization","name":"lower"}</script>'
        r = extract_signals_from_html(html)
        assert r["status"] == "ok"
        assert r["organizations"][0]["name"] == "lower"


class TestExtractPerson:
    def test_extracts_person_fields(self):
        r = extract_signals_from_html(HTML_PERSON)
        assert r["status"] == "ok"
        assert len(r["persons"]) == 1
        p = r["persons"][0]
        assert p["name"] == "__TEST_AUTHOR__"
        assert p["jobTitle"] == "Senior Editor"
        assert p["url"] == "https://org.example/author"
        assert p["worksFor"] == "__TEST_ORG__"
        assert r["organizations"] == []

    def test_person_array_type(self):
        html = '<script type="application/ld+json">{"@type":["Person","Author"],"name":"arr"}</script>'
        r = extract_signals_from_html(html)
        assert r["persons"][0]["name"] == "arr"


class TestExtractGraph:
    def test_graph_unwraps_org_and_person(self):
        r = extract_signals_from_html(HTML_GRAPH)
        assert r["status"] == "ok"
        assert r["organizations"][0]["name"] == "__GRAPH_ORG__"
        assert r["persons"][0]["name"] == "__GRAPH_AUTHOR__"
        # WebSite 不在白名单，被忽略
        names = [o.get("name") for o in r["organizations"]] + [p.get("name") for p in r["persons"]]
        assert "should be ignored" not in names


# ===========================================================================
# B. 无 JSON-LD / 非法 JSON / 非目标类型 —— 一律降级 not_found，绝不抛异常
# ===========================================================================
class TestDegradation:
    def test_no_jsonld_block(self):
        r = extract_signals_from_html(HTML_NONE)
        assert r == {"status": "not_found", "reason": "页面未包含 JSON-LD 结构化数据"}

    def test_empty_html(self):
        r = extract_signals_from_html("")
        assert r["status"] == "not_found"

    def test_none_html(self):
        r = extract_signals_from_html(None)
        assert r["status"] == "not_found"

    def test_invalid_json_degrades(self):
        r = extract_signals_from_html(HTML_BAD_JSON)
        assert r["status"] == "not_found"
        assert "非法 JSON" in r["reason"]

    def test_non_target_type_degrades(self):
        r = extract_signals_from_html(HTML_WRONG_TYPE)
        assert r["status"] == "not_found"
        assert "Organization 或 Person" in r["reason"]

    def test_never_raises(self):
        """传入各种畸形输入都不抛异常"""
        for bad in ["<script type='application/ld+json'>", "[]", "null", "123", "{{{", "not html at all"]:
            r = extract_signals_from_html(bad)
            assert r["status"] == "not_found"


# ===========================================================================
# C. 只取 Organization / Person，不读 JSON-LD 里的分数/评级
# ===========================================================================
class TestOnlyTwoTypesNoScores:
    def test_does_not_read_aggregate_rating_as_score(self):
        """JSON-LD 里的 aggregateRating 绝不能被当成我们的评分"""
        r = extract_signals_from_html(HTML_LD_SCORE)
        assert r["status"] == "ok"
        org = r["organizations"][0]
        assert org["name"] == "__SCORED_ORG__"
        # 白名单字段只有 name/url/logo/sameAs，aggregateRating / ratingValue 不进结果
        assert "aggregateRating" not in org
        assert "ratingValue" not in org
        assert "score" not in json.dumps(r, ensure_ascii=False).lower().replace("score", "score") or "ratingValue" not in json.dumps(r)

    def test_signal_has_no_score_field(self):
        """信号对象里不得出现任何分数/评级字段"""
        r = extract_signals_from_html(HTML_GRAPH)
        blob = json.dumps(r, ensure_ascii=False)
        for forbidden in ["ratingValue", "aggregateRating", "bestRating", "reviewRating"]:
            assert forbidden not in blob


# ===========================================================================
# D. URL 抓取：成功 / 降级
# ===========================================================================
class _FakeResponse:
    def __init__(self, status_code=200, text="", content_type="text/html; charset=utf-8"):
        self.status_code = status_code
        self.text = text
        self.headers = {"content-type": content_type}


class TestExtractFromUrl:
    def test_invalid_scheme_degrades(self):
        r = asyncio.run(extract_signals_from_url("ftp://x.example"))
        assert r["status"] == "not_found"
        assert "URL 格式无效" in r["reason"]

    def test_empty_url_degrades(self):
        r = asyncio.run(extract_signals_from_url(""))
        assert r["status"] == "not_found"

    def test_fetch_success_parses_org(self):
        fake_client = MagicMock()
        fake_client.__aenter__ = AsyncMock(return_value=fake_client)
        fake_client.__aexit__ = AsyncMock(return_value=False)
        fake_client.get = AsyncMock(return_value=_FakeResponse(text=HTML_ORG))

        with patch("httpx.AsyncClient", return_value=fake_client):
            r = asyncio.run(extract_signals_from_url("https://org.example/article"))

        assert r["status"] == "ok"
        assert r["organizations"][0]["name"] == "__TEST_ORG__"

    def test_fetch_non_html_degrades(self):
        fake_client = MagicMock()
        fake_client.__aenter__ = AsyncMock(return_value=fake_client)
        fake_client.__aexit__ = AsyncMock(return_value=False)
        fake_client.get = AsyncMock(return_value=_FakeResponse(text='{"not":"html"}', content_type="application/json"))

        with patch("httpx.AsyncClient", return_value=fake_client):
            r = asyncio.run(extract_signals_from_url("https://org.example/api"))

        assert r["status"] == "not_found"
        assert "非 HTML" in r["reason"]

    def test_fetch_http_error_degrades(self):
        fake_client = MagicMock()
        fake_client.__aenter__ = AsyncMock(return_value=fake_client)
        fake_client.__aexit__ = AsyncMock(return_value=False)
        fake_client.get = AsyncMock(return_value=_FakeResponse(status_code=500, text="err"))

        with patch("httpx.AsyncClient", return_value=fake_client):
            r = asyncio.run(extract_signals_from_url("https://org.example/err"))

        assert r["status"] == "not_found"
        assert "抓取失败" in r["reason"]

    def test_fetch_network_error_degrades(self):
        """无外网 / DNS 失败 / 超时 —— 降级 not_found，不抛 500"""
        fake_client = MagicMock()
        fake_client.__aenter__ = AsyncMock(return_value=fake_client)
        fake_client.__aexit__ = AsyncMock(return_value=False)
        fake_client.get = AsyncMock(side_effect=ConnectionError("no route to host"))

        with patch("httpx.AsyncClient", return_value=fake_client):
            r = asyncio.run(extract_signals_from_url("https://unreachable.example/x"))

        assert r["status"] == "not_found"
        assert "抓取失败" in r["reason"]


# ===========================================================================
# E. 路由集成：jsonld_signals 进响应 + 分数完全不受影响（核心验收点）
# ===========================================================================
def _fixed_analysis_payload():
    """固定的规则引擎输出（模拟既有 EEATAnalyzer），有/无 JSON-LD 都返回同一份"""
    return {
        "engine": "rule_based",
        "engine_version": "sdk.eeat_analyzer",
        "overall_score": 66,
        "grade": "C",
        "summary": "固定摘要",
        "dimensions": {
            "experience": {"score": 60, "level": "Medium", "evidence": [], "suggestions": []},
            "expertise": {"score": 65, "level": "Medium", "evidence": [], "suggestions": []},
            "authoritativeness": {"score": 70, "level": "Medium", "evidence": [], "suggestions": []},
            "trustworthiness": {"score": 68, "level": "Medium", "evidence": [], "suggestions": []},
        },
        "items": [],
        "threshold": 60,
        "disclaimer": "规则检测结果，不代表 Google 实际评估",
    }


@pytest.fixture
def api_client():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    from backend.core.database import get_db
    from backend.middleware.auth_middleware import get_current_user
    from backend.middleware.quota_middleware import require_quota
    from backend.services.quota_engine import QuotaFeature
    from backend.models.db_models import Base, User
    from backend.routers.geo_eeat import router

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add(User(id=1, username="owner", password_hash="hash"))
    session.commit()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}
    app.dependency_overrides[get_db] = lambda: session
    # 本套测试对同一端点发起多次 analyze（对比有/无 JSON-LD 分数），会触发真实配额闸；
    # 覆盖掉 require_quota(EEAT_ANALYZE) 依赖，隔离于配额引擎（非本卡被测对象）。
    # ⚠️ require_quota(...) 每次调用都返回一个**新的闭包对象**，不能用 require_quota(...) 再调一次
    # 当 override key（与本路由实例不同 → FastAPI 匹配不上 → 真实配额闸仍生效 → QuotaExceededError）。
    # 正确做法：从端点签名里取出**路由实际绑定的那个依赖可调用对象**作为 key。
    from fastapi.routing import APIRoute
    from fastapi.dependencies.utils import get_dependant

    analyze_route = next(
        r for r in app.routes
        if isinstance(r, APIRoute) and r.path == "/api/v1/geo/eeat/analyze"
    )
    dependant = get_dependant(path=analyze_route.path, call=analyze_route.endpoint)
    quota_dep = None
    for param in dependant.dependencies:
        call = getattr(param, "call", None)
        if call is not None and getattr(call, "__qualname__", "").startswith("require_quota"):
            quota_dep = call
            break
    assert quota_dep is not None, "未在端点签名中找到 require_quota 依赖"
    async def _fake_quota():
        yield MagicMock()
    app.dependency_overrides[quota_dep] = _fake_quota

    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def _post(client, **kw):
    payload = {"content": "这是一篇关于如何选择净水器的文章。我们测试了多款净水器，发现某品牌的净水效果最好。文章包含详细的数据和实际使用体验。"}
    payload.update(kw)
    with patch("backend.routers.geo_eeat.EEATChecklistService") as MockService:
        inst = MagicMock()
        # side_effect 而非 return_value：每次调用返回**独立副本**，
        # 避免源码级变异（如「无信号扣分」原地改分）跨调用污染同一 dict。
        inst.analyze.side_effect = lambda *a, **k: _fixed_analysis_payload()
        MockService.return_value = inst
        resp = client.post("/api/v1/geo/eeat/analyze", json=payload)
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


class TestRouterSignals:
    def test_html_with_org_returns_signal(self, api_client):
        data = _post(api_client, html=HTML_ORG)
        sig = data["jsonld_signals"]
        assert sig["status"] == "ok"
        assert sig["organizations"][0]["name"] == "__TEST_ORG__"

    def test_html_with_person_returns_signal(self, api_client):
        data = _post(api_client, html=HTML_PERSON)
        sig = data["jsonld_signals"]
        assert sig["status"] == "ok"
        assert sig["persons"][0]["name"] == "__TEST_AUTHOR__"

    def test_html_without_jsonld_degrades(self, api_client):
        data = _post(api_client, html=HTML_NONE)
        assert data["jsonld_signals"]["status"] == "not_found"
        assert "reason" in data["jsonld_signals"]

    def test_invalid_json_degrades_no_500(self, api_client):
        data = _post(api_client, html=HTML_BAD_JSON)
        assert data["jsonld_signals"]["status"] == "not_found"

    def test_no_html_no_url_degrades(self, api_client):
        data = _post(api_client)
        assert data["jsonld_signals"] == {"status": "not_found", "reason": "未提供 HTML 或 URL"}

    def test_url_fetch_failure_degrades_no_500(self, api_client):
        """URL 抓取失败必须降级，不得让整个检测抛 500"""
        with patch("backend.services.jsonld_signal_extractor._fetch_html", side_effect=ConnectionError("offline")):
            data = _post(api_client, url="https://unreachable.example/x")
        assert data["jsonld_signals"]["status"] == "not_found"
        assert "抓取失败" in data["jsonld_signals"]["reason"]

    def test_url_fetch_success_returns_signal(self, api_client):
        with patch("backend.services.jsonld_signal_extractor._fetch_html", return_value=HTML_ORG):
            data = _post(api_client, url="https://org.example/article")
        assert data["jsonld_signals"]["status"] == "ok"
        assert data["jsonld_signals"]["organizations"][0]["name"] == "__TEST_ORG__"


class TestScoreUnaffectedByJsonld:
    """核心验收：有/无 JSON-LD 下 overall_score 与四维分数完全相同"""

    def test_score_identical_with_and_without_jsonld(self, api_client):
        no_signal = _post(api_client, html=HTML_NONE)
        with_org = _post(api_client, html=HTML_ORG)
        with_person = _post(api_client, html=HTML_PERSON)
        with_bad = _post(api_client, html=HTML_BAD_JSON)

        for variant_name, variant in [("org", with_org), ("person", with_person), ("bad_json", with_bad)]:
            assert variant["overall_score"] == no_signal["overall_score"], (
                f"{variant_name}: overall_score 被改变（应为 66，实得 {variant['overall_score']}）"
            )
            assert variant["grade"] == no_signal["grade"]
            for dim in ["experience", "expertise", "authoritativeness", "trustworthiness"]:
                assert variant["dimensions"][dim]["score"] == no_signal["dimensions"][dim]["score"], (
                    f"{variant_name}: 维度 {dim} 分数被改变"
                )

    def test_signal_presence_does_not_add_score(self, api_client):
        """有信号 vs 无信号：分数差必须为 0（不是「检出加 N 分」）"""
        base = _post(api_client, html=HTML_NONE)
        boosted = _post(api_client, html=HTML_GRAPH)
        assert boosted["overall_score"] == base["overall_score"]
        for dim in base["dimensions"]:
            assert boosted["dimensions"][dim]["score"] == base["dimensions"][dim]["score"]

    def test_engine_unchanged(self, api_client):
        """引擎标识仍为既有规则引擎，未被替换成「评分引擎」"""
        data = _post(api_client, html=HTML_ORG)
        assert data["engine"] == "rule_based"
        assert data["engine_version"] == "sdk.eeat_analyzer"

    def test_result_still_has_no_dedicated_score_for_signal(self, api_client):
        """jsonld_signals 里不得混入分数（防止将来有人把信号折算成分）"""
        data = _post(api_client, html=HTML_ORG)
        sig = data["jsonld_signals"]
        assert "score" not in sig
        assert "overall_score" not in sig


# ===========================================================================
# F. _iter_jsonld_blocks 形态健壮性
# ===========================================================================
class TestBlockRegex:
    def test_single_quotes_and_case(self):
        html = "<SCRIPT TYPE='application/LD+JSON'>{\"@type\":\"Person\",\"name\":\"q\"}</SCRIPT>"
        blocks = _iter_jsonld_blocks(html)
        assert len(blocks) == 1
        assert extract_signals_from_html(html)["persons"][0]["name"] == "q"

    def test_multiple_blocks(self):
        html = (
            '<script type="application/ld+json">{"@type":"Organization","name":"a"}</script>'
            '<script type="application/ld+json">{"@type":"Person","name":"b"}</script>'
        )
        r = extract_signals_from_html(html)
        assert r["organizations"][0]["name"] == "a"
        assert r["persons"][0]["name"] == "b"