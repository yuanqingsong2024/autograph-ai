"""公开诊断预约：只收集线索，不请求用户填写的站点。"""
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.middleware.auth_middleware import require_admin
from backend.models.delivery_models import DiagnosisBooking

router = APIRouter(prefix="/api/v1/diagnosis", tags=["诊断预约"])


class Booking(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    website: HttpUrl
    brand: str = Field(min_length=1, max_length=150)
    question: str = Field(min_length=1, max_length=1000)
    email: str | None = Field(default=None, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    @field_validator("website")
    @classmethod
    def public_url(cls, value):
        if (value.username or value.password or value.query or value.fragment or
                not value.host or len(str(value)) > 500):
            raise ValueError("请使用不含账号、查询参数和片段的官网地址")
        return value


@router.post("/bookings")
def book(body: Booking, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    values = body.model_dump(mode="json")
    key = json.dumps([now.date().isoformat(), values], sort_keys=True)
    fingerprint = hashlib.sha256(key.encode()).hexdigest()
    ticket = uuid4().hex
    db.add(DiagnosisBooking(id=ticket, fingerprint=fingerprint, created_at=now, **values))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.query(DiagnosisBooking.id).filter_by(fingerprint=fingerprint).scalar()
        if not existing:
            raise HTTPException(503, "暂时无法保存预约")
        ticket = existing
    return {"success": True, "data": {"ticket": ticket}}


@router.get("/bookings")
def recent_bookings(res: Response, _: dict = Depends(require_admin), db: Session = Depends(get_db)):
    res.headers["Cache-Control"] = "private, no-store"
    fields = ("id", "website", "brand", "question", "email", "created_at")
    rows = db.query(*(getattr(DiagnosisBooking, key) for key in fields)).order_by(
        DiagnosisBooking.created_at.desc(), DiagnosisBooking.id.desc()
    ).limit(100)
    data = []
    for row in rows:
        lead = dict(row._mapping)
        # SQLite may return a naive value; booking timestamps are written in UTC.
        if lead["created_at"].tzinfo is None:
            lead["created_at"] = lead["created_at"].replace(tzinfo=timezone.utc)
        data.append(lead)
    return {"success": True, "data": data}
