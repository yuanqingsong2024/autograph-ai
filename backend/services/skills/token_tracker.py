"""Token 消耗追踪器 - 监控 Skills 执行过程的 Token 使用。

功能：
- 记录输入/输出 Token 消耗
- 按 Skill 维度统计
- Caveman 风格压缩建议
- 成本估算
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from threading import Lock


class TokenUnit(Enum):
    """Token 计费单位。"""
    INPUT = "input"
    OUTPUT = "output"
    REASONING = "reasoning"
    CACHED = "cached"


@dataclass
class TokenRecord:
    """Token 消耗记录。"""
    skill_name: str
    task_id: str
    timestamp: float
    input_tokens: int
    output_tokens: int
    reasoning_tokens: int = 0
    cached_tokens: int = 0
    duration_ms: int = 0
    model: str = "unknown"
    compression_ratio: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TokenStatistics:
    """Token 统计信息。"""
    total_input: int
    total_output: int
    total_reasoning: int
    total_cached: int
    estimated_cost: float
    avg_compression_ratio: float
    record_count: int


class TokenTracker:
    """Token 消耗追踪器。

    特性：
    - 线程安全
    - 实时统计
    - Caveman 风格压缩建议
    - 多维度分析
    """

    # 默认价格 (每 1M tokens)
    DEFAULT_PRICING = {
        "claude-sonnet-4": {"input": 3, "output": 15},
        "claude-opus-4": {"input": 15, "output": 75},
        "claude-fable-5": {"input": 15, "output": 75},
        "gpt-4o": {"input": 2.5, "output": 10},
        "gpt-4o-mini": {"input": 0.15, "output": 0.6},
        "deepseek-chat": {"input": 0.14, "output": 0.28},
    }

    def __init__(self, pricing: dict[str, dict[str, float]] | None = None):
        self._records: list[TokenRecord] = []
        self._lock = Lock()
        self._pricing = pricing or self.DEFAULT_PRICING.copy()
        self._task_tokens: dict[str, dict[str, int]] = {}

    def start_task(self, task_id: str) -> None:
        """开始追踪任务。"""
        with self._lock:
            self._task_tokens[task_id] = {
                "input": 0,
                "output": 0,
                "reasoning": 0,
                "cached": 0,
            }

    def record(
        self,
        skill_name: str,
        task_id: str,
        input_tokens: int,
        output_tokens: int,
        reasoning_tokens: int = 0,
        cached_tokens: int = 0,
        duration_ms: int = 0,
        model: str = "unknown",
        compression_ratio: float = 0.0,
        metadata: dict[str, Any] | None = None,
    ) -> TokenRecord:
        """记录 Token 消耗。

        Args:
            skill_name: Skill 名称
            task_id: 任务 ID
            input_tokens: 输入 Token 数
            output_tokens: 输出 Token 数
            reasoning_tokens: 推理 Token 数
            cached_tokens: 缓存 Token 数
            duration_ms: 执行耗时
            model: 使用的模型
            compression_ratio: 压缩比率
            metadata: 额外元数据

        Returns:
            TokenRecord 记录
        """
        record = TokenRecord(
            skill_name=skill_name,
            task_id=task_id,
            timestamp=time.time(),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            reasoning_tokens=reasoning_tokens,
            cached_tokens=cached_tokens,
            duration_ms=duration_ms,
            model=model,
            compression_ratio=compression_ratio,
            metadata=metadata or {},
        )

        with self._lock:
            self._records.append(record)

            if task_id in self._task_tokens:
                self._task_tokens[task_id]["input"] += input_tokens
                self._task_tokens[task_id]["output"] += output_tokens
                self._task_tokens[task_id]["reasoning"] += reasoning_tokens
                self._task_tokens[task_id]["cached"] += cached_tokens

        return record

    def end_task(self, task_id: str) -> dict[str, int]:
        """结束任务追踪，返回汇总。"""
        with self._lock:
            if task_id in self._task_tokens:
                result = self._task_tokens.pop(task_id)
                result["total"] = sum(result.values())
                return result
            return {"input": 0, "output": 0, "reasoning": 0, "cached": 0, "total": 0}

    def get_task_tokens(self, task_id: str) -> dict[str, int]:
        """获取任务的 Token 消耗。"""
        with self._lock:
            return self._task_tokens.get(task_id, {}).copy()

    def get_statistics(
        self,
        skill_name: str | None = None,
        start_time: float | None = None,
        end_time: float | None = None,
        model: str | None = None,
    ) -> TokenStatistics:
        """获取统计信息。

        Args:
            skill_name: 过滤特定 Skill
            start_time: 过滤开始时间
            end_time: 过滤结束时间
            model: 过滤特定模型

        Returns:
            TokenStatistics 统计
        """
        with self._lock:
            records = self._records.copy()

        if skill_name:
            records = [r for r in records if r.skill_name == skill_name]
        if start_time:
            records = [r for r in records if r.timestamp >= start_time]
        if end_time:
            records = [r for r in records if r.timestamp <= end_time]
        if model:
            records = [r for r in records if r.model == model]

        total_input = sum(r.input_tokens for r in records)
        total_output = sum(r.output_tokens for r in records)
        total_reasoning = sum(r.reasoning_tokens for r in records)
        total_cached = sum(r.cached_tokens for r in records)

        compression_ratios = [r.compression_ratio for r in records if r.compression_ratio > 0]
        avg_compression = sum(compression_ratios) / len(compression_ratios) if compression_ratios else 0.0

        estimated_cost = self._estimate_cost(records)

        return TokenStatistics(
            total_input=total_input,
            total_output=total_output,
            total_reasoning=total_reasoning,
            total_cached=total_cached,
            estimated_cost=estimated_cost,
            avg_compression_ratio=avg_compression,
            record_count=len(records),
        )

    def get_by_skill(self) -> dict[str, dict[str, Any]]:
        """按 Skill 分组统计。"""
        with self._lock:
            skill_stats: dict[str, dict[str, Any]] = {}

            for record in self._records:
                if record.skill_name not in skill_stats:
                    skill_stats[record.skill_name] = {
                        "total_input": 0,
                        "total_output": 0,
                        "total_reasoning": 0,
                        "record_count": 0,
                        "avg_compression": 0.0,
                        "total_cost": 0.0,
                    }

                stats = skill_stats[record.skill_name]
                stats["total_input"] += record.input_tokens
                stats["total_output"] += record.output_tokens
                stats["total_reasoning"] += record.reasoning_tokens
                stats["record_count"] += 1

            for skill_name, stats in skill_stats.items():
                records = [r for r in self._records if r.skill_name == skill_name]
                compression = [r.compression_ratio for r in records if r.compression_ratio > 0]
                if compression:
                    stats["avg_compression"] = sum(compression) / len(compression)
                stats["total_cost"] = self._estimate_cost(records)

            return skill_stats

    def get_compression_suggestions(self) -> list[dict[str, Any]]:
        """获取压缩优化建议（Caveman 风格）。

        Returns:
            优化建议列表
        """
        suggestions = []
        skill_stats = self.get_by_skill()

        for skill_name, stats in skill_stats.items():
            if stats["record_count"] == 0:
                continue

            avg_input = stats["total_input"] / stats["record_count"]
            avg_output = stats["total_output"] / stats["record_count"]

            if avg_output > 1000:
                suggestions.append({
                    "skill": skill_name,
                    "issue": "output_length",
                    "message": f"输出 Token 较高 (平均 {avg_output:.0f})",
                    "recommendation": "考虑简化输出格式，使用结构化数据替代长文本描述",
                    "potential_saving": avg_output * 0.4,
                })

            if stats["avg_compression"] > 0:
                current_saving = stats["avg_compression"]
                if current_saving < 0.3:
                    suggestions.append({
                        "skill": skill_name,
                        "issue": "low_compression",
                        "message": f"压缩率较低 ({current_saving:.1%})",
                        "recommendation": "考虑添加更简洁的输出指令",
                        "potential_saving": avg_input * 0.2,
                    })

        suggestions.sort(key=lambda x: x.get("potential_saving", 0), reverse=True)
        return suggestions[:10]

    def export_records(
        self,
        format: str = "json",
        skill_name: str | None = None,
    ) -> str:
        """导出 Token 记录。

        Args:
            format: 导出格式 (json/csv)
            skill_name: 过滤特定 Skill

        Returns:
            导出内容
        """
        with self._lock:
            records = self._records.copy()

        if skill_name:
            records = [r for r in records if r.skill_name == skill_name]

        if format == "csv":
            lines = ["timestamp,skill,task_id,input,output,reasoning,cached,duration_ms,model"]
            for r in records:
                lines.append(
                    f"{r.timestamp},{r.skill_name},{r.task_id},"
                    f"{r.input_tokens},{r.output_tokens},{r.reasoning_tokens},"
                    f"{r.cached_tokens},{r.duration_ms},{r.model}"
                )
            return "\n".join(lines)
        else:
            return json.dumps([
                {
                    "timestamp": r.timestamp,
                    "skill": r.skill_name,
                    "task_id": r.task_id,
                    "input": r.input_tokens,
                    "output": r.output_tokens,
                    "reasoning": r.reasoning_tokens,
                    "cached": r.cached_tokens,
                    "duration_ms": r.duration_ms,
                    "model": r.model,
                    "compression_ratio": r.compression_ratio,
                }
                for r in records
            ], ensure_ascii=False)

    def clear(self, before_timestamp: float | None = None) -> int:
        """清除记录。

        Args:
            before_timestamp: 清除此时间之前的记录

        Returns:
            清除的记录数
        """
        with self._lock:
            if before_timestamp:
                before_count = len(self._records)
                self._records = [r for r in self._records if r.timestamp >= before_timestamp]
                return before_count - len(self._records)
            else:
                count = len(self._records)
                self._records.clear()
                return count

    def _estimate_cost(self, records: list[TokenRecord]) -> float:
        """估算成本。"""
        total_cost = 0.0

        for record in records:
            pricing = self._pricing.get(record.model, {"input": 0, "output": 0})

            input_cost = (record.input_tokens / 1_000_000) * pricing.get("input", 0)
            output_cost = (record.output_tokens / 1_000_000) * pricing.get("output", 0)

            total_cost += input_cost + output_cost

        return total_cost

    def set_pricing(self, model: str, input_price: float, output_price: float) -> None:
        """设置模型价格。"""
        self._pricing[model] = {"input": input_price, "output": output_price}

    def get_pricing(self) -> dict[str, dict[str, float]]:
        """获取当前价格配置。"""
        return self._pricing.copy()


# 单例
_token_tracker: TokenTracker | None = None


def get_token_tracker() -> TokenTracker:
    """获取 Token 追踪器单例。"""
    global _token_tracker
    if _token_tracker is None:
        _token_tracker = TokenTracker()
    return _token_tracker
