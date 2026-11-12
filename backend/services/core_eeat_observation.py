"""CORE-EEAT 80 项观察的模型适配器（观察层，非分数层）。

职责边界（方案 §9.1）：
- **谁判定**：本模块通过现有 LLM 适配层（ModelManagerAIAdapter）逐项产出
  `{id, state, reason, evidence}`；**不产出任何分数**——总分只能由
  `rubric-score.py`（vendored）计算。
- 证据不足 ⇒ `unknown`（不视为 partial/fail）；仅 catalog 声明 conditional 的
  项且条件不满足 ⇒ `na`（需理由）。
- 高风险内容（医疗/法律/金融等 YMYL）只审证据与表述，**不得伪造专家审阅**。
- 模型判定失败 / 未配置 ⇒ 抛 `CoreEeaTRuntimeUnavailable`（等价方案 §5.2 #3：
  审计未执行，不扣配额、不编造观察）。

提示词为初版（80 项判定提示工程），项标准锚定 vendored
`references/core-eeat-benchmark.md`；后续迭代不改变字段契约。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from backend.services.core_eeat_audit_service import (
    CoreEeaTRuntimeUnavailable,
    DIMENSION_SPECS,
)

logger = logging.getLogger(__name__)

# 上游 framework-catalog.json 声明 conditional（na 合法）的项：
# O03/O05/O10、E01-E05/E10、Exp01/Exp02/Exp04/Exp05/Exp07/Exp09、A07、T04、T08
CONDITIONAL_ITEMS = {
    "O03", "O05", "O10",
    "E01", "E02", "E03", "E04", "E05", "E10",
    "Exp01", "Exp02", "Exp04", "Exp05", "Exp07", "Exp09",
    "A07",
    "T04", "T08",
}

VALID_STATES = {"pass", "partial", "fail", "unknown", "na"}
VALID_EVIDENCE_TYPES = {"measured", "user-provided", "calculated", "estimated", "proxy"}
VALID_CONFIDENCE = {"high", "medium", "low"}


def _item_dimension_label() -> str:
    """生成 8 维度的中文-英文对照标签（进 prompt）。"""
    return "\n".join(
        f"- {prefix}: {name}（{prefix}01–{prefix}10）"
        for prefix, name, _count in DIMENSION_SPECS
    )


def build_observation_prompt(context: dict[str, Any]) -> str:
    """构建 80 项审计观察提示词（模型只判项，不算分）。"""
    items = context["item_ids"]
    conditional = ", ".join(sorted(CONDITIONAL_ITEMS))
    background = {
        "target": context.get("target", ""),
        "title": context.get("title", ""),
        "content": context.get("content", ""),
        "content_type": context.get("content_type", ""),
        "market": context.get("market", "us"),
        "observed_at": context.get("observed_at", ""),
        "profile": context.get("profile", "blog-post"),
    }
    return (
        "你是 CORE-EEAT 审计观察员。内容质量判定标准锚定 "
        "Aaron Marketing Skills v20.2.0 的 references/core-eeat-benchmark.md（80 项定义）。\n"
        f"目标：{background['target']}\n"
        f"声明类型：{background['content_type']}；市场：{background['market']}；"
        f"证据冻结日：{background['observed_at']}；profile：{background['profile']}\n\n"
        f"【正文标题】{background['title']}\n"
        f"【正文内容】\n{background['content'][:12000]}\n\n"
        f"维度：\n{_item_dimension_label()}\n\n"
        "对下列 80 项逐项判定，输出 JSON 数组，每项：\n"
        '{"id": "C01", "state": "pass|partial|fail|unknown|na", "reason": "中文依据", '
        '"evidence": {"type": "measured|user-provided|calculated|estimated|proxy", '
        '"source": "段落/事实ID/URL", "observed_at": "2026-11-12", "confidence": "high|medium|low"}}\n\n'
        "规则：\n"
        "1. state 只能是 pass/partial/fail/unknown/na；pass=10 分、partial=5、fail=0；"
        "分数由系统计算，你只给 state 和理由。\n"
        "2. 适用但证据不足 ⇒ unknown（必须给 gap 理由）；**不得**把 unknown 当 partial/fail。\n"
        f"3. 仅以下项在条件不满足时可用 na（须给理由）：{conditional}；"
        "其余项不得 na。\n"
        "4. 证据 observed_at 不得晚于审计观察日；无证据来源则不得判 pass/partial/fail。\n"
        "5. 否决项提示：C01（标题/承诺与内容实质不符）、R10（实质性内部事实矛盾）、"
        "T04（存在关联/付费/联盟关系而必要披露缺失）。\n"
        "6. 医疗/法律/金融等高风险内容：只审证据与表述，**不得声称任何专家已审阅**。\n"
        "7. 高置信请求：优先 measured/calculated 证据；模型推断标 estimated。\n\n"
        f"请输出 80 项的 JSON 数组（id 必须覆盖全部：{'、'.join(items[:10])} … "
        f"{'、'.join(items[-10:])}）："
    )


def _extract_json_array(text: str) -> list[Any]:
    """从模型输出中提取 JSON 数组（容忍 markdown ```json 围栏）。"""
    fenced = re.findall(r"```(?:json)?\s*(.*?)```", text, flags=re.S)
    candidates = [text] + fenced
    for candidate in candidates:
        body = candidate.strip()
        first = body.find("[")
        last = body.rfind("]")
        if first < 0 or last <= first:
            continue
        try:
            parsed = json.loads(body[first : last + 1])
        except (TypeError, ValueError):
            continue
        if isinstance(parsed, list):
            return parsed
    raise CoreEeaTRuntimeUnavailable("观察模型输出未包含合法 JSON 数组")


def _normalize_observation(item: dict[str, Any], expected_ids: list[str]) -> dict[str, Any]:
    """规整单条观察：校验 id/state/evidence，非法字段丢弃而非编造。"""
    item_id = str(item.get("id", ""))
    if item_id not in expected_ids:
        return {"id": item_id, "state": "unknown", "reason": "模型返回未知项 ID，视为未观察"}
    state = str(item.get("state", "")).strip()
    if state not in VALID_STATES:
        return {"id": item_id, "state": "unknown", "reason": f"非法 state {state!r}，视为未知"}
    result: dict[str, Any] = {
        "id": item_id,
        "state": state,
        "reason": str(item.get("reason", "") or "").strip(),
    }
    if state in {"pass", "partial", "fail"}:
        evidence = item.get("evidence")
        if isinstance(evidence, dict):
            normalized = _normalize_evidence(evidence)
            if normalized is not None:
                result["evidence"] = normalized
    return result


def _normalize_evidence(evidence: dict[str, Any]) -> dict[str, Any] | None:
    """校验证据字段；不完整证据不携带（上层判 unknown 语义由 scorer 兜底）。"""
    ev_type = str(evidence.get("type", ""))
    source = str(evidence.get("source", "") or "").strip()
    confidence = str(evidence.get("confidence", ""))
    if ev_type not in VALID_EVIDENCE_TYPES or not source or confidence not in VALID_CONFIDENCE:
        return None
    normalized: dict[str, Any] = {
        "type": ev_type,
        "source": source,
        "observed_at": str(evidence.get("observed_at", "") or "") or None,
        "confidence": confidence,
    }
    if normalized.get("observed_at") is None:
        normalized.pop("observed_at")
    return normalized


class ModelCoreEeaTObservationAdapter:
    """调用真实模型供应商逐项判定 80 项观察（生产路径）。"""

    def __init__(self, ai_manager: Any | None = None) -> None:
        self._ai_manager = ai_manager

    def _generator(self) -> Any:
        if self._ai_manager is not None:
            return self._ai_manager
        from backend.services.sdk_bridge import ModelManagerAIAdapter
        return ModelManagerAIAdapter()

    def observe(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        """产出 80 项观察；模型不可用/输出不可解析 ⇒ 抛 RuntimeUnavailable。"""
        expected_ids = list(context.get("item_ids") or [])
        try:
            result = self._generator().generate_text(
                prompt=build_observation_prompt(context),
                max_tokens=4096,
                temperature=0.1,
            )
        except Exception as exc:  # noqa: BLE001 — 观察层异常统一按 runtime 不可用
            raise CoreEeaTRuntimeUnavailable(f"观察模型调用失败: {str(exc)[:200]}") from exc
        if isinstance(result, dict):
            text = result.get("text") or result.get("content") or ""
        else:
            text = str(result or "")
        parsed = _extract_json_array(text)
        return self._finalize(parsed, expected_ids)

    def _finalize(
        self, parsed: list[Any], expected_ids: list[str]
    ) -> list[dict[str, Any]]:
        """按预期 80 项补齐：缺项落 unknown，绝不编造得分事实。"""
        by_id: dict[str, dict[str, Any]] = {}
        for raw in parsed:
            if isinstance(raw, dict) and raw.get("id"):
                by_id[str(raw["id"])] = _normalize_observation(raw, expected_ids)
        return [
            by_id.get(item_id, {"id": item_id, "state": "unknown", "reason": "模型未输出该项"})
            for item_id in expected_ids
        ]


def make_core_eeat_observation_adapter(ai_manager: Any | None = None) -> ModelCoreEeaTObservationAdapter:
    """返回真实观察适配器（生产路径）。"""
    return ModelCoreEeaTObservationAdapter(ai_manager=ai_manager)