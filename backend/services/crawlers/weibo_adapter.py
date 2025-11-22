"""
微博热搜爬虫适配器
实现微博热搜页面爬取、数据提取和反爬虫处理
"""
import logging
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from datetime import datetime
import re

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

logger = logging.getLogger(__name__)


class WeiboCrawlerAdapter(BaseCrawlerAdapter):
    """微博热搜爬虫适配器"""
    
    def __init__(self, config: CrawlerConfig):
        """
        初始化微博爬虫适配器
        
        Args:
            config: 爬虫配置
        """
        super().__init__(config)
        self.base_url = "https://s.weibo.com/top/summary"
        self.search_base_url = "https://s.weibo.com"
        self._crawler_logger = get_crawler_logger("weibo")
        self._health_monitor = get_health_monitor("weibo")
        self._batch_parser = HTMLBatchParser(batch_size=20)
    
    def get_platform_name(self) -> str:
        """
        获取平台名称
        
        Returns:
            平台名称
        """
        return "weibo"
    
    async def fetch_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """
        获取微博热搜数据
        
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
        self._crawler_logger.log_fetch_start(count, {"url": self.base_url})
        
        # 检查缓存
        if self._cache:
            cache_key = f"weibo_trending_{count}"
            cached = await self._cache.get(cache_key)
            if cached:
                self._crawler_logger.log_cache_hit(cache_key)
                logger.info(f"使用缓存的微博热搜数据 (count={count})")
                return cached
            else:
                self._crawler_logger.log_cache_miss(cache_key)
        
        # 频率限制
        if self._rate_limiter:
            await self._rate_limiter.acquire()
        
        try:
            # 构建请求头
            headers = {
                "User-Agent": self._get_random_user_agent(),
                "Referer": "https://weibo.com",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
            
            # 发起请求
            logger.info(f"开始爬取微博热搜: {self.base_url}")
            html = await self._make_request(
                self.base_url,
                headers=headers,
                method="GET"
            )
            
            # 记录开始解析
            parse_start = time.time()
            self._crawler_logger.log_parse_start(len(html))
            
            # 解析数据
            raw_data = self._parse_html(html, count)
            
            if not raw_data:
                raise ParseError("未能从页面提取任何热搜数据")
            
            # 记录解析成功
            parse_duration = time.time() - parse_start
            self._crawler_logger.log_parse_success(
                len(raw_data),
                parse_duration,
                {"raw_count": len(raw_data)}
            )
            
            # 数据验证和转换
            validated_data = self._validate_and_transform(raw_data)
            
            if not validated_data:
                raise ParseError("数据验证失败，没有有效数据")
            
            logger.info(
                f"成功爬取微博热搜: {len(validated_data)}/{len(raw_data)} 条有效"
            )
            
            # 缓存结果
            if self._cache:
                await self._cache.set(cache_key, validated_data)
            
            # 记录爬取成功
            duration = time.time() - start_time
            self._crawler_logger.log_fetch_success(
                len(validated_data),
                duration,
                {
                    "raw_count": len(raw_data),
                    "valid_count": len(validated_data),
                    "invalid_count": len(raw_data) - len(validated_data)
                }
            )
            
            return validated_data
            
        except (NetworkError, AntiCrawlerError) as e:
            duration = time.time() - start_time
            self._crawler_logger.log_fetch_failure(e, duration, {"url": self.base_url})
            logger.error(f"微博热搜爬取失败: {str(e)}")
            raise
        except Exception as e:
            duration = time.time() - start_time
            self._crawler_logger.log_fetch_failure(e, duration, {"url": self.base_url})
            logger.error(f"微博热搜爬取异常: {str(e)}", exc_info=True)
            raise ParseError(f"数据解析失败: {str(e)}")
    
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
            source='weibo',
            source_type='crawler'
        )
        
        # 去重
        items = DataTransformer.deduplicate(items)
        
        # 数据质量验证
        valid_items, invalid_reports = DataValidator.validate_batch(
            items,
            min_quality_score=0.6  # 微博热搜质量阈值
        )
        
        # 记录无效数据
        if invalid_reports:
            logger.warning(
                f"发现 {len(invalid_reports)} 条低质量数据: "
                f"{[r['issues'] for r in invalid_reports[:3]]}"
            )
        
        # 转换回字典格式
        return DataTransformer.to_dict_list(valid_items)
