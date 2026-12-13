"""GEO 问题集业务服务。"""

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from fastapi import Depends

from backend.core.database import get_db
from backend.models.geo_trusted_models import GEOBrandProfile, GEOCampaign, GEOQuestion, GEOQuestionSet
from backend.repositories.geo_sampling_repository import (
    GEOQuestionSetRepository,
    GEOStateError,
    QuestionSetHashConflictError,
    QuestionSetImmutableError,
)
from backend.schemas.geo_trusted import QuestionCreate, QuestionPatch, QuestionSetCreate


def get_geo_question_service(db: Session = Depends(get_db)) -> "GEOQuestionService":
    """FastAPI 依赖注入工厂。"""
    return GEOQuestionService(db)


class GEOQuestionService:
    """提供用户隔离的问题集编辑和冻结能力。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = GEOQuestionSetRepository(db)

    def create_question_set(
        self,
        user_id: int,
        campaign_id: int,
        brand_profile_id: int,
        data: QuestionSetCreate,
    ) -> GEOQuestionSet:
        campaign = self.db.query(GEOCampaign).filter(
            GEOCampaign.id == campaign_id,
            GEOCampaign.user_id == user_id,
            GEOCampaign.brand_profile_id == brand_profile_id,
        ).first()
        brand_profile = self.db.query(GEOBrandProfile).filter(
            GEOBrandProfile.id == brand_profile_id,
            GEOBrandProfile.user_id == user_id,
        ).first()
        if campaign is None or brand_profile is None:
            raise GEOStateError("活动或品牌不存在")
        return self.repository.create(
            user_id,
            campaign_id,
            brand_profile_id,
            data.name,
            data.locale,
        )

    def list_question_sets(
        self,
        user_id: int,
        *,
        campaign_id: int | None = None,
        brand_profile_id: int | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[GEOQuestionSet], int]:
        return self.repository.list(
            user_id,
            campaign_id=campaign_id,
            brand_profile_id=brand_profile_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def get_question_set_detail(self, user_id: int, set_id: int) -> GEOQuestionSet | None:
        return self.repository.get(user_id, set_id)

    def add_question(self, user_id: int, set_id: int, data: QuestionCreate) -> GEOQuestion:
        question_set = self.repository.get(user_id, set_id)
        if question_set is None:
            raise GEOStateError("问题集不存在")
        if question_set.status != "draft":
            raise QuestionSetImmutableError(f"问题集状态 {question_set.status} 不可编辑")
        text = data.text.strip()
        question = GEOQuestion(
            user_id=user_id,
            question_set_id=set_id,
            position=data.position,
            question_text=text,
            question_hash=self._question_hash(text),
            locale=data.locale,
            intent=data.intent,
            target_entity=data.target_entity,
            is_active=True,
        )
        return self.repository.add_question(user_id, set_id, question)

    def update_question(self, user_id: int, question_id: int, data: QuestionPatch) -> GEOQuestion | None:
        values = data.model_dump(exclude_unset=True)
        if "text" in values:
            text = str(values.pop("text")).strip()
            values["question_text"] = text
            values["question_hash"] = self._question_hash(text)
        return self.repository.update_question(user_id, question_id, values)

    def reorder_questions(self, user_id: int, set_id: int, question_ids: list[int]) -> list[GEOQuestion]:
        return self.repository.reorder_questions(user_id, set_id, question_ids)

    def freeze_question_set(
        self,
        user_id: int,
        set_id: int,
        *,
        frozen_at: datetime | None = None,
    ) -> GEOQuestionSet | None:
        question_set = self.repository.get(user_id, set_id)
        if question_set is None:
            return None
        if question_set.status == "frozen":
            return question_set
        if question_set.status != "draft":
            raise QuestionSetImmutableError(f"问题集状态 {question_set.status} 不允许冻结")
        active_questions = [question for question in question_set.questions if question.is_active]
        if not active_questions:
            raise GEOStateError("空问题集不能冻结")
        canonical = {
            "locale": question_set.locale,
            "questions": [question.question_hash for question in active_questions],
        }
        set_hash = hashlib.sha256(
            json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"),
        ).hexdigest()
        return self.repository.freeze(
            user_id,
            set_id,
            set_hash,
            user_id,
            frozen_at or datetime.now(timezone.utc),
        )

    def archive_question_set(self, user_id: int, set_id: int) -> GEOQuestionSet | None:
        return self.repository.update_status(user_id, set_id, "archived")

    def delete_draft_question_set(self, user_id: int, set_id: int) -> bool:
        """硬删草稿问题集（C-G2：草稿的「删除」必须真的能删）。

        ⚠️ 只允许 draft：frozen 集可能被采样运行/生成任务/监测计划引用
        （那些表对 geo_question_sets 都是 ondelete="RESTRICT"，硬删会被 DB 拒绝），
        所以 frozen 走归档；archived 无操作意义，直接拒绝，避免「点了没反应」。

        返回 True = 已删除；False = 问题集不存在（不属于当前用户）。
        状态不允许时抛 QuestionSetImmutableError（路由转 409，不谎报成功）。
        """
        question_set = self.repository.get(user_id, set_id)
        if question_set is None:
            return False
        if question_set.status != "draft":
            raise QuestionSetImmutableError(
                f"问题集状态 {question_set.status} 不允许删除；已冻结问题集请使用归档",
            )
        self.repository.delete_with_questions(user_id, set_id)
        return True

    @staticmethod
    def _question_hash(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
