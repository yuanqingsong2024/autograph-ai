"""可信 GEO 生成任务编排服务。"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, TypedDict

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import (
    GEOCampaign,
    GEOContentAsset,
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

    def create_job(self, user_id: int, payload: GenerationJobCreate, *, commit=True):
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
        if commit and {"_delivery_batch", "_voice", "_rhythm", "longform", "depth", "_rules", "_history", "_priority", "_checkpoint", "_auto_retry", "_not_before"}.intersection(payload.input_params or {}):
            raise GenerationJobValidationError("批次参数仅由项目交付接口生成")
        return self.repository.create_job(
            user_id,
            campaign_id=payload.campaign_id,
            knowledge_snapshot_id=payload.knowledge_snapshot_id,
            question_set_id=question_set_id,
            question_ids=payload.question_ids,
            generation_type=payload.generation_type,
            input_params=payload.input_params,
            request_hash=request_hash,
            commit=commit,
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
        *, lease_owner: str | None = None,
    ):
        """在一个数据库事务中创建资产、版本并完成任务。"""
        job = self.repository.get_job(user_id, job_id)
        if job is None:
            raise GenerationJobValidationError("生成任务不存在")
        # 同一项目的草稿命名和版本落库串行；不在生成模型调用期间持锁。
        project = self.db.query(GEOCampaign).filter_by(id=job.campaign_id, user_id=user_id)
        if self.db.get_bind().dialect.name == "sqlite":
            project.update({GEOCampaign.updated_at: GEOCampaign.updated_at}, synchronize_session=False)
        project.with_entities(GEOCampaign.id).with_for_update().one()
        # worker claim_job 用同步 UPDATE（synchronize_session=False），
        # 此处强制 refresh 拿到 running 状态，避免误判"只有运行中的任务可以完成"。
        self.db.refresh(job, with_for_update=True)
        if job.status != "running" or (lease_owner is not None and lease_owner != job.lease_owner):
            raise GenerationJobValidationError("只有运行中的任务可以完成")
        snapshot = self.db.query(GEOKnowledgeSnapshot).filter(
            GEOKnowledgeSnapshot.id == job.knowledge_snapshot_id,
            GEOKnowledgeSnapshot.user_id == user_id,
        ).first()
        if snapshot is None:
            raise GenerationJobValidationError("生成任务快照不存在")
        base = generated["title"][:500]
        title = base
        existing = self.db.query(GEOContentAsset.id).filter_by(user_id=user_id, campaign_id=job.campaign_id)
        number = 0
        while existing.filter_by(title=title).first():
            number += 1
            suffix = f" · 任务 #{job.id}" + (f"-{number}" if number > 1 else "")
            title = base[:500 - len(suffix)] + suffix
        asset = self.asset_repository.create_asset(
            user_id, commit=False, campaign_id=job.campaign_id, title=title, status="draft",
        )
        structured_fields = generated.get("structured_fields", {})
        content_hash = calculate_content_hash(generated["content"], title, structured_fields)
        quality_report = dict(generated.get("quality_report", {}))
        quality_report.setdefault("schema_version", 1)
        quality_report["structured_fields"] = structured_fields
        metadata = generated.get("metadata")
        if metadata is not None:
            quality_report["generation_metadata"] = {
                **{k: metadata[k] for k in ("writing", "route", "edits") if metadata.get(k)},
                "model_version": metadata.get("model_version"),
                "rule_version": metadata.get("rule_version"),
                "cost_summary": metadata.get("cost_summary", {}),
            }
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
        from backend.services.geo_ballot import create
        ballot = create(metadata or {})
        job_report = dict(quality_report)
        previous = (job.quality_report or {}).get("_failed_usage")
        if previous and "generation_metadata" in job_report:
            from backend.services.geo_usage_history import combine
            meta = job_report["generation_metadata"]
            cost = meta["cost_summary"]
            meter = (meta.get("route") or {}).get("meter") or cost
            job_report["generation_metadata"] = dict(meta, cost_summary={**cost, **combine(previous, meter)})
        if ballot:
            job_report["_ballot"] = ballot
        job.quality_report = job_report
        job.asset_id = asset.id
        job.asset_version_id = version.id
        job.completed_at = datetime.now(UTC)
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
            completed_at=datetime.now(UTC),
            lease_owner=None,
            lease_expires_at=None,
        )
