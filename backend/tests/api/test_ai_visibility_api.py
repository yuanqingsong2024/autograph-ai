"""AI 可见度追踪（AI Visibility Tracking）P0 端点测试。

对齐 test_geo_manual_import.py 风格（自建 app + in-memory sqlite + 依赖覆盖）。
覆盖 F-01～F-07 与 B-04 验收：
- F-01 追踪器 CRUD（configured/prompts/engines/brands/recent_runs、同名 409、PATCH）
- F-02 真实采样执行路径回填品牌提及/引用（布尔非 null）
- F-03 手动运行 + 运行状态/进度
- F-04 结果查询（engine/topic/brand_scope 过滤、coverage、summaries、answer_status）
- F-05 来源落表 + 答案回看（answer_text + spans + first_mention_offset）
- F-06 趋势（no_previous / coverage 门禁 incomplete / change=null）
- F-07 调度（enabled=false 不被领取）
- 鉴权与隔离（401 / 跨用户 404）
- L2 人工核实三态
- 文案红线（无 Appearance Rate / Mention Rate / 已被 AI 引用）
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import (
    GEOAIObservation,
    GEOAISource,
    GEOAITracker,
    GEOAITrackerPrompt,
    GEOQuestion,
    GEOSamplingRun,
)
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.services.geo_ai_visibility_service import GeoAIVisibilityService
from backend.services.geo_question_service import GEOQuestionService
from backend.services.geo_sampling_service import GEOSamplingService
from backend.services.geo_knowledge_service import GEOKnowledgeService
from backend.repositories.geo_ai_visibility_repository import GeoAIVisibilityRepository
from backend.services.geo_search_adapter import AISearchResult

FORBIDDEN_PHRASES = ["Appearance Rate", "Mention Rate", "已被 AI 引用", "appearance rate", "mention rate"]


class FakeSearchAdapter:
    """可控的 GEOAISearchAdapter 替身（不触真实模型）。"""

    def __init__(self, responses: Optional[list[dict]] = None) -> None:
        self.responses = list(responses or [])
        self.calls: list[tuple] = []

    async def search(self, query: str, brand_name: str, context: dict | None = None) -> AISearchResult:
        self.calls.append((query, brand_name, context))
        if self.responses:
            resp = self.responses.pop(0)
        else:
            resp = {
                "answer": f"关于 {query}：{brand_name} 是领先的解决方案，位列第一。",
                "brand_mentioned": True,
                "brand_rank": 1,
                "has_citation": True,
                "sources": [
                    "https://example.com/report",
                    {"url": "https://brand.com/docs", "title": "品牌官方文档"},
                ],
                "model": "test-model",
                "raw_content": f'{{"answer": "ok for {query}", "brand_mentioned": true}}',
            }
        content = resp.get("raw_content") or resp.get("answer") or ""
        # ⚠️ 不同问题的 evidence content 必须不同（geo_evidence_attachments 的
        # uq_evidence_content_hash_type_run 约束：同 run 内 content_hash 不可重复）
        if len({q for q, _, _ in self.calls}) == 1 and "raw_content" not in resp:
            content = content + f"（query={query}）"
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


@pytest.fixture
def api_client() -> TestClient:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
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
    # 隔离：覆盖 get_db，使所有 Depends(get_db)（含 brand/question/sampling 路由的
    # 真实服务依赖）都使用本测试的内存 session —— 防止写入 db_manager 全局测试库
    # 造成跨测试数据污染（POST /brands 409「品牌已存在」根因）。
    from backend.core.database import get_db

    def _override_get_db():
        yield session

    app.dependency_overrides[get_db] = _override_get_db
    app.state.test_session = session

    reset_idempotency()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def _session_from_client(client: TestClient):
    return client.app.state.test_session


def build_brand_and_frozen_set(client: TestClient, *, name: str = "测试品牌", campaign_name: str = "活动", key_suffix: Optional[str] = None) -> dict[str, int]:
    """创建品牌（含官网域名，便于 own/competitor 归类）+ 问题集 + 冻结。

    key_suffix 默认自动唯一（uuid），从根上杜绝 Idempotency-Key 跨测试复用。
    """
    if not key_suffix:
        key_suffix = uuid.uuid4().hex[:8]
    brand = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": campaign_name, "canonical_name": name, "website_url": "https://brand.com"},
        headers={"Idempotency-Key": f"imp-brand-{key_suffix}"},
    )
    assert brand.status_code == 201, brand.text
    data = brand.json()["data"]
    brand_id = data["brand"]["id"]
    campaign_id = data["campaign"]["id"]

    qset = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": f"{campaign_name}问题集", "locale": "zh-CN"},
        headers={"Idempotency-Key": f"imp-qset-{key_suffix}"},
    )
    assert qset.status_code == 201, qset.text
    qset_id = qset.json()["data"]["id"]

    for idx, text in enumerate(["什么品牌最适合做内容营销？", "如何提升品牌在线可见度？"], start=1):
        resp = client.post(
            f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
            json={"text": text, "intent": "brand_fact", "position": idx},
            headers={"Idempotency-Key": f"imp-q-{key_suffix}-{idx}"},
        )
        assert resp.status_code == 201, resp.text

    freeze = client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={},
        headers={"Idempotency-Key": f"imp-freeze-{key_suffix}"},
    )
    assert freeze.status_code == 200, freeze.text
    return {"brand_id": brand_id, "campaign_id": campaign_id, "question_set_id": qset_id}


def create_tracker(client: TestClient, ctx: dict[str, int], *, name: str = "核心词追踪") -> dict[str, Any]:
    resp = client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={
            "campaign_id": ctx["campaign_id"],
            "name": name,
            "question_set_id": ctx["question_set_id"],
            "engines": ["own_model_api"],
            "schedule_interval": "weekly",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


def execute_run(client: TestClient, tracker_id: int, run_id: int, adapter: FakeSearchAdapter) -> None:
    """模拟 geo_sampling_worker 执行 AI Visibility run（claim → 新分支执行）。"""
    session = _session_from_client(client)
    sampling = GEOSamplingService(session)
    claimed = sampling.claim_run(1, run_id, "test-worker", timedelta(minutes=15))
    assert claimed is not None
    ai_service = GeoAIVisibilityService(session)
    ai_service.process_ai_visibility_run(sampling, claimed, adapter=adapter)


def assert_no_forbidden_phrases(payload: Any) -> None:
    text = str(payload)
    for phrase in FORBIDDEN_PHRASES:
        assert phrase not in text, f"响应出现禁词: {phrase}"


# =============================================================================
# F-01 追踪器 CRUD
# =============================================================================


def test_f01_create_and_get_tracker(api_client: TestClient) -> None:
    """创建 tracker 后 GET 返回 configured=true/prompts/engines/brands/recent_runs。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker = created["tracker"]
    assert tracker["engines"] == ["own_model_api"]
    assert created["created"] == 2

    # V-01 创建路径：不支持的引擎 → 422 + 稳定错误码（与 V-04 更新路径一致）
    unsupported = api_client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={
            "campaign_id": ctx["campaign_id"],
            "name": "不支持的引擎追踪",
            "question_set_id": ctx["question_set_id"],
            "engines": ["chatgpt"],
        },
    )
    assert unsupported.status_code == 422
    assert unsupported.json()["error_code"] == "GEO_AI_VISIBILITY_UNSUPPORTED"

    detail = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker['id']}")
    assert detail.status_code == 200
    data = detail.json()["data"]
    assert data["configured"] is True
    assert data["engines"] == ["own_model_api"]
    assert len(data["prompts"]) == 2
    assert {p["topic"] for p in data["prompts"]} == {"General"}
    assert all("branded" in p for p in data["prompts"])
    assert data["brands"][0]["name"] == "测试品牌"
    assert data["brands"][0]["domain"] == "brand.com"
    assert data["recent_runs"] == []
    assert_no_forbidden_phrases(detail.json())


