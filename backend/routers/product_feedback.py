"""Collect deliberate comments, never automatic URLs, screenshots or account details."""
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user, require_admin
from backend.models.delivery_models import ProductFeedback

router = APIRouter(prefix="/api/v1/user/feedback")


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    request_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{8,64}$")
    source: Literal["preferences", "not_found", "generation"]
    message: str = Field(default="", max_length=1000)
    rating: int | None = Field(default=None, ge=1, le=5, strict=True)

    @model_validator(mode="after")
    def meaningful(self):
        if not self.message and self.rating is None:
            raise ValueError("请填写意见或评分")
        return self


@router.post("", status_code=201)
def submit(body: Submission, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    row = ProductFeedback(user_id=user["id"], created_at=datetime.now(timezone.utc), **body.model_dump())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        row = db.query(ProductFeedback).filter_by(user_id=user["id"], request_id=body.request_id).first()
        if row is None:
            raise
        if (row.message, row.source, row.rating) != (body.message, body.source, body.rating):
            raise HTTPException(409, "此编号已提交其他反馈")
    return {"success": True, "data": {"id": row.id}}


@router.get("")
def inbox(before: int | None = Query(None, gt=0), admin: dict = Depends(require_admin),
          db: Session = Depends(get_db)):
    query = db.query(ProductFeedback)
    if before is not None:
        query = query.filter(ProductFeedback.id < before)
    rows = query.order_by(ProductFeedback.id.desc()).limit(50)
    return {"success": True, "data": [
        dict(id=r.id, source=r.source, message=r.message, rating=r.rating, created_at=r.created_at)
        for r in rows
    ]}
