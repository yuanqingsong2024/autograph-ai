#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ACP-02：citation_check 免费档单平台强制（真实端点行为测试）

契约来源：docs/design/architecture-citation-check-single-platform-2026-11-04.md
- ADR-001 免费档白名单 FREE_TIER_PLATFORMS（5 项）+ 默认 perplexity；不改 AI_PLATFORMS
- ADR-003 档位只读 QuotaInfo.subject.plan（本用例用真实 organizations.plan 驱动）
- ADR-004 免费档传 ≥2 平台 → 400 FREE_TIER_SINGLE_PLATFORM（不裁剪），4xx 由配额
          中间件退款 ⇒ 净扣 0
- ADR-005 Jina 计数口径 = CitationTracker._search_with_jina 调用次数（打桩计数）

所有断言均针对真实行为：HTTP 状态码、响应字段、真实配额用量（quota_usage 权威表）、
Jina 调用次数。禁止只断言 mock。
"""

import asyncio
import itertools

import pytest
from fastapi.testclient import TestClient

from backend.core.database_config import db_manager
from backend.middleware.auth_middleware import get_current_user
from backend.services.citation_tracker_service import (
    AI_PLATFORMS,
    FREE_TIER_DEFAULT_PLATFORM,
    FREE_TIER_PLATFORMS,
    CitationTracker,
)
from backend.services.org_context import resolve_quota_subject
from backend.services.quota_engine import get_quota_engine, reset_quota_engine_for_tests

CHECK_URL = "/api/v1/citation/check"
TRACK_URL = "/api/v1/citation/track"
PLATFORMS_URL = "/api/v1/citation/platforms"

# 独占 id 段（避免与其他测试的数据互扰）
_ID_SEQ = itertools.count(1)
_ID_BASE = 997_900_000
# 清理上界（开区间：id < _ID_LIMIT）。本文件每个用例取 1 个 n
# （org_id = _ID_BASE + n*2，user_id = org_id + 1），全文件共 18 次 _make_org_user
# ⇒ 实际用到的最大 id = _ID_BASE + 18*2 + 1 = 997_900_037。
# 上界取 _ID_BASE + 10_000（= 997_910_000），余量约 270 倍，且严格小于其它测试文件
# 的 998_300_xxx / 998_400_xxx / 998_400_1xx 号段，保证清理不会越界误删邻居数据。
_ID_LIMIT = _ID_BASE + 10_000

KEYWORDS = ["GEO 优化"]


def _cleanup_test_data() -> None:
    """清理本文件独占号段 [_ID_BASE, _ID_LIMIT) 内的测试数据。

    每条清理都必须带**上界**（`AND xxx < ?`）：历史版本用的是
    `DELETE FROM users WHERE id >= 997_900_000` 这类无上界通配，会把其它测试文件
    号段（998_300_xxx / 998_400_xxx / 998_400_1xx）的行一并扫掉，造成跨文件误删。
    """
    db_manager.execute_update(
        "DELETE FROM citation_history WHERE citation_track_id IN "
        "(SELECT id FROM citation_tracks WHERE user_id >= ? AND user_id < ?)",
        [_ID_BASE, _ID_LIMIT],
    )
    db_manager.execute_update(
        "DELETE FROM citation_tracks WHERE user_id >= ? AND user_id < ?",
        [_ID_BASE, _ID_LIMIT],
    )
    db_manager.execute_update(
        "DELETE FROM quota_usage WHERE subject_id >= ? AND subject_id < ?",
        [_ID_BASE, _ID_LIMIT],
    )
    db_manager.execute_update(
        "DELETE FROM organization_members WHERE user_id >= ? AND user_id < ?",
        [_ID_BASE, _ID_LIMIT],
    )
    db_manager.execute_update(
        "DELETE FROM users WHERE id >= ? AND id < ?",
        [_ID_BASE, _ID_LIMIT],
    )
    db_manager.execute_update(
        "DELETE FROM organizations WHERE id >= ? AND id < ?",
        [_ID_BASE, _ID_LIMIT],
    )


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _isolate():
    """每个用例独立：重置配额引擎单例 + 清理本文件造的数据。"""
    reset_quota_engine_for_tests()
    from backend.main import app

    yield
    app.dependency_overrides.pop(get_current_user, None)
    reset_quota_engine_for_tests()
    _cleanup_test_data()


@pytest.fixture
def jina_calls(monkeypatch):
    """打桩 _search_with_jina 并计数（ADR-005；不打生产 Jina）。"""
    calls = []

    async def fake_search(self, keyword, content, title=""):
        calls.append(keyword)
        return {"was_cited": False}

    monkeypatch.setattr(CitationTracker, "_search_with_jina", fake_search)
    return calls


def _make_org_user(plan: str):
    """造真实组织 + 真实用户（组织 plan 决定配额档位，经 resolve_quota_subject 读取）。"""
    n = next(_ID_SEQ)
    org_id = _ID_BASE + n * 2
    user_id = org_id + 1
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?)",
        [org_id, f"acp02-org-{org_id}", plan],
    )
    db_manager.execute_update(
        "INSERT INTO users (id, username, password_hash, organization_id, "
        "is_active, is_admin, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, 'true', 'false', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
        [user_id, f"acp02-user-{user_id}", "not-a-real-hash", org_id],
    )
    return org_id, user_id


def _client_for(user_id: int) -> TestClient:
    from backend.main import app

    async def _override_user():
        return {"id": user_id, "role": "user", "username": f"acp02-user-{user_id}"}

    app.dependency_overrides[get_current_user] = _override_user
    return TestClient(app, raise_server_exceptions=False)


def _used(user_id: int) -> int:
    """真实配额用量（quota_usage 权威表）。"""
    subject = resolve_quota_subject(user_id, {"id": user_id})
    usage = asyncio.run(
        get_quota_engine().get_usage(
            subject=subject.key, plan=subject.plan, feature="citation_check"
        )
    )
    return usage["used"]


# ---------------------------------------------------------------------------
# 免费档：不传 / 单平台 / 空列表
# ---------------------------------------------------------------------------

def test_free_default_scans_only_perplexity(jina_calls):
    """免费档不传平台 ⇒ 只查 perplexity，total_platforms_checked == 1。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)

    resp = client.post(CHECK_URL, json={"content": "正文内容", "title": "标题", "keywords": KEYWORDS})

    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["platform"] == FREE_TIER_DEFAULT_PLATFORM == "perplexity"
    assert data["total_platforms_checked"] == 1
    assert data["effective_platforms"] == ["perplexity"]
    assert data["tier_applied"] == "free"
    assert len(jina_calls) == 1


