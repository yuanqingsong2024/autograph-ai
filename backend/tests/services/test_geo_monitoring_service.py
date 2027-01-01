"""可信 GEO 监测计划与复测服务单元测试。

覆盖：create_schedule 的前置校验（已发布资产/已发布执行/冻结问题集/成功基线）、
trigger_retest 幂等与窗口重叠拒绝。
"""

import hashlib
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.models.db_models import Base
from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOContentAsset,
    GEOMonitoringSchedule,
    GEOPublicationExecution,
    GEOQuestionSet,
    GEOSamplingRun,
)
from backend.schemas.geo_trusted import MonitoringRunCreate, MonitoringScheduleCreate
from backend.services.geo_monitoring_service import (
    GEOMonitoringError,
    GEOMonitoringService,
)


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    yield session
    session.close()
    engine.dispose()


def _seed_published_closed_loop(db: Session) -> dict[str, int]:
    """构造监测计划所需完整前置：published 资产/版本 + published 执行 + frozen 问题集 + success baseline。"""
    now = datetime.now(timezone.utc)
    asset = GEOContentAsset(user_id=1, campaign_id=10, title="已发布内容", status="published")
    db.add(asset)
    db.flush()
    version = GEOAssetVersion(
        user_id=1, asset_id=asset.id, version=1, title="已发布内容", content="正文",
        content_hash="a" * 64, approval_status="approved", approved_by=1,
        approved_at=now - timedelta(days=1),
    )
    db.add(version)
    db.flush()
    asset.current_version_id = version.id
    qset = GEOQuestionSet(
        user_id=1, campaign_id=10, brand_profile_id=1, name="冻结问题集", locale="zh-CN",
        version=1, status="frozen", set_hash="f" * 64,
    )
    db.add(qset)
    db.flush()
    baseline = GEOSamplingRun(
        user_id=1, campaign_id=10, question_set_id=qset.id, question_set_version=1,
        set_hash=qset.set_hash, source_type="model_api", provider="p", model="m",
        sample_label="API 模型样本", purpose="baseline", status="succeeded",
        window_start=now - timedelta(days=2), window_end=now - timedelta(days=1),
        config_hash="c" * 64, request_hash="r1" * 32,
        config_snapshot={"schema_version": 1},
    )
    db.add(baseline)
    db.flush()
    db.add(GEOPublicationExecution(
        user_id=1, campaign_id=10, asset_version_id=version.id, channel="auto",
        status="published", idempotency_key="pub-1", request_hash="p1" * 32,
        platform_post_id="post-1", publish_url="https://pub/1",
        provider_receipt_hash="r" * 64, published_at=now - timedelta(hours=1),
    ))
    db.commit()
    return {"asset": asset.id, "version": version.id, "qset": qset.id, "baseline": baseline.id}


def _schedule_create(version_id: int, baseline_id: int) -> MonitoringScheduleCreate:
    return MonitoringScheduleCreate(
        asset_version_id=version_id,
        baseline_run_id=baseline_id,
        source_types=["model_api", "manual_import"],
        interval_rule="daily",
        timezone="Asia/Shanghai",
    )


def test_create_schedule_requires_published_asset(db: Session) -> None:
    """Given 资产尚未发布，When 创建监测计划，Then 拒绝。"""
    seed = _seed_published_closed_loop(db)
    db.query(GEOContentAsset).filter(GEOContentAsset.id == seed["asset"]).update({"status": "approved"})
    db.commit()
    data = _schedule_create(seed["version"], seed["baseline"])
    with pytest.raises(GEOMonitoringError) as exc:
        GEOMonitoringService(db).create_schedule(1, data)
    assert exc.value.error_code == "GEO_ASSET_INVALID_STATE"


def test_create_schedule_requires_verifiable_publication(db: Session) -> None:
    """Given 已发布资产但无可核验的发布执行，When 创建监测计划，Then 拒绝。"""
    seed = _seed_published_closed_loop(db)
    db.query(GEOPublicationExecution).filter(
        GEOPublicationExecution.asset_version_id == seed["version"]
    ).update({"status": "failed"})
    db.commit()
    data = _schedule_create(seed["version"], seed["baseline"])
    with pytest.raises(GEOMonitoringError) as exc:
        GEOMonitoringService(db).create_schedule(1, data)
    assert exc.value.error_code == "GEO_ASSET_INVALID_STATE"


