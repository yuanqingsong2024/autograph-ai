"""
可信 GEO 闭环 Pydantic DTO 定义

严格遵循设计第 9 节 API 契约：
- 所有响应使用 BaseResponse(success, message, data, error_code, request_id)
- 写端点使用 Idempotency-Key + request_hash
- 条件更新使用 If-Match
- 列表响应为 {items, total, limit, offset}
- 时间为 UTC RFC 3339
- 响应不包含浏览器或模型凭据
"""

from datetime import date, datetime
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, field_validator
import re


# =============================================================================
# 错误码定义
# =============================================================================

class GEOErrorCode:
    """GEO 稳定错误码 — 设计 9.2"""
    NOT_FOUND = "GEO_NOT_FOUND"
    BRAND_CONFLICT = "GEO_BRAND_CONFLICT"
    INVALID_FILTER = "GEO_INVALID_FILTER"
    PRECONDITION_FAILED = "GEO_PRECONDITION_FAILED"
    KNOWLEDGE_BASE_CONFLICT = "GEO_KNOWLEDGE_BASE_CONFLICT"
    INVALID_ENTRY_TYPE = "GEO_INVALID_ENTRY_TYPE"
    EVIDENCE_REQUIRED = "GEO_EVIDENCE_REQUIRED"
    KNOWLEDGE_INVALID_STATE = "GEO_KNOWLEDGE_INVALID_STATE"
    SNAPSHOT_INELIGIBLE_REVISION = "GEO_SNAPSHOT_INELIGIBLE_REVISION"
    QUESTION_SET_CONFLICT = "GEO_QUESTION_SET_CONFLICT"
    QUESTION_SET_HASH_CONFLICT = "GEO_QUESTION_SET_HASH_CONFLICT"  # 409 内容完全相同 ⇒ set_hash 唯一约束冲突
    QUESTION_SET_NOT_FROZEN = "GEO_QUESTION_SET_NOT_FROZEN"  # 409 问题集未冻结，不能用于建追踪器
    QUESTION_SET_IMMUTABLE = "GEO_QUESTION_SET_IMMUTABLE"
    EMPTY_QUESTION_SET = "GEO_EMPTY_QUESTION_SET"
    INVALID_SOURCE_TYPE = "GEO_INVALID_SOURCE_TYPE"
    CREDENTIAL_NOT_CONFIGURED = "GEO_CREDENTIAL_NOT_CONFIGURED"
    SAMPLING_INVALID_STATE = "GEO_SAMPLING_INVALID_STATE"
    IMPORT_SCHEMA_INVALID = "GEO_IMPORT_SCHEMA_INVALID"
    IMPORT_ROW_INVALID = "GEO_IMPORT_ROW_INVALID"
    BROWSER_DISABLED = "GEO_BROWSER_DISABLED"
    BROWSER_DOMAIN_DENIED = "GEO_BROWSER_DOMAIN_DENIED"
    ADAPTER_UNAVAILABLE = "GEO_ADAPTER_UNAVAILABLE"
    NEEDS_USER_ACTION = "GEO_NEEDS_USER_ACTION"
    INVALID_GENERATION_TYPE = "GEO_INVALID_GENERATION_TYPE"
    QUALITY_GATE_FAILED = "GEO_QUALITY_GATE_FAILED"
    UNSUPPORTED_FACT = "GEO_UNSUPPORTED_FACT"
    ASSET_INVALID_STATE = "GEO_ASSET_INVALID_STATE"
    VERSION_IMMUTABLE = "GEO_VERSION_IMMUTABLE"
    PUBLICATION_INVALID_STATE = "GEO_PUBLICATION_INVALID_STATE"
    COMPARISON_INCOMPATIBLE = "GEO_COMPARISON_INCOMPATIBLE"
    INVALID_REPORT_SCOPE = "GEO_INVALID_REPORT_SCOPE"
    IDEMPOTENCY_CONFLICT = "GEO_IDEMPOTENCY_CONFLICT"
    SAMPLING_CONFLICT = "GEO_SAMPLING_CONFLICT"
    # CORE-EEAT（v20.2.0 content-quality-auditor）门禁错误码（2026-11-12 新增）
    # 语义：verdict==BLOCK（≥2 否决 C01/R10/T04）⇒ 送审被拒（409，沿 AssetReviewError 映射）
    CORE_EEAT_BLOCKED = "GEO_CORE_EEAT_BLOCKED"
    # 防御性：core_eeat 存在但 UNDECIDED 且请求「当作已通过」类动作（正常路径不应出现）
    CORE_EEAT_UNDECIDED = "GEO_CORE_EEAT_UNDECIDED"
    # 审计 API 在 runtime 不可用时随 200+core_eeat（NOT_SCORED/BLOCKED）落库返回
    CORE_EEAT_RUNTIME_UNAVAILABLE = "GEO_CORE_EEAT_RUNTIME_UNAVAILABLE"
    # ── AI 可见度追踪（AI Visibility Tracking，2026-11-13 新增）──
    AI_TRACKER_CONFLICT = "GEO_AI_TRACKER_CONFLICT"                  # 409 同 campaign 重名 / prompt 重复绑定
    AI_TRACKER_NOT_CONFIGURED = "GEO_AI_TRACKER_NOT_CONFIGURED"      # 409 无 active prompts / engines 空即发起 run
    AI_TRACKER_RUN_IN_PROGRESS = "GEO_AI_TRACKER_RUN_IN_PROGRESS"    # 409 已有 queued/running run
    AI_TRACKER_INVALID_STATE = "GEO_AI_TRACKER_INVALID_STATE"        # 409 其余状态机冲突（如 engines 置空）
    AI_VISIBILITY_UNSUPPORTED = "GEO_AI_VISIBILITY_UNSUPPORTED"      # 422 engines/location/language 用了 P0 不支持枚举
    AI_OBSERVATION_INVALID = "GEO_AI_OBSERVATION_INVALID"            # 422 L2 标注状态非法 / user_verified 缺证据
    # BE-2（C-S3）：指标计算等未预期服务端错误，不再把底层异常串当文案回传
    INTERNAL_ERROR = "GEO_INTERNAL_ERROR"