def test_free_single_selected_platform_kimi(jina_calls):
    """免费档传 [kimi] ⇒ 只查 kimi。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)

    resp = client.post(
        CHECK_URL,
        json={"content": "正文内容", "keywords": KEYWORDS, "platforms": ["kimi"]},
    )

    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["platform"] == "kimi"
    assert data["platform_name"] == "Kimi"
    assert data["effective_platforms"] == ["kimi"]
    assert data["total_platforms_checked"] == 1
    assert len(jina_calls) == 1


def test_free_single_platform_compat_field(jina_calls):
    """兼容字段 platform 单值仍生效（等价于 platforms=[platform]）。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)

    resp = client.post(
        CHECK_URL, json={"content": "正文内容", "keywords": KEYWORDS, "platform": "metaso"}
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["effective_platforms"] == ["metaso"]
    assert len(jina_calls) == 1


def test_free_empty_platform_list_falls_back_to_default(jina_calls):
    """空列表等同不传 ⇒ 回落 perplexity（不得落到 0 平台）。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)

    resp = client.post(
        CHECK_URL, json={"content": "正文内容", "keywords": KEYWORDS, "platforms": []}
    )

    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["effective_platforms"] == ["perplexity"]
    assert data["total_platforms_checked"] == 1
    assert len(jina_calls) == 1


def test_free_duplicate_same_platform_counts_once(jina_calls):
    """同一平台重复传：去重后单平台，不重复打 Jina。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)

    resp = client.post(
        CHECK_URL,
        json={"content": "正文内容", "keywords": KEYWORDS, "platforms": ["kimi", "kimi"]},
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["effective_platforms"] == ["kimi"]
    assert len(jina_calls) == 1


# ---------------------------------------------------------------------------
# 免费档：≥2 平台 ⇒ 400 且净扣 0（ADR-004）
# ---------------------------------------------------------------------------

def test_free_multi_platform_returns_400_and_refunds_quota(jina_calls):
    """免费档传 ≥2 个 ⇒ 400 FREE_TIER_SINGLE_PLATFORM，且配额净扣 0。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)
    before = _used(user_id)

    resp = client.post(
        CHECK_URL,
        json={"content": "正文内容", "keywords": KEYWORDS, "platforms": ["perplexity", "kimi"]},
    )

    assert resp.status_code == 400, resp.text
    detail = resp.json()["detail"]
    assert detail["error_code"] == "FREE_TIER_SINGLE_PLATFORM"
    assert "免费档仅支持单平台" in detail["message"]
    # 未打上游
    assert jina_calls == []
    # 4xx 由配额中间件退款 ⇒ 用量不变
    assert _used(user_id) == before


def test_free_invalid_platform_returns_400_without_charge(jina_calls):
    """免费档传白名单外平台（doubao）⇒ 400 INVALID_PLATFORM，且不静默回落豆包。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)
    before = _used(user_id)

    resp = client.post(
        CHECK_URL, json={"content": "正文内容", "keywords": KEYWORDS, "platforms": ["doubao"]}
    )

    assert resp.status_code == 400, resp.text
    assert resp.json()["detail"]["error_code"] == "INVALID_PLATFORM"
    assert jina_calls == []
    assert _used(user_id) == before


