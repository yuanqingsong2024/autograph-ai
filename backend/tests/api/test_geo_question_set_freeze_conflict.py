"""N5-2 · 冻结问题集内容哈希唯一约束冲突（uq_question_set_hash）回归测试。

覆盖：
- 内容完全相同的两个问题集冻结 ⇒ 409 + 可读中文业务提示（而非 500）；
- 捕获 IntegrityError 后正确 rollback，session 不污染后续请求；
- 重复冻结同一问题集（已 frozen）幂等，不 500；
- 正常唯一内容问题集冻结仍成功，set_hash 正确写入。
"""

import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import GEOQuestionSet
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.services.geo_knowledge_service import GEOKnowledgeService, get_geo_knowledge_service
from backend.services.geo_question_service import GEOQuestionService, get_geo_question_service
from backend.services.geo_sampling_service import GEOSamplingService, get_geo_sampling_service


QUESTION_TEXT = "QA复验-品牌是什么品牌？"


@pytest.fixture
def api_client() -> TestClient:
    """带认证桩、真实 SQLite DB（含 uq_question_set_hash 约束）的测试客户端。"""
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
    ])
    session.commit()

    knowledge_service = GEOKnowledgeService(session)
    question_service = GEOQuestionService(session)
    sampling_service = GEOSamplingService(session)

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}
    app.dependency_overrides[get_geo_knowledge_service] = lambda: knowledge_service
    app.dependency_overrides[get_geo_question_service] = lambda: question_service
    app.dependency_overrides[get_geo_sampling_service] = lambda: sampling_service
    app.state.test_session = session
    app.state.test_engine = engine

    reset_idempotency()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    reset_idempotency()
    session.close()
    engine.dispose()


def _unique_tag() -> str:
    """生成唯一标识，避免 campaign 重名等无关冲突。"""
    return uuid.uuid4().hex[:8]


def _create_brand(client: TestClient, tag: str) -> int:
    response = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": f"活动-{tag}", "canonical_name": "测试品牌"},
        headers={"Idempotency-Key": f"brand-{tag}"},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["brand"]["id"]


def _create_question_set(client: TestClient, brand_id: int, tag: str, name: str) -> int:
    response = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": name, "locale": "zh-CN"},
        headers={"Idempotency-Key": f"qset-{tag}"},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _add_question(client: TestClient, set_id: int, tag: str, text: str) -> None:
    response = client.post(
        f"/api/v1/geo-promotion/question-sets/{set_id}/questions",
        json={"text": text, "intent": "brand_fact", "position": 1},
        headers={"Idempotency-Key": f"q-{tag}"},
    )
    assert response.status_code == 201, response.text


def _freeze(client: TestClient, set_id: int, tag: str):
    return client.post(
        f"/api/v1/geo-promotion/question-sets/{set_id}/freeze",
        json={},
        headers={"Idempotency-Key": f"freeze-{tag}"},
    )


def test_duplicate_content_freeze_returns_409_not_500(api_client: TestClient) -> None:
    """内容完全相同的两个问题集冻结 ⇒ 第二个返回 409 + 中文业务提示，不是 500。"""
    tag = _unique_tag()
    brand_id = _create_brand(api_client, tag)
    set_a = _create_question_set(api_client, brand_id, f"{tag}-a", "问题集A")
    set_b = _create_question_set(api_client, brand_id, f"{tag}-b", "问题集B")
    _add_question(api_client, set_a, f"{tag}-a", QUESTION_TEXT)
    _add_question(api_client, set_b, f"{tag}-b", QUESTION_TEXT)

    first = _freeze(api_client, set_a, f"{tag}-a")
    assert first.status_code == 200, first.text
    assert first.json()["data"]["status"] == "frozen"

    second = _freeze(api_client, set_b, f"{tag}-b")
    assert second.status_code == 409, second.text
    payload = second.json()
    assert payload.get("success") is False
    assert payload.get("error_code") == "GEO_QUESTION_SET_HASH_CONFLICT"
    message = payload.get("message") or ""
    # N5-2 第四轮：文案必须指名冲突对象（已存在集的名称 + 版本），让用户在这一步就知道
    # 「与哪个集重复、该改哪里」。变异验证锚点：把 _raise_hash_conflict 的文案改回
    # 旧版（无名称/版本）⇒ 本用例必须变红。
    assert "问题集A" in message, f"冲突文案未指名已存在问题集名称：{message}"
    assert "版本 1" in message, f"冲突文案未指名已存在问题集版本：{message}"
    assert "内容完全相同" in message
    assert "修改本问题集" in message or "删除已有问题集" in message
    assert "服务器" not in message and "未知错误" not in message
    # set_hash 不应整串出现在用户可见文案中（避免泄露内部哈希身份）
    first_hash = first.json()["data"]["set_hash"]
    assert first_hash not in message


