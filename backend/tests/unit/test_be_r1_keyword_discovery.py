"""BE-R1-2 · 关键词发现真实字段（B-S2 / N7）用例。

鉴别力原则（BE-R1-6）：每条用例对应一个可变异的实现点；
变异 → 对应用例打红 → 还原后转绿。不 mock 成固定成功、不填假数据。

覆盖：
- 数据源未配置 ⇒ 返回**可读错误**且 keywords 为空（⛔ 不得 20 条空壳）；
- 数据源已配置 ⇒ 每条结果五字段非空，且带单位/币种（契约给 FE-R2a）；
- 指标不全（缺 CPC / 竞争度非法 / 搜索量非整数）⇒ 该词被剔除，
  ⛔ 不补默认值凑行；
- intent 由关键词形态确定性推导（交易型 / 导航型 / 商业型）。
"""

from __future__ import annotations

import asyncio

import pytest

from backend.routers import seo_keywords
from backend.services.keyword_metrics_provider import (
    KeywordMetricsInvalidError,
    KeywordMetricsNotConfiguredError,
    KeywordMetricsProvider,
)


# ---------------------------------------------------------------------------
# 数据源未配置：可读错误 + 不返回空壳
# ---------------------------------------------------------------------------

def test_discover_without_metrics_source_returns_readable_error_not_shells(monkeypatch):
    """变异点：未配置指标数据源时仍返回 20 条字段全空的行（B-S2 空壳）。

    期望：success=False + 可读中文原因（写明缺哪个配置项 + 去哪配）+ keywords 为空。
    """
    monkeypatch.delenv("DATAFORSEO_API_KEY", raising=False)

    async def _fake_expand(seed, limit, uid):
        return {"keywords": [f"{seed}-扩展{i}" for i in range(20)], "categories": {}, "intent_distribution": {}}

    monkeypatch.setattr(seo_keywords, "_expand_keywords_core", _fake_expand)

    resp = asyncio.run(
        seo_keywords.discover_keywords("autograph", 20, current_user={"id": 34})
    )

    assert resp.success is False
    assert resp.data["keywords"] == []  # ⛔ 不是 20 条空壳
    assert resp.data["metrics_provider"] == "not_configured"
    assert resp.data["metrics_available"] is False
    # 结构化带出「缺什么 / 去哪配」（FE-R2a 直接渲染，不必解析文案）
    assert resp.data["missing_config"] == ["DATAFORSEO_API_KEY"]
    assert "API 服务" in resp.data["next_action"]
    # 关键词来源仍是内置引擎（坏的是指标，不是引擎）
    assert resp.data["provider"] == "builtin"
    msg = resp.message
    assert "未配置" in msg
    assert "DATAFORSEO_API_KEY" in msg
    # 不得出现「发现完成」这类误导性成功文案
    assert "发现完成" not in msg


# ---------------------------------------------------------------------------
# 数据源已配置：五字段非空 + 单位/币种
# ---------------------------------------------------------------------------

def test_discover_with_configured_source_returns_full_fields(monkeypatch):
    """变异点：把行组装成只有 keyword 的字符串（回退到旧透传）。

    期望：每条结果 keyword/search_volume/competition/intent/cpc 均非空，
    且带 search_volume_unit 与 cpc_currency。
    """
    monkeypatch.setenv("DATAFORSEO_API_KEY", "dummy-key")

    async def _fake_expand(seed, limit, uid):
        return {
            "keywords": ["autograph", "autograph 价格", "autograph 对比"],
            "categories": {"related": ["autograph"]},
            "intent_distribution": {"related": 100.0},
        }

    async def _fake_fetch(self, keywords, language="zh"):
        return {
            "autograph": {"search_volume": 1300, "competition": "medium", "cpc": 3.2, "currency": "USD"},
            "autograph 价格": {"search_volume": 210, "competition": "low", "cpc": 1.8, "currency": "USD"},
            "autograph 对比": {"search_volume": 90, "competition": "high", "cpc": 4.6, "currency": "USD"},
        }

    monkeypatch.setattr(seo_keywords, "_expand_keywords_core", _fake_expand)
    monkeypatch.setattr(KeywordMetricsProvider, "fetch_metrics", _fake_fetch)

    resp = asyncio.run(
        seo_keywords.discover_keywords("autograph", 20, current_user={"id": 34})
    )

    assert resp.success is True
    rows = resp.data["keywords"]
    assert len(rows) == 3
    for row in rows:
        # 五字段非空（B-S2 验收）
        assert row["keyword"].strip()
        assert isinstance(row["search_volume"], int) and row["search_volume"] > 0
        assert row["competition"] in {"low", "medium", "high"}
        assert row["intent"]
        assert isinstance(row["cpc"], (int, float)) and row["cpc"] > 0
        # 带单位 / 币种
        assert row["search_volume_unit"] == "/月"
        assert row["cpc_currency"] == "USD"
    assert resp.data["metrics_provider"] == "dataforseo"
    assert resp.data["metrics_available"] is True


# ---------------------------------------------------------------------------
# 指标不全：剔除而不是补默认值
# ---------------------------------------------------------------------------

def test_rows_drop_keywords_with_incomplete_metrics_no_defaults():
    """变异点：缺 cpc 时补 0 / 补空串凑行（把缺陷藏起来）。

    期望：指标不全的关键词被剔除，不产生占位行。
    """
    rows = seo_keywords._build_keyword_rows(
        ["有指标", "缺CPC", "竞争度非法"],
        {
            "有指标": {"search_volume": 100, "competition": "low", "cpc": 2.0, "currency": "CNY"},
            "缺CPC": {"search_volume": 100, "competition": "low", "cpc": None, "currency": "CNY"},
            "竞争度非法": {"search_volume": 100, "competition": "", "cpc": 2.0, "currency": "CNY"},
        },
        "有指标",
    )
    assert [r["keyword"] for r in rows] == ["有指标"]


