#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Answer Block 深度优化服务

分析内容并提供 Answer Block 优化建议
"""

import re
import os
import sys
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)


@dataclass
class AnswerBlockOpportunity:
    keyword: str
    block_type: str  # howto, faq, definition, steps
    matched_text: str
    position: int
    score: float


class AnswerBlockOptimizer:
    """Answer Block 深度优化"""

    BLOCK_TYPES = ["howto", "faq", "definition", "steps"]

    def __init__(self):
        self.patterns = {
            "howto": [
                r"如何(.+?)[\n，。,.]",
                r"怎么(.+?)[\n，。,.]",
                r"怎样(.+?)[\n，。,.]",
                r"how to (.+?)[\n,. ]",
                r"ways to (.+?)[\n,. ]",
            ],
            "faq": [
                r"常见问题[：:]\s*([^问答]+[?？])",
                r"Q[：:]?\s*(.+)",
                r"(.+?)[?？]\s*答[：:]\s*(.+)",
            ],
            "definition": [
                r"是(.+?)[\n，。,.，](?!不)",
                r"称为(.+?)[\n，。,.，]",
                r"定义[为:]?(.+?)[\n，。,.，]",
                r"means? (.+?)[\n,. ]",
            ],
            "steps": [
                r"步骤[一二三四五六七八九十0-9]+[：:]\s*(.+)",
                r"step [0-9]+[.:]\s*(.+)",
                r"第[一二三四五六七八九十0-9]+步[：:]\s*(.+)",
            ],
        }

    async def analyze(self, content: str, target_keyword: str) -> Dict[str, Any]:
        """分析内容并提供 Answer Block 优化建议"""
        opportunities = self._find_opportunities(content, target_keyword)
        scored = [self._score_opportunity(content, opp) for opp in opportunities]

        templates = []
        for opp in scored:
            templates.append(self._generate_template(opp))

        return {
            "opportunities": scored,
            "templates": templates,
            "estimated_impact": self._estimate_impact(scored),
            "implementation_guide": self._generate_guide(templates),
        }

    def _find_opportunities(self, content: str, keyword: str) -> List[AnswerBlockOpportunity]:
        opportunities = []
        for block_type, patterns in self.patterns.items():
            for pattern in patterns:
                for match in re.finditer(pattern, content, re.IGNORECASE):
                    opportunities.append(AnswerBlockOpportunity(
                        keyword=match.group(1).strip() if match.groups() else keyword,
                        block_type=block_type,
                        matched_text=match.group(0).strip(),
                        position=match.start(),
                        score=0.0,
                    ))
        return opportunities

    def _score_opportunity(self, content: str, opp: AnswerBlockOpportunity) -> AnswerBlockOpportunity:
        factors = {
            "keyword_density": min(content.count(opp.keyword) / 10, 1.0),
            "content_length": min(len(content) / 1500, 1.0),
            "structure_score": self._calculate_structure_score(content, opp),
            "answer_quality": self._calculate_answer_quality(opp),
        }

        weights = {
            "keyword_density": 0.25,
            "content_length": 0.15,
            "structure_score": 0.30,
            "answer_quality": 0.30,
        }

        opp.score = sum(factors[k] * weights[k] for k in factors) * 100
        return opp

    def _calculate_structure_score(self, content: str, opp: AnswerBlockOpportunity) -> float:
        score = 0.5
        if re.search(r"[①②③④⑤]|[0-9]+[.、]", content):
            score += 0.2
        if re.search(r"<[^>]+>", content):
            score += 0.1
        if len(content) > 500:
            score += 0.2
        return min(score, 1.0)

    def _calculate_answer_quality(self, opp: AnswerBlockOpportunity) -> float:
        if len(opp.matched_text) > 50:
            return 0.8
        elif len(opp.matched_text) > 20:
            return 0.5
        return 0.3

    def _generate_template(self, opp: AnswerBlockOpportunity) -> Dict[str, Any]:
        if opp.block_type == "howto":
            return self._howto_template(opp)
        elif opp.block_type == "faq":
            return self._faq_template(opp)
        elif opp.block_type == "definition":
            return self._definition_template(opp)
        return self._steps_template(opp)

    def _howto_template(self, opp: AnswerBlockOpportunity) -> Dict[str, Any]:
        return {
            "type": "HowTo",
            "schema": {
                "@context": "https://schema.org",
                "@type": "HowTo",
                "name": f"如何{opp.keyword}",
                "description": f"关于'{opp.keyword}'的详细步骤指南",
                "step": [
                    {
                        "@type": "HowToStep",
                        "name": "步骤 1",
                        "text": "步骤 1 详细说明..."
                    },
                    {
                        "@type": "HowToStep",
                        "name": "步骤 2",
                        "text": "步骤 2 详细说明..."
                    },
                ],
                "totalTime": "PT15M",
            },
            "markdown": f"""## 如何{opp.keyword}

