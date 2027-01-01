"""公开诊断预约：只收集线索，不请求用户填写的站点。"""
from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.middleware.auth_middleware import require_admin
from backend.models.delivery_models import DiagnosisBooking
from backend.services.diagnosis_booking_guard import BookingGuardUnavailable, BookingLimited, save_booking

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
    try:
        ticket = save_booking(db, body.model_dump(mode="json"))
    except BookingLimited as exc:
        db.rollback()
        raise HTTPException(
            status_code=429, detail="预约入口暂时达到接收上限，请稍后重试",
            headers={"Retry-After": str(exc.retry_after), "Cache-Control": "no-store"},
        ) from None
    except (BookingGuardUnavailable, SQLAlchemyError):
        db.rollback()
        raise HTTPException(503, "暂时无法保存预约，请稍后重试") from None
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
