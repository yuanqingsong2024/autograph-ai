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
async def test_provider_routes_return_explicit_empty_data():
    result = await seo_keywords.discover_keywords("seed", 20, {"id": 1})
    assert result.data == {"keywords": [], "groups": [], "provider": None}
    research = await seo_keywords.research_keyword("seed", {"id": 1})
    assert research.data["keyword"] == "seed"
    assert research.data["provider"] is None
    assert research.data["basic_info"] is None
