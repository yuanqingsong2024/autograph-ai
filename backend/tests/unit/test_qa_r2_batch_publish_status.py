"""QA R2 BUG-020 回归：平台均未配置时，status/计数/results/顶层 success 一致。不做真实发布。"""
import asyncio

from backend.services.batch_publish_service import BatchPublishService

CONTENT = {"title": "QA", "content": "QA 正文"}


def test_unconfigured_platforms_counts_match_failed_status():
    res = asyncio.run(BatchPublishService().publish_batch(
        content=CONTENT, platforms=["zhihu", "wechat"], platform_configs={},
    ))
    assert res.status.value == "failed"
    assert res.total == 2
    assert res.failed_count == 2 and res.success_count == 0
    assert [r.platform for r in res.results] == ["zhihu", "wechat"]
    assert all(not r.success and r.error for r in res.results)


def test_router_top_level_success_false_when_failed(monkeypatch):
    import backend.services.sqlite_platform_config_service as cfg
    from backend.routers import batch_publish as bp

    class FakeCfg:
        def get_user_platform_configs(self, user_id):
            return {"platforms": {}}

    monkeypatch.setattr(cfg, "SQLitePlatformConfigService", FakeCfg)
    req = bp.BatchPublishRequest(title="QA", content="QA 正文", platforms=["zhihu", "wechat"])
    out = asyncio.run(bp.batch_publish(request=req, current_user={"id": 1}))
    assert out["success"] is False
    data = out["data"]
    data = data.model_dump() if hasattr(data, "model_dump") else data
    assert data["status"] == "failed"
    assert data["failed_count"] == 2 and len(data["results"]) == 2
