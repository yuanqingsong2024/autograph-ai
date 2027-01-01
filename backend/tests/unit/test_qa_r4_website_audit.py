"""QA R4 BUG-022 / BUG-023 回归。"""
import asyncio
import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import WebsiteAuditReport, AuditPage
import backend.services.website_audit_service as was
from backend.routers import website_audit as router_mod


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    WebsiteAuditReport.__table__.create(engine)
    AuditPage.__table__.create(engine)
    s = sessionmaker(bind=engine)()
    yield s
    s.close()


class _Discovery:
    URLS = ["https://example.com/a", "https://example.com/b"]

    def __init__(self, url, max_pages):
        pass

    async def discover_from_sitemap(self):
        return list(self.URLS)

    async def discover_from_homepage(self):
        return list(self.URLS)


def _crawler(ok_flags):
    class _C:
        async def extract_batch(self, urls, progress_callback=None):
            return [
                {"title": "T", "content": "hello world " * 50, "word_count": 100} if ok
                else {"error": "fetch failed"}
                for ok, _ in zip(ok_flags, urls)
            ]
    return _C()


def _run(db, monkeypatch, ok_flags):
    monkeypatch.setattr(was, "WebsiteDiscovery", _Discovery)
    svc = was.WebsiteAuditService()
    svc.crawler = _crawler(ok_flags)
    r = WebsiteAuditReport(user_id=1, url="https://example.com", domain="example.com", status="pending")
    db.add(r)
    db.commit()
    result = asyncio.run(svc.start_audit(db, r.id, max_pages=2))
    db.expire_all()
    return r.id, result, db.get(WebsiteAuditReport, r.id)


def test_zero_pages_analyzed_is_failed_with_null_scores(db, monkeypatch):
    _, result, report = _run(db, monkeypatch, [False, False])
    assert report.status == "failed" and result["status"] == "failed"
    assert report.analyzed_pages == 0
    assert report.seo_score_avg is None and report.geo_score_avg is None
    assert report.error_message
    history = asyncio.run(router_mod.get_audit_history(
        page=1, page_size=10, status="failed", db=db, current_user={"id": 1}))
    failed = history["data"]["reports"][0]
    assert failed["id"] == report.id and failed["error_message"] == report.error_message
    assert failed["seo_score_avg"] is None


def test_some_pages_analyzed_is_partial(db, monkeypatch):
    _, result, report = _run(db, monkeypatch, [True, False])
    assert report.status == "partial" and result["status"] == "partial"
    assert report.analyzed_pages == 1
    assert report.seo_score_avg is not None


def test_all_pages_analyzed_is_completed(db, monkeypatch):
    _, _, report = _run(db, monkeypatch, [True, True])
    assert report.status == "completed"


def test_pages_endpoints_return_analyzed_at_without_500(db, monkeypatch):
    rid, _, _ = _run(db, monkeypatch, [True, False])
    user = {"id": 1}
    history = asyncio.run(router_mod.get_audit_history(
        page=1, page_size=10, status=None, db=db, current_user=user))
    selected = history["data"]["reports"][0]
    assert selected["id"] == rid
    report = asyncio.run(router_mod.get_audit_report(
        report_id=selected["id"], db=db, current_user=user))["data"]
    assert report["id"] == rid and report["status"] == selected["status"]
    out = asyncio.run(router_mod.get_audit_pages(
        report_id=rid, page=1, page_size=20, sort_by="seo_score", order="asc", db=db, current_user=user))
    items = out["data"]["items"] if "items" in out["data"] else out["data"]["pages"]
    analyzed = [p for p in items if p["status"] == "analyzed"]
    assert analyzed and analyzed[0]["analyzed_at"]
    detail = asyncio.run(router_mod.get_page_detail(
        report_id=rid, page_id=analyzed[0]["id"], db=db, current_user=user))["data"]
    assert isinstance(detail["seo_result"], dict) and detail["analyzed_at"] and detail["crawled_at"]
    failed = [p for p in items if p["status"] == "failed"][0]
    d2 = asyncio.run(router_mod.get_page_detail(report_id=rid, page_id=failed["id"], db=db, current_user=user))["data"]
    assert d2["error_message"] == "fetch failed"


def test_report_for_failed_audit_says_failed(db, monkeypatch):
    from fastapi import HTTPException
    rid, _, _ = _run(db, monkeypatch, [False, False])
    with pytest.raises(HTTPException) as ei:
        asyncio.run(router_mod.get_audit_report(report_id=rid, db=db, current_user={"id": 1}))
    assert ei.value.status_code == 400
    assert "已失败" in ei.value.detail and "尚未完成" not in ei.value.detail


def test_report_returns_fix_categories_matching_service(db, monkeypatch):
    """CI-FOLLOWUP：/report 响应必须返回 service 层已生成的 fix_categories（原 router 漏读）。"""
    rid, _, _ = _run(db, monkeypatch, [True, True])
    report = db.get(WebsiteAuditReport, rid)
    expected = json.loads(report.report_data)["fix_categories"]
    # 本 fixture（两页均成功）在 service 层必然产生非空聚合结果
    assert expected, "fixture 未生成 fix_categories，断言失去意义"

    out = asyncio.run(router_mod.get_audit_report(
        report_id=rid, db=db, current_user={"id": 1}))
    data = out["data"]

    # 1) 字段存在且与 service 层生成结果完全一致
    assert "fix_categories" in data
    assert data["fix_categories"] == expected
    # 2) 结构与前端 AuditFixCategory 契约对齐（8 键，一个不多一个不少）
    assert isinstance(data["fix_categories"], list)
    assert set(data["fix_categories"][0].keys()) == {
        "category", "label", "icon", "path",
        "issue_count", "severity_max", "affected_pages_count", "deep_link",
    }
