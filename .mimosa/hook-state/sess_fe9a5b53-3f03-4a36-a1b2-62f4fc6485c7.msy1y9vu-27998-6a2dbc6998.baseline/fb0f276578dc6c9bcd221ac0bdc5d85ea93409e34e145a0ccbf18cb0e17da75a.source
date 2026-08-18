"""可信 GEO 报告格式化工具。"""

from __future__ import annotations

import csv
import io
from typing import Final

from backend.models.geo_trusted_models import GEOSamplingRun
from backend.schemas.geo_trusted import GEOMetricsResponse

CSVCell = str | int | float | bool | None
SOURCE_LABELS: Final[dict[str, str]] = {
    "model_api": "API 模型样本",
    "manual_import": "人工导入样本",
    "browser_automation": "受控浏览器样本",
    "generic_web_search": "通用网页搜索观察",
}


def source_label(source_type: str) -> str:
    return SOURCE_LABELS.get(source_type, source_type)


def safe_csv_cell(value: CSVCell) -> CSVCell:
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


def render_geo_csv(
    grouped_runs: list[tuple[GEOSamplingRun, GEOMetricsResponse]],
) -> bytes:
    """生成含来源标签、指标分子分母和排除统计的安全 CSV。"""
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([
        "run_id", "source_type", "source_label", "provider", "platform", "model", "window_start", "window_end",
        "question_set_hash", "metric", "value", "measured", "numerator", "denominator", "excluded",
    ])
    for run, group in grouped_runs:
        source_type = group.source_type or run.source_type
        for name, metric in group.metrics.items():
            writer.writerow([
                safe_csv_cell(run.id), safe_csv_cell(source_type), safe_csv_cell(source_label(source_type)),
                safe_csv_cell(run.provider or ""), safe_csv_cell(run.platform or ""), safe_csv_cell(run.model or ""),
                run.window_start.isoformat(), run.window_end.isoformat(), safe_csv_cell(run.set_hash), safe_csv_cell(name),
                metric.value, metric.measured, metric.numerator, metric.denominator, metric.excluded,
            ])
    return output.getvalue().encode("utf-8-sig")