### 步骤 1
详细说明...

### 步骤 2
详细说明...

> 💡 **提示**: 按照以上步骤操作即可完成目标。""",
        }

    def _faq_template(self, opp: AnswerBlockOpportunity) -> Dict[str, Any]:
        return {
            "type": "FAQPage",
            "schema": {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f"关于 {opp.keyword} 的常见问题",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "详细回答内容..."
                        }
                    }
                ]
            },
            "markdown": f"""## 常见问题

### 关于 {opp.keyword}
**答**: 详细回答内容...

> 💡 **提示**: 如有更多问题，请联系我们的支持团队。""",
        }

    def _definition_template(self, opp: AnswerBlockOpportunity) -> Dict[str, Any]:
        return {
            "type": "Article",
            "schema": {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": f"{opp.keyword}是什么",
                "author": {"@type": "Organization", "name": "Autograph.ai"},
                "datePublished": "2026-01-01",
            },
            "markdown": f"""## {opp.keyword}是什么

**定义**: 详细定义说明...

**特点**:
- 特点 1
- 特点 2
- 特点 3

> 📚 **参考来源**: [添加权威来源链接]""",
        }

    def _steps_template(self, opp: AnswerBlockOpportunity) -> Dict[str, Any]:
        return {
            "type": "HowTo",
            "schema": {
                "@context": "https://schema.org",
                "@type": "HowTo",
                "name": f"{opp.keyword}操作步骤",
                "step": [
                    {"@type": "HowToStep", "name": "步骤 1", "text": "..."},
                    {"@type": "HowToStep", "name": "步骤 2", "text": "..."},
                ]
            },
            "markdown": f"""## 操作步骤

1. 步骤 1 详细说明
2. 步骤 2 详细说明
3. 步骤 3 详细说明

> ✅ **完成**: 按照以上步骤即可完成操作。""",
        }

    def _estimate_impact(self, opportunities: List[AnswerBlockOpportunity]) -> Dict[str, Any]:
        if not opportunities:
            return {"estimated_improvement": "0%", "priority": "low"}

        avg_score = sum(o.score for o in opportunities) / len(opportunities)
        high_quality = sum(1 for o in opportunities if o.score > 70)

        return {
            "estimated_improvement": f"{int(avg_score * 0.3)}%",
            "priority": "high" if high_quality >= 2 else "medium" if high_quality == 1 else "low",
            "high_quality_opportunities": high_quality,
        }

    def _generate_guide(self, templates: List[Dict[str, Any]]) -> str:
        if not templates:
            return "当前内容暂无明显的 Answer Block 优化机会。"

        guide = "## 实施指南\n\n"
        for i, t in enumerate(templates, 1):
            guide += f"### {i}. 添加 {t['type']} 结构\n"
            guide += f"**建议**: 在内容中新增 {t['type']} 区块\n"
            guide += f"**JSON-LD Schema**: 已准备好，可直接添加到页面 `<head>` 中\n\n"

        guide += "> 💡 **提示**: 使用结构化数据可提高内容在 AI 搜索引擎中的引用概率。"
        return guide


_answer_block_optimizer: Optional[AnswerBlockOptimizer] = None


def get_answer_block_optimizer() -> AnswerBlockOptimizer:
    global _answer_block_optimizer
    if _answer_block_optimizer is None:
        _answer_block_optimizer = AnswerBlockOptimizer()
    return _answer_block_optimizer
