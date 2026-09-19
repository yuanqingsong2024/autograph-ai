"""
可信 GEO AI 适配器

将 AIModelManager 包装为 geo_generation_service 所需的 ModelAdapter 协议，
实现真实的 AI 生成功能。
"""

from __future__ import annotations

import json
import logging
from typing import Any

from backend.models.geo_trusted_models import GEOKnowledgeSnapshot
from backend.services.geo_generation_service import ModelAdapter, GeneratedContent

logger = logging.getLogger(__name__)


class GEOAIAdapter:
    """
    真实 AI 模型适配器
    
    实现 ModelAdapter 协议，使用 AIModelManager 生成 GEO 内容。
    支持四种生成类型：article, faq, product_comparison, video_script
    """
    
    model_version = "geo-ai-adapter-v1"
    
    def __init__(self, model_name: str | None = None, temperature: float = 0.7) -> None:
        """
        初始化 GEO AI 适配器
        
        Args:
            model_name: 使用的模型名称，默认使用 AIModelManager 的默认模型
            temperature: 生成温度参数
        """
        self._model_name = model_name
        self._temperature = temperature
        self._ai_adapter = None  # 惰性加载
    
    @property
    def ai_adapter(self):
        """惰性获取 AI 适配器"""
        if self._ai_adapter is None:
            from backend.services.sdk_bridge import ModelManagerAIAdapter
            self._ai_adapter = ModelManagerAIAdapter()
        return self._ai_adapter
    
    def _build_system_prompt(self, generation_type: str) -> str:
        """构建系统提示词"""
        base_prompt = """你是一个专业的 GEO（生成式引擎优化）内容创作助手。
你的任务是根据提供的知识库信息，生成高质量、符合 AI 搜索引擎偏好的内容。

GEO 内容的关键原则：
1. Answer Block 友好：每个观点要有明确的定义和独立答案
2. 自包含性：段落要能独立理解，避免过多代词依赖
3. 结构化：使用清晰的标题层级和 Schema 标记
4. 数据支撑：包含具体的统计数据和来源引用
5. 权威性：使用专业术语，体现专业性

请严格遵循用户要求的格式生成内容。"""
        
        type_specific = {
            "article": """
文章类型要求：
- 标题要包含核心关键词
- 每个 H2 下要有独立答案段落（前 40-60 词可独立理解）
- 使用定义模式开头（如"XXX 是指..."）
- 包含相关数据和统计
- 结尾要有总结性陈述""",
            
            "faq": """
FAQ 类型要求：
- 每个问题要简短明确（15词以内）
- 每个答案要完整、可独立理解
- 优先使用定义模式开头
- 答案长度控制在 40-80 词
- 涵盖用户最关心的核心问题""",
            
            "product_comparison": """
产品比较类型要求：
- 维度清晰，逐维度分析
- 使用具体数据支撑观点
- 对比要客观、全面
- 包含优缺点分析
- 建议要具体可操作""",
            
            "video_script": """
视频脚本类型要求：
- 开场白要吸引眼球
- 中间内容要简洁有力
- 每个场景要有明确的视觉描述
- 旁白语言要口语化、易理解
- 结尾要有明确的 CTA"""
        }
        
        return base_prompt + type_specific.get(generation_type, "")
    
    def _build_user_prompt(
        self,
        generation_type: str,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any]
    ) -> str:
        """构建用户提示词"""
        # 提取知识库信息
        members = snapshot.member_manifest.get("members", [])
        facts = []
        for item in members:
            if item.get("entry_type") != "prohibited_claim":
                facts.append({
                    "type": item.get("entry_type", "fact"),
                    "content": item.get("content", ""),
                    "source_ids": item.get("source_ids", [])
                })
        
        entity = input_params.get("entity", "品牌")
        locale = input_params.get("locale", "zh-CN")
        
        # 根据生成类型构建不同的提示词
        prompts = {
            "article": f"""请为「{entity}」撰写一篇 GEO 优化友好的专业文章。

## 背景信息
{json.dumps(facts, ensure_ascii=False, indent=2)}

## 要求
- 语言：{locale}
- 目标读者：对该领域感兴趣的专业人士
- 文章长度：800-1500 词
- 必须使用中文标点符号
- 输出格式：JSON，包含 title, content, structured_fields

## structured_fields 要求
- entities: 文中提到的实体列表
- facts: 关键事实点，每个包含 paragraph(段落序号), text(事实文本), source_ids

请直接输出 JSON，不要有其他内容。""",
            
            "faq": f"""请为「{entity}」生成常见问题解答（FAQ）。

## 背景信息
{json.dumps(facts, ensure_ascii=False, indent=2)}

## 要求
- 语言：{locale}
- 生成 5-10 个常见问题
- 每个问题 15 词以内
- 每个答案 40-80 词，可独立理解
- 优先使用定义模式开头
- 必须使用中文标点符号
- 输出格式：JSON，包含 title, content, structured_fields

## structured_fields 要求
- faq: 数组，每个元素包含 question 和 answer

请直接输出 JSON，不要有其他内容。""",
            
            "product_comparison": f"""请为「{entity}」生成产品比较内容。

## 背景信息
{json.dumps(facts, ensure_ascii=False, indent=2)}

## 要求
- 语言：{locale}
- 分析维度：服务范围、交付方式、价格、优势、劣势
- 每个维度要有具体数据支撑
- 必须使用中文标点符号
- 输出格式：JSON，包含 title, content, structured_fields

## structured_fields 要求
- comparison_dimensions: 比较维度列表
- each_dimension: 包含 name, score, analysis

请直接输出 JSON，不要有其他内容。""",
            
            "video_script": f"""请为「{entity}」生成视频脚本。

## 背景信息
{json.dumps(facts, ensure_ascii=False, indent=2)}

## 要求
- 语言：{locale}
- 时长：2-5 分钟
- 结构：开场 -> 核心内容 -> 结尾 CTA
- 每个场景要有视觉描述
- 必须使用中文标点符号
- 输出格式：JSON，包含 title, content, structured_fields

## structured_fields 要求
- script: 完整旁白文本
- storyboard: 场景列表，每个包含 scene(序号), visual(视觉描述), voiceover(旁白)
- material_suggestions: 素材建议列表

请直接输出 JSON，不要有其他内容。"""
        }
        
        return prompts.get(generation_type, prompts["article"])
    
    def _parse_json_response(self, text: str) -> dict:
        """解析 JSON 响应，处理可能的 markdown 格式"""
        # 去除可能的 markdown 代码块标记
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # 尝试提取 JSON 部分
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(text[start:end])
            raise ValueError(f"无法解析响应为 JSON: {text[:200]}...")
    
    def generate(
        self,
        generation_type: str,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any],
    ) -> GeneratedContent:
        """根据快照和问题返回结构化内容"""
        import asyncio
        
        # 构建提示词
        system_prompt = self._build_system_prompt(generation_type)
        user_prompt = self._build_user_prompt(generation_type, snapshot, question_ids, input_params)
        
        # 调用 AI 模型
        try:
            # 同步调用异步函数
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(
                self.ai_adapter.chat(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=4000,
                    temperature=self._temperature,
                    model=self._model_name,
                )
            )
            
            content = result.get("content", "")
            
            # 解析 JSON 响应
            parsed = self._parse_json_response(content)
            
            # 构建返回结果
            entity = input_params.get("entity", "品牌")
            return GeneratedContent(
                title=parsed.get("title", f"{entity} GEO 内容"),
                content=parsed.get("content", content),
                structured_fields=parsed.get("structured_fields", {}),
                metadata={
                    "model_version": self.model_version,
                    "model_used": result.get("model", self._model_name or "unknown"),
                    "cost_summary": {
                        "input_tokens": result.get("input_tokens", 0),
                        "output_tokens": result.get("output_tokens", 0),
                        "currency": "USD",
                        "amount": result.get("cost", 0.0)
                    },
                    "generation_type": generation_type,
                },
                knowledge_snapshot_hash=snapshot.snapshot_hash,
                question_ids=question_ids,
            )
            
        except Exception as e:
            logger.error(f"GEO AI 生成失败: {e}")
            # 降级到简单响应
            facts = snapshot.member_manifest.get("members", [])
            fact_text = " ".join(
                str(item.get("content", "")) 
                for item in facts 
                if item.get("entry_type") != "prohibited_claim"
            )
            return GeneratedContent(
                title=f"{entity} GEO 内容",
                content=fact_text or f"{entity} 内容基于知识快照生成。",
                structured_fields={
                    "entities": [entity],
                    "facts": [
                        {
                            "paragraph": i + 1,
                            "text": str(item.get("content", "")),
                            "source_ids": item.get("source_ids", [])
                        }
                        for i, item in enumerate(facts)
                        if item.get("entry_type") != "prohibited_claim"
                    ],
                    "question_ids": question_ids,
                },
                metadata={
                    "model_version": self.model_version,
                    "error": str(e),
                    "fallback": True,
                },
                knowledge_snapshot_hash=snapshot.snapshot_hash,
                question_ids=question_ids,
            )


def get_geo_ai_adapter(model_name: str | None = None) -> GEOAIAdapter:
    """获取 GEO AI 适配器单例"""
    return GEOAIAdapter(model_name=model_name)
