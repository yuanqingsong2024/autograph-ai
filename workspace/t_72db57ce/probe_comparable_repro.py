#!/usr/bin/env python
"""QA 探针 probe_comparable_repro.py — 复现 comparable 分支 KeyError（两期完整场景）。

构造：上期 10/10 完整 + 本期 10/10 完整 → 两期 coverage 均 >= 90%
      → compute_trend 走到 comparison 状态机 L962 `current_period["matched_cells"]`
      → _trend_period 返回 dict 无 matched_cells key → KeyError → 500

用法：env -u PYTHONPATH -u VIRTUAL_ENV <venv>/bin/python probe_comparable_repro.py
"""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timedelta, timezone

WT_ROOT = "/tmp/qa-ai-vis-wt-72db57ce"
if WT_ROOT not in sys.path:
    sys.path.insert(0, WT_ROOT)

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import (
    GEOAIObservation, GEOAITrackerPrompt, GEOQuestion, GEOSamplingRun,
)
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.core.database import get_db


def main() -> int:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add(User(id=1, username="owner", password_hash="hash"))
    session.commit()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}

    def _override_get_db():
        yield session

    app.dependency_overrides[get_db] = _override_get_db
    reset_idempotency()
    client = TestClient(app, raise_server_exceptions=False)

    suffix = uuid.uuid4().hex[:8]
    brand = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "复现活动", "canonical_name": "复现品牌", "website_url": "https://brand.com"},
        headers={"Idempotency-Key": f"imp-brand-{suffix}"},
    )
    assert brand.status_code == 201, brand.text
    data = brand.json()["data"]
    brand_id, campaign_id = data["brand"]["id"], data["campaign"]["id"]
    qset = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "复现问题集", "locale": "zh-CN"},
        headers={"Idempotency-Key": f"imp-qset-{suffix}"},
    )
    qset_id = qset.json()["data"]["id"]
    for i in range(1, 11):
        client.post(
            f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
            json={"text": f"复现问题{i}", "intent": "general", "position": i},
            headers={"Idempotency-Key": f"imp-q-{suffix}-{i}"},
        )
    client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={}, headers={"Idempotency-Key": f"imp-freeze-{suffix}"},
    )
    tr = client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={"campaign_id": campaign_id, "name": "复现追踪器", "question_set_id": qset_id},
    )
    assert tr.status_code == 201, tr.text
    tracker_id = tr.json()["data"]["tracker"]["id"]

    now = datetime.now(timezone.utc)
    prompts = session.query(GEOAITrackerPrompt).filter(GEOAITrackerPrompt.tracker_id == tracker_id).order_by(GEOAITrackerPrompt.id.asc()).all()
    questions = session.query(GEOQuestion).filter(GEOQuestion.question_set_id == qset_id).order_by(GEOQuestion.position.asc()).all()

    def _add_run(days_ago: int, answered: int, total: int) -> None:
        created_at = now - timedelta(days=days_ago)
        run = GEOSamplingRun(
            user_id=1, campaign_id=campaign_id, question_set_id=qset_id,
            question_set_version=1, set_hash="z" * 64, source_type="model_api",
            sample_label=f"repro-{days_ago}", purpose="retest", status="succeeded",
            window_start=created_at - timedelta(hours=1), window_end=created_at,
            config_hash="f" * 64, request_hash=f"repro-{days_ago}-{uuid.uuid4().hex[:6]}",
            config_snapshot={"schema_version": 1, "ai_visibility": {"tracker_id": tracker_id, "engines": ["own_model_api"]}},
            created_at=created_at, updated_at=created_at,
        )
        session.add(run)
        session.flush()
        for i in range(total):
            session.add(GEOAIObservation(
                user_id=1, tracker_id=tracker_id, run_id=run.id,
                prompt_id=prompts[i].id, question_id=questions[i].id, engine="own_model_api",
                status="completed", answer_status="answered" if i < answered else "no_answer",
                brand_mentioned=True, citation_count=0, parse_quality="structured",
                created_at=created_at, updated_at=created_at,
            ))
        session.commit()

    _add_run(10, 10, 10)  # 上期 10/10 完整
    _add_run(1, 10, 10)   # 本期 10/10 完整 → 两期均 >= 90% → comparable 分支

    trend = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend?days=7")
    print(f"trend status={trend.status_code}")
    print(f"trend body={trend.text[:500]}")
    if trend.status_code == 500:
        print("\n>>> 复现成功：两期完整（comparable 场景）trend 接口 500 KeyError: 'matched_cells'")
        return 1
    print("\n>>> 未复现：trend 返回", trend.json().get("data", {}).get("comparison"))
    return 0


if __name__ == "__main__":
    sys.exit(main())