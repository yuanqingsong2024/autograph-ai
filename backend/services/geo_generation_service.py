"""可信 GEO 四类内容生成服务。"""

from __future__ import annotations

from typing import Any, Protocol, TypedDict, Optional
import logging

from backend.models.geo_trusted_models import GEOKnowledgeSnapshot

logger = logging.getLogger(__name__)


class GeneratedContent(TypedDict, total=False):
    """结构化生成结果。"""

    title: str
    content: str
    structured_fields: dict[str, Any]
    metadata: dict[str, Any]
    knowledge_snapshot_hash: str
    question_ids: list[int]


class ModelAdapter(Protocol):
    """模型适配器接口。"""

    def generate(
        self,
        generation_type: str,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any],
    ) -> GeneratedContent:
        """根据快照和问题返回结构化内容。"""


class MockModelAdapter:
    """不调用外部模型的确定性适配器桩（仅用于测试）。"""

    model_version = "mock-geo-model-v1"
    rule_version = "geo-generation-rules-v1"

    def generate(
        self,
        generation_type: str,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any],
    ) -> GeneratedContent:
        facts = snapshot.member_manifest.get("members", [])
        fact_text = " ".join(
            str(item.get("content", "")) 
            for item in facts 
            if item.get("entry_type") != "prohibited_claim"
        )
        entity = str(input_params.get("entity", "品牌"))
        base = {
            "title": f"{entity} GEO 内容",
            "content": fact_text or f"{entity} 内容基于知识快照生成。",
            "knowledge_snapshot_hash": snapshot.snapshot_hash,
            "question_ids": question_ids,
            "structured_fields": {
                "entities": [entity],
                "facts": [
                    {
                        "paragraph": i + 1,
                        "text": str(item.get("content", "")),
                        "revision_id": item.get("revision_id"),
                        "source_ids": item.get("source_ids", []),
                    }
                    for i, item in enumerate(facts)
                    if item.get("entry_type") != "prohibited_claim"
                ],
                "question_ids": question_ids,
            },
        }
        match generation_type:
            case "article":
                return self._with_metadata(base)
            case "faq":
                base["structured_fields"]["faq"] = [
                    {"question": f"关于 {entity} 的常见问题", "answer": base["content"]}
                ]
                return self._with_metadata(base)
            case "product_comparison":
                base["structured_fields"]["comparison_dimensions"] = ["服务范围", "交付方式"]
                return self._with_metadata(base)
            case "video_script":
                base["structured_fields"].update(
                    {
                        "script": base["content"],
                        "storyboard": [
                            {"scene": 1, "visual": f"{entity} 品牌场景", "voiceover": base["content"]}
                        ],
                        "material_suggestions": [f"{entity} 品牌标识素材"],
                    },
                )
                return self._with_metadata(base)
            case _:
                raise ValueError(f"不支持的生成类型: {generation_type}")

    def _with_metadata(self, result: GeneratedContent) -> GeneratedContent:
        result["metadata"] = {
            "model_version": self.model_version,
            "rule_version": self.rule_version,
            "cost_summary": {
                "input_tokens": 0,
                "output_tokens": 0,
                "currency": "USD",
                "amount": 0,
            },
        }
        return result


class GEOGenerationService:
    """
    调用适配器并提供四种 GEO 生成入口。
    
    默认使用真实 AI 适配器，如需使用 Mock 适配器：
        service = GEOGenerationService(adapter=MockModelAdapter())
    """

    def __init__(self, adapter: Optional[ModelAdapter] = None) -> None:
        if adapter is not None:
            self.adapter = adapter
        else:
            # 默认使用真实 AI 适配器
            try:
                from backend.services.geo_ai_adapter import GEOAIAdapter
                self.adapter = GEOAIAdapter()
                logger.info("✅ GEOGenerationService 使用真实 AI 适配器")
            except ImportError:
                logger.warning("⚠️ 无法导入 GEOAIAdapter，回退到 Mock 适配器")
                self.adapter = MockModelAdapter()

    def generate_article(self, snapshot: GEOKnowledgeSnapshot, question_ids: list[int], input_params: dict[str, Any]) -> GeneratedContent:
        """生成文章。"""
        return self.adapter.generate("article", snapshot, question_ids, input_params)

    def generate_faq(self, snapshot: GEOKnowledgeSnapshot, question_ids: list[int], input_params: dict[str, Any]) -> GeneratedContent:
        """生成 FAQ。"""
        return self.adapter.generate("faq", snapshot, question_ids, input_params)

    def generate_product_comparison(self, snapshot: GEOKnowledgeSnapshot, question_ids: list[int], input_params: dict[str, Any]) -> GeneratedContent:
        """生成产品比较内容。"""
        return self.adapter.generate("product_comparison", snapshot, question_ids, input_params)

    def generate_video_script(self, snapshot: GEOKnowledgeSnapshot, question_ids: list[int], input_params: dict[str, Any]) -> GeneratedContent:
        """生成脚本、分镜和素材建议，不创建视频文件或渲染任务。"""
        return self.adapter.generate("video_script", snapshot, question_ids, input_params)

    def generate(
        self,
        generation_type: str,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any],
    ) -> GeneratedContent:
        """按生成类型分派到对应入口。"""
        match generation_type:
            case "article":
                return self.generate_article(snapshot, question_ids, input_params)
            case "faq":
                return self.generate_faq(snapshot, question_ids, input_params)
            case "product_comparison":
                return self.generate_product_comparison(snapshot, question_ids, input_params)
            case "video_script":
                return self.generate_video_script(snapshot, question_ids, input_params)
            case _:
                raise ValueError("不支持的生成类型")
