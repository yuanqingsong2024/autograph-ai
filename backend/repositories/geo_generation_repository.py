"""可信 GEO 生成任务仓储。"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import ClassVar

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import GEOGenerationJob
from backend.repositories.geo_asset_repository import (
    GEOAssetRepository,
    InvalidAssetTransitionError,
    VersionImmutableError,
)


class GenerationRepositoryError(RuntimeError):
    """GEO 生成仓储错误。"""


class InvalidGenerationTransitionError(GenerationRepositoryError):
    """生成任务状态迁移不合法。"""


class GenerationIdempotencyConflictError(GenerationRepositoryError):
    """请求哈希已被其他请求占用。"""


def calculate_request_hash(
    snapshot_id: int,
    question_ids: list[int],
    generation_type: str,
    input_params: dict[str, object] | None,
) -> str:
    """按稳定 JSON 计算生成请求哈希。"""
    canonical = {
        "snapshot_id": snapshot_id,
        "question_ids": question_ids,
        "generation_type": generation_type,
        "params": input_params or {},
    }
    payload = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def calculate_content_hash(content: str, title: str, structured_fields: dict[str, object] | None) -> str:
    """按正文、标题和结构化字段计算资产内容哈希。"""
    canonical = {
        "content": content,
        "title": title,
        "structured_fields": structured_fields or {},
    }
    payload = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def ready_at(now):
    """Apply the same admission time to queue selection and atomic claim."""
    return func.coalesce(GEOGenerationJob.input_params["_not_before"].as_integer(), 0) <= int(now.timestamp())


class GEOGenerationRepository:
    """生成任务的持久化、状态迁移和租约领取。"""

    transitions: ClassVar[dict[str, set[str]]] = {
        "queued": {"running", "cancelled"},
        "running": {"succeeded", "failed", "cancelled", "needs_user_action", "queued"},
        "succeeded": set(),
        "failed": {"queued"},
        "cancelled": set(),
        "needs_user_action": {"queued", "cancelled"},
    }

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_job(self, user_id: int, *, commit=True, **fields: object) -> GEOGenerationJob:
        """创建或复用相同请求哈希的生成任务。"""
        request_hash = str(fields["request_hash"])
        existing = self.db.query(GEOGenerationJob).filter(
            GEOGenerationJob.user_id == user_id,
            GEOGenerationJob.request_hash == request_hash,
        ).first()
        if existing is not None:
            expected = {key: value for key, value in fields.items() if key != "request_hash"}
            if any(getattr(existing, key) != value for key, value in expected.items()):
                raise GenerationIdempotencyConflictError("请求哈希对应的任务内容不一致")
            return existing
        job = GEOGenerationJob(user_id=user_id, **fields)
        self.db.add(job)
        if not commit:
            self.db.flush()
            return job
        try:
            self.db.commit()
            self.db.refresh(job)
        except IntegrityError as exc:
            self.db.rollback()
            existing = self.get_job(user_id, request_hash=request_hash)
            if existing is not None:
                return existing
            raise GenerationRepositoryError("生成任务创建失败") from exc
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return job

    def get_job(
        self,
        user_id: int,
        job_id: int | None = None,
        *,
        request_hash: str | None = None,
    ) -> GEOGenerationJob | None:
        """按任务 ID 或请求哈希查询用户任务。"""
        query = self.db.query(GEOGenerationJob).filter(GEOGenerationJob.user_id == user_id)
        if job_id is not None:
            query = query.filter(GEOGenerationJob.id == job_id)
        if request_hash is not None:
            query = query.filter(GEOGenerationJob.request_hash == request_hash)
        return query.first()

    def list_jobs(
        self,
        user_id: int,
        *,
        campaign_id: int | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[GEOGenerationJob]:
        """列出用户生成任务。"""
        query = self.db.query(GEOGenerationJob).filter(GEOGenerationJob.user_id == user_id)
        if campaign_id is not None:
            query = query.filter(GEOGenerationJob.campaign_id == campaign_id)
        if status is not None:
            query = query.filter(GEOGenerationJob.status == status)
        return query.order_by(GEOGenerationJob.id.desc()).offset(offset).limit(limit).all()

    def update_job_status(
        self,
        user_id: int,
        job_id: int,
        status: str,
        **fields: object,
    ) -> GEOGenerationJob | None:
        """按状态机更新任务状态。"""
        job = self.get_job(user_id, job_id)
        if job is None:
            return None
        # expire_on_commit=False 会话下同步 UPDATE 不刷新 identity map，
        # 强制 refresh 拿到 DB 最新状态，避免按 stale 状态误判非法迁移。
        self.db.refresh(job)
        if status != job.status and status not in self.transitions.get(job.status, set()):
            raise InvalidGenerationTransitionError(f"任务不能从 {job.status} 转换为 {status}")
        job.status = status
        for key, value in fields.items():
            if hasattr(job, key):
                setattr(job, key, value)
        self.db.commit()
        self.db.refresh(job)
        return job

    def claim_job(
        self,
        user_id: int,
        job_id: int,
        lease_owner: str,
        lease_seconds: int = 300,
        now: datetime | None = None,
    ) -> GEOGenerationJob | None:
        """领取排队任务或租约已过期的运行任务。"""
        current = (now or datetime.now(UTC)).astimezone(UTC)
        expires = current + timedelta(seconds=lease_seconds)
        updated = self.db.query(GEOGenerationJob).filter(
            GEOGenerationJob.id == job_id,
            GEOGenerationJob.user_id == user_id,
            GEOGenerationJob.status.in_(["queued", "running"]),
            ready_at(current),
            or_(GEOGenerationJob.lease_expires_at.is_(None), GEOGenerationJob.lease_expires_at <= current),
        ).update(
            {
                "status": "running",
                "lease_owner": lease_owner,
                "lease_expires_at": expires,
                "attempt_count": GEOGenerationJob.attempt_count + 1,
                "started_at": current,
                "completed_at": None,
                "error_code": None,
                "error_summary": None,
            },
            synchronize_session=False,
        )
        self.db.commit()
        return self.get_job(user_id, job_id) if updated == 1 else None

    def cancel_job(self, user_id: int, job_id: int) -> GEOGenerationJob | None:
        """取消尚未完成的生成任务。"""
        return self.update_job_status(user_id, job_id, "cancelled", lease_owner=None, lease_expires_at=None)

    def recover_expired_leases(self, now: datetime | None = None) -> int:
        """将过期运行任务重新放回队列。"""
        current = (now or datetime.now(UTC)).astimezone(UTC)
        count = self.db.query(GEOGenerationJob).filter(
            GEOGenerationJob.status == "running",
            GEOGenerationJob.lease_expires_at.is_not(None),
            GEOGenerationJob.lease_expires_at <= current,
        ).update(
            {"status": "queued", "lease_owner": None, "lease_expires_at": None},
            synchronize_session=False,
        )
        self.db.commit()
        return count


__all__ = [
    "GEOAssetRepository",
    "GEOGenerationRepository",
    "GenerationIdempotencyConflictError",
    "GenerationRepositoryError",
    "InvalidAssetTransitionError",
    "InvalidGenerationTransitionError",
    "VersionImmutableError",
    "calculate_content_hash",
    "calculate_request_hash",
]
