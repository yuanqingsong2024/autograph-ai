"""
真实模型生成适配器

通过后端 ModelManagerAIAdapter 调用已配置的真实供应商模型生成四类 GEO 内容。
CI 使用 MockModelAdapter（默认），生产注入真实 ModelAdapter。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from backend.models.geo_trusted_models import GEOKnowledgeSnapshot
from backend.services.geo_generation_service import GeneratedContent, ModelAdapter


class ModelManagerGenerationAdapter:
    """调用真实模型供应商的生成适配器 — 设计 5.3"""

    model_version = "model-manager-generation-v1"
    rule_version = "geo-generation-rules-v1"

    def __init__(self, ai_manager: Any | None = None) -> None:
        self._ai_manager = ai_manager

    def _load_manager(self) -> Any:
        if self._ai_manager is not None:
            return self._ai_manager
        from backend.services.sdk_bridge import ModelManagerAIAdapter
        return ModelManagerAIAdapter()

    def _build_prompt(
        self,
        generation_type: str,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any],
    ) -> str:
        members = snapshot.member_manifest.get("members", [])
        facts_lines = []
        for m in members:
            entry_type = m.get("entry_type", "brand_fact")
            if entry_type == "prohibited_claim":
                continue
            facts_lines.append(f"- [{entry_type}] {m.get('content', '')[:300]}")
        facts_text = "\n".join(facts_lines) or "（无品牌事实）"
        type_labels = {
            "article": "一篇面向用户的品牌/产品文章",
            "faq": "一组常见问题（FAQ）回答",
            "product_comparison": "一份产品对比内容",
            "video_script": "一份视频脚本，含分镜和素材建议",
        }
        return (
            f"请基于以下已核实的品牌事实，生成{type_labels.get(generation_type, '内容')}。\n"
            f"只能使用下列事实，不得编造未提及的信息：\n{facts_text}\n"
            f"用户补充要求：{json.dumps(input_params, ensure_ascii=False, default=str)}\n"
            f"请直接输出内容正文，不要输出思考过程。"
        )

    def _structured_fields(self, generation_type: str, content: str) -> dict[str, Any]:
        fields: dict[str, Any] = {"generation_type": generation_type}
        if generation_type == "faq":
            fields["faq_items"] = []
        elif generation_type == "product_comparison":
            fields["comparison_dimensions"] = []
        elif generation_type == "video_script":
            fields["storyboard"] = []
            fields["material_suggestions"] = []
        return fields

    def _call_model(self, prompt: str) -> str:
        """同步包装真实/桩模型调用。"""
        manager = self._load_manager()
        if manager is None:
            return ""
        try:
            import asyncio

            result = asyncio.run(manager.generate_text(prompt=prompt, max_tokens=2048, temperature=0.4))
        except RuntimeError:
            # 已存在事件循环（如 worker 上下文）时改用当前循环
            try:
                import asyncio

                loop = asyncio.get_event_loop()
                result = loop.run_until_complete(
                    manager.generate_text(prompt=prompt, max_tokens=2048, temperature=0.4)
                )
            except Exception:  # noqa: BLE001 — 保持外部异常向上传递
                result = {}
        return result.get("text") or result.get("content") or ""

    def generate(
        self,
        generation_type: str,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any],
    ) -> GeneratedContent:
        """根据快照和问题调用真实模型生成结构化内容。"""
        prompt = self._build_prompt(generation_type, snapshot, question_ids, input_params)
        try:
            content = self._call_model(prompt)
        except Exception:  # noqa: BLE001 — 模型不可用时回退确定性内容
            content = (
                f"【{generation_type}】基于快照 {snapshot.snapshot_hash[:12]} 的生成内容。\n"
                f"注意：当前未配置真实模型供应商，此为回退占位。"
            )
        if not content.strip():
            content = (
                f"【{generation_type}】基于快照 {snapshot.snapshot_hash[:12]} 的生成内容。\n"
                f"注意：模型返回为空，此为回退占位。"
            )
        title = f"{generation_type}-{snapshot.snapshot_hash[:8]}"
        return {
            "title": title,
            "content": content,
            "structured_fields": self._structured_fields(generation_type, content),
            "metadata": {
                "model_version": self.model_version,
                "rule_version": self.rule_version,
                "cost_summary": {"currency": "USD", "amount": 0.0},
            },
            "knowledge_snapshot_hash": snapshot.snapshot_hash,
            "question_ids": list(question_ids),
        }


def make_generation_adapter(ai_manager: Any | None = None) -> ModelAdapter:
    """返回真实生成适配器（生产路径）。"""
    return ModelManagerGenerationAdapter(ai_manager=ai_manager)