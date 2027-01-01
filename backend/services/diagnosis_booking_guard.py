"""Shared-DB emergency gate for public diagnosis bookings; never identifies callers."""
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from backend.models.delivery_models import DiagnosisBooking, DiagnosisBookingGuard


class BookingLimited(Exception):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after


class BookingGuardUnavailable(Exception):
    pass


def _limit(name: str, default: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        raise BookingGuardUnavailable() from None
    if not 1 <= value <= maximum:
        raise BookingGuardUnavailable()
    return value


def database_now(db: Session) -> datetime:
    # Read the shared database's UTC clock after acquiring the guard row lock.
    dialect = db.get_bind().dialect.name
    value = db.scalar(select(
        func.clock_timestamp() if dialect == "postgresql" else func.current_timestamp()
    ))
    if not isinstance(value, datetime):
        raise BookingGuardUnavailable()
    return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def _lock_guard(db: Session) -> DiagnosisBookingGuard:
    if db.get_bind().dialect.name not in ("postgresql", "sqlite"):
        raise BookingGuardUnavailable()
    # A real UPDATE obtains the PostgreSQL row lock or SQLite write lock.
    # Do not read the counter before the lock: concurrent sessions must serialize.
    touched = db.execute(
        update(DiagnosisBookingGuard).where(DiagnosisBookingGuard.id == 1)
        .values(minute_count=DiagnosisBookingGuard.minute_count),
        execution_options={"synchronize_session": False},
    )
    if touched.rowcount != 1:
        # Missing migrations/seed fail closed rather than silently bypassing limits.
        raise BookingGuardUnavailable()
    return db.execute(
        select(DiagnosisBookingGuard).where(DiagnosisBookingGuard.id == 1)
        .execution_options(populate_existing=True)
    ).scalar_one()


def save_booking(db: Session, values: dict) -> str:
    minute_limit = _limit("DIAGNOSIS_BOOKING_REQUESTS_PER_MINUTE", 20, 1000)
    day_limit = _limit("DIAGNOSIS_BOOKING_NEW_PER_DAY", 100, 10000)
    guard = _lock_guard(db)
    now = database_now(db)
    seconds = int(now.timestamp())
    minute = seconds // 60
    day = seconds // 86400
    # If the database clock moves backwards, never reset a newer counter.
    if minute < guard.minute_window or day < guard.day_window:
        raise BookingGuardUnavailable()
    if minute > guard.minute_window:
        guard.minute_window = minute
        guard.minute_count = 0
    if guard.minute_count >= minute_limit:
        raise BookingLimited((minute + 1) * 60 - seconds)
    guard.minute_count += 1

    key = json.dumps([now.date().isoformat(), values], sort_keys=True)
    fingerprint = hashlib.sha256(key.encode()).hexdigest()
    existing = db.scalar(select(DiagnosisBooking.id).where(
        DiagnosisBooking.fingerprint == fingerprint
    ))
    if existing:
        # Retries consume request capacity, but never a second new-booking slot.
        db.commit()
        return existing

    if day > guard.day_window:
        start = datetime.fromtimestamp(day * 86400, tz=timezone.utc)
        # Include any current-day bookings accepted before the guard migration.
        guard.day_count = db.scalar(select(func.count()).select_from(DiagnosisBooking).where(
            DiagnosisBooking.created_at >= start,
            DiagnosisBooking.created_at < start + timedelta(days=1),
        ))
        guard.day_window = day
    if guard.day_count >= day_limit:
        # A daily-limit denial still consumes its reserved request capacity.
        db.commit()
        raise BookingLimited((day + 1) * 86400 - seconds)

    ticket = uuid4().hex
    db.add(DiagnosisBooking(id=ticket, fingerprint=fingerprint, created_at=now, **values))
    guard.day_count += 1
    # The booking and all increments commit together; failures cannot consume a
    # new-booking slot without creating its receipt.
    db.commit()
    return ticket
