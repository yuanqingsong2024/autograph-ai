"""可信 GEO 不可变审计日志仓储。"""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import GEOAuditLog

AuditValue = str | int | float | bool | None | list["AuditValue"] | dict[str, "AuditValue"]


class GEOAuditRepository:
    """创建和查询用户隔离的业务审计日志。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_audit_log(self, **fields: AuditValue) -> GEOAuditLog:
        log = GEOAuditLog(**fields)
        self.db.add(log)
        try:
            self.db.commit()
            self.db.refresh(log)
        except IntegrityError:
            self.db.rollback()
            existing = self.db.query(GEOAuditLog).filter(
                GEOAuditLog.user_id == fields["user_id"],
                GEOAuditLog.request_id == fields["request_id"],
                GEOAuditLog.action == fields["action"],
                GEOAuditLog.resource_type == fields["resource_type"],
                GEOAuditLog.resource_id == fields["resource_id"],
            ).first()
            if existing is None:
                raise
            return existing
        return log

    def list_audit_logs(
        self,
        user_id: int,
        *,
        resource_type: str | None = None,
        resource_id: int | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[GEOAuditLog]:
        query = self.db.query(GEOAuditLog).filter(GEOAuditLog.user_id == user_id)
        if resource_type is not None:
            query = query.filter(GEOAuditLog.resource_type == resource_type)
        if resource_id is not None:
            query = query.filter(GEOAuditLog.resource_id == resource_id)
        return query.order_by(GEOAuditLog.id.desc()).offset(offset).limit(limit).all()