# =============================================================================
# 通用 DTO
# =============================================================================

class BaseResponse(BaseModel):
    """统一响应 — 设计 9.2"""
    success: bool = True
    message: str = "操作成功"
    data: Optional[Any] = None
    error_code: Optional[str] = None
    request_id: Optional[str] = None


class PaginatedList(BaseModel):
    """分页列表 — 设计 9.1"""
    items: List[Any]
    total: int
    limit: int
    offset: int


# =============================================================================
# 品牌与 Campaign DTO
# =============================================================================

class BrandCreate(BaseModel):
    """创建品牌 — 设计 9.3"""
    campaign_name: str = Field(..., min_length=1, max_length=200)
    canonical_name: str = Field(..., min_length=1, max_length=200)
    website_url: Optional[str] = Field(None, max_length=1000)
    locale: str = Field(default="zh-CN", max_length=16)
    aliases: Optional[List[str]] = None

    @field_validator("website_url")
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("URL 必须以 http:// 或 https:// 开头")
        return v


class BrandPatch(BaseModel):
    """更新品牌 — 设计 9.3"""
    canonical_name: Optional[str] = Field(None, min_length=1, max_length=200)
    website_url: Optional[str] = Field(None, max_length=1000)
    aliases: Optional[List[str]] = None
    industry: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None

    @field_validator("website_url")
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("URL 必须以 http:// 或 https:// 开头")
        return v


class CampaignBrief(BaseModel):
    """Campaign 摘要"""
    client_name: str | None = None
    id: int
    name: str
    status: str
    locale: str
    created_at: datetime


