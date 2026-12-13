"""GEO 采样运行、结果与证据业务服务。"""

import hashlib
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from fastapi import Depends

from backend.core.database import get_db
from backend.models.geo_trusted_models import (
    GEOEvidenceAttachment,
    GEOQuestion,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.repositories.geo_sampling_repository import (
    GEOQuestionSetRepository,
    GEOSamplingRepository,
    GEOStateError,
    InvalidRunTransitionError,
    RunNotDeletableError,
    RunReferencedError,
)
from backend.schemas.geo_trusted import EvidenceAttachmentCreate, SamplingResultCreate, SamplingRunCreate


def get_geo_sampling_service(db: Session = Depends(get_db)) -> "GEOSamplingService":
    """FastAPI 依赖注入工厂。"""
    return GEOSamplingService(db)


class GEOSamplingService:
    """提供用户隔离的采样生命周期操作。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.question_sets = GEOQuestionSetRepository(db)
        self.repository = GEOSamplingRepository(db)

    def create_run(
        self,
        user_id: int,
        data: SamplingRunCreate,
        *,
        now: datetime | None = None,
    ) -> GEOSamplingRun:
        question_set = self.question_sets.get(user_id, data.question_set_id)
        if question_set is None or question_set.campaign_id != data.campaign_id:
            raise GEOStateError("问题集不存在")
        if question_set.status != "frozen" or not question_set.set_hash:
            raise InvalidRunTransitionError("只有冻结问题集可以创建采样运行")
        timestamp = now or datetime.now(timezone.utc)
        window_start = data.window_start or timestamp
        window_end = data.window_end or (window_start + timedelta(hours=1))
        if window_end <= window_start:
            raise GEOStateError("采样窗口无效")
        config_hash = self._hash_payload({"adapter_config_ref": data.adapter_config_ref})
        request_hash = self._hash_payload(
            {
                "campaign_id": data.campaign_id,
                "question_set_id": data.question_set_id,
                "set_hash": question_set.set_hash,
                "source_type": data.source_type,
                "adapter_config_ref": data.adapter_config_ref,
                "purpose": data.purpose,
                "window_start": window_start.isoformat(),
                "window_end": window_end.isoformat(),
            },
        )
        existing = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.request_hash == request_hash,
        ).first()
        if existing is not None:
            return existing
        return self.repository.create_run(
            GEOSamplingRun(
                user_id=user_id,
                campaign_id=data.campaign_id,
                question_set_id=data.question_set_id,
                question_set_version=question_set.version,
                set_hash=question_set.set_hash,
                source_type=data.source_type,
                provider=None,
                platform=None,
                model=None,
                sample_label=data.source_type,
                purpose=data.purpose,
                status="queued",
                window_start=window_start,
                window_end=window_end,
                config_hash=config_hash,
                request_hash=request_hash,
                config_snapshot={"schema_version": 1, "adapter_config_ref": data.adapter_config_ref},
                total_count=0,
                succeeded_count=0,
                failed_count=0,
                created_at=timestamp,
                updated_at=timestamp,
            ),
        )

    def claim_run(
        self,
        user_id: int,
        run_id: int,
        worker_id: str,
        lease_duration: timedelta,
        *,
        now: datetime | None = None,
    ) -> GEOSamplingRun | None:
        if lease_duration <= timedelta(0):
            raise GEOStateError("租约时长必须大于零")
        timestamp = now or datetime.now(timezone.utc)
        return self.repository.claim_run(user_id, run_id, worker_id, timestamp + lease_duration, timestamp)

    def update_run_status(
        self,
        user_id: int,
        run_id: int,
        status: str,
        *,
        now: datetime | None = None,
        error_code: str | None = None,
        error_summary: str | None = None,
        clear_errors: bool = False,
    ) -> GEOSamplingRun | None:
        return self.repository.update_run_status(
            user_id,
            run_id,
            status,
            now or datetime.now(timezone.utc),
            error_code=error_code,
            error_summary=error_summary,
            clear_errors=clear_errors,
        )

    def cancel_run(
        self,
        user_id: int,
        run_id: int,
        reason: str | None = None,
        *,
        now: datetime | None = None,
    ) -> GEOSamplingRun | None:
        return self.repository.cancel_run(user_id, run_id, reason, now or datetime.now(timezone.utc))

    def delete_run(self, user_id: int, run_id: int) -> bool:
        """删除终态采样运行（N13）。返回 False 表示运行不存在。

        抛 `RunNotDeletableError` / `RunReferencedError` 表示状态确实不允许删除，
        由路由层转成 409 + 可读原因。
        """
        run = self.repository.get_run(user_id, run_id)
        if run is None:
            return False
        self.repository.delete_run(user_id, run_id)
        return True

    def add_result(self, user_id: int, run_id: int, data: SamplingResultCreate) -> GEOSamplingResult:
        run = self.repository.get_run(user_id, run_id)
        if run is None:
            raise GEOStateError("采样运行不存在")
        question_row = self.db.query(GEOQuestion).filter(
            GEOQuestion.id == data.question_id,
            GEOQuestion.user_id == user_id,
            GEOQuestion.question_set_id == run.question_set_id,
        ).first()
        if question_row is None:
            raise GEOStateError("问题不属于该采样问题集")
        answer_hash = self._answer_hash(data.answer_text) if data.answer_text else None
        return self.repository.create_result(
            GEOSamplingResult(
                user_id=user_id,
                run_id=run_id,
                question_id=data.question_id,
                source_type=run.source_type,
                provider=run.provider,
                platform=run.platform,
                model=run.model,
                status=data.status,
                answer_text=data.answer_text,
                answer_hash=answer_hash,
                brand_mentioned=data.brand_mentioned,
                brand_rank=data.brand_rank,
                has_parseable_citation=data.has_parseable_citation,
                verified_fact_correct=data.verified_fact_correct,
                verified_fact_total=data.verified_fact_total,
                parser_version=data.parser_version,
                raw_metadata=data.raw_metadata,
                error_code=data.error_code,
                error_summary=data.error_summary,
                sampled_at=data.sampled_at,
            ),
        )

    def add_evidence(
        self,
        user_id: int,
        data: EvidenceAttachmentCreate,
        *,
        now: datetime | None = None,
    ) -> GEOEvidenceAttachment:
        run = self.repository.get_run(user_id, data.run_id)
        if run is None:
            raise GEOStateError("采样运行不存在")
        if data.result_id is not None:
            result = self.repository.get_result(user_id, data.result_id)
            if result is None or result.run_id != data.run_id:
                raise GEOStateError("采样结果不存在或不属于该运行")
        timestamp = now or datetime.now(timezone.utc)
        return self.repository.create_evidence(
            GEOEvidenceAttachment(
                user_id=user_id,
                run_id=data.run_id,
                result_id=data.result_id,
                evidence_type=data.evidence_type,
                storage_key=data.storage_key,
                content_hash=hashlib.sha256(data.content).hexdigest(),
                size_bytes=len(data.content),
                mime_type=data.mime_type,
                encryption_key_ref=data.encryption_key_ref,
                retention_until=data.retention_until,
                metadata_json=data.metadata_json,
                created_by=user_id,
                created_at=timestamp,
            ),
        )

    def lease_recovery(
        self,
        user_id: int,
        run_id: int,
        worker_id: str,
        lease_duration: timedelta,
        *,
        now: datetime | None = None,
    ) -> GEOSamplingRun | None:
        if lease_duration <= timedelta(0):
            raise GEOStateError("租约时长必须大于零")
        timestamp = now or datetime.now(timezone.utc)
        return self.repository.reclaim_run(user_id, run_id, worker_id, timestamp + lease_duration, timestamp)

    def is_valid_result(self, user_id: int, result_id: int) -> bool:
        result = self.repository.get_result(user_id, result_id)
        if result is None or result.status != "succeeded" or not result.answer_text or not result.answer_text.strip():
            return False
        return bool(result.evidence)

    @staticmethod
    def _hash_payload(payload: dict[str, str | int]) -> str:
        return hashlib.sha256(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"),
        ).hexdigest()

    @staticmethod
    def _answer_hash(answer_text: str) -> str:
        return hashlib.sha256(answer_text.strip().encode("utf-8")).hexdigest()
