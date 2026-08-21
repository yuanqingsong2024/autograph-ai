"""
人工导入采样适配器

处理 CSV/JSON 格式的人工导入批次，source_type=manual_import。
标签固定为 "人工导入样本"。
幂等：同文件哈希 + 问题集 + 用户返回同一 Run。
"""

from __future__ import annotations

import csv
import hashlib
import io
from datetime import datetime, timezone
from typing import AsyncIterator, List, Optional

from backend.services.sampling.adapters.base import (
    GEOSamplingAdapter, SamplingCapabilities, SamplingQuestion,
    SamplingRequest, SamplingEnvelope, SamplingEvidence,
    ValidationResult, HealthResult,
)


class ManualImportAdapter:
    """人工导入采样适配器 — 设计 8.3"""

    source_type = "manual_import"

    def capabilities(self) -> SamplingCapabilities:
        return SamplingCapabilities(
            source_type="manual_import",
            batch_size=1000,
            evidence_types=["import_file", "source_file"],
            needs_account=False,
        )

    async def validate_config(self, config_ref: str, user_id: int) -> ValidationResult:
        """人工导入无需外部配置"""
        return ValidationResult(valid=True)

    async def sample(self, request: SamplingRequest) -> AsyncIterator[SamplingEnvelope]:
        """处理 CSV 行，每行生成一个结果"""
        # 在真实实现中，这里会从 request 读取 CSV 内容并逐行处理
        # 此处为适配器骨架，实际 CSV 解析在 manual_import 路由中完成
        yield SamplingEnvelope(
            status="succeeded",
            answer_text="",
            answer_hash="",
            brand_mentioned=None,
            brand_rank=None,
            has_parseable_citation=None,
            verified_fact_correct=0,
            verified_fact_total=0,
            parser_version="1.0",
            evidence=[],
        )

    async def health(self, config_ref: str, user_id: int) -> HealthResult:
        """人工导入始终可用"""
        return HealthResult(
            configured=True,
            enabled=True,
            last_verified=datetime.now(timezone.utc),
            health="healthy",
        )

    @staticmethod
    def parse_csv(content: bytes) -> List[dict]:
        """解析 CSV 内容为行字典列表"""
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        return [row for row in reader]

    @staticmethod
    def file_hash(content: bytes) -> str:
        """计算文件 SHA-256 哈希"""
        return hashlib.sha256(content).hexdigest()