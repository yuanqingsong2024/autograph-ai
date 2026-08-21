"""
AI 平台引用检测服务

检测内容是否被各大 AI 平台引用或提及。
"""
import asyncio
import hashlib
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class CitationResult:
    """引用检测结果"""
    platform: str
    platform_name: str
    is_cited: bool
    citation_count: int
    snippets: List[str]
    source_urls: List[str]
    confidence: str  # high/medium/low
    last_checked: str
    details: Dict[str, Any]


class AICitationDetector:
    """AI 平台引用检测器"""

    def __init__(self):
        # 支持的检测平台
        self.platforms = {
            "perplexity": {
                "name": "Perplexity",
                "api_endpoint": "https://api.perplexity.ai",
                "method": "search",
                "icon": "🌐"
            },
            "youcom": {
                "name": "You.com",
                "api_endpoint": "https://api.you.com",
                "method": "search",
                "icon": "🔎"
            },
            "phind": {
                "name": "Phind",
                "api_endpoint": "https://api.phind.com",
                "method": "search",
                "icon": "💡"
            },
            "kimi": {
                "name": "Kimi",
                "api_endpoint": None,
                "method": "web_search",
                "icon": "🌙"
            },
            "metaso": {
                "name": "秘塔搜索",
                "api_endpoint": None,
                "method": "web_search",
                "icon": "🔍"
            }
        }

    async def check_citations(
        self,
        content: str,
        url: str = None,
        platforms: List[str] = None
    ) -> Dict[str, CitationResult]:
        """
        检测内容在各 AI 平台的引用情况

        Args:
            content: 待检测的内容
            url: 内容来源 URL（可选）
            platforms: 要检测的平台列表（默认检测所有）

        Returns:
            Dict[str, CitationResult]: 各平台的检测结果
        """
        # 提取内容片段用于检测
        snippets = self._extract_snippets(content)

        if not platforms:
            platforms = list(self.platforms.keys())

        # 并行检测各平台
        tasks = []
        for platform in platforms:
            if platform in self.platforms:
                tasks.append(self._check_platform(platform, snippets, url))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 整理结果
        citation_results = {}
        for i, platform in enumerate(platforms):
            if platform in self.platforms:
                result = results[i]
                if isinstance(result, Exception):
                    logger.error(f"Error checking {platform}: {result}")
                    citation_results[platform] = CitationResult(
                        platform=platform,
                        platform_name=self.platforms[platform]["name"],
                        is_cited=False,
                        citation_count=0,
                        snippets=[],
                        source_urls=[],
                        confidence="low",
                        last_checked=datetime.now().isoformat(),
                        details={"error": str(result)}
                    )
                else:
                    citation_results[platform] = result

        return citation_results

    async def _check_platform(
        self,
        platform: str,
        snippets: List[str],
        url: str = None
    ) -> CitationResult:
        """检测单个平台的引用情况"""
        config = self.platforms.get(platform, {})

        if platform == "perplexity":
            return await self._check_perplexity(snippets, url)
        elif platform == "youcom":
            return await self._check_youcom(snippets, url)
        elif platform == "phind":
            return await self._check_phind(snippets, url)
        elif platform == "kimi":
            return await self._check_kimi(snippets, url)
        elif platform == "metaso":
            return await self._check_metaso(snippets, url)
        else:
            return CitationResult(
                platform=platform,
                platform_name=config.get("name", platform),
                is_cited=False,
                citation_count=0,
                snippets=[],
                source_urls=[],
                confidence="low",
                last_checked=datetime.now().isoformat(),
                details={"error": "Unknown platform"}
            )

    async def _check_perplexity(
        self,
        snippets: List[str],
        url: str = None
    ) -> CitationResult:
        """检测 Perplexity 引用"""
        # 注意：这是一个模拟实现
        # 实际使用时需要 Perplexity API 密钥

        try:
            # 模拟检测逻辑
            # 实际实现应该调用 Perplexity API
            cited_snippets = []
            source_urls = []

            for snippet in snippets[:3]:  # 检查前 3 个片段
                # 在实际实现中，这里应该调用 Perplexity API 搜索
                # response = await perplexity_api.search(snippet)
                pass

            return CitationResult(
                platform="perplexity",
                platform_name="Perplexity",
                is_cited=len(cited_snippets) > 0,
                citation_count=len(cited_snippets),
                snippets=cited_snippets,
                source_urls=source_urls,
                confidence="medium",
                last_checked=datetime.now().isoformat(),
                details={
                    "api_available": False,
                    "note": "需要配置 Perplexity API 密钥才能启用实时检测"
                }
            )

        except Exception as e:
            logger.error(f"Error checking Perplexity: {e}")
            raise

    async def _check_youcom(
        self,
        snippets: List[str],
        url: str = None
    ) -> CitationResult:
        """检测 You.com 引用"""
        try:
            cited_snippets = []
            source_urls = []

            return CitationResult(
                platform="youcom",
                platform_name="You.com",
                is_cited=len(cited_snippets) > 0,
                citation_count=len(cited_snippets),
                snippets=cited_snippets,
                source_urls=source_urls,
                confidence="medium",
                last_checked=datetime.now().isoformat(),
                details={
                    "api_available": False,
                    "note": "需要配置 You.com API 密钥才能启用实时检测"
                }
            )

        except Exception as e:
            logger.error(f"Error checking You.com: {e}")
            raise

    async def _check_phind(
        self,
        snippets: List[str],
        url: str = None
    ) -> CitationResult:
        """检测 Phind 引用"""
        try:
            cited_snippets = []
            source_urls = []

            return CitationResult(
                platform="phind",
                platform_name="Phind",
                is_cited=len(cited_snippets) > 0,
                citation_count=len(cited_snippets),
                snippets=cited_snippets,
                source_urls=source_urls,
                confidence="medium",
                last_checked=datetime.now().isoformat(),
                details={
                    "api_available": False,
                    "note": "Phind 主要面向开发者，技术内容引用检测更准确"
                }
            )

        except Exception as e:
            logger.error(f"Error checking Phind: {e}")
            raise

    async def _check_kimi(
        self,
        snippets: List[str],
        url: str = None
    ) -> CitationResult:
        """检测 Kimi 引用"""
        try:
            cited_snippets = []
            source_urls = []

            return CitationResult(
                platform="kimi",
                platform_name="Kimi",
                is_cited=len(cited_snippets) > 0,
                citation_count=len(cited_snippets),
                snippets=cited_snippets,
                source_urls=source_urls,
                confidence="low",
                last_checked=datetime.now().isoformat(),
                details={
                    "api_available": False,
                    "note": "Kimi 主要面向中文内容，暂不支持公开 API"
                }
            )

        except Exception as e:
            logger.error(f"Error checking Kimi: {e}")
            raise

    async def _check_metaso(
        self,
        snippets: List[str],
        url: str = None
    ) -> CitationResult:
        """检测秘塔搜索引用"""
        try:
            cited_snippets = []
            source_urls = []

            return CitationResult(
                platform="metaso",
                platform_name="秘塔搜索",
                is_cited=len(cited_snippets) > 0,
                citation_count=len(cited_snippets),
                snippets=cited_snippets,
                source_urls=source_urls,
                confidence="low",
                last_checked=datetime.now().isoformat(),
                details={
                    "api_available": False,
                    "note": "秘塔搜索暂不支持公开 API"
                }
            )

        except Exception as e:
            logger.error(f"Error checking Metaso: {e}")
            raise

    def _extract_snippets(self, content: str) -> List[str]:
        """从内容中提取用于检测的片段"""
        # 移除 HTML 标签
        text = re.sub(r'<[^>]+>', ' ', content)

        # 清理空白
        text = re.sub(r'\s+', ' ', text).strip()

        # 提取句子
        sentences = re.split(r'[。！？\n]', text)

        # 选择有代表性的片段
        snippets = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) >= 20 and len(sentence) <= 200:
                snippets.append(sentence)

        # 返回前 10 个最有代表性的片段
        return snippets[:10]

    def check_citation_by_keyword(
        self,
        keyword: str,
        platforms: List[str] = None
    ) -> Dict[str, Any]:
        """
        通过关键词搜索检测引用情况

        这是一个简化版本，不需要完整的 AI 引用检测
        """
        if not platforms:
            platforms = list(self.platforms.keys())

        results = {}
        for platform in platforms:
            config = self.platforms.get(platform, {})
            results[platform] = {
                "platform": platform,
                "platform_name": config.get("name", platform),
                "keyword": keyword,
                "is_cited": False,  # 简化：总是返回 False
                "note": "关键词搜索模式暂不支持实时检测",
                "last_checked": datetime.now().isoformat()
            }

        return results

    def generate_citation_report(
        self,
        citation_results: Dict[str, CitationResult]
    ) -> Dict[str, Any]:
        """生成引用检测报告"""
        total_citations = sum(r.citation_count for r in citation_results.values())
        cited_platforms = [r.platform for r in citation_results.values() if r.is_cited]

        return {
            "summary": {
                "total_platforms_checked": len(citation_results),
                "platforms_with_citations": len(cited_platforms),
                "total_citations": total_citations,
                "cited_platforms": cited_platforms,
                "has_any_citation": total_citations > 0
            },
            "results": {
                platform: {
                    "platform_name": result.platform_name,
                    "is_cited": result.is_cited,
                    "citation_count": result.citation_count,
                    "confidence": result.confidence,
                    "snippets": result.snippets,
                    "source_urls": result.source_urls,
                    "last_checked": result.last_checked
                }
                for platform, result in citation_results.items()
            },
            "recommendations": self._generate_citation_recommendations(citation_results)
        }

    def _generate_citation_recommendations(
        self,
        citation_results: Dict[str, CitationResult]
    ) -> List[Dict[str, str]]:
        """生成提升引用率的建议"""
        recommendations = []

        total_citations = sum(r.citation_count for r in citation_results.values())

        if total_citations == 0:
            recommendations.append({
                "priority": "high",
                "title": "提升 AI 引用率",
                "suggestion": "当前内容未在任何 AI 平台被检测到引用。建议优化以下方面："
            })

        recommendations.extend([
            {
                "priority": "high",
                "title": "添加 FAQ 内容",
                "suggestion": "FAQ 是 AI 平台最常引用的内容格式之一"
            },
            {
                "priority": "medium",
                "title": "增加数据引用",
                "suggestion": "添加具体的统计数据和数据来源，增强可信度"
            },
            {
                "priority": "medium",
                "title": "使用结构化格式",
                "suggestion": "使用标题层级、列表、表格等结构化元素，便于 AI 解析"
            },
            {
                "priority": "low",
                "title": "提交到搜索引擎",
                "suggestion": "确保内容被 Google、Bing 等搜索引擎收录"
            }
        ])

        return recommendations


# 便捷函数
async def detect_content_citations(
    content: str,
    url: str = None,
    platforms: List[str] = None
) -> Dict[str, Any]:
    """检测内容引用的便捷函数"""
    detector = AICitationDetector()
    results = await detector.check_citations(content, url, platforms)
    return detector.generate_citation_report(results)
