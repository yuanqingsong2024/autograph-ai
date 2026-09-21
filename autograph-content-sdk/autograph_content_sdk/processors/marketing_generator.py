"""
营销内容生成器

基于确定性模板资产（marketing_templates）构建营销文案生成提示词，
调用注入的 AIAdapter 生成标题 / Hook / 三拍叙事文章，输出带决策注解。

调用方式：优先 ChatCapable.chat（system prompt 约束 JSON 输出），
不支持 chat 的适配器降级到 generate_text。模型返回空或 JSON 解析失败时
回退为确定性模板填充（对齐 geo 生成 MockModelAdapter 的回退占位风格）。
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from autograph_content_sdk.marketing_templates import (
    GENERATION_RULES,
    HEADLINE_FORMULAS,
    HOOK_MOVES,
    NARRATIVES,
    PSYCHOLOGY_TAGS,
)
from autograph_content_sdk.protocols import AIAdapter, ChatCapable

__all__ = ["MarketingGenerator"]

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def _extract_json(content: str) -> Optional[Dict[str, Any]]:
    """从模型输出提取 JSON 对象（容忍 markdown 围栏）。"""
    text = content.strip()
    block = _JSON_BLOCK_RE.search(text)
    if block:
        text = block.group(1).strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # 尝试截取第一个 { 到最后一个 }
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                return None
        else:
            return None
    return parsed if isinstance(parsed, dict) else None


def _formula_fill(formula_id: str, topic: str, audience: str) -> str:
    """确定性回退：用 topic/audience 填充公式模板的主要变量。"""
    formula = next(
        (f["formula"] for f in HEADLINE_FORMULAS if f["id"] == formula_id),
        "{result}",
    )
    filled = formula.replace("{result}", topic).replace("{audience}", audience or "你")
    return re.sub(r"\{[a-z_]+\}", topic, filled)


class MarketingGenerator:
    """营销内容生成器（标题 / Hook 矩阵 / 三拍叙事文章）。"""

    def __init__(self, ai_adapter: AIAdapter) -> None:
        self.ai_adapter = ai_adapter

    # ------------------------------------------------------------------
    # 内部调用与解析
    # ------------------------------------------------------------------

    async def _call(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        max_tokens: int,
        temperature: float,
        adapter_kwargs: Dict[str, Any],
    ) -> Dict[str, Any]:
        """调用适配器（chat 优先，generate_text 降级）。"""
        if isinstance(self.ai_adapter, ChatCapable):
            try:
                return await self.ai_adapter.chat(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature,
                    **adapter_kwargs,
                )
            except AttributeError:
                pass  # runtime_checkable 通过但实现不完整，走 generate_text
        return await self.ai_adapter.generate_text(
            prompt=f"{system_prompt}\n\n{user_prompt}",
            max_tokens=max_tokens,
            temperature=temperature,
            **adapter_kwargs,
        )

    @staticmethod
    def _meta(result: Dict[str, Any]) -> Dict[str, Any]:
        """提取调用元信息供返回契约使用。"""
        return {
            "model": result.get("model", "unknown"),
            "provider": result.get("provider", "unknown"),
            "cost": result.get("cost", 0.0),
            "tokens_used": result.get("tokens_used", 0),
        }

    @staticmethod
    def _base_system(task_desc: str) -> str:
        """公共系统提示词：任务描述 + 固定生成规则。"""
        rules = "\n".join(f"{i + 1}. {rule}" for i, rule in enumerate(GENERATION_RULES))
        return (
            f"你是转化文案专家。{task_desc}\n"
            "生成规则（必须全部遵守）：\n"
            f"{rules}\n"
            "输出严格为合法 JSON，不要输出其他内容。"
        )

    # ------------------------------------------------------------------
    # 标题矩阵生成
    # ------------------------------------------------------------------

    async def generate_headlines(
        self,
        topic: str,
        audience: str = "",
        formula_ids: Optional[List[str]] = None,
        brand_context: str = "",
        n_per_formula: int = 1,
        *,
        max_tokens: int = 2048,
        temperature: float = 0.8,
        **adapter_kwargs: Any,
    ) -> Dict[str, Any]:
        """按标题公式矩阵生成标题。

        Returns:
            {"success": True, "items": [{formula_id, formula, headline, rationale}],
             "model", "provider", "cost", "tokens_used", "fallback"}
        """
        selected = [
            f
            for f in HEADLINE_FORMULAS
            if not formula_ids or f["id"] in formula_ids
        ]
        formula_lines = "\n".join(
            f'- {f["id"]}｜{f["name"]}｜公式：{f["formula"]}｜示例：{f["example"]}'
            for f in selected
        )
        system = self._base_system(
            "根据给定主题与受众，按指定公式生成营销标题。"
            "变量必须贴合主题与受众，不可生搬套用。"
            f"每个公式生成 {max(1, int(n_per_formula))} 个变体。"
        )
        user = "\n".join(
            [
                f"主题：{topic}",
                f"受众：{audience or '（未提供，按目标人群合理推断）'}",
                f"品牌上下文：\n{brand_context}" if brand_context else "",
                f"可用公式：\n{formula_lines}",
                "输出 JSON：{\"items\": [{\"formula_id\": \"...\", \"formula\": \"...\", "
                "\"headline\": \"...\", \"rationale\": \"为什么成立 + 应用的转化原则\"}]}",
            ]
        )
        result = await self._call(system, user, max_tokens=max_tokens, temperature=temperature, adapter_kwargs=adapter_kwargs)
        content = result.get("content", "") or ""
        parsed = _extract_json(content)
        meta = self._meta(result)

        raw_items = (parsed or {}).get("items", []) if parsed else []
        if isinstance(raw_items, list) and raw_items:
            items = []
            formula_map = {f["id"]: f for f in selected}
            for item in raw_items:
                if not isinstance(item, dict):
                    continue
                fid = str(item.get("formula_id", ""))
                formula = formula_map.get(fid, {})
                items.append(
                    {
                        "formula_id": fid,
                        "formula": formula.get("formula", item.get("formula", "")),
                        "headline": str(item.get("headline", "")),
                        "rationale": str(item.get("rationale", "")),
                    }
                )
            if items:
                return {"success": True, "items": items, "fallback": False, **meta}

        fallback_items = []
        for f in selected:
            fallback_items.append(
                {
                    "formula_id": f["id"],
                    "formula": f["formula"],
                    "headline": _formula_fill(f["id"], topic, audience),
                    "rationale": f"回退占位（模型不可用）：{f['name']}",
                }
            )
        return {"success": True, "items": fallback_items, "fallback": True, **meta}

    # ------------------------------------------------------------------
    # Hook 矩阵生成
    # ------------------------------------------------------------------

    async def generate_hooks(
        self,
        topic: str,
        segment: str = "",
        motivation: str = "",
        format: str = "",
        n: int = 8,
        *,
        max_tokens: int = 2048,
        temperature: float = 0.8,
        **adapter_kwargs: Any,
    ) -> Dict[str, Any]:
        """按 Hook 招式矩阵生成 标题 / 首句 / 摘要金句。

        Returns:
            {"success": True, "items": [{move_id, move, headline, opening_line,
             golden_sentence, rationale}], "model", "provider", "cost", "fallback"}
        """
        selected = HOOK_MOVES
        move_lines = "\n".join(
            f'- {m["id"]}｜{m["name"]}｜{m["shape"]}｜注意：{m["caution"]}'
            for m in selected
        )
        system = self._base_system(
            f"为指定主题生成文章开头（Hook）。生成 {max(1, int(n))} 条，"
            "每条 Hook 由三个组件构成，"
            "三者必须各司其职、不得互相重复：\n"
            "- headline：标题，制造打开动机\n"
            "- opening_line：首句，延续标题并承接到正文\n"
            "- golden_sentence：摘要金句，可作为引用/卡片传播的一句话"
        )
        user = "\n".join(
            [
                f"主题：{topic}",
                f"细分人群：{segment or '（未提供，按主题合理推断）'}",
                f"动机（可优先用其措辞）：{motivation or '（由你从主题推导，不得编造引用）'}",
                f"体裁/平台：{format or '通用文章'}",
                "按矩阵生成，覆盖不同招式；"
                "生成规则第 2 条优先：同一招式下变体必须真实不同。",
                "输出 JSON：{\"items\": [{\"move_id\": \"...\", \"move\": \"...\", "
                "\"headline\": \"...\", \"opening_line\": \"...\", "
                "\"golden_sentence\": \"...\", \"rationale\": \"...\"}]}",
            ]
        )
        result = await self._call(system, user, max_tokens=max_tokens, temperature=temperature, adapter_kwargs=adapter_kwargs)
        content = result.get("content", "") or ""
        parsed = _extract_json(content)
        meta = self._meta(result)

        raw_items = (parsed or {}).get("items", []) if parsed else []
        if isinstance(raw_items, list) and raw_items:
            items = []
            move_map = {m["id"]: m for m in selected}
            for item in raw_items:
                if not isinstance(item, dict):
                    continue
                mid = str(item.get("move_id", ""))
                move = move_map.get(mid, {})
                items.append(
                    {
                        "move_id": mid,
                        "move": move.get("name", item.get("move", "")),
                        "headline": str(item.get("headline", "")),
                        "opening_line": str(item.get("opening_line", "")),
                        "golden_sentence": str(item.get("golden_sentence", "")),
                        "rationale": str(item.get("rationale", "")),
                    }
                )
            if items:
                return {"success": True, "items": items, "fallback": False, **meta}

        fallback_items = []
        for m in selected[: max(1, int(n))]:
            fallback_items.append(
                {
                    "move_id": m["id"],
                    "move": m["name"],
                    "headline": f"{m['name']}：{topic}",
                    "opening_line": m["shape"],
                    "golden_sentence": topic,
                    "rationale": f"回退占位（模型不可用）：{m['caution']}",
                }
            )
        return {"success": True, "items": fallback_items, "fallback": True, **meta}

    # ------------------------------------------------------------------
    # 三拍叙事文章生成
    # ------------------------------------------------------------------

    async def generate_marketing_article(
        self,
        topic: str,
        title_hint: str = "",
        narrative: str = "human-action",
        psychology_tags: Optional[List[str]] = None,
        brand_context: str = "",
        *,
        max_tokens: int = 3000,
        temperature: float = 0.7,
        **adapter_kwargs: Any,
    ) -> Dict[str, Any]:
        """按三拍叙事结构生成营销文章。

        Returns:
            {"success": True, "title", "content", "rationale": [{anchor, why, principle}],
             "model", "provider", "cost", "fallback"}
        """
        narrative_spec = NARRATIVES.get(narrative, NARRATIVES["human-action"])
        tags = [t for t in (psychology_tags or []) if t in PSYCHOLOGY_TAGS]
        tag_block = ""
        if tags:
            tag_lines = "\n".join(
                f'- {tag}｜{PSYCHOLOGY_TAGS[tag]["name"]}｜{PSYCHOLOGY_TAGS[tag]["desc"]}'
                for tag in tags
            )
            tag_block = f"写作策略标签（按标签施加说服力，遵守各自护栏）：\n{tag_lines}\n"

        system = self._base_system(
            "撰写以转化为目标的营销文章。正文必须按三拍叙事结构组织：\n"
            f'{narrative_spec["beat_1"]}\n{narrative_spec["beat_2"]}\n{narrative_spec["beat_3"]}\n'
            "输出 HTML（h2/h3/p/strong/em 标签）。标题需可读性强。"
        )
        user = "\n".join(
            [
                f"主题：{topic}",
                f"标题线索：{title_hint or '（自行拟定）'}",
                f"品牌上下文：\n{brand_context}" if brand_context else "",
                tag_block,
                "输出 JSON：{\"title\": \"...\", \"content\": \"...HTML...\", "
                "\"rationale\": [{\"anchor\": \"标题/第一拍/第二拍/第三拍\", "
                "\"why\": \"为什么这样写\", \"principle\": \"对应原则\"}]}",
            ]
        )
        result = await self._call(system, user, max_tokens=max_tokens, temperature=temperature, adapter_kwargs=adapter_kwargs)
        content = result.get("content", "") or ""
        parsed = _extract_json(content)
        meta = self._meta(result)

        if parsed and parsed.get("content"):
            return {
                "success": True,
                "title": str(parsed.get("title", title_hint or topic)),
                "content": str(parsed["content"]),
                "rationale": parsed.get("rationale", []) or [],
                "fallback": False,
                **meta,
            }

        return {
            "success": True,
            "title": title_hint or topic,
            "content": (
                f"<h2>{topic}</h2>\n<p>【回退占位（模型不可用）】</p>\n"
                f"<p>{narrative_spec['beat_1']}</p>\n"
                f"<p>{narrative_spec['beat_2']}</p>\n"
                f"<p>{narrative_spec['beat_3']}</p>"
            ),
            "rationale": [
                {"anchor": "结构", "why": "回退占位文案", "principle": narrative_spec["name"]}
            ],
            "fallback": True,
            **meta,
        }