# ---------------------------------------------------------------------------
# intent 推导（确定性规则）
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "keyword,seed,expected",
    [
        ("autograph", "autograph", "navigational"),
        ("autograph 价格", "autograph", "transactional"),
        ("autograph 对比", "autograph", "commercial"),
        ("如何 autograph", "autograph", "informational"),
        ("autograph 是什么", "autograph", "informational"),
    ],
)
def test_derive_intent_is_deterministic(keyword, seed, expected):
    assert seo_keywords._derive_intent(keyword, seed) == expected


# ---------------------------------------------------------------------------
# 数据源校验：占位值 / 非法值不得进入结果
# ---------------------------------------------------------------------------

def test_provider_rejects_placeholder_metrics():
    """变异点：把「仅 /月」「仅 ¥」这类占位值当成有效指标。

    期望：搜索量为空串、CPC 缺失、竞争度非法的指标全部被剔除。
    """
    assert KeywordMetricsProvider._validate_one({"search_volume": "", "competition": "low", "cpc": 1.0}) is None
    assert KeywordMetricsProvider._validate_one({"search_volume": 10, "competition": "low"}) is None
    assert KeywordMetricsProvider._validate_one({"search_volume": 10, "competition": "unknown", "cpc": 1.0}) is None
    assert KeywordMetricsProvider._validate_one({"search_volume": "1200", "competition": "low", "cpc": 1.0}) is None
    ok = KeywordMetricsProvider._validate_one({"search_volume": 1200, "competition": "low", "cpc": 1.0})
    assert ok == {"search_volume": 1200, "competition": "low", "cpc": 1.0, "currency": "USD"}


def test_provider_unconfigured_raises_readable_error(monkeypatch):
    """变异点：未配置时静默返回空 dict（上层于是渲染 0 行却不报错）。"""
    monkeypatch.delenv("DATAFORSEO_API_KEY", raising=False)
    provider = KeywordMetricsProvider(api_key="")
    with pytest.raises(KeywordMetricsNotConfiguredError) as exc:
        asyncio.run(provider.fetch_metrics(["kw"]))
    msg = str(exc.value)
    assert "未配置" in msg and "DATAFORSEO_API_KEY" in msg
    # 可操作：写明去哪配
    assert "API 服务" in msg


def test_provider_configured_but_no_usable_metrics_raises(monkeypatch):
    """变异点：数据源返回空/不全指标时回落成「0 行但成功」。

    期望：抛 KeywordMetricsInvalidError（如实报错，不假装成功）。
    """

    class _Resp:
        status_code = 200

        def json(self):
            return {"tasks": [{"status_code": 20000, "result": [
                {"keyword": "kw", "search_volume": None, "competition": "LOW", "cpc": 1.0}
            ]}]}

    class _Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, *a, **k):
            return _Resp()

    import httpx

    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: _Client())

    provider = KeywordMetricsProvider(api_key="dummy")
    with pytest.raises(KeywordMetricsInvalidError) as exc:
        asyncio.run(provider.fetch_metrics(["kw"]))
    assert "未返回任何可用指标" in str(exc.value)


def test_provider_request_carries_authorization_and_parses_dataforseo(monkeypatch):
    """变异点：不把 key 放进请求头（＝线上「无 Authorization 头」同类缺陷）。

    期望：请求头带 Basic key，且 DataForSEO 响应被正确解析成已校验指标。
    """
    seen: dict = {}

    class _Resp:
        status_code = 200

        def json(self):
            return {
                "tasks": [{
                    "status_code": 20000,
                    "result": [
                        {"keyword": "autograph", "search_volume": 1300, "competition": "MEDIUM", "cpc": 3.2},
                        {"keyword": "autograph 价格", "search_volume": 210, "competition": "LOW", "cpc": 1.8},
                    ],
                }]
            }

    class _Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, json=None, headers=None, **k):
            seen["url"] = url
            seen["headers"] = headers or {}
            seen["payload"] = json
            return _Resp()

    import httpx

    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: _Client())

    provider = KeywordMetricsProvider(api_key="secret-key")
    metrics = asyncio.run(provider.fetch_metrics(["autograph", "autograph 价格"], language="zh"))

    assert seen["headers"].get("Authorization") == "Basic secret-key"
    assert "keywords_data" in seen["url"]
    assert seen["payload"][0]["language_code"] == "zh"
    assert metrics["autograph"] == {
        "search_volume": 1300, "competition": "medium", "cpc": 3.2, "currency": "USD",
    }
    assert metrics["autograph 价格"]["competition"] == "low"


def test_provider_401_raises_auth_error_not_silent(monkeypatch):
    """变异点：把 401 当成「无结果」静默返回空 dict。

    期望：抛 KeywordMetricsInvalidError，文案指出是 key 无效（可自助修）。
    """

    class _Resp:
        status_code = 401

        def json(self):
            return {}

    class _Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, *a, **k):
            return _Resp()

    import httpx

    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: _Client())

    provider = KeywordMetricsProvider(api_key="bad")
    with pytest.raises(KeywordMetricsInvalidError) as exc:
        asyncio.run(provider.fetch_metrics(["kw"]))
    msg = str(exc.value)
    assert "鉴权失败" in msg and "DATAFORSEO_API_KEY" in msg