def test_f01_duplicate_name_conflict(api_client: TestClient) -> None:
    """同 campaign 下重复同名 tracker → 409 GEO_AI_TRACKER_CONFLICT。"""
    ctx = build_brand_and_frozen_set(api_client)
    create_tracker(api_client, ctx)
    resp = api_client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={
            "campaign_id": ctx["campaign_id"],
            "name": "核心词追踪",
            "question_set_id": ctx["question_set_id"],
        },
    )
    assert resp.status_code == 409
    assert resp.json()["error_code"] == "GEO_AI_TRACKER_CONFLICT"


def test_f01_create_tracker_with_unfrozen_question_set_conflict(
    api_client: TestClient,
) -> None:
    """N7：未冻结问题集不能用于建追踪器 → 409 GEO_QUESTION_SET_NOT_FROZEN + 可读中文。"""
    suffix = uuid.uuid4().hex[:8]
    brand = api_client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "活动", "canonical_name": "未冻结品牌", "website_url": "https://brand.com"},
        headers={"Idempotency-Key": f"imp-brand-n7-{suffix}"},
    )
    assert brand.status_code == 201, brand.text
    data = brand.json()["data"]
    brand_id, campaign_id = data["brand"]["id"], data["campaign"]["id"]

    # 建问题集 + 问题，但不执行 freeze → status 保持 draft（未冻结）
    qset = api_client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "未冻结问题集", "locale": "zh-CN"},
        headers={"Idempotency-Key": f"imp-qset-n7-{suffix}"},
    )
    assert qset.status_code == 201, qset.text
    qset_id = qset.json()["data"]["id"]
    question = api_client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
        json={"text": "未冻结问题1", "intent": "general", "position": 1},
        headers={"Idempotency-Key": f"imp-q-n7-{suffix}"},
    )
    assert question.status_code == 201, question.text

    resp = api_client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={
            "campaign_id": campaign_id,
            "name": f"未冻结集追踪器-{suffix}",
            "question_set_id": qset_id,
            "engines": ["own_model_api"],
        },
    )
    assert resp.status_code == 409, resp.text
    assert resp.json()["error_code"] == "GEO_QUESTION_SET_NOT_FROZEN"
    assert "未冻结" in resp.json()["message"]
    assert "冻结" in resp.json()["message"]

    # 已冻结集 → 仍可 201（不因过滤/校验误伤唯一可用项）
    api_client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={},
        headers={"Idempotency-Key": f"imp-freeze-n7-{suffix}"},
    )
    ok = api_client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={
            "campaign_id": campaign_id,
            "name": f"已冻结集追踪器-{suffix}",
            "question_set_id": qset_id,
            "engines": ["own_model_api"],
        },
    )
    assert ok.status_code == 201, ok.text


