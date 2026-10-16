"""QA-1016 BUG-003 回归（AUD-01/MIX-02）：审计任务必须落到 completed 或 failed，不能卡在 running。"""
import asyncio
import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import WebsiteAuditReport, AuditPage
import backend.services.website_audit_service as was


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    WebsiteAuditReport.__table__.create(engine)
    AuditPage.__table__.create(engine)
    s = sessionmaker(bind=engine)()
    yield s
    s.close()


class _Discovery:
    def __init__(self, url, max_pages):
        self.url = url

    async def discover_from_sitemap(self):
        return [self.url]

    async def discover_from_homepage(self):
        return [self.url]


class _Crawler:
    async def extract_batch(self, urls, progress_callback=None):
        return [{"title": "T", "content": "hello world " * 50, "word_count": 100} for _ in urls]


def _service(monkeypatch):
    monkeypatch.setattr(was, "WebsiteDiscovery", _Discovery)
    svc = was.WebsiteAuditService()
    svc.crawler = _Crawler()
    return svc


def _report(db):
    r = WebsiteAuditReport(user_id=1, url="https://example.com", domain="example.com", status="pending")
    db.add(r)
    db.commit()
    return r.id


def test_audit_completes_and_serializes_issues(db, monkeypatch):
    svc = _service(monkeypatch)
    rid = _report(db)
    result = asyncio.run(svc.start_audit(db, rid, max_pages=1))
    assert result.get("status") == "completed", result
    report = db.get(WebsiteAuditReport, rid)
    assert report.status == "completed"
    assert isinstance(json.loads(report.report_data), dict)
    page = db.query(AuditPage).filter_by(report_id=rid).one()
    assert isinstance(json.loads(page.issues), list)


def test_audit_db_error_marks_failed_not_running(db, monkeypatch):
    svc = _service(monkeypatch)
    rid = _report(db)
    # 复现原缺陷：list 原样写进 Text 列 -> commit 时 ProgrammingError，会话进入待回滚状态
    monkeypatch.setattr(was.json, "dumps", lambda obj, **k: obj)
    result = asyncio.run(svc.start_audit(db, rid, max_pages=1))
    assert "error" in result
    db.expire_all()
    report = db.get(WebsiteAuditReport, rid)
    assert report.status == "failed"
    assert report.error_message
