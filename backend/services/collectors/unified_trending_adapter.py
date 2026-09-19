"""
统一热点话题数据源适配器

集成多个数据源：
1. Google Trends - 搜索趋势
2. Reddit RSS - 社区讨论
3. 微博开放平台 - 微博热搜
4. 知乎热榜 - 知乎热门
"""
import os
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import asyncio
import feedparser
from datetime import datetime
import httpx

logger = logging.getLogger(__name__)


class DataSource(str, Enum):
    """数据源枚举"""
    GOOGLE_TRENDS = "google_trends"
    REDDIT = "reddit"
    WEIBO = "weibo"
    ZHIHU = "zhihu"
    MIXED = "mixed"


@dataclass
class TrendingTopic:
    """热点话题数据模型"""
    id: str
    title: str
    source: DataSource
    platform: str
    url: str
    rank: int = 0
    score: int = 0
    heat_index: int = 0
    description: Optional[str] = None
    tags: List[str] = None
    published_at: Optional[datetime] = None
    thumbnail: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "source": self.source.value,
            "platform": self.platform,
            "url": self.url,
            "rank": self.rank,
            "score": self.score,
            "heat_index": self.heat_index,
            "description": self.description,
            "tags": self.tags or [],
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "thumbnail": self.thumbnail,
        }


class GoogleTrendsAdapter:
    """Google Trends 数据源适配器"""

    def __init__(self):
        self.initialized = False
        self._client = None

    async def initialize(self):
        """初始化 Google Trends 客户端"""
        try:
            from pytrends.request import TrendReq
            self._client = TrendReq(hl='zh-CN', tz=360)
            self.initialized = True
            logger.info("Google Trends 适配器初始化成功")
        except ImportError:
            logger.warning("pytrends 未安装，Google Trends 功能不可用")
        except Exception as e:
            logger.error(f"Google Trends 初始化失败: {e}")

    async def get_trending_searches(self, category: str = "all", geo: str = "CN") -> List[TrendingTopic]:
        """获取实时搜索趋势"""
        if not self.initialized:
            return []

        try:
            # 获取实时趋势
            self._client.build_payload([], cat=0, timeframe='now 1-d', geo=geo)
            trends = self._client.trending_searches(pn=geo.lower())

            topics = []
            for i, title in enumerate(trends['title'].tolist()[:20]):
                topics.append(TrendingTopic(
                    id=f"gt_{i}_{datetime.now().timestamp()}",
                    title=title,
                    source=DataSource.GOOGLE_TRENDS,
                    platform="Google",
                    url=f"https://www.google.com/search?q={title}",
                    rank=i + 1,
                    score=int(trends.iloc[i][' traffics']) if 'traffics' in trends.columns else 0,
                    heat_index=100 - i * 5,
                ))
            return topics
        except Exception as e:
            logger.error(f"获取 Google Trends 失败: {e}")
            return []

    async def get_related_queries(self, keyword: str, limit: int = 10) -> List[str]:
        """获取相关查询词"""
        if not self.initialized:
            return []

        try:
            self._client.build_payload([keyword], timeframe='now 7-d')
            data = self._client.related_queries()
            if keyword in data and data[keyword]['top'] is not None:
                return data[keyword]['top']['query'].tolist()[:limit]
        except Exception as e:
            logger.error(f"获取相关查询失败: {e}")
        return []


