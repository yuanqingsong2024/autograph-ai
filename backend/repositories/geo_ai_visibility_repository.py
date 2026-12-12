"""AI 可见度追踪（AI Visibility）持久化仓储。

职责：追踪器 / prompt / 观测 / 来源的查询与写入，以及 F-07 调度领取。
用户隔离：所有查询一律带 user_id 过滤（跨用户 404 由路由层通过 not_found 处理）。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import (
    GEOAIObservation,
    GEOAISource,
    GEOAITracker,
    GEOAITrackerPrompt,
)

# 领取租约默认时长（与 geo_monitoring_worker 同策略）
DEFAULT_LEASE_SECONDS = 300


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class GeoAIVisibilityRepository:
    """用户隔离的 AI Visibility 仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # 追踪器
    # ------------------------------------------------------------------

    def get_tracker(self, user_id: int, tracker_id: int) -> GEOAITracker | None:
        return (
            self.db.query(GEOAITracker)
            .filter(GEOAITracker.id == tracker_id, GEOAITracker.user_id == user_id)
            .first()
        )

    def get_tracker_by_name(self, user_id: int, campaign_id: int, name: str) -> GEOAITracker | None:
        return (
            self.db.query(GEOAITracker)
            .filter(
                GEOAITracker.user_id == user_id,
                GEOAITracker.campaign_id == campaign_id,
                GEOAITracker.name == name,
            )
            .first()
        )

    def count_trackers(self, user_id: int, *, campaign_id: int | None = None) -> int:
        """统计追踪器条数（N1：Dashboard 追踪总数与列表 total 的唯一同源）。"""
        query = self.db.query(GEOAITracker).filter(GEOAITracker.user_id == user_id)
        if campaign_id is not None:
            query = query.filter(GEOAITracker.campaign_id == campaign_id)
        return query.count()

    def list_trackers(
        self,
        user_id: int,
        *,
        campaign_id: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[GEOAITracker], int]:
        query = self.db.query(GEOAITracker).filter(GEOAITracker.user_id == user_id)
        if campaign_id is not None:
            query = query.filter(GEOAITracker.campaign_id == campaign_id)
        # N1：total 必须与 count_trackers 同一口径（Dashboard 与列表共用同一函数）
        total = self.count_trackers(user_id, campaign_id=campaign_id)
        items = query.order_by(GEOAITracker.created_at.desc()).offset(offset).limit(limit).all()
        return items, total

    def create_tracker(self, tracker: GEOAITracker) -> GEOAITracker:
        self.db.add(tracker)
        self.db.commit()
        self.db.refresh(tracker)
        return tracker

    def save_tracker(self, tracker: GEOAITracker) -> GEOAITracker:
        self.db.add(tracker)
        self.db.commit()
        self.db.refresh(tracker)
        return tracker

    # ------------------------------------------------------------------
    # prompts
    # ------------------------------------------------------------------

    def list_prompts(
        self,
        user_id: int,
        tracker_id: int,
        *,
        include_inactive: bool = False,
    ) -> list[GEOAITrackerPrompt]:
        query = self.db.query(GEOAITrackerPrompt).filter(
            GEOAITrackerPrompt.user_id == user_id,
            GEOAITrackerPrompt.tracker_id == tracker_id,
        )
        if not include_inactive:
            query = query.filter(
                GEOAITrackerPrompt.paused.is_(False),
                GEOAITrackerPrompt.archived.is_(False),
            )
        return query.order_by(GEOAITrackerPrompt.id.asc()).all()

    def get_prompt(
        self, user_id: int, tracker_id: int, question_id: int
    ) -> GEOAITrackerPrompt | None:
        return (
            self.db.query(GEOAITrackerPrompt)
            .filter(
                GEOAITrackerPrompt.user_id == user_id,
                GEOAITrackerPrompt.tracker_id == tracker_id,
                GEOAITrackerPrompt.question_id == question_id,
            )
            .first()
        )

    def add_prompts(self, prompts: list[GEOAITrackerPrompt]) -> None:
        if prompts:
            self.db.add_all(prompts)
            self.db.commit()

    def save_prompt(self, prompt: GEOAITrackerPrompt) -> None:
        self.db.add(prompt)
        self.db.commit()

    # ------------------------------------------------------------------
    # 观测行
    # ------------------------------------------------------------------

    def get_observation(self, user_id: int, observation_id: int) -> GEOAIObservation | None:
        return (
            self.db.query(GEOAIObservation)
            .filter(
                GEOAIObservation.id == observation_id,
                GEOAIObservation.user_id == user_id,
            )
            .first()
        )

    def list_observations(
        self,
        user_id: int,
        run_id: int,
        *,
        status: str | None = None,
    ) -> list[GEOAIObservation]:
        query = self.db.query(GEOAIObservation).filter(
            GEOAIObservation.user_id == user_id,
            GEOAIObservation.run_id == run_id,
        )
        if status is not None:
            query = query.filter(GEOAIObservation.status == status)
        return query.order_by(GEOAIObservation.id.asc()).all()

    def add_observations(self, observations: list[GEOAIObservation]) -> None:
        if observations:
            self.db.add_all(observations)
            self.db.commit()

    def save_observation(self, observation: GEOAIObservation) -> None:
        self.db.add(observation)
        self.db.commit()
        self.db.refresh(observation)

    # ------------------------------------------------------------------
    # 来源
    # ------------------------------------------------------------------

    def list_sources(
        self,
        user_id: int,
        run_id: int,
        *,
        ownership: str | None = None,
    ) -> list[GEOAISource]:
        query = self.db.query(GEOAISource).filter(
            GEOAISource.user_id == user_id,
            GEOAISource.run_id == run_id,
        )
        if ownership is not None and ownership in ("own", "competitor", "other"):
            query = query.filter(GEOAISource.ownership == ownership)
        return query.order_by(GEOAISource.id.asc()).all()

    def add_sources(self, sources: list[GEOAISource]) -> None:
        if sources:
            self.db.add_all(sources)
            self.db.commit()

    # ------------------------------------------------------------------
    # F-07 调度领取（enabled=false 不被领取）
    # ------------------------------------------------------------------

    def claim_due_tracker(
        self,
        lease_owner: str,
        now: datetime | None = None,
        lease_seconds: int = DEFAULT_LEASE_SECONDS,
    ) -> GEOAITracker | None:
        """领取一个到期且启用的追踪器（租约写入 = next_run_at 后移）。

        候选过滤（对齐架构方案 §8）：
        - enabled == True（**enabled=false 不被领取**）
        - next_run_at <= now
        排序取最早；原子更新，更新数 != 1 视为已被他人领取。
        """
        if not lease_owner:
            raise ValueError("领取追踪器需要租约所有者")
        current = _as_utc(now or datetime.now(timezone.utc))
        candidate = (
            self.db.query(GEOAITracker)
            .filter(
                GEOAITracker.enabled.is_(True),
                GEOAITracker.next_run_at.isnot(None),
                GEOAITracker.next_run_at <= current,
            )
            .order_by(GEOAITracker.next_run_at, GEOAITracker.id)
            .first()
        )
        if candidate is None:
            return None
        updated = (
            self.db.query(GEOAITracker)
            .filter(
                GEOAITracker.id == candidate.id,
                GEOAITracker.enabled.is_(True),
                GEOAITracker.next_run_at.isnot(None),
                GEOAITracker.next_run_at <= current,
            )
            .update(
                {
                    "next_run_at": current + timedelta(seconds=lease_seconds),
                    "updated_at": current,
                },
                synchronize_session=False,
            )
        )
        self.db.commit()
        if updated != 1:
            return None
        return self.get_tracker(candidate.user_id, candidate.id)