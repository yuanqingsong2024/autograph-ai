"""AI 可见度追踪（AI Visibility Tracking）P0 的 Pydantic DTO。

对齐架构方案 workspace/t_a75fcd9b 配档 §B（V-01～V-10）与 §D（L2 人工核实）。
语言红线（架构方案 §10）：字段名与描述使用「品牌提及（mentions）/ 引用来源
（citations）」表述；不出现 Appearance Rate / Mention Rate / 「已被 AI 引用」
等效表述；observe 相关数据不出现在本模块。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

# =============================================================================
# 追踪器 CRUD（V-01 / V-02 / V-03 / V-04）
# =============================================================================

AI_VISIBILITY_SUPPORTED_ENGINES = ("own_model_api",)
AI_VISIBILITY_SCHEDULE_INTERVALS = ("daily", "weekly", "monthly")
AI_VISIBILITY_VERIFICATION_STATUSES = ("unverified", "user_verified", "rejected")

# 引擎技术码 → 可读文案映射（唯一事实源）。
# 为什么：前端不应直接渲染技术字段名（如 own_model_api），
# 接口统一附带可读名，前端与接口口径一致、避免未翻译代码外泄。
AI_VISIBILITY_ENGINE_LABELS: Dict[str, str] = {
    "own_model_api": "自有模型 API",
}


def ai_visibility_engine_label(engine: Optional[str]) -> str:
    """返回引擎可读文案；未知引擎兜底为原值，避免出现空文案。"""
    if not engine:
        return ""
    return AI_VISIBILITY_ENGINE_LABELS.get(engine, engine)


class AITrackerCreate(BaseModel):
    """创建追踪器（V-01）。"""

    campaign_id: int = Field(..., description="所属 campaign（须属当前用户）")
    brand_profile_id: Optional[int] = Field(None, description="品牌档案；缺省取 campaign 已绑品牌")
    name: str = Field(..., min_length=1, max_length=200, description="追踪器名称（同 campaign 内唯一）")
    question_set_id: int = Field(..., description="冻结问题集（须属当前用户且属 campaign）")
    engines: Optional[List[str]] = Field(
        None, description="引擎列表；P0 仅支持 own_model_api，默认该值"
    )
    schedule_interval: Literal["daily", "weekly", "monthly"] = Field(
        "weekly", description="运行周期"
    )

    @field_validator("engines")
    @classmethod
    def _validate_engines(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return v
        # ⚠️ 不支持引擎/空列表不在 Pydantic 层拦截：分别由 router 层与
        # service 层翻译为 GEO_AI_VISIBILITY_UNSUPPORTED（422）与
        # GEO_AI_TRACKER_INVALID_STATE（409），Pydantic 拦截会丢失错误码。
        return list(dict.fromkeys(v))


class AITrackerPromptPatch(BaseModel):
    """单条 prompt 补丁（V-04）。"""

    question_id: int = Field(..., description="问题 ID")
    topic: Optional[str] = Field(None, min_length=1, max_length=100)
    paused: Optional[bool] = None
    archived: Optional[bool] = None


class AITrackerPatch(BaseModel):
    """更新追踪器（V-04）。"""

    enabled: Optional[bool] = None
    engines: Optional[List[str]] = Field(None, description="须非空且仅 P0 支持引擎")
    schedule_interval: Optional[Literal["daily", "weekly", "monthly"]] = None
    prompt_patches: Optional[List[AITrackerPromptPatch]] = None

    @field_validator("engines")
    @classmethod
    def _validate_engines(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return v
        # ⚠️ 不支持引擎/空列表不在 Pydantic 层拦截：分别由 router 层与
        # service 层翻译为 GEO_AI_VISIBILITY_UNSUPPORTED（422）与
        # GEO_AI_TRACKER_INVALID_STATE（409），Pydantic 拦截会丢失错误码。
        return list(dict.fromkeys(v))


class GeoAITrackerOut(BaseModel):
    """追踪器输出（V-01/V-02/V-03 复用）。"""

    id: int
    campaign_id: int
    brand_profile_id: int
    name: str
    engines: List[str]
    location_code: Optional[int] = None
    language_code: Optional[str] = None
    schedule_interval: str
    enabled: bool
    next_run_at: Optional[datetime] = None
    last_run_id: Optional[int] = None
    last_skip_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class TrackerPromptOut(BaseModel):
    """追踪器 prompt（V-03）。"""

    id: int
    question_id: int
    text: str = Field(..., description="问题文本（来自冻结问题集，只读展示）")
    topic: str
    branded: bool
    paused: bool
    archived: bool


class TrackerBrandOut(BaseModel):
    """追踪器品牌（V-03）。"""

    name: str
    domain: Optional[str] = None
    own: bool = True
    aliases: List[str] = Field(default_factory=list)
    website_url: Optional[str] = None


class TrackerRecentRunOut(BaseModel):
    """最近运行（V-03）。"""

    id: int
    status: str
    trigger: str  # baseline / scheduled / manual
    provider: Optional[str] = Field(None, description="实际采样供应商（采集后回填；不可得时留空）")
    model: Optional[str] = Field(None, description="实际采样模型（采集后回填）")
    expected: int
    completed: int
    failed: int
    pending: int
    created_at: datetime


class TrackerDetailOut(BaseModel):
    """追踪器详情（V-03 data）。"""

    configured: bool
    tracker: GeoAITrackerOut
    topics: List[str]
    prompts: List[TrackerPromptOut]
    brands: List[TrackerBrandOut]
    engines: List[str]
    recent_runs: List[TrackerRecentRunOut]


class TrackerListOut(BaseModel):
    """追踪器列表（V-02 data）。"""

    trackers: List[GeoAITrackerOut]
    total: int
    limit: int
    offset: int


class TrackerPatchOut(BaseModel):
    """追踪器更新输出（V-04 data）。"""

    tracker: GeoAITrackerOut
    updated: int
    skipped: int


# =============================================================================
# 运行（V-05 / V-06）
# =============================================================================


class AITrackerRunCreate(BaseModel):
    """发起手动运行（V-05）。"""

    purpose: Literal["ad_hoc"] = Field(
        "ad_hoc", description="P0 仅 ad_hoc（手动触发）；baseline/retest 由调度 worker 填写"
    )
    max_cost: Optional[float] = Field(
        None, ge=0, description="本轮仅记录不强制（成本上限属 V-11 范畴，字段预留）"
    )


class TrackerRunCreatedOut(BaseModel):
    """运行创建结果（V-05 data）。"""

    run: Dict[str, Any]


class TrackerRunRowOut(BaseModel):
    """运行行（V-06）。"""

    id: int
    status: str
    trigger: str  # baseline / scheduled / manual
    expected: int
    completed: int
    failed: int
    pending: int
    created_at: datetime


class TrackerRunListOut(BaseModel):
    """运行列表（V-06 data）。"""

    runs: List[TrackerRunRowOut]
    total: int
    limit: int
    offset: int


# =============================================================================
# 结果（V-07）
# =============================================================================


class GeoAIBrandMentionOut(BaseModel):
    """品牌提及（V-07 行 brands[]）。"""

    name: str
    domain: Optional[str] = None
    own: bool = True
    mentioned: bool
    cited: bool
    first_mention_offset: Optional[int] = None
    verification: str = "unverified"


class GeoAIObservationOut(BaseModel):
    """观测行（V-07 行）。"""

    id: int
    run_id: int
    prompt_id: int
    prompt: str
    topic: str
    branded: bool
    engine: str
    status: str  # pending/completed/failed
    answer_status: Optional[str] = None  # answered/no_answer
    brands: List[GeoAIBrandMentionOut]
    citation_count: int
    collected_at: Optional[datetime] = None
    error: Optional[str] = None


class CoverageOut(BaseModel):
    """覆盖率（V-07 与 V-10 复用）。"""

    expected: int
    completed: int
    no_answer: int
    failed: int
    pending: int


class GeoAIBrandSummary(BaseModel):
    """品牌汇总（V-07 summaries[]）。"""

    name: str
    domain: Optional[str] = None
    own: bool = True
    answers: int
    mentions: int
    citations: int
    position_total: int
    position_count: int


class ResultsOut(BaseModel):
    """结果查询（V-07 data）。"""

    rows: List[GeoAIObservationOut]
    coverage: CoverageOut
    summaries: List[GeoAIBrandSummary]


# =============================================================================
# 答案回看（V-08）与来源（V-09）
# =============================================================================


class BrandMentionSpanOut(BaseModel):
    """品牌提及 span（V-08）。"""

    start: int
    end: int


class AnswerOut(BaseModel):
    """答案回看（V-08 data）。"""

    observation: GeoAIObservationOut
    answer_text: str
    sources: List[Dict[str, Any]]
    brand_mentions_spans: List[BrandMentionSpanOut]


class SourceOut(BaseModel):
    """来源行（V-09）。"""

    id: int
    url: str
    domain: str
    title: Optional[str] = None
    position: Optional[int] = None
    ownership: str  # own/competitor/other


class SourceListOut(BaseModel):
    """来源列表（V-09 data）。"""

    rows: List[SourceOut]
    total: int


# =============================================================================
# 趋势（V-10）
# =============================================================================


class TrendCoverageOut(BaseModel):
    """单期覆盖率（V-10）。"""

    runs: int
    expected: int
    answered: int
    no_answer: int
    failed: int


class TrendPeriodOut(BaseModel):
    """单期（V-10 current/previous）。"""

    start: datetime
    end: datetime
    coverage: TrendCoverageOut


class TrendMetricOut(BaseModel):
    """单指标（mention/citation，V-10）。"""

    current: Optional[float] = None
    previous: Optional[float] = None
    change: Optional[float] = None
    matched_cells: int = 0
    current_cells: int = 0
    previous_cells: int = 0


class TrendEngineOut(BaseModel):
    """按引擎分组（V-10 engines[]）。"""

    engine: str
    mentions: TrendMetricOut
    citations: TrendMetricOut


class TrendRunOut(BaseModel):
    """按运行（V-10 runs[]；字段为内部数值，描述用中文口径）。"""

    run_id: int
    created_at: datetime
    provider: Optional[str] = Field(None, description="该 run 的实际采样供应商（采集后回填；不可得时留空）")
    model: Optional[str] = Field(None, description="该 run 的实际采样模型（采集后回填）")
    mention_rate: Optional[float] = Field(None, description="该 run 的品牌提及比例")
    citation_rate: Optional[float] = Field(None, description="该 run 的引用来源比例")
    coverage: TrendCoverageOut


class TrendOut(BaseModel):
    """趋势（V-10 data）。"""

    days: int
    comparison: str  # no_data/no_previous/scope_changed/incomplete/comparable
    current: TrendPeriodOut
    previous: Optional[TrendPeriodOut] = None
    mentions: TrendMetricOut
    citations: TrendMetricOut
    engines: List[TrendEngineOut]
    runs: List[TrendRunOut]


# =============================================================================
# L2 人工核实（§7 端点）
# =============================================================================


class ObservationVerifyRequest(BaseModel):
    """人工标注（对齐 citation/verify 三态语义）。"""

    status: Literal["unverified", "user_verified", "rejected"]
    evidence_url: Optional[str] = Field(None, max_length=1000)
    evidence_note: Optional[str] = Field(None, max_length=2000)
    platform_label: Optional[str] = Field(None, max_length=100)


class ObservationVerifyOut(BaseModel):
    """标注结果（§7 端点 data）。"""

    observation_id: int
    verification_status: str
    verification_platform: Optional[str] = None
    verification_evidence_url: Optional[str] = None
    verification_note: Optional[str] = None
    verified_at: Optional[datetime] = None