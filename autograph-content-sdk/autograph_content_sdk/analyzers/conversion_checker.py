"""
营销转化友好度检查器（Conversion Readiness Check）

确定性规则引擎（零 LLM 依赖）评估内容对"人"的转化力：
  - 8 项确定性质检规则（空洞词 / 过度限定 / 感叹号 / 被动语态 /
    CTA 缺失 / 具体性 / 顾客原话缺失 / 三拍叙事完整性）
  - 可选 LLM 判别（"Now you can" 测试）作为建议增强，不计入总分

总分 0-100，仅由确定性规则构成，保证可复现、可测试。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from autograph_content_sdk.conversion_rules import (
    ACTION_RE,
    BUZZWORD_RE,
    CTA_RE,
    HEDGE_RE,
    PAIN_RE,
    PASSIVE_MARKERS,
    VISION_RE,
)
from autograph_content_sdk.protocols import AIAdapter, ChatCapable

__all__ = ["ConversionCheckResult", "ConversionChecker"]

_CTC_RE = re.compile(r"[!！]")
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")

# 分项扣分上限（扣分制从 100 出发）
_DEDUCTION_CAPS = {
    "buzzwords": 12,
    "hedges": 5,
    "exclamations": 8,
    "passive": 5,
    "cta_missing": 10,
    "specificity": 8,
    "customer_language_missing": 5,
    "narrative": 36,  # 三拍 × 12
}

_NOW_YOU_CAN_PROMPT = (
    "把下面这句标题/利益点前面加上「现在你可以…」，判断结果是否"
    "【既吸引人又真实】。若空洞、模糊或牵强，判定 fail。\n"
    '只输出 JSON：{"result": "pass" 或 "fail", "reason": "一句话说明"}'
)


def _grade(score: float) -> str:
    """分数分段（对齐 GEO：poor/fair/good/excellent，阈值 50/75/85）。"""
    if score < 50:
        return "poor"
    if score < 75:
        return "fair"
    if score < 85:
        return "good"
    return "excellent"


def _split_thirds(content: str) -> tuple[str, str, str]:
    """按字符把内容切为 开/中/尾 三段（30%/40%/30%）。"""
    total = len(content)
    if total == 0:
        return "", "", ""
    head_end = int(total * 0.3)
    mid_end = int(total * 0.7)
    return content[:head_end], content[head_end:mid_end], content[mid_end:]


def _build_suggestion(category: str, priority: str, impact: float, title: str,
                      description: str, example: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """构造建议条目。"""
    return {
        "category": category,
        "priority": priority,
        "impact": impact,
        "title": title,
        "description": description,
        "example": example,
    }


@dataclass(frozen=True)
class ConversionCheckResult:
    """营销转化友好度评分结果。"""

    score: float                  # 0-100
    grade: str
    breakdown: Dict[str, Any]
    suggestions: List[Dict[str, Any]] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)


class ConversionChecker:
    """营销转化友好度检查器。"""

    def __init__(self, ai_adapter: Optional[AIAdapter] = None) -> None:
        self.ai_adapter = ai_adapter

    def check(
        self,
        content: str,
        title: str = "",
        customer_language: Optional[List[str]] = None,
    ) -> ConversionCheckResult:
        """对内容执行确定性转化质检（纯规则，不调用 LLM）。

        Args:
            content: 待检查文本（html/markdown/纯文本均可，按可见文本计算）
            title: 标题（参与三拍行动区判定）
            customer_language: 品牌档案顾客原话（提供时校验是否被引用）
        """
        issues: List[str] = []
        suggestions: List[Dict[str, Any]] = []
        breakdown: Dict[str, Any] = {}
        deductions: Dict[str, float] = {}

        body = content or ""
        if not body.strip():
            return ConversionCheckResult(
                score=0.0,
                grade=_grade(0.0),
                breakdown={"rules": {"empty": True}, "narrative": {}, "llm": None},
                suggestions=[],
                issues=["内容为空，无法评估"],
            )

        # ---- 词面规则（正则，确定性） ----
        buzzwords = BUZZWORD_RE.findall(body)
        if buzzwords:
            deductions["buzzwords"] = min(len(buzzwords) * 1.0, _DEDUCTION_CAPS["buzzwords"])
            suggestions.append(_build_suggestion(
                category="clarity", priority="high", impact=0.0,
                title="移除营销黑话与空洞词",
                description=f"检测到 {len(buzzwords)} 处空洞词/黑话（如「{'、'.join(sorted(set(buzzwords))[:4])}」）。"
                            "用具体描述替换，例如「高效工具」→「每周省 3 小时的工具」。",
            ))

        hedges = HEDGE_RE.findall(body)
        if hedges:
            deductions["hedges"] = min(len(hedges) * 0.5, _DEDUCTION_CAPS["hedges"])

        exclaim_count = len(_CTC_RE.findall(body))
        allowed = max(2, len(body) // 500 * 2)
        over_exclaim = exclaim_count - allowed
        if over_exclaim > 0:
            deductions["exclamations"] = min(over_exclaim * 1.0, _DEDUCTION_CAPS["exclamations"])

        passive_hits = [m for m in PASSIVE_MARKERS if m in body]
        if passive_hits:
            deductions["passive"] = min(len(passive_hits) * 0.5, _DEDUCTION_CAPS["passive"])

        has_cta = bool(CTA_RE.search(body))
        if not has_cta:
            deductions["cta_missing"] = _DEDUCTION_CAPS["cta_missing"]
            suggestions.append(_build_suggestion(
                category="conversion", priority="high", impact=0.0,
                title="补充明确的行动引导（CTA）",
                description="全文未检测到行动词。在结尾用「立即试用 / 获取完整指南」等具体动作收束。",
                example={"from": "希望这篇文章对你有帮助。", "to": "现在就把这套检查表用在下周的文章里——立即下载模板。"},
            ))

        sentences = [s for s in re.split(r"[。！？!?；\n]+", body) if s.strip()]
        if sentences:
            numeric_ratio = sum(1 for s in sentences if _NUMBER_RE.search(s)) / len(sentences)
            if numeric_ratio < 0.15:
                deductions["specificity"] = _DEDUCTION_CAPS["specificity"]
                suggestions.append(_build_suggestion(
                    category="specificity", priority="medium", impact=37.0,
                    title="为关键主张补充具体数据",
                    description="含数字的句子占比不足 15%。Princeton GEO 研究显示添加统计数据可提升 37% 可见度。"
                                "给每个重要论断配上数字、时间或可验证的结果。",
                ))

        # ---- 顾客原话缺失（有档案上下文时） ----
        if customer_language:
            quoted_hits = [line for line in customer_language if line and line in body]
            if not quoted_hits:
                deductions["customer_language_missing"] = _DEDUCTION_CAPS["customer_language_missing"]
                suggestions.append(_build_suggestion(
                    category="clarity", priority="medium", impact=0.0,
                    title="引用顾客原话",
                    description="品牌档案中有 {n} 条顾客原话但正文未引用。顾客语言比公司语言更有共鸣。"
                                .format(n=len(customer_language)),
                ))

        # ---- 三拍叙事完整性 ----
        head, mid, tail = _split_thirds(body)
        narrative_breakdown: Dict[str, str] = {}
        narrative_deduction = 0.0
        if not PAIN_RE.search(head):
            narrative_breakdown["beat_1_pain"] = "missing"
            narrative_deduction += 12
            suggestions.append(_build_suggestion(
                category="narrative", priority="high", impact=0.0,
                title="开头缺少「现状不适」",
                description="开头 30% 未命名读者痛点。用顾客原话/反问句让读者产生「就是说你本人」的识别。",
                example={"to": "你是不是又在为流量焦虑到半夜改标题？"},
            ))
        else:
            narrative_breakdown["beat_1_pain"] = "present"
        if not VISION_RE.search(mid):
            narrative_breakdown["beat_2_vision"] = "missing"
            narrative_deduction += 12
            suggestions.append(_build_suggestion(
                category="narrative", priority="high", impact=0.0,
                title="中部缺少「更好愿景」",
                description="在展开解决方案前先描绘不适消失后的状态，让读者看到目的地。",
            ))
        else:
            narrative_breakdown["beat_2_vision"] = "present"
        tail_text = tail + (f" {title}" if title else "")
        if not ACTION_RE.search(tail_text):
            narrative_breakdown["beat_3_action"] = "missing"
            narrative_deduction += 12
            suggestions.append(_build_suggestion(
                category="narrative", priority="high", impact=0.0,
                title="结尾缺少「行动路径」",
                description="结尾未明确「下一步」。让 CTA 成为弥合「不适→愿景」差距的桥。",
            ))
        else:
            narrative_breakdown["beat_3_action"] = "present"
        if narrative_deduction:
            deductions["narrative"] = narrative_deduction
        breakdown["narrative"] = narrative_breakdown

        # ---- 总分与建议排序 ----
        total_deduction = min(sum(deductions.values()), 90.0)  # 保底 10 分
        score = max(0.0, round(100.0 - total_deduction, 1))
        breakdown["rules"] = deductions
        breakdown["llm"] = None

        suggestions = sorted(
            suggestions,
            key=lambda s: (s["priority"] != "high", -(s["impact"] or 0)),
        )

        return ConversionCheckResult(
            score=score,
            grade=_grade(score),
            breakdown=breakdown,
            suggestions=suggestions,
            issues=issues,
        )

    async def check_with_llm(
        self,
        content: str,
        title: str = "",
        customer_language: Optional[List[str]] = None,
    ) -> ConversionCheckResult:
        """确定性质检 + "Now you can" LLM 判别（建议增强，不计入总分）。

        仅当配好支持 chat 的适配器且提供 title 时执行 LLM 判别；
        判别失败回退为基础结果，不影响分数。
        """
        base = self.check(content=content, title=title, customer_language=customer_language)

        if not (title and isinstance(self.ai_adapter, ChatCapable)):
            return base

        from dataclasses import replace

        llm_prompt = f"{_NOW_YOU_CAN_PROMPT}\n目标文案：{title}"
        try:
            llm_result = await self.ai_adapter.chat(
                messages=[
                    {"role": "system", "content": "你是文案清晰度评审。只输出 JSON。"},
                    {"role": "user", "content": llm_prompt},
                ],
                max_tokens=200,
                temperature=0.2,
            )
            content_out = (llm_result.get("content") or "").strip()
            if '"fail"' in content_out or "fail" in content_out[:12]:
                llm_state = "fail"
                llm_suggestions = [*base.suggestions, _build_suggestion(
                    category="clarity", priority="medium", impact=81.0,
                    title="通过「现在你可以…」测试",
                    description="标题经判别看似空洞或牵强。清晰文案相关联 +81% 转化"
                                "（copywriting 数据，ASSUMED）。重写标题让读者获得明确的新能力。",
                )]
                llm_suggestions = sorted(
                    llm_suggestions,
                    key=lambda s: (s["priority"] != "high", -(s["impact"] or 0)),
                )
            else:
                llm_state = "pass"
                llm_suggestions = base.suggestions
            new_breakdown = {**base.breakdown, "llm": {"now_you_can": llm_state, "title": title}}
            return replace(base, breakdown=new_breakdown, suggestions=llm_suggestions)
        except Exception as exc:  # noqa: BLE001 — LLM 判别失败不影响确定性结论
            return replace(
                base,
                breakdown={**base.breakdown, "llm": {"now_you_can": "error", "title": title, "error": str(exc)}},
            )