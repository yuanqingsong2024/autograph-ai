"""可信 GEO 报告格式化工具。"""

from __future__ import annotations

import csv
from html import escape
import io
import json
from typing import Any, Final

METRIC_VERSION: Final = "geo-v2-known-only"
METRIC_NOTE: Final = (
    "仅按各指标可判定样本计算；未测量不等于零。citation_rate 为带来源的回答占比，"
    "不代表品牌官网被引用；仅 ownership=own 为自有域名。模型接口不代表消费端收录；通用网页搜索仅提供线索。"
)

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
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


def render_geo_csv(payload: dict[str, Any]) -> bytes:
    """CSV 与 JSON 使用同一份快照；按 row_kind 区分指标和逐题记录。"""
    output = io.StringIO(newline="")
    common = ["run_id", "source_type", "source_label", "provider", "platform", "model",
              "window_start", "window_end", "question_set_hash"]
    columns = common + [
        "metric", "value", "measured", "numerator", "denominator", "excluded",
        "metric_version", "metric_note", "purpose", "question_set_version", "row_kind",
        "baseline_run_id", "retest_run_id", "delta", "delta_unit", "comparison_note",
        "result_id", "question_id", "question", "sampled_at", "status", "answer", "answer_hash",
        "parser_version", "actual_model", "brand_mentioned", "has_parseable_citation",
        "sources", "error_code", "evidence_hashes",
    ]
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    comparison = payload["comparison"] or {}
    for run in payload["runs"]:
        context = {key: run[key] for key in common + ["purpose", "question_set_version"]}
        context.update(metric_version=METRIC_VERSION, metric_note=METRIC_NOTE,
                       comparison_note=comparison.get("reason"))
        compare = run["run_id"] == comparison.get("retest_run_id") and run["source_type"] == comparison.get("source_type")
        if compare:
            context.update(baseline_run_id=comparison["baseline_run_id"], retest_run_id=run["run_id"])

        def emit(**row: Any) -> None:
            writer.writerow({k: safe_csv_cell(v) for k, v in {**context, **row}.items()})

        for name, metric in run["metrics"].items():
            delta = comparison["delta"][name] if compare else {}
            emit(row_kind="metric", metric=name, delta=delta.get("value"), delta_unit=delta.get("unit"),
                 **{key: metric[key] for key in ("value", "measured", "numerator", "denominator", "excluded")})
        for sample in run["samples"]:
            emit(row_kind="sample", **{k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v
                                      for k, v in sample.items()})
    return output.getvalue().encode("utf-8-sig")