class RedditRSSAdapter:
    """Reddit RSS 数据源适配器"""

    # 热门子版块配置
    DEFAULT_SUBREDDITS = [
        ("seo", "SEO"),
        ("blogging", "博客写作"),
        ("content_marketing", "内容营销"),
        ("digital_marketing", "数字营销"),
        ("marketing", "营销"),
        ("entrepreneur", "创业"),
    ]

    def __init__(self):
        self.initialized = True

    async def get_trending_posts(self, subreddits: List[tuple] = None, limit: int = 10) -> List[TrendingTopic]:
        """获取 Reddit 热门帖子"""
        if subreddits is None:
            subreddits = self.DEFAULT_SUBREDDITS

        all_topics = []

        async with httpx.AsyncClient(timeout=30.0) as client:
            for sub, name in subreddits:
                try:
                    url = f"https://www.reddit.com/r/{sub}/hot.rss"
                    response = await client.get(url)
                    response.raise_for_status()

                    feed = feedparser.parse(response.text)

                    for i, entry in enumerate(feed.entries[:limit]):
                        # 提取分数
                        score = 0
                        if hasattr(entry, 'reddit_score'):
                            score = entry.reddit_score or 0
                        elif hasattr(entry, 'votes'):
                            score = entry.votes or 0

                        # 提取评论数
                        comments = 0
                        if hasattr(entry, 'reddit_num_comments'):
                            comments = entry.reddit_num_comments or 0

                        all_topics.append(TrendingTopic(
                            id=f"reddit_{sub}_{i}_{datetime.now().timestamp()}",
                            title=self._clean_title(entry.get('title', '')),
                            source=DataSource.REDDIT,
                            platform=f"r/{sub}",
                            url=entry.get('link', ''),
                            rank=len(all_topics) + 1,
                            score=score,
                            heat_index=self._calculate_heat(score, comments),
                            description=self._extract_description(entry),
                            published_at=self._parse_date(entry),
                        ))
                except Exception as e:
                    logger.warning(f"获取 r/{sub} 失败: {e}")
                    continue

        # 按热度排序
        all_topics.sort(key=lambda x: x.heat_index, reverse=True)
        return all_topics[:limit * len(subreddits)]

    def _clean_title(self, title: str) -> str:
        """清理标题中的 HTML 实体"""
        import html
        return html.unescape(title).strip()

    def _extract_description(self, entry) -> Optional[str]:
        """提取描述"""
        if hasattr(entry, 'summary'):
            import re
            text = re.sub(r'<[^>]+>', '', entry.summary)
            return text[:500] if text else None
        return None

    def _parse_date(self, entry) -> Optional[datetime]:
        """解析日期"""
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            import time
            return datetime.fromtimestamp(time.mktime(entry.published_parsed))
        return None

    def _calculate_heat(self, score: int, comments: int) -> int:
        """计算热度指数"""
        return int(score * 0.7 + comments * 0.3)