class BrandDetail(BaseModel):
    """品牌详情 — 设计 9.3"""
    campaign: CampaignBrief
    brand: dict  # GEOBrandProfile 的 dict 表示


class BrandList(BaseModel):
    """品牌列表"""
    items: List[BrandDetail]
    total: int
    limit: int
    offset: int


# =============================================================================
# 知识库 DTO
# =============================================================================

class KnowledgeBaseCreate(BaseModel):
    """创建知识库"""
    name: str = Field(..., min_length=1, max_length=200)
    locale: str = Field(default="zh-CN", max_length=16)


class KnowledgeBaseResponse(BaseModel):
    """知识库响应"""
    id: int
    campaign_id: int
    brand_profile_id: int
    name: str
    locale: str
    status: str
    created_at: datetime


class KnowledgeBaseList(BaseModel):
    """知识库列表"""
    items: List[KnowledgeBaseResponse]
    total: int
    limit: int
    offset: int


class KnowledgeEntryCreate(BaseModel):
    """创建知识条目"""
    entry_key: str = Field(..., min_length=1, max_length=160)
    entry_type: str = Field(...)
    title: str = Field(..., min_length=1, max_length=300)

    @field_validator("entry_type")
    @classmethod
    def validate_entry_type(cls, v: str) -> str:
        valid_types = {
            "brand_fact", "product", "service", "case",
            "qualification", "prohibited_claim", "competitor",
        }
        if v not in valid_types:
            raise ValueError(f"entry_type 必须是 {valid_types} 之一")
        return v


class KnowledgeEntryPatch(BaseModel):
    """更新知识条目"""
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    is_active: Optional[bool] = None


class KnowledgeEntryResponse(BaseModel):
    """知识条目响应"""
    id: int
    knowledge_base_id: int
    entry_key: str
    entry_type: str
    title: str
    is_active: bool
    created_at: datetime


class KnowledgeEntryList(BaseModel):
    """知识条目列表"""
    items: List[KnowledgeEntryResponse]
    total: int
    limit: int
    offset: int


class KnowledgeEntryDetail(BaseModel):
    """知识条目详情（含修订）"""
    entry: KnowledgeEntryResponse
    revisions: List[dict] = []


class RevisionCreate(BaseModel):
    """创建修订"""
    content: str = Field(..., min_length=1)
    valid_from: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    source_ids: List[int] = Field(default_factory=list)


class RevisionResponse(BaseModel):
    """修订响应"""
    id: int
    entry_id: int
    revision_no: int
    content_hash: str
    review_status: str
    valid_from: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    created_at: datetime


class RevisionDetail(BaseModel):
    """修订详情"""
    id: int
    entry_id: int
    revision_no: int
    content: str
    content_hash: str
    review_status: str
    valid_from: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    submitted_by: Optional[int] = None
    reviewed_by: Optional[int] = None
    submitted_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    review_reason: Optional[str] = None
    created_by: int
    created_at: datetime
    sources: List[dict] = []


class ReviewSubmit(BaseModel):
    """提交审核"""
    pass  # 无额外参数


class RevisionReview(BaseModel):
    """审核修订"""
    decision: Literal["approve", "reject"]
    reason: str = Field(..., min_length=1, max_length=2000)


class RevisionExpire(BaseModel):
    """过期修订"""
    reason: str = Field(..., min_length=1, max_length=2000)


class SourceCreate(BaseModel):
    """创建来源"""
    source_type: Literal["url", "file", "manual_record"]
    title: str = Field(..., min_length=1, max_length=500)
    publisher: Optional[str] = Field(None, max_length=300)
    source_url: Optional[str] = Field(None, max_length=1000)
    content_hash: str = Field(..., min_length=1, max_length=64)
    published_at: Optional[datetime] = None

    @field_validator("source_url")
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("URL 必须以 http:// 或 https:// 开头")
        return v


