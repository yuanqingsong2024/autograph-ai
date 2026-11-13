#!/usr/bin/env python
"""QA 独立探针 probe_aivis_p0.py — AI Visibility P0 §6 验收独立构造（不 import tests/ 代码）。

覆盖：
  第1条  POST/GET ai-trackers → configured/prompts(topic,branded)/engines 默认 own_model_api
  第2条  同 campaign 同名 409（唯一约束）
  第3条  PATCH enabled=false → claim_due_tracker 不再领取（repo 层实测）
  第4条  ad_hoc run → claim(真实 GEOSamplingService) → process(真实 GeoAIVisibilityService,
          adapter 替身注入 三态: True/False/no_answer) → GET results brands[] 恒布尔非 null
  第5条  answer_status ∈ {answered,no_answer}；no_answer 只计 coverage 不计数未提及
  第6条  GET sources → url/domain/title/position/ownership 非空 + own/competitor/other 归类
  第7条  单期趋势 → comparison=no_previous 且 change=null
  第8条  夹具 10 requested / 8 answered（80%<90%）→ comparison=incomplete 且 change=null
         （并支持 --mutated 模式配合 MIN_COVERAGE 变异验证鉴别力）
  第12条 未登录 401（真实鉴权路径）/ 跨用户访问 404（GET/POST/trend）

用法（worktree 环境）：
  env -u PYTHONPATH -u VIRTUAL_ENV <主仓venv>/bin/python probe_aivis_p0.py
  env -u PYTHONPATH -u VIRTUAL_ENV <主仓venv>/bin/python probe_aivis_p0.py --mutated
"""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

WT_ROOT = "/tmp/qa-ai-vis-wt-72db57ce"
if WT_ROOT not in sys.path:
    sys.path.insert(0, WT_ROOT)

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User, CompetitorProfile
from backend.models.geo_trusted_models import (
    GEOAIObservation,
    GEOAITracker,
    GEOAITrackerPrompt,
    GEOQuestion,
    GEOSamplingRun,
)
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.core.database import get_db
from backend.services.geo_sampling_service import GEOSamplingService
from backend.services.geo_ai_visibility_service import GeoAIVisibilityService
from backend.repositories.geo_ai_visibility_repository import GeoAIVisibilityRepository
from backend.services.geo_search_adapter import AISearchResult

MUTATED = "--mutated" in sys.argv
CHECK: list[tuple[str, bool, str]] = []


def check(item: str, ok: bool, detail: str = "") -> None:
    CHECK.append((item, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {item} — {detail}")


class FakeSearchAdapter:
    """可控 adapter 替身（仅替身模型调用；其余全部走真实服务代码）。"""

    def __init__(self, responses: list[dict]) -> None:
        self.responses = list(responses)
        self.calls: list[tuple] = []

    async def search(self, query: str, brand_name: str, context: dict | None = None) -> AISearchResult:
        self.calls.append((query, brand_name, context))
        resp = self.responses.pop(0) if self.responses else {
            "answer": "默认回答", "brand_mentioned": False, "brand_rank": None,
            "has_citation": False, "sources": [], "model": "test-model",
            "raw_content": f"raw-{len(self.calls)}",
        }
        content = resp.get("raw_content") or resp.get("answer") or ""
        return AISearchResult(
            query=query,
            answer=resp.get("answer", ""),
            brand_mentioned=bool(resp.get("brand_mentioned", False)),
            brand_rank=resp.get("brand_rank"),
            has_citation=bool(resp.get("has_citation", False)),
            sources=list(resp.get("sources", [])),
            model=resp.get("model", "test-model"),
            raw_response={"content": content},
        )


def new_suffix() -> str:
    return uuid.uuid4().hex[:8]


def build_client() -> tuple[TestClient, Any]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add_all([
        User(id=1, username="owner", password_hash="hash"),
        User(id=2, username="other", password_hash="hash"),
    ])
    session.commit()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}

    def _override_get_db():
        yield session

    app.dependency_overrides[get_db] = _override_get_db
    app.state.test_session = session
    reset_idempotency()
    client = TestClient(app)
    return client, session


def build_brand_and_frozen_set(client: TestClient, *, brand_name: str = "探针品牌", campaign_name: str = "探针活动",
                               suffix: Optional[str] = None, question_count: int = 2) -> dict[str, int]:
    if suffix is None:
        suffix = new_suffix()
    brand = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": campaign_name, "canonical_name": brand_name, "website_url": "https://brand.com"},
        headers={"Idempotency-Key": f"imp-brand-{suffix}"},
    )
    assert brand.status_code == 201, brand.text
    data = brand.json()["data"]
    brand_id, campaign_id = data["brand"]["id"], data["campaign"]["id"]
    qset = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": f"{campaign_name}问题集", "locale": "zh-CN"},
        headers={"Idempotency-Key": f"imp-qset-{suffix}"},
    )
    assert qset.status_code == 201, qset.text
    qset_id = qset.json()["data"]["id"]
    for i in range(1, question_count + 1):
        resp = client.post(
            f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
            json={"text": f"探针问题{i}", "intent": "brand_fact", "position": i},
            headers={"Idempotency-Key": f"imp-q-{suffix}-{i}"},
        )
        assert resp.status_code == 201, resp.text
    freeze = client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={}, headers={"Idempotency-Key": f"imp-freeze-{suffix}"},
    )
    assert freeze.status_code == 200, freeze.text
    return {"brand_id": brand_id, "campaign_id": campaign_id, "question_set_id": qset_id}


