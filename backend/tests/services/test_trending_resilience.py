import asyncio
import pytest
from backend.services.trending_service import TrendingService

class Adapter:
    async def fetch_platform_data(self, platform, count=20):
        if platform == "weibo": raise asyncio.TimeoutError()
        return [{"title": platform, "source_url": "https://x", "hot_value": 1}]

@pytest.mark.asyncio
async def test_partial_failure_metadata_and_no_raise():
    service = TrendingService(Adapter())
    service.SUPPORTED_PLATFORMS = ["weibo", "zhihu"]
    result = await service.fetch_all_platforms_concurrent()
    assert result.failed_platforms == ["weibo"]
    assert result.success_platforms == ["zhihu"]

@pytest.mark.asyncio
async def test_total_failure_returns_degraded_contract_without_cache():
    class Failing:
        async def fetch_platform_data(self, platform, count=20): raise RuntimeError("down")
    service = TrendingService(Failing())
    service.SUPPORTED_PLATFORMS = ["weibo"]
    result = await service.get_trending_topics()
    assert result["status"] == "degraded"
    assert result["source"] == "none"
    assert result["failed_platforms"] == ["weibo"]
    assert result["is_stale"] is True

@pytest.mark.asyncio
async def test_refresh_lock_deduplicates_concurrent_fetches():
    class Slow:
        calls = 0
        async def fetch_platform_data(self, platform, count=20):
            self.calls += 1; await asyncio.sleep(.01); return [{"title":"x"}]
    adapter = Slow(); service = TrendingService(adapter); service.SUPPORTED_PLATFORMS=["weibo"]
    await asyncio.gather(service.refresh_topics_from_rsshub(), service.refresh_topics_from_rsshub())
    assert adapter.calls == 1