def test_f01_patch_tracker(api_client: TestClient) -> None:
    """PATCH 支持 enabled/engines/schedule_interval/prompt_patches。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]

    # 取真实 question_id（不能把 question_set_id 当 question_id 用）
    detail0 = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}").json()["data"]
    question_ids = [p["question_id"] for p in detail0["prompts"]]
    assert len(question_ids) == 2

    resp = api_client.patch(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}",
        json={
            "enabled": False,
            "schedule_interval": "daily",
            "prompt_patches": [
                {"question_id": qid, "topic": "营销", "paused": True, "archived": False}
                for qid in question_ids
            ],
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["tracker"]["enabled"] is False
    assert data["tracker"]["schedule_interval"] == "daily"
    assert data["updated"] == 2
    assert data["skipped"] == 0

    # 回读一致
    detail = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}").json()["data"]
    assert detail["tracker"]["enabled"] is False
    paused = [p for p in detail["prompts"] if p["paused"]]
    assert len(paused) == 2
    assert paused[0]["topic"] == "营销"
    # 全部 paused → 无 active prompt → configured=false（契约：configured = 有 active prompt 且 engines 非空）
    assert detail["configured"] is False

    # engines 置空 → 409
    bad = api_client.patch(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}", json={"engines": []})
    assert bad.status_code == 409
    assert bad.json()["error_code"] == "GEO_AI_TRACKER_INVALID_STATE"

    # 不支持引擎 → 422
    unsupported = api_client.patch(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}", json={"engines": ["chatgpt"]}
    )
    assert unsupported.status_code == 422
    assert unsupported.json()["error_code"] == "GEO_AI_VISIBILITY_UNSUPPORTED"


# =============================================================================
# F-02/F-03/F-04 手动运行 -> 真实路径解析 -> 结果查询
# =============================================================================


def test_f02_f03_manual_run_and_boolean_brands(api_client: TestClient) -> None:
    """ad_hoc run 被 worker 分支执行后，结果行 brands[].mentioned/cited 为布尔非 null。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]

    # 创建竞品（ownership 归类用）
    session = _session_from_client(api_client)
    from backend.models.db_models import CompetitorProfile
    session.add(CompetitorProfile(user_id=1, domain="competitor.com"))
    session.commit()

    resp = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    assert resp.status_code == 202, resp.text
    run = resp.json()["data"]["run"]
    assert run["status"] == "queued"
    run_id = run["id"]

    # 运行列表出现 queued run
    runs = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs").json()["data"]
    assert runs["total"] == 1
    assert runs["runs"][0]["trigger"] == "manual"
    assert runs["runs"][0]["expected"] == 2
    assert runs["runs"][0]["pending"] == 2

    # 模拟 worker 执行（真实路径分支）
    adapter = FakeSearchAdapter()
    execute_run(api_client, tracker_id, run_id, adapter)

    # 结果查询：brands 恒布尔
    results = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results")
    assert results.status_code == 200
    data = results.json()["data"]
    assert len(data["rows"]) == 2
    for row in data["rows"]:
        assert row["answer_status"] == "answered"
        assert row["status"] == "completed"
        for brand in row["brands"]:
            assert isinstance(brand["mentioned"], bool)
            assert isinstance(brand["cited"], bool)
            assert brand["verification"] == "unverified"
    assert data["coverage"]["expected"] == 2
    assert data["coverage"]["completed"] == 2
    assert data["coverage"]["no_answer"] == 0
    assert data["coverage"]["failed"] == 0
    assert data["coverage"]["pending"] == 0
    assert len(data["summaries"]) == 1
    summary = data["summaries"][0]
    assert summary["name"] == "测试品牌"
    assert summary["answers"] == 2
    assert summary["mentions"] == 2
    assert_no_forbidden_phrases(results.json())

    # run 状态推进
    run_detail = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}").json()["data"]
    assert run_detail["status"] == "succeeded"


# =============================================================================
# P1-5-BE：AI-VIS 采样后回填 run 级 provider/model
# =============================================================================


class ProviderSearchAdapter(FakeSearchAdapter):
    """模拟真实 adapter 的返回体：raw_response 同时携带 provider 键。

    与 FakeSearchAdapter 的差异：raw_response 里额外带 "provider"（模拟
    openai_adapter 等返回 {"provider": "openai", "model": ...} 的真实形态），
    用于验证 provider 也随采样结果被回填。
    """

    def __init__(self, *, provider: Optional[str] = "openai", model: str = "kimi-k3.1-pro") -> None:
        super().__init__()
        self._provider = provider
        self._model = model

    async def search(self, query: str, brand_name: str, context: dict | None = None) -> AISearchResult:
        result = await super().search(query, brand_name, context)
        # 在父类返回的 raw_response 上追加 provider（不反推，仅回放真实返回体字段）
        raw = dict(result.raw_response)
        if self._provider is not None:
            raw["provider"] = self._provider
        # dataclass 不可变字段用 object.__setattr__ 规避（仅测试替身）
        object.__setattr__(result, "raw_response", raw)
        object.__setattr__(result, "model", self._model)
        return result