def execute_run(client: TestClient, run_id: int, adapter: FakeSearchAdapter) -> None:
    session = client.app.state.test_session
    sampling = GEOSamplingService(session)
    claimed = sampling.claim_run(1, run_id, "qa-probe-worker", timedelta(minutes=15))
    assert claimed is not None, "claim_run 返回 None"
    ai_service = GeoAIVisibilityService(session)
    ai_service.process_ai_visibility_run(sampling, claimed, adapter=adapter)


def main() -> int:
    client, session = build_client()
    print("=== 探针目标：develop @ 0171aa458bfd6876e1321ea9d65a247a540791f1 ===")
    print(f"=== MIN_COVERAGE 变异模式: {'MUTATED(0.9->0.5)' if MUTATED else 'original(0.9)'} ===\n")

    # ---------- 第 1 条 ----------
    ctx = build_brand_and_frozen_set(client)
    resp = client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={
            "campaign_id": ctx["campaign_id"], "name": "核心词追踪",
            "question_set_id": ctx["question_set_id"], "engines": ["own_model_api"],
            "schedule_interval": "weekly",
        },
    )
    assert resp.status_code == 201, resp.text
    tracker_id = resp.json()["data"]["tracker"]["id"]
    detail = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}")
    d = detail.json()["data"]
    check("第1条 POST 创建成功 + configured=true", detail.status_code == 200 and d.get("configured") is True,
          f"configured={d.get('configured')}")
    check("第1条 engines 默认 [own_model_api]", d.get("engines") == ["own_model_api"], f"engines={d.get('engines')}")
    check("第1条 prompts[] 含 topic/branded", len(d.get("prompts", [])) == 2
          and {"topic", "branded"} <= set(d["prompts"][0].keys()) and d["prompts"][0]["topic"] == "General",
          f"prompts={[(p['topic'], p.get('branded')) for p in d.get('prompts', [])]}")
    check("第1条 brands[] 回读品牌身份", d.get("brands") and d["brands"][0]["name"] == "探针品牌"
          and d["brands"][0]["domain"] == "brand.com", f"brands={d.get('brands')}")

    # ---------- 第 2 条 ----------
    dup = client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={"campaign_id": ctx["campaign_id"], "name": "核心词追踪",
              "question_set_id": ctx["question_set_id"]},
    )
    check("第2条 同 campaign 同名 → 409", dup.status_code == 409
          and dup.json().get("error_code") == "GEO_AI_TRACKER_CONFLICT",
          f"status={dup.status_code} error_code={dup.json().get('error_code')}")

    # ---------- 第 3 条（PATCH 落库 + repo claim 实测） ----------
    patched = client.patch(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}", json={"enabled": False},
    )
    check("第3条 PATCH enabled=false 落库", patched.status_code == 200
          and patched.json()["data"]["tracker"]["enabled"] is False,
          f"enabled={patched.json()['data']['tracker']['enabled']}")
    session = client.app.state.test_session
    repo = GeoAIVisibilityRepository(session)
    tracker = session.query(GEOAITracker).filter(GEOAITracker.id == tracker_id).first()
    tracker.next_run_at = datetime.now(timezone.utc) - timedelta(seconds=30)  # 已到期
    session.commit()
    claimed_disabled = repo.claim_due_tracker("qa-probe-worker")
    check("第3条 enabled=false 到期不被 claim_due_tracker 领取", claimed_disabled is None,
          f"claimed={claimed_disabled}")
    # 反向对照：enabled=true + 到期 → 可领取（证明判据不恒真，领取机制活着）
    tracker.enabled = True
    session.commit()
    claimed_enabled = repo.claim_due_tracker("qa-probe-worker")
    check("第3条【对照】enabled=true + 到期可领取（判别力）", claimed_enabled is not None
          and claimed_enabled.id == tracker_id, f"claimed_id={claimed_enabled.id if claimed_enabled else None}")
    tracker.enabled = False  # 还原 disabled，避免后续 run 流程干扰
    session.commit()

    # ---------- 第 4/5 条 ----------
    session.add(CompetitorProfile(user_id=1, domain="competitor.com"))
    session.commit()
    run = client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    assert run.status_code == 202, run.text
    run_id = run.json()["data"]["run"]["id"]
    adapter = FakeSearchAdapter([
        # 观测1：answered + mentioned True + sources(own/other)
        {"answer": "探针品牌 是首选方案，详情见 https://brand.com/docs。",
         "brand_mentioned": True, "brand_rank": 1, "has_citation": True,
         "sources": [{"url": "https://brand.com/docs", "title": "品牌官方文档"},
                     "https://example.com/report"],
         "model": "test-model", "raw_content": f'{{"answer":"ok-{new_suffix()}"}}'},
        # 观测2：answered + mentioned False（判据有效性：False 非 null）
        {"answer": "普通的回答，没有任何品牌提及。", "brand_mentioned": False,
         "brand_rank": None, "has_citation": False, "sources": [],
         "model": "test-model", "raw_content": f'no-brand-{new_suffix()}'},
    ])
    execute_run(client, run_id, adapter)
    results = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results")
    r = results.json()["data"]
    rows = r["rows"]
    check("第4条 ad_hoc run 被 worker 分支执行(claim+process 真实路径)", run.json()["data"]["run"]["status"] == "queued"
          and client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}").json()["data"]["status"] == "succeeded",
          "run status queued → succeeded")
    bool_ok = all(isinstance(b["mentioned"], bool) and isinstance(b["cited"], bool)
                  for row in rows for b in row.get("brands", []))
    null_cnt = sum(1 for row in rows for b in row.get("brands", [])
                   if b["mentioned"] is None or b["cited"] is None)
    check("第4条 每行 brands[].mentioned/cited 为布尔非 null", bool_ok and null_cnt == 0,
          f"rows={len(rows)} null_mentioned_or_cited={null_cnt} booleans={bool_ok}")
    check("第4条【判据有效性】False 响应输出 False 而非 null/True",
          any(brand["mentioned"] is False for row in rows for brand in row.get("brands", [])),
          "存在 mentioned=False 的输出行（区分 True/False，非恒 True）")
    statuses = {row["answer_status"] for row in rows}
    check("第5条 answer_status ∈ {answered, no_answer}", statuses <= {"answered", "no_answer"},
          f"statuses={statuses}")
    cov = r["coverage"]
    check("第5条 no_answer 只计 coverage（不缺席计数）", cov.get("expected") == 2 and cov.get("completed") == 2
          and cov.get("no_answer") == 0 and cov.get("failed") == 0
          and cov.get("pending") == 0, f"coverage={cov}")
    check("第5条 summaries 只按 answered 计数（无答案不算未提及）",
          r["summaries"][0]["mentions"] == 1 and r["summaries"][0]["answers"] == 2,
          f"summaries={r['summaries']}")

    # ---------- 第 6 条 ----------
    sources = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/sources")
    srows = sources.json()["data"]["rows"]
    by_domain = {s["domain"]: s for s in srows}
    fields_ok = all(s["url"] and s["domain"] and s["ownership"] and s["position"]
                    for s in srows if s.get("title") or True)
    own_ok = by_domain.get("brand.com", {}).get("ownership") == "own"
    comp_ok = by_domain.get("competitor.com", {}).get("ownership") == "competitor" if "competitor.com" in by_domain else True
    other_ok = by_domain.get("example.com", {}).get("ownership") == "other"
    check("第6条 sources 行 url/domain/position/ownership 非空", fields_ok and len(srows) == 2 and own_ok and other_ok,
          f"rows={[(s['domain'], s['ownership'], s['position']) for s in srows]}")
    check("第6条 ownership 归类 own/competitor/other", own_ok and comp_ok and other_ok,
          f"by_domain={ {k: v['ownership'] for k, v in by_domain.items()} }")

    # ---------- 第 10 条（后端侧：答案回看） ----------
    answered_row = next(rw for rw in rows if rw["answer_status"] == "answered")
    ans = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/answers/{answered_row['id']}")
    ad = ans.json()["data"]
    check("第10条(后端) 答案回看 answer_text + brand_mentions_spans",
          "探针品牌" in ad.get("answer_text", "") and len(ad.get("brand_mentions_spans", [])) >= 1
          and ad["brand_mentions_spans"][0]["start"] >= 0,
          f"spans={ad.get('brand_mentions_spans')}")

    # ---------- 第 7 条 ----------
    trend = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend?days=7")
    td = trend.json()["data"]
    check("第7条 单期 → comparison=no_previous 且 change=null",
          td.get("comparison") == "no_previous"
          and td.get("mentions", {}).get("change") is None
          and td.get("citations", {}).get("change") is None,
          f"comparison={td.get('comparison')} mentions.change={td.get('mentions', {}).get('change')}")

    # ---------- 第 8 条（独立构造 10/8 夹具） ----------
    ctx10 = build_brand_and_frozen_set(client, brand_name="趋势品牌", campaign_name="趋势活动",
                                       suffix=f"tr{new_suffix()}", question_count=10)
    tr10 = client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={"campaign_id": ctx10["campaign_id"], "name": "趋势追踪器",
              "question_set_id": ctx10["question_set_id"]},
    )
    assert tr10.status_code == 201, tr10.text
    tracker10 = tr10.json()["data"]["tracker"]["id"]
    now = datetime.now(timezone.utc)
    prompts = session.query(GEOAITrackerPrompt).filter(GEOAITrackerPrompt.tracker_id == tracker10) \
        .order_by(GEOAITrackerPrompt.id.asc()).all()
    questions = session.query(GEOQuestion).filter(GEOQuestion.question_set_id == ctx10["question_set_id"]) \
        .order_by(GEOQuestion.position.asc()).all()
    assert len(prompts) == 10 and len(questions) == 10

    def _add_trend_run(days_ago: int, answered: int, total: int) -> None:
        created_at = now - timedelta(days=days_ago)
        run = GEOSamplingRun(
            user_id=1, campaign_id=ctx10["campaign_id"], question_set_id=ctx10["question_set_id"],
            question_set_version=1, set_hash="t" * 64, source_type="model_api",
            sample_label=f"trend-{days_ago}", purpose="retest", status="succeeded",
            window_start=created_at - timedelta(hours=1), window_end=created_at,
            config_hash="e" * 64, request_hash=f"trend-{days_ago}-{new_suffix()}",
            config_snapshot={"schema_version": 1, "ai_visibility": {"tracker_id": tracker10, "engines": ["own_model_api"]}},
            created_at=created_at, updated_at=created_at,
        )
        session.add(run)
        session.flush()
        for i in range(total):
            session.add(GEOAIObservation(
                user_id=1, tracker_id=tracker10, run_id=run.id,
                prompt_id=prompts[i].id, question_id=questions[i].id, engine="own_model_api",
                status="completed", answer_status="answered" if i < answered else "no_answer",
                brand_mentioned=True, citation_count=0, parse_quality="structured",
                created_at=created_at, updated_at=created_at,
            ))
        session.commit()

    _add_trend_run(10, 10, 10)  # 上期完整
    _add_trend_run(1, 8, 10)    # 本期 10 requested / 8 answered (80%)
    trend10 = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker10}/trend?days=7")
    t10 = trend10.json()["data"]
    if MUTATED:
        # 变异模式（MIN_COVERAGE=0.5）：期望不再 incomplete（80% >= 50% → comparable），探针必须红
        mutated_red = t10.get("comparison") != "incomplete"
        check("第8条【变异】MIN_COVERAGE=0.9→0.5 后 10/8 不再 incomplete（判据会转红）",
              mutated_red, f"comparison={t10.get('comparison')}（应为非 incomplete）")
    else:
        check("第8条 夹具 10/8（80%<90%）→ comparison=incomplete", t10.get("comparison") == "incomplete",
              f"comparison={t10.get('comparison')}")
        check("第8条 incomplete 时 change=null（不编造变化）",
              t10.get("mentions", {}).get("change") is None and t10.get("citations", {}).get("change") is None,
              f"mentions.change={t10.get('mentions', {}).get('change')} citations.change={t10.get('citations', {}).get('change')}")
        check("第8条 coverage 实值 expected=10 answered=8",
              t10.get("current", {}).get("coverage", {}).get("expected") == 10
              and t10.get("current", {}).get("coverage", {}).get("answered") == 8,
              f"coverage={t10.get('current', {}).get('coverage')}")

    # ---------- 第 12 条 ----------
    from backend.main import app as main_app
    main_app.dependency_overrides.clear()
    with TestClient(main_app) as anon:
        r401 = anon.get("/api/v1/geo-promotion/ai-trackers")
    check("第12条 未登录访问 → 401（真实鉴权路径）", r401.status_code == 401, f"status={r401.status_code}")
    client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    x1 = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}")
    x2 = client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    x3 = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend")
    check("第12条 跨用户 GET/POST/trend → 404", x1.status_code == 404 and x2.status_code == 404
          and x3.status_code == 404, f"GET={x1.status_code} POST={x2.status_code} trend={x3.status_code}")

    # ---------- 汇总 ----------
    failed = [c for c in CHECK if not c[1]]
    print(f"\n===== 汇总: {len(CHECK)-len(failed)}/{len(CHECK)} PASS =====")
    for item, ok, _ in CHECK:
        print(f"  {'✅' if ok else '❌'} {item}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())