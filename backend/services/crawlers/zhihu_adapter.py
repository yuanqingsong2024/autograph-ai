"""
知乎热榜爬虫适配器
实现知乎热榜页面爬取、数据提取和动态内容处理
"""
import logging
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from datetime import datetime
import re
import json

from .base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
    ParseError,
    AntiCrawlerError,
    NetworkError
)
from .data_transformer import DataTransformer, DataValidator
from .image_extractor import ImageExtractor, extract_images_from_html

logger = logging.getLogger(__name__)


class ZhihuCrawlerAdapter(BaseCrawlerAdapter):
    """知乎热榜爬虫适配器"""
    
    def __init__(self, config: CrawlerConfig):
        """
        初始化知乎爬虫适配器
        
        Args:
            config: 爬虫配置
        """
        super().__init__(config)
        # 知乎热榜API（2026-12-03 实测可用，返回 JSON）
        self.api_url = "https://api.zhihu.com/topstory/hot-list"
        # 旧版 v3 feed 接口（2026-12-03 实测 401，作为备选）
        self.backup_api_url = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total"
        # 知乎热榜网页版（2026-12-03 实测 403 反爬，作为备选）
        self.web_url = "https://www.zhihu.com/hot"
        # 知乎问题基础URL
        self.question_base_url = "https://www.zhihu.com/question"
        # 图片提取器
        self._image_extractor = ImageExtractor(base_url="https://www.zhihu.com")
    
    def get_platform_name(self) -> str:
        """
        获取平台名称
        
        Returns:
            平台名称
        """
        return "zhihu"
    
    def supports_keyword_search(self) -> bool:
        """
        是否支持关键词搜索
        
        Returns:
            True - 知乎爬虫支持关键词搜索
        """
        return True
    
    async def fetch_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """
        获取知乎热榜数据（支持多数据源和降级策略）
        
        Args:
            count: 获取数量
            
        Returns:
            热榜数据列表
            
        Raises:
            NetworkError: 网络请求失败
            ParseError: 数据解析失败
            AntiCrawlerError: 反爬虫检测
        """
        if not self.config.enabled:
            logger.warning("知乎爬虫已禁用")
            return []
        
        # 记录实际命中的数据源标识（如 zhihu/topstory_hot_list）
        self._last_data_source = None

        # 检查缓存
        if self._cache:
            cache_key = f"zhihu_trending_{count}"
            cached = await self._cache.get(cache_key)
            if cached:
                logger.info(f"使用缓存的知乎热榜数据 (count={count})")
                # 契约字段：缓存命中时 fetched_at = 缓存写入时刻（真实抓取时刻），
                # 不能写当前时刻，否则把陈旧数据伪装成实时抓取（R1-1）。
                cached_at = self._cache.timestamps.get(cache_key)
                fetched_at = (
                    cached_at.isoformat() if cached_at else datetime.now().isoformat()
                )
                for it in cached:
                    it.setdefault("source", "zhihu/topstory_hot_list")
                    it.setdefault("fetched_at", fetched_at)
                return cached
        
        # 频率限制
        if self._rate_limiter:
            await self._rate_limiter.acquire()
        
        data = []

        # 策略顺序依据 2026-12-03 容器内实测（见 R1-report.md）：
        #   - api.zhihu.com/topstory/hot-list：HTTP 200，30 条真实热榜
        #   - www.zhihu.com/api/v3/feed/topstory/hot-lists/total：HTTP 401
        #   - 网页版 www.zhihu.com/hot：HTTP 403 (zse-ck 反爬)
        # 故 api.zhihu.com 为主路径，其余仅在主路径失效时兜底。

        # 策略1: api.zhihu.com 热榜接口（实测可用）
        try:
            data = await self._fetch_from_api(count)
            if data:
                self._last_data_source = "zhihu/topstory_hot_list"
                logger.info(f"api.zhihu.com 接口获取成功: {len(data)} 条")
        except Exception as e:
            logger.warning(f"api.zhihu.com 接口失败: {str(e)}")

        # 策略2: 旧版 v3 feed 接口（实测 401，作为备选）
        if not data:
            try:
                logger.warning("api.zhihu.com 失败，尝试 v3 feed 接口")
                data = await self._fetch_from_v3_feed(count)
                if data:
                    self._last_data_source = "zhihu/v3_feed"
                    logger.info(f"v3 feed 接口获取成功: {len(data)} 条")
            except Exception as e:
                logger.warning(f"v3 feed 接口失败: {str(e)}")

        # 策略3: 如果API失败，尝试网页版（实测 403 反爬，作为备选）
        if not data:
            try:
                logger.warning("API接口失败，尝试网页版")
                data = await self._fetch_from_web(count)
                if data:
                    self._last_data_source = "zhihu/web"
                    logger.info(f"网页版获取成功: {len(data)} 条")
            except Exception as e:
                logger.warning(f"网页版失败: {str(e)}")

        # 策略4: 如果都失败，使用降级数据（最后兜底）
        if not data:
            logger.warning("所有数据源失败，使用降级策略")
            data = self._get_fallback_data(count)
            self._last_data_source = "zhihu/fallback"
        
        if not data:
            raise ParseError("未能从知乎获取任何热榜数据")
        
        # 数据验证和转换
        validated_data = self._validate_and_transform(data)
        
        if not validated_data:
            validated_data = data  # 如果验证失败，直接使用原始数据
        
        logger.info(f"成功获取知乎热榜: {len(validated_data)} 条")
        
        # 缓存结果
        if self._cache and validated_data:
            await self._cache.set(cache_key, validated_data)
        
        return validated_data
    
    async def search_by_keywords(
        self,
        keywords: List[str],
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        根据关键词搜索知乎内容（使用统一的多级降级策略）
        
        策略顺序：
        1. 搜索 API（带增强请求头）
        2. 网页搜索（带增强请求头）
        3. 返回空列表（所有策略失败）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表，每个结果包含 title, content, source_url, 
            matched_keywords, relevance_score 等字段
        """
        import urllib.parse
        
        if not self.config.enabled:
            logger.warning("知乎爬虫已禁用")
            return []
        
        if not keywords:
            logger.warning("关键词列表为空，返回空结果")
            return []
        
        # 合并关键词为搜索查询
        query = " ".join(keywords)
        encoded_query = urllib.parse.quote(query)
        
        # 检查缓存
        if self._cache:
            cache_key = f"zhihu_search_{encoded_query}_{count}"
            cached = await self._cache.get(cache_key)
            if cached:
                logger.info(f"使用缓存的知乎搜索结果 (keywords={keywords})")
                return cached
        
        # 频率限制
        if self._rate_limiter:
            await self._rate_limiter.acquire()
        
        # 使用基类的统一降级策略
        results = await self.search_by_keywords_with_fallback(keywords, count)
        
        # 缓存结果
        if self._cache and results:
            await self._cache.set(cache_key, results)
        
        return results
    
    async def _search_from_api(
        self,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从搜索 API 获取结果（覆盖基类方法）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        import urllib.parse
        
        query = " ".join(keywords)
        encoded_query = urllib.parse.quote(query)
        
        return await self._search_from_search_api(query, encoded_query, keywords, count)
    
    async def _search_from_web(
        self,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从网页搜索获取结果（覆盖基类方法）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        import urllib.parse
        
        query = " ".join(keywords)
        encoded_query = urllib.parse.quote(query)
        
        results = await self._search_from_web_page(query, encoded_query, keywords, count)
        
        # 过滤结果，确保包含至少一个关键词
        if results:
            results = self._filter_by_keywords(results, keywords)
        
        return results
    
    async def _search_from_search_api(
        self,
        query: str,
        encoded_query: str,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从知乎搜索API获取结果
        
        Args:
            query: 原始搜索查询
            encoded_query: URL编码后的查询
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        # 知乎搜索API
        search_api_url = f"https://www.zhihu.com/api/v4/search_v3?t=general&q={encoded_query}&correction=1&offset=0&limit={count}"
        
        headers = {
            "User-Agent": self._get_random_user_agent(),
            "Referer": f"https://www.zhihu.com/search?type=content&q={encoded_query}",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "x-requested-with": "fetch",
        }
        
        response = await self._make_request(search_api_url, headers=headers, method="GET")
        
        try:
            data = json.loads(response)
            items = []
            
            search_results = data.get('data', [])
            for idx, result in enumerate(search_results):
                if len(items) >= count:
                    break
                
                item = self._parse_search_result(result, keywords, idx + 1)
                if item:
                    items.append(item)
            
            return items
        except json.JSONDecodeError:
            logger.warning("知乎搜索API返回非JSON数据")
            return []
    
    async def _search_from_web_page(
        self,
        query: str,
        encoded_query: str,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从知乎网页搜索获取结果
        
        Args:
            query: 原始搜索查询
            encoded_query: URL编码后的查询
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        search_url = f"https://www.zhihu.com/search?type=content&q={encoded_query}"
        
        headers = {
            "User-Agent": self._get_random_user_agent(),
            "Referer": "https://www.zhihu.com/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
        }
        
        html = await self._make_request(search_url, headers=headers, method="GET")
        
        return self._parse_search_page(html, keywords, count)
    
    def _parse_search_result(
        self,
        result: Dict[str, Any],
        keywords: List[str],
        rank: int
    ) -> Optional[Dict[str, Any]]:
        """
        解析单个搜索API结果
        
        Args:
            result: API返回的单个结果
            keywords: 关键词列表
            rank: 排名
            
        Returns:
            解析后的数据字典
        """
        try:
            result_type = result.get('type', '')
            obj = result.get('object', {}) or result.get('highlight', {})
            
            if not obj:
                return None
            
            # 提取标题和内容
            title = obj.get('title', '') or obj.get('question', {}).get('title', '')
            content = obj.get('excerpt', '') or obj.get('content', '') or title
            
            # 移除HTML标签
            title = re.sub(r'<[^>]+>', '', title)
            content = re.sub(r'<[^>]+>', '', content)
            
            if not title:
                return None
            
            # 构建源URL
            url_token = obj.get('url_token', '') or obj.get('id', '')
            question_id = obj.get('question', {}).get('id', '')
            
            if result_type == 'search_result' and question_id:
                source_url = f"https://www.zhihu.com/question/{question_id}"
            elif url_token:
                source_url = f"https://www.zhihu.com/question/{url_token}"
            else:
                source_url = f"https://www.zhihu.com/search?type=content&q={keywords[0]}"
            
            # 提取作者
            author = ''
            author_obj = obj.get('author', {})
            if author_obj:
                author = author_obj.get('name', '')
            
            # 计算匹配的关键词
            matched_keywords = self._get_matched_keywords(f"{title} {content}", keywords)
            
            # 计算相关性评分
            relevance_score = self._calculate_relevance_score(f"{title} {content}", keywords, matched_keywords)
            
            # 提取图片 - Requirements: 2.1, 2.2
            images = self._extract_images_from_result(obj, result)
            
            return {
                'id': rank,
                'title': title,
                'content': content,
                'source': 'zhihu',
                'source_type': 'crawler',
                'source_url': source_url,
                'rank': rank,
                'hot_value': None,
                'author': author,
                'keywords': self._extract_keywords(title),
                'matched_keywords': matched_keywords,
                'relevance_score': relevance_score,
                'images': images,
                'created_at': datetime.now().isoformat(),
                'collected_at': datetime.now().isoformat(),
                'metadata': {
                    'platform': 'zhihu',
                    'source': 'search_api',
                    'search_keywords': keywords,
                    'is_keyword_search': True,
                    'result_type': result_type,
                }
            }
        except Exception as e:
            logger.debug(f"解析搜索结果失败: {str(e)}")
            return None
    
    def _parse_search_page(
        self,
        html: str,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        解析知乎搜索结果页面
        
        Args:
            html: HTML内容
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            items = []
            
            # 检查是否被反爬虫拦截
            if "安全验证" in html or "captcha" in html.lower():
                raise AntiCrawlerError("检测到知乎安全验证页面")
            
            # 尝试从页面中提取JSON数据
            scripts = soup.find_all('script')
            for script in scripts:
                script_text = script.string
                if script_text and 'initialState' in script_text:
                    try:
                        json_match = re.search(
                            r'window\.initialState\s*=\s*({.*?});',
                            script_text,
                            re.DOTALL
                        )
                        if json_match:
                            json_str = json_match.group(1)
                            data = json.loads(json_str)
                            
                            # 从 initialState 中提取搜索结果
                            search_data = data.get('search', {})
                            results = search_data.get('results', [])
                            
                            for idx, result in enumerate(results[:count]):
                                item = self._parse_search_result(result, keywords, idx + 1)
                                if item:
                                    items.append(item)
                            
                            if items:
                                return items
                    except Exception as e:
                        logger.debug(f"从 initialState 提取搜索数据失败: {str(e)}")
                        continue
            
            # 如果无法从script提取，尝试解析HTML结构
            search_items = soup.select('.SearchResult-Card, .List-item, [class*="SearchResult"]')
            
            for idx, item_elem in enumerate(search_items[:count]):
                try:
                    item = self._parse_search_html_item(item_elem, keywords, idx + 1)
                    if item:
                        items.append(item)
                except Exception as e:
                    logger.debug(f"解析搜索HTML条目失败: {str(e)}")
                    continue
            
            return items
            
        except AntiCrawlerError:
            raise
        except Exception as e:
            logger.error(f"搜索页面解析失败: {str(e)}", exc_info=True)
            return []
    
    def _parse_search_html_item(
        self,
        item_elem,
        keywords: List[str],
        rank: int
    ) -> Optional[Dict[str, Any]]:
        """
        解析单个搜索HTML条目
        
        Args:
            item_elem: BeautifulSoup 元素
            keywords: 关键词列表
            rank: 排名
            
        Returns:
            搜索结果字典
        """
        try:
            # 提取标题
            title_elem = item_elem.select_one('h2, .ContentItem-title, [class*="title"]')
            if not title_elem:
                return None
            title = title_elem.get_text(strip=True)
            
            # 提取内容摘要
            content_elem = item_elem.select_one('.RichContent-inner, .content, [class*="excerpt"]')
            content = content_elem.get_text(strip=True) if content_elem else title
            
            # 提取链接
            link_elem = item_elem.select_one('a[href*="question"], a[href*="answer"]')
            source_url = ""
            if link_elem:
                href = link_elem.get('href', '')
                if href.startswith('/'):
                    source_url = f"https://www.zhihu.com{href}"
                elif href.startswith('http'):
                    source_url = href
            
            # 提取作者
            author_elem = item_elem.select_one('.AuthorInfo-name, [class*="author"]')
            author = author_elem.get_text(strip=True) if author_elem else ""
            
            # 计算匹配的关键词
            matched_keywords = self._get_matched_keywords(f"{title} {content}", keywords)
            
            # 计算相关性评分
            relevance_score = self._calculate_relevance_score(f"{title} {content}", keywords, matched_keywords)
            
            # 提取图片 - Requirements: 2.1, 2.2
            images = self._extract_images_from_element(item_elem)
            
            return {
                'id': rank,
                'title': title,
                'content': content,
                'source': 'zhihu',
                'source_type': 'crawler',
                'source_url': source_url,
                'rank': rank,
                'hot_value': None,
                'author': author,
                'keywords': self._extract_keywords(title),
                'matched_keywords': matched_keywords,
                'relevance_score': relevance_score,
                'images': images,
                'created_at': datetime.now().isoformat(),
                'collected_at': datetime.now().isoformat(),
                'metadata': {
                    'platform': 'zhihu',
                    'source': 'web_search',
                    'search_keywords': keywords,
                    'is_keyword_search': True,
                }
            }
        except Exception as e:
            logger.debug(f"解析搜索HTML条目失败: {str(e)}")
            return None
    
    def _get_matched_keywords(
        self,
        text: str,
        keywords: List[str]
    ) -> List[str]:
        """
        获取文本中匹配的关键词
        
        Args:
            text: 文本内容
            keywords: 关键词列表
            
        Returns:
            匹配的关键词列表
        """
        if not text or not keywords:
            return []
        
        text_lower = text.lower()
        matched = []
        
        for keyword in keywords:
            if keyword.lower() in text_lower:
                matched.append(keyword)
        
        return matched
    
    def _calculate_relevance_score(
        self,
        text: str,
        keywords: List[str],
        matched_keywords: List[str]
    ) -> float:
        """
        计算内容与关键词的相关性评分
        
        评分规则：
        - 基础分：匹配关键词数量 / 总关键词数量 (0-0.5)
        - 频率分：关键词出现频率加权 (0-0.3)
        - 位置分：关键词在标题/开头出现加分 (0-0.2)
        
        Args:
            text: 文本内容（标题+正文）
            keywords: 搜索关键词列表
            matched_keywords: 已匹配的关键词列表
            
        Returns:
            相关性评分 (0.0-1.0)
        """
        if not keywords or not text:
            return 0.0
        
        if not matched_keywords:
            return 0.0
        
        text_lower = text.lower()
        
        # 基础分：匹配关键词比例 (0-0.5)
        base_score = (len(matched_keywords) / len(keywords)) * 0.5
        
        # 频率分：关键词出现次数加权 (0-0.3)
        total_occurrences = 0
        for kw in matched_keywords:
            total_occurrences += text_lower.count(kw.lower())
        
        # 归一化频率分（最多10次出现得满分）
        frequency_score = min(total_occurrences / 10, 1.0) * 0.3
        
        # 位置分：关键词在开头100字符内出现 (0-0.2)
        position_score = 0.0
        first_100_chars = text_lower[:100]
        for kw in matched_keywords:
            if kw.lower() in first_100_chars:
                position_score = 0.2
                break
        
        total_score = base_score + frequency_score + position_score
        return round(min(total_score, 1.0), 2)
    
    def _filter_by_keywords(
        self,
        items: List[Dict[str, Any]],
        keywords: List[str]
    ) -> List[Dict[str, Any]]:
        """
        过滤结果，确保每个结果至少包含一个关键词
        
        Args:
            items: 搜索结果列表
            keywords: 关键词列表
            
        Returns:
            过滤后的结果列表
        """
        if not keywords:
            return items
        
        filtered = []
        keywords_lower = [k.lower() for k in keywords]
        
        for item in items:
            title = (item.get('title') or '').lower()
            content = (item.get('content') or '').lower()
            combined_text = f"{title} {content}"
            
            # 检查是否包含至少一个关键词
            if any(kw in combined_text for kw in keywords_lower):
                filtered.append(item)
        
        return filtered
    
    def _get_fallback_data(
        self, 
        count: int, 
        keywords: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        获取降级数据（当所有数据源都失败时）
        
        Args:
            count: 需要返回的数据数量
            keywords: 关键词列表（可选）
            
        Returns:
            降级数据列表。如果提供了关键词，返回空列表而非通用话题；
            如果没有关键词，返回通用热门话题作为降级数据。
            
        Note:
            当用户进行关键词搜索时，返回无关的通用话题会造成混淆，
            因此有关键词时返回空列表，让用户知道搜索无结果。
        """
        # 如果提供了关键词，不返回无关的通用话题
        # 这符合 Requirements 2.1, 2.2 的要求
        if keywords and len(keywords) > 0:
            logger.info(f"关键词搜索降级：有关键词 {keywords}，返回空列表而非通用话题")
            return []
        
        # 无关键词时返回通用热门话题作为降级数据
        fallback_topics = [
            "如何看待当前的社会热点问题",
            "有哪些值得推荐的好书",
            "程序员如何提升自己的技术能力",
            "如何保持健康的生活方式",
            "有哪些实用的学习方法",
            "如何提高工作效率",
            "有哪些值得一去的旅游目的地",
            "如何理财投资",
            "有哪些好用的效率工具",
            "如何培养良好的阅读习惯",
        ]
        
        fallback_reason = "所有数据源（API接口、网页版）均不可用"
        
        items = []
        fetched_at = datetime.now().isoformat()
        for i, topic in enumerate(fallback_topics[:count], 1):
            items.append({
                'id': i,
                'title': topic,
                'content': topic,
                'source': 'zhihu/fallback',
                'source_type': 'crawler',
                'source_url': f"https://www.zhihu.com/search?type=content&q={topic}",
                'rank': i,
                'hot_value': None,
                'author': None,
                'keywords': self._extract_keywords(topic),
                'images': [],
                'created_at': fetched_at,
                'collected_at': fetched_at,
                'fetched_at': fetched_at,
                'metadata': {
                    'platform': 'zhihu',
                    'source': 'zhihu/fallback',
                    'is_fallback': True,
                    'fallback_reason': fallback_reason
                }
            })
        
        logger.info(f"使用降级数据：返回 {len(items)} 条通用热门话题")
        return items
    
    async def _fetch_from_v3_feed(self, count: int) -> List[Dict[str, Any]]:
        """从旧版 v3 feed 接口获取数据（2026-12-03 实测 401，保留为备选）"""
        try:
            headers = {
                "User-Agent": self._get_random_user_agent(),
                "Referer": "https://www.zhihu.com/hot",
                "Accept": "application/json, text/plain, */*",
                "x-requested-with": "fetch",
            }
            params = {"limit": count, "desktop": "true"}
            response_text = await self._make_request(
                self.backup_api_url,  # v3 feed hot-lists/total
                headers=headers,
                params=params,
                method="GET",
            )
            return self._parse_api_response(response_text, count)
        except Exception as e:
            logger.warning(f"v3 feed 接口请求失败: {str(e)}")
            return []

    async def _fetch_from_api(self, count: int) -> List[Dict[str, Any]]:
        """
        从 api.zhihu.com 热榜接口获取数据（2026-12-03 实测可用）

        Args:
            count: 获取数量

        Returns:
            热榜数据列表
        """
        try:
            # 构建请求头
            # 注意：_make_request 走 aiohttp，运行环境无 Brotli 解码库，
            # 若声明 Accept-Encoding: br 会导致服务端返回 br 而无法解码 (400)。
            # 故仅声明 gzip/deflate。
            headers = {
                "User-Agent": self._get_random_user_agent(),
                "Referer": "https://www.zhihu.com/hot",
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate",
                "Connection": "keep-alive",
                "x-requested-with": "fetch",
            }

            # 构建请求参数
            params = {
                "limit": count,
                "desktop": "true",
            }

            # 发起请求
            logger.info(f"开始爬取知乎热榜API: {self.api_url}")
            response_text = await self._make_request(
                self.api_url,
                headers=headers,
                params=params,
                method="GET"
            )
            
            # 解析JSON
            data = self._parse_api_response(response_text, count)
            return data
            
        except Exception as e:
            logger.warning(f"API接口请求失败: {str(e)}")
            return []
    
    async def _fetch_from_web(self, count: int) -> List[Dict[str, Any]]:
        """
        从网页版获取数据（备用方案）
        
        Args:
            count: 获取数量
            
        Returns:
            热榜数据列表
        """
        try:
            # 构建请求头
            headers = {
                "User-Agent": self._get_random_user_agent(),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
            
            # 发起请求
            logger.info(f"开始爬取知乎热榜网页: {self.web_url}")
            html = await self._make_request(
                self.web_url,
                headers=headers,
                method="GET"
            )
            
            # 解析HTML
            data = self._parse_html(html, count)
            return data
            
        except Exception as e:
            logger.warning(f"网页版请求失败: {str(e)}")
            return []

    
    def _parse_api_response(
        self,
        response_text: str,
        count: int
    ) -> List[Dict[str, Any]]:
        """
        解析API响应数据
        
        Args:
            response_text: API响应文本
            count: 提取数量
            
        Returns:
            热榜数据列表
            
        Raises:
            ParseError: 解析失败
        """
        try:
            # 解析JSON
            response_data = json.loads(response_text)
            
            # 检查响应格式
            if not isinstance(response_data, dict):
                raise ParseError("API响应格式错误：不是字典类型")
            
            # 获取数据列表
            data_list = response_data.get('data', [])
            if not data_list:
                logger.warning("API响应中没有数据")
                return []
            
            items = []
            for idx, item_data in enumerate(data_list[:count]):
                try:
                    item = self._parse_api_item(item_data, idx + 1)
                    if item:
                        items.append(item)
                except Exception as e:
                    logger.warning(f"解析第 {idx + 1} 条热榜失败: {str(e)}")
                    continue
            
            return items
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {str(e)}")
            raise ParseError(f"JSON解析失败: {str(e)}")
        except Exception as e:
            logger.error(f"API响应解析失败: {str(e)}", exc_info=True)
            raise ParseError(f"API响应解析失败: {str(e)}")
    
    def _parse_api_item(
        self,
        item_data: Dict[str, Any],
        rank: int
    ) -> Dict[str, Any]:
        """
        解析单个API数据项
        
        Args:
            item_data: API数据项
            rank: 排名
            
        Returns:
            热榜数据字典
        """
        try:
            # 获取目标对象（问题、文章等）
            target = item_data.get('target', {})
            
            # 提取标题
            title = target.get('title', '')
            if not title:
                # 有些可能在 card 中
                card = item_data.get('card', {})
                title = card.get('title', '')
            
            # 提取问题ID和URL
            question_id = target.get('id', 0)
            question_type = target.get('type', 'question')
            
            # 构建URL
            if question_type == 'question':
                url = f"{self.question_base_url}/{question_id}"
            else:
                # 其他类型使用通用链接
                url = target.get('url', f"https://www.zhihu.com/question/{question_id}")
            
            # 提取摘要/问题描述
            excerpt = target.get('excerpt', '')
            if not excerpt:
                excerpt = target.get('description', '')
            
            # 提取热度值
            hot_value = None
            detail_text = item_data.get('detail_text', '')
            if detail_text:
                # 从 "xxx 万热度" 中提取数字
                hot_match = re.search(r'([\d.]+)\s*万', detail_text)
                if hot_match:
                    hot_value = int(float(hot_match.group(1)) * 10000)
                else:
                    hot_match = re.search(r'(\d+)', detail_text)
                    if hot_match:
                        hot_value = int(hot_match.group(1))
            
            # 提取回答数
            answer_count = target.get('answer_count', 0)
            
            # 提取作者信息
            author = None
            author_obj = target.get('author')
            if author_obj and isinstance(author_obj, dict):
                author = author_obj.get('name', '')
            
            # 提取图片 - Requirements: 2.1, 2.2
            images = self._extract_images_from_api_item(target, item_data)
            
            fetched_at = datetime.now().isoformat()
            # 构建数据项
            item = {
                'id': rank,
                'title': title,
                'content': excerpt or title,  # 使用摘要作为内容，如果没有则使用标题
                'source': 'zhihu/topstory_hot_list',
                'source_type': 'crawler',
                'source_url': url,
                'rank': rank,
                'hot_value': hot_value,
                'author': author,
                'keywords': self._extract_keywords(title),
                'images': images,
                'created_at': fetched_at,
                'collected_at': fetched_at,
                'fetched_at': fetched_at,
                'metadata': {
                    'question_id': question_id,
                    'question_type': question_type,
                    'answer_count': answer_count,
                    'excerpt': excerpt,
                    'detail_text': detail_text,
                    'platform': 'zhihu',
                    'source': 'zhihu/topstory_hot_list',
                    # 热度口径：api.zhihu.com 的 detail_text 形如「542 万热度」，
                    # hot_value = 万数 * 10000，是**平台热度原值**（一位小数精度，
                    # 恒为 10000 的整数倍），不是本系统换算或硬凑。
                    'hot_value_semantics': 'platform_raw_wan',
                    'hot_value_display': detail_text,
                }
            }
            
            return item
            
        except Exception as e:
            logger.debug(f"解析API数据项失败: {str(e)}")
            return None
    
    def _parse_html(self, html: str, count: int) -> List[Dict[str, Any]]:
        """
        解析HTML提取热榜数据（备用方案）
        
        Args:
            html: HTML内容
            count: 提取数量
            
        Returns:
            热榜数据列表
            
        Raises:
            ParseError: 解析失败
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            items = []
            
            # 检查是否被反爬虫拦截
            if "安全验证" in html or "captcha" in html.lower():
                raise AntiCrawlerError("检测到知乎安全验证页面")
            
            # 知乎热榜通常在页面中嵌入了JSON数据
            # 尝试从 script 标签中提取数据
            scripts = soup.find_all('script')
            for script in scripts:
                script_text = script.string
                if script_text and 'initialState' in script_text:
                    # 尝试提取JSON数据
                    try:
                        # 查找 JSON 数据
                        json_match = re.search(
                            r'window\.initialState\s*=\s*({.*?});',
                            script_text,
                            re.DOTALL
                        )
                        if json_match:
                            json_str = json_match.group(1)
                            data = json.loads(json_str)
                            
                            # 从 initialState 中提取热榜数据
                            items = self._extract_from_initial_state(data, count)
                            if items:
                                return items
                    except Exception as e:
                        logger.debug(f"从 initialState 提取数据失败: {str(e)}")
                        continue
            
            # 如果无法从 script 提取，尝试解析 HTML 结构
            logger.warning("无法从 script 提取数据，尝试解析 HTML 结构")
            items = self._parse_html_structure(soup, count)
            
            return items
            
        except AntiCrawlerError:
            raise
        except Exception as e:
            logger.error(f"HTML解析失败: {str(e)}", exc_info=True)
            raise ParseError(f"HTML解析失败: {str(e)}")
    
    def _extract_from_initial_state(
        self,
        data: Dict[str, Any],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从 initialState 数据中提取热榜
        
        Args:
            data: initialState 数据
            count: 提取数量
            
        Returns:
            热榜数据列表
        """
        try:
            items = []
            
            # 知乎的数据结构可能在 topstory.hotList 中
            topstory = data.get('topstory', {})
            hot_list = topstory.get('hotList', [])
            
            for idx, item_data in enumerate(hot_list[:count]):
                try:
                    item = self._parse_api_item(item_data, idx + 1)
                    if item:
                        items.append(item)
                except Exception as e:
                    logger.debug(f"解析 initialState 数据项失败: {str(e)}")
                    continue
            
            return items
            
        except Exception as e:
            logger.debug(f"从 initialState 提取失败: {str(e)}")
            return []
    
    def _parse_html_structure(
        self,
        soup: BeautifulSoup,
        count: int
    ) -> List[Dict[str, Any]]:
        """
        解析HTML结构提取热榜（最后的备用方案）
        
        Args:
            soup: BeautifulSoup 对象
            count: 提取数量
            
        Returns:
            热榜数据列表
        """
        try:
            items = []
            
            # 查找热榜列表容器
            # 知乎热榜可能在不同的容器中，尝试多种选择器
            selectors = [
                '.HotList-list',
                '.TopstoryItem',
                '[class*="HotItem"]',
            ]
            
            hot_items = []
            for selector in selectors:
                hot_items = soup.select(selector)
                if hot_items:
                    logger.debug(f"使用选择器 {selector} 找到 {len(hot_items)} 个热榜条目")
                    break
            
            if not hot_items:
                logger.warning("未找到热榜列表容器")
                return []
            
            # 遍历每个热榜条目
            for idx, item_elem in enumerate(hot_items[:count]):
                try:
                    item = self._parse_html_item(item_elem, idx + 1)
                    if item:
                        items.append(item)
                except Exception as e:
                    logger.warning(f"解析第 {idx + 1} 条热榜失败: {str(e)}")
                    continue
            
            return items
            
        except Exception as e:
            logger.error(f"HTML结构解析失败: {str(e)}")
            return []
    
    def _parse_html_item(
        self,
        item_elem,
        rank: int
    ) -> Dict[str, Any]:
        """
        解析单个HTML热榜条目
        
        Args:
            item_elem: BeautifulSoup 元素
            rank: 排名
            
        Returns:
            热榜数据字典
        """
        try:
            # 提取标题
            title_elem = item_elem.select_one('.HotItem-title, [class*="title"]')
            if not title_elem:
                return None
            title = title_elem.get_text(strip=True)
            
            # 提取链接
            link_elem = item_elem.select_one('a[href*="question"]')
            if link_elem:
                href = link_elem.get('href', '')
                if href.startswith('/'):
                    url = f"https://www.zhihu.com{href}"
                else:
                    url = href
            else:
                url = ""
            
            # 提取摘要
            excerpt_elem = item_elem.select_one('.HotItem-excerpt, [class*="excerpt"]')
            excerpt = excerpt_elem.get_text(strip=True) if excerpt_elem else ""
            
            # 提取热度
            hot_elem = item_elem.select_one('.HotItem-metrics, [class*="metrics"]')
            hot_value = None
            if hot_elem:
                hot_text = hot_elem.get_text(strip=True)
                hot_match = re.search(r'([\d.]+)\s*万', hot_text)
                if hot_match:
                    hot_value = int(float(hot_match.group(1)) * 10000)
            
            # 构建数据项
            item = {
                'id': rank,
                'title': title,
                'content': excerpt or title,
                'source': 'zhihu',
                'source_type': 'crawler',
                'source_url': url,
                'rank': rank,
                'hot_value': hot_value,
                'author': None,
                'keywords': self._extract_keywords(title),
                'images': [],
                'created_at': datetime.now().isoformat(),
                'collected_at': datetime.now().isoformat(),
                'metadata': {
                    'excerpt': excerpt,
                    'platform': 'zhihu',
                }
            }
            
            return item
            
        except Exception as e:
            logger.debug(f"解析HTML条目失败: {str(e)}")
            return None
    
    def _extract_images_from_result(
        self,
        obj: Dict[str, Any],
        result: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        从搜索API结果中提取图片
        
        Args:
            obj: 结果对象
            result: 完整结果数据
            
        Returns:
            图片信息列表
        """
        images = []
        seen_urls = set()
        
        try:
            # 1. 从thumbnail字段提取
            thumbnail = obj.get('thumbnail', '')
            if thumbnail and thumbnail not in seen_urls:
                seen_urls.add(thumbnail)
                images.append({
                    'url': thumbnail,
                    'alt': None,
                    'width': None,
                    'height': None
                })
            
            # 2. 从image_url字段提取
            image_url = obj.get('image_url', '')
            if image_url and image_url not in seen_urls:
                seen_urls.add(image_url)
                images.append({
                    'url': image_url,
                    'alt': None,
                    'width': None,
                    'height': None
                })
            
            # 3. 从content字段提取HTML中的图片
            content = obj.get('content', '') or obj.get('excerpt', '')
            if content:
                html_images = self._image_extractor.extract_to_dict_list(
                    content,
                    base_url="https://www.zhihu.com"
                )
                for img in html_images:
                    if img['url'] not in seen_urls:
                        seen_urls.add(img['url'])
                        images.append(img)
            
        except Exception as e:
            logger.debug(f"提取知乎搜索结果图片失败: {str(e)}")
        
        return images
    
    def _extract_images_from_element(self, element) -> List[Dict[str, Any]]:
        """
        从BeautifulSoup元素中提取图片
        
        Args:
            element: BeautifulSoup元素
            
        Returns:
            图片信息列表
        """
        images = []
        
        try:
            # 将元素转换为HTML字符串
            element_html = str(element)
            
            # 使用图片提取器提取
            images = self._image_extractor.extract_to_dict_list(
                element_html,
                base_url="https://www.zhihu.com"
            )
            
        except Exception as e:
            logger.debug(f"从元素提取图片失败: {str(e)}")
        
        return images
    
    def _extract_images_from_api_item(
        self,
        target: Dict[str, Any],
        item_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        从API数据项中提取图片
        
        Args:
            target: 目标对象
            item_data: 完整数据项
            
        Returns:
            图片信息列表
        """
        images = []
        seen_urls = set()
        
        try:
            # 1. 从image_url字段提取
            image_url = target.get('image_url', '')
            if image_url and image_url not in seen_urls:
                seen_urls.add(image_url)
                images.append({
                    'url': image_url,
                    'alt': None,
                    'width': None,
                    'height': None
                })
            
            # 2. 从thumbnail字段提取
            thumbnail = target.get('thumbnail', '')
            if thumbnail and thumbnail not in seen_urls:
                seen_urls.add(thumbnail)
                images.append({
                    'url': thumbnail,
                    'alt': None,
                    'width': None,
                    'height': None
                })
            
            # 3. 从excerpt/description中提取HTML图片
            for field in ['excerpt', 'description', 'content']:
                content = target.get(field, '')
                if content:
                    html_images = self._image_extractor.extract_to_dict_list(
                        content,
                        base_url="https://www.zhihu.com"
                    )
                    for img in html_images:
                        if img['url'] not in seen_urls:
                            seen_urls.add(img['url'])
                            images.append(img)
            
        except Exception as e:
            logger.debug(f"提取知乎API图片失败: {str(e)}")
        
        return images
    
    def _extract_keywords(self, title: str) -> List[str]:
        """
        从标题中提取关键词
        
        Args:
            title: 标题文本
            
        Returns:
            关键词列表
        """
        # 简单的关键词提取：去除标点符号，按空格分词
        keywords = []
        
        # 移除常见标点符号（使用Unicode转义避免语法警告）
        cleaned = re.sub(r'[，。！？、；：\u201c\u201d\u2018\u2019（）《》【】\s]+', ' ', title)
        
        # 分词（简单按空格分）
        words = cleaned.split()
        
        # 过滤短词和数字
        keywords = [
            word for word in words
            if len(word) > 1 and not word.isdigit()
        ]
        
        return keywords[:5]  # 最多返回5个关键词
    
    def _validate_and_transform(
        self,
        raw_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        验证和转换数据
        
        Args:
            raw_data: 原始数据列表
            
        Returns:
            验证后的数据列表
        """
        # 转换为 CollectedItem
        items = DataTransformer.transform_batch(
            raw_data,
            source='zhihu',
            source_type='crawler'
        )
        
        # 去重
        items = DataTransformer.deduplicate(items)
        
        # 数据质量验证
        # R1-2: 权威榜单路径（is_trending_list=True）不做「标题/内容过短」扣分，
        # 知乎热榜同样存在短标题条目，不得因标题短而丢条。
        valid_items, invalid_reports = DataValidator.validate_batch(
            items,
            min_quality_score=0.6,  # 知乎热榜质量阈值
            is_trending_list=True,
        )
        
        # 记录无效数据
        if invalid_reports:
            logger.warning(
                f"发现 {len(invalid_reports)} 条低质量数据: "
                f"{[r['issues'] for r in invalid_reports[:3]]}"
            )

        # 转换回字典格式
        result = DataTransformer.to_dict_list(valid_items)

        # R1-2: 榜单对外 rank 必须严格 1..N 连续唯一单调。上游按返回顺序预分配
        # rank，经质量校验剔除后会中途跳号，故在返回前按最终顺序重编号；
        # 平台原始 rank 仅作参考字段保留。
        result = DataTransformer.renumber_trending_ranks(result)

        # R1-1 契约字段回注：CollectedItem.to_dict() 不含 fetched_at，
        # 故在此按条回注 source / fetched_at，保证每条返回带来源与抓取时刻。
        result = self._stamp_contract_fields(result)
        return result

    def _stamp_contract_fields(
        self, items: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """给每条结果补 source / fetched_at 契约字段。"""
        now = datetime.now().isoformat()
        for it in items:
            if not isinstance(it, dict):
                continue
            it.setdefault("fetched_at", now)
            source = it.get("source")
            if not source or source == "zhihu":
                it["source"] = self._last_data_source or "zhihu/topstory_hot_list"
        return items