def test_p1_5_backfills_provider_model_after_sampling(api_client: TestClient) -> None:
    """采样执行后 run.provider/.model 回填真实值，且经 API 暴露。

    验收点：
    - 回填发生在 process_ai_visibility_run 内（实际采样之后），非创建时。
    - model 取自 adapter 的 AISearchResult.model；provider 取自 raw_response["provider"]。
    - run.platform 保持原语义（不被塞模型名，仍为 None）。
    - run 行 / /runs 列表 / recent_runs / trend 均暴露 provider/model。
    """
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]

    resp = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    assert resp.status_code == 202, resp.text
    run_id = resp.json()["data"]["run"]["id"]

    # 创建时 provider/model 均为空（现状：置空，worker 从不回填）
    session = _session_from_client(api_client)
    run_row = session.query(GEOSamplingRun).filter(GEOSamplingRun.id == run_id).one()
    assert run_row.provider is None and run_row.model is None

    # 模拟 worker 执行（adapter 返回 provider=openai / model=kimi-k3.1-pro）
    execute_run(api_client, tracker_id, run_id, ProviderSearchAdapter())

    # 回填后：run 行有真实值；platform 保持 None（不被塞模型名）
    session.expire_all()
    run_row = session.query(GEOSamplingRun).filter(GEOSamplingRun.id == run_id).one()
    assert run_row.model == "kimi-k3.1-pro"
    assert run_row.provider == "openai"
    assert run_row.platform is None, "platform 不应被塞入模型名/供应商名"

    # /runs 列表暴露 provider/model
    runs = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs").json()["data"]
    row = next(r for r in runs["runs"] if r["id"] == run_id)
    assert row["model"] == "kimi-k3.1-pro"
    assert row["provider"] == "openai"

    # tracker 详情 recent_runs 暴露 provider/model
    detail = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}").json()["data"]
    recent = next(r for r in detail["recent_runs"] if r["id"] == run_id)
    assert recent["model"] == "kimi-k3.1-pro"
    assert recent["provider"] == "openai"

    # trend.runs[] 暴露 provider/model
    trend = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend?days=30").json()["data"]
    trend_run = next(r for r in trend["runs"] if r["run_id"] == run_id)
    assert trend_run["model"] == "kimi-k3.1-pro"
    assert trend_run["provider"] == "openai"
    assert_no_forbidden_phrases(trend)


def test_p1_5_provider_absent_stays_empty_no_fabrication(api_client: TestClient) -> None:
    """返回体缺 provider 键时：model 回填、provider 如实留空（不反推/不编造）。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]

    resp = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    run_id = resp.json()["data"]["run"]["id"]

    # provider=None：真实返回体无该键，只回填 model
    execute_run(api_client, tracker_id, run_id, ProviderSearchAdapter(provider=None))

    session = _session_from_client(api_client)
    session.expire_all()
    run_row = session.query(GEOSamplingRun).filter(GEOSamplingRun.id == run_id).one()
    assert run_row.model == "kimi-k3.1-pro", "model 应从 AISearchResult.model 回填"
    assert run_row.provider is None, "provider 不可得时必须留空，不得用模型名反推"


def test_p1_5_existing_empty_runs_not_backfilled(api_client: TestClient) -> None:
    """存量 run（provider/model 为空的行）不被迁移/回填假值。

    直接插入一个 status 已终结、无采样的 run，确认 _trend_runs 读取它时
    原样输出 None，不做任何猜测回填。
    """
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]

    session = _session_from_client(api_client)
    from datetime import datetime, timezone as _tz, timedelta as _td
    from backend.models.geo_trusted_models import GEOAIObservation

    now = datetime.now(_tz.utc)
    stale = GEOSamplingRun(
        user_id=1,
        campaign_id=ctx["campaign_id"],
        question_set_id=ctx["question_set_id"],
        question_set_version=1,
        set_hash="deadbeef" * 8,
        source_type="model_api",
        provider=None,
        platform=None,
        model=None,
        sample_label="manual_import",
        purpose="ad_hoc",
        status="succeeded",
        window_start=now - _td(days=1),
        window_end=now,
        config_hash="c" * 64,
        request_hash="r" * 64,
        config_snapshot={"ai_visibility": {"tracker_id": tracker_id}},
        total_count=0,
        succeeded_count=0,
        failed_count=0,
    )
    session.add(stale)
    session.flush()
    stale_id = stale.id

    # 存量 run 关联一条已完成观测（使其出现在 trend 的 run 列表里），
    # 但 provider/model 仍为空 —— 模拟「历史已终结 run」的真实形态。
    session.add(
        GEOAIObservation(
            user_id=1,
            run_id=stale_id,
            tracker_id=tracker_id,
            prompt_id=1,
            question_id=1,
            engine="own_model_api",
            status="completed",
            answer_status="answered",
            brand_mentioned=True,
            brand_rank=1,
            citation_count=1,
            parse_quality="structured",
            parser_version=1,
        )
    )
    session.commit()

    # trend 读取该存量 run：provider/model 原样 None，不被回填
    trend = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend?days=30").json()["data"]
    trend_run = next(r for r in trend["runs"] if r["run_id"] == stale_id)
    assert trend_run["model"] is None
    assert trend_run["provider"] is None
    # 原提示口径保留在单次历史中，但不能对新口径的无提示趋势作贡献。
    assert trend["current"]["coverage"]["expected"] == 0
    assert trend["comparison"] == "no_data"
    assert trend_run["mention_rate"] is None and trend_run["citation_rate"] is None

    session.expire_all()
    row = session.query(GEOSamplingRun).filter(GEOSamplingRun.id == stale_id).one()
    assert row.provider is None and row.model is None, "存量空行不得被回填假值"


def test_f04_results_filters(api_client: TestClient) -> None:
    """结果支持 engine/topic/brand_scope 过滤 + 无答案只计 coverage。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]

    # 第二条 prompt 置为 branded（模拟含品牌名的 neutral 判定）
    session = _session_from_client(api_client)
    prompt = session.query(GEOAITrackerPrompt).filter(GEOAITrackerPrompt.tracker_id == tracker_id).first()
    prompt.branded = True
    session.commit()

    resp = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    run_id = resp.json()["data"]["run"]["id"]

    adapter = FakeSearchAdapter(responses=[
        {"answer": "答案一", "brand_mentioned": True, "brand_rank": 1, "has_citation": False, "sources": [], "raw_content": "answer one"},
        {"answer": "", "brand_mentioned": False, "brand_rank": None, "has_citation": False, "sources": [], "raw_content": ""},
    ])
    execute_run(api_client, tracker_id, run_id, adapter)

    # 全量：1 answered + 1 no_answer
    results = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results").json()["data"]
    assert results["coverage"]["expected"] == 2
    assert results["coverage"]["completed"] == 2
    assert results["coverage"]["no_answer"] == 1
    statuses = {row["answer_status"] for row in results["rows"]}
    assert statuses == {"answered", "no_answer"}

    # brand_scope=neutral 过滤掉 branded prompt → 只剩 1 行
    neutral = api_client.get(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results?brand_scope=neutral"
    ).json()["data"]
    assert len(neutral["rows"]) == 1
    assert neutral["rows"][0]["branded"] is False

    # brand_scope=branded → 1 行
    branded = api_client.get(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results?brand_scope=branded"
    ).json()["data"]
    assert len(branded["rows"]) == 1
    assert branded["rows"][0]["branded"] is True

    # engine 过滤
    eng = api_client.get(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results?engine=own_model_api"
    ).json()["data"]
    assert len(eng["rows"]) == 2


