"""
GEO AI 搜索引擎采样适配器

使用 AI 模型模拟搜索查询，检测品牌在 AI 搜索引擎中的提及情况。
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Optional

from backend.services.geo_model_errors import MODEL_TIMEOUT_SECONDS, model_error
from backend.services.geo_mentions import find_mention_spans

logger = logging.getLogger(__name__)


@dataclass
class AISearchResult:
    """AI 搜索结果"""
    query: str
    answer: str
    brand_mentioned: bool
    brand_rank: Optional[int]
    has_citation: bool
    sources: list[str | dict[str, Any]]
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
        # 品牌与竞品只用于本地分析；即使原题含品牌也不二次提示。
        
        try:
            result = await asyncio.wait_for(self.ai_adapter.chat(
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": query}
                ],
                max_tokens=2000,
                temperature=self._temperature,
                model=self._model_name
            ), timeout=MODEL_TIMEOUT_SECONDS)
            
            content = result.get("content", "")
            model_used = result.get("model", self._model_name or "unknown")
            
            # 解析响应
            parsed = self._parse_response(content, brand_name, (context or {}).get("aliases"))
            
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
            code, message = model_error(e)
            logger.error("AI 搜索失败: %s", code)
            # 降级处理
            return AISearchResult(
                query=query,
                answer="",
                brand_mentioned=False,
                brand_rank=None,
                has_citation=False,
                sources=[],
                model=self._model_name or "error",
                raw_response={"error": message, "error_code": code}
            )
    
    def _get_system_prompt(self) -> str:
        return """请客观回答原问题。只返回 JSON，answer 为回答正文，sources 为实际参考的来源 URL 数组。
没有可核实的来源时返回空数组，不编造网址。"""

    def _parse_response(self, content: str, brand_name: str, aliases: list | None = None) -> dict:
        text = content.strip()
        if text.startswith("```"):
            text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict):
            answer = data.get("answer")
            answer = answer.strip() if isinstance(answer, str) else ""
            sources = data.get("sources")
            sources = [s for s in sources if isinstance(s, (str, dict))] if isinstance(sources, list) else []
        else:
            answer = text
            sources = []
        if not sources:
            sources = re.findall(r"https?://[^\s)\x22'<>]+", answer)[:5]
        return {
            "answer": answer,
            "brand_mentioned": bool(find_mention_spans(answer, brand_name, aliases)),
            # 是否出现不等于推荐顺序，未独立核实不可推定排名。
            "brand_rank": None,
            "has_citation": bool(sources),
            "sources": sources,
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
