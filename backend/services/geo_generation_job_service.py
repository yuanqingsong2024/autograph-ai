"""可信 GEO 生成任务编排服务。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypedDict

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import (
    GEOKnowledgeSnapshot,
    GEOQuestion,
    GEOQuestionSet,
)
from backend.repositories.geo_generation_repository import (
    GEOAssetRepository,
    GEOGenerationRepository,
    calculate_content_hash,
    calculate_request_hash,
)
from backend.schemas.geo_trusted import GenerationJobCreate


class GenerationJobValidationError(ValueError):
    """生成任务输入不满足快照和问题集约束。"""


class GeneratedAssetData(TypedDict, total=False):
    """生成服务写入资产版本的最小结构。"""

    title: str
    content: str
    structured_fields: dict[str, Any]
    quality_report: dict[str, Any]
    knowledge_snapshot_hash: str
    question_ids: list[int]
    metadata: dict[str, Any]


class GEOGenerationJobService:
    """校验生成输入、管理任务租约并原子落地生成结果。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = GEOGenerationRepository(db)
        self.asset_repository = GEOAssetRepository(db)

    def create_job(self, user_id: int, payload: GenerationJobCreate):
        """校验快照和冻结问题集后创建幂等任务。"""
        snapshot = self.db.query(GEOKnowledgeSnapshot).filter(
            GEOKnowledgeSnapshot.id == payload.knowledge_snapshot_id,
            GEOKnowledgeSnapshot.user_id == user_id,
            GEOKnowledgeSnapshot.campaign_id == payload.campaign_id,
        ).first()
        if snapshot is None:
            raise GenerationJobValidationError("知识快照不存在或不属于当前活动")
        members = snapshot.member_manifest.get("members", [])
        question_query = self.db.query(GEOQuestion).filter(
            GEOQuestion.id.in_(payload.question_ids),
            GEOQuestion.user_id == user_id,
        )
        questions = question_query.all()
        question_set_ids = {question.question_set_id for question in questions}
        if len(questions) != len(set(payload.question_ids)) or len(question_set_ids) != 1:
            raise GenerationJobValidationError("问题必须存在且属于同一问题集")
        question_set_id = next(iter(question_set_ids))
        question_set = self.db.query(GEOQuestionSet).filter(
            GEOQuestionSet.id == question_set_id,
            GEOQuestionSet.user_id == user_id,
            GEOQuestionSet.campaign_id == payload.campaign_id,
            GEOQuestionSet.status == "frozen",
        ).first()
        if question_set is None:
            raise GenerationJobValidationError("问题集必须是当前活动下的冻结问题集")
        if not members:
            raise GenerationJobValidationError("知识快照不能为空")
        request_hash = calculate_request_hash(
            payload.knowledge_snapshot_id,
            payload.question_ids,
            payload.generation_type,
            payload.input_params,
        )
        return self.repository.create_job(
            user_id,
            campaign_id=payload.campaign_id,
            knowledge_snapshot_id=payload.knowledge_snapshot_id,
            question_set_id=question_set_id,
            question_ids=payload.question_ids,
            generation_type=payload.generation_type,
            input_params=payload.input_params,
            request_hash=request_hash,
            status="queued",
            attempt_count=0,
        )

    def claim_job(
        self,
        user_id: int,
        job_id: int,
        lease_owner: str,
        lease_seconds: int = 300,
    ):
        """领取任务租约。"""
        return self.repository.claim_job(user_id, job_id, lease_owner, lease_seconds)

    def cancel_job(self, user_id: int, job_id: int):
        """取消任务。"""
        return self.repository.cancel_job(user_id, job_id)

    def lease_recovery(self, now: datetime | None = None) -> int:
        """恢复所有已过期的运行任务。"""
        return self.repository.recover_expired_leases(now)

    def complete_success(
        self,
        user_id: int,
        job_id: int,
        generated: GeneratedAssetData,
    ):
        """在一个数据库事务中创建资产、版本并完成任务。"""
        job = self.repository.get_job(user_id, job_id)
        if job is None:
            raise GenerationJobValidationError("生成任务不存在")
        # worker claim_job 用同步 UPDATE（synchronize_session=False），
        # 此处强制 refresh 拿到 running 状态，避免误判"只有运行中的任务可以完成"。
        self.db.refresh(job)
        if job.status != "running":
            raise GenerationJobValidationError("只有运行中的任务可以完成")
        snapshot = self.db.query(GEOKnowledgeSnapshot).filter(
            GEOKnowledgeSnapshot.id == job.knowledge_snapshot_id,
            GEOKnowledgeSnapshot.user_id == user_id,
        ).first()
        if snapshot is None:
            raise GenerationJobValidationError("生成任务快照不存在")
        title = generated["title"]
        structured_fields = generated.get("structured_fields", {})
        content_hash = calculate_content_hash(generated["content"], title, structured_fields)
        quality_report = dict(generated.get("quality_report", {}))
        quality_report.setdefault("schema_version", 1)
        quality_report["structured_fields"] = structured_fields
        metadata = generated.get("metadata")
        if metadata is not None:
            quality_report["generation_metadata"] = {
                "model_version": metadata.get("model_version"),
                "rule_version": metadata.get("rule_version"),
                "cost_summary": metadata.get("cost_summary", {}),
            }
        asset = self.asset_repository.create_asset(
            user_id,
            commit=False,
            campaign_id=job.campaign_id,
            title=title,
            status="draft",
        )
        version = self.asset_repository.create_version(
            user_id,
            asset.id,
            commit=False,
            knowledge_snapshot_id=snapshot.id,
            generation_job_id=job.id,
            title=title,
            content=generated["content"],
            content_hash=content_hash,
            knowledge_snapshot_hash=generated.get("knowledge_snapshot_hash", snapshot.snapshot_hash),
            question_ids=generated.get("question_ids", job.question_ids),
            quality_report=quality_report,
            approval_status="draft",
        )
        asset.current_version_id = version.id
        job.status = "succeeded"
        job.asset_id = asset.id
        job.asset_version_id = version.id
        job.completed_at = datetime.now(timezone.utc)
        job.lease_owner = None
        job.lease_expires_at = None
        self.db.commit()
        self.db.refresh(job)
        return job

    def fail_job(self, user_id: int, job_id: int, error_code: str, error_summary: str):
        """持久化任务失败。"""
        return self.repository.update_job_status(
            user_id,
            job_id,
            "failed",
            error_code=error_code,
            error_summary=error_summary,
            completed_at=datetime.now(timezone.utc),
            lease_owner=None,
            lease_expires_at=None,
        )
