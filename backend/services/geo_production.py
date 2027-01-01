"""Local model selection and bounded, auditable editorial transformations."""
import time
import asyncio
import json
import re

import httpx
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from backend.services.geo_features import Industry
from backend.services.geo_writing import normalized, semantics


class Voice(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    audience: str = Field(default="", max_length=50)
    tone: Literal["neutral", "practical", "expert"] = "neutral"
    terms: list[str] = Field(default_factory=list, max_length=8)
    industry: Industry | None = None


def rank(facts, profile, questions):
    """Keyword ordering only: do not add content to, or filter facts out of, a snapshot."""
    terms = {normalized(term) for term in profile.get("terms", []) if term}
    query = normalized(" ".join(questions))[:1000]
    pairs = {query[i:i+2] for i in range(len(query)-1)}

    def score(fact):
        text = normalized(fact["content"])
        return sum(4 for term in terms if term and term in text) + sum(p in text for p in pairs)

    return sorted(facts, key=score, reverse=True)


def distinct(content, facts):
    """Remove only repeated whole prose paragraphs; never touch an evidence block."""
    seen, kept = set(), []
    removed = 0
    for part in re.split(r"\n[ \t]*\n+", content):
        key = part.strip()
        if key in seen and len(key) >= 12 and not any(f["content"] in part or key in f["content"] for f in facts):
            removed += 1
        else:
            kept.append(part)
            seen.add(key)
    return ("\n\n".join(kept) if removed else content), removed


def tailor(title, content, profile, questions):
    tone = profile.get("tone")
    audience = profile.get("audience", "")
    if not tone or (tone == "neutral" and not audience):
        return title, content
    label, lead = {
        "neutral": ("阅读说明", "请结合自身需求核对原文。"),
        "practical": ("操作要点", "先列出你的实际需求，再对照资料逐项确认。"),
        "expert": ("评估要点", "以下区分资料依据与评估建议。决策前请复核适用条件及未披露的边界。"),
    }[tone]
    prefix = f"面向{audience}的" if audience else ""
    focus = str(questions[0]).strip()[:140] if questions else ""
    return ((prefix + label + "｜" + title)[:500],
            lead + ("\n\n本期问题：" + focus if focus else "") + "\n\n" + content)


async def adaptive(generate, kind, prompt, facts, industry, validate=None):
    """At most two local attempts; never cross the local/provider boundary."""
    from backend.services.sampling.adapters.local_draft import LocalInputTooLarge
    guided = bool(industry and kind == "article" and 2 <= len(facts) <= 4
                  and sum(len(f["content"]) for f in facts) <= 240)
    complex_brief = kind in ("video_script", "product_comparison") and len(facts) > 4
    start = time.monotonic()
    candidates = ([("geo-qwen:14b", "briefing"), ("geo-qwen:7b", "briefing")] if complex_brief else
                  [("geo-qwen:14b", "guided"), ("geo-qwen:7b", "briefing")] if guided else
                  [("geo-qwen:7b", "briefing"), ("geo-qwen:14b", "briefing")])
    history = []
    tokens = calls = 0
    complete_usage = True
    async with asyncio.timeout(225):
        for model, style in candidates:
            returned = False
            try:
                async with asyncio.timeout(110):
                    result = await generate(kind, prompt, facts, model=model, style=style)
                complete_usage &= result.get("tokens_used") is not None
                tokens += result.get("tokens_used") or 0
                calls += result.get("request_count", 1)
                returned = True
                data = json.loads(result["text"])
                if not isinstance(data, dict) or not data.get("title") or not data.get("entities"):
                    raise ValueError("missing structure")
                required = {"faq": ("faq",), "product_comparison": ("comparison_dimensions",),
                            "video_script": ("script", "storyboard", "material_suggestions")}
                if any(not data.get(key) for key in required.get(kind, ())):
                    raise ValueError("incomplete document")
                text = data["content"]
                used = {f["content"] for f in facts if f["content"] in text}
                if not used or (industry and len(used) < 2) or semantics(text, facts)["conflicts"]:
                    raise ValueError("insufficient support")
                if validate is not None:
                    validate(result["text"])
                result["route"] = dict(selected=model, style=style, prior=history,
                                       latency_ms=round(1000*(time.monotonic()-start)), evidence_count=len(facts),
                                       reason="短事实行业导读" if guided else "多来源复杂结构" if complex_brief else "常规结构化生成")
                result.update(tokens_used=tokens if complete_usage else None, request_count=calls,
                              retry_count=len(history))
                return result
            except LocalInputTooLarge as exc:
                if style != "guided" or len(prompt.encode()) > 6000:
                    raise
                history.append(dict(model=model, reason=type(exc).__name__))
            except (httpx.HTTPError, TimeoutError, ValueError, TypeError, KeyError) as exc:
                if not returned:
                    complete_usage = False
                    calls += 1
                history.append(dict(model=model, reason=type(exc).__name__))
    raise ValueError("本地候选模型均不可用或草稿未通过校验")
