"""QA R2 BUG-020 回归：平台均未配置时，status/计数/results/顶层 success 一致。不做真实发布。"""
import asyncio

from backend.services.batch_publish_service import BatchPublishService

CONTENT = {"title": "QA", "content": "QA 正文"}


def test_unconfigured_platforms_counts_match_failed_status():
    # P1a 方案 A（@orchestrator 协调）：79e744de 后 publish_batch 的 user_id 必填（缺失抛
    # PlanQuotaExceededError 429）—— 修掉静默跳过预检的真实额度绕过口（PM 决策 14 方案 A）。
    # 本用例测「平台未配置 → 整批 failed，results/计数与 status 一致」（BUG-020 回归），
    # **不是额度拦截**（额度拦截由 test_p1a_* 系列负责）→ 补 pro 组织 + 临时用户使预检放行，
    # 断言一字不动。范式照抄 test_router_top_level_success_false_when_failed：
    # 独立临时 ID 999000001（不碰 id=1——避免污染 test_quota_subject_user_isolation）。
    _TMP_UID = 999_000_002
    _TMP_ORG = 999_000_002
    from backend.core.database_config import db_manager
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan",
        [_TMP_ORG, "r2-test-org-b", "pro"],
    )
    db_manager.execute_update(
        "INSERT INTO users "
        "(id, username, password_hash, organization_id, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id",
        [_TMP_UID, f"r2_test_b_{_TMP_UID}", "x", _TMP_ORG],
    )
    try:
        res = asyncio.run(BatchPublishService().publish_batch(
            content=CONTENT, platforms=["zhihu", "wechat"], platform_configs={},
            user_id=_TMP_UID,
        ))
    finally:
        # 清理：只删自己的临时数据，绝不触碰 id=1。
        # ⚠️ PG 强制 publish_records.user_id FK（SQLite 默认不强制）：发布流程可能已写
        # publish_records 行引用本 user → 必须先删子表再删 users（BUG-TESTDIALECT-01 夹具适配）。
        db_manager.execute_update("DELETE FROM publish_records WHERE user_id = ?", [_TMP_UID])
        db_manager.execute_update("DELETE FROM users WHERE id = ?", [_TMP_UID])
        db_manager.execute_update("DELETE FROM organizations WHERE id = ?", [_TMP_ORG])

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
        "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id",
        [_TMP_UID, f"r2_test_{_TMP_UID}", "x", _TMP_ORG],
    )
    try:
        _run_router_test(monkeypatch, _TMP_UID)
    finally:
        # 清理：只删自己的临时数据，绝不触碰 id=1（避免污染其他测试）。
        # ⚠️ PG 强制 publish_records.user_id FK：router 流程会写 publish_records 行 →
        # 必须先删子表再删 users（BUG-TESTDIALECT-01 夹具适配）。
        db_manager.execute_update("DELETE FROM publish_records WHERE user_id = ?", [_TMP_UID])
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
