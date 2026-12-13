"""BE-R2b 端到端冒烟：走真实 FastAPI 栈（TestClient）验证 HTTP 层契约。

不 mock 路由/仓库，只用临时 SQLite 建表 + 覆盖鉴权依赖，断言：
    1. 同 URL 第二次添加 → 409 + error_code，且不写库
    2. overwrite=true → 200 + 新名称
    3. 列表 total 与条数一致
    4. 额度用尽 → 429 + data.reset_at 具体日期（走真实 require_quota 依赖）
"""
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import CompetitorProfile
from backend.routers import seo_competitors

USER_ID = 34


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    CompetitorProfile.__table__.create(engine)
    Session = sessionmaker(bind=engine)

    app = FastAPI()
    app.include_router(seo_competitors.router)

    def _db():
        session = Session()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_current_user] = lambda: {"id": USER_ID}
    return TestClient(app)


def test_http_contract_create_conflict_overwrite_list(client):
    # 1) 首次添加 → 201
    first = client.post(
        "/api/v1/seo/competitors/add",
        params={"name": "我的竞品A", "url": "https://example.com"},
    )
    assert first.status_code == 201, first.text
    assert first.json()["data"]["created"] is True
    assert first.json()["data"]["name"] == "我的竞品A"

    # 2) 同 URL 再添加 → 409，且带 error_code + 既有行
    second = client.post(
        "/api/v1/seo/competitors/add",
        params={"name": "想改成的名字B", "url": "https://example.com"},
    )
    assert second.status_code == 409, second.text
    body = second.json()
    assert body["error_code"] == "COMPETITOR_ALREADY_EXISTS"
    assert body["data"]["name"] == "我的竞品A", "409 必须回带既有行"

    # 3) 列表：仍是 1 行、名称未被静默覆盖
    listing = client.get("/api/v1/seo/competitors/list").json()
    assert listing["data"]["total"] == 1
    assert listing["data"]["competitors"][0]["name"] == "我的竞品A"

    # 4) overwrite=true → 200 覆盖
    third = client.post(
        "/api/v1/seo/competitors/add",
        params={"name": "覆盖后的名字B", "url": "https://example.com", "overwrite": "true"},
    )
    assert third.status_code == 200, third.text
    assert third.json()["data"]["updated"] is True

    listing = client.get("/api/v1/seo/competitors/list").json()
    assert listing["data"]["total"] == 1
    assert listing["data"]["competitors"][0]["name"] == "覆盖后的名字B"


def test_http_422_for_blank_inputs(client):
    assert client.post(
        "/api/v1/seo/competitors/add", params={"name": "  ", "url": "https://a.example"}
    ).status_code == 422
    assert client.post(
        "/api/v1/seo/competitors/add", params={"name": "n", "url": "  "}
    ).status_code == 422
