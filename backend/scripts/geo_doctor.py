"""Private-deployment diagnostics. Aggregate read-only output, no exception details."""

import json
import os
from datetime import UTC, datetime

from httpx import HTTPError
from sqlalchemy.exc import SQLAlchemyError

from backend.scripts.geo_preflight import preflight
from backend.workers.delivery_health import delivery_counts
from backend.workers.geo_studio_health import inspect, unhealthy


def diagnose(db, env):
    now = datetime.now(UTC)
    result = {"actions": []}
    actions = result["actions"]
    try:
        config = preflight(db.get_bind(), env)
        result["environment"] = {
            k: config[k]
            for k in (
                "revision",
                "portal_checked",
                "slots", "deep_model", "deep_ready",
                "backup_tools",
                "provider_validated",
            )
            if k in config
        }
        if not config.get("portal_checked"):
            actions.append("设置 GEO_WEB_DIST 后检查交付页面")
    except (
        SQLAlchemyError,
        HTTPError,
        RuntimeError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
    ):
        actions.append("运行 geo_preflight 核对迁移、索引、备份工具、前端目录与模型")
    try:
        stats = inspect(db, env, int(now.timestamp()))
        result["resources"] = stats
        if unhealthy(stats):
            if stats["low_disk"]:
                actions.append("核对磁盘余量和备份保留周期")
            if stats["ollama_unavailable"]:
                actions.append("检查本机模型服务和回环端口")
            if stats["blocked"] or stats["late"]:
                actions.append("检查计划执行器、有效快照和剩余额度")
        counts = delivery_counts(db, now)
        result["queues"] = counts
        if any(counts.values()):
            actions.append("核对异常队列的工作进程、租约与失败记录，再按批次重试")
    except (
        SQLAlchemyError,
        HTTPError,
        RuntimeError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
    ):
        actions.append("检查数据库连接、读权限与工作表版本")
    result["ready"] = not actions
    return result


if __name__ == "__main__":
    from backend.core.database import SessionLocal

    with SessionLocal() as session:
        output = diagnose(session, os.environ)
    print(json.dumps(output, ensure_ascii=False))
    raise SystemExit(int(not output["ready"]))
