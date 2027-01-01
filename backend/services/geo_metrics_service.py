"""可信 GEO 五指标计算服务。"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import TypedDict

from sqlalchemy.orm import Session, joinedload

from backend.models.geo_trusted_models import GEOSamplingResult, GEOSamplingRun
from backend.schemas.geo_trusted import GEOMetricsResponse, MetricValue


class MetricsFilters(TypedDict, total=False):
    """指标查询的来源和时间过滤条件。"""

    source_type: str
    provider: str
    platform: str
    model: str
    window_start: datetime
    window_end: datetime


class GEOComparisonIncompatible(RuntimeError):
    """两个采样运行无法进行可信跨期比较。"""

    error_code = "GEO_COMPARISON_INCOMPATIBLE"


class GEOMetricsService:
    """从不可变采样结果计算分层指标和跨期增量。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _get_run(self, user_id: int, run_id: int) -> GEOSamplingRun:
        run = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == run_id,
            GEOSamplingRun.user_id == user_id,
        ).first()
        if run is None:
            raise GEOComparisonIncompatible("采样运行不存在")
        return run

    @staticmethod
    def _matches(result: GEOSamplingResult, filters: MetricsFilters) -> bool:
        for field in ("source_type", "provider", "platform", "model"):
            expected = filters.get(field)
            if expected is not None and getattr(result, field) != expected:
                return False
        sampled_at = GEOMetricsService._as_utc(result.sampled_at)
        start = filters.get("window_start")
        end = filters.get("window_end")
        if start is not None and sampled_at < GEOMetricsService._as_utc(start):
            return False
        return not (end is not None and sampled_at >= GEOMetricsService._as_utc(end))

    @staticmethod
    def _as_utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @staticmethod
    def _evidence_complete(result: GEOSamplingResult) -> bool:
        metadata = result.raw_metadata
        if isinstance(metadata, Mapping) and isinstance(metadata.get("evidence_complete"), bool):
            return bool(metadata["evidence_complete"])
        evidence = getattr(result, "evidence", None)
        return bool(evidence)

    @classmethod
    def _is_valid(cls, result: GEOSamplingResult) -> bool:
        return (
            result.status == "succeeded"
            and bool(result.parser_version)
            and bool(result.answer_text)
            and cls._evidence_complete(result)
            and not bool(getattr(result, "cancelled_at", None))
        )

    @staticmethod
    def _value(numerator: int, denominator: int, excluded: int, value: float | None = None) -> MetricValue:
        if denominator == 0:
            return MetricValue(value=None, measured=False, numerator=0, denominator=0, excluded=excluded)
        return MetricValue(
            value=value if value is not None else numerator / denominator,
            measured=True,
            numerator=numerator,
            denominator=denominator,
            excluded=excluded,
        )

    @classmethod
    def _calculate(cls, results: list[GEOSamplingResult]) -> dict[str, MetricValue]:
        valid = [result for result in results if cls._is_valid(result)]
        # 每项只使用能够判定该项的回答。未提及是明确的非首推；提及但
        # 排名缺失则未知，不能把两种情况都当成首推失败。
        mentions = [r.brand_mentioned for r in valid if r.brand_mentioned is not None]
        citations = [r.has_parseable_citation for r in valid if r.has_parseable_citation is not None]
        first = [
            r.brand_mentioned is True and r.brand_rank == 1 for r in valid
            if r.brand_mentioned is False or (r.brand_mentioned is True and (r.brand_rank or 0) > 0)
        ]

        def rate(known: list[bool]) -> MetricValue:
            return cls._value(sum(known), len(known), len(results) - len(known))

        ranked = [
            result.brand_rank
            for result in valid
            if result.brand_mentioned is True and result.brand_rank is not None and result.brand_rank > 0
        ]
        verified = [result for result in valid if result.verified_fact_total > 0]
        correct = sum(result.verified_fact_correct for result in verified)
        total_verified = sum(result.verified_fact_total for result in verified)
        return {
            "mention_rate": rate(mentions),
            "first_recommend_rate": rate(first),
            "average_rank": cls._value(sum(ranked), len(ranked), len(results) - len(ranked), sum(ranked) / len(ranked) if ranked else None),
            "citation_rate": rate(citations),
            "fact_accuracy": cls._value(correct, total_verified, len(results) - len(verified), correct / total_verified if total_verified else None),
        }

    def _results(self, user_id: int, run: GEOSamplingRun, filters: MetricsFilters) -> list[GEOSamplingResult]:
        query = self.db.query(GEOSamplingResult).options(joinedload(GEOSamplingResult.evidence)).filter(
            GEOSamplingResult.user_id == user_id,
            GEOSamplingResult.run_id == run.id,
        )
        results = query.order_by(GEOSamplingResult.id).all()
        return [result for result in results if self._matches(result, filters)]

    @staticmethod
    def _run_window(run: GEOSamplingRun, filters: MetricsFilters) -> tuple[datetime, datetime]:
        start = filters.get("window_start") or run.window_start
        end = filters.get("window_end") or run.window_end
        return GEOMetricsService._as_utc(start), GEOMetricsService._as_utc(end)

    def calculate_metrics(
        self,
        user_id: int,
        baseline_run_id: int,
        retest_run_id: int | None = None,
        filters: MetricsFilters | None = None,
    ) -> GEOMetricsResponse:
        """计算一个来源分组的指标，必要时附带 retest delta。"""
        active_filters = dict(filters or {})
        baseline = self._get_run(user_id, baseline_run_id)
        active_filters.setdefault("source_type", baseline.source_type)
        baseline_results = self._results(user_id, baseline, active_filters)
        retest = self._get_run(user_id, retest_run_id) if retest_run_id is not None else None
        if retest is not None:
            self._validate_comparison(baseline, retest, active_filters)
        baseline_metrics = self._calculate(baseline_results)
        response_metrics = baseline_metrics
        response_run = baseline
        delta = None
        if retest is not None:
            retest_results = self._results(user_id, retest, active_filters)
            # 普通采样有些运行没有模型快照，优先核对实际返回的模型和解析器。
            def observed_scope(rows: list[GEOSamplingResult]) -> set[tuple[str, str]]:
                return {
                    (r.parser_version, (r.raw_metadata or {}).get("model") or r.model or "")
                    for r in rows if self._is_valid(r)
                }

            before, after = observed_scope(baseline_results), observed_scope(retest_results)
            if before and after and before != after:
                raise GEOComparisonIncompatible("两次采样的实际模型或解析版本不一致")
            retest_metrics = self._calculate(retest_results)
            response_metrics = retest_metrics
            response_run = retest
            delta = {
                name: (
                    retest_metrics[name].value - baseline_metrics[name].value
                    if retest_metrics[name].measured and baseline_metrics[name].measured
                    and retest_metrics[name].value is not None and baseline_metrics[name].value is not None
                    else None
                )
                for name in baseline_metrics
            }
        start, end = self._run_window(response_run, active_filters)
        return GEOMetricsResponse(
            campaign_id=baseline.campaign_id,
            baseline_run_id=baseline.id,
            retest_run_id=retest.id if retest is not None else None,
            source_type=active_filters.get("source_type"),
            provider=active_filters.get("provider"),
            platform=active_filters.get("platform"),
            model=active_filters.get("model"),
            window_start=start,
            window_end=end,
            question_set_hash=baseline.set_hash,
            metrics=response_metrics,
            delta=delta,
        )

    def calculate_metric_groups(
        self,
        user_id: int,
        baseline_run_id: int,
        retest_run_id: int | None = None,
        filters: MetricsFilters | None = None,
    ) -> list[GEOMetricsResponse]:
        """按来源类型返回分层指标，通用网页搜索始终单独成组。"""
        active_filters = dict(filters or {})
        if active_filters.get("source_type") is not None:
            return [self.calculate_metrics(user_id, baseline_run_id, retest_run_id, active_filters)]
        baseline = self._get_run(user_id, baseline_run_id)
        source_types = {
            source_type
            for (source_type,) in self.db.query(GEOSamplingResult.source_type).filter(
                GEOSamplingResult.user_id == user_id,
                GEOSamplingResult.run_id == baseline.id,
            ).distinct().all()
        }
        if not source_types:
            source_types.add(baseline.source_type)
        return [
            self.calculate_metrics(
                user_id,
                baseline_run_id,
                retest_run_id,
                {**active_filters, "source_type": source_type},
            )
            for source_type in sorted(source_types)
        ]

    get_metrics = calculate_metrics

    @staticmethod
    def _validate_comparison(
        baseline: GEOSamplingRun,
        retest: GEOSamplingRun,
        filters: MetricsFilters,
    ) -> None:
        if (
            baseline.campaign_id != retest.campaign_id
            or baseline.question_set_id != retest.question_set_id
            or baseline.question_set_version != retest.question_set_version
            or baseline.set_hash != retest.set_hash
            or baseline.source_type != retest.source_type
            or baseline.provider != retest.provider
            or baseline.platform != retest.platform
            or baseline.model != retest.model
        ):
            raise GEOComparisonIncompatible("基线和复测问题集或来源不一致")
        if baseline.purpose != "baseline" or retest.purpose != "retest":
            raise GEOComparisonIncompatible("请选择正确的基线和复测任务")
        if baseline.status != "succeeded" or retest.status != "succeeded":
            raise GEOComparisonIncompatible("仅比较成功的基线和复测")
        origin = (retest.config_snapshot or {}).get("baseline_run_id")
        if origin is not None and origin != baseline.id:
            raise GEOComparisonIncompatible("该复测不属于所选基线")

        def method(run: GEOSamplingRun) -> str:
            visibility = (run.config_snapshot or {}).get("ai_visibility")
            return visibility.get("method", "ai-visibility-v1") if visibility else "standard"

        if method(baseline) != method(retest):
            raise GEOComparisonIncompatible("采样方式已变更，请使用同一版本重新建立基线")
        baseline_start = GEOMetricsService._as_utc(baseline.window_start)
        baseline_end = GEOMetricsService._as_utc(baseline.window_end)
        retest_start = GEOMetricsService._as_utc(retest.window_start)
        retest_end = GEOMetricsService._as_utc(retest.window_end)
        if baseline_start < retest_end and retest_start < baseline_end:
            raise GEOComparisonIncompatible("基线和复测统计窗口重叠")
        if retest_start < baseline_end:
            raise GEOComparisonIncompatible("复测窗口不能早于基线")
