"""Line-specific, advisory feedback, separate from acceptance and internal review."""

import time

from fastapi import HTTPException

from backend.models.geo_trusted_models import GEOClientAnnotation as Note
from backend.models.geo_trusted_models import GEOClientSeat, GEOHandoff


def view(row):
    return {
        k: getattr(row, k)
        for k in (
            "id",
            "item",
            "line",
            "quote",
            "message",
            "created",
            "answer",
            "answered",
        )
    }


def by_seat(db, seat):
    return db.query(Note).filter_by(seat_id=seat.id)


def for_owner(db, batch):
    rows = (
        db.query(Note, GEOClientSeat, GEOHandoff)
        .join(GEOClientSeat, GEOClientSeat.id == Note.seat_id)
        .join(GEOHandoff, GEOHandoff.id == GEOClientSeat.handoff_id)
        .filter(GEOHandoff.batch_id == batch.id)
        .order_by(Note.id.desc())
        .limit(100)
    )
    return [
        dict(
            view(n),
            ticket=t.id,
            seat=s.id,
            open=not n.answer
            and not s.revoked
            and s.role == "approver"
            and t.state == "pending"
            and t.expires > int(time.time()),
        )
        for n, s, t in rows
    ]


def add(db, seat, ticket, doc, body):
    if ticket.state != "pending":
        raise HTTPException(409, "本轮已提交验收意见")
    if body.item >= len(doc["items"]):
        raise HTTPException(422, "稿件编号无效")
    lines = doc["items"][body.item]["content"].split("\n")
    if body.line > len(lines) or not lines[body.line - 1].strip():
        raise HTTPException(422, "请选择有正文的行")
    notes = by_seat(db, seat)
    existing = notes.filter_by(
        item=body.item, line=body.line, message=body.message
    ).first()
    if existing:
        return view(existing)
    if notes.count() >= 30:
        raise HTTPException(422, "本轮每位验收人最多 30 条批注")
    row = Note(
        seat_id=seat.id,
        item=body.item,
        line=body.line,
        quote=lines[body.line - 1].strip()[:180],
        message=body.message,
        created=int(time.time()),
    )
    db.add(row)
    db.commit()
    return view(row)


def reply(db, batch, note_id, answer):
    from backend.models.geo_trusted_models import GEOClientRelease

    entry = (
        db.query(Note, GEOClientSeat, GEOHandoff)
        .join(GEOClientSeat, GEOClientSeat.id == Note.seat_id)
        .join(GEOHandoff, GEOHandoff.id == GEOClientSeat.handoff_id)
        .join(GEOClientRelease, GEOClientRelease.digest == GEOHandoff.digest)
        .filter(
            Note.id == note_id,
            GEOHandoff.batch_id == batch.id,
            GEOClientRelease.batch_id == batch.id,
            GEOClientSeat.revoked.is_(None),
            GEOClientSeat.role == "approver",
        )
        .with_for_update()
        .first()
    )
    if not entry:
        raise HTTPException(404, "本轮批注不可用")
    row, _, ticket = entry
    if ticket.state != "pending" or ticket.expires <= int(time.time()):
        raise HTTPException(409, "本轮已结束")
    if row.answer and row.answer != answer:
        raise HTTPException(409, "该批注已经回复，请刷新")
    if not row.answer:
        row.answer = answer
        row.answered = int(time.time())
        db.commit()
    return view(row)
