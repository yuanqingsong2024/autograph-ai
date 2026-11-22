#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立探针：启动重建日志「quota 缓存启动重建完成（回填 N 个 key）」。

不启 uvicorn（需要外部依赖与端口），直接**复刻 main.py lifespan 中的重建调用**，
并用与 main.py 完全相同的 logger 名称/级别输出，确保日志文本与线上逐字一致。

main.py:246-252
    from backend.services.quota_engine import get_quota_engine
    engine = get_quota_engine()
    n = await engine.rebuild_cache_from_db()
    startup_logger.info("quota 缓存启动重建完成（回填 %d 个 key）", n)
except Exception as exc:
    startup_logger.warning("quota 缓存启动重建失败（回退空缓存）: %s", exc)
"""
import asyncio
import logging
import os
import sys
from datetime import datetime, timezone

ROOT = os.environ.get("AG_REPO_ROOT") or os.getcwd()
while not os.path.isdir(os.path.join(ROOT, "backend", "services")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
for p in (ROOT, os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("DATABASE_TYPE", "postgresql")
os.environ.setdefault("DATABASE_URL", os.environ.get("AG_TEST_DATABASE_URL", ""))

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
startup_logger = logging.getLogger("backend.main")

from backend.core.database_config import db_manager  # noqa: E402
from backend.core.month_window import utc_month_key  # noqa: E402
from backend.services.quota_engine import get_quota_engine  # noqa: E402


async def main():
    rows = db_manager.execute_query(
        "SELECT subject_type, subject_id, feature, month, usage_count FROM quota_usage "
        "WHERE month = ? ORDER BY id",
        [utc_month_key()],
    )
    print(f"重建前 quota_usage 行数 = {len(rows)}")
    for r in rows:
        print("   ", dict(r))

    # —— 与 main.py lifespan 完全一致的调用 ——
    try:
        engine = get_quota_engine()
        n = await engine.rebuild_cache_from_db()
        startup_logger.info("quota 缓存启动重建完成（回填 %d 个 key）", n)
    except Exception as exc:
        startup_logger.warning("quota 缓存启动重建失败（回退空缓存）: %s", exc)

    rows2 = db_manager.execute_query(
        "SELECT subject_type, subject_id, feature, month, usage_count FROM quota_usage "
        "WHERE month = ? ORDER BY id",
        [utc_month_key()],
    )
    print(f"重建后 quota_usage 行数 = {len(rows2)}")
    for r in rows2:
        print("   ", dict(r))
    print(f"取数时刻(UTC) = {datetime.now(timezone.utc).isoformat()}")


asyncio.run(main())