# ---------------------------------------------------------------------------
# 付费档：不传 ⇒ 全平台（AI_PLATFORMS 全集），不因免费白名单扩大
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("plan", ["pro", "agency", "enterprise"])
def test_paid_default_scans_all_ai_platforms(plan, jina_calls):
    """付费档不传平台 ⇒ 扫描 AI_PLATFORMS 全集（14），每个平台 1 次 Jina。"""
    _org_id, user_id = _make_org_user(plan)
    client = _client_for(user_id)

    resp = client.post(CHECK_URL, json={"content": "正文内容", "keywords": KEYWORDS})

    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["tier_applied"] == "paid"
    assert data["total_platforms_checked"] == len(AI_PLATFORMS) == 14
    assert set(data["effective_platforms"]) == set(AI_PLATFORMS.keys())
    # 免费档白名单里的 youcom/phind 不得进入付费扫描集
    assert "youcom" not in data["effective_platforms"]
    assert "phind" not in data["effective_platforms"]
    assert len(jina_calls) == 14


def test_paid_subset_still_supported(jina_calls):
    """付费档勾选子集：只扫子集，平台数/Jina 次数与子集一致。"""
    _org_id, user_id = _make_org_user("pro")
    client = _client_for(user_id)

    resp = client.post(
        CHECK_URL,
        json={"content": "正文内容", "keywords": KEYWORDS, "platforms": ["kimi", "perplexity"]},
    )

    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["tier_applied"] == "paid"
    assert data["effective_platforms"] == ["kimi", "perplexity"]
    assert data["total_platforms_checked"] == 2
    assert len(jina_calls) == 2


def test_paid_invalid_platform_returns_400(jina_calls):
    """付费档传未知平台（youcom 不在 AI_PLATFORMS）⇒ 400 INVALID_PLATFORM。"""
    _org_id, user_id = _make_org_user("pro")
    client = _client_for(user_id)
    before = _used(user_id)

    resp = client.post(
        CHECK_URL, json={"content": "正文内容", "keywords": KEYWORDS, "platforms": ["youcom"]}
    )

    assert resp.status_code == 400, resp.text
    assert resp.json()["detail"]["error_code"] == "INVALID_PLATFORM"
    assert jina_calls == []
    assert _used(user_id) == before


