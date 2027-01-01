"""GEO 模型适配器：仅由快照原文绑定事实及来源，不信任模型返回的引用。"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

from backend.models.geo_trusted_models import GEOKnowledgeSnapshot
from backend.services.geo_delivery_usage import provider_usage
from backend.services.geo_generation_service import GeneratedContent, ModelAdapter


_FORMATS = {
    "article": "品牌/产品文章",
    "faq": "FAQ，另含 faq 数组，每项含 question 和 answer",
    "product_comparison": "产品对比，另含 comparison_dimensions 字符串数组",
    "video_script": "视频脚本，另含 script 旁白文本、storyboard 数组（每项含 visual 和 voiceover）"
                    "和 material_suggestions 字符串数组",
}


def _strings(value):
    return [s.strip() for s in value if isinstance(s, str) and s.strip()] if isinstance(value, list) else []


def _pairs(value, left, right):
    if not isinstance(value, list):
        return []
    return [{k: row[k].strip() for k in (left, right)} for row in value if isinstance(row, dict)
            and all(isinstance(row.get(k), str) and row[k].strip() for k in (left, right))]


def _draft(kind, text, facts, fallback_title):
    raw = text.strip()
    if raw.startswith("```"):
        raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    if raw.startswith(("{", "[")):
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("草稿结构无效")
    else:
        # 未遵循格式的纯文本仍可人工审阅，但不能通过结构质量门。
        data = {"content": raw}
    content = data.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("模型未返回有效草稿")
    title = data.get("title")
    title = title.strip()[:500] if isinstance(title, str) else ""
    bindings = []
    for fact in facts:
        quote = fact["content"]
        if quote.strip() and quote in content:
            bindings.append({
                "revision_id": fact["revision_id"], "source_ids": fact.get("source_ids", []),
                "text": quote, "paragraph": content[:content.index(quote)].count("\n") + 1,
            })
    fields = {
        "generation_type": kind, "entities": _strings(data.get("entities")),
        "facts": bindings, "requires_grounding": True,
    }
    if kind == "faq":
        fields["faq"] = _pairs(data.get("faq"), "question", "answer")
    elif kind == "product_comparison":
        fields["comparison_dimensions"] = _strings(data.get("comparison_dimensions"))
    elif kind == "video_script":
        script = data.get("script")
        fields.update(
            script=script.strip() if isinstance(script, str) else "",
            storyboard=_pairs(data.get("storyboard"), "visual", "voiceover"),
            material_suggestions=_strings(data.get("material_suggestions")),
        )
    return title or fallback_title, content, fields


class ModelManagerGenerationAdapter:
    model_version = "model-manager-generation-v2"
    rule_version = "geo-generation-rules-v2"

    def __init__(self, ai_manager: Any | None = None, *, runner: asyncio.Runner | None = None) -> None:
        self._ai_manager = ai_manager
        self._run = runner.run if runner is not None else asyncio.run

    def _load_manager(self) -> Any:
        if self._ai_manager is not None:
            return self._ai_manager
        from backend.services.sdk_bridge import ModelManagerAIAdapter
        return ModelManagerAIAdapter()

    def generate(
        self,
        generation_type: str,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any],
    ) -> GeneratedContent:
        facts = [m for m in snapshot.member_manifest["members"]
                 if m.get("entry_type") != "prohibited_claim" and m.get("content", "").strip()]
        if not facts:
            raise ValueError("快照没有可用事实")
        from backend.services.geo_writing import TEMPLATES, guide
        from backend.services.geo_production import Voice, adaptive, distinct, rank, tailor
        params = dict(input_params)
        previous = params.pop("_history", [])
        progress = params.pop("_checkpoint", None)
        depth = params.pop("depth", None)
        rules = dict(params.pop("_rules", {}))
        auto_route = rules.pop("auto_route",False)
        if rules:
            params["editorial_rules"] = rules
        longform = params.pop("longform", False)
        rhythm = params.pop("_rhythm", None)
        voice = params.pop("_voice", None)
        profile = Voice.model_validate(voice).model_dump() if voice else {}
        questions = params.get("questions", [])
        if profile:
            facts = rank(facts, profile, questions)
            params["brand_voice"] = profile
        industry = params.pop("industry", None)
        if industry is not None and (not isinstance(industry, str) or industry not in TEMPLATES or generation_type != "article"):
            raise ValueError("行业模板无效")
        from backend.services.geo_features import diagnostics, feature, focus
        mode = os.getenv("GEO_GENERATION_MODE", "provider")
        local_style = os.getenv("GEO_LOCAL_STYLE")
        original_count = len(facts)
        if industry and mode == "ollama" and local_style == "auto":
            facts = focus(facts, questions)
        params.pop("_delivery_batch", None)
        evidence = [{"type": m["entry_type"], "text": m["content"]} for m in facts]
        prompt = (
            f"请针对给定问题生成{_FORMATS[generation_type]}。只输出一个 JSON 对象，"
            "顶层字段包含 title 标题、content 完整正文、entities 实体名称字符串数组和上述类型专用字段。"
            "只能使用已核实事实，不得编造。正文须逐字引用至少一条完整事实，不输出来源编号或思考过程。\n"
            f"已核实事实：{json.dumps(evidence, ensure_ascii=False)}\n"
            f"问题与要求：{json.dumps(params, ensure_ascii=False, default=str)}"
        )
        guided = industry and mode == "ollama" and local_style == "guided"
        route = None
        if depth:
            from backend.services.geo_depth import generate
            if mode != "ollama" or generation_type != "article":
                raise ValueError("深度文章仅支持离线模型")
            args=(facts, questions, depth, profile, rules, previous, params.get("style",""), rhythm, progress, industry)
            if auto_route:
                from backend.services.geo_depth import routed,finish,similarity
                from backend.services.geo_quality_gate_service import GEOQualityGateService
                def check_deep(candidate):
                    title,body,fields=_draft("article",candidate["text"],facts,"")
                    quotes=sorted({f["text"] for f in fields["facts"]},key=body.index)
                    title,body,fields["entities"]=finish(title,body,fields["entities"],candidate["writing"],quotes,questions)
                    fields["depth"]=depth
                    if industry:
                        fields["industry"]=industry
                    if rules:
                        fields["editorial_rules"]=rules
                    if previous:
                        fields["previous_overlap"]=similarity(body,previous,quotes)
                    from backend.services.geo_copydesk import inspect_copy
                    review = inspect_copy(title,body,depth,semantic=True)
                    # Weak lexical matches alone are not a rejection: require independent signals.
                    if (review.get("title_matches")==0 and
                        sum("章名关键词未在正文出现" in part["hints"] for part in review["sections"]) >= 3):
                        raise ValueError("标题和多个章节均偏离正文")
                    draft={"title":title,"content":body,"structured_fields":fields}
                    report=GEOQualityGateService().evaluate(snapshot,draft,"article")
                    if not report["overall_passed"]:
                        raise ValueError("本地深度稿未通过核查")
                    from backend.services.geo_inspection import analyse,coverage
                    inspection=analyse(body,quotes,fields.get("previous_overlap",0))
                    candidate["writing"]["inspection"]=inspection
                    candidate["writing"]["coverage"]=coverage(body,quotes)
                    candidate["writing"]["rank_score"]=max(0,report["scores"]["overall"]-2*len(review["alerts"])-4*len(review["semantic"])-inspection["penalty"])
                    return title,body,fields
                result=self._run(routed(args,check_deep))
                route={**result["route"],"snapshot_count":original_count}
            else:
                result=self._run(generate(*args))
        elif mode == "ollama":
            from backend.services.sampling.adapters.local_draft import generate_local
            if local_style == "auto":
                from backend.services.geo_quality_gate_service import GEOQualityGateService

                def validate(candidate):
                    # Gate the model output before templating. Workers re-evaluate the final article.
                    candidate_title, body, structure = _draft(generation_type, candidate, facts, "")
                    check = GEOQualityGateService().evaluate(snapshot, dict(
                        title=candidate_title, content=body, structured_fields=structure), generation_type)
                    if not check["overall_passed"]:
                        raise ValueError("本地候选稿未通过质检")

                result = self._run(adaptive(generate_local, generation_type, prompt, facts, industry, validate))
                route = result["route"]
                route["snapshot_count"] = original_count
                guided = route["style"] == "guided"
            else:
                result = self._run(generate_local(generation_type, prompt, facts, style="briefing") if industry and not guided
                                   else generate_local(generation_type, prompt, facts))
        elif mode == "provider":
            result = self._run(self._load_manager().generate_text(
                prompt=prompt, max_tokens=2048, temperature=0.4, user_id=snapshot.user_id,
            ))
        else:
            raise ValueError("未知生成模式，不调用供应商")
        text = result.get("text") or result.get("content")
        if (not isinstance(text, str) or not text.strip() or result.get("error")
                or result.get("finish_reason") in ("length", "content_filter")):
            raise ValueError("模型未返回完整草稿")
        title, content, fields = result.pop("final_draft",None) or _draft(generation_type, text, facts, f"{generation_type}-{snapshot.snapshot_hash[:8]}")
        edits = []
        if depth and not auto_route:
            from backend.services.geo_depth import finish
            selected=sorted({f["text"] for f in fields["facts"]},key=content.index)
            title,content,fields["entities"]=finish(title,content,fields["entities"],result["writing"],selected,questions)
        if industry and not depth:
            quotes = sorted({b["text"] for b in fields["facts"]}, key=content.index)
            base = content
            article = feature(industry, title, quotes, content, questions) if guided else None
            if article:
                title, content, cuts = article
                edits.append("按读者问题分节，合并核查建议")
                if cuts:
                    edits.append(f"移除相似建议 {cuts} 处")
            else:
                title, content = guide(industry, title, quotes, content if guided else None)
            fields["industry"] = industry
            for binding in fields["facts"]:
                binding["paragraph"] = content[:content.index(binding["text"])].count("\n") + 1
            steps = result["writing"]["steps"] if guided else ["模型选材", "插入原文"]
            result["writing"] = {"style": "industry", "sections": len(quotes),
                                 "steps": [*steps, "行业核对建议", "事实复核"]}
            if longform:
                from backend.services.geo_longform import chapters
                content, sections = chapters(industry, quotes, content if article else base)
                result["writing"].update(style="chapters", sections=sections)
                edits.append("按证据和情境组织五章")
        if generation_type == "article":
            if rhythm and not depth:
                from backend.services.geo_longform import apply_style
                content = apply_style(content, [b["text"] for b in fields["facts"]], rhythm)
                edits.append("复用项目样稿句式与段落节奏")
            content, removed = distinct(content, facts)
            if removed:
                edits.append(f"移除重复段落 {removed} 处")
            if not depth and profile and (profile["tone"] != "neutral" or profile["audience"]):
                title, content = tailor(title, content, profile, questions)
                edits.append("应用品牌写作设置")
            for binding in fields["facts"]:
                binding["paragraph"] = content[:content.index(binding["text"])].count("\n") + 1
            if depth:
                fields["depth"] = depth
                if industry:
                    fields["industry"] = industry
            if rules:
                fields["editorial_rules"] = rules
            if previous:
                from backend.services.geo_depth import similarity
                score = similarity(content, previous, [b["text"] for b in fields["facts"]])
                edits.append(f"对比 {len(previous)} 篇已批准文章，最高正文重合 {score}%")
                fields["previous_overlap"] = score
        if result.get("writing"):
            result["writing"]["diagnostics"] = diagnostics(content, [b["text"] for b in fields["facts"]])
            if depth:
                from backend.services.geo_copydesk import inspect_copy
                result["writing"]["copy_review"] = inspect_copy(title,content,depth,semantic=True)
        usage = provider_usage(result)
        if depth:
            meter = result.get("meter") or (route or {}).get("meter") or {}
            for name in ("known_tokens", "read_timeouts", "responses"):
                if name in meter:
                    usage[name] = meter[name]
        return {
            "title": title, "content": content, "structured_fields": fields,
            "metadata": {
                **({"_candidates":result["_candidates"]} if result.get("_candidates") else {}),
                **({"writing": result["writing"]} if result.get("writing") else {}),
                **({"route": route} if route else {}),
                **({"edits": edits} if edits else {}),
                "model_version": result.get("model") or self.model_version,
                "rule_version": self.rule_version,
                "cost_summary": {"currency": "USD", "amount": usage.get("cost_usd"), **usage},
            },
            "knowledge_snapshot_hash": snapshot.snapshot_hash,
            "question_ids": list(question_ids),
        }


def make_generation_adapter(ai_manager: Any | None = None, *, runner=None) -> ModelAdapter:
    return ModelManagerGenerationAdapter(ai_manager=ai_manager, runner=runner)
