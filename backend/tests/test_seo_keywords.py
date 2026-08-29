import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import Base, SavedKeyword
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
    user = {"id": 7}
    created = await seo_keywords.add_tracked_keyword("alpha", "https://a.test", user, db)
    assert created.data["id"] == 1
    rows = await seo_keywords.get_tracked_keywords(user, db)
    assert rows.data["keywords"][0]["keyword"] == "alpha"
    other = await seo_keywords.get_tracked_keywords({"id": 8}, db)
    assert other.data["keywords"] == []


@pytest.mark.asyncio
async def test_remove_tracked_keyword_only_removes_owned_row(db):
    await seo_keywords.add_tracked_keyword("alpha", None, {"id": 7}, db)
    await seo_keywords.add_tracked_keyword("other", None, {"id": 8}, db)
    removed = await seo_keywords.remove_tracked_keyword(1, {"id": 7}, db)
    assert removed.success is True
    assert db.query(SavedKeyword).count() == 1


@pytest.mark.asyncio
async def test_provider_routes_return_explicit_empty_data():
    result = await seo_keywords.discover_keywords("seed", 20, {"id": 1})
    assert result.data == {"keywords": [], "groups": [], "provider": None}
    research = await seo_keywords.research_keyword("seed", {"id": 1})
    assert research.data["keyword"] == "seed"
    assert research.data["provider"] is None
    assert research.data["basic_info"] is None
