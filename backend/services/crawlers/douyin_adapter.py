"""
抖音热点爬虫适配器
实现抖音热点页面爬取、动态加载处理和降级策略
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

logger = logging.getLogger(__name__)


class DouyinCrawlerAdapter(BaseCrawlerAdapter):
    """抖音热点爬虫适配器"""
    
    def __init__(self, config: CrawlerConfig):
        """
        初始化抖音爬虫适配器
        
        Args:
            config: 爬虫配置
        """
        super().__init__(config)
        # 抖音热点榜单页面（网页版）
        self.web_url = "https://www.douyin.com/hot"
        # 抖音搜索基础URL
        self.search_base_url = "https://www.douyin.com/search"
        # 是否启用降级模式（只获取公开数据）
        self.degraded_mode = False
    
    def get_platform_name(self) -> str:
        """
        获取平台名称
        
        Returns:
            平台名称
        """
        return "douyin"
    
    def supports_keyword_search(self) -> bool:
        """
        是否支持关键词搜索
        
        Returns:
            True - 抖音爬虫支持关键词搜索
        """
        return True
    
    async def search_by_keywords(
        self,
        keywords: List[str],
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        根据关键词搜索抖音内容（使用统一的多级降级策略）
        
        策略顺序：
        1. 搜索 API（抖音限制较多，通常失败）
        2. 网页搜索（抖音限制较多，通常失败）
        3. 返回空列表（所有策略失败）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        if not self.config.enabled:
            logger.warning("抖音爬虫已禁用")
            return []
        
        if not keywords:
            logger.warning("关键词列表为空，返回空结果")
            return []
        
        # 检查缓存
        import urllib.parse
        query = " ".join(keywords)
        encoded_query = urllib.parse.quote(query)
        
        if self._cache:
            cache_key = f"douyin_search_{encoded_query}_{count}"
            cached = await self._cache.get(cache_key)
            if cached:
                logger.info(f"使用缓存的抖音搜索结果 (keywords={keywords})")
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
        抖音 API 限制较多，通常返回空结果
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        # 抖音没有公开的搜索 API，返回空列表
        logger.debug("抖音没有公开的搜索 API，跳过此策略")
        return []
    
    async def _search_from_web(
        self,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从网页搜索获取结果（覆盖基类方法）
        抖音网页搜索需要登录，通常返回空结果
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        # 抖音网页搜索需要登录，返回空列表
        logger.debug("抖音网页搜索需要登录，跳过此策略")
        return []
    
    async def fetch_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """
        获取抖音热点数据
        
        Args:
            count: 获取数量
            
        Returns:
            热点数据列表
            
        Raises:
            NetworkError: 网络请求失败
            ParseError: 数据解析失败
            AntiCrawlerError: 反爬虫检测
        """
        if not self.config.enabled:
            logger.warning("抖音爬虫已禁用")
            return []
        
        # 检查缓存
        if self._cache:
            cache_key = f"douyin_trending_{count}"
            cached = await self._cache.get(cache_key)
            if cached:
                logger.info(f"使用缓存的抖音热点数据 (count={count})")
                return cached
        
        # 频率限制
        if self._rate_limiter:
            await self._rate_limiter.acquire()
        
        try:
            # 尝试从网页版获取数据
            data = await self._fetch_from_web(count)
            
            # 如果网页版失败，尝试降级策略
            if not data:
                logger.warning("网页版失败，尝试降级策略")
                self.degraded_mode = True
                data = await self._fetch_degraded(count)
            
            if not data:
                raise ParseError("未能从抖音获取任何热点数据")
            
            # 数据验证和转换
            validated_data = self._validate_and_transform(data)
            
            if not validated_data:
                raise ParseError("数据验证失败，没有有效数据")
            
            logger.info(
                f"成功爬取抖音热点: {len(validated_data)}/{len(data)} 条有效"
                f"{' (降级模式)' if self.degraded_mode else ''}"
            )
            
            # 缓存结果
            if self._cache:
                await self._cache.set(cache_key, validated_data)
            
            return validated_data
            
        except (NetworkError, AntiCrawlerError) as e:
            logger.error(f"抖音热点爬取失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"抖音热点爬取异常: {str(e)}", exc_info=True)
            raise ParseError(f"数据解析失败: {str(e)}")
    
    async def _fetch_from_web(self, count: int) -> List[Dict[str, Any]]:
        """
        从网页版获取数据
        
        Args:
            count: 获取数量
            
        Returns:
            热点数据列表
        """
        try:
            # 构建请求头（模拟浏览器）
            headers = {
                "User-Agent": self._get_random_user_agent(),
                "Referer": "https://www.douyin.com/",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
            }
            
            # 发起请求
            logger.info(f"开始爬取抖音热点网页: {self.web_url}")
            html = await self._make_request(
                self.web_url,
                headers=headers,
                method="GET"
            )
            
            # 解析HTML
            data = self._parse_html(html, count)
            return data
            
        except AntiCrawlerError:
            # 反爬虫错误直接抛出
            raise
        except Exception as e:
            logger.warning(f"网页版请求失败: {str(e)}")
            return []
    
    async def _fetch_degraded(self, count: int) -> List[Dict[str, Any]]:
        """
        降级策略：返回模拟的热点数据
        
        由于抖音的动态加载和登录限制，当无法获取真实数据时，
        返回一些通用的热点话题作为降级方案
        
        Args:
            count: 获取数量
            
        Returns:
            降级的热点数据列表
        """
        logger.warning("使用降级策略：返回通用热点话题")
        
        # 通用热点话题（这些是常见的抖音热点类型）
        degraded_topics = [
            {"title": "今日热点", "category": "热点"},
            {"title": "搞笑视频", "category": "娱乐"},
            {"title": "美食推荐", "category": "美食"},
            {"title": "旅游攻略", "category": "旅游"},
            {"title": "时尚穿搭", "category": "时尚"},
            {"title": "科技数码", "category": "科技"},
            {"title": "运动健身", "category": "运动"},
            {"title": "音乐舞蹈", "category": "音乐"},
            {"title": "宠物日常", "category": "宠物"},
            {"title": "生活技巧", "category": "生活"},
            {"title": "情感故事", "category": "情感"},
            {"title": "教育学习", "category": "教育"},
            {"title": "游戏解说", "category": "游戏"},
            {"title": "汽车资讯", "category": "汽车"},
            {"title": "母婴育儿", "category": "母婴"},
            {"title": "财经资讯", "category": "财经"},
            {"title": "影视剧集", "category": "影视"},
            {"title": "明星动态", "category": "明星"},
            {"title": "创意手工", "category": "手工"},
            {"title": "知识科普", "category": "知识"},
        ]
        
        items = []
        for idx, topic in enumerate(degraded_topics[:count]):
            item = {
                'id': idx + 1,
                'title': f"#{topic['title']}",
                'content': f"{topic['title']} - 抖音热门话题",
                'source': 'douyin',
                'source_type': 'crawler',
                'source_url': f"{self.search_base_url}/{topic['title']}",
                'rank': idx + 1,
                'hot_value': None,  # 降级模式无法获取真实热度
                'author': None,
                'keywords': [topic['title'], topic['category']],
                'images': [],
                'created_at': datetime.now().isoformat(),
                'collected_at': datetime.now().isoformat(),
                'metadata': {
                    'category': topic['category'],
                    'platform': 'douyin',
                    'degraded': True,  # 标记为降级数据
                    # R1-2: 降级占位必须显式打 is_fallback=True，供 classify_outcome
                    # 判定为 fallback（占位数据不得被当作真实榜单/成功数据）。
                    'is_fallback': True,
                    'fallback_reason': '抖音动态加载/登录限制，返回通用热点话题占位',
                    'note': '由于抖音动态加载限制，此为通用热点话题'
                }
            }
            items.append(item)
        
        return items
    
    def _parse_html(self, html: str, count: int) -> List[Dict[str, Any]]:
        """
        解析HTML提取热点数据
        
        Args:
            html: HTML内容
            count: 提取数量
            
        Returns:
            热点数据列表
            
        Raises:
            ParseError: 解析失败
            AntiCrawlerError: 反爬虫检测
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            items = []
            
            # 检查是否被反爬虫拦截
            if "验证" in html or "captcha" in html.lower() or "登录" in html[:1000]:
                logger.warning("检测到抖音验证或登录页面")
                raise AntiCrawlerError("检测到抖音验证或登录页面")
            
            # 抖音的热点数据通常在页面中嵌入了JSON数据
            # 尝试从 script 标签中提取数据
            scripts = soup.find_all('script')
            for script in scripts:
                script_text = script.string
                if script_text and ('hotList' in script_text or 'hot_list' in script_text):
                    # 尝试提取JSON数据
                    try:
                        items = self._extract_from_script(script_text, count)
                        if items:
                            logger.info(f"从script标签提取到 {len(items)} 条热点数据")
                            return items
                    except Exception as e:
                        logger.debug(f"从script提取数据失败: {str(e)}")
                        continue
            
            # 如果无法从script提取，尝试解析HTML结构
            logger.warning("无法从script提取数据，尝试解析HTML结构")
            items = self._parse_html_structure(soup, count)
            
            return items
            
        except AntiCrawlerError:
            raise
        except Exception as e:
            logger.error(f"HTML解析失败: {str(e)}", exc_info=True)
            raise ParseError(f"HTML解析失败: {str(e)}")
    
    def _extract_from_script(
        self,
        script_text: str,
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从script标签中提取JSON数据
        
        Args:
            script_text: script标签内容
            count: 提取数量
            
        Returns:
            热点数据列表
        """
        try:
            # 尝试多种JSON提取模式
            patterns = [
                r'hotList["\']?\s*:\s*(\[.*?\])',
                r'hot_list["\']?\s*:\s*(\[.*?\])',
                r'"data"\s*:\s*(\{.*?"list"\s*:\s*\[.*?\].*?\})',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, script_text, re.DOTALL)
                if match:
                    json_str = match.group(1)
                    try:
                        data = json.loads(json_str)
                        items = self._parse_json_data(data, count)
                        if items:
                            return items
                    except json.JSONDecodeError:
                        continue
            
            return []
            
        except Exception as e:
            logger.debug(f"从script提取JSON失败: {str(e)}")
            return []
    
    def _parse_json_data(
        self,
        data: Any,
        count: int
    ) -> List[Dict[str, Any]]:
        """
        解析JSON数据
        
        Args:
            data: JSON数据（可能是列表或字典）
            count: 提取数量
            
        Returns:
            热点数据列表
        """
        try:
            items = []
            
            # 如果是字典，尝试找到列表
            if isinstance(data, dict):
                # 尝试常见的键名
                for key in ['list', 'data', 'items', 'hotList', 'hot_list']:
                    if key in data and isinstance(data[key], list):
                        data = data[key]
                        break
            
            # 如果是列表，解析每一项
            if isinstance(data, list):
                for idx, item_data in enumerate(data[:count]):
                    try:
                        item = self._parse_json_item(item_data, idx + 1)
                        if item:
                            items.append(item)
                    except Exception as e:
                        logger.debug(f"解析JSON项失败: {str(e)}")
                        continue
            
            return items
            
        except Exception as e:
            logger.debug(f"解析JSON数据失败: {str(e)}")
            return []
    
    def _parse_json_item(
        self,
        item_data: Dict[str, Any],
        rank: int
    ) -> Optional[Dict[str, Any]]:
        """
        解析单个JSON数据项
        
        Args:
            item_data: JSON数据项
            rank: 排名
            
        Returns:
            热点数据字典
        """
        try:
            # 提取标题（尝试多个可能的字段名）
            title = None
            for key in ['title', 'word', 'sentence', 'content', 'desc']:
                if key in item_data:
                    title = item_data[key]
                    break
            
            if not title:
                return None
            
            # 提取热度值
            hot_value = None
            for key in ['hot_value', 'hotValue', 'hot', 'view_count', 'viewCount']:
                if key in item_data:
                    try:
                        hot_value = int(item_data[key])
                        break
                    except (ValueError, TypeError):
                        pass
            
            # 提取URL
            url = item_data.get('url', '')
            if not url:
                # 如果没有URL，使用搜索链接
                url = f"{self.search_base_url}/{title}"
            elif not url.startswith('http'):
                url = f"https://www.douyin.com{url}"
            
            # 提取其他信息
            author = item_data.get('author', {}).get('nickname') if isinstance(item_data.get('author'), dict) else None
            cover = item_data.get('cover', '')
            images = [cover] if cover else []
            
            # 构建数据项
            item = {
                'id': rank,
                'title': title,
                'content': item_data.get('desc', title),
                'source': 'douyin',
                'source_type': 'crawler',
                'source_url': url,
                'rank': rank,
                'hot_value': hot_value,
                'author': author,
                'keywords': self._extract_keywords(title),
                'images': images,
                'created_at': datetime.now().isoformat(),
                'collected_at': datetime.now().isoformat(),
                'metadata': {
                    'platform': 'douyin',
                    'view_count': item_data.get('view_count'),
                    'like_count': item_data.get('like_count'),
                    'comment_count': item_data.get('comment_count'),
                    'share_count': item_data.get('share_count'),
                }
            }
            
            return item
            
        except Exception as e:
            logger.debug(f"解析JSON项失败: {str(e)}")
            return None
    
    def _parse_html_structure(
        self,
        soup: BeautifulSoup,
        count: int
    ) -> List[Dict[str, Any]]:
        """
        解析HTML结构提取热点（备用方案）
        
        Args:
            soup: BeautifulSoup 对象
            count: 提取数量
            
        Returns:
            热点数据列表
        """
        try:
            items = []
            
            # 尝试多种选择器
            selectors = [
                '[class*="hot-list"]',
                '[class*="hotList"]',
                '[class*="hot-item"]',
                '[class*="hotItem"]',
                '[class*="rank-item"]',
            ]
            
            hot_items = []
            for selector in selectors:
                hot_items = soup.select(selector)
                if hot_items:
                    logger.debug(f"使用选择器 {selector} 找到 {len(hot_items)} 个热点条目")
                    break
            
            if not hot_items:
                logger.warning("未找到热点列表容器")
                return []
            
            # 遍历每个热点条目
            for idx, item_elem in enumerate(hot_items[:count]):
                try:
                    item = self._parse_html_item(item_elem, idx + 1)
                    if item:
                        items.append(item)
                except Exception as e:
                    logger.warning(f"解析第 {idx + 1} 条热点失败: {str(e)}")
                    continue
            
            return items
            
        except Exception as e:
            logger.error(f"HTML结构解析失败: {str(e)}")
            return []
    
    def _parse_html_item(
        self,
        item_elem,
        rank: int
    ) -> Optional[Dict[str, Any]]:
        """
        解析单个HTML热点条目
        
        Args:
            item_elem: BeautifulSoup 元素
            rank: 排名
            
        Returns:
            热点数据字典
        """
        try:
            # 提取标题
            title_elem = item_elem.select_one('[class*="title"], [class*="word"]')
            if not title_elem:
                return None
            title = title_elem.get_text(strip=True)
            
            # 提取链接
            link_elem = item_elem.select_one('a')
            if link_elem:
                href = link_elem.get('href', '')
                if href.startswith('/'):
                    url = f"https://www.douyin.com{href}"
                elif href.startswith('http'):
                    url = href
                else:
                    url = f"{self.search_base_url}/{title}"
            else:
                url = f"{self.search_base_url}/{title}"
            
            # 提取热度
            hot_elem = item_elem.select_one('[class*="hot"], [class*="count"]')
            hot_value = None
            if hot_elem:
                hot_text = hot_elem.get_text(strip=True)
                # 尝试提取数字
                hot_match = re.search(r'([\d.]+)\s*([万亿]?)', hot_text)
                if hot_match:
                    num = float(hot_match.group(1))
                    unit = hot_match.group(2)
                    if unit == '万':
                        hot_value = int(num * 10000)
                    elif unit == '亿':
                        hot_value = int(num * 100000000)
                    else:
                        hot_value = int(num)
            
            # 构建数据项
            item = {
                'id': rank,
                'title': title,
                'content': title,
                'source': 'douyin',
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
                    'platform': 'douyin',
                }
            }
            
            return item
            
        except Exception as e:
            logger.debug(f"解析HTML条目失败: {str(e)}")
            return None
    
    def _extract_keywords(self, title: str) -> List[str]:
        """
        从标题中提取关键词
        
        Args:
            title: 标题文本
            
        Returns:
            关键词列表
        """
        # 移除话题标签符号
        cleaned = re.sub(r'[#＃]', '', title)
        
        # 移除常见标点符号（使用Unicode转义避免语法警告）
        cleaned = re.sub(r'[，。！？、；：\u201c\u201d\u2018\u2019（）《》【】\s]+', ' ', cleaned)
        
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
            source='douyin',
            source_type='crawler'
        )
        
        # 去重
        items = DataTransformer.deduplicate(items)
        
        # 数据质量验证（降级模式使用较低的阈值）
        # R1-2: 权威榜单路径（is_trending_list=True）不做「标题/内容过短」扣分，
        # 抖音热点同为榜单语义，短标题不得因此被剔除。
        min_quality_score = 0.4 if self.degraded_mode else 0.6
        valid_items, invalid_reports = DataValidator.validate_batch(
            items,
            min_quality_score=min_quality_score,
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

        # R1-2: 榜单对外 rank 必须严格 1..N 连续唯一单调（质量剔除后会跳号），
        # 返回前按最终顺序重编号；平台原始 rank 保留为参考字段 platform_rank。
        result = DataTransformer.renumber_trending_ranks(result)
        return result