def test_create_schedule_happy_path_and_promotes_asset(db: Session) -> None:
    """Given 全部前置满足，When 创建监测计划，Then 生成 schedule 并推进资产为 monitoring。"""
    seed = _seed_published_closed_loop(db)
    schedule = GEOMonitoringService(db).create_schedule(
        1, _schedule_create(seed["version"], seed["baseline"])
    )
    assert schedule.status == "active"
    assert schedule.baseline_run_id == seed["baseline"]
    assert schedule.question_set_id == seed["qset"]
    assert schedule.next_run_at is not None
    db.refresh(db.query(GEOContentAsset).filter(GEOContentAsset.id == seed["asset"]).first())
    asset = db.query(GEOContentAsset).filter(GEOContentAsset.id == seed["asset"]).one()
    assert asset.status == "monitoring"


def test_create_schedule_rejects_truncated_baseline_for_slow_provider_source(db: Session) -> None:
    """Given 基线 source_type 不在 source_types 中，When 创建监测计划，Then GEO_COMPARISON_INCOMPATIBLE。"""
    seed = _seed_published_closed_loop(db)
    data = _schedule_create(seed["version"], seed["baseline"]).model_copy(
        update={"source_types": ["browser_automation"]}
    )
    with pytest.raises(GEOMonitoringError) as exc:
        GEOMonitoringService(db).create_schedule(1, data)
    assert exc.value.error_code == "GEO_COMPARISON_INCOMPATIBLE"


def test_trigger_retest_creates_queued_run_and_is_idempotent(db: Session) -> None:
    """Given 激活的监测计划与相同窗口，When 触发复测，Then 创建 queued retest；重复触发返回同一 Run。"""
    seed = _seed_published_closed_loop(db)
    service = GEOMonitoringService(db)
    schedule = service.create_schedule(1, _schedule_create(seed["version"], seed["baseline"]))

    start = datetime.now(timezone.utc)
    window = MonitoringRunCreate(window_start=start, window_end=start + timedelta(hours=1))
    run = service.trigger_retest(1, schedule.id, window)
    assert run.purpose == "retest"
    assert run.status == "queued"
    assert run.question_set_id == seed["qset"]
    assert run.set_hash == "f" * 64
    assert run.source_type == "model_api"

    repeat = service.trigger_retest(1, schedule.id, window)
    assert repeat.id == run.id
    db.refresh(schedule)
    assert schedule.last_run_id == run.id


def test_trigger_retest_rejects_overlapping_window(db: Session) -> None:
    """Given 复测窗口与基线重叠，When 触发复测，Then GEO_COMPARISON_INCOMPATIBLE。"""
    seed = _seed_published_closed_loop(db)
    service = GEOMonitoringService(db)
    schedule = service.create_schedule(1, _schedule_create(seed["version"], seed["baseline"]))
    baseline = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == seed["baseline"]).one()
    overlapping = MonitoringRunCreate(
        window_start=baseline.window_start + timedelta(minutes=30),
        window_end=baseline.window_end,
    )
    with pytest.raises(GEOMonitoringError) as exc:
        service.trigger_retest(1, schedule.id, overlapping)
    assert exc.value.error_code == "GEO_COMPARISON_INCOMPATIBLE"


def test_trigger_retest_non_owner_schedule_404(db: Session) -> None:
    """Given 计划属于用户 1，When 用户 2 触发，Then 视为不存在。"""
    seed = _seed_published_closed_loop(db)
    schedule = GEOMonitoringService(db).create_schedule(
        1, _schedule_create(seed["version"], seed["baseline"])
    )
    with pytest.raises(GEOMonitoringError) as exc:
        GEOMonitoringService(db).trigger_retest(
            2, schedule.id, MonitoringRunCreate()
        )
    assert exc.value.error_code == "GEO_NOT_FOUND"

def test_default_retests_advance_and_keep_baseline(db: Session) -> None:
    seed = _seed_published_closed_loop(db)
    service = GEOMonitoringService(db)
    schedule = service.create_schedule(1, _schedule_create(seed["version"], seed["baseline"]))
    first = service.trigger_retest(1, schedule.id, MonitoringRunCreate())
    second = service.trigger_retest(1, schedule.id, MonitoringRunCreate())
    assert second.window_start == first.window_end
    assert second.config_snapshot["baseline_run_id"] == seed["baseline"]
