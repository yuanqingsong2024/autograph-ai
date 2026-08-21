"""GEO 问题集与问题持久化仓储。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from backend.models.geo_trusted_models import GEOQuestion, GEOQuestionSet


class GEOStateError(ValueError):
    """GEO 聚合状态不允许执行目标操作。"""


class QuestionSetImmutableError(GEOStateError):
    """问题集已经冻结或归档。"""


class GEOQuestionSetRepository:
    """用户隔离的问题集与问题仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _commit(self, instance):
        try:
            self.db.commit()
            self.db.refresh(instance)
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return instance

    def create(
        self,
        user_id: int,
        campaign_id: int,
        brand_profile_id: int,
        name: str,
        locale: str,
    ) -> GEOQuestionSet:
        latest_version = self.db.query(func.max(GEOQuestionSet.version)).filter(
            GEOQuestionSet.user_id == user_id,
            GEOQuestionSet.campaign_id == campaign_id,
        ).scalar()
        question_set = GEOQuestionSet(
            user_id=user_id,
            campaign_id=campaign_id,
            brand_profile_id=brand_profile_id,
            name=name,
            locale=locale,
            version=(latest_version or 0) + 1,
            status="draft",
        )
        self.db.add(question_set)
        return self._commit(question_set)

    def list(
        self,
        user_id: int,
        *,
        campaign_id: int | None = None,
        brand_profile_id: int | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[GEOQuestionSet], int]:
        query = self.db.query(GEOQuestionSet).filter(GEOQuestionSet.user_id == user_id)
        if campaign_id is not None:
            query = query.filter(GEOQuestionSet.campaign_id == campaign_id)
        if brand_profile_id is not None:
            query = query.filter(GEOQuestionSet.brand_profile_id == brand_profile_id)
        if status is not None:
            query = query.filter(GEOQuestionSet.status == status)
        total = query.count()
        items = query.order_by(GEOQuestionSet.version.desc()).offset(offset).limit(limit).all()
        return items, total

    def get(self, user_id: int, set_id: int) -> GEOQuestionSet | None:
        question_set = self.db.query(GEOQuestionSet).options(
            selectinload(GEOQuestionSet.questions),
        ).populate_existing().filter(GEOQuestionSet.id == set_id, GEOQuestionSet.user_id == user_id).first()
        if question_set is not None:
            question_set.questions.sort(key=lambda question: question.position)
        return question_set

    def update_status(self, user_id: int, set_id: int, status: str) -> GEOQuestionSet | None:
        if status != "archived":
            raise QuestionSetImmutableError(f"不允许将问题集迁移到 {status}")
        changed = self.db.query(GEOQuestionSet).filter(
            GEOQuestionSet.id == set_id,
            GEOQuestionSet.user_id == user_id,
            GEOQuestionSet.status == "frozen",
        ).update({"status": status}, synchronize_session=False)
        if changed == 0:
            self.db.rollback()
            found = self.get(user_id, set_id)
            if found is None:
                return None
            raise QuestionSetImmutableError(f"问题集不能从 {found.status} 迁移到 {status}")
        self.db.commit()
        self.db.expire_all()
        return self.get(user_id, set_id)

    def freeze(
        self,
        user_id: int,
        set_id: int,
        set_hash: str,
        frozen_by: int,
        frozen_at: datetime,
    ) -> GEOQuestionSet | None:
        changed = self.db.query(GEOQuestionSet).filter(
            GEOQuestionSet.id == set_id,
            GEOQuestionSet.user_id == user_id,
            GEOQuestionSet.status == "draft",
        ).update(
            {"status": "frozen", "set_hash": set_hash, "frozen_by": frozen_by, "frozen_at": frozen_at},
            synchronize_session=False,
        )
        if changed == 0:
            self.db.rollback()
            found = self.get(user_id, set_id)
            if found is None:
                return None
            if found.status == "frozen" and found.set_hash == set_hash:
                return found
            raise QuestionSetImmutableError(f"问题集状态 {found.status} 不允许冻结")
        self.db.commit()
        self.db.expire_all()
        return self.get(user_id, set_id)

    def add_question(self, user_id: int, set_id: int, question: GEOQuestion) -> GEOQuestion:
        self._require_draft(user_id, set_id)
        if question.user_id != user_id or question.question_set_id != set_id:
            raise GEOStateError("问题归属与问题集不一致")
        questions = self.db.query(GEOQuestion).filter(
            GEOQuestion.user_id == user_id,
            GEOQuestion.question_set_id == set_id,
        ).order_by(GEOQuestion.position).all()
        if question.position > len(questions) + 1:
            raise GEOStateError("问题位置超出问题集范围")
        if question.position <= len(questions):
            offset = len(questions) + max(item.position for item in questions)
            for index, item in enumerate(questions, start=1):
                item.position = offset + index
            try:
                self.db.flush()
                self.db.add(question)
                self.db.flush()
            except SQLAlchemyError:
                self.db.rollback()
                raise
            questions.insert(question.position - 1, question)
            for index, item in enumerate(questions, start=1):
                item.position = index
        else:
            self.db.add(question)
        return self._commit(question)

    def update_question(self, user_id: int, question_id: int, values: dict[str, str | int | bool | None]) -> GEOQuestion | None:
        question = self.db.query(GEOQuestion).filter(
            GEOQuestion.id == question_id,
            GEOQuestion.user_id == user_id,
        ).first()
        if question is None:
            return None
        self._require_draft(user_id, question.question_set_id)
        mutable_fields = {
            "question_text", "question_hash", "locale", "intent", "target_entity", "position", "is_active",
        }
        for key, value in values.items():
            if key not in mutable_fields:
                raise GEOStateError(f"问题字段 {key} 不允许修改")
        position = values.pop("position", None)
        if position is not None and position != question.position:
            questions = self.db.query(GEOQuestion).filter(
                GEOQuestion.user_id == user_id,
                GEOQuestion.question_set_id == question.question_set_id,
            ).order_by(GEOQuestion.position).all()
            if position < 1 or position > len(questions):
                raise GEOStateError("问题位置超出问题集范围")
            ordered_ids = [item.id for item in questions if item.id != question_id]
            ordered_ids.insert(position - 1, question_id)
            self._apply_order(questions, ordered_ids)
        for key, value in values.items():
            setattr(question, key, value)
        return self._commit(question)

    def reorder_questions(self, user_id: int, set_id: int, question_ids: list[int]) -> list[GEOQuestion]:
        self._require_draft(user_id, set_id)
        questions = self.db.query(GEOQuestion).filter(
            GEOQuestion.user_id == user_id,
            GEOQuestion.question_set_id == set_id,
        ).order_by(GEOQuestion.position).all()
        if len(question_ids) != len(questions) or set(question_ids) != {question.id for question in questions}:
            raise GEOStateError("排序必须包含问题集内的全部问题且不得重复")
        try:
            self._apply_order(questions, question_ids)
            self.db.commit()
        except SQLAlchemyError:
            self.db.rollback()
            raise
        by_id = {question.id: question for question in questions}
        return [by_id[question_id] for question_id in question_ids]

    def _apply_order(self, questions: list[GEOQuestion], question_ids: list[int]) -> None:
        by_id = {question.id: question for question in questions}
        offset = len(questions) + max((question.position for question in questions), default=0)
        for index, question_id in enumerate(question_ids, start=1):
            by_id[question_id].position = offset + index
        self.db.flush()
        for index, question_id in enumerate(question_ids, start=1):
            by_id[question_id].position = index

    def _require_draft(self, user_id: int, set_id: int) -> GEOQuestionSet:
        question_set = self.db.query(GEOQuestionSet).filter(
            GEOQuestionSet.id == set_id,
            GEOQuestionSet.user_id == user_id,
        ).first()
        if question_set is None:
            raise GEOStateError("问题集不存在")
        if question_set.status != "draft":
            raise QuestionSetImmutableError(f"问题集状态 {question_set.status} 不可编辑")
        return question_set
