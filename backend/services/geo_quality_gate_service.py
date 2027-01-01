"""可信 GEO 内容四类质量门服务。"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any, TypedDict

from backend.models.geo_trusted_models import GEOKnowledgeSnapshot


class QualityHit(TypedDict, total=False):
    """质量门命中定位信息。"""

    paragraph: int
    revision_id: int | None
    source_id: int | None
    reason: str
    hit_id: str


class GateResult(TypedDict):
    """单个质量门结果。"""

    passed: bool
    hits: list[QualityHit]


class QualityReport(TypedDict, total=False):
    """持久化质量门报告。"""

    schema_version: int
    rule_version: str
    checked_at: str
    gates: dict[str, GateResult]
    semantic_review: dict[str, list[str]]
    scores: dict[str, int]
    overall_passed: bool
    status: str
    error_code: str


def editorial_scores(content, facts, gates):
    """Local diagnostics, not plagiarism detection or an approval decision."""
    def grams(value):
        text = re.sub(r"\W+", "", value.lower())
        return [text[i:i+6] for i in range(len(text)-5)]

    # Do not treat the join between two exact quotes as new writing.
    known = {g for f in facts for g in grams(str(f.get("content", "")))}
    chunks = [g for line in content.splitlines() for g in grams(line)]
    sentences = [s.strip() for s in re.split(r"[。！？!?；\n]+", content) if s.strip()]
    numbers = lambda text: set(re.findall(r"\d+(?:\.\d+)?", text))
    supported = set().union(*(numbers(str(f.get("content", ""))) for f in facts))
    checks = [gates[k]["passed"] for k in ("fact_consistency", "source_coverage", "prohibited_claim")]
    checks.append(not numbers(content) - supported)
    return {
        "originality": round(100 * len(set(chunks) - known) / max(len(chunks), 1)),
        "consistency": round(100 * sum(checks) / len(checks)) if content.strip() and facts else 0,
        "readability": round(100 * len({s for s in sentences if 5 <= len(s) <= 55}) / max(len(sentences), 1)),
    }


class GEOQualityGateService:
    """执行事实、来源、禁用表述和结构四类质量门。"""

    rule_version = "geo-quality-rules-v3"

    def evaluate(
        self,
        snapshot: GEOKnowledgeSnapshot,
        generated: dict[str, Any],
        generation_type: str,
        *,
        checked_at: datetime | None = None,
    ) -> QualityReport:
        """返回不包含提示词和凭据的确定性质量报告。"""
        timestamp = (checked_at or datetime.now(timezone.utc)).astimezone(timezone.utc)
        members = snapshot.member_manifest.get("members", [])
        facts = [member for member in members if member.get("entry_type") != "prohibited_claim"]
        prohibited = [member for member in members if member.get("entry_type") == "prohibited_claim"]
        structured_fields = generated.get("structured_fields", {})
        content = str(generated.get("content", ""))
        checked_text = content
        if structured_fields.get("requires_grounding"):
            checked_text = "\n".join([str(generated.get("title", "")), content,
                                      json.dumps({k:v for k,v in structured_fields.items() if k!="edition"}, ensure_ascii=False)])
            if structured_fields.get("edition"):
                from backend.services.geo_edition import text_fields
                checked_text += "\n" + "\n".join(text_fields(structured_fields["edition"]))
        gates = {
            "fact_consistency": self._fact_consistency(content, structured_fields, facts),
            "source_coverage": self._source_coverage(structured_fields, facts),
            "prohibited_claim": self._prohibited_claim(checked_text, prohibited),
            "geo_structure": self._geo_structure(generated, generation_type),
        }
        overall_passed = all(gate["passed"] for gate in gates.values())
        report: QualityReport = {
            "schema_version": 1,
            "rule_version": self.rule_version,
            "checked_at": timestamp.isoformat(),
            "scores": editorial_scores(content, facts, gates),
            "gates": gates,
            "overall_passed": overall_passed,
        }
        if not overall_passed:
            report["status"] = "quality_failed"
            report["error_code"] = (
                "GEO_UNSUPPORTED_FACT"
                if not gates["source_coverage"]["passed"]
                else "GEO_QUALITY_GATE_FAILED"
            )
        if structured_fields.get("requires_grounding"):
            from backend.services.geo_writing import audit
            parts = [str(generated.get("title", "")), content, structured_fields.get("script", "")]
            for key, field in (("faq", "answer"), ("storyboard", "voiceover")):
                parts.extend(row.get(field, "") for row in structured_fields.get(key, []) if isinstance(row, dict))
            audit(report, "\n".join(str(p) for p in parts), facts, structured_fields)
        if structured_fields.get("edition"):
            from backend.services.geo_edition import validate_edition
            validate_edition(report, structured_fields, facts)
        scores = report["scores"]
        bindings = structured_fields.get("facts", [])
        invalid = {hit["revision_id"] for key in ("fact_consistency", "source_coverage")
                   for hit in gates[key]["hits"]}
        scores["citation"] = round(100 * sum(b.get("revision_id") not in invalid
                                for b in bindings) / max(1, len(bindings)))
        penalty = min(15, 5*len(report.get("semantic_review", {}).get("uncertain", [])))
        weighted = (4*scores["consistency"] + 3*scores["citation"] +
                    2*scores["readability"] + scores["originality"])/10
        scores["overall"] = max(0, min(100 if report["overall_passed"] else 59, round(weighted)-penalty))
        return report

    def _fact_consistency(
        self,
        content: str,
        structured_fields: dict[str, Any],
        facts: list[dict[str, Any]],
    ) -> GateResult:
        hits: list[QualityHit] = []
        declared_facts = structured_fields.get("facts", [])
        if structured_fields.get("requires_grounding") and not declared_facts:
            hits.append(self._hit(1, None, None, "正文未逐字引用任何快照事实"))
        for fact in declared_facts:
            revision_id = fact.get("revision_id")
            member = next((item for item in facts if item.get("revision_id") == revision_id), None)
            fact_text = str(fact.get("text", ""))
            if member is None or (fact_text and member.get("content") != fact_text):
                hits.append(self._hit(fact.get("paragraph", 1), revision_id, None, "事实与快照修订不一致"))
            elif structured_fields.get("requires_grounding"):
                pos = content.find(fact_text)
                if not fact_text.strip() or pos < 0 or fact.get("paragraph") != content.count("\n", 0, pos)+1:
                    hits.append(self._hit(fact.get("paragraph") or 1, revision_id, None, "引文缺失或段落位置错误"))
        for member in facts:
            fact_text = str(member.get("content", ""))
            if fact_text and fact_text in content and not any(
                fact.get("revision_id") == member.get("revision_id") for fact in declared_facts
            ):
                hits.append(self._hit(1, member.get("revision_id"), None, "正文事实未绑定快照修订"))
        return {"passed": not hits, "hits": hits}

    def _source_coverage(self, structured_fields: dict[str, Any], facts: list[dict[str, Any]]) -> GateResult:
        hits: list[QualityHit] = []
        for fact in structured_fields.get("facts", []):
            source_ids = fact.get("source_ids", [])
            if fact.get("external") and not source_ids:
                hits.append(self._hit(fact.get("paragraph", 1), fact.get("revision_id"), None, "外部事实缺少快照来源"))
                continue
            revision_id = fact.get("revision_id")
            member = next((item for item in facts if item.get("revision_id") == revision_id), None)
            allowed_sources = set(member.get("source_ids", [])) if member else set()
            if revision_id is None or not source_ids or not set(source_ids).issubset(allowed_sources):
                source_id = source_ids[0] if source_ids else None
                hits.append(self._hit(fact.get("paragraph", 1), revision_id, source_id, "事实未覆盖快照来源"))
        return {"passed": not hits, "hits": hits}

    def _prohibited_claim(self, content: str, prohibited: list[dict[str, Any]]) -> GateResult:
        hits: list[QualityHit] = []
        for member in prohibited:
            claim = str(member.get("content", "")).strip()
            if claim and claim in content:
                hits.append(self._hit(1, member.get("revision_id"), self._first_source(member), "命中 prohibited_claim 规则"))
            elif claim:
                words = [word for word in re.split(r"\s+", claim) if len(word) > 1]
                if words and all(word in content for word in words):
                    hits.append(self._hit(1, member.get("revision_id"), self._first_source(member), "命中 prohibited_claim 规则"))
        return {"passed": not hits, "hits": hits}

    def _geo_structure(self, generated: dict[str, Any], generation_type: str) -> GateResult:
        fields = generated.get("structured_fields", {})
        hits: list[QualityHit] = []
        if not generated.get("title") or not generated.get("content"):
            hits.append(self._hit(1, None, None, "标题和正文不能为空"))
        if not fields.get("entities"):
            hits.append(self._hit(1, None, None, "必须包含实体定义"))
        match generation_type:
            case "article":
                if not fields.get("facts"):
                    hits.append(self._hit(1, None, None, "文章必须包含事实绑定"))
            case "faq":
                if not fields.get("faq"):
                    hits.append(self._hit(1, None, None, "FAQ 必须包含问答项"))
            case "product_comparison":
                if not fields.get("comparison_dimensions"):
                    hits.append(self._hit(1, None, None, "比较内容必须包含比较维度"))
            case "video_script":
                if not fields.get("script") or not fields.get("storyboard") or not fields.get("material_suggestions"):
                    hits.append(self._hit(1, None, None, "视频脚本必须包含脚本、分镜和素材建议"))
            case _:
                hits.append(self._hit(1, None, None, "不支持的生成类型"))
        return {"passed": not hits, "hits": hits}

    @staticmethod
    def _first_source(member: dict[str, Any]) -> int | None:
        source_ids = member.get("source_ids", [])
        return source_ids[0] if source_ids else None

    @staticmethod
    def _hit(paragraph: int, revision_id: int | None, source_id: int | None, reason: str) -> QualityHit:
        seed = f"{paragraph}:{revision_id}:{source_id}:{reason}"
        return {
            "paragraph": int(paragraph),
            "revision_id": revision_id,
            "source_id": source_id,
            "reason": reason,
            "hit_id": hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16],
        }
