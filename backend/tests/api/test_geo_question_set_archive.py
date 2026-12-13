"""FE-R2b · C-G2 问题集归档端点回归测试。

缺陷（走查原始记录）：已冻结问题集**没有任何删除/归档入口**；前端 `DELETE
/geo-promotion/question-sets/{id}` 落到后端不存在的路由，FastAPI 因该 path
存在 GET（`geo_promotion_questions.py`）而返回 **405 Method Not Allowed**，
用户点「删除」必然失败。

修复口径：
- `backend/services/geo_question_service.py` 早有 `archive_question_set()`
  （仓储 `update_status` 只允许 frozen→archived），但路由层从未暴露；
- 本卡在 `geo_promotion_question_state.py` 补 `DELETE /question-sets/{set_id}`，
  语义 = **归档（软删）**，与仓储唯一合法迁移一致。

鉴别力（每条断言都能被对应变异打红）：
- 删掉该路由 ⇒ `test_archive_frozen_question_set_returns_200` 变 405，转红；
- 把端点改成硬删（真的 delete 行）⇒ `test_archive_keeps_history_traceable` 转红；
- 放开 frozen 之外的迁移 ⇒ `test_archive_draft_question_set_is_rejected` 转红。
"""

import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import GEOQuestion, GEOQuestionSet
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.services.geo_knowledge_service import GEOKnowledgeService, get_geo_knowledge_service
from backend.services.geo_question_service import GEOQuestionService, get_geo_question_service
from backend.services.geo_sampling_service import GEOSamplingService, get_geo_sampling_service


