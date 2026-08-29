import pytest
from backend.routers import trending as routes


class StubService:
    rsshub = object()
    def get_supported_platforms(self): return ['weibo']
    async def get_trending_topics(self, **kwargs):
        return {'status': 'degraded', 'topics': [], 'lastUpdated': '2026-01-01T00:00:00',
                'source': 'none', 'is_stale': True, 'failed_platforms': ['weibo'],
                'last_success_at': None, 'warning': 'upstream unavailable'}


@pytest.mark.asyncio
async def test_topics_returns_200_degraded_when_all_sources_fail(monkeypatch):
    monkeypatch.setattr(routes, 'get_trending_service', lambda: StubService())
    response = await routes.get_trending_topics(platform=None, limit=20, forceRefresh=False)
    assert response.status == 'degraded'
    assert response.data.failed_platforms == ['weibo']
    assert response.data.is_stale is True


def test_refresh_declares_authentication_dependency():
    import inspect

    route = next(r for r in routes.router.routes if r.path == '/trending/refresh')
    dependency = next(d for d in route.dependant.dependencies if d.call is routes.get_current_user)
    assert inspect.signature(routes.refresh_trending_topics).parameters['current_user'].default is not inspect.Parameter.empty
    assert dependency.call is routes.get_current_user
