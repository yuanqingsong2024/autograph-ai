"""公开预约回执和严格的计量白名单。"""
import pytest
from backend.core.database import SessionLocal
from backend.models.delivery_models import DiagnosisBooking
from backend.services.geo_delivery_usage import provider_usage

URL = "/api/v1/diagnosis/bookings"
INPUT = {"website": "https://brand.example", "brand": "虚构品牌", "question": "哪款软件适合零售？"}


def test_public_receipt_only_after_write(client, app, monkeypatch):
    from backend.middleware.auth_middleware import get_current_user

    monkeypatch.delitem(app.dependency_overrides, get_current_user)
    first = client.post(URL, json=INPUT)
    assert first.status_code == 200
    receipt = first.json()["data"]
    assert set(receipt) == {"ticket"}
    assert client.post(URL, json=INPUT).json()["data"] == receipt
    with SessionLocal() as db:
        row = db.get(DiagnosisBooking, receipt["ticket"])
        assert row.question == INPUT["question"] and row.email is None
    assert client.get(URL).status_code in (401, 403)
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: {"role": "user"})
    assert client.get(URL).status_code == 403
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: {"role": "admin"})
    lead = next(row for row in client.get(URL).json()["data"] if row["id"] == receipt["ticket"])
    assert lead["question"] == INPUT["question"] and "fingerprint" not in lead


@pytest.mark.parametrize("extra", [{"question": " "}, {"email": "not-an-email"},
                                   {"website": "https://brand.example/?query=personal"}])
def test_invalid_booking(client, extra):
    assert client.post(URL, json={**INPUT, **extra}).status_code == 422


def test_missing_charge_and_private_metadata():
    metrics = provider_usage({"text": "private", "cost": 0, "usage": {"answer": "private"}})
    assert "private" not in str(metrics)
    assert metrics["cost_usd"] is None and metrics["estimated_cost"] is None
    assert provider_usage({"cost": 0.001})["estimated_cost"] == "0.001000000"
    assert provider_usage({"cost_usd": "NaN"})["cost_usd"] is None


@pytest.mark.asyncio
async def test_seo_save_read_and_dashboard_share_one_record(monkeypatch):
    from backend.routers import content_optimization, seo_dashboard, workspace_import
    from sqlalchemy import text

    class Analyzer:
        async def analyze_content(self, **kwargs):
            return {"overall_score": 0, "suggestions": []}

    monkeypatch.setattr(content_optimization, "get_content_optimizer", Analyzer)
    user = {"id": 660003}
    with SessionLocal() as db:
        async def dashboard():
            result = await seo_dashboard.get_seo_overview(period="7d", current_user=user, db=db)
            return result.data["sources"]["analysis"]

        before = await dashboard()
        result = await content_optimization.analyze_content(
            content_optimization.AnalyzeContentRequest(content="第二阶段：SEO 保存回读样例"), user)
        snapshot = result.data["snapshot_id"]
        assert snapshot
        try:
            latest = await workspace_import.get_latest_seo_analysis(user)
            detail = await workspace_import.get_seo_analysis_by_id(snapshot, user)
            assert latest.data == detail.data
            assert detail.data["snapshot_id"] == snapshot and detail.data["seo_score"] == 0
            assert await dashboard() == before + 1
        finally:
            db.execute(text("DELETE FROM workspace_analysis_snapshots WHERE id=:sid AND user_id=:uid"),
                       {"sid": snapshot, "uid": user["id"]})
            db.commit()
