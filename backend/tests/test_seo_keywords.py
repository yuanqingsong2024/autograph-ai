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
    """B-S2 修复后的新契约：关键词发现走内置研究引擎，不再需要外部 provider。

    契约要点：provider 标注为 "builtin"（数据来源是内置引擎，不是外部 AI 供应商），
    且不配置任何 provider 也能返回真实关键词（走查 B-S2：点击后报
    「关键词发现 provider 未配置」，结果区永远空着）。
    """
    # 关闭联网相关搜索，确保用例离线可重复（不依赖外部搜索可达性）
    monkeypatch.setenv("KEYWORD_RESEARCH_ALLOW_NETWORK", "0")

    result = await seo_keywords.discover_keywords("seed", 20, {"id": 1})
    assert result.data["provider"] == "builtin"
    assert result.data["keywords"], "内置引擎应能给出关键词，不能恒为空"
    assert isinstance(result.data["groups"], dict)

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
    assert result.data["provider"] is None
    assert result.success is False
    assert "失败" in (result.message or ""), f"失败原因必须可读，实际：{result.message!r}"


@pytest.mark.asyncio
async def test_related_search_network_can_be_disabled(monkeypatch):
    """离线开关必须真正生效：关闭后不得调用外部相关搜索策略。

    变异：把 `if self.allow_related_search:` 改成 `if True:` ⇒ 本用例打红。
    """
    from backend.services.keyword_research_service import KeywordResearchService

    called = {"n": 0}

    async def _spy(self, *a, **k):
        called["n"] += 1
        return []

    monkeypatch.setattr(
        KeywordResearchService, "_expand_from_related_search", _spy, raising=True
    )

    monkeypatch.setenv("KEYWORD_RESEARCH_ALLOW_NETWORK", "0")
    svc = KeywordResearchService()
    assert svc.allow_related_search is False
    await svc.expand_keywords(seed_keyword="seed", max_results=5, user_id=1)
    assert called["n"] == 0, "关闭联网后不应调用相关搜索策略"

    monkeypatch.setenv("KEYWORD_RESEARCH_ALLOW_NETWORK", "1")
    svc_on = KeywordResearchService()
    assert svc_on.allow_related_search is True
    await svc_on.expand_keywords(seed_keyword="seed", max_results=5, user_id=1)
    assert called["n"] == 1, "打开联网后应调用相关搜索策略"