class KnowledgeSourceResponse(BaseModel):
    """来源响应"""
    id: int
    knowledge_base_id: int
    source_type: str
    title: str
    publisher: Optional[str] = None
    source_url: Optional[str] = None
    content_hash: str
    created_at: datetime


class KnowledgeSourceList(BaseModel):
    """来源列表"""
    items: List[KnowledgeSourceResponse]
    total: int
    limit: int
    offset: int


class SnapshotCreate(BaseModel):
    """创建快照"""
    revision_ids: List[int] = Field(..., min_length=1)


class SnapshotResponse(BaseModel):
    """快照响应"""
    id: int
    campaign_id: int
    knowledge_base_id: int
    snapshot_hash: str
    member_count: int
    created_by: int
    created_at: datetime


class SnapshotDetail(BaseModel):
    """快照详情"""
    id: int
    campaign_id: int
    knowledge_base_id: int
    snapshot_hash: str
    member_count: int
    member_manifest: dict
    created_by: int
    created_at: datetime


# =============================================================================
# 问题集 DTO
# =============================================================================

class QuestionSetCreate(BaseModel):
    """创建问题集"""
    name: str = Field(..., min_length=1, max_length=200)
    locale: str = Field(default="zh-CN", max_length=16)


class QuestionSetResponse(BaseModel):
    """问题集响应"""
    id: int
    campaign_id: int
    brand_profile_id: int
    name: str
    locale: str
    version: int
    status: str
    set_hash: Optional[str] = None
    created_at: datetime


class QuestionSetList(BaseModel):
    """问题集列表"""
    items: List[QuestionSetResponse]
    total: int
    limit: int
    offset: int


class QuestionSetDetail(BaseModel):
    """问题集详情"""
    id: int
    campaign_id: int
    name: str
    locale: str
    version: int
    status: str
    set_hash: Optional[str] = None
    frozen_by: Optional[int] = None
    frozen_at: Optional[datetime] = None
    created_at: datetime
    questions: List[dict] = []


class QuestionCreate(BaseModel):
    """创建问题"""
    text: str = Field(..., min_length=1)
    locale: str = Field(default="zh-CN", max_length=16)
    intent: str = Field(..., max_length=64)
    target_entity: Optional[str] = Field(None, max_length=200)
    position: int = Field(..., ge=1)


class QuestionPatch(BaseModel):
    """更新问题"""
    text: Optional[str] = Field(None, min_length=1)
    intent: Optional[str] = Field(None, max_length=64)
    target_entity: Optional[str] = Field(None, max_length=200)
    position: Optional[int] = Field(None, ge=1)
    is_active: Optional[bool] = None


class QuestionResponse(BaseModel):
    """问题响应"""
    id: int
    question_set_id: int
    position: int
    question_text: str
    question_hash: str
    locale: str
    intent: str
    target_entity: Optional[str] = None
    is_active: bool
    created_at: datetime


class QuestionSetFreeze(BaseModel):
    """冻结问题集"""
    pass  # 无额外参数


# =============================================================================
# 采样 DTO
# =============================================================================

class SamplingRunCreate(BaseModel):
    """创建采样运行"""
    campaign_id: int
    question_set_id: int
    source_type: Literal["model_api", "manual_import", "browser_automation", "generic_web_search"]
    adapter_config_ref: str = Field(..., max_length=200)
    purpose: Literal["baseline", "retest", "ad_hoc"] = "ad_hoc"
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None


class SamplingResultCreate(BaseModel):
    """创建不可变采样结果"""
    question_id: int
    status: Literal["succeeded", "failed", "cancelled", "needs_user_action", "unparseable"]
    answer_text: Optional[str] = None
    brand_mentioned: Optional[bool] = None
    brand_rank: Optional[int] = Field(None, ge=1)
    has_parseable_citation: Optional[bool] = None
    verified_fact_correct: int = Field(default=0, ge=0)
    verified_fact_total: int = Field(default=0, ge=0)
    parser_version: str = Field(..., min_length=1, max_length=64)
    raw_metadata: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = Field(None, max_length=64)
    error_summary: Optional[str] = None
    sampled_at: datetime


