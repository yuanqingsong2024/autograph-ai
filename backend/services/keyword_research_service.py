"""
关键词研究与分析服务

提供关键词挖掘、竞争度分析、搜索趋势等功能。
"""
import asyncio
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse, quote
import logging
import os

import httpx

try:
    from backend.services.event_tracker_service import EventTrackerService
    from backend.models.event_models import EventNames
except ImportError:
    from backend.services.event_tracker_service import EventTrackerService
    from models.event_models import EventNames

try:
    from backend.services.question_clusters import cluster_questions_with_counts
except ImportError:
    from question_clusters import cluster_questions_with_counts

logger = logging.getLogger(__name__)


class KeywordResearchService:
    """关键词研究服务"""

    def __init__(self, timeout: int = 30, allow_related_search: bool | None = None):
        """关键词研究服务。

        allow_related_search：是否允许「相关搜索」策略访问外部搜索引擎。
        默认从环境变量 KEYWORD_RESEARCH_ALLOW_NETWORK 读取（缺省允许）。
        设为 0/false 时只用纯规则策略（语义变体 + 长尾），不产生外部网络请求 ——
        用于测试/CI 离线环境，也避免高频端点因外部搜索超时而拖慢响应。
        """
        self.timeout = timeout
        self.jina_base_url = "https://r.jina.ai"
        if allow_related_search is None:
            allow_related_search = os.getenv(
                "KEYWORD_RESEARCH_ALLOW_NETWORK", "1"
            ).strip().lower() not in ("0", "false", "no", "off")
        self.allow_related_search = allow_related_search

    async def expand_keywords(
        self,
        seed_keyword: str,
        max_results: int = 50,
        language: str = "zh",
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        关键词扩展

        输入种子关键词，自动扩展相关关键词。

        Args:
            seed_keyword: 种子关键词
            max_results: 最大返回数量
            language: 语言（zh/en）
            user_id: 用户 ID（用于事件追踪）

        Returns:
            扩展后的关键词列表及分类
        """
        # 记录开始事件
        if user_id:
            EventTrackerService.track_keyword_research(
                user_id=user_id,
                event_name=EventNames.KEYWORD_RESEARCH_START,
                seed_keyword=seed_keyword,
            )
        
        results = {
            "seed_keyword": seed_keyword,
            "timestamp": datetime.now().isoformat(),
            "keywords": [],
            "categories": {},
            "intent_distribution": {},
        }

        # 使用多种策略扩展关键词
        tasks = [
            self._expand_from_related_search(seed_keyword, language),
            self._expand_from_semantic(seed_keyword, language),
            self._expand_long_tail(seed_keyword, language),
        ]

        all_keywords = set()
        # N10：扩展去重必须「去掉全部空白后相同即判重复」。
        # 模板里同时存在「如何{kw}」与「如何 {kw}」（前者来自 _expand_from_semantic /
        # answer_block_optimizer，后者来自 _expand_long_tail），精确字符串判重会把
        # 「如何QA走查-B-搜索引擎优化」与「如何 QA走查-B-搜索引擎优化」当成两条不同问题。
        seen_signatures: set[str] = set()
        category_keywords = {
            "exact_match": [],
            "related": [],
            "long_tail": [],
            "question": [],
        }

        # 执行所有扩展任务
        expanded_results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in expanded_results:
            if isinstance(result, dict):
                for kw in result.get("keywords", []):
                    # N10：以「去空白 + 小写」作为唯一性签名
                    signature = self._dedup_signature(kw)
                    if signature in seen_signatures:
                        continue
                    seen_signatures.add(signature)
                    all_keywords.add(kw)
                    results["keywords"].append(kw)

                    if kw == seed_keyword:
                        category_keywords["exact_match"].append(kw)
                    elif "?" in kw or kw.startswith(("如何", "怎么", "什么", "为什么", "哪个")):
                        category_keywords["question"].append(kw)
                    elif len(kw.split()) > 3 or len(kw) > 15:
                        category_keywords["long_tail"].append(kw)
                    else:
                        category_keywords["related"].append(kw)

        # 限制结果数量
        results["keywords"] = results["keywords"][:max_results]
        results["categories"] = {k: v[:max_results//4] for k, v in category_keywords.items()}

        # 计算意图分布
        # QA-1016 BUG-007: 分子分母都基于截断后的 keywords，保证合计 ≤ 100%
        kept = results["keywords"]
        total = len(kept) or 1
        kept_set = set(kept)

        def _pct(category: str) -> float:
            count = sum(1 for kw in category_keywords[category] if kw in kept_set)
            return round(count / total * 100, 1)

        results["intent_distribution"] = {
            "informational": _pct("question"),
            "navigational": _pct("exact_match"),
            "long_tail": _pct("long_tail"),
            "related": _pct("related"),
        }
        
        # 记录完成事件
        if user_id:
            EventTrackerService.track_keyword_research(
                user_id=user_id,
                event_name=EventNames.KEYWORD_RESEARCH_COMPLETE,
                seed_keyword=seed_keyword,
                keywords_count=len(results["keywords"]),
            )
        
        # F10: 按意图簇分组问题
        questions_for_clustering = [
            {"text": kw, "source": "rule_expansion"}
            for kw in category_keywords.get("question", [])
        ]
        if questions_for_clustering:
            results["question_clusters"] = cluster_questions_with_counts(
                questions_for_clustering, text_field="text"
            )
        
        return results

    async def _expand_from_related_search(
        self,
        keyword: str,
        language: str
    ) -> Dict[str, Any]:
        """从相关搜索扩展关键词。

        allow_related_search=False 时直接返回空结果，不产生任何外部网络请求
        （离线/CI 环境，或用户显式关闭）。上层意图分布等聚合逻辑不受影响。
        """
        keywords = []

        if not self.allow_related_search:
            return {"keywords": []}

        try:
            # 使用百度/Google 相关搜索
            if language == "zh":
                search_url = f"https://www.baidu.com/s?wd={quote(keyword)}"
            else:
                search_url = f"https://www.google.com/search?q={quote(keyword)}"

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(search_url)
                if response.status_code == 200:
                    # 提取相关搜索词（简化处理）
                    content = response.text
                    related_pattern = re.findall(
                        r'(?:相关搜索|Related searches)[:\s]*([^<"\']+)',
                        content
                    )
                    for match in related_pattern[:10]:
                        keywords.extend(re.findall(r'[\u4e00-\u9fa5a-zA-Z0-9\s]+', match))

        except Exception as e:
            logger.warning(f"相关搜索扩展失败: {e}")

        return {"keywords": list(set(keywords))}

    async def _expand_from_semantic(
        self,
        keyword: str,
        language: str
    ) -> Dict[str, Any]:
        """基于语义相似度扩展"""
        keywords = []

        # 常见语义变体模式
        semantic_patterns = {
            "zh": [
                (r"(.*)教程", [f"{keyword}指南", f"{keyword}使用教程", f"如何{keyword}"]),
                (r"(.*)方法", [f"{keyword}技巧", f"{keyword}窍门"]),
                (r"(.*)", [f"{keyword}是什么", f"什么是{keyword}"]),
            ],
            "en": [
                (r"(.*)", [f"{keyword} guide", f"{keyword} tutorial", f"how to {keyword}"]),
            ]
        }

        patterns = semantic_patterns.get(language, semantic_patterns["zh"])

        # 生成语义变体
        for pattern, replacements in patterns:
            for replacement in replacements:
                if replacement not in keywords:
                    keywords.append(replacement)

        # 添加词性变体
        keywords.extend([
            keyword,
            keyword + "s" if language == "en" else keyword,
            keyword + "技巧",
            keyword + "攻略",
            keyword + "详解",
            keyword + "原理",
        ])

        return {"keywords": list(set(keywords))}

    async def _expand_long_tail(
        self,
        keyword: str,
        language: str
    ) -> Dict[str, Any]:
        """扩展长尾关键词"""
        keywords = []

        # 长尾关键词模板
        templates_zh = [
            "{kw}",
            "{kw} 2024",
            "{kw} 最新",
            "{kw} 入门",
            "{kw} 进阶",
            "{kw} 高级",
            "如何 {kw}",
            "怎么 {kw}",
            "{kw} 多少钱",
            "{kw} 哪个好",
            "{kw} 对比",
            "{kw} 评测",
            "{kw} 推荐",
            "{kw} 教程",
            "{kw} 技巧",
            "{kw} 常见问题",
            "{kw} FAQ",
        ]

        templates_en = [
            "{kw}",
            "{kw} 2024",
            "how to {kw}",
            "best {kw}",
            "{kw} vs",
            "{kw} tutorial",
            "{kw} guide",
            "{kw} tips",
            "{kw} examples",
            "what is {kw}",
        ]

        templates = templates_zh if language == "zh" else templates_en

        for template in templates:
            expanded = template.format(kw=keyword)
            if expanded not in keywords:
                keywords.append(expanded)

        return {"keywords": keywords[:20]}

    async def analyze_keyword_difficulty(
        self,
        keyword: str,
        target_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        分析关键词竞争度

        Args:
            keyword: 关键词
            target_url: 可选的竞争对手 URL

        Returns:
            竞争度分析结果
        """
        result = {
            "keyword": keyword,
            "difficulty_score": None,
            "difficulty_level": "未知",
            "data_available": False,
            "factors": {},
            "recommendations": [],
            "analyzed_at": datetime.now().isoformat(),
        }

        try:
            # 搜索结果分析
            search_results = await self._get_search_results(keyword, num=10)

            # 计算难度分数
            difficulty_factors = {
                "result_count": 0,
                "top_domain_authority": 0,
                "top_page_seo_score": 0,
                "ads_count": 0,
                "shopping_count": 0,
            }

            if search_results:
                difficulty_factors["result_count"] = len(search_results)

                # 分析顶级结果
                top_domains = [r.get("domain") for r in search_results[:3] if r.get("domain")]
                difficulty_factors["top_domain_authority"] = self._estimate_domain_authority(top_domains)

                # 估算 SEO 得分
                for r in search_results[:5]:
                    score = self._estimate_page_seo_score(r.get("url", ""))
                    difficulty_factors["top_page_seo_score"] = max(
                        difficulty_factors["top_page_seo_score"],
                        score
                    )

            # QA-1016 BUG-008: 拿不到 SERP 数据时如实返回“数据不可用”，不输出 0 分/极易
            if not search_results:
                result["factors"] = difficulty_factors
                result["message"] = "未获取到搜索结果数据，无法评估难度"
                return result

            # 计算综合难度
            difficulty_score = min(100, (
                difficulty_factors["result_count"] * 0.5 +
                difficulty_factors["top_domain_authority"] * 0.3 +
                difficulty_factors["top_page_seo_score"] * 0.2
            ))

            result["difficulty_score"] = int(difficulty_score)
            result["data_available"] = True
            result["difficulty_level"] = self._get_difficulty_level(difficulty_score)
            result["factors"] = difficulty_factors

            # 生成建议
            if difficulty_score >= 70:
                result["recommendations"].append("建议先从长尾关键词入手")
                result["recommendations"].append("聚焦细分领域的差异化内容")
            if difficulty_score >= 50:
                result["recommendations"].append("需要高质量外链支持")
                result["recommendations"].append("内容需具备独特价值")

        except Exception as e:
            logger.error(f"关键词难度分析失败: {e}")
            result["error"] = str(e)

        return result

    async def _get_search_results(
        self,
        keyword: str,
        num: int = 10
    ) -> List[Dict[str, Any]]:
        """获取搜索结果"""
        results = []

        try:
            # 简化处理，实际应该调用搜索 API
            search_url = f"https://www.google.com/search?q={quote(keyword)}&num={num}"

            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(search_url)
                if response.status_code == 200:
                    # 简化解析（实际应该用更健壮的解析器）
                    content = response.text
                    # 提取链接和标题
                    urls = re.findall(r'href="(/url\?q=([^"]+))"', content)
                    for url, _ in urls[:num]:
                        if url.startswith("http"):
                            parsed = urlparse(url)
                            results.append({
                                "url": url,
                                "domain": parsed.netloc,
                            })

        except Exception as e:
            logger.warning(f"搜索结果获取失败: {e}")

        return results

    def _estimate_domain_authority(self, domains: List[str]) -> float:
        """估算域名权威度"""
        if not domains:
            return 0

        authority = 0
        for domain in domains:
            # 简化估算
            if any(business in domain.lower() for business in ["wiki", "gov", "edu"]):
                authority += 90
            elif any(platform in domain.lower() for platform in ["baidu", "google", "amazon", "microsoft"]):
                authority += 85
            elif any(news in domain.lower() for news in ["news", "blog", "forum"]):
                authority += 50
            else:
                authority += 40

        return authority / len(domains) if domains else 0

    def _estimate_page_seo_score(self, url: str) -> float:
        """估算页面 SEO 得分"""
        score = 50  # 基础分

        # URL 优化
        if len(url) < 50:
            score += 10

        # HTTPS
        if url.startswith("https"):
            score += 10

        return min(100, score)

    def _get_difficulty_level(self, score: float) -> str:
        """获取难度等级"""
        if score >= 80:
            return "极难"
        elif score >= 60:
            return "困难"
        elif score >= 40:
            return "中等"
        elif score >= 20:
            return "较易"
        return "极易"

    async def group_keywords(
        self,
        keywords: List[str],
        strategy: str = "semantic"
    ) -> Dict[str, Any]:
        """
        关键词分组

        按主题或搜索意图对关键词进行分组。

        三种策略的语义（互不相同、可区分）：
          - ``intent``：搜索意图分类。组名固定为 informational / navigational /
            transactional / commercial，按字面模式匹配；未命中任何意图模式的词
            归入 ``ungrouped``。
          - ``semantic``：语义相似度分组。命中语义网络（同义词/相关概念/子主题）
            的词归为一组；未命中任何已知主题的词按"核心词"（去掉修饰词后的
            主体）归组，仍无法归组的词进入 ``ungrouped``。
          - ``topic``：主题聚类。同一主题的关键词（无论其意图与长度）归为一组，
            组名为主题名；不属于任何已知主题的词按核心词归组，无法归组者进入
            ``ungrouped``。

        Args:
            keywords: 关键词列表
            strategy: 分组策略（semantic/intent/topic）

        Returns:
            分组后的关键词结构：``{"groups": [...], "ungrouped": [...]}``
        """
        groups: Dict[str, Any] = {
            "groups": [],
            "ungrouped": [],
        }

        if strategy == "intent":
            groups = self._group_by_intent(keywords)
        elif strategy == "topic":
            groups = self._group_by_topic(keywords)
        else:
            groups = self._group_by_semantic(keywords)

        return groups

    def _group_by_intent(self, keywords: List[str]) -> Dict[str, Any]:
        """按搜索意图分组（组名固定为四类意图）。"""
        intent_groups = {
            "informational": [],  # 信息类
            "navigational": [],    # 导航类
            "transactional": [],  # 交易类
            "commercial": [],     # 商业调查类
        }

        # 意图关键词特征
        # 匹配顺序 = 判定优先级：导航类特征最具体（明确指向某个品牌/站点/页面），
        # 故先于通用的信息类特征判定，避免"怎么登录后台"被"怎么"归入 informational。
        intent_patterns = {
            # 导航类：用户明确要去某个品牌/站点的某个页面（品牌词、官网、登录页等）
            "navigational": [
                "官网", "官方网站", "登录", "注册", "下载", "客户端",
                "客服", "电话", "地址", "app下载", "入口",
                "official site", "login", "sign in", "download",
                "customer service", "contact"
            ],
            "informational": [
                "如何", "怎么", "什么", "为什么", "哪个", "教程",
                "指南", "方法", "技巧", "是什么", "解释",
                "how to", "what is", "why", "guide", "tutorial"
            ],
            "transactional": [
                "购买", "价格", "多少钱", "哪里买", "优惠",
                "buy", "price", "discount", "coupon"
            ],
            "commercial": [
                "对比", "评测", "推荐", "最好", "排行榜",
                "review", "vs", "compare", "best", "top"
            ],
        }

        ungrouped: List[str] = []

        for kw in keywords:
            grouped = False
            for intent, patterns in intent_patterns.items():
                if any(p in kw.lower() for p in patterns):
                    intent_groups[intent].append(kw)
                    grouped = True
                    break
            if not grouped:
                # 未命中任何意图模式的词：既非四类意图之一，也不应被硬塞进
                # informational（那会让 informational 变成垃圾桶）→ 归入 ungrouped
                ungrouped.append(kw)

        return {
            "groups": [
                {"name": intent, "keywords": kws, "count": len(kws)}
                for intent, kws in intent_groups.items()
                if kws
            ],
            "ungrouped": ungrouped,
        }

    def _group_by_semantic(self, keywords: List[str]) -> Dict[str, Any]:
        """
        按语义相似度分组。

        规则：
          1. 命中语义网络（同义词 / 相关概念 / 子主题）的词归入该语义主题组；
          2. 未命中任何已知主题的词，按"核心词"（剥离修饰词后的主体）归组；
          3. 核心词为空（整词都是修饰词）→ 归入 ungrouped。

        与 ``_group_by_topic`` 的差别：semantic 优先用语义网络匹配，匹配不到
        才退化到核心词；topic 则以主题聚类为主轴。
        """
        buckets: Dict[str, List[str]] = {}
        ungrouped: List[str] = []

        for kw in keywords:
            theme = self._match_semantic_theme(kw)
            if theme:
                key = theme
            else:
                core = self._extract_core_term(kw)
                if not core:
                    ungrouped.append(kw)
                    continue
                key = core
            buckets.setdefault(key, []).append(kw)

        return {
            "groups": [
                {"name": name, "keywords": kws, "count": len(kws)}
                for name, kws in buckets.items()
            ],
            "ungrouped": ungrouped,
        }

    def _group_by_topic(self, keywords: List[str]) -> Dict[str, Any]:
        """
        按主题聚类分组。

        规则：
          1. 词命中某个主题（主题名本身，或其同义词 / 相关概念 / 子主题）时，
             归入该主题组——组名为主题名。同主题的词不论意图与长度都聚在一起。
          2. 未命中任何已知主题的词，按"核心词"归组，组名为核心词。
          3. 无法归组（核心词为空）→ ungrouped。

        语义网络来自本仓库 SDK（autograph_content_sdk），纯本地静态词表，
        不依赖任何外部 provider / 向量服务；SDK 不可用时退化为纯核心词聚类。
        """
        buckets: Dict[str, List[str]] = {}
        ungrouped: List[str] = []

        for kw in keywords:
            theme = self._match_semantic_theme(kw)
            if theme:
                key = f"主题·{theme}"
            else:
                core = self._extract_core_term(kw)
                if not core:
                    ungrouped.append(kw)
                    continue
                key = f"核心词·{core}"
            buckets.setdefault(key, []).append(kw)

        # 主题组在前，核心词组在后，各自保持首次出现顺序
        theme_groups = [
            {"name": name, "keywords": kws, "count": len(kws)}
            for name, kws in buckets.items() if name.startswith("主题·")
        ]
        core_groups = [
            {"name": name, "keywords": kws, "count": len(kws)}
            for name, kws in buckets.items() if name.startswith("核心词·")
        ]

        return {
            "groups": theme_groups + core_groups,
            "ungrouped": ungrouped,
        }

    # 语义网络：主题名 → 该主题的同义词 / 相关概念 / 子主题
    # 来源：autograph_content_sdk.analyzers.topic_cluster_analyzer.TopicClusterAnalyzer
    # （本仓库内静态词表，无外部依赖）。SDK 不可用时该表为空，退化为纯核心词聚类。
    _SEMANTIC_NETWORK: Optional[Dict[str, Dict[str, List[str]]]] = None

    @classmethod
    def _load_semantic_network(cls) -> Dict[str, Dict[str, List[str]]]:
        """加载并缓存语义网络（主题名 → 同义词/相关概念/子主题）。"""
        if cls._SEMANTIC_NETWORK is not None:
            return cls._SEMANTIC_NETWORK

        network: Dict[str, Dict[str, List[str]]] = {}
        try:
            from autograph_content_sdk.analyzers.topic_cluster_analyzer import (
                TopicClusterAnalyzer,
            )
            for theme, spec in TopicClusterAnalyzer.SEMANTIC_NETWORK.items():
                terms: List[str] = []
                for field in ("synonyms", "related", "subtopics"):
                    for term in spec.get(field, []) or []:
                        if term and term not in terms:
                            terms.append(term)
                network[theme] = {"terms": terms}
        except Exception as exc:  # noqa: BLE001 — SDK 缺失不应让分组功能不可用
            logger.warning(f"语义网络不可用，topic 分组退化为核心词聚类: {exc}")
            network = {}

        cls._SEMANTIC_NETWORK = network
        return network

    def _match_semantic_theme(self, keyword: str) -> Optional[str]:
        """若关键词命中某个语义主题，返回主题名；否则返回 None。"""
        network = self._load_semantic_network()
        if not network:
            return None

        text = keyword.lower()
        for theme, spec in network.items():
            # 主题名本身也算命中（如 "SEO"、"GEO"）
            candidates = [theme.lower()] + [t.lower() for t in spec.get("terms", [])]
            for candidate in candidates:
                if candidate and candidate in text:
                    return theme
        return None

    # 修饰词（问句/比较/程度等修饰成分），剥离后剩下的才是"核心词"
    _CORE_TERM_STOPWORDS = (
        "怎么", "如何", "为什么", "什么", "哪些", "哪个", "哪家", "哪种",
        "哪家好", "哪个好", "好不好", "怎么样", "值不值",
        "多少钱", "价格", "费用", "成本", "报价", "优惠", "折扣",
        "推荐", "对比", "评测", "评价", "最好", "最佳", "排行榜",
        "教程", "指南", "方法", "技巧", "攻略", "步骤", "流程", "入门",
        "进阶", "新手", "小白", "专业", "详细", "简单", "容易",
        "有必要", "适合",
    )

    @staticmethod
    def _dedup_signature(text: str) -> str:
        """N10：扩展问题去重签名 —— 去掉全部空白字符（含全角空格）并统一小写。

        「如何QA走查-B-搜索引擎优化」与「如何 QA走查-B-搜索引擎优化」去空格后相同，
        应判为同一条，避免扩展结果里出现仅差一个空格的近重复问题。
        """
        return re.sub(r"\s+", "", str(text or "")).lower()

    def _extract_core_term(self, keyword: str) -> str:
        """
        提取核心词：剥离修饰词后的主体。

        例："SEO优化怎么做" → "SEO优化"；"宠物医院哪家好" → "宠物医院"。
        全部为修饰词时返回空串（调用方归入 ungrouped）。

        注：按长度降序剥离，避免短词先吃掉长词的一部分
        （如"哪家"先于"哪家好"剥离会残留"好"）。
        """
        text = keyword.strip()
        for stop in sorted(self._CORE_TERM_STOPWORDS, key=len, reverse=True):
            text = text.replace(stop, "")
        return text.strip()

    async def generate_keyword_report(
        self,
        seed_keyword: str,
        max_keywords: int = 100,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        生成完整的关键词研究报告

        Args:
            seed_keyword: 种子关键词
            max_keywords: 最大关键词数量
            user_id: 用户 ID（用于事件追踪）

        Returns:
            完整的关键词研究报告
        """
        # 记录开始事件
        if user_id:
            EventTrackerService.track_keyword_research(
                user_id=user_id,
                event_name=EventNames.KEYWORD_RESEARCH_START,
                seed_keyword=seed_keyword,
                properties={"report": True}
            )
        
        report = {
            "seed_keyword": seed_keyword,
            "generated_at": datetime.now().isoformat(),
            "overview": {},
            "keywords": [],
            "difficulty_analysis": {},
            "groups": {},
        }

        # 扩展关键词
        expansion = await self.expand_keywords(seed_keyword, max_keywords, user_id=user_id)
        report["overview"] = {
            "total_keywords": len(expansion["keywords"]),
            "intent_distribution": expansion["intent_distribution"],
            "categories": {k: len(v) for k, v in expansion["categories"].items()},
        }
        report["keywords"] = expansion["keywords"]

        # 分析前 20 个关键词的难度
        difficulty_tasks = [
            self.analyze_keyword_difficulty(kw)
            for kw in expansion["keywords"][:20]
        ]
        difficulties = await asyncio.gather(*difficulty_tasks, return_exceptions=True)

        valid_difficulties = [
            d for d in difficulties
            if isinstance(d, dict) and d.get("difficulty_score") is not None
        ]
        if valid_difficulties:
            avg_difficulty = sum(d["difficulty_score"] for d in valid_difficulties) / len(valid_difficulties)
            report["difficulty_analysis"] = {
                "average_difficulty": avg_difficulty,
                "level": self._get_difficulty_level(avg_difficulty),
                "keywords_by_difficulty": {},
            }

            # 按难度分组
            for level in ["极易", "较易", "中等", "困难", "极难"]:
                level_kws = [
                    d["keyword"]
                    for d in valid_difficulties
                    if d["difficulty_level"] == level
                ]
                if level_kws:
                    report["difficulty_analysis"]["keywords_by_difficulty"][level] = level_kws

        # 关键词分组
        groups = await self.group_keywords(expansion["keywords"])
        report["groups"] = groups
        
        # 记录完成事件
        if user_id:
            EventTrackerService.track_keyword_research(
                user_id=user_id,
                event_name=EventNames.KEYWORD_RESEARCH_COMPLETE,
                seed_keyword=seed_keyword,
                keywords_count=len(expansion["keywords"]),
                properties={
                    "report": True,
                    "difficulty_levels": list(report["difficulty_analysis"].get("keywords_by_difficulty", {}).keys()),
                    "groups_count": len(groups.get("groups", [])),
                }
            )
        
        return report