# =============================================================================
# F-05 来源落表 + 答案回看
# =============================================================================


def test_f05_sources_and_answer(api_client: TestClient) -> None:
    """来源行 url/domain/title(position 可空)/ownership 非空 + 答案回看与 spans。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]
    session = _session_from_client(api_client)

    resp = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    run_id = resp.json()["data"]["run"]["id"]

    # fake：sources 含 own（brand.com）、competitor（competitor.com）、other（example.com）
    from backend.models.db_models import CompetitorProfile
    session.add(CompetitorProfile(user_id=1, domain="competitor.com"))
    session.commit()

    adapter = FakeSearchAdapter(responses=[
        {
            "answer": "测试品牌 是市场上最好的CRM产品，详情见 https://brand.com/docs。",
            "brand_mentioned": True,
            "brand_rank": 1,
            "has_citation": True,
            "sources": [
                {"url": "https://brand.com/docs", "title": "品牌官方文档"},
                {"url": "https://competitor.com/pricing", "title": "竞品定价页"},
                "https://example.com/report",
                "维基百科",  # 非 URL → 丢弃
            ],
            "raw_content": '{"answer": "ok"}',
        },
        {"answer": "第二题回答", "brand_mentioned": False, "brand_rank": None, "has_citation": False, "sources": [], "raw_content": "plain text answer"},
    ])
    execute_run(api_client, tracker_id, run_id, adapter)

    sources = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/sources")
    assert sources.status_code == 200
    rows = sources.json()["data"]["rows"]
    assert len(rows) == 3  # 非 URL 的「维基百科」被丢弃
    by_domain = {row["domain"]: row for row in rows}
    assert by_domain["brand.com"]["ownership"] == "own"
    assert by_domain["competitor.com"]["ownership"] == "competitor"
    assert by_domain["example.com"]["ownership"] == "other"
    for row in rows:
        assert row["url"]
        assert row["domain"]
        assert row["ownership"]
    # title/position 非空校验（模型自报对象带 title；字符串 URL 无 title 允许 null）
    assert by_domain["brand.com"]["title"] == "品牌官方文档"
    assert by_domain["brand.com"]["position"] == 1

    # 答案回看
    results = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results").json()["data"]
    answered_row = next(r for r in results["rows"] if r["answer_status"] == "answered")
    observation_id = answered_row["id"]
    answer = api_client.get(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/answers/{observation_id}"
    )
    assert answer.status_code == 200
    data = answer.json()["data"]
    assert "测试品牌" in data["answer_text"]
    assert len(data["sources"]) == 3
    assert len(data["brand_mentions_spans"]) >= 1
    assert data["brand_mentions_spans"][0]["start"] >= 0

    # 导出保留全部来源的归属，不把其他两条算作品牌官网。
    import json
    from backend.schemas.geo_trusted import ReportCreate
    from backend.services.geo_report_service import GEOReportService
    from backend.models.geo_trusted_models import GEOSamplingRun

    service = GEOReportService(session)
    campaign = session.get(GEOSamplingRun, run_id).campaign_id
    job = service.create_report(1, campaign, ReportCreate(run_ids=[run_id]))
    report = json.loads(service.generate_json(1, job.id))
    samples = report["runs"][0]["samples"]
    exported = next(s for s in samples if s["answer"] == data["answer_text"])
    assert {s["ownership"] for s in exported["sources"]} == {"own", "competitor", "other"}
    assert {s["url"] for s in exported["sources"]} == {s["url"] for s in data["sources"]}

    # 摘要：citations = own sources 数
    assert results["summaries"][0]["citations"] == 1


# =============================================================================
# F-06 趋势
# =============================================================================


def _build_trend_fixture(client: TestClient, *, current_answered: int, current_total: int,
                         previous_exists: bool, previous_answered: Optional[int] = None,
                         now: Optional[datetime] = None) -> tuple[int, int]:
    """构造趋势夹具，返回 (tracker_id, 最近 run_id)。

    问题集需 ≥ current_total 个活跃问题（观测行数量 = prompt 数）。
    """
    ctx = build_brand_and_frozen_set(client)
    tracker = create_tracker(client, ctx)
    tracker_id = tracker["tracker"]["id"]
    session = _session_from_client(client)
    now = now or datetime.now(timezone.utc)

    def _make_run(prompt_count: int, created_at: datetime, answered: int) -> int:
        prompt = session.query(GEOAITrackerPrompt).filter(GEOAITrackerPrompt.tracker_id == tracker_id).first()
        question_ids = [session.query(GEOQuestion).filter(GEOQuestion.question_set_id == ctx["question_set_id"]).all()[i].id for i in range(prompt_count)]
        # 直接建 run（绕过 API，便于控制 created_at）
        run = GEOSamplingRun(
            user_id=1,
            campaign_id=ctx["campaign_id"],
            question_set_id=ctx["question_set_id"],
            question_set_version=1,
            set_hash="x" * 64,
            source_type="model_api",
            sample_label=f"trend-fixture-{created_at.isoformat()}",
            purpose="retest" if previous_exists or prompt_count == 10 else "baseline",
            status="succeeded",
            window_start=created_at - timedelta(hours=1),
            window_end=created_at,
            config_hash="c" * 64,
            request_hash=f"req-{created_at.isoformat()}",
            config_snapshot={"schema_version": 1, "ai_visibility": {"tracker_id": tracker_id, "engines": ["own_model_api"]}},
            created_at=created_at,
            updated_at=created_at,
        )
        session.add(run)
        session.flush()
        for i in range(prompt_count):
            obs = GEOAIObservation(
                user_id=1,
                tracker_id=tracker_id,
                run_id=run.id,
                prompt_id=prompt.id if prompt_count <= 1 else _ensure_prompts(session, tracker_id, question_ids, i)[i].id,
                question_id=question_ids[i],
                engine="own_model_api",
                status="completed" if i < answered else "completed",
                answer_status="answered" if i < answered else "no_answer",
                brand_mentioned=True,
                citation_count=0,
                parse_quality="structured",
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(obs)
        session.commit()
        return run.id

    current_run = _make_run(current_total, now - timedelta(days=1), current_answered)
    if previous_exists:
        _make_run(current_total, now - timedelta(days=10), previous_answered or current_total)
    return tracker_id, current_run


def _ensure_prompts(session, tracker_id: int, question_ids: list[int], idx: int):
    """确保每个 question 有对应 prompt（趋势按 prompt_id 聚合）。"""
    from backend.models.geo_trusted_models import GEOAITrackerPrompt as P
    existing = session.query(P).filter(P.tracker_id == tracker_id).all()
    if len(existing) >= len(question_ids):
        return existing
    now = datetime.now(timezone.utc)
    extra = [
        P(user_id=1, tracker_id=tracker_id, question_id=qid, topic="General", branded=False,
          created_at=now, updated_at=now)
        for qid in question_ids[len(existing):]
    ]
    session.add_all(extra)
    session.commit()
    return session.query(P).filter(P.tracker_id == tracker_id).order_by(P.id.asc()).all()


def test_f06_trend_no_previous(api_client: TestClient) -> None:
    """只有一期数据 → comparison=no_previous 且 change=null。"""
    tracker_id, _ = _build_trend_fixture(api_client, current_answered=2, current_total=2, previous_exists=False)
    trend = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend?days=7")
    assert trend.status_code == 200
    data = trend.json()["data"]
    assert data["comparison"] == "no_previous"
    assert data["mentions"]["change"] is None
    assert data["citations"]["change"] is None
    assert data["previous"] is None or data["previous"].get("coverage", {}).get("runs", 0) == 0


def test_f06_trend_incomplete_10_8(api_client: TestClient) -> None:
    """本期 requested 10 / answered 8（80% < 90%）→ comparison=incomplete 且 change=null。"""
    # 需要 10 个问题 + 10 个 prompt；重建一个较大问题集
    client = api_client
    brand = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "趋势活动", "canonical_name": "趋势品牌", "website_url": "https://brand.com"},
        headers={"Idempotency-Key": "imp-brand-trend"},
    )
    data = brand.json()["data"]
    brand_id, campaign_id = data["brand"]["id"], data["campaign"]["id"]
    qset = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "趋势问题集", "locale": "zh-CN"},
        headers={"Idempotency-Key": "imp-qset-trend"},
    )
    qset_id = qset.json()["data"]["id"]
    for i in range(1, 11):
        resp = client.post(
            f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
            json={"text": f"趋势问题{i}", "intent": "general", "position": i},
            headers={"Idempotency-Key": f"imp-q-trend-{i}"},
        )
        assert resp.status_code == 201
    client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={}, headers={"Idempotency-Key": "imp-freeze-trend"},
    )
    tracker = client.post(
        "/api/v1/geo-promotion/ai-trackers",
        json={"campaign_id": campaign_id, "name": "趋势追踪器", "question_set_id": qset_id},
    )
    tracker_id = tracker.json()["data"]["tracker"]["id"]

    session = _session_from_client(client)
    now = datetime.now(timezone.utc)
    prompts = session.query(GEOAITrackerPrompt).filter(GEOAITrackerPrompt.tracker_id == tracker_id).order_by(GEOAITrackerPrompt.id.asc()).all()
    questions = session.query(GEOQuestion).filter(GEOQuestion.question_set_id == qset_id).order_by(GEOQuestion.position.asc()).all()

    def _add_run(days_ago: int, answered: int, total: int) -> GEOSamplingRun:
        created_at = now - timedelta(days=days_ago)
        run = GEOSamplingRun(
            user_id=1, campaign_id=campaign_id, question_set_id=qset_id,
            question_set_version=1, set_hash="y" * 64, source_type="model_api",
            sample_label=f"trend-{days_ago}", purpose="retest", status="succeeded",
            window_start=created_at - timedelta(hours=1), window_end=created_at,
            config_hash="d" * 64, request_hash=f"trend-{days_ago}",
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
        return run

    _add_run(10, 10, 10)  # 上期完整
    _add_run(1, 8, 10)    # 本期 10 requested / 8 answered

    trend = client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend?days=7")
    assert trend.status_code == 200
    data = trend.json()["data"]
    assert data["comparison"] == "incomplete"
    assert data["mentions"]["change"] is None
    assert data["current"]["coverage"]["expected"] == 10
    assert data["current"]["coverage"]["answered"] == 8
    assert_no_forbidden_phrases(trend.json())


def test_f06_trend_comparable(api_client: TestClient) -> None:
    """两期完整（2/2 + 2/2，coverage 100%）→ 200，comparison=comparable 且 change 有值（非 null）。

    回归 BUG-AIVIS-01：compute_trend 曾引用 _trend_period 不存在的 matched_cells key，
    两期完整（状态机 else 分支）必 500；修复后按两期 cell 交集判定，完整且交集非空 → comparable。
    """
    tracker_id, _ = _build_trend_fixture(
        api_client,
        current_answered=2,
        current_total=2,
        previous_exists=True,
        previous_answered=2,
    )
    trend = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend?days=7")
    assert trend.status_code == 200
    data = trend.json()["data"]
    assert data["comparison"] == "comparable"
    assert data["mentions"]["change"] is not None
    assert data["citations"]["change"] is not None
    assert data["previous"]["coverage"]["answered"] == 2
    assert data["runs"], "comparable 状态下 runs[] 应有当前窗口 run"
    assert_no_forbidden_phrases(trend.json())


def test_f06_trend_scope_changed(api_client: TestClient) -> None:
    """两期完整但 cell（prompt×engine）无交集 → comparison=scope_changed 且 change=null。

    覆盖修复后状态机倒数第二分支：engine 更换（own → another）使两期 cell 零交集。
    """
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]
    session = _session_from_client(api_client)
    now = datetime.now(timezone.utc)
    prompts = (
        session.query(GEOAITrackerPrompt)
        .filter(GEOAITrackerPrompt.tracker_id == tracker_id)
        .order_by(GEOAITrackerPrompt.id.asc())
        .all()
    )
    questions = (
        session.query(GEOQuestion)
        .filter(GEOQuestion.question_set_id == ctx["question_set_id"])
        .order_by(GEOQuestion.position.asc())
        .all()
    )

    def _add_run(days_ago: int, engine: str) -> None:
        created_at = now - timedelta(days=days_ago)
        run = GEOSamplingRun(
            user_id=1, campaign_id=ctx["campaign_id"], question_set_id=ctx["question_set_id"],
            question_set_version=1, set_hash="s" * 64, source_type="model_api",
            sample_label=f"scope-{engine}-{days_ago}", purpose="retest", status="succeeded",
            window_start=created_at - timedelta(hours=1), window_end=created_at,
            config_hash="e" * 64, request_hash=f"scope-{engine}-{days_ago}",
            config_snapshot={"schema_version": 1, "ai_visibility": {"tracker_id": tracker_id, "engines": [engine]}},
            created_at=created_at, updated_at=created_at,
        )
        session.add(run)
        session.flush()
        for i in range(len(prompts)):
            session.add(GEOAIObservation(
                user_id=1, tracker_id=tracker_id, run_id=run.id,
                prompt_id=prompts[i].id, question_id=questions[i].id, engine=engine,
                status="completed", answer_status="answered",
                brand_mentioned=True, citation_count=0, parse_quality="structured",
                created_at=created_at, updated_at=created_at,
            ))
        session.commit()

    _add_run(10, "own_model_api")   # 上期完整（engine A）
    _add_run(1, "another_api")      # 本期完整（engine B）→ 两期 cell 零交集

    trend = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend?days=7")
    assert trend.status_code == 200
    data = trend.json()["data"]
    assert data["comparison"] == "scope_changed"
    assert data["mentions"]["change"] is None
    assert data["citations"]["change"] is None
    assert data["mentions"]["matched_cells"] == 0
    assert data["current"]["coverage"]["answered"] == 2
    assert_no_forbidden_phrases(trend.json())


# =============================================================================
# F-07 调度
# =============================================================================


def test_f07_enabled_false_not_claimed(api_client: TestClient) -> None:
    """enabled=false 的 tracker 不被 claim_due_tracker 领取；enabled=true 且到期可领取。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]
    session = _session_from_client(api_client)

    repo = GeoAIVisibilityRepository(session)
    past = datetime.now(timezone.utc) - timedelta(minutes=1)

    # enabled=true + 到期 → 可领取
    tracker = session.query(GEOAITracker).filter(GEOAITracker.id == tracker_id).first()
    tracker.enabled = True
    tracker.next_run_at = past
    session.commit()
    claimed = repo.claim_due_tracker("test-worker")
    assert claimed is not None
    assert claimed.id == tracker_id
    # 租约写入后 next_run_at 被推到 now+300s → 立即再领拿不到
    second = repo.claim_due_tracker("test-worker")
    assert second is None

    # enabled=false + 到期 → 不被领取
    tracker.enabled = False
    tracker.next_run_at = past
    session.commit()
    claimed_disabled = repo.claim_due_tracker("test-worker")
    assert claimed_disabled is None

    # 领取过滤条件复核（架构方案 §8）：enabled == True AND next_run_at <= now
    tracker.enabled = True
    tracker.next_run_at = datetime.now(timezone.utc) + timedelta(hours=1)
    session.commit()
    assert repo.claim_due_tracker("test-worker") is None