class EvidenceAttachmentCreate(BaseModel):
    """创建不可变证据附件"""
    run_id: int
    result_id: Optional[int] = None
    evidence_type: Literal["raw_response", "screenshot", "import_file", "provider_receipt", "source_file"]
    storage_key: str = Field(..., min_length=1, max_length=500)
    content: bytes = Field(..., min_length=1, exclude=True)
    mime_type: str = Field(..., min_length=1, max_length=100)
    encryption_key_ref: Optional[str] = Field(None, max_length=200)
    retention_until: datetime
    metadata_json: Optional[Dict[str, Any]] = None


class SamplingRunResponse(BaseModel):
    """采样运行响应"""
    id: int
    campaign_id: int
    question_set_id: int
    source_type: str
    status: str
    purpose: str
    total_count: int
    succeeded_count: int
    failed_count: int
    # BE-R1-4（C-S4）：失败原因随创建/取消响应一并下发，避免「失败」无原因
    error_code: Optional[str] = None
    error_summary: Optional[str] = None
    created_at: datetime


class SamplingRunDetail(BaseModel):
    """采样运行详情"""
    baseline_run_id: Optional[int] = None
    id: int
    campaign_id: int
    question_set_id: int
    question_set_version: int
    set_hash: str
    source_type: str
    provider: Optional[str] = None
    platform: Optional[str] = None
    model: Optional[str] = None
    sample_label: str
    purpose: str
    status: str
    window_start: datetime
    window_end: datetime
    total_count: int
    succeeded_count: int
    failed_count: int
    error_code: Optional[str] = None
    error_summary: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime


class RunCancel(BaseModel):
    """取消运行"""
    reason: Optional[str] = Field(None, max_length=2000)


class SamplingResultList(BaseModel):
    """采样结果列表"""
    items: List[dict]
    total: int
    limit: int
    offset: int


class SamplingResultDetail(BaseModel):
    """采样结果详情"""
    id: int
    run_id: int
    question_id: int
    source_type: str
    provider: Optional[str] = None
    platform: Optional[str] = None
    model: Optional[str] = None
    status: str
    answer_text: Optional[str] = None
    answer_hash: Optional[str] = None
    brand_mentioned: Optional[bool] = None
    brand_rank: Optional[int] = None
    has_parseable_citation: Optional[bool] = None
    verified_fact_correct: int
    verified_fact_total: int
    error_code: Optional[str] = None
    error_summary: Optional[str] = None
    sampled_at: datetime
    created_at: datetime
    evidence: List[dict] = []


class ManualImportResponse(BaseModel):
    """人工导入响应"""
    run_id: int
    import_batch_id: str
    accepted: int
    rejected: int


class ManualImportDetail(BaseModel):
    """人工导入详情"""
    run_id: int
    import_batch_id: str
    question_set_id: int
    declared_platform: Optional[str] = None
    accepted: int
    rejected: int
    results: List[dict] = []


class BrowserAdapterStatus(BaseModel):
    """浏览器适配器状态"""
    configured: bool
    enabled: bool
    last_verified: Optional[datetime] = None


class BrowserAdapterStatusList(BaseModel):
    """浏览器适配器状态列表"""
    adapters: List[dict]


class BrowserAdapterEnable(BaseModel):
    """启用/禁用浏览器适配器"""
    enabled: bool
    credential_ref: Optional[str] = Field(None, max_length=200)


class BrowserAdapterVerify(BaseModel):
    """验证浏览器适配器"""
    pass


class AdapterHealth(BaseModel):
    """适配器健康状态"""
    configured: bool
    enabled: bool
    last_verified: Optional[datetime] = None
    health: str  # healthy/degraded/unhealthy


