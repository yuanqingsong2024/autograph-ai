"""
P0-2 · 前后端契约测试：/api/v1/geo-audit/website 响应契约（t_cf8f44d8）。

以「后端实际响应」为基准（打真端点 + monkeypatch 掉爬虫/评分），断言：
  - data.summary 键集合固定（单一字段名，无 report_to_dict 那套别名）
  - dimension_avgs 含 4 键 structure/answerability/eeat/readability
  - issues_summary.critical = fix_list 中 priority == "high" 的条目数
  - fix_list[].evidence_pages 元素为 URL 字符串（非 {url,title} 对象）
  - fix_list[].dimension_label 存在且取自 DIMENSION_LABELS

变异判据：把 evidence_pages 改回对象数组 / 把 dimension_avgs 键改回 entity/citation
⇒ 本文件用例必须变红。
"""
from typing import Any, Dict, List

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import geo_audit
from backend.services import website_geo_audit_service as svc
from backend.services.geo_audit_fix_list import DIMENSION_LABELS

USER = {"id": 556677, "role": "user", "username": "geo_audit_contract"}


def _page(url: str, score: int = 60) -> Any:
    """构造一个 completed 页面，带一条 high 优先级建议（用真实 dataclass）。"""
    from backend.services.website_geo_audit_service import PageGEOAnalysis

    return PageGEOAnalysis(
        url=url,
        title=url,
        word_count=100,
        geo_score=score,
        grade="C",
        status="completed",
        structure_score=score,
        citation_score=score,
        entity_score=score,
        readability_score=score,
        suggestions=[
            {"type": "citation", "message": "缺少数据引用", "priority": "high"}
        ],
    )


def _report(pages: List[Any]) -> Any:
    return type(
        "R",
        (),
        {
            "url": "https://e.com",
            "domain": "e.com",
            "audit_time": "2026-12-09T00:00:00",
            "page_results": pages,
            "analyzed_pages": len(pages),
            "total_pages": len(pages),
            "overall_geo_score": 60,
            "overall_grade": "C",
            "avg_structure_score": 60,
            "avg_citation_score": 60,
            "avg_entity_score": 60,
            "avg_readability_score": 60,
            "pages_with_issues": 0,
            "critical_issues_count": 0,
            "warning_issues_count": 0,
            "suggestion_issues_count": 0,
            "common_issues": [],
            "top_issues": [],
            "prioritized_suggestions": [],
            "platform_recommendations": {},
        },
    )()


@pytest.fixture
def client(monkeypatch) -> TestClient:
    """内存配额后端 + DB 真实用户 + 抬限额，绕 Redis（沿用既有退款测试范式）。"""
    import asyncio

    from backend.core.database_config import db_manager
    from backend.middleware.auth_middleware import get_current_user
    from backend.middleware.quota_middleware import resolve_quota_subject
    from backend.services.quota_engine import QuotaEngine, get_quota_engine

    uid = 556677
    db_manager.execute_update(
        "INSERT INTO users (id, username, password_hash, organization_id, "
        "created_at, updated_at) VALUES (?, ?, 'x', NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO NOTHING",
        [uid, "geo_audit_contract"],
    )

    # 固定内存后端 + 抬高 free 档 website_audit 限额
    monkeypatch.setattr(QuotaEngine, "redis_enabled", False, raising=False)
    engine = get_quota_engine()
    monkeypatch.setattr(engine, "redis_enabled", False, raising=False)
    monkeypatch.setattr(engine, "backend", "memory", raising=False)
    patched = {plan: dict(feats) for plan, feats in QuotaEngine.PLAN_LIMITS.items()}
    patched.setdefault("free", {})["website_audit"] = 100
    monkeypatch.setattr(QuotaEngine, "PLAN_LIMITS", patched)

    # 单测连续打多次，确保不被限额 429（重置已用）
    subject = resolve_quota_subject(uid, USER)
    try:
        asyncio.run(engine.reset_usage(subject=subject.key))  # 若无此方法则忽略
    except AttributeError:
        pass

    app = FastAPI()
    app.include_router(geo_audit.router)
    app.dependency_overrides[get_current_user] = lambda: USER
    # monkeypatch 掉真实爬虫/评分
    monkeypatch.setattr(
        svc.WebsiteGEOAuditService,
        "audit_website",
        async_ok(_report([_page("https://e.com/1"), _page("https://e.com/2")])),
    )
    return TestClient(app, raise_server_exceptions=False)


def async_ok(report: Any):
    async def _ok(self, *a, **k):
        return report
    return _ok


def _data(resp) -> Dict[str, Any]:
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["success"] is True, body
    return body["data"]


def test_summary_key_set_is_single_source(client):
    """summary 键集合固定；不得出现 report_to_dict 那套别名。"""
    data = _data(client.post("/api/v1/geo-audit/website", json={"url": "https://e.com"}))
    summary = data["summary"]
    assert set(summary.keys()) == {
        "pages_analyzed",
        "total_pages",
        "pages_failed",
        "avg_geo_score",
        "dimension_avgs",
        "issues_summary",
    }
    # report_to_dict 那套名字不得出现在 /website summary
    for forbidden in ("analyzed_pages", "overall_geo_score", "overall_grade",
                      "dimension_scores"):
        assert forbidden not in summary, f"出现禁用别名: {forbidden}"


def test_dimension_avgs_has_four_keys(client):
    """dimension_avgs 含 4 键，值为数值。"""
    data = _data(client.post("/api/v1/geo-audit/website", json={"url": "https://e.com"}))
    avgs = data["summary"]["dimension_avgs"]
    assert set(avgs.keys()) == {"structure", "answerability", "eeat", "readability"}
    for k, v in avgs.items():
        assert isinstance(v, (int, float)), f"{k} 非数值: {v!r}"


def test_issues_critical_counts_high_priority_fixes(client):
    """issues_summary.critical = fix_list 中 priority=='high' 条目数。"""
    data = _data(client.post("/api/v1/geo-audit/website", json={"url": "https://e.com"}))
    fix_list = data["fix_list"]
    expected = sum(1 for f in fix_list if f.get("priority") == "high")
    assert data["summary"]["issues_summary"]["critical"] == expected
    assert expected >= 1  # fixture 每页都有一条 high


def test_evidence_pages_are_url_strings(client):
    """evidence_pages 每一项都是 URL 字符串，非 {url,title} 对象。"""
    data = _data(client.post("/api/v1/geo-audit/website", json={"url": "https://e.com"}))
    fix_list = data["fix_list"]
    assert len(fix_list) >= 1
    for item in fix_list:
        for ev in item["evidence_pages"]:
            assert isinstance(ev, str), f"evidence 非字符串: {ev!r}"
            assert ev.startswith("http"), ev


def test_fix_item_has_dimension_label(client):
    """fix_item 含 dimension_label，值取自 DIMENSION_LABELS。"""
    data = _data(client.post("/api/v1/geo-audit/website", json={"url": "https://e.com"}))
    for item in data["fix_list"]:
        assert "dimension_label" in item
        assert item["dimension_label"] == DIMENSION_LABELS.get(item["dimension"], item["dimension"])
