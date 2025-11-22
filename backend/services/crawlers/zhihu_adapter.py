"""
知乎热榜爬虫适配器
实现知乎热榜页面爬取、数据提取和动态内容处理
"""
import logging
from typing import List, Dict, Any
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


class ZhihuCrawlerAdapter(BaseCrawlerAdapter):
    """知乎热榜爬虫适配器"""
    
    def __init__(self, config: CrawlerConfig):
        """
        初始化知乎爬虫适配器
        
        Args:
            config: 爬虫配置
        """
        super().__init__(config)
        # 知乎热榜API（公开接口，返回JSON）
        self.api_url = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total"
        # 知乎热榜网页版（备用）
        self.web_url = "https://www.zhihu.com/hot"
        # 知乎问题基础URL
        self.question_base_url = "https://www.zhihu.com/question"
    
    def get_platform_name(self) -> str:
        """
        获取平台名称
        
        Returns:
            平台名称
        """
        return "zhihu"
    
    async def fetch_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """
        获取知乎热榜数据
        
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
        
        # 检查缓存
        if self._cache:
            cache_key = f"zhihu_trending_{count}"
            cached = await self._cache.get(cache_key)
            if cached:
                logger.info(f"使用缓存的知乎热榜数据 (count={count})")
                return cached
        
        # 频率限制
        if self._rate_limiter:
            await self._rate_limiter.acquire()
        
        try:
            # 首先尝试API接口
            data = await self._fetch_from_api(count)
            
            # 如果API失败，尝试网页版
            if not data:
                logger.warning("API接口失败，尝试网页版")
                data = await self._fetch_from_web(count)
            
            if not data:
                raise ParseError("未能从知乎获取任何热榜数据")
            
            # 数据验证和转换
            validated_data = self._validate_and_transform(data)
            
            if not validated_data:
                raise ParseError("数据验证失败，没有有效数据")
            
            logger.info(
                f"成功爬取知乎热榜: {len(validated_data)}/{len(data)} 条有效"
            )
            
            # 缓存结果
            if self._cache:
                await self._cache.set(cache_key, validated_data)
            
            return validated_data
            
        except (NetworkError, AntiCrawlerError) as e:
            logger.error(f"知乎热榜爬取失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"知乎热榜爬取异常: {str(e)}", exc_info=True)
            raise ParseError(f"数据解析失败: {str(e)}")
    
    async def _fetch_from_api(self, count: int) -> List[Dict[str, Any]]:
        """
        从API接口获取数据
        
        Args:
            count: 获取数量
            
        Returns:
            热榜数据列表
        """
        try:
            # 构建请求头
            headers = {
                "User-Agent": self._get_random_user_agent(),
                "Referer": "https://www.zhihu.com/hot",
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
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
            
            # 提取图片
            images = []
            image_url = target.get('image_url', '')
            if image_url:
                images.append(image_url)
            
            # 构建数据项
            item = {
                'id': rank,
                'title': title,
                'content': excerpt or title,  # 使用摘要作为内容，如果没有则使用标题
                'source': 'zhihu',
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
                    'question_id': question_id,
                    'question_type': question_type,
                    'answer_count': answer_count,
                    'excerpt': excerpt,
                    'detail_text': detail_text,
                    'platform': 'zhihu',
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
        
        # 移除常见标点符号
        cleaned = re.sub(r'[，。！？、；：""''（）《》【】\s]+', ' ', title)
        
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
        valid_items, invalid_reports = DataValidator.validate_batch(
            items,
            min_quality_score=0.6  # 知乎热榜质量阈值
        )
        
        # 记录无效数据
        if invalid_reports:
            logger.warning(
                f"发现 {len(invalid_reports)} 条低质量数据: "
                f"{[r['issues'] for r in invalid_reports[:3]]}"
            )
        
        # 转换回字典格式
        return DataTransformer.to_dict_list(valid_items)
