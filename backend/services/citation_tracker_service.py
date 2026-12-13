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


class JinaAuthError(Exception):
    """Jina 检索鉴权相关失败（未配置 key / key 无效）。

    与「上游故障」分开，便于调用方与用户区分「凭据问题（自己能修）」
    和「服务故障（联系管理员）」两种完全不同的处置路径。message 为可读中文。

    state 属性（三态机读标识，避免调用方按中文文案做字符串嗅探）：
      - "unconfigured"：运行环境没有 JINA_READER_API_KEY（发起请求前就判定）
      - "invalid_key" ：key 已配置但上游返回 401/403（凭据无效/过期）
    """

    def __init__(self, message: str, state: str = "unconfigured") -> None:
        super().__init__(message)
        self.state = state


# 免费档可选平台白名单（5 选 1），与付费全平台集合解耦。
# youcom/phind 不加入 AI_PLATFORMS，避免扩大付费档扫描范围。
FREE_TIER_PLATFORMS = {
    "perplexity": {"name": "Perplexity", "search_url": "https://www.perplexity.ai/", "supports_citation_check": False},
    "youcom": {"name": "You.com", "search_url": "https://you.com/", "supports_citation_check": False},
    "phind": {"name": "Phind", "search_url": "https://www.phind.com/", "supports_citation_check": False},
    "kimi": {"name": "Kimi", "search_url": "https://kimi.moonshot.cn/", "supports_citation_check": False},
    "metaso": {"name": "秘塔搜索", "search_url": "https://metaso.cn/", "supports_citation_check": False},
}
FREE_TIER_DEFAULT_PLATFORM = "perplexity"


class UnknownCitationPlatformError(ValueError):
    """平台标识不存在，禁止静默回落到豆包。"""

    def __init__(self, platform: str):
        self.platform = platform
        super().__init__(f"不支持的平台: {platform}")


# AI 平台配置（付费档全平台全集；键数不得因免费档白名单而变化）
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
    # BE-R1-3：失败态机读标识（"unconfigured" | "invalid_key" | "upstream"）。
    # 让路由层按标识映射 HTTP 状态与文案，而不是嗅探 error_message 中文。
    error_state: Optional[str] = None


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

    def __init__(
        self,
        jina_api_key: Optional[str] = None,
        platform_scope: Optional[Dict[str, Dict[str, Any]]] = None,
    ):
        """
        初始化引用追踪器

        Args:
            jina_api_key: Jina AI API Key（可选，用于更好的内容提取）
            platform_scope: 平台集合（可选）。默认 None 表示沿用付费全平台 AI_PLATFORMS；
                            如需限定范围（如免费档白名单）由调用方显式传入，服务层不感知档位。
        """
        self.jina_api_key = jina_api_key
        self.platforms = platform_scope if platform_scope is not None else AI_PLATFORMS

    def resolve_platform_config(self, platform: str) -> Dict[str, Any]:
        """解析平台配置。

        先查本实例平台集合，再查免费档白名单（平台 id 只是结果标签，Jina 检索与平台无关）；
        两处都查不到直接抛 UnknownCitationPlatformError —— 禁止静默回落到豆包。
        """
        config = self.platforms.get(platform) or FREE_TIER_PLATFORMS.get(platform)
        if config is None:
            raise UnknownCitationPlatformError(platform)
        return config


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
        keywords: Optional[List[str]] = None,
        raise_on_error: bool = False,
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

        Raises:
            UnknownCitationPlatformError: 平台不在当前作用域与免费档白名单中（不再静默回落豆包）
        """
        platform_config = self.resolve_platform_config(platform)
        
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
            # BE-R1-3 红线：鉴权/上游失败**不得**被静默降级成「检测完成」。
            # 路由层传 raise_on_error=True 时向上抛，由路由映射成可读的 4xx/5xx；
            # 默认（批量扫描/历史调用点）保持返回带 error_message 的结果对象，
            # 同时把三态标识写进 error_state，供调用方精确映射（不嗅探中文）。
            logger.error(f"Citation check failed for {platform}: {str(e)}")
            if raise_on_error:
                raise
            return CitationResult(
                platform=platform,
                platform_name=platform_config["name"],
                was_cited=False,
                error_message=str(e),
                error_state=getattr(e, "state", None) or "upstream",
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
        
        # BE-R1-3 三态①：未配置 Jina reader key —— 可读中文，明确「缺什么 + 去哪配」。
        # 不带 key 时 s.jina.ai 会返回 401，但那是「无凭据」而非「凭据无效」，
        # 必须在发起请求前就区分开，不能让两者都退化成「401」。
        if not self.jina_api_key:
            raise JinaAuthError(
                "未配置 Jina reader key：请到 设置 → API 服务 配置 JINA_READER_API_KEY 后重试",
                state="unconfigured",
            )

        headers = {
            "Authorization": f"Bearer {self.jina_api_key}",
            "Accept": "application/json",
        }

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
                # BE-R1-3 三态②/③：key 已配置时的失败要区分「凭据无效」与「上游故障」。
                # 401/403 = key 无效或过期（凭据问题，用户可自行修正）；
                # 其余 4xx/5xx = 上游/服务故障（非凭据问题，联系管理员）。
                # ⛔ 任何一种都不得静默降级成「检测完成」。
                if response.status_code in (401, 403):
                    raise JinaAuthError(
                        f"Jina reader key 无效或已过期（HTTP {response.status_code}）："
                        f"请到 设置 → API 服务 检查并更新 JINA_READER_API_KEY",
                        state="invalid_key",
                    )
                raise Exception(
                    f"Jina 检索服务上游故障（HTTP {response.status_code}）："
                    f"请稍后重试；若持续失败请联系管理员检查服务日志"
                )

    async def scan_platforms(
        self,
        content: str,
        title: str = "",
        keywords: Optional[List[str]] = None,
        platform_ids: Optional[List[str]] = None,
        raise_on_error: bool = False,
    ) -> List[CitationResult]:
        """
        扫描显式指定的平台列表（服务层不感知档位，由调用方解析出平台集合）。

        Args:
            content: 内容文本
            title: 内容标题
            keywords: 自定义关键词
            platform_ids: 要扫描的平台 id 列表；None 表示扫描本实例的全部平台
            raise_on_error: True 时任一平台失败即向上抛（路由层用于避免「错误」与
                「检测完成」并存），False 时逐平台降级为带 error_message 的结果

        Returns:
            各平台的引用结果列表
        """
        if platform_ids is None:
            platform_ids = list(self.platforms.keys())

        tasks = [
            self.check_citation(
                content, title, platform_id, keywords, raise_on_error=raise_on_error
            )
            for platform_id in platform_ids
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        citation_results = []
        citation_error: Optional[BaseException] = None
        for result in results:
            if isinstance(result, CitationResult):
                citation_results.append(result)
            else:
                # 平台未知 / 任务异常：向上抛出由路由层转 400/500，不静默吞掉
                logger.error(f"Task failed: {result}")
                if citation_error is None:
                    citation_error = result

        if citation_error is not None:
            raise citation_error

        return citation_results

    async def scan_all_platforms(
        self,
        content: str,
        title: str = "",
        keywords: Optional[List[str]] = None
    ) -> List[CitationResult]:
        """
        扫描本实例的全部平台（付费档全平台语义）。

        Args:
            content: 内容文本
            title: 内容标题
            keywords: 自定义关键词

        Returns:
            各平台的引用结果列表
        """
        return await self.scan_platforms(
            content=content,
            title=title,
            keywords=keywords,
            platform_ids=list(self.platforms.keys()),
        )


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