class WeiboAdapter:
    """微博热搜适配器（多源可配置）

    数据源优先级：
    1. 第三方聚合 API（WEIBO_HOT_API_KEY / TIANAPI_KEY 环境变量）
    2. 微博网页接口（WEIBO_COOKIE 环境变量，带登录 Cookie 的 weibo.com/ajax/side/hotSearch）
    3. 全部未配置或失败 → 返回空列表
    """

    def __init__(self, app_key: str = None, app_secret: str = None):
        self.app_key = app_key or os.getenv("WEIBO_APP_KEY", "")
        self.app_secret = app_secret or os.getenv("WEIBO_APP_SECRET", "")
        self.third_party_api_key = os.getenv("WEIBO_HOT_API_KEY", "") or os.getenv("TIANAPI_KEY", "")
        self.cookie = os.getenv("WEIBO_COOKIE", "")
        self.initialized = bool(self.third_party_api_key or self.cookie)

    async def initialize(self):
        """初始化微博适配器"""
        if self.third_party_api_key:
            logger.info("微博热搜适配器：使用第三方聚合 API")
        elif self.cookie:
            logger.info("微博热搜适配器：使用微博网页接口（Cookie 模式）")
        else:
            logger.warning("微博热搜适配器未配置数据源（WEIBO_HOT_API_KEY / WEIBO_COOKIE），跳过")

    async def get_hot_search(self, limit: int = 20) -> List[TrendingTopic]:
        """获取微博热搜"""
        if self.third_party_api_key:
            topics = await self._fetch_from_third_party(limit)
            if topics:
                return topics
        if self.cookie:
            topics = await self._fetch_from_weibo_web(limit)
            if topics:
                return topics
        return []

    async def _fetch_from_third_party(self, limit: int) -> List[TrendingTopic]:
        """从第三方聚合 API 获取微博热搜（天聚数行等）"""
        try:
            url = f"https://apis.tianapi.com/weibohot/index?key={self.third_party_api_key}"
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                data = response.json()

            if data.get("code") != 200:
                logger.warning(f"微博热搜第三方 API 返回错误: code={data.get('code')} msg={data.get('msg')}")
                return []

            items = data.get("result", {}).get("list", [])[:limit]
            topics = []
            for i, item in enumerate(items):
                heat = int(item.get("hotwordnum") or 0)
                topics.append(TrendingTopic(
                    id=f"weibo_{i}_{datetime.now().timestamp()}",
                    title=self._clean_title(item.get("hotword", "")),
                    source=DataSource.WEIBO,
                    platform="微博",
                    url=item.get("url", "") or f"https://s.weibo.com/weibo?q={item.get('hotword', '')}",
                    rank=i + 1,
                    score=heat,
                    heat_index=min(100, heat // 10000) if heat else max(0, 100 - i * 5),
                ))
            return topics
        except Exception as e:
            logger.warning(f"获取微博热搜（第三方 API）失败: {e}")
            return []

    async def _fetch_from_weibo_web(self, limit: int) -> List[TrendingTopic]:
        """从微博网页接口获取热搜（需要登录 Cookie）"""
        try:
            url = "https://weibo.com/ajax/side/hotSearch"
            headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                "Cookie": self.cookie,
                "Referer": "https://weibo.com/",
                "Accept": "application/json, text/plain, */*",
            }
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, headers=headers)
                data = response.json()

            realtime = data.get("data", {}).get("realtime", [])[:limit]
            topics = []
            for i, item in enumerate(realtime):
                if not item.get("note"):
                    continue
                heat = int(item.get("num") or 0)
                word = item.get("word_scheme") or item.get("note", "")
                topics.append(TrendingTopic(
                    id=f"weibo_{i}_{datetime.now().timestamp()}",
                    title=self._clean_title(item.get("note", "")),
                    source=DataSource.WEIBO,
                    platform="微博",
                    url=item.get("url", "") or f"https://s.weibo.com/weibo?q={word}",
                    rank=i + 1,
                    score=heat,
                    heat_index=min(100, heat // 10000) if heat else max(0, 100 - i * 5),
                ))
            return topics
        except Exception as e:
            logger.warning(f"获取微博热搜（网页接口）失败: {e}")
            return []

    def _clean_title(self, title: str) -> str:
        """清理标题"""
        import html
        return html.unescape(title).strip()


class UnifiedTrendingAdapter:
    """统一热点话题适配器"""

    def __init__(self):
        self.google_adapter = GoogleTrendsAdapter()
        self.reddit_adapter = RedditRSSAdapter()
        self.weibo_adapter = WeiboAdapter()

    async def initialize(self):
        """初始化所有适配器"""
        await self.google_adapter.initialize()
        await self.weibo_adapter.initialize()

    async def get_all_trending(
        self,
        sources: List[DataSource] = None,
        limit: int = 30
    ) -> Dict[str, List[TrendingTopic]]:
        """获取所有来源的热点话题"""
        if sources is None:
            sources = [DataSource.REDDIT, DataSource.GOOGLE_TRENDS]

        results = {}

        # 并行获取所有数据
        tasks = []
        source_names = []

        if DataSource.GOOGLE_TRENDS in sources:
            tasks.append(self.google_adapter.get_trending_searches())
            source_names.append("google_trends")

        if DataSource.REDDIT in sources:
            tasks.append(self.reddit_adapter.get_trending_posts())
            source_names.append("reddit")

        if DataSource.WEIBO in sources:
            tasks.append(self.weibo_adapter.get_hot_search())
            source_names.append("weibo")

        # 整体超时保护：外网数据源（Google/Reddit）在部分网络环境不可达，
        # 避免单个源 30s 超时拖垮整个请求（前端等待上限 ~12s）
        try:
            task_results = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=12.0,
            )
        except asyncio.TimeoutError:
            logger.warning("获取热点话题整体超时（外网数据源不可达），返回已完成的源")
            for name in source_names:
                results[name] = []
            return results

        for name, result in zip(source_names, task_results):
            if isinstance(result, Exception):
                logger.error(f"获取 {name} 失败: {result}")
                results[name] = []
            else:
                results[name] = result

        return results

    async def get_mixed_trending(self, limit: int = 30) -> List[TrendingTopic]:
        """混合所有来源获取精选话题"""
        all_topics = []

        results = await self.get_all_trending(limit=limit)

        for source_topics in results.values():
            all_topics.extend(source_topics)

        # 按热度排序
        all_topics.sort(key=lambda x: x.heat_index, reverse=True)

        # 重新编号
        for i, topic in enumerate(all_topics[:limit]):
            topic.rank = i + 1

        return all_topics[:limit]

    async def get_trending_by_keyword(
        self,
        keyword: str,
        limit: int = 10
    ) -> Dict[str, List[str]]:
        """根据关键词获取相关趋势"""
        results = {}

        # Google Trends 相关查询
        if self.google_adapter.initialized:
            results["related_queries"] = await self.google_adapter.get_related_queries(keyword)

        # Reddit 相关讨论
        reddit_topics = await self.reddit_adapter.get_trending_posts(
            [(keyword.lower().replace(" ", "_"), keyword)]
        )
        results["reddit_discussions"] = [t.title for t in reddit_topics]

        return results


# 全局单例
_adapter: Optional[UnifiedTrendingAdapter] = None


def get_unified_adapter() -> UnifiedTrendingAdapter:
    """获取统一适配器单例"""
    global _adapter
    if _adapter is None:
        _adapter = UnifiedTrendingAdapter()
    return _adapter


async def init_unified_adapter():
    """初始化统一适配器"""
    adapter = get_unified_adapter()
    await adapter.initialize()
    return adapter
