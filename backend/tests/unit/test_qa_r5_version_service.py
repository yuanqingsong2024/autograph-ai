"""QA R5 BUG-030：content_versions / version_comparisons 存在后，版本服务可在 SQLite/PG 上端到端使用。"""
import asyncio

from backend.core.database_config import db_manager
from backend.services.version_service import VersionService


def test_create_history_compare_restore():
    cid = db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, status, created_at, updated_at) "
        "VALUES (?, ?, ?, 'draft', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [1, "v1", "第一版"])
    svc = VersionService(db_manager)
    asyncio.run(svc.create_version(cid, "v1", "第一版", change_type="created"))
    asyncio.run(svc.create_version(cid, "v2", "第二版内容", change_type="edited"))
    history = asyncio.run(svc.get_version_history(cid))
    assert history, history
    diff = asyncio.run(svc.compare_versions(cid, 1, 2))
    assert "error" not in diff, diff
    again = asyncio.run(svc.compare_versions(cid, 1, 2))  # 命中缓存
    assert "error" not in again
    restored = asyncio.run(svc.restore_version(cid, 1))
    assert restored and "error" not in restored, restored
    assert asyncio.run(svc.get_version_count(cid)) >= 3
