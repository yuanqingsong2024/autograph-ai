"""Phase E: account preferences, feedback receipts and local-only generation."""
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import User
from backend.models.delivery_models import ProductFeedback
from backend.routers.product_feedback import router
from backend.routers.user_profile import PreferencesUpdateRequest
from backend.services.sampling.adapters import local_draft
from backend.tests.services.test_geo_workers import db


def test_receipt_scope_and_admin_pagination(db):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db
    db.add_all([User(id=i, username=f"local-{i}", password_hash="none") for i in (1, 2)])
    db.commit()
    account = {"id": 1, "role": "user"}
    app.dependency_overrides[get_current_user] = lambda: account
    url = "/api/v1/user/feedback"
    data = {"source": "generation", "rating": 4, "request_id": "survey-001"}
    with TestClient(app) as client:
        for extra in ({"rating": 6}, {"rating": True}, {"rating": None, "message": " "},
                      {"message": "x" * 1001}, {"url": "not collected"}):
            assert client.post(url, json={**data, **extra}).status_code == 422
        receipt = client.post(url, json=data)
        assert receipt.status_code == 201
        assert client.post(url, json=data).json() == receipt.json()
        assert client.post(url, json={**data, "rating": 2}).status_code == 409
        account["id"] = 2
        other = client.post(url, json=data).json()["data"]
        assert other != receipt.json()["data"]
        assert db.query(ProductFeedback).count() == 2
        assert client.get(url).status_code == 403
        account["role"] = "admin"
        rows = client.get(url, params={"before": other["id"]}).json()["data"]
        assert len(rows) == 1 and "user_id" not in rows[0] and "request_id" not in rows[0]


@pytest.mark.parametrize("key", ["theme", "density", "landing", "library_view", "library_sort"])
def test_only_known_choices(key):
    with pytest.raises(ValidationError):
        PreferencesUpdateRequest(**{key: "unknown"})


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["valid", "truncated", "wrong_model", "unknown_quote", "invented_answer", "overflow"])
async def test_local_provider_rejects_incomplete_or_unbound_outputs(monkeypatch, case):
    calls = []
    fact = "一条已核实事实。"

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "done": True, "done_reason": "length" if case == "truncated" else "stop",
                "model": "other" if case == "wrong_model" else local_draft.MODEL,
                "prompt_eval_count": 16, "eval_count": 31,
                "message": {"content": json.dumps({
                    "content": "虚构" if case == "unknown_quote" else fact,
                    "faq": [{"answer": "虚构" if case == "invented_answer" else fact}],
                })},
            }

    async def post(self, url, json):
        calls.append(url)
        assert json["format"]["properties"]["content"]["enum"] == [fact]
        return Response()

    monkeypatch.setenv("GEO_OLLAMA_PORT", "18651")
    monkeypatch.setattr(local_draft.httpx.AsyncClient, "post", post)
    task = local_draft.generate_local("faq", "长" * (1500 if case == "overflow" else 1), [{"content": fact}])
    if case == "valid":
        assert (await task)["tokens_used"] == 47
    else:
        with pytest.raises(ValueError):
            await task
    assert calls == ([] if case == "overflow" else ["http://127.0.0.1:18651/api/chat"])


def test_library_discard_only_removes_selected_temporary_rows(tmp_path, monkeypatch):
    import sqlite3
    from backend.routers import temp_results
    from backend.repositories.temp_result_repository import TempResultRepository

    path = str(tmp_path / "library.db")
    repo = TempResultRepository(path)
    with sqlite3.connect(path) as connection:
        connection.executescript("""
            CREATE TABLE temp_collection_results(id INTEGER PRIMARY KEY, user_id INTEGER);
            CREATE TABLE collected_data(id INTEGER PRIMARY KEY, user_id INTEGER);
            INSERT INTO temp_collection_results VALUES (1,3),(2,4),(3,3);
            INSERT INTO collected_data VALUES (1,3);
        """)
    app = FastAPI()
    app.include_router(temp_results.router)
    app.dependency_overrides[temp_results.get_current_user] = lambda: {"id": 3}
    monkeypatch.setattr(temp_results, "get_temp_result_repository", lambda: repo)
    with TestClient(app) as client:
        url = "/temp/items/batch-delete"
        for ids in ([], list(range(101))):
            assert client.request("DELETE", url, json={"ids": ids}).status_code == 422
        result = client.request("DELETE", url, json={"ids": [1, 2, 1]})
        assert result.json()["data"]["deleted_count"] == 1
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT id FROM temp_collection_results ORDER BY id").fetchall() == [(2,), (3,)]
        assert connection.execute("SELECT id FROM collected_data").fetchall() == [(1,)]