def test_session_usable_after_hash_conflict_rollback(api_client: TestClient) -> None:
    """捕获 IntegrityError 后 rollback，同一 session 后续请求正常（不 PendingRollbackError）。"""
    tag = _unique_tag()
    brand_id = _create_brand(api_client, tag)
    set_a = _create_question_set(api_client, brand_id, f"{tag}-a", "问题集A")
    set_b = _create_question_set(api_client, brand_id, f"{tag}-b", "问题集B")
    _add_question(api_client, set_a, f"{tag}-a", QUESTION_TEXT)
    _add_question(api_client, set_b, f"{tag}-b", QUESTION_TEXT)
    assert _freeze(api_client, set_a, f"{tag}-a").status_code == 200
    assert _freeze(api_client, set_b, f"{tag}-b").status_code == 409

    # 后续请求必须正常，证明 session 状态已被 rollback 干净
    listing = api_client.get("/api/v1/geo-promotion/brands")
    assert listing.status_code == 200, listing.text

    # 再建一个内容唯一的问题集并冻结 ⇒ 仍能成功（session 未被污染）
    set_c = _create_question_set(api_client, brand_id, f"{tag}-c", "问题集C")
    _add_question(api_client, set_c, f"{tag}-c", "完全不同的问题？")
    third = _freeze(api_client, set_c, f"{tag}-c")
    assert third.status_code == 200, third.text
    assert third.json()["data"]["status"] == "frozen"
    assert third.json()["data"]["set_hash"]


def test_repeated_freeze_is_idempotent(api_client: TestClient) -> None:
    """重复冻结同一已 frozen 问题集 ⇒ 幂等成功，不 500。"""
    tag = _unique_tag()
    brand_id = _create_brand(api_client, tag)
    set_a = _create_question_set(api_client, brand_id, f"{tag}-a", "问题集A")
    _add_question(api_client, set_a, f"{tag}-a", QUESTION_TEXT)
    first = _freeze(api_client, set_a, f"{tag}-a1")
    assert first.status_code == 200
    again = _freeze(api_client, set_a, f"{tag}-a2")
    assert again.status_code == 200, again.text
    assert again.json()["data"]["status"] == "frozen"
    assert again.json()["data"]["set_hash"] == first.json()["data"]["set_hash"]


def test_unique_content_freeze_succeeds(api_client: TestClient) -> None:
    """正常内容唯一问题集冻结 ⇒ 200，set_hash 正确写入数据库。"""
    tag = _unique_tag()
    brand_id = _create_brand(api_client, tag)
    set_a = _create_question_set(api_client, brand_id, f"{tag}-a", "问题集A")
    _add_question(api_client, set_a, f"{tag}-a", QUESTION_TEXT)
    freeze = _freeze(api_client, set_a, f"{tag}-a")
    assert freeze.status_code == 200
    returned_hash = freeze.json()["data"]["set_hash"]
    assert returned_hash

    db = api_client.app.state.test_session
    row = db.query(GEOQuestionSet).filter(GEOQuestionSet.id == set_a).one()
    assert row.status == "frozen"
    assert row.set_hash == returned_hash


def test_constraint_actively_enforced_in_test_db(api_client: TestClient) -> None:
    """守卫：确认测试 DB 确实会触发 (user_id, campaign_id, set_hash) 唯一性（非仅靠代码分支）。

    SQLite 上命名约束由 autoindex 承载，故直接对唯一索引覆盖的列做断言，
    证明 IntegrityError 是数据库真实抛出、由我们的代码捕获转 409，而非测试环境放行。
    """
    engine = api_client.app.state.test_engine
    with engine.connect() as conn:
        rows = conn.execute(text("PRAGMA index_list('geo_question_sets')")).fetchall()
        unique_index_cols = []
        for row in rows:
            # row: seq, name, unique, origin, partial
            name, unique = row[1], row[2]
            if not unique:
                continue
            cols = conn.execute(
                text("SELECT name FROM pragma_index_info(:idx)"),
                {"idx": name},
            ).fetchall()
            unique_index_cols.append([c[0] for c in cols])
    assert ["user_id", "campaign_id", "set_hash"] in unique_index_cols, (
        f"测试 schema 缺少 (user_id, campaign_id, set_hash) 唯一索引，实际: {unique_index_cols}"
    )
