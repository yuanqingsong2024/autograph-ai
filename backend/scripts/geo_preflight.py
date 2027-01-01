"""Read-only delivery release gate. Does not start workers or submit jobs."""
import json
import os
import shutil
from pathlib import Path

import httpx
from sqlalchemy import inspect, text
from backend.services.sampling.adapters.local_draft import MODEL, valid_config

EXPECTED_REVISION = "diagnosis_booking_guard_v1"


def check_portal(directory):
    root = Path(directory)
    files = ("index.html", "client-delivery.html", "client-delivery.js")
    if not all((root / f).is_file() for f in files):
        raise RuntimeError("生产构建缺少客户交付页面或脚本")
    if ("client-delivery.js" not in (root / files[1]).read_text(encoding="utf-8")
            or "/decision" not in (root / files[2]).read_text(encoding="utf-8")):
        raise RuntimeError("请重新构建带验收功能的客户交付页")


def preflight(engine, env):
    if engine.dialect.name != "postgresql":
        raise RuntimeError("生产验收需要 PostgreSQL")
    with engine.connect() as connection:
        revision = connection.execute(text("select version_num from alembic_version")).scalars().all()
        if revision != [EXPECTED_REVISION]:
            raise RuntimeError(f"数据库迁移版本不符，预期 {EXPECTED_REVISION}")
        tables = {"geo_client_annotations", "geo_shared_items", "geo_editor_buffers", "geo_draft_batches", "geo_generation_jobs", "operations_events",
                  "geo_asset_versions", "geo_report_jobs", "product_feedback",
                  "geo_production_plans", "geo_improvements", "geo_client_seats", "geo_studio_profiles",
                  "geo_handoffs", "geo_client_releases", "geo_review_comments", "geo_review_tasks"}
        if tables - set(inspect(connection).get_table_names()):
            raise RuntimeError("缺少交付相关表")
        if not any(c["name"] == "project_id" and not c["nullable"]
                   for c in inspect(connection).get_columns("geo_shared_items")):
            raise RuntimeError("缺少素材项目范围")
        if not any(i["name"] == "ix_geo_batch_owner_page" and i["column_names"] == ["user_id", "org_id", "id"]
                   for i in inspect(connection).get_indexes("geo_draft_batches")):
            raise RuntimeError("缺少生产批次分页索引")
        missing = connection.execute(text("""
            SELECT 1 FROM geo_client_releases r
            LEFT JOIN geo_handoffs h ON h.batch_id = r.batch_id AND h.digest = r.digest
            WHERE h.id IS NULL LIMIT 1
        """)).first()
        if missing:
            raise RuntimeError("存在未关联验收记录的交付链接，需核对迁移")
    if any(not shutil.which(name) for name in ("pg_dump", "pg_restore", "createdb", "psql")):
        raise RuntimeError("验收节点缺少 PostgreSQL 备份或恢复工具")
    mode = env.get("GEO_GENERATION_MODE", "provider")
    result = dict(revision=EXPECTED_REVISION, mode=mode, backup_tools=True)
    if env.get("GEO_WEB_DIST"):
        check_portal(env["GEO_WEB_DIST"])
        result["portal_checked"] = True
    if mode == "ollama":
        port = int(env.get("GEO_OLLAMA_PORT", "11434"))
        slots=int(env.get("GEO_LOCAL_SLOTS","1"))
        deep=env.get("GEO_DEEP_MODEL","geo-qwen:7b")
        if not 1<=slots<=4 or deep not in ("geo-qwen:7b","geo-qwen:14b"):
            raise RuntimeError("本机并发或深度模型设置无效")
        read_seconds = int(env.get("GEO_DEEP_READ_SECONDS", "180"))
        if not 30 <= read_seconds <= 300:
            raise RuntimeError("深度读取超时须在 30–300 秒之间")
        result.update(slots=slots,deep_model=deep,read_seconds=read_seconds)
        model = env.get("GEO_OLLAMA_MODEL", MODEL)
        style = env.get("GEO_LOCAL_STYLE", "extract")
        if not 1 <= port <= 65535 or (style != "auto" and not valid_config(model, style)):
            raise RuntimeError("无效的本机模型设置")
        with httpx.Client(timeout=5, trust_env=False, follow_redirects=False) as client:
            response = client.get(f"http://127.0.0.1:{port}/api/tags")
            response.raise_for_status()
            required = {"geo-qwen:7b", "geo-qwen:14b"} if style == "auto" else {model}
            result["deep_ready"]=deep in {row["name"] for row in response.json()["models"]}
            if not required.issubset({row["name"] for row in response.json()["models"]}):
                raise RuntimeError("未安装指定的本机模型")
        result.update(model="auto" if style == "auto" else model, style=style)
    elif mode != "provider":
        raise RuntimeError("未知消费者模式")
    else:
        result["provider_validated"] = False
    return result


if __name__ == "__main__":
    from backend.core.database import SessionLocal
    with SessionLocal() as db:
        print(json.dumps(preflight(db.get_bind(), os.environ)))