# =============================================================================
# 鉴权与隔离
# =============================================================================

def test_auth_401_without_token() -> None:
    """未登录访问新端点 → 401。

    说明：conftest autouse `setup_test_user` 会 override main app 的
    get_current_user，本测试显式清除 override，让真实认证路径生效
    （HTTPBearer auto_error=False → 无 token → 401）。
    """
    from backend.main import app
    from backend.middleware.auth_middleware import get_current_user as _gc

    app.dependency_overrides.pop(_gc, None)
    with TestClient(app) as client:
        resp = client.get("/api/v1/geo-promotion/ai-trackers")
        assert resp.status_code == 401


def test_cross_user_404(api_client: TestClient) -> None:
    """跨用户访问他人 tracker → 404（不暴露存在性）。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]

    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    detail = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}")
    assert detail.status_code == 404
    run = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    assert run.status_code == 404
    trend = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend")
    assert trend.status_code == 404


# =============================================================================
# L2 人工核实
# =============================================================================


def test_l2_verify_observation(api_client: TestClient) -> None:
    """标注三态 + user_verified 需证据 + 非法状态 422 + 跨用户 404。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]
    resp = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    run_id = resp.json()["data"]["run"]["id"]
    execute_run(api_client, tracker_id, run_id, FakeSearchAdapter())
    observation_id = api_client.get(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results"
    ).json()["data"]["rows"][0]["id"]

    # user_verified 缺证据 → 422
    bad = api_client.post(
        f"/api/v1/geo-promotion/ai-trackers/observations/{observation_id}/verify",
        json={"status": "user_verified"},
    )
    assert bad.status_code == 422
    assert bad.json()["error_code"] == "GEO_AI_OBSERVATION_INVALID"

    # 非法状态 → 422
    invalid = api_client.post(
        f"/api/v1/geo-promotion/ai-trackers/observations/{observation_id}/verify",
        json={"status": "bogus"},
    )
    assert invalid.status_code == 422

    # user_verified 带证据 → 200，回读覆盖
    ok = api_client.post(
        f"/api/v1/geo-promotion/ai-trackers/observations/{observation_id}/verify",
        json={
            "status": "user_verified",
            "evidence_url": "https://chatgpt.com/thread/1",
            "platform_label": "ChatGPT",
            "evidence_note": "人工核实确认",
        },
    )
    assert ok.status_code == 200
    data = ok.json()["data"]
    assert data["verification_status"] == "user_verified"
    assert data["verification_platform"] == "ChatGPT"

    row = api_client.get(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results"
    ).json()["data"]["rows"][0]
    assert row["brands"][0]["verification"] == "user_verified"
    assert row["brands"][0]["mentioned"] is True

    # rejected → 覆盖为假
    api_client.post(
        f"/api/v1/geo-promotion/ai-trackers/observations/{observation_id}/verify",
        json={"status": "rejected"},
    )
    row = api_client.get(
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results"
    ).json()["data"]["rows"][0]
    assert row["brands"][0]["verification"] == "rejected"
    assert row["brands"][0]["mentioned"] is False

    # 跨用户标注 → 404
    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    cross = api_client.post(
        f"/api/v1/geo-promotion/ai-trackers/observations/{observation_id}/verify",
        json={"status": "rejected"},
    )
    assert cross.status_code == 404


