import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import Base, SavedKeyword
from backend.routers.seo_keywords import _add_tracked_keyword, _get_tracked_keywords, _remove_tracked_keyword
from backend.routers import seo_keywords


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[SavedKeyword.__table__])
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


@pytest.mark.asyncio
async def test_track_keywords_are_persisted_and_user_scoped(db):
    user_id = 7
    # 使用新的辅助函数
    created = await _add_tracked_keyword("alpha", user_id, db)
    assert created["id"] == 1

    # 使用新的辅助函数
    rows = await _get_tracked_keywords(user_id, db)
    assert rows["keywords"][0]["keyword"] == "alpha"

    # 另一个用户应无数据
    other = await _get_tracked_keywords(8, db)
    assert other["keywords"] == []


@pytest.mark.asyncio
async def test_remove_tracked_keyword_only_removes_owned_row(db):
    # 使用新的辅助函数
    await _add_tracked_keyword("alpha", 7, db)
    await _add_tracked_keyword("other", 8, db)

    # 移除用户7的关键词
    removed = await _remove_tracked_keyword(1, 7, db)
    assert removed is True
    assert db.query(SavedKeyword).count() == 1


@pytest.mark.asyncio
async def test_builtin_engine_returns_keywords_without_provider(monkeypatch):
    """B-S2 契约（BE-R1-2 升级版）：关键词来自内置引擎，指标来自真实数据源。

    原意图保留 —— 「不再需要外部 AI provider，provider 标注 builtin」。
    新契约（修复空壳）：搜索量/竞争度/CPC 必须来自真实指标数据源；
    未配置时**如实返回可读错误 + 空行**，⛔ 不再返回 20 条字段全空的空壳
    （空壳正是 B-S2 的走查现象：关键词为空、「/月」、「¥」）。
    """
    # 关闭联网相关搜索，确保用例离线可重复（不依赖外部搜索可达性）
    monkeypatch.setenv("KEYWORD_RESEARCH_ALLOW_NETWORK", "0")
    monkeypatch.delenv("DATAFORSEO_API_KEY", raising=False)

    result = await seo_keywords.discover_keywords("seed", 20, {"id": 1})
    # 关键词来源仍是内置引擎（坏的是指标数据源，不是引擎）
    assert result.data["provider"] == "builtin"
    # 引擎确实产出了候选词（不是「provider 未配置」占位桩）
    core = await seo_keywords._expand_keywords_core("seed", 20, 1)
    assert core["keywords"], "内置引擎应能给出关键词，不能恒为空"
    assert isinstance(result.data["groups"], dict)
    # 指标数据源未配置 ⇒ 空行 + 可读原因，⛔ 不是 20 条空壳
    assert result.success is False
    assert result.data["keywords"] == []
    assert result.data["metrics_provider"] == "not_configured"
    assert result.data["missing_config"] == ["DATAFORSEO_API_KEY"]
    assert "未配置" in (result.message or "")

    research = await seo_keywords.research_keyword("seed", {"id": 1})
    assert research.data["keyword"] == "seed"
    assert research.data["provider"] == "builtin"


@pytest.mark.asyncio
async def test_engine_failure_returns_explicit_empty_data_and_readable_reason(monkeypatch):
    """引擎异常时必须返回显式空数据 + 可读原因，不得抛裸异常、不得静默。

    变异：把 except 分支去掉（直接抛出）⇒ 本用例打红。
    """
    monkeypatch.setenv("KEYWORD_RESEARCH_ALLOW_NETWORK", "0")

    class _Boom:
        async def expand_keywords(self, **kwargs):
            raise RuntimeError("engine down")

        async def analyze_keyword_difficulty(self, *a, **k):
            return None

        async def group_keywords(self, *a, **k):
            return {"groups": [], "ungrouped": []}

    import backend.services.keyword_research_service as krs

    monkeypatch.setattr(krs, "KeywordResearchService", _Boom)

    result = await seo_keywords.discover_keywords("seed", 20, {"id": 1})
    assert result.data["keywords"] == []
    assert result.data["groups"] == {}
    # provider 恒为内置引擎（BE-R1-2 契约稳定，前端据此区分「引擎坏了」与「指标源没配」）
    assert result.data["provider"] == "builtin"
    assert result.data["metrics_available"] is False
    assert result.success is False
    assert "失败" in (result.message or ""), f"失败原因必须可读，实际：{result.message!r}"


@pytest.mark.asyncio
async def test_related_search_network_can_be_disabled(monkeypatch):
    """离线开关必须真正生效：关闭后不得发起任何外部 HTTP 请求。

    变异：把方法内的 `if not self.allow_related_search: return` 去掉
    ⇒ 本用例打红（会真的去请求 baidu/google）。
    """
    import backend.services.keyword_research_service as krs

    requests_made = {"n": 0}

    class _FakeResponse:
        status_code = 200
        text = ""

        def raise_for_status(self):
            return None

    class _FakeClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, *a, **k):
            requests_made["n"] += 1
            return _FakeResponse()

        async def post(self, *a, **k):
            requests_made["n"] += 1
            return _FakeResponse()

    monkeypatch.setattr(krs.httpx, "AsyncClient", _FakeClient)

    monkeypatch.setenv("KEYWORD_RESEARCH_ALLOW_NETWORK", "0")
    svc = krs.KeywordResearchService()
    assert svc.allow_related_search is False
    await svc.expand_keywords(seed_keyword="seed", max_results=5, user_id=1)
    assert requests_made["n"] == 0, "关闭联网后不应发起任何外部 HTTP 请求"

    monkeypatch.setenv("KEYWORD_RESEARCH_ALLOW_NETWORK", "1")
    svc_on = krs.KeywordResearchService()
    assert svc_on.allow_related_search is True
    await svc_on.expand_keywords(seed_keyword="seed", max_results=5, user_id=1)
    assert requests_made["n"] >= 1, "打开联网后应发起外部 HTTP 请求"
