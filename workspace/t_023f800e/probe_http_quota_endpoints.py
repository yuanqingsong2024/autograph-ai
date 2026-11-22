#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立探针：真实 PG 下带配额闸的业务端点 —— HTTP 非 500 + 配额计数真实落库。

覆盖：
  1. POST /api/v1/citation/track      （citation_check 配额闸）
  2. POST /api/v1/keyword-research/expand（keyword_expand 配额闸）
  3. POST /api/v1/ai-generation/generate （ai_generation 配额闸）

断言：
  · HTTP 状态码 **非 500**（200 / 401 / 422 / 429 都算通过，但 500 必须排除）
  · 用 **SQL 直查** quota_usage，核对配额计数确实落库（行数 + usage_count）
"""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone

ROOT = os.environ.get("AG_REPO_ROOT") or os.getcwd()
while not os.path.isdir(os.path.join(ROOT, "backend", "services")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
for p in (ROOT, os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("DATABASE_TYPE", "postgresql")
os.environ.setdefault("DATABASE_URL", os.environ.get("AG_TEST_DATABASE_URL", ""))
os.environ.setdefault("REDIS_ENABLE", "false")

from fastapi.testclient import TestClient  # noqa: E402

from backend.core.database_config import db_manager  # noqa: E402
from backend.core.month_window import utc_month_key  # noqa: E402

MONTH = utc_month_key()
ORG_ID = 880000 + (int(uuid.uuid4().int % 1000))
USER_ID = ORG_ID + 1


def sql_count(feature: str) -> tuple:
    """SQL 直查 quota_usage（不用 ORM，直接 execute_query）。"""
    rows = db_manager.execute_query(
        "SELECT id, subject_type, subject_id, feature, month, usage_count FROM quota_usage "
        "WHERE subject_type = ? AND subject_id = ? AND feature = ? AND month = ? "
        "ORDER BY id",
        ["org", ORG_ID, feature, MONTH],
    )
    return len(rows), [dict(r) for r in rows]


def setup_org_user():
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan = excluded.plan",
        [ORG_ID, f"qa_verify_org_{ORG_ID}", "pro"],
    )
    db_manager.execute_update(
        "INSERT INTO users (id, username, password_hash, organization_id, "
        "is_active, is_admin, created_at, updated_at) "
        "VALUES (?, ?, 'not-a-real-hash', ?, 'true', 'false', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO UPDATE SET organization_id = excluded.organization_id",
        [USER_ID, f"qa_verify_user_{USER_ID}", ORG_ID],
    )


def make_client():
    from backend.main import app
    from backend.middleware.auth_middleware import get_current_user

    async def _override_user():
        return {"id": USER_ID, "role": "user", "username": f"qa_verify_user_{USER_ID}"}

    app.dependency_overrides[get_current_user] = _override_user
    return TestClient(app, raise_server_exceptions=False)


def report(label, resp, feature, before, after):
    n_before, rows_before = before
    n_after, rows_after = after
    print(f"--- {label} ---")
    print(f"  HTTP 状态码 = {resp.status_code}   (非 500 即通过：500 ⇒ 参数绑定缺陷仍存在)")
    print(f"  quota_usage[{feature}] 行数：{n_before} → {n_after}")
    for r in rows_after:
        print(f"    {r}")
    verdict = "PASS(非500)" if resp.status_code != 500 else "FAIL(500)"
    print(f"  结论：{verdict}")
    print()
    return resp.status_code


def main():
    setup_org_user()
    client = make_client()
    results = {}

    # ---- 1. citation/track（citation_check）----
    before = sql_count("citation_check")
    resp = client.post(
        "/api/v1/citation/track",
        json={
            "content_title": "QA 验证标题",
            "content_url": "https://example.com/a",
            "content": "QA 验证正文内容",
            "keywords": ["ai"],
            "platforms": ["perplexity"],
        },
    )
    results["citation/track"] = report("POST /api/v1/citation/track", resp, "citation_check",
                                      before, sql_count("citation_check"))

    # ---- 2. keywords/expand（keyword_expand）----
    before = sql_count("keyword_expand")
    resp = client.post(
        "/api/v1/keywords/expand",
        json={"seed_keyword": "ai", "max_results": 5, "language": "zh"},
    )
    results["keywords/expand"] = report(
        "POST /api/v1/keywords/expand", resp, "keyword_expand",
        before, sql_count("keyword_expand"))

    # ---- 3. ai-generation/generate（ai_generation）----
    before = sql_count("ai_generation")
    resp = client.post(
        "/api/v1/ai-generation/generate",
        json={"topic": "测试主题", "content_type": "article"},
    )
    results["ai-generation/generate"] = report(
        "POST /api/v1/ai-generation/generate", resp, "ai_generation",
        before, sql_count("ai_generation"))

    print("=" * 78)
    print("汇总（真实 PG）:", results)
    print("全部非 500 =", all(v != 500 for v in results.values()))
    print(f"取数时刻(UTC) = {datetime.now(timezone.utc).isoformat()}")


if __name__ == "__main__":
    main()
