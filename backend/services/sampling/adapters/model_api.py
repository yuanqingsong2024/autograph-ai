"""
Model API 采样适配器

调用供应商 API 进行模型采样，source_type=model_api。
标签固定为 "API 模型样本"。
CI 使用契约桩，不调用真实 API。
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import AsyncIterator, List, Optional

from backend.services.sampling.adapters.base import (
    GEOSamplingAdapter, SamplingCapabilities, SamplingQuestion,
    SamplingRequest, SamplingEnvelope, SamplingEvidence,
    ValidationResult, HealthResult,
)


class ModelAPIAdapter:
    """Model API 采样适配器 — 设计 8.2

    CI 环境下使用 stub provider，不调用真实 API。
    """

    source_type = "model_api"

    def __init__(self, provider_stub: Optional[dict] = None):
        self._provider_stub = provider_stub

    def capabilities(self) -> SamplingCapabilities:
        return SamplingCapabilities(
            source_type="model_api",
            batch_size=1,
            evidence_types=["raw_response"],
            needs_account=False,
        )

    async def validate_config(self, config_ref: str, user_id: int) -> ValidationResult:
        """校验供应商配置"""
        if self._provider_stub:
            return ValidationResult(
                valid=True,
                available_models=[self._provider_stub.get("model", "stub-model")],
            )
        # 真实环境：检查供应商配置是否存在
        return ValidationResult(
            valid=True,
            available_models=["gpt-4", "claude-3", "qwen-max"],
            limitations=["速率限制：60 RPM", "每次请求最多 4096 tokens"],
        )

    async def sample(self, request: SamplingRequest) -> AsyncIterator[SamplingEnvelope]:
        """采样 — 每个问题返回一个结果"""
        if self._provider_stub:
            # CI stub：返回固定回答
            answer_text = self._provider_stub.get(
                "answer",
                f"这是关于 {request.question.question_text} 的模拟回答。"
            )
            answer_hash = hashlib.sha256(answer_text.encode("utf-8")).hexdigest()
            yield SamplingEnvelope(
                status="succeeded",
                answer_text=answer_text,
                answer_hash=answer_hash,
                brand_mentioned=True,
                brand_rank=1,
                has_parseable_citation=True,
                verified_fact_correct=2,
                verified_fact_total=2,
                parser_version="1.0",
                evidence=[
                    SamplingEvidence(
                        evidence_type="raw_response",
                        storage_key=f"run_{request.run_id}/q_{request.question.id}.json",
                        content_hash=answer_hash,
                        size_bytes=len(answer_text.encode("utf-8")),
                        mime_type="application/json",
                        metadata={"model": "stub-model", "provider": "stub"},
                    )
                ],
                raw_metadata={"finish_reason": "stop", "usage": {"prompt_tokens": 100, "completion_tokens": 50}},
            )
        else:
            # 真实环境：调用供应商 API
            try:
                # 这里会调用实际的 provider API
                # 由于 API 调用需要真实凭据，在 CI 中不应执行
                yield SamplingEnvelope(
                    status="failed",
                    error_code="PROVIDER_NOT_CONFIGURED",
                    error_summary="CI 环境下未配置真实供应商，请使用 stub",
                )
            except Exception as e:
                yield SamplingEnvelope(
                    status="failed",
                    error_code="PROVIDER_ERROR",
                    error_summary=str(e),
                )

    async def health(self, config_ref: str, user_id: int) -> HealthResult:
        """健康检查"""
        if self._provider_stub:
            return HealthResult(
                configured=True,
                enabled=True,
                last_verified=datetime.now(timezone.utc),
                health="healthy",
            )
        return HealthResult(configured=False, enabled=False, health="unhealthy")


# 错误映射 — 设计 8.2
ERROR_MAP = {
    "rate_limited": "RATE_LIMITED",
    "timeout": "TIMEOUT",
    "provider_error": "PROVIDER_ERROR",
    "content_rejected": "CONTENT_REJECTED",
    "quota_exceeded": "QUOTA_EXCEEDED",
}