# =============================================================================
# 生成 DTO
# =============================================================================

class GenerationJobCreate(BaseModel):
    """创建生成任务"""
    campaign_id: int
    knowledge_snapshot_id: int
    question_ids: List[int] = Field(..., min_length=1)
    generation_type: Literal["article", "faq", "product_comparison", "video_script"]
    input_params: Optional[Dict[str, Any]] = None


class GenerationJobResponse(BaseModel):
    """生成任务响应"""
    id: int
    campaign_id: int
    generation_type: str
    status: str
    created_at: datetime


class GenerationJobDetail(BaseModel):
    """生成任务详情"""
    id: int
    campaign_id: int
    knowledge_snapshot_id: int
    question_set_id: int
    question_ids: List[int]
    generation_type: str
    status: str
    quality_report: Optional[dict] = None
    asset_id: Optional[int] = None
    asset_version_id: Optional[int] = None
    error_code: Optional[str] = None
    error_summary: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime


# =============================================================================
# 资产 DTO
# =============================================================================

class AssetReviewSubmit(BaseModel):
    """提交审核"""
    version_id: int


class AssetReview(BaseModel):
    """资产审核"""
    decision: Literal["approve", "reject"]
    reason: str = Field(..., min_length=1, max_length=2000)


class CoreEeaTAuditRequest(BaseModel):
    """CORE-EEAT 审计请求体（方案 §12.1 契约）。

    文案口径（验收 C）：CORE-EEAT 审计为内容质量质检摘要，不保证排名或 AI
    引用；本审计不构成对搜索结果、引用或流量的任何承诺。
    """
    profile: Optional[str] = Field(
        None, max_length=32,
        description="审计 profile（9 选 1：product-review/how-to-guide/comparison/"
                    "landing-page/blog-post/faq-page/alternative/best-of/testimonial）；"
                    "缺省按 content_type 映射，无法映射时用 blog-post",
    )
    content_type: Optional[str] = Field(
        None, max_length=64,
        description="声明的内容类型（用于 profile 映射与 run context）",
    )
    market: str = Field(default="us", max_length=32, description="声明市场/司法辖区")
    observed_at: Optional[date] = Field(
        None, description="证据冻结日期（ISO date）；缺省为当前 UTC 日期",
    )
    items: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="可选的 80 项观察（[{id, state, reason, evidence}]）；"
                    "缺省由系统观察层（模型判定）产出",
    )
    skip_confirmations: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="用户确认跳过未知项的留痕 [{item_id, reason, confirmed_by, confirmed_at}]；"
                    "留痕不改变 run/scorer 输出，仅作人工知悉证据登记",
    )


class AssetDetail(BaseModel):
    """资产详情"""
    id: int
    campaign_id: int
    title: str
    status: str
    current_version_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    versions: List[dict] = []
    publications: List[dict] = []
    monitoring: List[dict] = []


class AssetVersionDetail(BaseModel):
    """资产版本详情"""
    id: int
    asset_id: int
    version: int
    title: str
    content_hash: str
    approval_status: str
    knowledge_snapshot_hash: Optional[str] = None
    quality_report: Optional[dict] = None
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    review_reason: Optional[str] = None
    created_at: datetime


# =============================================================================
# 发布 DTO
# =============================================================================

class PublicationCreate(BaseModel):
    """创建发布执行"""
    asset_version_id: int
    channel: str = Field(..., max_length=100)
    config_ref: Optional[str] = Field(None, max_length=200)


class PublicationExecutionResponse(BaseModel):
    """发布执行响应"""
    id: int
    asset_version_id: int
    channel: str
    status: str
    publish_url: Optional[str] = None
    created_at: datetime


