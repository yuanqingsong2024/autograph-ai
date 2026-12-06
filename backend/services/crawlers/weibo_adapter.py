"""
微博热搜爬虫适配器
实现微博热搜页面爬取、数据提取和反爬虫处理
支持多种数据源和降级策略
"""
import logging
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from datetime import datetime
import re
import json
import asyncio
import random

from .base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
    ParseError,
    AntiCrawlerError,
    NetworkError
)
from .data_transformer import DataTransformer, DataValidator
from .crawler_logger import get_crawler_logger
from .health_monitor import get_health_monitor
from .batch_processor import HTMLBatchParser, MemoryOptimizer
from .image_extractor import ImageExtractor, extract_images_from_html

logger = logging.getLogger(__name__)


class WeiboCrawlerAdapter(BaseCrawlerAdapter):
    """微博热搜爬虫适配器 - 支持多数据源和降级策略"""
    
    # 移动端 User-Agent 池
    MOBILE_USER_AGENTS = [
        "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 13; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    ]
    
    def __init__(self, config: CrawlerConfig):
        """
        初始化微博爬虫适配器
        
        Args:
            config: 爬虫配置
        """
        super().__init__(config)
        self.base_url = "https://s.weibo.com/top/summary"
        self.search_base_url = "https://s.weibo.com"
        # 移动端热搜页面（更容易爬取）
        self.mobile_url = "https://m.weibo.cn/api/container/getIndex?containerid=106003type%3D25%26t%3D3%26disable_hot%3D1%26filter_type%3Drealtimehot"
        # 备用API
        self.backup_api_url = "https://weibo.com/ajax/statuses/hot_band"
        self._crawler_logger = get_crawler_logger("weibo")
        self._health_monitor = get_health_monitor("weibo")
        self._batch_parser = HTMLBatchParser(batch_size=20)
        self._image_extractor = ImageExtractor(base_url="https://weibo.com")
        # 反爬虫计数器
        self._anti_crawler_count = 0
        self._last_success_time = None
    
    def get_platform_name(self) -> str:
        """
        获取平台名称
        
        Returns:
            平台名称
        """
        return "weibo"
    
    def supports_keyword_search(self) -> bool:
        """
        是否支持关键词搜索
        
        Returns:
            True - 微博爬虫支持关键词搜索
        """
        return True
    
    async def search_by_keywords(
        self,
        keywords: List[str],
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        根据关键词搜索微博内容（使用多级降级策略）
        
        策略顺序：
        1. 网页搜索（带增强请求头）
        2. 移动端搜索 API
        3. 热搜数据 + 关键词过滤（最终降级）
        4. 返回空列表（所有策略失败）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表，每个结果包含 title, content, source_url 等字段
        """
        import time
        import urllib.parse
        start_time = time.time()
        
        if not self.config.enabled:
            logger.warning("微博爬虫已禁用")
            return []
        
        if not keywords:
            logger.warning("关键词列表为空，返回空结果")
            return []
        
        # 合并关键词为搜索查询
        query = " ".join(keywords)
        encoded_query = urllib.parse.quote(query)
        
        # 记录开始搜索
        self._crawler_logger.log_fetch_start(count, {"keywords": keywords, "query": query})
        
        # 检查缓存
        cache_key = None
        if self._cache:
            cache_key = f"weibo_search_{encoded_query}_{count}"
            cached = await self._cache.get(cache_key)
            if cached:
                self._crawler_logger.log_cache_hit(cache_key)
                logger.info(f"使用缓存的微博搜索结果 (keywords={keywords})")
                return cached
            else:
                self._crawler_logger.log_cache_miss(cache_key)
        
        # 频率限制
        if self._rate_limiter:
            await self._rate_limiter.acquire()
        
        # 使用基类的统一降级策略
        results = await self.search_by_keywords_with_fallback(keywords, count)
        
        # 如果搜索策略都失败，尝试从热搜中过滤
        if not results:
            logger.info(f"搜索策略失败，尝试从热搜数据中过滤关键词: {keywords}")
            results = await self._search_from_trending_fallback(keywords, count)
        
        # 缓存结果
        if self._cache and results and cache_key:
            await self._cache.set(cache_key, results)
        
        # 记录搜索成功
        duration = time.time() - start_time
        self._crawler_logger.log_fetch_success(
            len(results),
            duration,
            {"keywords": keywords, "valid_count": len(results)}
        )
        
        return results
    
    async def _search_from_trending_fallback(
        self,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从热搜数据中过滤包含关键词的内容（最终降级策略）
        
        当搜索 API 被反爬虫拦截时，尝试获取热搜数据并过滤出包含关键词的内容。
        
        重要：如果过滤后无结果，返回空列表而非原始热搜数据。
        这确保用户不会收到与关键词无关的内容。
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            过滤后的结果列表。如果没有匹配的内容，返回空列表。
            
        Requirements:
            - 1.3: 过滤后的每一项都包含至少一个关键词
            - 1.4: 无匹配结果时返回空列表
        """
        try:
            logger.info(f"开始热搜降级过滤，关键词: {keywords}, 请求数量: {count}")
            
            # 获取热搜数据（通常更容易获取）
            trending_data = await self.fetch_trending(count=50)
            
            if not trending_data:
                logger.warning("热搜数据获取失败，无法进行降级过滤，返回空列表")
                return []
            
            logger.info(f"获取到 {len(trending_data)} 条热搜数据，开始过滤")
            
            # 过滤包含关键词的内容
            filtered_results = []
            keywords_lower = [k.lower() for k in keywords]
            
            for item in trending_data:
                title = (item.get('title') or '').lower()
                content = (item.get('content') or '').lower()
                combined_text = f"{title} {content}"
                
                # 检查是否包含任意关键词
                if any(kw in combined_text for kw in keywords_lower):
                    # 计算匹配的关键词
                    matched_keywords = self._get_matched_keywords(combined_text, keywords)
                    relevance_score = self._calculate_relevance_score(
                        combined_text, keywords, matched_keywords
                    )
                    
                    # 更新元数据
                    item['matched_keywords'] = matched_keywords
                    item['relevance_score'] = relevance_score
                    item['metadata'] = item.get('metadata', {})
                    item['metadata']['source'] = 'trending_fallback'
                    item['metadata']['is_keyword_search'] = True
                    item['metadata']['search_keywords'] = keywords
                    item['metadata']['fallback_reason'] = '搜索API被反爬虫拦截，使用热搜过滤'
                    
                    filtered_results.append(item)
                    logger.debug(f"匹配到内容: '{item.get('title', '')[:30]}...', 匹配关键词: {matched_keywords}")
                    
                    if len(filtered_results) >= count:
                        break
            
            # 记录过滤结果
            if filtered_results:
                logger.info(
                    f"热搜降级过滤成功: 从 {len(trending_data)} 条热搜中"
                    f"找到 {len(filtered_results)} 条匹配 {keywords} 的内容"
                )
            else:
                # 重要：无匹配结果时返回空列表，而非原始热搜数据
                # 这符合 Requirements 1.4 的要求
                logger.info(
                    f"热搜降级过滤完成: 从 {len(trending_data)} 条热搜中"
                    f"未找到匹配 {keywords} 的内容，返回空列表"
                )
            
            return filtered_results
            
        except Exception as e:
            logger.warning(f"热搜降级过滤失败: {str(e)}，返回空列表")
            return []
    
    async def _search_from_api(
        self,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从搜索 API 获取结果（覆盖基类方法）
        微博使用网页搜索作为主要策略
        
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
    
    async def _search_from_web(
        self,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从移动端搜索获取结果（覆盖基类方法）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        query = " ".join(keywords)
        
        results = await self._search_from_mobile(query, keywords, count)
        
        # 过滤结果，确保包含至少一个关键词
        if results:
            results = self._filter_by_keywords(results, keywords)
        
        return results
    
    async def _search_from_web_page(
        self,
        query: str,
        encoded_query: str,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从微博网页搜索获取结果
        
        Args:
            query: 原始搜索查询
            encoded_query: URL编码后的查询
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        # 尝试多种搜索URL格式
        search_urls = [
            f"https://s.weibo.com/weibo?q={encoded_query}",
            f"https://s.weibo.com/weibo?q={encoded_query}&typeall=1&suball=1&timescope=custom:2024-01-01-0:2025-12-31-0&Refer=g",
            f"https://s.weibo.com/realtime?q={encoded_query}&rd=realtime&tw=realtime&Refer=weibo_realtime",
        ]
        
        # 增强的请求头，模拟真实浏览器
        headers = {
            "User-Agent": self._get_random_user_agent(),
            "Referer": "https://s.weibo.com/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
            "sec-ch-ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
        }
        
        html = None
        last_error = None
        
        for search_url in search_urls:
            try:
                # 添加随机延迟
                await asyncio.sleep(random.uniform(2.0, 4.0))
                html = await self._make_request(search_url, headers=headers, method="GET")
                if html and "安全验证" not in html and len(html) > 1000:
                    break
            except Exception as e:
                last_error = e
                logger.debug(f"网页搜索URL失败: {search_url}, 错误: {str(e)}")
                continue
        
        if not html:
            if last_error:
                raise last_error
            return []
        
        return self._parse_search_results(html, keywords, count, search_urls[0])
    
    async def _search_from_mobile(
        self,
        query: str,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从微博移动端搜索获取结果
        
        Args:
            query: 搜索查询
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        import urllib.parse
        encoded_query = urllib.parse.quote(query)
        
        # 使用更稳定的移动端搜索URL格式
        # 尝试多种API端点
        mobile_search_urls = [
            # 综合搜索
            f"https://m.weibo.cn/api/container/getIndex?containerid=100103type%3D1%26q%3D{encoded_query}&page_type=searchall",
            # 实时搜索
            f"https://m.weibo.cn/api/container/getIndex?containerid=100103type%3D61%26q%3D{encoded_query}&page_type=searchall",
            # 热门搜索
            f"https://m.weibo.cn/api/container/getIndex?containerid=100103type%3D60%26q%3D{encoded_query}&page_type=searchall",
        ]
        
        # 更真实的移动端请求头
        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh-Hans;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": "https://m.weibo.cn/search?containerid=100103type%3D1%26q%3D" + encoded_query,
            "X-Requested-With": "XMLHttpRequest",
            "MWeibo-Pwa": "1",
        }
        
        response = None
        last_error = None
        
        # 尝试多个API端点
        for mobile_search_url in mobile_search_urls:
            try:
                # 添加额外延迟避免触发反爬
                await asyncio.sleep(random.uniform(1.5, 3.0))
                response = await self._make_request(mobile_search_url, headers=headers, method="GET")
                if response:
                    break
            except Exception as e:
                last_error = e
                logger.debug(f"移动端API端点失败: {mobile_search_url}, 错误: {str(e)}")
                continue
        
        if not response:
            if last_error:
                raise last_error
            return []
        
        try:
            data = json.loads(response)
            items = []
            
            cards = data.get('data', {}).get('cards', [])
            for card in cards:
                # 处理不同类型的卡片
                if card.get('card_type') == 9:
                    # 单条微博
                    mblog = card.get('mblog', {})
                    if mblog:
                        item = self._parse_mobile_mblog(mblog, keywords, len(items) + 1)
                        if item:
                            items.append(item)
                elif card.get('card_group'):
                    # 微博组
                    for sub_card in card.get('card_group', []):
                        if sub_card.get('card_type') == 9:
                            mblog = sub_card.get('mblog', {})
                            if mblog:
                                item = self._parse_mobile_mblog(mblog, keywords, len(items) + 1)
                                if item:
                                    items.append(item)
                        
                        if len(items) >= count:
                            break
                
                if len(items) >= count:
                    break
            
            return items
        except json.JSONDecodeError:
            logger.warning("移动端搜索API返回非JSON数据")
            return []
    
    def _parse_mobile_mblog(
        self,
        mblog: Dict[str, Any],
        keywords: List[str],
        rank: int
    ) -> Optional[Dict[str, Any]]:
        """
        解析移动端微博数据
        
        Args:
            mblog: 微博数据
            keywords: 关键词列表
            rank: 排名
            
        Returns:
            解析后的数据字典
        """
        try:
            # 提取文本内容
            text = mblog.get('text', '')
            # 移除HTML标签
            clean_text = re.sub(r'<[^>]+>', '', text)
            
            # 提取用户信息
            user = mblog.get('user', {})
            author = user.get('screen_name', '')
            
            # 构建源URL
            mid = mblog.get('mid', '') or mblog.get('id', '')
            uid = user.get('id', '')
            source_url = f"https://weibo.com/{uid}/{mid}" if uid and mid else ""
            
            # 计算匹配的关键词
            matched_keywords = self._get_matched_keywords(clean_text, keywords)
            
            # 计算相关性评分 - Requirements: 3.2
            relevance_score = self._calculate_relevance_score(clean_text, keywords, matched_keywords)
            
            # 提取图片 - Requirements: 2.1, 2.2
            images = self._extract_images_from_mblog(mblog, text)
            
            return {
                'id': rank,
                'title': clean_text[:50] + ('...' if len(clean_text) > 50 else ''),
                'content': clean_text,
                'source': 'weibo',
                'source_type': 'crawler',
                'source_url': source_url,
                'rank': rank,
                'hot_value': mblog.get('reposts_count', 0) + mblog.get('comments_count', 0),
                'author': author,
                'keywords': self._extract_keywords(clean_text),
                'matched_keywords': matched_keywords,
                'relevance_score': relevance_score,
                'images': images,
                'created_at': mblog.get('created_at', datetime.now().isoformat()),
                'collected_at': datetime.now().isoformat(),
                'metadata': {
                    'platform': 'weibo',
                    'source': 'mobile_search',
                    'search_keywords': keywords,
                    'is_keyword_search': True,
                    'reposts_count': mblog.get('reposts_count', 0),
                    'comments_count': mblog.get('comments_count', 0),
                    'attitudes_count': mblog.get('attitudes_count', 0),
                }
            }
        except Exception as e:
            logger.debug(f"解析移动端微博失败: {str(e)}")
            return None
    
    def _parse_search_results(
        self,
        html: str,
        keywords: List[str],
        count: int,
        search_url: str
    ) -> List[Dict[str, Any]]:
        """
        解析微博搜索结果页面
        
        Args:
            html: HTML内容
            keywords: 关键词列表
            count: 最大返回数量
            search_url: 搜索URL
            
        Returns:
            搜索结果列表
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            items = []
            
            # 检查是否被反爬虫拦截
            if "安全验证" in html or "captcha" in html.lower():
                raise AntiCrawlerError("检测到微博安全验证页面")
            
            # 查找搜索结果卡片
            # 微博搜索结果通常在 div.card-wrap 中
            cards = soup.find_all('div', class_='card-wrap')
            
            if not cards:
                # 尝试其他选择器
                cards = soup.find_all('div', class_='card')
            
            logger.debug(f"找到 {len(cards)} 个搜索结果卡片")
            
            for idx, card in enumerate(cards[:count * 2]):  # 多取一些，后面会过滤
                try:
                    item = self._parse_search_card(card, keywords, idx + 1)
                    if item:
                        items.append(item)
                        if len(items) >= count:
                            break
                except Exception as e:
                    logger.debug(f"解析第 {idx + 1} 个搜索结果失败: {str(e)}")
                    continue
            
            return items
            
        except AntiCrawlerError:
            raise
        except Exception as e:
            logger.error(f"搜索结果解析失败: {str(e)}", exc_info=True)
            raise ParseError(f"搜索结果解析失败: {str(e)}")
    
    def _parse_search_card(
        self,
        card,
        keywords: List[str],
        rank: int
    ) -> Optional[Dict[str, Any]]:
        """
        解析单个搜索结果卡片
        
        Args:
            card: BeautifulSoup card 对象
            keywords: 关键词列表
            rank: 排名
            
        Returns:
            搜索结果字典
        """
        try:
            # 查找内容区域
            content_div = card.find('p', class_='txt')
            if not content_div:
                content_div = card.find('div', class_='content')
            
            if not content_div:
                return None
            
            # 提取文本内容
            content = content_div.get_text(strip=True)
            if not content:
                return None
            
            # 提取标题（取内容前50个字符）
            title = content[:50] + ('...' if len(content) > 50 else '')
            
            # 提取链接
            link = card.find('a', class_='name') or card.find('a')
            source_url = ""
            author = ""
            
            if link:
                href = link.get('href', '')
                if href.startswith('/'):
                    source_url = f"https://weibo.com{href}"
                elif href.startswith('http'):
                    source_url = href
                author = link.get_text(strip=True)
            
            # 计算匹配的关键词
            matched_keywords = self._get_matched_keywords(content, keywords)
            
            # 计算相关性评分 - Requirements: 3.2
            relevance_score = self._calculate_relevance_score(content, keywords, matched_keywords)
            
            # 提取图片 - Requirements: 2.1, 2.2
            images = self._extract_images_from_card(card)
            
            return {
                'id': rank,
                'title': title,
                'content': content,
                'source': 'weibo',
                'source_type': 'crawler',
                'source_url': source_url,
                'rank': rank,
                'hot_value': None,
                'author': author,
                'keywords': self._extract_keywords(content),
                'matched_keywords': matched_keywords,
                'relevance_score': relevance_score,
                'images': images,
                'created_at': datetime.now().isoformat(),
                'collected_at': datetime.now().isoformat(),
                'metadata': {
                    'platform': 'weibo',
                    'source': 'web_search',
                    'search_keywords': keywords,
                    'is_keyword_search': True,
                }
            }
        except Exception as e:
            logger.debug(f"解析搜索卡片失败: {str(e)}")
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
    
    async def fetch_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """
        获取微博热搜数据（支持多数据源和降级策略）
        
        Args:
            count: 获取数量
            
        Returns:
            热搜数据列表
            
        Raises:
            NetworkError: 网络请求失败
            ParseError: 数据解析失败
            AntiCrawlerError: 反爬虫检测
        """
        import time
        start_time = time.time()
        
        if not self.config.enabled:
            logger.warning("微博爬虫已禁用")
            return []
        
        # 记录开始爬取
        self._crawler_logger.log_fetch_start(count, {"url": self.mobile_url})
        
        # 检查缓存
        if self._cache:
            cache_key = f"weibo_trending_{count}"
            cached = await self._cache.get(cache_key)
            if cached:
                self._crawler_logger.log_cache_hit(cache_key)
                logger.info(f"使用缓存的微博热搜数据 (count={count})")
                # 契约字段：缓存命中时 fetched_at = 缓存写入时刻（真实抓取时刻），
                # 不能写当前时刻，否则会把陈旧数据伪装成实时抓取（R1-1）。
                cached_at = self._cache.timestamps.get(cache_key)
                fetched_at = (
                    cached_at.isoformat() if cached_at else datetime.now().isoformat()
                )
                for it in cached:
                    it.setdefault("source", "weibo/hot_band")
                    it.setdefault("fetched_at", fetched_at)
                return cached
            else:
                self._crawler_logger.log_cache_miss(cache_key)
        
        # 频率限制
        if self._rate_limiter:
            await self._rate_limiter.acquire()
        
        raw_data = []

        # 策略顺序依据 2026-12-03 容器内实测（见 R1-report.md）：
        #   - hot_band (weibo.com/ajax/statuses/hot_band)：HTTP 200 ok=1，51 条真实热搜，无需登录
        #   - 移动端 m.weibo.cn getIndex：HTTP 432 风控，len=0
        #   - PC 页 s.weibo.com/top/summary：200 但返回 Sina Visitor System 访客页，td-02=0
        # 故 hot_band 为主路径，其余两路仅在主路径失效时兜底。

        # 记录实际命中的数据源标识（如 weibo/hot_band），用于逐条 stamp 契约字段
        self._last_data_source = None

        # 策略1: PC 端 hot_band 接口（实测可用，返回真实热搜）
        try:
            raw_data = await self._fetch_from_hot_band(count)
            if raw_data:
                self._last_data_source = "weibo/hot_band"
                logger.info(f"hot_band 接口获取成功: {len(raw_data)} 条")
        except Exception as e:
            logger.warning(f"hot_band 接口失败: {str(e)}")

        # 策略2: 尝试移动端API（实测 432 风控，作为备选）
        if not raw_data:
            try:
                raw_data = await self._fetch_from_mobile_api(count)
                if raw_data:
                    self._last_data_source = "weibo/mobile_api"
                    logger.info(f"移动端API获取成功: {len(raw_data)} 条")
            except Exception as e:
                logger.warning(f"移动端API失败: {str(e)}")

        # 策略3: 如果移动端失败，尝试PC端页面（实测返回访客墙，作为备选）
        if not raw_data:
            try:
                raw_data = await self._fetch_from_pc_page(count)
                if raw_data:
                    self._last_data_source = "weibo/pc_page"
                    logger.info(f"PC端页面获取成功: {len(raw_data)} 条")
            except Exception as e:
                logger.warning(f"PC端页面失败: {str(e)}")

        # 策略4: 如果都失败，使用降级数据（最后兜底）
        if not raw_data:
            logger.warning("所有数据源失败，使用降级策略")
            raw_data = self._get_fallback_data(count)
            self._last_data_source = "weibo/fallback"
        
        if not raw_data:
            raise ParseError("未能从任何数据源获取热搜数据")
        
        # 数据验证和转换
        validated_data = self._validate_and_transform(raw_data)
        
        if not validated_data:
            validated_data = raw_data  # 如果验证失败，直接使用原始数据
        
        logger.info(f"成功获取微博热搜: {len(validated_data)} 条")
        
        # 缓存结果
        if self._cache and validated_data:
            await self._cache.set(cache_key, validated_data)
        
        # 记录爬取成功
        duration = time.time() - start_time
        self._crawler_logger.log_fetch_success(
            len(validated_data),
            duration,
            {"valid_count": len(validated_data)}
        )
        
        return validated_data
    
    async def _fetch_from_hot_band(self, count: int) -> List[Dict[str, Any]]:
        """从 PC 端 hot_band 接口获取热搜数据（2026-12-03 实测可用）

        weibo.com/ajax/statuses/hot_band 在无需登录 Cookie 时即返回 ok=1 的
        完整热搜列表（band_list），标题在 word 字段，分类在 category 字段。
        """
        headers = {
            "User-Agent": self._get_random_user_agent(),
            "Referer": "https://weibo.com",
            "Accept": "application/json",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "X-Requested-With": "XMLHttpRequest",
        }

        response = await self._make_request(
            self.backup_api_url,
            headers=headers,
            method="GET"
        )

        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            logger.warning("hot_band 返回非 JSON 数据")
            return []

        if data.get('ok') != 1:
            logger.warning(f"hot_band 响应异常: ok={data.get('ok')}")
            return []

        band_list = (data.get('data') or {}).get('band_list') or []
        fetched_at = datetime.now().isoformat()
        items = []
        for idx, entry in enumerate(band_list[:count], 1):
            title = entry.get('word', '').strip()
            if not title:
                continue
            # R1-1: 平台 rank 是 0 基（0,1,2,...），若直接 entry.get('rank') or idx，
            # rank=0 会短路成 idx=1，而 rank=1,2 又被原样采用 ⇒ 产出 1,1,2,2,3 重复排名。
            # 正确做法：以返回顺序重新编号保证唯一单调，平台 rank 仅作参考字段保留。
            platform_rank = entry.get('rank')
            items.append({
                'id': idx,
                'title': title,
                'content': title,
                'source': 'weibo/hot_band',
                'source_type': 'crawler',
                'source_url': f"https://s.weibo.com/weibo?q={title}",
                'rank': idx,
                'hot_value': entry.get('num') or entry.get('raw_hot'),
                'author': None,
                'keywords': self._extract_keywords(title),
                'images': [],
                'created_at': fetched_at,
                'collected_at': fetched_at,
                'fetched_at': fetched_at,
                'metadata': {
                    'platform': 'weibo',
                    'source': 'weibo/hot_band',
                    'category': entry.get('category'),
                    'platform_rank': platform_rank,
                    'hot_value_semantics': 'platform_raw',
                },
            })
        return items

    async def _fetch_from_mobile_api(self, count: int) -> List[Dict[str, Any]]:
        """从移动端API获取热搜数据（2026-12-03 实测 432 风控，保留为备选）"""
        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.0",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://m.weibo.cn/",
        }
        
        response = await self._make_request(
            self.mobile_url,
            headers=headers,
            method="GET"
        )
        
        try:
            data = json.loads(response)
            items = []
            
            # 解析移动端API响应
            cards = data.get('data', {}).get('cards', [])
            for card in cards:
                card_group = card.get('card_group', [])
                for item in card_group:
                    if item.get('desc'):
                        rank = len(items) + 1
                        title = item.get('desc', '')
                        hot_value = None
                        
                        # 尝试提取热度
                        desc_extr = item.get('desc_extr', '')
                        if desc_extr:
                            hot_match = re.search(r'(\d+)', str(desc_extr))
                            if hot_match:
                                hot_value = int(hot_match.group(1))
                        
                        items.append({
                            'id': rank,
                            'title': title,
                            'content': title,
                            'source': 'weibo',
                            'source_type': 'crawler',
                            'source_url': f"https://s.weibo.com/weibo?q={title}",
                            'rank': rank,
                            'hot_value': hot_value,
                            'author': None,
                            'keywords': self._extract_keywords(title),
                            'images': [],
                            'created_at': datetime.now().isoformat(),
                            'collected_at': datetime.now().isoformat(),
                            'metadata': {'platform': 'weibo', 'source': 'mobile_api'}
                        })
                        
                        if len(items) >= count:
                            break
                if len(items) >= count:
                    break
            
            return items
        except json.JSONDecodeError:
            logger.warning("移动端API返回非JSON数据")
            return []
    
    async def _fetch_from_pc_page(self, count: int) -> List[Dict[str, Any]]:
        """从PC端页面获取热搜数据"""
        headers = {
            "User-Agent": self._get_random_user_agent(),
            "Referer": "https://weibo.com",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
        
        html = await self._make_request(
            self.base_url,
            headers=headers,
            method="GET"
        )
        
        return self._parse_html(html, count)
    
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
            "今日热点新闻",
            "社会热点事件",
            "娱乐圈动态",
            "科技前沿资讯",
            "体育赛事速递",
            "财经市场动态",
            "生活小妙招",
            "美食推荐",
            "旅游攻略",
            "健康养生",
        ]
        
        fallback_reason = "所有数据源（移动端API、PC端页面）均不可用"
        
        items = []
        for i, topic in enumerate(fallback_topics[:count], 1):
            items.append({
                'id': i,
                'title': f"#{topic}#",
                'content': f"#{topic}#",
                'source': 'weibo/fallback',
                'source_type': 'crawler',
                'source_url': f"https://s.weibo.com/weibo?q={topic}",
                'rank': i,
                'hot_value': None,
                'author': None,
                'keywords': [topic],
                'images': [],
                'created_at': datetime.now().isoformat(),
                'collected_at': datetime.now().isoformat(),
                'fetched_at': datetime.now().isoformat(),
                'metadata': {
                    'platform': 'weibo',
                    'source': 'weibo/fallback',
                    'is_fallback': True,
                    'fallback_reason': fallback_reason
                }
            })
        
        logger.info(f"使用降级数据：返回 {len(items)} 条通用热门话题")
        return items
    
    def _parse_html(self, html: str, count: int) -> List[Dict[str, Any]]:
        """
        解析HTML提取热搜数据
        
        Args:
            html: HTML内容
            count: 提取数量
            
        Returns:
            热搜数据列表
            
        Raises:
            ParseError: 解析失败
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            items = []
            
            # 检查是否被反爬虫拦截
            if "安全验证" in html or "captcha" in html.lower():
                raise AntiCrawlerError("检测到微博安全验证页面")
            
            # 查找热搜列表容器
            # 微博热搜通常在 tbody 中，每个热搜是一个 tr
            tbody = soup.find('tbody')
            if not tbody:
                logger.warning("未找到热搜列表容器 (tbody)")
                return []
            
            # 遍历每一行
            rows = tbody.find_all('tr')
            logger.debug(f"找到 {len(rows)} 个热搜条目")
            
            for idx, row in enumerate(rows[:count]):
                try:
                    item = self._parse_row(row, idx + 1)
                    if item:
                        items.append(item)
                except Exception as e:
                    logger.warning(f"解析第 {idx + 1} 条热搜失败: {str(e)}")
                    continue
            
            return items
            
        except AntiCrawlerError:
            raise
        except Exception as e:
            logger.error(f"HTML解析失败: {str(e)}", exc_info=True)
            raise ParseError(f"HTML解析失败: {str(e)}")
    
    def _parse_row(self, row, rank: int) -> Dict[str, Any]:
        """
        解析单个热搜条目
        
        Args:
            row: BeautifulSoup row 对象
            rank: 排名
            
        Returns:
            热搜数据字典，如果解析失败返回 None
        """
        try:
            # 查找标题链接 (通常在 td.td-02 a 中)
            title_cell = row.find('td', class_='td-02')
            if not title_cell:
                return None
            
            link = title_cell.find('a')
            if not link:
                return None
            
            title = link.get_text(strip=True)
            href = link.get('href', '')
            
            # 构建完整URL
            if href.startswith('/'):
                url = f"{self.search_base_url}{href}"
            elif href.startswith('http'):
                url = href
            else:
                url = f"{self.search_base_url}/{href}"
            
            # 提取热度值 (通常在 td.td-02 span 中)
            hot_value = None
            hot_span = title_cell.find('span')
            if hot_span:
                hot_text = hot_span.get_text(strip=True)
                # 提取数字
                hot_match = re.search(r'(\d+)', hot_text)
                if hot_match:
                    hot_value = int(hot_match.group(1))
            
            # 提取标签/分类 (如果有)
            category = None
            icon = row.find('td', class_='td-03')
            if icon:
                category_span = icon.find('span')
                if category_span:
                    category = category_span.get_text(strip=True)
            
            # 构建数据项
            item = {
                'id': rank,
                'title': title,
                'content': title,  # 微博热搜没有详细内容，使用标题
                'source': 'weibo',
                'source_type': 'crawler',
                'source_url': url,
                'rank': rank,
                'hot_value': hot_value,
                'author': None,  # 微博热搜没有作者信息
                'keywords': self._extract_keywords(title),
                'images': [],
                'created_at': datetime.now().isoformat(),
                'collected_at': datetime.now().isoformat(),
                'metadata': {
                    'category': category,
                    'platform': 'weibo',
                }
            }
            
            return item
            
        except Exception as e:
            logger.debug(f"解析行数据失败: {str(e)}")
            return None
    
    def _extract_images_from_mblog(
        self,
        mblog: Dict[str, Any],
        html_text: str
    ) -> List[Dict[str, Any]]:
        """
        从移动端微博数据中提取图片
        
        Args:
            mblog: 微博数据字典
            html_text: HTML格式的文本内容
            
        Returns:
            图片信息列表
        """
        images = []
        seen_urls = set()
        
        try:
            # 1. 从pics字段提取图片（移动端API常见格式）
            pics = mblog.get('pics', [])
            if pics:
                for pic in pics:
                    if isinstance(pic, dict):
                        # 优先使用大图
                        url = (
                            pic.get('large', {}).get('url') or
                            pic.get('url') or
                            pic.get('pic_url')
                        )
                        if url and url not in seen_urls:
                            seen_urls.add(url)
                            images.append({
                                'url': url,
                                'alt': None,
                                'width': pic.get('large', {}).get('width') or pic.get('width'),
                                'height': pic.get('large', {}).get('height') or pic.get('height')
                            })
            
            # 2. 从thumbnail_pic/bmiddle_pic/original_pic提取
            for pic_key in ['original_pic', 'bmiddle_pic', 'thumbnail_pic']:
                pic_url = mblog.get(pic_key)
                if pic_url and pic_url not in seen_urls:
                    seen_urls.add(pic_url)
                    images.append({
                        'url': pic_url,
                        'alt': None,
                        'width': None,
                        'height': None
                    })
            
            # 3. 从HTML文本中提取图片
            if html_text:
                html_images = self._image_extractor.extract_to_dict_list(
                    html_text, 
                    base_url="https://weibo.com"
                )
                for img in html_images:
                    if img['url'] not in seen_urls:
                        seen_urls.add(img['url'])
                        images.append(img)
            
        except Exception as e:
            logger.debug(f"提取微博图片失败: {str(e)}")
        
        return images
    
    def _extract_images_from_card(self, card) -> List[Dict[str, Any]]:
        """
        从搜索结果卡片中提取图片
        
        Args:
            card: BeautifulSoup card对象
            
        Returns:
            图片信息列表
        """
        images = []
        
        try:
            # 将card转换为HTML字符串
            card_html = str(card)
            
            # 使用图片提取器提取
            images = self._image_extractor.extract_to_dict_list(
                card_html,
                base_url="https://weibo.com"
            )
            
        except Exception as e:
            logger.debug(f"从卡片提取图片失败: {str(e)}")
        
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
        # 实际应用中可以使用更复杂的NLP方法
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
            source='weibo',
            source_type='crawler'
        )
        
        # 去重
        items = DataTransformer.deduplicate(items)
        
        # 数据质量验证
        # R1-2: 权威榜单路径（is_trending_list=True）不做「标题/内容过短」扣分，
        # 否则微博热搜的短标题（「北京下雪」4字、「故宫」2字）会被整条剔除。
        valid_items, invalid_reports = DataValidator.validate_batch(
            items,
            min_quality_score=0.6,  # 微博热搜质量阈值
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

        # R1-2: 榜单对外 rank 必须严格 1..N 连续唯一单调。上游 _fetch_from_hot_band
        # 按 idx 预分配 rank，经质量校验剔除后会出现「首位缺失 + 中途跳号」，
        # 故在返回前按最终返回顺序重编号；平台原始 rank 仅作参考字段保留。
        result = DataTransformer.renumber_trending_ranks(result)

        # R1-1 契约字段回注：CollectedItem 是固定字段 dataclass，其 to_dict()
        # 不含 fetched_at，会把真实抓取时刻丢掉。故在此按条回注 source /
        # fetched_at，保证每条返回都带数据来源与抓取时刻标识。
        result = self._stamp_contract_fields(result)
        return result

    def _stamp_contract_fields(
        self, items: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """给每条结果补 source / fetched_at 契约字段。

        优先沿用 item 已带的 fetched_at（真实抓取时刻）；缺失时用当前时刻兜底。
        source 优先沿用 item 自带值，缺失时回退本次命中的 self._last_data_source。
        """
        now = datetime.now().isoformat()
        for it in items:
            if not isinstance(it, dict):
                continue
            it.setdefault("fetched_at", now)
            source = it.get("source")
            if not source or source in ("weibo",):
                it["source"] = self._last_data_source or "weibo/hot_band"
        return items
