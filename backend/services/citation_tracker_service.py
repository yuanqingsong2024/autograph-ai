"""
AI 引用追踪服务（启发式：Jina 网页检索代理；非官方 AI 引用 API）

追踪内容在各大 AI 平台（豆包、ChatGPT、Claude、Gemini、Perplexity等）中的引用情况。
"""
import asyncio
import hashlib
import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import logging
import httpx

try:
    from backend.services.citation_matching import match_content
except ImportError:
    from citation_matching import match_content

logger = logging.getLogger(__name__)


# AI 平台配置
AI_PLATFORMS = {
    "doubao": {
        "name": "豆包",
        "search_url": "https://www.doubao.com/search/",
        "api_endpoint": None,  # 暂无公开 API
        "supports_citation_check": False,
    },
    "wenxin": {
        "name": "文心一言",
        "search_url": "https://yiyan.baidu.com/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "kimi": {
        "name": "Kimi",
        "search_url": "https://kimi.moonshot.cn/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "qwen": {
        "name": "通义千问",
        "search_url": "https://tongyi.aliyun.com/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "spark": {
        "name": "讯飞星火",
        "search_url": "https://xinghuo.xfyun.cn/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "tiangong": {
        "name": "天工 AI",
        "search_url": "https://www.tiangong.cn/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "chatgpt": {
        "name": "ChatGPT",
        "search_url": "https://chat.openai.com/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "claude": {
        "name": "Claude",
        "search_url": "https://claude.ai/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "gemini": {
        "name": "Gemini",
        "search_url": "https://gemini.google.com/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "perplexity": {
        "name": "Perplexity",
        "search_url": "https://www.perplexity.ai/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "deepseek": {
        "name": "DeepSeek",
        "search_url": "https://chat.anthropic.com/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "metaso": {
        "name": "秘塔搜索",
        "search_url": "https://metaso.cn/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "hailuoai": {
        "name": "海螺 AI",
        "search_url": "https://hailuoai.video/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
    "yuanbao": {
        "name": "腾讯元宝",
        "search_url": "https://yuanbao.tencent.com/",
        "api_endpoint": None,
        "supports_citation_check": False,
    },
}


@dataclass
class CitationResult:
    """引用检测结果"""
    platform: str
    platform_name: str
    was_cited: bool
    citation_url: Optional[str] = None
    citation_snippet: Optional[str] = None
    citation_position: Optional[int] = None
    citation_relevance: Optional[float] = None
    search_query: Optional[str] = None
    error_message: Optional[str] = None
    scanned_at: str = ""
    # F8: 中文匹配增强
    matched_by: Optional[str] = None  # "url" | "title_ngram" | None
    confidence: Optional[str] = None  # "high" | "low" | None


@dataclass
class CitationSummary:
    """引用汇总"""
    total_tracked: int
    platforms_cited: List[str]
    total_citations: int
    citation_rate: float  # 引用率
    first_citation_date: Optional[str] = None
    latest_citation_date: Optional[str] = None
    top_platforms: List[Dict[str, Any]] = field(default_factory=list)
    recent_citations: List[Dict[str, Any]] = field(default_factory=list)


class CitationTracker:
    """AI 引用追踪器
    
    使用 Jina AI Reader API 来检测内容是否被 AI 平台引用。
    """

    def __init__(self, jina_api_key: Optional[str] = None):
        """
        初始化引用追踪器
        
        Args:
            jina_api_key: Jina AI API Key（可选，用于更好的内容提取）
        """
        self.jina_api_key = jina_api_key
        self.platforms = AI_PLATFORMS

    def _compute_content_hash(self, content: str) -> str:
        """计算内容哈希"""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    def _extract_keywords_from_content(self, content: str, title: str = "", max_keywords: int = 10) -> List[str]:
        """
        从内容中提取关键词用于搜索
        
        Args:
            content: 内容文本
            title: 标题
            max_keywords: 最大关键词数
            
        Returns:
            关键词列表
        """
        keywords = []
        
        # 添加标题作为关键词
        if title:
            # 移除常见停用词
            stopwords = {'的', '了', '是', '在', '和', '与', '对', '为', '有', '这', '那', '个', '之', '于', '及', '或', '等'}
            title_words = [w for w in title if len(w) > 1 and w not in stopwords]
            keywords.extend(title_words[:3])
        
        # 提取数字和专有名词模式
        patterns = [
            r'[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*',  # 英文专有名词
            r'[\u4e00-\u9fa5]{2,}[品牌公司机构][\u4e00-\u9fa5]*',  # 中文机构名
            r'\d+[%℃℃万亿美元]',  # 带单位的数字
            r'[\u4e00-\u9fa5]{3,}',  # 3个以上连续中文字
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content)
            keywords.extend(matches[:2])
        
        # 去重并限制数量
        seen = set()
        unique_keywords = []
        for kw in keywords:
            if kw not in seen and len(kw) > 1:
                seen.add(kw)
                unique_keywords.append(kw)
                if len(unique_keywords) >= max_keywords:
                    break
        
        return unique_keywords

    async def check_citation(
        self,
        content: str,
        title: str = "",
        platform: str = "doubao",
        keywords: Optional[List[str]] = None
    ) -> CitationResult:
        """
        检查内容是否在指定 AI 平台被引用
        
        Args:
            content: 内容文本
            title: 内容标题
            platform: AI 平台 ID
            keywords: 自定义关键词列表（可选）
            
        Returns:
            CitationResult: 引用检测结果
        """
        platform_config = self.platforms.get(platform, self.platforms["doubao"])
        
        # 提取或使用提供的关键词
        search_keywords = keywords or self._extract_keywords_from_content(content, title)
        
        if not search_keywords:
            return CitationResult(
                platform=platform,
                platform_name=platform_config["name"],
                was_cited=False,
                error_message="无法提取有效的搜索关键词",
                scanned_at=datetime.now().isoformat(),
            )
        
        # 使用第一个关键词进行搜索
        primary_keyword = search_keywords[0]
        
        try:
            # 调用 Jina Reader API 获取搜索结果
            result = await self._search_with_jina(primary_keyword, content, title)
            
            return CitationResult(
                platform=platform,
                platform_name=platform_config["name"],
                was_cited=result["was_cited"],
                citation_url=result.get("citation_url"),
                citation_snippet=result.get("citation_snippet"),
                citation_position=result.get("citation_position"),
                citation_relevance=result.get("citation_relevance"),
                search_query=primary_keyword,
                scanned_at=datetime.now().isoformat(),
                # F8: 中文匹配增强
                matched_by=result.get("matched_by"),
                confidence=result.get("confidence"),
            )
        except Exception as e:
            logger.error(f"Citation check failed for {platform}: {str(e)}")
            return CitationResult(
                platform=platform,
                platform_name=platform_config["name"],
                was_cited=False,
                error_message=str(e),
                search_query=primary_keyword,
                scanned_at=datetime.now().isoformat(),
            )

    async def _search_with_jina(self, keyword: str, content: str, title: str = "") -> Dict[str, Any]:
        """
        使用 Jina AI Reader 进行搜索

        Args:
            keyword: 搜索关键词
            content: 原始内容（用于相关性判断）
            title: 内容标题（用于标题相似度匹配）
            
        Returns:
            搜索结果
        """
        # 构建搜索 URL
        search_url = f"https://s.jina.ai/{keyword}"
        
        headers = {
            "Accept": "application/json",
        }
        
        if self.jina_api_key:
            headers["Authorization"] = f"Bearer {self.jina_api_key}"
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(search_url, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                
                # 分析结果
                if result.get("results"):
                    # 使用中文 bigram 匹配
                    for idx, item in enumerate(result["results"][:5]):
                        snippet = item.get("text", "")
                        item_url = item.get("url", "")

                        # 调用 match_content（支持中文 bigram 相似度）
                        match_result = match_content(
                            content=snippet,
                            target_url=item_url,
                            target_title=title
                        )

                        if match_result["matched"]:
                            return {
                                "was_cited": True,
                                "citation_url": item_url,
                                "citation_snippet": snippet[:500],
                                "citation_position": idx + 1,
                                "matched_by": match_result["matched_by"],
                                "confidence": match_result["confidence"],
                                "snippet": match_result.get("snippet"),
                            }

                    return {
                        "was_cited": False,
                    }
                else:
                    return {"was_cited": False}
            else:
                raise Exception(f"Jina API error: {response.status_code}")

    async def scan_all_platforms(
        self,
        content: str,
        title: str = "",
        keywords: Optional[List[str]] = None
    ) -> List[CitationResult]:
        """
        扫描所有支持 AI 平台
        
        Args:
            content: 内容文本
            title: 内容标题
            keywords: 自定义关键词
            
        Returns:
            各平台的引用结果列表
        """
        tasks = [
            self.check_citation(content, title, platform_id, keywords)
            for platform_id in self.platforms.keys()
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        citation_results = []
        for result in results:
            if isinstance(result, CitationResult):
                citation_results.append(result)
            else:
                logger.error(f"Task failed: {result}")
        
        return citation_results

    def get_supported_platforms(self) -> List[Dict[str, Any]]:
        """获取支持的 AI 平台列表"""
        return [
            {
                "id": platform_id,
                "name": config["name"],
                "search_url": config["search_url"],
            }
            for platform_id, config in self.platforms.items()
        ]

    def summarize_citations(self, results: List[CitationResult]) -> CitationSummary:
        """
        汇总引用结果
        
        Args:
            results: CitationResult 列表
            
        Returns:
            CitationSummary: 汇总信息
        """
        cited_results = [r for r in results if r.was_cited]
        
        return CitationSummary(
            total_tracked=len(results),
            platforms_cited=[r.platform for r in cited_results],
            total_citations=len(cited_results),
            citation_rate=len(cited_results) / len(results) if results else 0,
            top_platforms=[
                {"platform": r.platform, "name": r.platform_name, "position": r.citation_position}
                for r in cited_results
            ] if cited_results else [],
            recent_citations=[
                {
                    "platform": r.platform,
                    "name": r.platform_name,
                    "snippet": r.citation_snippet[:200] if r.citation_snippet else None,
                    "scanned_at": r.scanned_at,
                }
                for r in cited_results[:5]
            ] if cited_results else [],
        )
