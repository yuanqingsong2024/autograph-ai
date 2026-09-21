"""
GEO AI 搜索引擎采样适配器

使用 AI 模型模拟搜索查询，检测品牌在 AI 搜索引擎中的提及情况。
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class AISearchResult:
    """AI 搜索结果"""
    query: str
    answer: str
    brand_mentioned: bool
    brand_rank: Optional[int]
    has_citation: bool
    sources: list[str]
    model: str
    raw_response: dict


class GEOAISearchAdapter:
    """
    AI 搜索引擎适配器
    
    使用 AI 模型执行搜索查询，检测品牌在 AI 回答中的提及情况。
    支持的源类型：model_api
    """
    
    def __init__(
        self,
        model_name: str | None = None,
        temperature: float = 0.3
    ) -> None:
        self._model_name = model_name
        self._temperature = temperature
        self._ai_adapter = None
    
    @property
    def ai_adapter(self):
        if self._ai_adapter is None:
            from backend.services.sdk_bridge import ModelManagerAIAdapter
            self._ai_adapter = ModelManagerAIAdapter()
        return self._ai_adapter
    
    async def search(
        self,
        query: str,
        brand_name: str,
        context: dict[str, Any] | None = None
    ) -> AISearchResult:
        """
        执行 AI 搜索查询
        
        Args:
            query: 搜索查询
            brand_name: 品牌名称
            context: 额外上下文信息
            
        Returns:
            搜索结果
        """
        # 构建提示词
        prompt = self._build_search_prompt(query, brand_name, context)
        
        try:
            result = await self.ai_adapter.chat(
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=self._temperature,
                model=self._model_name
            )
            
            content = result.get("content", "")
            model_used = result.get("model", self._model_name or "unknown")
            
            # 解析响应
            parsed = self._parse_response(content, brand_name)
            
            return AISearchResult(
                query=query,
                answer=parsed.get("answer", content),
                brand_mentioned=parsed.get("brand_mentioned", False),
                brand_rank=parsed.get("brand_rank"),
                has_citation=parsed.get("has_citation", False),
                sources=parsed.get("sources", []),
                model=model_used,
                raw_response=result
            )
            
        except Exception as e:
            logger.error(f"AI 搜索失败: {e}")
            # 降级处理
            return AISearchResult(
                query=query,
                answer=f"搜索失败: {str(e)}",
                brand_mentioned=False,
                brand_rank=None,
                has_citation=False,
                sources=[],
                model=self._model_name or "error",
                raw_response={"error": str(e)}
            )
    
    def _get_system_prompt(self) -> str:
        return """你是一个专业的 AI 搜索引擎。
用户会询问关于某个主题的问题，你需要：
1. 提供准确、全面的回答
2. 如果提到特定品牌，明确说明是否提及
3. 列出你参考的信息来源（URL 或来源名称）
4. 回答要客观中立

请以 JSON 格式返回结果，包含以下字段：
- answer: 你的完整回答
- brand_mentioned: 是否提到了指定品牌（true/false）
- brand_rank: 品牌在回答中的位置（1=第一个提到的品牌，2=第二个，以此类推），如果不涉及品牌则 null
- has_citation: 回答中是否有具体的来源引用（true/false）
- sources: 你参考的信息来源列表（URL 或来源名称）

请直接返回 JSON，不要有其他内容。"""
    
    def _build_search_prompt(
        self,
        query: str,
        brand_name: str,
        context: dict[str, Any] | None
    ) -> str:
        prompt = f"""请搜索并回答以下问题：

问题：{query}

品牌名称：{brand_name}"""
        
        if context:
            if context.get("competitors"):
                competitors = ", ".join(context.get("competitors", []))
                prompt += f"\n\n相关竞争品牌：{competitors}"
            
            if context.get("products"):
                products = ", ".join(context.get("products", []))
                prompt += f"\n\n品牌产品：{products}"
            
            if context.get("industry"):
                prompt += f"\n\n行业：{context.get('industry')}"
        
        return prompt
    
    def _parse_response(self, content: str, brand_name: str) -> dict:
        """解析 AI 响应"""
        # 尝试提取 JSON
        text = content.strip()
        
        # 去除可能的 markdown 代码块
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
        # 尝试解析 JSON
        try:
            data = json.loads(text)
            return {
                "answer": data.get("answer", content),
                "brand_mentioned": data.get("brand_mentioned", False),
                "brand_rank": data.get("brand_rank"),
                "has_citation": data.get("has_citation", False),
                "sources": data.get("sources", [])
            }
        except json.JSONDecodeError:
            pass
        
        # 降级：简单文本解析
        brand_mentioned = brand_name.lower() in content.lower()
        has_citation = any(
            marker in content.lower()
            for marker in ["source:", "来源：", "参考：", "according to", "via"]
        )
        
        # 尝试提取来源
        sources = []
        import re
        url_pattern = r'https?://[^\s\)"\']+'
        urls = re.findall(url_pattern, content)
        sources.extend(urls[:5])  # 最多5个
        
        return {
            "answer": content[:2000],  # 截断
            "brand_mentioned": brand_mentioned,
            "brand_rank": None,
            "has_citation": has_citation,
            "sources": sources
        }
    
    async def batch_search(
        self,
        queries: list[str],
        brand_name: str,
        context: dict[str, Any] | None = None
    ) -> list[AISearchResult]:
        """批量搜索"""
        results = []
        for query in queries:
            result = await self.search(query, brand_name, context)
            results.append(result)
        return results


def get_geo_search_adapter(
    model_name: str | None = None
) -> GEOAISearchAdapter:
    """获取 GEO 搜索适配器"""
    return GEOAISearchAdapter(model_name=model_name)
