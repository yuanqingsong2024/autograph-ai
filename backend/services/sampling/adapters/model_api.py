"""
真实 Model API 采样适配器

通过后端 ModelManagerAIAdapter / AIModelManager 调用已配置的真实供应商模型，
source_type=model_api，标签固定为 "API 模型样本"。
CI 使用契约桩（provider_stub），不调用真实 API。
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Optional

from backend.services.sampling.adapters.base import (
    GEOSamplingAdapter, SamplingCapabilities, SamplingRequest,
    SamplingEnvelope, SamplingEvidence, ValidationResult, HealthResult,
)

# 外部错误映射 — 设计 8.2
ERROR_MAP: dict[str, str] = {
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


def _map_error(exc: Exception) -> tuple[str, str]:
    """将供应商异常映射为稳定错误码。"""
    name = type(exc).__name__
    code = ERROR_MAP.get(name) or ERROR_MAP.get(str(exc).lower()) or "PROVIDER_ERROR"
    return code, str(exc)[:200]


class ModelAPIAdapter:
    """Model API 采样适配器 — 设计 8.2

    - 未注入 ai_manager 时使用 provider_stub（CI/测试）
    - 注入 ai_manager 时调用真实供应商（生产/本地真实采样）
    """

    source_type = "model_api"

    def __init__(self, provider_stub: Optional[dict] = None, ai_manager: Any = None):
        self._provider_stub = provider_stub
        self._ai_manager = ai_manager

    def capabilities(self) -> SamplingCapabilities:
        return SamplingCapabilities(
            source_type="model_api",
            batch_size=1,
            evidence_types=["raw_response"],
            needs_account=False,
        )

    def _stub_validation(self) -> ValidationResult:
        return ValidationResult(
            valid=True,
            available_models=[self._provider_stub.get("model", "stub-model")] if self._provider_stub else [],
        )

    async def _load_ai_manager(self) -> Any:
        """惰性加载真实模型管理器。"""
        if self._ai_manager is not None:
            return self._ai_manager
        try:
            from backend.services.sdk_bridge import ModelManagerAIAdapter
            return ModelManagerAIAdapter()
        except Exception:
            return None

    async def validate_config(self, config_ref: str, user_id: int) -> ValidationResult:
        if self._provider_stub:
            return self._stub_validation()
        manager = await self._load_ai_manager()
        if manager is None:
            return ValidationResult(
                valid=False,
                error_code="GEO_CREDENTIAL_NOT_CONFIGURED",
                limitations=["未配置模型供应商"],
            )
        try:
            models = (
                manager.get_available_models()
                if hasattr(manager, "get_available_models") else []
            )
            return ValidationResult(
                valid=True,
                available_models=[m.get("model_name", m.get("name", "")) for m in models if m],
            )
        except Exception:
            return ValidationResult(valid=True, available_models=[])

    async def sample(self, request: SamplingRequest) -> AsyncIterator[SamplingEnvelope]:
        """对每个问题调用供应商 API 并返回标准化结果。"""
        if self._provider_stub:
            answer_text = self._provider_stub.get(
                "answer",
                f"这是关于 {request.question.question_text} 的模拟回答。",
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
            return

        manager = await self._load_ai_manager()
        if manager is None:
            yield SamplingEnvelope(
                status="failed",
                parser_version="1.0",
                error_code="GEO_CREDENTIAL_NOT_CONFIGURED",
                error_summary="未配置模型供应商",
            )
            return

        prompt = (
            f"请以用户视角直接回答以下问题，不要引用任何外部来源，"
            f"保持中立客观：\n\n{request.question.question_text}"
        )
        try:
            result = await manager.generate_text(prompt=prompt, max_tokens=1024, temperature=0.2)
            answer_text = result.get("text") or result.get("content") or ""
            if not answer_text.strip():
                yield SamplingEnvelope(
                    status="unparseable",
                    parser_version="1.0",
                    error_code="EMPTY_RESPONSE",
                    error_summary="供应商返回了空回答",
                )
                return
            model = result.get("model", request.model or "unknown")
            raw = json.dumps(result, ensure_ascii=False, default=str)
            answer_hash = hashlib.sha256(answer_text.encode("utf-8")).hexdigest()
            raw_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            yield SamplingEnvelope(
                status="succeeded",
                answer_text=answer_text,
                answer_hash=answer_hash,
                brand_mentioned=None,
                brand_rank=None,
                has_parseable_citation=None,
                verified_fact_correct=0,
                verified_fact_total=0,
                parser_version="1.0",
                evidence=[
                    SamplingEvidence(
                        evidence_type="raw_response",
                        storage_key=f"run_{request.run_id}/q_{request.question.id}.json",
                        content_hash=raw_hash,
                        size_bytes=len(raw.encode("utf-8")),
                        mime_type="application/json",
                        metadata={"model": model, "provider": request.provider or "model_api"},
                    )
                ],
                raw_metadata={
                    "finish_reason": result.get("finish_reason"),
                    "usage": result.get("usage", {}),
                    "model": model,
                },
            )
        except Exception as exc:  # noqa: BLE001 — 供应商异常统一映射
            code, message = _map_error(exc)
            yield SamplingEnvelope(
                status="failed",
                parser_version="1.0",
                error_code=code,
                error_summary=message,
            )

    async def health(self, config_ref: str, user_id: int) -> HealthResult:
        if self._provider_stub:
            return HealthResult(
                configured=True,
                enabled=True,
                last_verified=datetime.now(timezone.utc),
                health="healthy",
            )
        manager = await self._load_ai_manager()
        if manager is None:
            return HealthResult(configured=False, enabled=False, health="unhealthy")
        try:
            has_key = getattr(manager, "_adapter", None) is not None
            return HealthResult(
                configured=has_key,
                enabled=has_key,
                last_verified=datetime.now(timezone.utc) if has_key else None,
                health="healthy" if has_key else "unhealthy",
            )
        except Exception:
            return HealthResult(configured=False, enabled=False, health="unhealthy")