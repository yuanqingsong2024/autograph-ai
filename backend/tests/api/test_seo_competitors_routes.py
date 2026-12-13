from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.repositories.competitor_analysis_repository import CompetitorUpsertOutcome
from backend.routers import seo_competitors


class Repo:
    """BE-R2b：竞品写入改走 upsert_competitor（save_competitor 的静默合并已移除）。"""

    def __init__(self, db):
        self.records = [{"id": 7, "domain": "example.com", "name": "我的竞品",
                         "domain_authority": 42, "backlink_count": 9,
                         "first_analyzed_at": "2026-01-01", "last_analyzed_at": "2026-01-02"}]

    def get_competitors(self, user_id, **kwargs):
        assert user_id == 11
        return self.records

    def count_competitors(self, user_id, **kwargs):
        assert user_id == 11
        return len(self.records)

    def delete_competitor(self, competitor_id, user_id):
        assert user_id == 11
        return competitor_id == 7

    def upsert_competitor(self, user_id, domain, name=None, overwrite=False):
        assert (user_id, domain) == (11, "new.example")
        assert overwrite is False
        return CompetitorUpsertOutcome(
            competitor_id=8, existed=False, created=True, updated=False, name=name or domain
        )


@pytest.mark.asyncio
async def test_list_is_user_scoped_and_preserves_contract(monkeypatch):
    monkeypatch.setattr(seo_competitors, "CompetitorAnalysisRepository", Repo)
    result = await seo_competitors.list_competitors(current_user={"id": 11}, db=object())
    assert result.data["competitors"][0]["id"] == 7
    assert result.data["competitors"][0]["url"] == "https://example.com"
    # B-S4：total 与列表同源（前端据此校验「刷新后总数一致」）
    assert result.data["total"] == 1


@pytest.mark.asyncio
async def test_add_and_delete_use_repository(monkeypatch):
    monkeypatch.setattr(seo_competitors, "CompetitorAnalysisRepository", Repo)
    added = await seo_competitors.add_competitor(
        "New", "https://new.example/path", False, {"id": 11}, object()
    )
    # B-S4：新建走 201 + created=True（不再是恒 200 的「竞品添加成功」）
    assert added.status_code == 201
    body = __import__("json").loads(added.body.decode("utf-8"))
    assert body["data"]["id"] == 8
    assert body["data"]["created"] is True

    with pytest.raises(seo_competitors.HTTPException) as exc:
        await seo_competitors.delete_competitor(99, {"id": 11}, object())
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_metrics_is_scoped_and_delegates_to_service(monkeypatch):
    monkeypatch.setattr(seo_competitors, "CompetitorAnalysisRepository", Repo)
    service = SimpleNamespace(_analyze_single_site=AsyncMock(return_value={"seo_score": 80}))
    monkeypatch.setattr(seo_competitors, "CompetitorAnalysisService", lambda: service)
    result = await seo_competitors.get_competitor_metrics(7, current_user={"id": 11}, db=object())
    service._analyze_single_site.assert_awaited_once_with("https://example.com")
    assert result.data["metrics"]["seo_score"] == 80