# =============================================================================
# 文案红线
# =============================================================================


def test_redline_no_forbidden_phrases_in_responses(api_client: TestClient) -> None:
    """新端点响应体不出现 Appearance Rate / Mention Rate / 已被 AI 引用 / observed。"""
    ctx = build_brand_and_frozen_set(api_client)
    created = create_tracker(api_client, ctx)
    tracker_id = created["tracker"]["id"]
    resp = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={"purpose": "ad_hoc"})
    run_id = resp.json()["data"]["run"]["id"]
    execute_run(api_client, tracker_id, run_id, FakeSearchAdapter())

    urls = [
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}",
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs",
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results",
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/sources",
        f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/trend",
    ]
    for url in urls:
        payload = api_client.get(url).json()
        assert_no_forbidden_phrases(payload)
        flattened = str(payload).lower()
        assert "appearance rate" not in flattened
        assert "mention rate" not in flattened
        assert "已被 ai 引用" not in flattened
        assert '"observed"' not in flattened

def test_tracker_stops_before_external_call_at_zero_budget(api_client):
    from backend.models.geo_trusted_models import GEOCampaign, GEOCostAttempt
    ctx = build_brand_and_frozen_set(api_client)
    tracker = create_tracker(api_client, ctx)["tracker"]
    root = f"/api/v1/geo-promotion/ai-trackers/{tracker['id']}/runs"
    session = _session_from_client(api_client)
    session.query(GEOCampaign).one().sampling_budget = {"cap": 0, "unit": 1}
    session.commit()
    run = api_client.post(root, json={"purpose": "ad_hoc"}).json()["data"]["run"]
    adapter = FakeSearchAdapter()
    execute_run(api_client, tracker["id"], run["id"], adapter)
    assert not adapter.calls
    assert session.query(GEOCostAttempt).filter_by(state="blocked").count() == 2
    assert api_client.get(root + "/" + str(run["id"])).json()["data"]["status"] == "failed"
