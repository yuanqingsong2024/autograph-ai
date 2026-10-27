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
    # P1a 方案 A（@orchestrator 协调 2026-10-27）：发布流程测试需非 free 账号。
    # 本用例走真实 db_manager 预检。用**独立临时用户 ID**（999000001）而非共享库的 id=1——
    # id=1 可能被 agent_db 等测试使用（无组织），seed 若改写其 organization_id 会污染
    # test_quota_subject_user_isolation（期望 user:1，全量时序复现过）。
    _TMP_UID = 999_000_001
    _TMP_ORG = 999_000_001
    from backend.core.database_config import db_manager
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan",
        [_TMP_ORG, "r2-test-org", "pro"],
    )
    db_manager.execute_update(
        "INSERT INTO users "
        "(id, username, password_hash, organization_id, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, datetime('now'), datetime('now')) "
        "ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id",
        [_TMP_UID, f"r2_test_{_TMP_UID}", "x", _TMP_ORG],
    )
    try:
        _run_router_test(monkeypatch, _TMP_UID)
    finally:
        # 清理：只删自己的临时数据，绝不触碰 id=1（避免污染其他测试）
        db_manager.execute_update("DELETE FROM users WHERE id = ?", [_TMP_UID])
        db_manager.execute_update("DELETE FROM organizations WHERE id = ?", [_TMP_ORG])


def _run_router_test(monkeypatch, user_id):
    import backend.services.sqlite_platform_config_service as cfg
    from backend.routers import batch_publish as bp

    class FakeCfg:
        def get_user_platform_configs(self, user_id):
            return {"platforms": {}}

    monkeypatch.setattr(cfg, "SQLitePlatformConfigService", FakeCfg)
    req = bp.BatchPublishRequest(title="QA", content="QA 正文", platforms=["zhihu", "wechat"])
    out = asyncio.run(bp.batch_publish(request=req, current_user={"id": user_id}))
    assert out["success"] is False
    data = out["data"]
    data = data.model_dump() if hasattr(data, "model_dump") else data
    assert data["status"] == "failed"
    assert data["failed_count"] == 2 and len(data["results"]) == 2
