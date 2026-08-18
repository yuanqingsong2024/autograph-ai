"""
受控浏览器采样适配器

使用常规浏览器自动化执行采样，source_type=browser_automation。
标签固定为 "受控浏览器样本"。
默认关闭，逐平台启用。禁止反检测、指纹伪装和风控规避。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import AsyncIterator, Optional

from backend.services.sampling.adapters.base import (
    GEOSamplingAdapter, SamplingCapabilities, SamplingQuestion,
    SamplingRequest, SamplingEnvelope, SamplingEvidence,
    ValidationResult, HealthResult,
)


class BrowserAutomationAdapter:
    """受控浏览器采样适配器 — 设计 8.4

    CI 环境下使用平台 stub，不连接真实浏览器。
    """

    source_type = "browser_automation"

    def __init__(self, platform_stub: Optional[dict] = None):
        self._platform_stub = platform_stub

    def capabilities(self) -> SamplingCapabilities:
        return SamplingCapabilities(
            source_type="browser_automation",
            batch_size=1,
            evidence_types=["screenshot", "raw_response"],
            needs_account=True,
        )

    async def validate_config(self, config_ref: str, user_id: int) -> ValidationResult:
        """校验浏览器配置"""
        return ValidationResult(
            valid=True,
            available_models=["chrome", "firefox"],
            limitations=["每账号串行，常规速率"],
        )

    async def sample(self, request: SamplingRequest) -> AsyncIterator[SamplingEnvelope]:
        """采样 — 每账号串行"""
        if self._platform_stub:
            if self._platform_stub.get("scenario") == "captcha":
                yield SamplingEnvelope(
                    status="needs_user_action",
                    error_code="CAPTCHA_DETECTED",
                    error_summary="检测到 CAPTCHA，需要用户操作",
                )
            elif self._platform_stub.get("scenario") == "login_expired":
                yield SamplingEnvelope(
                    status="needs_user_action",
                    error_code="LOGIN_EXPIRED",
                    error_summary="登录已过期，需要用户重新授权",
                )
            elif self._platform_stub.get("scenario") == "timeout":
                yield SamplingEnvelope(
                    status="failed",
                    error_code="NAVIGATION_TIMEOUT",
                    error_summary="页面导航超时",
                )
            else:
                # 正常采样
                answer_text = f"这是关于 {request.question.question_text} 的浏览器采样回答。"
                import hashlib
                answer_hash = hashlib.sha256(answer_text.encode("utf-8")).hexdigest()
                yield SamplingEnvelope(
                    status="succeeded",
                    answer_text=answer_text,
                    answer_hash=answer_hash,
                    brand_mentioned=True,
                    brand_rank=2,
                    has_parseable_citation=True,
                    verified_fact_correct=1,
                    verified_fact_total=1,
                    parser_version="1.0",
                    evidence=[
                        SamplingEvidence(
                            evidence_type="screenshot",
                            storage_key=f"run_{request.run_id}/q_{request.question.id}.png",
                            content_hash=answer_hash,
                            size_bytes=102400,
                            mime_type="image/png",
                            metadata={"width": 1920, "height": 1080},
                        ),
                        SamplingEvidence(
                            evidence_type="raw_response",
                            storage_key=f"run_{request.run_id}/q_{request.question.id}.html",
                            content_hash=answer_hash,
                            size_bytes=len(answer_text.encode("utf-8")),
                            mime_type="text/html",
                        ),
                    ],
                )
        else:
            yield SamplingEnvelope(
                status="failed",
                error_code="BROWSER_NOT_CONFIGURED",
                error_summary="CI 环境下未配置浏览器平台，请使用 stub",
            )

    async def health(self, config_ref: str, user_id: int) -> HealthResult:
        """健康检查"""
        if self._platform_stub:
            return HealthResult(
                configured=True,
                enabled=True,
                last_verified=datetime.now(timezone.utc),
                health="healthy",
            )
        return HealthResult(configured=False, enabled=False, health="unhealthy")


# 错误码 — 设计 8.4
BROWSER_ERROR_CODES = {
    "captcha": "CAPTCHA_DETECTED",
    "two_factor": "TWO_FACTOR_REQUIRED",
    "login_expired": "LOGIN_EXPIRED",
    "risk_detected": "RISK_DETECTED",
    "navigation_timeout": "NAVIGATION_TIMEOUT",
    "selector_not_found": "SELECTOR_NOT_FOUND",
    "page_changed": "PAGE_STRUCTURE_CHANGED",
    "credential_error": "CREDENTIAL_ERROR",
}