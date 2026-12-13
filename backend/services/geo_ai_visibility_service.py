"""AI 可见度追踪（AI Visibility Tracking）P0 业务服务。

覆盖架构方案 workspace/t_a75fcd9b 的：
- §5.2 V-01～V-10 端点逻辑（tracker CRUD / run 编排 / 结果 / 答案 / 来源 / 趋势）
- §4.3～4.6 解析接通（复用 GEOAISearchAdapter 提示词模式 + 落库观测/来源）
- §6 趋势 cell 均权 + coverage 门禁（与 GEOMetricsService 五指标**并存不混**，
  本服务不得 import 或调用 geo_metrics_service 的计算函数）
- §7 L2 人工核实（标注落观测行 verification_* 三态，不回写 GEOSamplingResult）

语义红线：对外输出字段与文案使用「品牌提及（mentions）/ 引用来源（citations）」，
不出现 Appearance Rate / Mention Rate / 「已被 AI 引用」等效表述。
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import unicodedata
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from backend.models.db_models import CompetitorProfile
from backend.models.geo_trusted_models import (
    AI_VISIBILITY_ENGINE_OWN_MODEL_API,
    AI_VISIBILITY_PARSER_VERSION,
    GEOAIObservation,
    GEOAISource,
    GEOAITracker,
    GEOAITrackerPrompt,
    GEOBrandProfile,
    GEOQuestion,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.schemas.geo_ai_visibility import ai_visibility_engine_label

logger = logging.getLogger(__name__)

TRACKER_INTERVAL_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}
MIN_COVERAGE = 0.9  # 趋势门禁（§6.2）
TREND_DAYS_CHOICES = (7, 28, 90)
RECENT_RUNS_LIMIT = 5

# 稳定错误码（采集异常映射复用 model_api.ERROR_MAP 语义）
_ADAPTER_ERROR_MAP = {
    "RateLimitError": "RATE_LIMITED",
    "rate_limit": "RATE_LIMITED",
    "429": "RATE_LIMITED",
    "TimeoutError": "TIMEOUT",
    "timeout": "TIMEOUT",
    "APIKeyError": "CREDENTIAL_INVALID",
    "invalid_api_key": "CREDENTIAL_INVALID",
    "QuotaExceededError": "QUOTA_EXCEEDED",
    "quota": "QUOTA_EXCEEDED",
    "ModelNotFoundError": "MODEL_NOT_FOUND",
    "model_not_found": "MODEL_NOT_FOUND",
    "ContentFilterError": "CONTENT_REJECTED",
    "content_filter": "CONTENT_REJECTED",
    "provider_error": "PROVIDER_ERROR",
}


# 观测/结果错误码 → 可读中文解释（用于把库里的码翻成用户能看懂的原因）
_OBS_ERROR_CN = {
    "PROVIDER_ERROR": "AI 模型调用失败（未配置可用的 AI 模型或供应商返回错误）：请到 设置 → AI 模型 添加供应商与模型并设为默认",
    "CREDENTIAL_INVALID": "AI 模型凭据无效：请到 设置 → AI 模型 检查 API Key 是否有效",
    "MODEL_NOT_FOUND": "默认模型不存在：请到 设置 → AI 模型 重新选择可用模型",
    "RATE_LIMITED": "AI 模型调用被限流：请稍后重试",
    "QUOTA_EXCEEDED": "AI 模型额度已用尽：请检查供应商账户额度后重试",
    "TIMEOUT": "AI 模型调用超时：请稍后重试",
    "CONTENT_REJECTED": "问题内容被模型安全策略拒绝：请调整问题表述后重试",
    "NO_ANSWER": "模型未返回可解析答案：请稍后重试或调整问题表述",
    "QUESTION_MISSING": "观测对应的问题已被删除：请检查问题集后重新发起运行",
    "SAMPLING_EXCEPTION": "采样执行异常：请检查后端服务日志",
}


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _map_adapter_error(exc: Exception) -> str:
    name = type(exc).__name__
    return _ADAPTER_ERROR_MAP.get(name) or _ADAPTER_ERROR_MAP.get(str(exc).lower()) or "PROVIDER_ERROR"


# =============================================================================
# 文本工具（§4.6 span / §6.5 branded 判定共用归一化）
# =============================================================================

_URL_RE = re.compile(r"https?://[^\s\)\"'<>]+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def _normalize_text(value: str) -> str:
    """NFD 归一 + 小写（§4.6 / §6.5：匹配前把 URL/email 视为非正文）。"""
    text = unicodedata.normalize("NFD", value).lower()
    text = _URL_RE.sub(" ", text)
    text = _EMAIL_RE.sub(" ", text)
    return text


def _brand_domain(website_url: Optional[str]) -> Optional[str]:
    """品牌官网域名（小写、去 www.）；空/非法返回 None。"""
    if not website_url:
        return None
    parsed = urllib.parse.urlparse(website_url if "://" in website_url else f"https://{website_url}")
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host or None


def prompt_is_branded(
    question_text: str,
    canonical_name: str,
    aliases: Optional[list] = None,
    website_url: Optional[str] = None,
) -> bool:
    """prompt 级 branded 判定（§6.5，对齐 OpenSEO aiPromptIsBranded 语义）。

    命中任一即 branded：canonical_name / alias / 品牌官网域名 以词边界出现在问题文本。
    """
    text = _normalize_text(question_text)
    candidates: list[str] = []
    name = (canonical_name or "").strip()
    if name and name.lower() not in ("", "none", "null", "n/a", "品牌", "brand"):
        candidates.append(name)
    for alias in aliases or []:
        if isinstance(alias, str) and alias.strip():
            candidates.append(alias)
    domain = _brand_domain(website_url)
    if domain:
        candidates.append(domain)
    for candidate in candidates:
        norm = _normalize_text(candidate).strip()
        if not norm:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(norm)}(?![a-z0-9])", text):
            return True
    return False


def find_mention_spans(
    answer_text: str,
    canonical_name: str,
    aliases: Optional[list] = None,
) -> list[dict[str, int]]:
    """轻量展示层 span 匹配器（§4.6）— 仅计算 first_mention_offset，不参与判定。

    对 answer_text 做 NFD 归一 + 词边界匹配 canonical_name + aliases，
    排除 URL/email；输出 [{start, end}]（原文本偏移）。
    """
    if not answer_text:
        return []
    norm_text = _normalize_text(answer_text)
    spans: list[dict[str, int]] = []
    candidates: list[str] = []
    name = (canonical_name or "").strip()
    if name:
        candidates.append(name)
    for alias in aliases or []:
        if isinstance(alias, str) and alias.strip():
            candidates.append(alias)
    seen_spans: set[tuple[int, int]] = set()
    for candidate in candidates:
        norm = _normalize_text(candidate).strip()
        if not norm:
            continue
        for match in re.finditer(rf"(?<![a-z0-9]){re.escape(norm)}(?![a-z0-9])", norm_text):
            start, end = match.span()
            key = (start, end)
            if key not in seen_spans:
                seen_spans.add(key)
                spans.append({"start": start, "end": end})
    return sorted(spans, key=lambda s: s["start"])


def _classify_parse_quality(content: str, brand_name: str) -> str:
    """判定解析路径（§4.4）：structured / fallback / unknown。"""
    if not content:
        return "none"
    text = content.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    try:
        json.loads(text)
        return "structured"
    except (json.JSONDecodeError, TypeError):
        pass
    lowered = content.lower()
    if brand_name and brand_name.lower() in lowered:
        return "fallback"
    if _URL_RE.search(content):
        return "fallback"
    return "unknown"


def normalize_source_url(value: str) -> Optional[str]:
    """来源 URL 归一化（§4.5）：补齐 scheme、去 fragment、host 小写去 www.。

    非 URL（如纯来源名「维基百科」）返回 None —— 不入库（url/domain 必须非空）。
    """
    raw = (value or "").strip()
    if not raw or "://" not in raw:
        if not re.match(r"^[\w-]+(\.[\w-]+)+(:[0-9]+)?(/.*)?$", raw):
            return None
        raw = f"https://{raw}"
    try:
        parsed = urllib.parse.urlparse(raw)
        if not parsed.scheme or not parsed.netloc:
            return None
        host = (parsed.hostname or "").lower()
        if not host or "." not in host:
            return None
        if host.startswith("www."):
            host = host[4:]
        path = parsed.path or ""
        query = f"?{parsed.query}" if parsed.query else ""
        return f"{parsed.scheme}://{host}{path}{query}"
    except ValueError:
        return None


def classify_ownership(
    domain: str,
    brand_domain: Optional[str],
    competitor_domains: list[str],
) -> str:
    """ownership 归类（§9）：own → competitor → other 短路返回；无数据降级 other 不臆造。"""
    domain = (domain or "").lower()
    if brand_domain:
        brand = brand_domain.lower()
        if domain == brand or domain.endswith("." + brand):
            return "own"
    for competitor in competitor_domains or []:
        comp = (competitor or "").strip().lower()
        if not comp:
            continue
        if domain == comp or domain.endswith("." + comp):
            return "competitor"
    return "other"


def _hash_payload(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


class GeoAIVisibilityService:
    """用户隔离的 AI Visibility 业务服务。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        from backend.repositories.geo_ai_visibility_repository import GeoAIVisibilityRepository

        self.repository = GeoAIVisibilityRepository(db)

    # ======================================================================
    # F-01 追踪器 CRUD
    # ======================================================================

    def create_tracker(
        self,
        user_id: int,
        *,
        campaign_id: int,
        name: str,
        question_set_id: int,
        brand_profile_id: Optional[int] = None,
        engines: Optional[list[str]] = None,
        schedule_interval: str = "weekly",
        now: Optional[datetime] = None,
    ) -> tuple[GEOAITracker, int]:
        """创建 tracker + prompt 桥接，返回 (tracker, 生成 prompt 数)。"""
        timestamp = _as_utc(now or datetime.now(timezone.utc))
        campaign = self.db.query(type(self)._campaign_model()).filter(
            self._campaign_model().id == campaign_id,
            self._campaign_model().user_id == user_id,
        ).first()
        if campaign is None:
            raise GeoAIVisibilityError("活动不存在", "GEO_NOT_FOUND", 404)

        resolved_brand_id = brand_profile_id or campaign.brand_profile_id
        brand = self.db.query(GEOBrandProfile).filter(
            GEOBrandProfile.id == resolved_brand_id,
            GEOBrandProfile.user_id == user_id,
        ).first()
        if brand is None:
            raise GeoAIVisibilityError("品牌档案不存在", "GEO_NOT_FOUND", 404)

        question_set_model = self._question_set_model()
        question_set = self.db.query(question_set_model).filter(
            question_set_model.id == question_set_id,
            question_set_model.user_id == user_id,
            question_set_model.campaign_id == campaign_id,
        ).first()
        if question_set is None:
            raise GeoAIVisibilityError("问题集不存在或不属于该活动", "GEO_QUESTION_SET_CONFLICT", 409)

        # N7：新建追踪器只能绑定「已冻结」问题集（未冻结集问题内容可能继续变更，
        # 绑定后 prompt/采样结果不可追溯）。前端下拉已置灰未冻结项，此处兜底拦 API 直调。
        if getattr(question_set, "status", None) != "frozen":
            raise GeoAIVisibilityError(
                "问题集未冻结，需先冻结问题集后再创建追踪器",
                "GEO_QUESTION_SET_NOT_FROZEN",
                409,
            )

        # 同 campaign 重名 → 409（DB 唯一约束兜底）
        existing = self.repository.get_tracker_by_name(user_id, campaign_id, name)
        if existing is not None:
            raise GeoAIVisibilityError("同活动下已存在同名追踪器", "GEO_AI_TRACKER_CONFLICT", 409)

        engine_list = list(dict.fromkeys(engines or [AI_VISIBILITY_ENGINE_OWN_MODEL_API]))
        next_run_at = timestamp + timedelta(days=TRACKER_INTERVAL_DAYS.get(schedule_interval, 7))
        tracker = GEOAITracker(
            user_id=user_id,
            campaign_id=campaign_id,
            brand_profile_id=brand.id,
            name=name,
            engines={"schema_version": 1, "engines": engine_list},
            location_code=None,
            language_code=None,
            schedule_interval=schedule_interval,
            enabled=True,
            next_run_at=next_run_at,
            created_at=timestamp,
            updated_at=timestamp,
        )
        tracker = self.repository.create_tracker(tracker)

        # 生成 prompts（对齐问题集 active questions；branded 创建时判定落列）
        aliases = (brand.aliases or {}).get("aliases") if isinstance(brand.aliases, dict) else brand.aliases
        questions = self.db.query(GEOQuestion).filter(
            GEOQuestion.user_id == user_id,
            GEOQuestion.question_set_id == question_set_id,
            GEOQuestion.is_active.is_(True),
        ).order_by(GEOQuestion.position.asc()).all()
        prompts = [
            GEOAITrackerPrompt(
                user_id=user_id,
                tracker_id=tracker.id,
                question_id=q.id,
                topic="General",
                branded=prompt_is_branded(q.question_text, brand.canonical_name, aliases, brand.website_url),
                paused=False,
                archived=False,
                created_at=timestamp,
                updated_at=timestamp,
            )
            for q in questions
        ]
        self.repository.add_prompts(prompts)
        return tracker, len(prompts)

    @staticmethod
    def _campaign_model():
        from backend.models.geo_trusted_models import GEOCampaign

        return GEOCampaign

    @staticmethod
    def _question_set_model():
        from backend.models.geo_trusted_models import GEOQuestionSet

        return GEOQuestionSet

    def get_tracker(self, user_id: int, tracker_id: int) -> GEOAITracker | None:
        return self.repository.get_tracker(user_id, tracker_id)

    def count_trackers(self, user_id: int, *, campaign_id: Optional[int] = None) -> int:
        """追踪器条数（N1：与 V-02 列表 total 同源）。"""
        return self.repository.count_trackers(user_id, campaign_id=campaign_id)

    def list_trackers(
        self,
        user_id: int,
        *,
        campaign_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[GEOAITracker], int]:
        return self.repository.list_trackers(user_id, campaign_id=campaign_id, limit=limit, offset=offset)

    def patch_tracker(
        self,
        user_id: int,
        tracker_id: int,
        *,
        enabled: Optional[bool] = None,
        engines: Optional[list[str]] = None,
        schedule_interval: Optional[str] = None,
        prompt_patches: Optional[list[dict[str, Any]]] = None,
    ) -> tuple[GEOAITracker, int, int]:
        """更新 tracker；返回 (tracker, updated, skipped)。"""
        tracker = self.repository.get_tracker(user_id, tracker_id)
        if tracker is None:
            raise GeoAIVisibilityError("追踪器不存在", "GEO_NOT_FOUND", 404)
        timestamp = datetime.now(timezone.utc)

        if enabled is not None:
            tracker.enabled = bool(enabled)
        if engines is not None:
            if not engines:
                raise GeoAIVisibilityError("引擎列表不能为空", "GEO_AI_TRACKER_INVALID_STATE", 409)
            unsupported = [e for e in engines if e != AI_VISIBILITY_ENGINE_OWN_MODEL_API]
            if unsupported:
                raise GeoAIVisibilityError(
                    f"P0 不支持引擎: {', '.join(unsupported)}", "GEO_AI_VISIBILITY_UNSUPPORTED", 422
                )
            tracker.engines = {"schema_version": 1, "engines": list(dict.fromkeys(engines))}
        if schedule_interval is not None:
            tracker.schedule_interval = schedule_interval
        tracker.updated_at = timestamp
        tracker = self.repository.save_tracker(tracker)

        updated = 0
        skipped = 0
        for patch in prompt_patches or []:
            question_id = patch.get("question_id")
            prompt = self.repository.get_prompt(user_id, tracker_id, question_id)
            if prompt is None:
                skipped += 1
                continue
            changed = False
            if "topic" in patch and patch["topic"] is not None and patch["topic"] != prompt.topic:
                prompt.topic = patch["topic"]
                changed = True
            if "paused" in patch and patch["paused"] is not None and patch["paused"] != prompt.paused:
                prompt.paused = bool(patch["paused"])
                changed = True
            if "archived" in patch and patch["archived"] is not None and patch["archived"] != prompt.archived:
                prompt.archived = bool(patch["archived"])
                changed = True
            if changed:
                prompt.updated_at = timestamp
                self.repository.save_prompt(prompt)
                updated += 1
            else:
                skipped += 1
        return tracker, updated, skipped

    # ======================================================================
    # F-03 run 编排
    # ======================================================================

    def create_run(
        self,
        user_id: int,
        tracker_id: int,
        *,
        purpose: str = "ad_hoc",
        max_cost: Optional[float] = None,
        now: Optional[datetime] = None,
    ) -> GEOSamplingRun:
        """创建 AI Visibility 采样运行（V-05）：预检 → GEOSamplingRun → 预建 pending observations。"""
        tracker = self.repository.get_tracker(user_id, tracker_id)
        if tracker is None:
            raise GeoAIVisibilityError("追踪器不存在", "GEO_NOT_FOUND", 404)
        timestamp = _as_utc(now or datetime.now(timezone.utc))

        engines = (tracker.engines or {}).get("engines", []) if isinstance(tracker.engines, dict) else list(tracker.engines or [])
        active_prompts = self.repository.list_prompts(user_id, tracker_id)
        if not engines:
            raise GeoAIVisibilityError("追踪器未配置可用引擎", "GEO_AI_TRACKER_NOT_CONFIGURED", 409)
        if not active_prompts:
            raise GeoAIVisibilityError("追踪器没有可运行的 prompt", "GEO_AI_TRACKER_NOT_CONFIGURED", 409)

        # 同时仅 1 个 active run（queued/running）
        in_progress = self._any_active_run(user_id, tracker_id)
        if in_progress:
            raise GeoAIVisibilityError("该追踪器已有运行中的采样任务", "GEO_AI_TRACKER_RUN_IN_PROGRESS", 409)

        question = self.db.query(GEOQuestion).filter(
            GEOQuestion.id == active_prompts[0].question_id,
            GEOQuestion.user_id == user_id,
        ).first()
        if question is None:
            raise GeoAIVisibilityError("追踪器问题集无效", "GEO_AI_TRACKER_NOT_CONFIGURED", 409)
        question_set_id = question.question_set_id

        from backend.schemas.geo_trusted import SamplingRunCreate
        from backend.services.geo_sampling_service import GEOSamplingService
        from backend.repositories.geo_sampling_repository import InvalidRunTransitionError

        sampling = GEOSamplingService(self.db)
        try:
            run = sampling.create_run(
                user_id,
                SamplingRunCreate(
                    campaign_id=tracker.campaign_id,
                    question_set_id=question_set_id,
                    source_type="model_api",
                    adapter_config_ref="ai_visibility",
                    purpose=purpose,  # ad_hoc（手动）或 baseline/retest（调度 worker）
                    window_start=timestamp,
                    window_end=timestamp + timedelta(hours=1),
                ),
                now=timestamp,
            )
        except InvalidRunTransitionError as exc:
            raise GeoAIVisibilityError(str(exc), "GEO_SAMPLING_INVALID_STATE", 409) from exc

        # 标记 config_snapshot.ai_visibility（触发 geo_sampling_worker 新分支）
        snapshot = dict(run.config_snapshot or {})
        snapshot["ai_visibility"] = {
            "tracker_id": tracker_id,
            "engines": engines,
            "max_cost": max_cost,
        }
        snapshot["schema_version"] = 1
        run.config_snapshot = snapshot
        run.provider = None
        run.platform = None
        run.model = None
        self.db.commit()

        # 预建 pending observations（每个 active prompt × engine 一行）
        observations = [
            GEOAIObservation(
                user_id=user_id,
                tracker_id=tracker_id,
                run_id=run.id,
                prompt_id=prompt.id,
                question_id=prompt.question_id,
                engine=engine,
                status="pending",
                created_at=timestamp,
                updated_at=timestamp,
            )
            for prompt in active_prompts
            for engine in engines
        ]
        self.repository.add_observations(observations)

        tracker.last_run_id = run.id
        tracker.updated_at = timestamp
        self.repository.save_tracker(tracker)
        return run

    def _any_active_run(self, user_id: int, tracker_id: int) -> bool:
        """该 tracker 是否存在 queued/running 的采样运行（按 config_snapshot 追踪器标记）。"""
        runs = (
            self.db.query(GEOSamplingRun)
            .filter(
                GEOSamplingRun.user_id == user_id,
                GEOSamplingRun.status.in_(("queued", "running")),
            )
            .all()
        )
        for run in runs:
            snapshot = run.config_snapshot or {}
            ai_vis = snapshot.get("ai_visibility") or {}
            if ai_vis.get("tracker_id") == tracker_id:
                return True
        return False

    # ======================================================================
    # F-03/F-04 查询
    # ======================================================================

    def _tracker_runs(self, user_id: int, tracker_id: int) -> list[GEOSamplingRun]:
        """该 tracker 关联的所有采样运行（观测行去重）。"""
        observation_run_ids = (
            self.db.query(GEOAIObservation.run_id)
            .filter(GEOAIObservation.user_id == user_id, GEOAIObservation.tracker_id == tracker_id)
            .distinct()
            .all()
        )
        run_ids = [r[0] for r in observation_run_ids]
        if not run_ids:
            return []
        return (
            self.db.query(GEOSamplingRun)
            .filter(GEOSamplingRun.id.in_(run_ids), GEOSamplingRun.user_id == user_id)
            .order_by(GEOSamplingRun.created_at.desc())
            .all()
        )

    def get_run(self, user_id: int, tracker_id: int, run_id: int) -> GEOSamplingRun | None:
        runs = self._tracker_runs(user_id, tracker_id)
        for run in runs:
            if run.id == run_id:
                return run
        return None

    def get_run_detail(
        self,
        user_id: int,
        tracker_id: int,
        run_id: int,
    ) -> dict[str, Any]:
        """单运行详情（F-03：GET .../runs/{run_id} 返回状态与进度）。"""
        run = self.get_run(user_id, tracker_id, run_id)
        if run is None:
            raise GeoAIVisibilityError("采样运行不存在", "GEO_NOT_FOUND", 404)
        row = self._run_row(user_id, run)
        row.update(
            {
                "purpose": run.purpose,
                "source_type": run.source_type,
                "provider": run.provider,
                "platform": run.platform,
                "model": run.model,
                "total_count": run.total_count,
                "succeeded_count": run.succeeded_count,
                "failed_count": run.failed_count,
                "window_start": run.window_start,
                "window_end": run.window_end,
                "started_at": run.started_at,
                "completed_at": run.completed_at,
                "error_code": run.error_code,
                "error_summary": run.error_summary,
            }
        )
        return row

    def list_runs(
        self,
        user_id: int,
        tracker_id: int,
        *,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """V-06：运行列表（expected/completed/failed/pending 按观测行统计）。"""
        runs = self._tracker_runs(user_id, tracker_id)
        total = len(runs)
        page = runs[offset : offset + limit]
        items = [self._run_row(user_id, run) for run in page]
        return items, total

    # 运行终态：一旦进入终态，仍停留在 pending 的观测行**不可能再被执行**，
    # 必须计入失败数，否则覆盖率会与运行状态自相矛盾（N17）。
    _TERMINAL_RUN_STATUSES = frozenset(
        {"succeeded", "partial_failed", "failed", "cancelled", "needs_user_action"}
    )

    @staticmethod
    def _effective_observation_status(status: str, run_status: Optional[str]) -> str:
        """把观测行的真实执行状态归一化。

        N17 根因：run 已是终态（如 `failed`）时，未被执行到的观测行仍留在
        `pending`，覆盖率按 `pending` 单独计数而不展示 ⇒ 页面出现
        「已答 0/期望 1·无答案 0·失败 0」（合计 0/1）却同时显示「失败(手动)」。
        这里把终态运行里的 pending 观测视为失败：它确实没跑成功。
        """
        if status == "pending" and run_status in GeoAIVisibilityService._TERMINAL_RUN_STATUSES:
            return "failed"
        return status

    def _run_row(self, user_id: int, run: GEOSamplingRun) -> dict[str, Any]:
        observations = self.db.query(GEOAIObservation).filter(
            GEOAIObservation.user_id == user_id,
            GEOAIObservation.run_id == run.id,
        ).all()
        expected = len(observations)
        statuses = [
            self._effective_observation_status(o.status, run.status) for o in observations
        ]
        completed = sum(1 for s in statuses if s == "completed")
        failed = sum(1 for s in statuses if s == "failed")
        pending = sum(1 for s in statuses if s == "pending")
        trigger = {"baseline": "baseline", "retest": "scheduled"}.get(run.purpose, "manual")
        # 推断本次运行使用的引擎：观测行真实值 > 追踪器配置 > 兜底 own_model_api。
        # 为什么：头部/正文都要展示引擎可读名，且不暴露技术字段码。
        engine = next((o.engine for o in observations if o.engine), None)
        if engine is None:
            engine = self._tracker_engine(user_id, run.id)
        return {
            "id": run.id,
            "status": run.status,
            "trigger": trigger,
            "provider": run.provider,
            "model": run.model,
            "engine": engine,
            "engine_label": ai_visibility_engine_label(engine),
            "expected": expected,
            "completed": completed,
            "failed": failed,
            "pending": pending,
            # BE-R1-4（C-S4）：失败原因必须能被**列表**读出来。
            # 修复前只有 get_run_detail 带 error_*，列表页拿到的是「失败 N」却
            # 没有任何原因 ⇒ 用户无法自助判断该去配什么（配模型/配适配器/启用问题）。
            "error_code": run.error_code,
            "error_summary": run.error_summary,
            "created_at": run.created_at,
        }

    def _tracker_engine(self, user_id: int, run_id: int) -> str:
        """回退路径：从该 run 的观测行找归属 tracker，取其配置的首个引擎。"""
        tracker_id = self.db.query(GEOAIObservation.tracker_id).filter(
            GEOAIObservation.user_id == user_id,
            GEOAIObservation.run_id == run_id,
        ).scalar()
        if tracker_id is None:
            return AI_VISIBILITY_ENGINE_OWN_MODEL_API
        tracker = self.repository.get_tracker(user_id, tracker_id)
        engines = (tracker.engines or {}).get("engines", []) if tracker and isinstance(tracker.engines, dict) else []
        return engines[0] if engines else AI_VISIBILITY_ENGINE_OWN_MODEL_API

    def list_results(
        self,
        user_id: int,
        tracker_id: int,
        run_id: int,
        *,
        engine: Optional[str] = None,
        topic: Optional[str] = None,
        brand_scope: str = "all",
    ) -> dict[str, Any]:
        """V-07：结果行 + coverage + summaries。"""
        run = self.get_run(user_id, tracker_id, run_id)
        if run is None:
            raise GeoAIVisibilityError("采样运行不存在", "GEO_NOT_FOUND", 404)
        tracker = self.repository.get_tracker(user_id, tracker_id)
        if tracker is None:
            raise GeoAIVisibilityError("追踪器不存在", "GEO_NOT_FOUND", 404)
        brand = self.db.query(GEOBrandProfile).filter(
            GEOBrandProfile.id == tracker.brand_profile_id,
            GEOBrandProfile.user_id == user_id,
        ).first()

        observations = self.db.query(GEOAIObservation).filter(
            GEOAIObservation.user_id == user_id,
            GEOAIObservation.run_id == run_id,
        ).order_by(GEOAIObservation.id.asc()).all()

        prompt_map: dict[int, GEOAITrackerPrompt] = {}
        question_map: dict[int, GEOQuestion] = {}
        rows = []
        aliases = (brand.aliases or {}).get("aliases") if brand and isinstance(brand.aliases, dict) else (brand.aliases if brand else None)

        coverage = {"expected": 0, "completed": 0, "no_answer": 0, "failed": 0, "pending": 0}

        for obs in observations:
            if engine and obs.engine != engine:
                continue
            prompt = prompt_map.get(obs.prompt_id)
            if prompt is None:
                prompt = self.db.query(GEOAITrackerPrompt).filter(
                    GEOAITrackerPrompt.id == obs.prompt_id,
                    GEOAITrackerPrompt.user_id == user_id,
                ).first()
                prompt_map[obs.prompt_id] = prompt
            if prompt is None:
                continue
            if topic and prompt.topic != topic:
                continue
            if brand_scope == "neutral" and prompt.branded:
                continue
            if brand_scope == "branded" and not prompt.branded:
                continue

            coverage["expected"] += 1
            # N17：口径与运行状态一致 —— 终态运行里未执行的 pending 观测计为失败
            obs_status = self._effective_observation_status(obs.status, run.status)
            if obs_status == "completed":
                coverage["completed"] += 1
                coverage["no_answer"] += 1 if obs.answer_status == "no_answer" else 0
            elif obs_status == "failed":
                coverage["failed"] += 1
            else:
                coverage["pending"] += 1

            question = question_map.get(obs.question_id)
            if question is None:
                question = self.db.query(GEOQuestion).filter(
                    GEOQuestion.id == obs.question_id,
                    GEOQuestion.user_id == user_id,
                ).first()
                question_map[obs.question_id] = question
            prompt_text = question.question_text if question else (prompt.question_id and "")

            brands = self._brand_mentions(user_id, obs, brand, aliases)
            rows.append(
                {
                    "id": obs.id,
                    "run_id": obs.run_id,
                    "prompt_id": obs.prompt_id,
                    "prompt": prompt_text,
                    "topic": prompt.topic,
                    "branded": prompt.branded,
                    "engine": obs.engine,
                    "status": obs.status,
                    "answer_status": obs.answer_status,
                    "brands": brands,
                    "citation_count": obs.citation_count,
                    "collected_at": obs.collected_at,
                    "error": obs.error,
                }
            )

        summaries = self._brand_summaries(rows)
        return {
            "rows": rows,
            "coverage": coverage,
            "summaries": summaries,
        }

    def _verification_override(self, obs: GEOAIObservation) -> tuple[bool, bool]:
        """L2 覆盖规则（§7.1）：user_verified → 真；rejected → 假；unverified → 解析快照。"""
        if obs.verification_status == "user_verified":
            return True, True
        if obs.verification_status == "rejected":
            return False, False
        mentioned = bool(obs.brand_mentioned) if obs.brand_mentioned is not None else False
        cited = obs.citation_count > 0
        return mentioned, cited

    def _brand_mentions(
        self,
        user_id: int,
        obs: GEOAIObservation,
        brand: Optional[GEOBrandProfile],
        aliases: Optional[list],
    ) -> list[dict[str, Any]]:
        if brand is None:
            return []
        mentioned, cited = self._verification_override(obs)
        offset: Optional[int] = None
        result = None
        if obs.result_id is not None:
            result = self.db.query(GEOSamplingResult).filter(
                GEOSamplingResult.id == obs.result_id,
                GEOSamplingResult.user_id == user_id,
            ).first()
        if result and result.answer_text:
            spans = find_mention_spans(result.answer_text, brand.canonical_name, aliases)
            if spans:
                offset = spans[0]["start"]
        return [
            {
                "name": brand.canonical_name,
                "domain": _brand_domain(brand.website_url),
                "own": True,
                "mentioned": mentioned,
                "cited": cited,
                "first_mention_offset": offset,
                "verification": obs.verification_status,
            }
        ]

    def _brand_summaries(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """summaries 只汇总 answered 行（§配档 V-07）。"""
        per_brand: dict[str, dict[str, Any]] = {}
        for row in rows:
            if row["status"] != "completed" or row["answer_status"] != "answered" or not row["brands"]:
                continue
            for brand_row in row["brands"]:
                key = brand_row.get("name") or "unknown"
                summary = per_brand.setdefault(
                    key,
                    {"name": key, "domain": brand_row.get("domain"), "own": bool(brand_row.get("own", True)),
                     "answers": 0, "mentions": 0, "citations": 0, "position_total": 0, "position_count": 0},
                )
                summary["answers"] += 1
                if brand_row.get("mentioned"):
                    summary["mentions"] += 1
                if brand_row.get("cited"):
                    summary["citations"] += 1
        return list(per_brand.values())

    # ======================================================================
    # F-05 答案回看 + 来源
    # ======================================================================

    def get_answer(
        self,
        user_id: int,
        tracker_id: int,
        run_id: int,
        observation_id: int,
    ) -> dict[str, Any]:
        """V-08：答案回看（answer_text 来自 GEOSamplingResult，不复制）。"""
        obs = self.repository.get_observation(user_id, observation_id)
        if obs is None or obs.run_id != run_id or obs.tracker_id != tracker_id:
            raise GeoAIVisibilityError("观测行不存在", "GEO_NOT_FOUND", 404)
        tracker = self.repository.get_tracker(user_id, tracker_id)
        brand = None
        aliases = None
        if tracker is not None:
            brand = self.db.query(GEOBrandProfile).filter(
                GEOBrandProfile.id == tracker.brand_profile_id,
                GEOBrandProfile.user_id == user_id,
            ).first()
            if brand is not None:
                aliases = brand.aliases.get("aliases") if isinstance(brand.aliases, dict) else brand.aliases

        result = None
        if obs.result_id is not None:
            result = self.db.query(GEOSamplingResult).filter(
                GEOSamplingResult.id == obs.result_id,
                GEOSamplingResult.user_id == user_id,
            ).first()
        answer_text = result.answer_text if result else None

        sources = [
            {
                "id": s.id,
                "url": s.url,
                "domain": s.domain,
                "title": s.title,
                "position": s.position,
                "ownership": s.ownership,
            }
            for s in self.db.query(GEOAISource).filter(
                GEOAISource.user_id == user_id,
                GEOAISource.observation_id == obs.id,
            ).order_by(GEOAISource.id.asc()).all()
        ]
        spans = find_mention_spans(answer_text or "", brand.canonical_name if brand else "", aliases)

        row = self._results_row_from_obs(user_id, obs, brand, aliases)
        return {
            "observation": row,
            "answer_text": answer_text or "",
            "sources": sources,
            "brand_mentions_spans": spans,
        }

    def _results_row_from_obs(
        self,
        user_id: int,
        obs: GEOAIObservation,
        brand: Optional[GEOBrandProfile],
        aliases: Optional[list],
    ) -> dict[str, Any]:
        prompt = self.db.query(GEOAITrackerPrompt).filter(
            GEOAITrackerPrompt.id == obs.prompt_id, GEOAITrackerPrompt.user_id == user_id
        ).first()
        question = self.db.query(GEOQuestion).filter(
            GEOQuestion.id == obs.question_id, GEOQuestion.user_id == user_id
        ).first()
        return {
            "id": obs.id,
            "run_id": obs.run_id,
            "prompt_id": obs.prompt_id,
            "prompt": question.question_text if question else "",
            "topic": prompt.topic if prompt else "General",
            "branded": prompt.branded if prompt else False,
            "engine": obs.engine,
            "status": obs.status,
            "answer_status": obs.answer_status,
            "brands": self._brand_mentions(user_id, obs, brand, aliases),
            "citation_count": obs.citation_count,
            "collected_at": obs.collected_at,
            "error": obs.error,
        }

    def list_sources(
        self,
        user_id: int,
        tracker_id: int,
        run_id: int,
        *,
        group_by: str = "url",
        ownership: str = "all",
    ) -> dict[str, Any]:
        """V-09：来源列表（url/domain 去重 + ownership 过滤）。"""
        run = self.get_run(user_id, tracker_id, run_id)
        if run is None:
            raise GeoAIVisibilityError("采样运行不存在", "GEO_NOT_FOUND", 404)
        sources = self.repository.list_sources(user_id, run_id, ownership=ownership if ownership != "all" else None)
        if group_by == "domain":
            seen: dict[str, dict[str, Any]] = {}
            for source in sources:
                if source.domain in seen:
                    continue
                seen[source.domain] = {
                    "id": source.id,
                    "url": source.url,
                    "domain": source.domain,
                    "title": source.title,
                    "position": None,
                    "ownership": source.ownership,
                }
            rows = list(seen.values())
        else:
            rows = [
                {
                    "id": s.id,
                    "url": s.url,
                    "domain": s.domain,
                    "title": s.title,
                    "position": s.position,
                    "ownership": s.ownership,
                }
                for s in sources
            ]
        return {"rows": rows, "total": len(rows)}

    # ======================================================================
    # F-06 趋势（cell 均权 + coverage 门禁 + 失败纪律）
    # ======================================================================

    def compute_trend(
        self,
        user_id: int,
        tracker_id: int,
        *,
        days: int = 7,
        now: Optional[datetime] = None,
    ) -> dict[str, Any]:
        """V-10：趋势（对齐架构方案 §6；与五指标并存不混）。"""
        tracker = self.repository.get_tracker(user_id, tracker_id)
        if tracker is None:
            raise GeoAIVisibilityError("追踪器不存在", "GEO_NOT_FOUND", 404)
        days = days if days in TREND_DAYS_CHOICES else 7
        current = _as_utc(now or datetime.now(timezone.utc))
        window_start = current - timedelta(days=days)
        previous_start = current - timedelta(days=2 * days)

        current_period = self._trend_period(user_id, tracker_id, window_start, current)
        previous_period = self._trend_period(user_id, tracker_id, previous_start, window_start)

        # comparison 状态机（§6.4）
        if current_period["runs"] == 0:
            comparison = "no_data"
        elif previous_period["runs"] == 0:
            comparison = "no_previous"
        else:
            current_ok = self._coverage_complete(current_period)
            previous_ok = self._coverage_complete(previous_period)
            if not current_ok or not previous_ok:
                comparison = "incomplete"
            elif len(set(current_period["cell_rates"]) & set(previous_period["cell_rates"])) == 0:
                # scope_changed = 两期 cell（prompt×engine）无交集。
                # 与 _metric_out/_metric_from_cells 的 matched = set(cur) & set(prev) 语义一致；
                # 此前误引用 current_period["matched_cells"]（_trend_period 无此 key）→ 两期完整必 KeyError 500（BUG-AIVIS-01）。
                comparison = "scope_changed"
            else:
                comparison = "comparable"

        change_allowed = comparison == "comparable"
        mentions = self._metric_out(current_period, previous_period, "mentions", change_allowed)
        citations = self._metric_out(current_period, previous_period, "citations", change_allowed)

        engines: list[dict[str, Any]] = []
        engine_names = sorted({c[1] for c in current_period["cell_rates"]} | {c[1] for c in previous_period["cell_rates"]})
        for engine in engine_names:
            current_eng = {k: v for k, v in current_period["cell_rates"].items() if k[1] == engine}
            previous_eng = {k: v for k, v in previous_period["cell_rates"].items() if k[1] == engine}
            engines.append(
                {
                    "engine": engine,
                    "mentions": self._metric_from_cells(current_eng, previous_eng, "mentions", change_allowed),
                    "citations": self._metric_from_cells(current_eng, previous_eng, "citations", change_allowed),
                }
            )

        runs_out = self._trend_runs(user_id, tracker_id, window_start, current)
        return {
            "days": days,
            "comparison": comparison,
            "current": {k: current_period[k] for k in ("start", "end", "coverage")},
            "previous": {k: previous_period[k] for k in ("start", "end", "coverage")}
            if previous_period["runs"] > 0
            else None,
            "mentions": mentions,
            "citations": citations,
            "engines": engines,
            "runs": runs_out,
        }

    @staticmethod
    def _coverage_complete(period: dict[str, Any]) -> bool:
        expected = period["coverage"]["expected"]
        answered = period["coverage"]["answered"]
        return expected > 0 and answered / expected >= MIN_COVERAGE

    def _tracker_run_ids_in_window(
        self,
        user_id: int,
        tracker_id: int,
        window_start: datetime,
        window_end: datetime,
    ) -> list[int]:
        """窗口内**属于本 tracker** 的 run_id（按观测行的 tracker_id 反查）。

        缺陷修复（2026-11-14，编排方本地实测）：原先 _trend_period / _trend_runs 先按
        user_id + 时间窗取 run 列表，再在观测行上按 tracker_id 过滤 ⇒
        同一用户下**其它 tracker 的 run** 会串进本 tracker 的 runs[]，
        且 coverage["runs"] 用未过滤的 len(runs) 计数 ⇒ 跨 tracker 数据串味 + 计数错误。

        这里把 tracker 归属判定前置到 run 层面，保证两处口径同源。
        """
        candidate_ids = [
            row[0]
            for row in self.db.query(GEOAIObservation.run_id)
            .filter(
                GEOAIObservation.user_id == user_id,
                GEOAIObservation.tracker_id == tracker_id,
            )
            .distinct()
            .all()
        ]
        if not candidate_ids:
            return []
        rows = (
            self.db.query(GEOSamplingRun.id, GEOSamplingRun.created_at)
            .filter(
                GEOSamplingRun.id.in_(candidate_ids),
                GEOSamplingRun.user_id == user_id,
                GEOSamplingRun.created_at >= window_start,
                GEOSamplingRun.created_at < window_end,
            )
            .all()
        )
        return [r[0] for r in rows]

    def _trend_period(
        self,
        user_id: int,
        tracker_id: int,
        window_start: datetime,
        window_end: datetime,
    ) -> dict[str, Any]:
        """统计单期非 branded 观测行；cell = (prompt_id, engine)。"""
        run_ids = self._tracker_run_ids_in_window(user_id, tracker_id, window_start, window_end)
        runs_count = len(run_ids)
        observations: list[GEOAIObservation] = []
        if run_ids:
            observations = (
                self.db.query(GEOAIObservation)
                .filter(
                    GEOAIObservation.user_id == user_id,
                    GEOAIObservation.tracker_id == tracker_id,
                    GEOAIObservation.run_id.in_(run_ids),
                )
                .all()
            )
        prompt_ids = {o.prompt_id for o in observations}
        branded_prompt_ids: set[int] = set()
        if prompt_ids:
            branded_rows = self.db.query(GEOAITrackerPrompt.id).filter(
                GEOAITrackerPrompt.id.in_(prompt_ids),
                GEOAITrackerPrompt.branded.is_(True),
            ).all()
            branded_prompt_ids = {r[0] for r in branded_rows}

        coverage = {"runs": runs_count, "expected": 0, "answered": 0, "no_answer": 0, "failed": 0}
        cell_tally: dict[tuple[int, str], dict[str, int]] = {}  # (prompt_id, engine) -> tally
        for obs in observations:
            if obs.prompt_id in branded_prompt_ids:
                continue  # branded prompt 不进趋势（§6.2）
            coverage["expected"] += 1
            if obs.status == "completed" and obs.answer_status == "answered":
                coverage["answered"] += 1
                mentioned, cited = self._verification_override(obs)
                tally = cell_tally.setdefault(
                    (obs.prompt_id, obs.engine), {"answers": 0, "mentions": 0, "citations": 0}
                )
                tally["answers"] += 1
                if mentioned:
                    tally["mentions"] += 1
                if cited:
                    tally["citations"] += 1
            elif obs.status == "completed" and obs.answer_status == "no_answer":
                coverage["no_answer"] += 1
            elif obs.status == "failed":
                coverage["failed"] += 1

        # cell 比例：无 answered 的 cell 无 rate（不进均权）
        cell_rates: dict[tuple[int, str], dict[str, float]] = {}
        for key, tally in cell_tally.items():
            if tally["answers"] <= 0:
                continue
            cell_rates[key] = {
                "mentions": tally["mentions"] / tally["answers"] * 100,
                "citations": tally["citations"] / tally["answers"] * 100,
            }
        return {
            "start": window_start,
            "end": window_end,
            "coverage": coverage,
            "runs": runs_count,
            "cell_rates": cell_rates,
        }

    @staticmethod
    def _mean_rates(
        cell_rates: dict[tuple[int, str], dict[str, float]],
        key: str,
    ) -> Optional[float]:
        if not cell_rates:
            return None
        values = [cell[key] for cell in cell_rates.values()]
        return round(sum(values) / len(values), 1)

    def _metric_out(
        self,
        current: dict[str, Any],
        previous: dict[str, Any],
        key: str,
        change_allowed: bool,
    ) -> dict[str, Any]:
        current_rates = current["cell_rates"]
        previous_rates = previous["cell_rates"]
        matched = set(current_rates) & set(previous_rates)
        if matched:
            matched_cur = {k: current_rates[k] for k in matched}
            matched_prev = {k: previous_rates[k] for k in matched}
            current_value = self._mean_rates(matched_cur, key)
            previous_value = self._mean_rates(matched_prev, key)
        else:
            current_value = self._mean_rates(current_rates, key)
            previous_value = self._mean_rates(previous_rates, key)
        change = None
        if change_allowed and current_value is not None and previous_value is not None:
            change = round(current_value - previous_value, 1)
        return {
            "current": round(current_value, 1) if current_value is not None else None,
            "previous": round(previous_value, 1) if previous_value is not None else None,
            "change": change,
            "matched_cells": len(matched),
            "current_cells": len(current_rates),
            "previous_cells": len(previous_rates),
        }

    @staticmethod
    def _metric_from_cells(
        current: dict[tuple[int, str], dict[str, float]],
        previous: dict[tuple[int, str], dict[str, float]],
        key: str,
        change_allowed: bool,
    ) -> dict[str, Any]:
        matched = set(current) & set(previous)
        if matched:
            current_value = sum(current[k][key] for k in matched) / len(matched)
            previous_value = sum(previous[k][key] for k in matched) / len(matched)
        else:
            current_value = sum(c[key] for c in current.values()) / len(current) if current else None
            previous_value = sum(c[key] for c in previous.values()) / len(previous) if previous else None
        change = None
        if change_allowed and current_value is not None and previous_value is not None:
            change = round(current_value - previous_value, 1)
        return {
            "current": round(current_value, 1) if current_value is not None else None,
            "previous": round(previous_value, 1) if previous_value is not None else None,
            "change": change,
            "matched_cells": len(matched),
            "current_cells": len(current),
            "previous_cells": len(previous),
        }

    def _trend_runs(
        self,
        user_id: int,
        tracker_id: int,
        window_start: datetime,
        window_end: datetime,
    ) -> list[dict[str, Any]]:
        """V-10 runs[]：当前窗口每个 run 的提及/引用比例与 coverage（内部数值字段）。"""
        run_ids = self._tracker_run_ids_in_window(user_id, tracker_id, window_start, window_end)
        runs = (
            self.db.query(GEOSamplingRun)
            .filter(GEOSamplingRun.id.in_(run_ids))
            .order_by(GEOSamplingRun.created_at.asc())
            .all()
            if run_ids
            else []
        )
        result: list[dict[str, Any]] = []
        for run in runs:
            observations = (
                self.db.query(GEOAIObservation)
                .filter(
                    GEOAIObservation.user_id == user_id,
                    GEOAIObservation.run_id == run.id,
                    GEOAIObservation.tracker_id == tracker_id,
                )
                .all()
            )
            expected = len(observations)
            answered = sum(1 for o in observations if o.status == "completed" and o.answer_status == "answered")
            no_answer = sum(1 for o in observations if o.status == "completed" and o.answer_status == "no_answer")
            failed = sum(1 for o in observations if o.status == "failed")
            mentions = sum(
                1 for o in observations if o.status == "completed" and o.answer_status == "answered"
                and self._verification_override(o)[0]
            )
            citations = sum(
                1 for o in observations if o.status == "completed" and o.answer_status == "answered"
                and self._verification_override(o)[1]
            )
            result.append(
                {
                    "run_id": run.id,
                    "created_at": run.created_at,
                    "provider": run.provider,
                    "model": run.model,
                    "mention_rate": round(mentions / answered * 100, 1) if answered else None,
                    "citation_rate": round(citations / answered * 100, 1) if answered else None,
                    "coverage": {
                        "runs": 1,
                        "expected": expected,
                        "answered": answered,
                        "no_answer": no_answer,
                        "failed": failed,
                    },
                }
            )
        return result

    # ======================================================================
    # L2 人工核实（§7）
    # ======================================================================

    def verify_observation(
        self,
        user_id: int,
        observation_id: int,
        *,
        status: str,
        evidence_url: Optional[str] = None,
        evidence_note: Optional[str] = None,
        platform_label: Optional[str] = None,
    ) -> dict[str, Any]:
        """L2 标注（对齐 citation/verify 三态；user_verified 须有证据）。"""
        obs = self.repository.get_observation(user_id, observation_id)
        if obs is None:
            raise GeoAIVisibilityError("观测行不存在", "GEO_NOT_FOUND", 404)
        if status not in ("unverified", "user_verified", "rejected"):
            raise GeoAIVisibilityError("标注状态非法", "GEO_AI_OBSERVATION_INVALID", 422)
        if status == "user_verified" and not evidence_url and not evidence_note:
            raise GeoAIVisibilityError("user_verified 须提供证据链接或说明", "GEO_AI_OBSERVATION_INVALID", 422)
        timestamp = datetime.now(timezone.utc)
        obs.verification_status = status
        obs.verification_evidence_url = evidence_url
        obs.verification_note = evidence_note
        obs.verification_platform = platform_label
        obs.verified_by = user_id
        obs.verified_at = timestamp
        obs.updated_at = timestamp
        self.repository.save_observation(obs)
        return {
            "observation_id": obs.id,
            "verification_status": obs.verification_status,
            "verification_platform": obs.verification_platform,
            "verification_evidence_url": obs.verification_evidence_url,
            "verification_note": obs.verification_note,
            "verified_at": obs.verified_at,
        }

    # ======================================================================
    # 采样执行（F-02 主路径 — 供 geo_sampling_worker 新分支调用）
    # ======================================================================

    def process_ai_visibility_run(
        self,
        sampling_service: Any,
        run: GEOSamplingRun,
        *,
        adapter: Any = None,
    ) -> None:
        """执行一个 AI Visibility 标记的采样运行。

        主路径（架构方案 §4.3）：对每个 pending observation 调用
        GEOAISearchAdapter.search（提示词模式，模型自报 JSON + 文本启发式降级），
        单次事务语义内完成：① GEOSamplingResult（brand 字段带真值）→
        ② observation 回填 → ③ geo_ai_sources 落表 → ④ 证据附件。
        """
        snapshot = run.config_snapshot or {}
        ai_visibility = snapshot.get("ai_visibility") or {}
        tracker_id = int(ai_visibility.get("tracker_id") or 0)
        if not tracker_id:
            raise GeoAIVisibilityError("采样运行缺少追踪器标记", "GEO_AI_TRACKER_NOT_CONFIGURED", 409)
        tracker = self.repository.get_tracker(run.user_id, tracker_id)
        if tracker is None:
            raise GeoAIVisibilityError("追踪器不存在", "GEO_NOT_FOUND", 404)
        brand = self.db.query(GEOBrandProfile).filter(
            GEOBrandProfile.id == tracker.brand_profile_id,
            GEOBrandProfile.user_id == run.user_id,
        ).first()
        if brand is None:
            raise GeoAIVisibilityError("品牌档案不存在", "GEO_NOT_FOUND", 404)

        competitor_domains = [
            c.domain for c in self.db.query(CompetitorProfile).filter(CompetitorProfile.user_id == run.user_id).all()
        ]
        aliases = brand.aliases.get("aliases") if isinstance(brand.aliases, dict) else brand.aliases

        observations = self.repository.list_observations(run.user_id, run.id, status="pending")
        if not observations:
            # BE-R1-4（C-S4）：「排队中 0/0」的另一种成因 —— 运行一条待执行观测都没有。
            # 修复前这里直接 `_finish_run(..., 0, 0)` ⇒ failed==0 被判成「成功 0/0」，
            # 用户看到的是「成功」却什么都没执行（列表进度恒 0/0）。现按真实成因分流：
            #   ① 完全没有观测行 ⇒ failed + 可读原因（追踪器未生成观测，需检查追踪器配置）
            #   ② 观测都已处理过 ⇒ 按真实状态重算计数，不谎报成功
            all_observations = self.repository.list_observations(run.user_id, run.id)
            if not all_observations:
                self._finish_run(
                    sampling_service,
                    run,
                    0,
                    0,
                    error_code="NO_OBSERVATIONS",
                    error_summary=(
                        "该采样运行没有任何待执行的观测行（追踪器未生成观测），无法执行采样。"
                        "请检查追踪器的引擎与问题配置后重新发起运行"
                    ),
                )
                return
            done_ok = sum(1 for o in all_observations if o.status == "completed")
            done_bad = sum(1 for o in all_observations if o.status == "failed")
            if done_bad == 0 and done_ok > 0:
                self._finish_run(sampling_service, run, done_ok, 0)
                return
            first_obs = next((o for o in all_observations if o.status == "failed"), all_observations[0])
            code, summary = self._failure_reason(run, first_obs, "failed")
            self._finish_run(
                sampling_service,
                run,
                done_ok,
                done_bad or (len(all_observations) - done_ok),
                error_code=code,
                error_summary=summary,
            )
            return

        succeeded = 0
        failed = 0
        now = datetime.now(timezone.utc)
        # BE-R1-4（C-S4）：记住**首个失败的可读原因**，供运行终态一并落库。
        # 修复前 `_finish_run` 只迁移 status ⇒ 追踪器运行列表「失败 N」却无任何原因，
        # 用户无法自助判断该去配模型 / 配适配器 / 启用问题（走查 C-S4）。
        first_failure_code: Optional[str] = None
        first_failure_summary: Optional[str] = None
        search_adapter = adapter or self._build_search_adapter()
        # 采集到的模型/供应商元数据（实际采样执行后才回填 run 级列）。
        # 取值优先级：首个 answered 观测 > 首个有值的观测；answer_status=failed
        # 的观测（如采集异常）其 model 可能是 "error"，不作为回填来源。
        backfill_model: Optional[str] = None
        backfill_provider: Optional[str] = None
        first_model: Optional[str] = None
        first_provider: Optional[str] = None

        for obs in observations:
            # 单观测元数据捕获：_execute_observation 内部拿到 adapter 的
            # AISearchResult，把 model / provider 暴露到本 dict（实际采样后）。
            captured: dict[str, Optional[str]] = {}
            try:
                outcome = self._execute_observation(
                    sampling_service=sampling_service,
                    run=run,
                    obs=obs,
                    tracker_id=tracker_id,
                    brand=brand,
                    aliases=aliases,
                    competitor_domains=competitor_domains,
                    search_adapter=search_adapter,
                    now=now,
                    captured=captured,
                )
                # 回填来源优先级：首个 answered 观测 > 首个有值的观测。
                # answered 观测代表真实模型返回，其 model/provider 最可信；
                # failed/no_answer 仅在尚无 answered 时兜底采用首个有值项。
                cap_model = captured.get("model")
                cap_provider = captured.get("provider")
                if cap_model or cap_provider:
                    if outcome == "answered" and backfill_model is None and backfill_provider is None:
                        backfill_model = cap_model
                        backfill_provider = cap_provider
                    if first_model is None and first_provider is None:
                        first_model = cap_model
                        first_provider = cap_provider
                if outcome == "answered":
                    succeeded += 1
                else:
                    failed += 1
                    if first_failure_summary is None:
                        code, summary = self._failure_reason(run, obs, outcome)
                        first_failure_code = code
                        first_failure_summary = summary
            except Exception as exc:  # noqa: BLE001 — 单观测失败不阻塞整 run
                logger.exception("[ai-visibility] 观测 %s 执行异常", obs.id)
                failed += 1
                obs.status = "failed"
                obs.error = "SAMPLING_EXCEPTION"[:64]
                obs.updated_at = now
                self.repository.save_observation(obs)
                if first_failure_summary is None:
                    first_failure_code = "SAMPLING_EXCEPTION"
                    # 异常原文是唯一可得原因；截断后即为可读中文/英文技术原因
                    first_failure_summary = f"采样执行异常：{str(exc)[:200] or type(exc).__name__}"

        # 实际采样执行之后回填 run 级 provider/model（验收要求：非创建时凭空填）。
        # 取值：首个 answered 观测 > 首个有值观测；两者都无则如实留空（不编造）。
        # 不写迁移去回填存量空行，不用模型名反推 provider，不往 platform 塞模型名。
        resolved_model = backfill_model if backfill_model is not None else first_model
        resolved_provider = backfill_provider if backfill_provider is not None else first_provider
        if resolved_model is not None or resolved_provider is not None:
            run.model = resolved_model
            run.provider = resolved_provider
            self.db.commit()
            self.db.refresh(run)
        # BE-R1-4（C-S4）：把失败原因随终态一并落库（列表据此展示可读原因）
        self._finish_run(
            sampling_service,
            run,
            succeeded,
            failed,
            error_code=first_failure_code,
            error_summary=first_failure_summary,
        )

    def _build_search_adapter(self):
        from backend.services.geo_search_adapter import GEOAISearchAdapter

        return GEOAISearchAdapter()

    def _execute_observation(
        self,
        *,
        sampling_service: Any,
        run: GEOSamplingRun,
        obs: GEOAIObservation,
        tracker_id: int,
        brand: GEOBrandProfile,
        aliases: Optional[list],
        competitor_domains: list[str],
        search_adapter: Any,
        now: datetime,
        captured: dict[str, Optional[str]],
    ) -> str:
        """执行单个观测行；返回 'answered' / 'no_answer' / 'failed'。"""
        question = self.db.query(GEOQuestion).filter(
            GEOQuestion.id == obs.question_id,
            GEOQuestion.user_id == run.user_id,
        ).first()
        if question is None:
            obs.status = "failed"
            obs.error = "QUESTION_MISSING"
            obs.updated_at = now
            self.repository.save_observation(obs)
            return "failed"

        context = {
            "competitors": [c for c in competitor_domains if c],
            "products": None,
            "industry": brand.industry,
        }
        import asyncio

        result = asyncio.run(
            search_adapter.search(
                query=question.question_text,
                brand_name=brand.canonical_name,
                context={k: v for k, v in context.items() if v},
            )
        )

        # 采集异常（adapter 已吞异常 → raw_response.error）
        raw_error = None
        if isinstance(result.raw_response, dict):
            raw_error = result.raw_response.get("error")
        if raw_error:
            code = _map_adapter_error(Exception(str(raw_error)[:200]))
            self._write_failed(
                sampling_service, run, obs, question.id, code, str(raw_error)[:200], now
            )
            return "failed"

        # 采集成功路径：从 adapter 的 AISearchResult 提取模型/供应商元数据。
        # - model：result.model（geo_search_adapter 由 chat 返回体 "model" 键填充）
        # - provider：chat 返回体 "provider" 键，随 raw_response 原样携带
        #   （openai_adapter 等返回 {"provider": ...}）。**绝不**用模型名反推 provider；
        #   返回体缺该键时如实留 None，由 run 级回填判定「provider 不可得」。
        cap_model = (result.model or "").strip() or None
        raw_provider = None
        if isinstance(result.raw_response, dict):
            raw_provider = result.raw_response.get("provider")
        cap_provider = (str(raw_provider).strip() or None) if raw_provider else None
        captured["model"] = cap_model
        captured["provider"] = cap_provider

        answer_text = (result.answer or "").strip()
        if not answer_text or answer_text.startswith("搜索失败:"):
            self._write_no_answer(sampling_service, run, obs, question.id, answer_text, now)
            return "no_answer"

        content = ""
        if isinstance(result.raw_response, dict):
            content = result.raw_response.get("content") or result.raw_response.get("text") or ""
        parse_quality = _classify_parse_quality(content, brand.canonical_name)

        # sources 归一化（模型自报 strings 或 {url,title} 对象；非 URL 丢弃）
        source_rows: list[dict[str, Any]] = []
        detected_by = "model_report" if parse_quality == "structured" else "text_fallback"
        for index, entry in enumerate(result.sources or [], start=1):
            if isinstance(entry, dict):
                url_value = entry.get("url") or entry.get("href")
                title = entry.get("title")
            else:
                url_value = entry
                title = None
            normalized = normalize_source_url(str(url_value)) if url_value else None
            if normalized is None:
                continue
            domain = urllib.parse.urlparse(normalized).hostname or ""
            if domain.startswith("www."):
                domain = domain[4:]
            domain = domain.lower()
            source_rows.append(
                {
                    "url": normalized,
                    "domain": domain,
                    "title": str(title)[:500] if title else None,
                    "position": index,
                    "ownership": classify_ownership(domain, _brand_domain(brand.website_url), competitor_domains),
                    "detected_by": detected_by,
                }
            )
        citation_count = sum(1 for s in source_rows if s["ownership"] == "own")

        # ① GEOSamplingResult（真值回填：brand_mentioned/has_parseable_citation 不再恒 null）
        from backend.schemas.geo_trusted import SamplingResultCreate

        brand_mentioned = bool(result.brand_mentioned)
        brand_rank = result.brand_rank
        has_citation = bool(result.has_citation) or bool(source_rows)
        sampling_result = sampling_service.add_result(
            run.user_id,
            run.id,
            SamplingResultCreate(
                question_id=question.id,
                status="succeeded",
                answer_text=answer_text,
                brand_mentioned=brand_mentioned,
                brand_rank=brand_rank,
                has_parseable_citation=has_citation,
                verified_fact_correct=0,
                verified_fact_total=0,
                parser_version=AI_VISIBILITY_PARSER_VERSION,
                raw_metadata={
                    "schema_version": 1,
                    "ai_visibility": True,
                    "parse_quality": parse_quality,
                    "model": result.model,
                },
                sampled_at=now,
            ),
        )

        # ② observation 回填
        obs.result_id = sampling_result.id
        obs.status = "completed"
        obs.answer_status = "answered"
        obs.brand_mentioned = brand_mentioned
        obs.brand_rank = brand_rank
        obs.citation_count = citation_count
        obs.parse_quality = parse_quality
        obs.parser_version = AI_VISIBILITY_PARSER_VERSION
        obs.collected_at = now
        obs.error = None
        obs.updated_at = now
        self.repository.save_observation(obs)

        # ③ sources 落表
        from backend.models.geo_trusted_models import GEOAISource

        sources = [
            GEOAISource(
                user_id=run.user_id,
                observation_id=obs.id,
                run_id=run.id,
                url=s["url"],
                domain=s["domain"],
                title=s["title"],
                position=s["position"],
                ownership=s["ownership"],
                detected_by=s["detected_by"],
                created_at=now,
            )
            for s in source_rows
        ]
        self.repository.add_sources(sources)

        # ④ 证据附件（raw_response JSON）
        try:
            raw_json = json.dumps(result.raw_response, ensure_ascii=False, default=str)
            from backend.schemas.geo_trusted import EvidenceAttachmentCreate
            import hashlib as _hashlib

            raw_hash = _hashlib.sha256(raw_json.encode("utf-8")).hexdigest()
            sampling_service.add_evidence(
                run.user_id,
                EvidenceAttachmentCreate(
                    run_id=run.id,
                    result_id=sampling_result.id,
                    evidence_type="raw_response",
                    storage_key=f"run_{run.id}/q_{question.id}.json",
                    content=raw_json.encode("utf-8"),
                    mime_type="application/json",
                    retention_until=now + timedelta(days=90),
                ),
            )
        except Exception:  # noqa: BLE001 — 证据附件失败不影响观测/来源主链路
            logger.exception("[ai-visibility] 证据附件写入失败 run=%s obs=%s", run.id, obs.id)
        return "answered"

    def _write_failed(
        self,
        sampling_service: Any,
        run: GEOSamplingRun,
        obs: GEOAIObservation,
        question_id: int,
        error_code: str,
        error_summary: str,
        now: datetime,
    ) -> None:
        from backend.schemas.geo_trusted import SamplingResultCreate

        sampling_service.add_result(
            run.user_id,
            run.id,
            SamplingResultCreate(
                question_id=question_id,
                status="failed",
                brand_mentioned=None,
                brand_rank=None,
                has_parseable_citation=None,
                verified_fact_correct=0,
                verified_fact_total=0,
                parser_version=AI_VISIBILITY_PARSER_VERSION,
                error_code=error_code[:64],
                error_summary=error_summary[:200],
                sampled_at=now,
            ),
        )
        obs.status = "failed"
        obs.error = error_code[:64]
        obs.updated_at = now
        self.repository.save_observation(obs)

    def _write_no_answer(
        self,
        sampling_service: Any,
        run: GEOSamplingRun,
        obs: GEOAIObservation,
        question_id: int,
        answer_text: str,
        now: datetime,
    ) -> None:
        from backend.schemas.geo_trusted import SamplingResultCreate

        sampling_service.add_result(
            run.user_id,
            run.id,
            SamplingResultCreate(
                question_id=question_id,
                status="unparseable",
                answer_text=answer_text or None,
                brand_mentioned=False,
                brand_rank=None,
                has_parseable_citation=False,
                verified_fact_correct=0,
                verified_fact_total=0,
                parser_version=AI_VISIBILITY_PARSER_VERSION,
                error_code="EMPTY_RESPONSE",
                error_summary="适配器未返回有效答案",
                sampled_at=now,
            ),
        )
        obs.status = "completed"
        obs.answer_status = "no_answer"
        obs.brand_mentioned = False
        obs.citation_count = 0
        obs.parse_quality = "none"
        obs.collected_at = now
        obs.updated_at = now
        self.repository.save_observation(obs)

    def _finish_run(
        self,
        sampling_service: Any,
        run: GEOSamplingRun,
        succeeded: int,
        failed: int,
        *,
        error_code: Optional[str] = None,
        error_summary: Optional[str] = None,
    ) -> None:
        """把运行推进到终态，并**同时**写入可读失败原因（C-S4）。

        修复前只迁移 status ⇒ 追踪器运行列表「失败 0/1」却没有任何原因可读，
        用户无法判断该去配 AI 模型 / 适配器 / 启用问题。失败/部分失败必须带原因，
        成功不得残留旧原因（否则成功后仍显示上次的失败原因）。
        """
        if succeeded == 0 and failed > 0:
            final_status = "failed"
        elif failed > 0:
            final_status = "partial_failed"
        elif succeeded > 0:
            final_status = "succeeded"
        else:
            # 0 成功 0 失败且带原因 ⇒ 无任何可执行工作，判 failed（⛔ 不谎报「成功 0/0」）
            final_status = "failed" if error_code else "succeeded"

        if final_status == "succeeded":
            # 成功清空原因：避免上一次失败的 error_* 残留造成「成功却显示失败原因」
            final_code: Optional[str] = None
            final_summary: Optional[str] = None
        else:
            final_code = error_code or "SAMPLING_FAILED"
            final_summary = (
                error_summary
                or f"共 {succeeded + failed} 个观测，成功 {succeeded} 个、失败 {failed} 个；"
                "适配器未返回可读原因，请检查后端服务日志"
            )
            final_summary = final_summary[:2000]

        sampling_service.update_run_status(
            run.user_id,
            run.id,
            final_status,
            now=datetime.now(timezone.utc),
            error_code=final_code,
            error_summary=final_summary,
            # 成功必须显式清空旧原因（None 只是「不写」，不等于写成 NULL）
            clear_errors=(final_status == "succeeded"),
        )
        logger.info(
            "[ai-visibility] Run %s 完成: %s（answered=%d failed=%d）",
            run.id, final_status, succeeded, failed,
        )

    def _failure_reason(
        self,
        run: GEOSamplingRun,
        obs: GEOAIObservation,
        outcome: str,
    ) -> tuple[str, str]:
        """取单条观测失败的可读原因（code, summary）。

        取值优先级：观测对应的采样结果行 error_*（真实原因，如「未配置任何AI模型」）
        > 观测 error 码映射出的中文解释 > 通用兜底。
        ⛔ 不编造：都没有时如实说明「未返回可读原因」。
        """
        code: Optional[str] = None
        summary: Optional[str] = None

        if obs.result_id:
            row = self.db.query(GEOSamplingResult).filter(
                GEOSamplingResult.id == obs.result_id,
                GEOSamplingResult.user_id == run.user_id,
            ).first()
            if row is not None:
                code = (row.error_code or "").strip() or None
                summary = (row.error_summary or "").strip() or None

        if code is None:
            code = (obs.error or "").strip() or ("NO_ANSWER" if outcome == "no_answer" else "SAMPLING_FAILED")
        if summary is None:
            summary = _OBS_ERROR_CN.get(code)

        if summary:
            return code, summary[:2000]
        return code, f"观测 {obs.id} 失败（{code}），适配器未返回可读原因"


class GeoAIVisibilityError(RuntimeError):
    """AI Visibility 业务错误（路由层翻译为统一错误响应）。"""

    def __init__(self, message: str, error_code: str, status_code: int = 409) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code