def render_customer_report(
    payload: dict[str, Any], brand: str, *, proof_publisher: str | None = None, branding: dict | None = None,
) -> bytes:
    """纯静态附件，无脚本、网络请求、外链或跨客户数据。"""
    from backend.services.geo_mentions import find_mention_spans

    def text(v):
        return escape(str(v)) if v is not None else "未测量"

    def display(name, value, delta=False):
        if value is None:
            return "未测量"
        if name == "average_rank":
            return f"{value:.2f} 位"
        return f"{value:.2f} 个百分点" if delta else f"{value:.2%}"

    before, after = sorted(payload["runs"], key=lambda r: r["purpose"])
    comparison = payload["comparison"]
    if not comparison or not comparison.get("delta"):
        raise ValueError("无法比较所选基线和复测")
    labels = {"mention_rate": "品牌提及率", "first_recommend_rate": "首推率",
              "average_rank": "平均排名", "citation_rate": "带来源回答占比", "fact_accuracy": "事实准确率"}
    monthly = payload.get("monthly", {})
    client = monthly.get("client") or payload.get("client") or "未指定"
    header = footer = ""
    if proof_publisher is not None:
        if not 1 <= len(proof_publisher.strip()) <= 80 or client == "未指定":
            raise ValueError("校样需要明确的客户与出品方")
        publisher = text(proof_publisher.strip())
        header = (f'<header style="border-bottom:2px solid #075c5a;padding:1em 0">'
                  f'<strong>{publisher}</strong> ｜ 内部校样 · 模拟数据 · 未签发</header>')
        footer = f'<footer><hr>{publisher} · 仅供 {text(client)} 核对版式</footer>'
    if branding:
        publisher = text(branding["publisher"])
        logo = (f'<img alt="" style="max-width:160px;max-height:56px;vertical-align:middle;margin-right:16px" '
                f'src="data:image/png;base64,{text(branding["logo"])}">' if branding.get("logo") else "")
        header = (f'<header style="border-bottom:3px solid {text(branding["color"])};padding:1em 0">'
                  f'{logo}<strong>{publisher}</strong></header>')
        footer = f'<footer><hr>{publisher} · {text(branding.get("footer") or client)}</footer>'
    scope = ""
    if monthly:
        scope = (
            f"<p>月报 {text(monthly['period'])} · 内容版本 #{monthly['asset_version_id']} · "
            f"修改日期 {text(monthly['modified_on'])} · 发布地址 {text(monthly['url'])}</p>"
            f"<p>题集 #{monthly['question_set_id']} v{monthly['set_version']} · "
            f"{text(monthly['model'])} · {text(monthly['parser'])}</p>"
        )
    parts = ["""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'">
<title>品牌可见度复测</title><style>
body{max-width:920px;margin:auto;padding:4vw;color:#162d42;font:16px/1.65 system-ui;overflow-wrap:anywhere}
h1,h2{color:#075c5a}table{width:100%;border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #ccdcdc;text-align:left}
pre{white-space:pre-wrap;background:#f1f7f7;padding:1rem}small{color:#415e69}h3{break-after:avoid}
</style><body>""", header, f"<h1>{text(brand)} · 品牌可见度复测</h1>",
             f"<p>客户：{text(client)}</p>" if monthly or payload.get("client") else "", scope,
             f"<p>项目 #{payload['campaign_id']} · {METRIC_VERSION} · {METRIC_NOTE}</p>",
             "<table><tr><th>指标</th><th>基线</th><th>复测</th><th>差值</th></tr>"]
    for name, label in labels.items():
        parts.append(f"<tr><th>{label}</th>")
        for run in (before, after):
            metric = run["metrics"][name]
            parts.append(f"<td>{display(name, metric['value'])}<br><small>分子 {text(metric['numerator'])}，分母 {metric['denominator']}，排除 {metric['excluded']}</small></td>")
        parts.append(f"<td>{display(name, comparison['delta'][name]['value'], True)}</td></tr>")
    if branding:
        parts[0] = (parts[0].replace("default-src 'none';", "default-src 'none';img-src data:;")
                    .replace("#075c5a", branding["color"])
                    .replace("<title>", f"<title>{publisher} · "))
    parts.append("</table><h2>竞品事后比对</h2>")
    competitors = payload["filters"].get("competitors", [])
    if not competitors:
        parts.append("<p>未指定对照品牌，不推断竞品表现。</p>")
    for competitor in competitors:
        counts = []
        for run in (before, after):
            answers = [s["answer"] for s in run["samples"] if s["status"] == "succeeded" and s["answer"]]
            hits = sum(bool(find_mention_spans(a, competitor, [])) for a in answers)
            counts.append(f"{hits}/{len(answers)}" if answers else "未测量")
        parts.append(f"<p>{text(competitor)}：正文提及 {counts[0]} → {counts[1]}，不是排名。</p>")
    missing = [str(s["question_id"]) for s in after["samples"] if s["brand_mentioned"] is False]
    proposal = ("优先为未提及的题号 " + "、".join(missing) + " 补充产品适用条件与可验证示例。"
                if missing else "逐题核实功能、限制条件和数据出处，不将提及当成事实正确。")
    parts.append(f"<h2>修改建议与复测约定</h2><p>{proposal} 发布获批后第 7、14 天用相同题集、模型和解析版本复测。结果不保证增长，不能仅据差值归因。</p>")
    for role, run in (("基线", before), ("复测", after)):
        parts.append(f"<h2>{role} #{run['run_id']} · 题集 v{run['question_set_version']}</h2>"
                     f"<p>{text(run['source_label'])} · {text(run['window_start'])} 至 {text(run['window_end'])}</p>")
        for sample in run["samples"]:
            parts.append(f"<h3>#{sample['question_id']} {text(sample['question'])}</h3>"
                         f"<small>结果 #{sample['result_id']} · {text(sample['actual_model'])} · {text(sample['parser_version'])} · {text(sample['sampled_at'])}</small>"
                         f"<pre>{text(sample['answer'] or sample['error_code'])}</pre>")
            sources = "；".join(text(s["ownership"]) + " · " + text(s["url"]) for s in sample["sources"])
            parts.append(f"<p>来源：{sources or '无可核验来源'}</p><small>回答摘要 SHA-256：{text(sample['answer_hash'])}</small>")
    return "".join(parts + [footer, "</body></html>"]).encode("utf-8")