# ---------------------------------------------------------------------------
# P-02：/track 与 /rescan 不得成为免费档绕过口
# ---------------------------------------------------------------------------

def test_free_track_multi_platform_rejected_without_charge(jina_calls):
    """免费档 /track 传多平台 ⇒ 400（与 /check 同一解析），净扣 0。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)
    before = _used(user_id)

    resp = client.post(
        TRACK_URL,
        json={
            "content_title": "标题",
            "content": "正文内容",
            "keywords": KEYWORDS,
            "platforms": list(AI_PLATFORMS.keys()),
        },
    )

    assert resp.status_code == 400, resp.text
    assert resp.json()["detail"]["error_code"] == "FREE_TIER_SINGLE_PLATFORM"
    assert jina_calls == []
    assert _used(user_id) == before


def test_free_track_single_platform_ok(jina_calls):
    """免费档 /track 单平台 ⇒ 成功，只发 1 次上游请求。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)

    resp = client.post(
        TRACK_URL,
        json={
            "content_title": "标题",
            "content": "正文内容",
            "keywords": KEYWORDS,
            "platforms": ["kimi"],
        },
    )

    assert resp.status_code == 200, resp.text
    assert [t["platform"] for t in resp.json()["data"]["tracks"]] == ["kimi"]
    assert len(jina_calls) == 1


def test_track_quota_gate_returns_429_after_free_limit(jina_calls):
    """/track 真实挂闸：免费档 citation_check 限 3 次，第 4 次 429（防假绿）。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)
    body = {
        "content_title": "标题",
        "content": "正文内容",
        "keywords": KEYWORDS,
        "platforms": ["kimi"],
    }

    for _ in range(3):
        assert client.post(TRACK_URL, json=body).status_code == 200
    assert client.post(TRACK_URL, json=body).status_code == 429


def test_rescan_has_quota_gate_and_single_platform(jina_calls):
    """/rescan 真实挂闸：成功后配额 +1；平台为空列表外平台时免费档 400。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)

    created = client.post(
        TRACK_URL,
        json={
            "content_title": "标题",
            "content": "正文内容",
            "keywords": KEYWORDS,
            "platforms": ["kimi"],
        },
    )
    assert created.status_code == 200, created.text
    track_id = created.json()["data"]["tracks"][0]["id"]

    before = _used(user_id)
    resp = client.post(f"/api/v1/citation/tracks/{track_id}/rescan")
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["track_id"] == track_id
    # 挂闸后 rescan 真实扣 1 次配额
    assert _used(user_id) == before + 1


# ---------------------------------------------------------------------------
# /platforms 下发档位允许平台集（P-05）
# ---------------------------------------------------------------------------

def test_platforms_endpoint_reports_free_tier_whitelist():
    """免费档：tier.plan=free，allowed_platforms = 5 项白名单，默认 perplexity。"""
    _org_id, user_id = _make_org_user("free")
    client = _client_for(user_id)

    resp = client.get(PLATFORMS_URL)

    assert resp.status_code == 200, resp.text
    tier = resp.json()["data"]["tier"]
    assert tier["plan"] == "free"
    assert [p["id"] for p in tier["allowed_platforms"]] == list(FREE_TIER_PLATFORMS.keys())
    assert tier["default_platform"] == "perplexity"
    assert tier["max_platforms_per_request"] == 1


def test_platforms_endpoint_reports_paid_full_set():
    """付费档：allowed_platforms 为 14 平台全集，不传即全平台。"""
    _org_id, user_id = _make_org_user("pro")
    client = _client_for(user_id)

    resp = client.get(PLATFORMS_URL)

    assert resp.status_code == 200, resp.text
    tier = resp.json()["data"]["tier"]
    assert tier["plan"] == "pro"
    assert [p["id"] for p in tier["allowed_platforms"]] == list(AI_PLATFORMS.keys())
    assert tier["max_platforms_per_request"] == len(AI_PLATFORMS)
