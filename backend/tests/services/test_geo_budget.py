"""预算、成本、计量和权益审查的本地验收。"""
import pytest
from backend.models.geo_trusted_models import GEOCostAttempt, GEOSamplingRun
from backend.services.geo_budget import reserve, settle
from backend.services.geo_monthly import retry_monthly
from backend.tests.services.test_geo_retention import db, monthly, sample, client_for


def test_delivery_claims_are_not_plan_flags():
    from backend.services.billing.entitlements import eligible_plan, entitlement_review
    assert eligible_plan("pro")
    assert not any(eligible_plan(key) for key in ("free", "agency", "enterprise", "other"))
    rows = {r["key"]: r for r in entitlement_review("agency")}
    assert rows["max_seats"]["declared"] == "10"
    assert rows["white_label"]["pending"] and rows["batch_generation"]["pending"]
    assert rows["api_access"]["pending"] and rows["priority_support"]["pending"]
    assert not any(r["key"] == "api_access" and r["pending"] for r in entitlement_review("enterprise"))


@pytest.fixture
def api(db, monthly):
    return client_for(db, monthly.user_id), f"/api/v1/geo-promotion/campaigns/{monthly.campaign_id}"


def test_pause_blocks_before_model_and_retry_charges_once(db, monthly, api, monkeypatch):
    client, path = api
    assert client.get(path + "/costs?month=2026-13").status_code == 422
    assert client_for(db, monthly.user_id + 1).get(path + "/costs").status_code == 404
    assert client.put(path + "/budget", json={"month_usd": 1, "unit_usd": 0}).status_code == 422
    body = {"month_usd": "0", "unit_usd": "0.015"}
    assert client.put(path + "/budget", json=body).json()["data"]["budget"]["blocked"]
    sample(db, monthly, monkeypatch)
    assert monthly.status == "sample_failed"
    assert db.get(GEOSamplingRun, monthly.run_id).error_code == "BUDGET_EXHAUSTED"
    assert db.query(GEOCostAttempt).one().requests == 0
    body["month_usd"] = "0.015"
    assert not client.put(path + "/budget", json=body).json()["data"]["budget"]["blocked"]
    retry_monthly(db, monthly.user_id, monthly.campaign_id, monthly.id)
    sample(db, monthly, monkeypatch)
    data = client.get(path + "/costs").json()["data"]
    assert data["budget"]["warning"] and data["budget"]["blocked"]
    assert data["total"]["blocked_calls"] == data["total"]["requests"] == 1
    assert data["total"]["valid"] == 1 and data["total"]["per_valid_usd"] == "0.0123"
    assert "m" in {row["name"] for row in data["engines"]}
    from backend.scripts.pilot_operations import report
    assert report(db, data["period"])["usage"] == [data]


def test_unknown_reserved_overrun_and_rollover(db, monthly, api, monkeypatch):
    client, path = api
    run = db.get(GEOSamplingRun, monthly.run_id)
    client.put(path + "/budget", json={"month_usd": 1, "unit_usd": "0.5"})
    first = reserve(db, run, 1)
    second = reserve(db, run, 2)
    assert reserve(db, run, 3) is None
    settle(db, first, {"requests": 3, "provider_retries": 2}, "m", False)
    data = client.get(path + "/costs").json()["data"]
    assert data["budget"]["committed_usd"] == "1"
    assert data["total"]["cost_usd"] is None and data["total"]["unpriced"] == 2
    assert data["total"]["retries"] == 2 and data["total"]["failed"] == 1
    settle(db, second, {"cost_usd": "0.51"}, "m", True)
    assert client.get(path + "/costs").json()["data"]["budget"]["overrun"]
    with pytest.raises(ValueError):
        settle(db, second, {"cost_usd": "0"}, "m", True)
    db.rollback()
    monkeypatch.setattr("backend.services.geo_budget.period", lambda: "2099-01")
    assert reserve(db, run, 3) is not None
    assert client.get(path + "/costs").json()["data"]["budget"]["committed_usd"] == "0.5"
