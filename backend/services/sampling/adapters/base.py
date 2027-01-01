"""
采样适配器协议与共享类型

定义 GEOSamplingAdapter Protocol 及 SamplingCapabilities/SamplingRequest/
SamplingEnvelope/ValidationResult/HealthResult 等共享数据类。

适配器不直接接收普通业务 DTO 中的明文凭据，不自行创建跨用户资源，
不决定可信等级，也不直接聚合指标。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, AsyncIterator, Dict, List, Optional, Protocol, runtime_checkable


@dataclass(frozen=True)
class SamplingCapabilities:
    """采样能力声明 — 不访问外部服务"""
    source_type: str
    batch_size: int = 1
    evidence_types: List[str] = field(default_factory=lambda: ["raw_response"])
    needs_account: bool = False


@dataclass(frozen=True)
class SamplingQuestion:
    """单个采样问题"""
    id: int
    question_text: str
    locale: str
    intent: str
    target_entity: Optional[str] = None


@dataclass(frozen=True)
class SamplingRequest:
    """一次采样请求"""
    run_id: int
    user_id: int
    question: SamplingQuestion
    config_hash: str
    window_start: datetime
    window_end: datetime
    provider: Optional[str] = None
    platform: Optional[str] = None
    model: Optional[str] = None
    # 仅供本地解析，不插入提示词。
    brand_name: Optional[str] = None
    brand_aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class SamplingEvidence:
    """采样证据引用"""
    evidence_type: str
    storage_key: str
    content_hash: str
    size_bytes: int
    mime_type: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    content: bytes | None = field(default=None, repr=False)


@dataclass(frozen=True)
class SamplingEnvelope:
    """一次采样结果包"""
    status: str  # succeeded/failed/cancelled/needs_user_action/unparseable
    answer_text: Optional[str] = None
    answer_hash: Optional[str] = None
    brand_mentioned: Optional[bool] = None
    brand_rank: Optional[int] = None
    has_parseable_citation: Optional[bool] = None
    verified_fact_correct: int = 0
    verified_fact_total: int = 0
    parser_version: str = "1.0"
    evidence: List[SamplingEvidence] = field(default_factory=list)
    error_code: Optional[str] = None
    error_summary: Optional[str] = None
    raw_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ValidationResult:
    """配置校验结果 — 不返回凭据"""
    valid: bool
    available_models: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    error_code: Optional[str] = None


@dataclass(frozen=True)
class HealthResult:
    """适配器健康状态"""
    configured: bool = False
    enabled: bool = False
    last_verified: Optional[datetime] = None
    health: str = "unhealthy"  # healthy/degraded/unhealthy
    diagnostics: List[str] = field(default_factory=list)


@runtime_checkable
class GEOSamplingAdapter(Protocol):
    """统一采样适配器契约 — 设计 8.1"""

    @property
    def source_type(self) -> str:
        """适配器对应的 source_type"""
        ...

    def capabilities(self) -> SamplingCapabilities:
        """返回能力声明，不访问外部服务"""
        ...

    async def validate_config(self, config_ref: str, user_id: int) -> ValidationResult:
        """校验服务端凭据引用，返回 valid、可用模型/平台、限制；不返回凭据"""
        ...

    async def sample(self, request: SamplingRequest) -> AsyncIterator[SamplingEnvelope]:
        """流式返回标准化结果与证据引用；每个结果立即落库"""
        ...

    async def health(self, config_ref: str, user_id: int) -> HealthResult:
        """返回 configured/enabled/last_verified 和脱敏诊断"""
        ...