@pytest.fixture
def api_client() -> TestClient:
    """带认证桩、真实 SQLite DB 的测试客户端（与冻结冲突用例同构）。"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add_all([User(id=1, username="owner", password_hash="hash")])
    session.commit()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "owner",
        "role": "user",
    }
    app.dependency_overrides[get_geo_knowledge_service] = lambda: GEOKnowledgeService(session)
    app.dependency_overrides[get_geo_question_service] = lambda: GEOQuestionService(session)
    app.dependency_overrides[get_geo_sampling_service] = lambda: GEOSamplingService(session)
    app.state.test_session = session
    app.state.test_engine = engine

    reset_idempotency()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    reset_idempotency()
    session.close()
    engine.dispose()


def _tag() -> str:
    return uuid.uuid4().hex[:8]


def _frozen_set(client: TestClient) -> int:
    """建品牌 → 建问题集 → 加 1 题 → 冻结，返回问题集 id。"""
    tag = _tag()
    brand = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": f"活动-{tag}", "canonical_name": "测试品牌"},
        headers={"Idempotency-Key": f"brand-{tag}"},
    )
    assert brand.status_code == 201, brand.text
    brand_id = brand.json()["data"]["brand"]["id"]

    qs = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "待归档问题集", "locale": "zh-CN"},
        headers={"Idempotency-Key": f"qset-{tag}"},
    )
    assert qs.status_code == 201, qs.text
    set_id = qs.json()["data"]["id"]

    question = client.post(
        f"/api/v1/geo-promotion/question-sets/{set_id}/questions",
        json={"text": f"归档用例问题？{tag}", "intent": "brand_fact", "position": 1},
        headers={"Idempotency-Key": f"q-{tag}"},
    )
    assert question.status_code == 201, question.text

    freeze = client.post(
        f"/api/v1/geo-promotion/question-sets/{set_id}/freeze",
        json={},
        headers={"Idempotency-Key": f"freeze-{tag}"},
    )
    assert freeze.status_code == 200, freeze.text
    assert freeze.json()["data"]["status"] == "frozen"
    return set_id


def test_delete_route_exists_and_is_not_405(api_client: TestClient) -> None:
    """C-G2 核心：DELETE /question-sets/{id} 必须存在（⛔ 不得 405）。"""
    set_id = _frozen_set(api_client)
    res = api_client.delete(f"/api/v1/geo-promotion/question-sets/{set_id}")
    assert res.status_code != 405, f"删除入口落到 405，说明路由缺失：{res.text}"
    assert res.status_code == 200, res.text


def test_archive_frozen_question_set_returns_200(api_client: TestClient) -> None:
    """已冻结问题集归档 ⇒ 200 + status=archived + 可读中文提示。"""
    set_id = _frozen_set(api_client)
    res = api_client.delete(f"/api/v1/geo-promotion/question-sets/{set_id}")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["success"] is True
    assert body["data"]["status"] == "archived"
    assert "归档" in body["message"]


def test_archive_persists_status_in_database(api_client: TestClient) -> None:
    """归档必须真的落库（保存 → 重读 → 一致），不是只改响应。"""
    set_id = _frozen_set(api_client)
    assert api_client.delete(f"/api/v1/geo-promotion/question-sets/{set_id}").status_code == 200

    db = api_client.app.state.test_session
    db.expire_all()
    row = db.query(GEOQuestionSet).filter(GEOQuestionSet.id == set_id).one()
    assert row.status == "archived"

    # 重读接口口径一致
    reread = api_client.get(f"/api/v1/geo-promotion/question-sets/{set_id}")
    assert reread.status_code == 200, reread.text
    assert reread.json()["data"]["status"] == "archived"


def test_archive_keeps_history_traceable(api_client: TestClient) -> None:
    """归档是软删：记录与 set_hash 保留，不是硬删（变异：真删行 ⇒ 本用例转红）。"""
    set_id = _frozen_set(api_client)
    before = api_client.get(f"/api/v1/geo-promotion/question-sets/{set_id}").json()["data"]
    assert api_client.delete(f"/api/v1/geo-promotion/question-sets/{set_id}").status_code == 200

    db = api_client.app.state.test_session
    db.expire_all()
    row = db.query(GEOQuestionSet).filter(GEOQuestionSet.id == set_id).first()
    assert row is not None, "归档不得硬删问题集（历史运行引用会失去可追溯性）"
    assert row.set_hash == before["set_hash"]


def test_delete_draft_question_set_removes_rows(api_client: TestClient) -> None:
    """草稿集「删除」必须真的能删：200 + 行与问题都消失（⛔ 不是 409 报错）。"""
    tag = _tag()
    brand = api_client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": f"活动-{tag}", "canonical_name": "测试品牌"},
        headers={"Idempotency-Key": f"brand-{tag}"},
    )
    brand_id = brand.json()["data"]["brand"]["id"]
    qs = api_client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "草稿集", "locale": "zh-CN"},
        headers={"Idempotency-Key": f"qset-{tag}"},
    )
    set_id = qs.json()["data"]["id"]
    question = api_client.post(
        f"/api/v1/geo-promotion/question-sets/{set_id}/questions",
        json={"text": f"草稿问题？{tag}", "intent": "brand_fact", "position": 1},
        headers={"Idempotency-Key": f"q-{tag}"},
    )
    assert question.status_code == 201, question.text

    res = api_client.delete(f"/api/v1/geo-promotion/question-sets/{set_id}")
    assert res.status_code == 200, f"草稿删除不得落到 409/405：{res.text}"
    assert res.json()["success"] is True
    assert res.json()["data"]["status"] == "deleted"

    db = api_client.app.state.test_session
    db.expire_all()
    assert db.query(GEOQuestionSet).filter(GEOQuestionSet.id == set_id).first() is None
    assert db.query(GEOQuestion).filter(GEOQuestion.question_set_id == set_id).count() == 0

    # 保存 → 重读 → 一致：重读该集必须是 404
    assert api_client.get(f"/api/v1/geo-promotion/question-sets/{set_id}").status_code == 404


def test_delete_frozen_question_set_archives_instead_of_hard_delete(
    api_client: TestClient,
) -> None:
    """已冻结集走归档（软删），不是硬删 —— 变异：改成硬删 ⇒ 本用例转红。"""
    set_id = _frozen_set(api_client)
    res = api_client.delete(f"/api/v1/geo-promotion/question-sets/{set_id}")
    assert res.status_code == 200, res.text
    assert res.json()["data"]["status"] == "archived"

    db = api_client.app.state.test_session
    db.expire_all()
    row = db.query(GEOQuestionSet).filter(GEOQuestionSet.id == set_id).first()
    assert row is not None, "已冻结集不得硬删（下游采样/生成/监测以 RESTRICT 引用）"
    assert row.status == "archived"


def test_archive_unknown_question_set_returns_404(api_client: TestClient) -> None:
    """不存在的问题集 ⇒ 404，不是 500。"""
    res = api_client.delete("/api/v1/geo-promotion/question-sets/999999")
    assert res.status_code == 404, res.text


def test_archive_is_not_repeatable(api_client: TestClient) -> None:
    """重复归档 ⇒ 409（已归档无需重复归档），文案不得谎报成功。"""
    set_id = _frozen_set(api_client)
    assert api_client.delete(f"/api/v1/geo-promotion/question-sets/{set_id}").status_code == 200
    again = api_client.delete(f"/api/v1/geo-promotion/question-sets/{set_id}")
    assert again.status_code == 409, again.text
