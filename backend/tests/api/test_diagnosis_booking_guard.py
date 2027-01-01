"""Public HTTP admission tests; runs against the isolated SQLite AND PG CI databases."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.core.database import SessionLocal
from backend.models.delivery_models import DiagnosisBooking, DiagnosisBookingGuard
from backend.routers.diagnosis_bookings import router
from backend.services import diagnosis_booking_guard as admission

URL = "/api/v1/diagnosis/bookings"
FIELDS = ("minute_window", "minute_count", "day_window", "day_count")


def isolated_client():
    # Independent application/client objects, sharing only the actual test DB.
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def counters():
    with SessionLocal() as db:
        row = db.get(DiagnosisBookingGuard, 1)
        return {field: getattr(row, field) for field in FIELDS}


@pytest.fixture
def case(monkeypatch):
    prefix = "guard-fixture-" + uuid4().hex[:12] + "-"
    clock = [datetime(2037, 1, 1, 0, 0, 10, tzinfo=timezone.utc)]
    monkeypatch.setattr(admission, "database_now", lambda db: clock[0])
    monkeypatch.setenv("DIAGNOSIS_BOOKING_REQUESTS_PER_MINUTE", "20")
    monkeypatch.setenv("DIAGNOSIS_BOOKING_NEW_PER_DAY", "100")
    before = counters()
    with SessionLocal() as db:
        row = db.get(DiagnosisBookingGuard, 1)
        for field in FIELDS:
            setattr(row, field, 0)
        db.commit()

    def payload(name):
        return {"website": "https://brand.example", "brand": prefix + name,
                "question": "合成采购问题"}

    def limits(requests, new):
        monkeypatch.setenv("DIAGNOSIS_BOOKING_REQUESTS_PER_MINUTE", str(requests))
        monkeypatch.setenv("DIAGNOSIS_BOOKING_NEW_PER_DAY", str(new))

    def names():
        with SessionLocal() as db:
            rows = db.query(DiagnosisBooking.brand).filter(
                DiagnosisBooking.brand.startswith(prefix),
            ).all()
            return {row.brand.removeprefix(prefix) for row in rows}

    try:
        yield SimpleNamespace(clock=clock, payload=payload, limits=limits, names=names)
    finally:
        # Only remove synthetic rows from this test and restore the singleton.
        with SessionLocal() as db:
            db.query(DiagnosisBooking).filter(
                DiagnosisBooking.brand.startswith(prefix),
            ).delete(synchronize_session=False)
            row = db.get(DiagnosisBookingGuard, 1)
            if row is None:
                db.add(DiagnosisBookingGuard(id=1, **before))
            else:
                for field, value in before.items():
                    setattr(row, field, value)
            db.commit()


def test_minute_limit_counts_retries_and_ignores_forwarded_headers(case, client):
    case.limits(3, 10)
    web = client  # Exercise the real app's HTTPException middleware and headers.
    first = web.post(URL, json=case.payload("a"), headers={"X-Forwarded-For": "192.0.2.1"})
    assert first.status_code == 200
    duplicate = web.post(URL, json=case.payload("a"), headers={"X-Forwarded-For": "192.0.2.2"})
    assert duplicate.status_code == 200 and duplicate.json() == first.json()
    assert web.post(URL, json=case.payload("b")).status_code == 200
    blocked = web.post(URL, json=case.payload("c"), headers={"X-Forwarded-For": "192.0.2.3"})
    assert blocked.status_code == 429 and blocked.headers["Retry-After"] == "50"
    assert "fingerprint" not in blocked.text
    assert case.names() == {"a", "b"}
    assert counters()["minute_count"] == 3 and counters()["day_count"] == 2
    case.clock[0] += timedelta(minutes=1)
    retry = web.post(URL, json=case.payload("a"))
    assert retry.status_code == 200 and retry.json() == first.json()
    assert web.post(URL, json=case.payload("c")).status_code == 200
    assert counters()["minute_count"] == 2 and counters()["day_count"] == 3


def test_day_cap_counts_only_new_records_and_resets_on_utc_day(case):
    case.limits(10, 2)
    with isolated_client() as web:
        a = web.post(URL, json=case.payload("a"))
        assert a.status_code == 200
        assert web.post(URL, json=case.payload("b")).status_code == 200
        denial = web.post(URL, json=case.payload("c"))
        assert denial.status_code == 429 and denial.headers["Retry-After"] == "86390"
        assert web.post(URL, json=case.payload("a")).json() == a.json()
        assert counters()["minute_count"] == 4 and counters()["day_count"] == 2
        assert case.names() == {"a", "b"}
        case.clock[0] += timedelta(days=1)
        new_day = web.post(URL, json=case.payload("a"))
        assert new_day.status_code == 200 and new_day.json() != a.json()
        assert counters()["minute_count"] == 1 and counters()["day_count"] == 1


def test_new_day_initial_count_includes_preexisting_booking(case):
    case.limits(10, 1)
    with SessionLocal() as db:
        db.add(DiagnosisBooking(
            id=uuid4().hex, fingerprint=uuid4().hex * 2,
            created_at=case.clock[0], **case.payload("before"),
        ))
        db.commit()
    with isolated_client() as web:
        blocked = web.post(URL, json=case.payload("after"))
        assert blocked.status_code == 429 and case.names() == {"before"}
        assert counters()["day_count"] == 1 and counters()["minute_count"] == 1


@pytest.mark.parametrize("requests,new,accepted", [(3, 10, 3), (10, 2, 2)])
def test_concurrent_independent_clients_share_caps(case, requests, new, accepted):
    case.limits(requests, new)
    count = 6
    barrier = Barrier(count)

    def attempt(number):
        with isolated_client() as web:
            barrier.wait(timeout=10)
            return web.post(URL, json=case.payload(str(number)))

    with ThreadPoolExecutor(max_workers=count) as pool:
        results = list(pool.map(attempt, range(count)))
    successes = [row for row in results if row.status_code == 200]
    assert len(successes) == accepted
    assert [row.status_code for row in results].count(429) == count - accepted
    assert len(case.names()) == accepted
    assert counters()["minute_count"] == min(count, requests)
    assert counters()["day_count"] == accepted


def test_concurrent_duplicate_requests_share_receipt(case):
    case.limits(6, 1)
    barrier = Barrier(4)

    def duplicate(_):
        with isolated_client() as web:
            barrier.wait(timeout=10)
            return web.post(URL, json=case.payload("same"))

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(duplicate, range(4)))
    assert all(row.status_code == 200 for row in results)
    assert len({row.json()["data"]["ticket"] for row in results}) == 1
    assert counters()["minute_count"] == 4 and counters()["day_count"] == 1
    assert case.names() == {"same"}


def test_insert_failure_rolls_back_booking_and_counters(case, monkeypatch):
    case.limits(10, 2)
    with isolated_client() as web:
        first = web.post(URL, json=case.payload("a"))
        assert first.status_code == 200
        saved = counters()
        # Force a real DB primary-key conflict after the counter is reserved.
        with monkeypatch.context() as patch:
            patch.setattr(admission, "uuid4", lambda: SimpleNamespace(hex=first.json()["data"]["ticket"]))
            failed = web.post(URL, json=case.payload("b"))
            assert failed.status_code == 503
            assert "fingerprint" not in failed.text
        assert counters() == saved and case.names() == {"a"}
        retry = web.post(URL, json=case.payload("b"))
        assert retry.status_code == 200
        assert counters()["minute_count"] == 2 and counters()["day_count"] == 2


def test_invalid_config_and_missing_guard_fail_closed(case):
    case.limits(0, 10)
    with isolated_client() as web:
        assert web.post(URL, json=case.payload("invalid")).status_code == 503
        assert not case.names()
        case.limits(10, 10)
        with SessionLocal() as db:
            db.delete(db.get(DiagnosisBookingGuard, 1))
            db.commit()
        assert web.post(URL, json=case.payload("missing")).status_code == 503
        assert not case.names()


def test_backward_clock_does_not_reset_counter(case):
    case.limits(2, 2)
    with isolated_client() as web:
        assert web.post(URL, json=case.payload("a")).status_code == 200
        before = counters()
        case.clock[0] -= timedelta(minutes=1)
        assert web.post(URL, json=case.payload("b")).status_code == 503
        assert counters() == before and case.names() == {"a"}
