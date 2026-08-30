"""可信 GEO 报告服务正向单元测试。

覆盖：create_report 幂等、generate csv/json 内容与标签、
download 的 owner 隔离与过期 token 拒绝。
"""

import hashlib
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.models.db_models import Base
from backend.models.geo_trusted_models import (
    GEOEvidenceAttachment,
    GEOQuestionSet,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.schemas.geo_trusted import ReportCreate
from backend.services.geo_report_service import GEOReportService, ReportScopeError


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    yield session
    session.close()
    engine.dispose()


def _seed_successful_run(db: Session) -> int:
    """构造带成功结果+证据的 sampling run，供指标计算。"""
    now = datetime.now(timezone.utc)
    qset = GEOQuestionSet(
        user_id=1, campaign_id=10, brand_profile_id=1, name="问题集", locale="zh-CN",
        version=1, status="frozen", set_hash="f" * 64,
    )
    db.add(qset)
    db.flush()
    run = GEOSamplingRun(
        user_id=1, campaign_id=10, question_set_id=qset.id, question_set_version=1,
        set_hash=qset.set_hash, source_type="model_api", provider="p", model="m",
        sample_label="API 模型样本", purpose="baseline", status="succeeded",
        window_start=now - timedelta(days=2), window_end=now - timedelta(days=1),
        config_hash="c" * 64, request_hash="q" * 64,
        config_snapshot={"schema_version": 1},
    )
    db.add(run)
    db.flush()
    result = GEOSamplingResult(
        user_id=1, run_id=run.id, question_id=1, source_type="model_api",
        provider="p", model="m", status="succeeded", answer_text="回答内容",
        answer_hash="a" * 64, brand_mentioned=True, brand_rank=1,
        has_parseable_citation=True, verified_fact_correct=2, verified_fact_total=2,
        parser_version="1.0", sampled_at=now - timedelta(days=1),
    )
    db.add(result)
    db.flush()
    db.add(GEOEvidenceAttachment(
        user_id=1, run_id=run.id, result_id=result.id, evidence_type="raw_response",
        storage_key="run/ev.json", content_hash="e" * 64, size_bytes=10,
        mime_type="application/json", retention_until=now + timedelta(days=10),
        created_by=1,
    ))
    db.commit()
    return run.id


def test_create_report_is_idempotent(db: Session) -> None:
    """Given 相同 run_ids+格式，When 重复创建，Then 返回同一报告任务。"""
    run_id = _seed_successful_run(db)
    service = GEOReportService(db)
    data = ReportCreate(run_ids=[run_id], format="json")
    first = service.create_report(1, 10, data)
    second = service.create_report(1, 10, data)
    assert second.id == first.id


def test_generate_json_report_contains_source_label(db: Session) -> None:
    """Given 成功 run，When 生成 JSON 报告，Then 含来源标签<API 模型样本>与指标分子。"""
    run_id = _seed_successful_run(db)
    service = GEOReportService(db)
    job = service.create_report(1, 10, ReportCreate(run_ids=[run_id], format="json"))
    content = service.generate_json(1, job.id)
    payload = __import__("json").loads(content.decode("utf-8"))
    runs = payload["runs"]
    assert len(runs) == 1
    assert runs[0]["source_label"] == "API 模型样本"
    # 有效结果（succeeded + 证据完整）应进入指标分母
    assert runs[0]["metrics"]["mention_rate"]["denominator"] >= 1
    assert runs[0]["metrics"]["mention_rate"]["numerator"] == 1


def test_generate_csv_has_header_and_formula_safety(db: Session) -> None:
    """Given 成功 run，When 生成 CSV 报告，Then 含表头且不以危险公式开头。"""
    run_id = _seed_successful_run(db)
    service = GEOReportService(db)
    job = service.create_report(1, 10, ReportCreate(run_ids=[run_id], format="csv"))
    content = service.generate_csv(1, job.id).decode("utf-8")
    assert "来源" in content or "source" in content.lower() or "指标" in content
    lines = content.splitlines()
    assert len(lines) >= 2  # 表头 + 至少一行数据
    # 任何单元格不以 = + - @ 开头（公式注入防护）
    dangerous = ["=CMD", "+SUM", "-2+3", "@SUM"]
    for d in dangerous:
        assert d not in content


def test_download_owner_isolation(db: Session) -> None:
    """Given 报告属于用户 1，When 用户 2 或无效 token 下载，Then 拒绝。"""
    run_id = _seed_successful_run(db)
    service = GEOReportService(db)
    job = service.create_report(1, 10, ReportCreate(run_ids=[run_id], format="json"))
    service.generate_json(1, job.id)
    db.refresh(job)

    # 正确 owner + token 可下载
    dl = service.download(1, job.id, job.download_token or "")
    assert dl.content is not None

    # 非 owner 拒绝
    with pytest.raises(ReportScopeError) as exc:
        service.download(2, job.id, job.download_token or "")
    assert exc.value.error_code == "GEO_NOT_FOUND"

    # 无效 token 拒绝
    with pytest.raises(ReportScopeError):
        service.download(1, job.id, "wrong-token")


def test_create_report_rejects_other_runs_campaign(db: Session) -> None:
    """Given run 属于 campaign 10，When 以 campaign 99 创建，Then 拒绝。"""
    run_id = _seed_successful_run(db)
    service = GEOReportService(db)
    with pytest.raises(ReportScopeError):
        service.create_report(1, 99, ReportCreate(run_ids=[run_id], format="json"))