class PublicationExecutionDetail(BaseModel):
    """发布执行详情"""
    id: int
    asset_version_id: int
    channel: str
    status: str
    platform_post_id: Optional[str] = None
    publish_url: Optional[str] = None
    attempt_count: int
    next_attempt_at: Optional[datetime] = None
    error_code: Optional[str] = None
    error_summary: Optional[str] = None
    published_at: Optional[datetime] = None
    created_at: datetime


class ManualPublicationConfirm(BaseModel):
    """人工确认发布"""
    url: Optional[str] = Field(None, max_length=1000)
    evidence_id: Optional[int] = None
    modified_on: date | None = None

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            from urllib.parse import urlsplit
            parsed = urlsplit(v)
            if (parsed.scheme not in ("http", "https") or not parsed.hostname or
                    parsed.username or parsed.password or any(c.isspace() for c in v)):
                raise ValueError("请填写不含账户信息的完整 HTTP(S) 地址")
        return v


# =============================================================================
# 监测 DTO
# =============================================================================

class MonitoringScheduleCreate(BaseModel):
    """创建监测计划"""
    asset_version_id: int
    baseline_run_id: int
    source_types: List[Literal["model_api", "manual_import", "browser_automation", "generic_web_search"]] = Field(..., min_length=1)
    interval_rule: str = Field(..., max_length=100)
    modified_on: date | None = None
    timezone: str = Field(default="Asia/Shanghai", max_length=64)


class MonitoringScheduleResponse(BaseModel):
    """监测计划响应"""
    interval_rule: str = ""
    monthly_scope: dict | None = None
    id: int
    asset_version_id: int
    baseline_run_id: int
    status: str
    next_run_at: Optional[datetime] = None
    created_at: datetime


class MonitoringScheduleList(BaseModel):
    """监测计划列表"""
    items: List[MonitoringScheduleResponse]
    total: int
    limit: int
    offset: int


class SchedulePatch(BaseModel):
    """更新监测计划"""
    status: Optional[Literal["active", "paused", "completed"]] = None
    interval_rule: Optional[str] = Field(None, max_length=100)


class MonitoringRunCreate(BaseModel):
    """创建监测运行"""
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None


# =============================================================================
# 指标 DTO
# =============================================================================

class MetricValue(BaseModel):
    """指标值"""
    value: Optional[float] = None
    measured: bool = False
    numerator: int = 0
    denominator: int = 0
    excluded: int = 0


class GEOMetricsResponse(BaseModel):
    """GEO 指标响应"""
    campaign_id: int
    baseline_run_id: int
    retest_run_id: Optional[int] = None
    source_type: Optional[str] = None
    provider: Optional[str] = None
    platform: Optional[str] = None
    model: Optional[str] = None
    window_start: datetime
    window_end: datetime
    question_set_hash: str
    metrics: Dict[str, MetricValue]  # 五指标名 -> MetricValue
    delta: Optional[Dict[str, Optional[float]]] = None  # 跨期差值


# =============================================================================
# 报告 DTO
# =============================================================================

class ReportCreate(BaseModel):
    """创建报告"""
    run_ids: List[int] = Field(..., min_length=1)
    filters: Optional[Dict[str, Any]] = None
    format: Literal["csv", "json", "html"] = "json"
    competitors: list[str] = Field(default_factory=list, max_length=5)


class ReportJobResponse(BaseModel):
    """报告任务响应"""
    id: int
    status: str  # queued/running/succeeded/failed
    created_at: datetime


class ReportDetail(BaseModel):
    """报告详情"""
    id: int
    status: str
    format: str
    download_url: Optional[str] = None
    error_code: Optional[str] = None
    error_summary: Optional[str] = None
    created_at: datetime


# =============================================================================
# 审计 DTO
# =============================================================================

class AuditLogEntry(BaseModel):
    """审计日志条目"""
    id: int
    actor_user_id: int
    action: str
    resource_type: str
    resource_id: int
    request_id: str
    result: str
    metadata: Optional[dict] = None
    created_at: datetime
