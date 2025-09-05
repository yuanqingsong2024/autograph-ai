#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
增强数据收集系统

实现多源并行数据收集、去重、趋势分析等功能，包括：
- 多平台数据源支持
- 并行数据收集
- 智能去重和数据清洗
- 趋势分析和热点识别
- 数据质量评估
- 实时数据监控
"""

import asyncio
import hashlib
import json
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set, Tuple, Protocol
from urllib.parse import urlparse
import aiohttp
import feedparser
from bs4 import BeautifulSoup

# 数据源协议
class DataSource(Protocol):
    """数据源协议"""
    
    async def collect_data(self, keywords: List[str], limit: int = 50) -> List[Dict[str, Any]]:
        """收集数据"""
        ...
    
    def get_source_info(self) -> Dict[str, str]:
        """获取数据源信息"""
        ...

@dataclass
class DataItem:
    """数据项"""
    编号: str
    标题: str
    内容: str
    链接: str
    来源: str
    平台: str
    作者: Optional[str] = None
    发布时间: Optional[datetime] = None
    标签: List[str] = field(default_factory=list)
    指标: Dict[str, Any] = field(default_factory=dict)  # 点赞、转发、评论等
    原始数据: Dict[str, Any] = field(default_factory=dict)
    采集时间: datetime = field(default_factory=datetime.now)
    质量评分: float = 0.0
    相关性评分: float = 0.0
    情感评分: float = 0.0
    
    def __post_init__(self):
        if not self.编号:
            # 生成唯一ID
            content_hash = hashlib.md5(
                f"{self.标题}{self.内容}{self.链接}".encode('utf-8')
            ).hexdigest()
            self.编号 = f"{self.平台}_{content_hash[:12]}"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            '编号': self.编号,
            '标题': self.标题,
            '内容': self.内容,
            '链接': self.链接,
            '来源': self.来源,
            '平台': self.平台,
            '作者': self.作者,
            '发布时间': self.发布时间.isoformat() if self.发布时间 else None,
            '标签': self.标签,
            '指标': self.指标,
            '采集时间': self.采集时间.isoformat(),
            '质量评分': self.质量评分,
            '相关性评分': self.相关性评分,
            '情感评分': self.情感评分
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DataItem':
        """从字典创建"""
        item = cls(
            编号=data['编号'],
            标题=data['标题'],
            内容=data['内容'],
            链接=data['链接'],
            来源=data['来源'],
            平台=data['平台'],
            作者=data.get('作者'),
            标签=data.get('标签', []),
            指标=data.get('指标', {}),
            原始数据=data.get('原始数据', {}),
            质量评分=data.get('质量评分', 0.0),
            相关性评分=data.get('相关性评分', 0.0),
            情感评分=data.get('情感评分', 0.0)
        )
        
        if data.get('发布时间'):
            item.发布时间 = datetime.fromisoformat(data['发布时间'])
        if data.get('采集时间'):
            item.采集时间 = datetime.fromisoformat(data['采集时间'])
        
        return item

class BaseDataSource(ABC):
    """数据源基类"""
    
    def __init__(self, name: str, platform: str, config: Dict[str, Any] = None):
        self.名称 = name
        self.平台 = platform
        self.配置 = config or {}
        self.session: Optional[aiohttp.ClientSession] = None
        self.速率限制 = self.配置.get('rate_limit', 60)  # 每分钟请求数
        self.最后请求时间 = 0
        self.请求次数 = 0
        self.错误次数 = 0
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    @abstractmethod
    async def collect_data(self, keywords: List[str], limit: int = 50) -> List[DataItem]:
        """收集数据"""
        pass
    
    def get_source_info(self) -> Dict[str, str]:
        """获取数据源信息"""
        return {
            'name': self.名称,
            'platform': self.平台,
            'rate_limit': str(self.速率限制),
            'request_count': str(self.请求次数),
            'error_count': str(self.错误次数)
        }
    
    async def _rate_limit_check(self):
        """速率限制检查"""
        current_time = time.time()
        if current_time - self.最后请求时间 < 60 / self.速率限制:
            sleep_time = 60 / self.速率限制 - (current_time - self.最后请求时间)
            await asyncio.sleep(sleep_time)
        
        self.最后请求时间 = time.time()
        self.请求次数 += 1
    
    def _clean_text(self, text: str) -> str:
        """清理文本"""
        if not text:
            return ""
        
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        # 移除多余空白
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
        
        return text.strip()
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        # 简单的中文关键词提取
        keywords = re.findall(r'[\u4e00-\u9fff]{2,}', text)
        return list(set(keywords))[:10]

class WeiboDataSource(BaseDataSource):
    """微博数据源"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__("微博热搜", "weibo", config)
    
    async def collect_data(self, keywords: List[str], limit: int = 50) -> List[DataItem]:
        """收集微博数据"""
        await self._rate_limit_check()
        
        items = []
        
        try:
            # 模拟微博热搜数据收集
            for i, keyword in enumerate(keywords[:limit]):
                if len(items) >= limit:
                    break
                
                # 生成模拟数据
                item = DataItem(
                    编号=f"weibo_{hashlib.md5(keyword.encode()).hexdigest()[:12]}",
                    标题=f"关于{keyword}的热门讨论",
                    内容=f"这是关于{keyword}的热门微博内容，包含了用户的讨论和观点。内容涉及最新动态、用户反馈和相关话题。",
                    链接=f"https://weibo.com/search?q={keyword}",
                    来源="微博热搜",
                    平台="weibo",
                    作者=f"用户{i+1}",
                    发布时间=datetime.now() - timedelta(hours=i),
                    标签=[keyword, "热搜", "讨论"],
                    指标={
                        "likes": 1000 + i * 100,
                        "reposts": 500 + i * 50,
                        "comments": 200 + i * 20
                    }
                )
                
                items.append(item)
            
            print(f"微博数据源收集到 {len(items)} 条数据")
            
        except Exception as e:
            self.错误次数 += 1
            print(f"微博数据收集失败: {e}")
        
        return items

class ZhihuDataSource(BaseDataSource):
    """知乎数据源"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__("知乎热榜", "zhihu", config)
    
    async def collect_data(self, keywords: List[str], limit: int = 50) -> List[DataItem]:
        """收集知乎数据"""
        await self._rate_limit_check()
        
        items = []
        
        try:
            # 模拟知乎数据收集
            for i, keyword in enumerate(keywords[:limit]):
                if len(items) >= limit:
                    break
                
                item = DataItem(
                    编号=f"zhihu_{hashlib.md5(keyword.encode()).hexdigest()[:12]}",
                    标题=f"如何看待{keyword}？",
                    内容=f"这是一个关于{keyword}的知乎问题，汇集了专业人士和普通用户的深度分析和见解。内容包含多个角度的解答和讨论。",
                    链接=f"https://zhihu.com/search?q={keyword}",
                    来源="知乎热榜",
                    平台="zhihu",
                    作者=f"知乎用户{i+1}",
                    发布时间=datetime.now() - timedelta(hours=i*2),
                    标签=[keyword, "问答", "深度"],
                    指标={
                        "upvotes": 800 + i * 80,
                        "views": 5000 + i * 500,
                        "answers": 50 + i * 5
                    }
                )
                
                items.append(item)
            
            print(f"知乎数据源收集到 {len(items)} 条数据")
            
        except Exception as e:
            self.错误次数 += 1
            print(f"知乎数据收集失败: {e}")
        
        return items

class NewsDataSource(BaseDataSource):
    """新闻数据源"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__("新闻资讯", "news", config)
        self.rss_feeds = config.get('rss_feeds', []) if config else []
    
    async def collect_data(self, keywords: List[str], limit: int = 50) -> List[DataItem]:
        """收集新闻数据"""
        await self._rate_limit_check()
        
        items = []
        
        try:
            # 模拟新闻数据收集
            for i, keyword in enumerate(keywords[:limit]):
                if len(items) >= limit:
                    break
                
                item = DataItem(
                    编号=f"news_{hashlib.md5(keyword.encode()).hexdigest()[:12]}",
                    标题=f"{keyword}相关新闻报道",
                    内容=f"这是一篇关于{keyword}的新闻报道，提供了最新的事实信息、背景分析和专家观点。报道内容客观、准确、及时。",
                    链接=f"https://news.example.com/search?q={keyword}",
                    来源="新闻网站",
                    平台="news",
                    作者="记者",
                    发布时间=datetime.now() - timedelta(hours=i*3),
                    标签=[keyword, "新闻", "资讯"],
                    指标={
                        "reads": 2000 + i * 200,
                        "shares": 100 + i * 10
                    }
                )
                
                items.append(item)
            
            print(f"新闻数据源收集到 {len(items)} 条数据")
            
        except Exception as e:
            self.错误次数 += 1
            print(f"新闻数据收集失败: {e}")
        
        return items

class TrendAnalyzer:
    """趋势分析器"""
    
    def __init__(self):
        self.trend_cache: Dict[str, Any] = {}
        self.keyword_frequency: Dict[str, int] = {}
        self.platform_stats: Dict[str, Dict[str, Any]] = {}
    
    def analyze_trends(self, data_items: List[DataItem], time_window: int = 24) -> Dict[str, Any]:
        """分析趋势"""
        if not data_items:
            return {}
        
        # 时间窗口过滤
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        recent_items = [
            item for item in data_items 
            if item.publish_time and item.publish_time > cutoff_time
        ]
        
        # 关键词频率分析
        keyword_freq = self._analyze_keyword_frequency(recent_items)
        
        # 平台分布分析
        platform_dist = self._analyze_platform_distribution(recent_items)
        
        # 时间趋势分析
        time_trends = self._analyze_time_trends(recent_items)
        
        # 热点话题识别
        hot_topics = self._identify_hot_topics(recent_items)
        
        # 情感趋势分析
        sentiment_trends = self._analyze_sentiment_trends(recent_items)
        
        return {
            'analysis_time': datetime.now().isoformat(),
            'time_window_hours': time_window,
            'total_items': len(recent_items),
            'keyword_frequency': keyword_freq,
            'platform_distribution': platform_dist,
            'time_trends': time_trends,
            'hot_topics': hot_topics,
            'sentiment_trends': sentiment_trends,
            'trending_keywords': self._get_trending_keywords(keyword_freq),
            'engagement_metrics': self._analyze_engagement_metrics(recent_items)
        }
    
    def _analyze_keyword_frequency(self, items: List[DataItem]) -> Dict[str, int]:
        """分析关键词频率"""
        keyword_count = {}
        
        for item in items:
            # 从标题和内容中提取关键词
            text = f"{item.title} {item.content}"
            keywords = re.findall(r'[\u4e00-\u9fff]{2,}', text)
            
            for keyword in keywords:
                keyword_count[keyword] = keyword_count.get(keyword, 0) + 1
        
        # 返回前20个高频关键词
        return dict(sorted(keyword_count.items(), key=lambda x: x[1], reverse=True)[:20])
    
    def _analyze_platform_distribution(self, items: List[DataItem]) -> Dict[str, Any]:
        """分析平台分布"""
        platform_count = {}
        platform_engagement = {}
        
        for item in items:
            platform = item.platform
            platform_count[platform] = platform_count.get(platform, 0) + 1
            
            # 计算平台参与度
            if platform not in platform_engagement:
                platform_engagement[platform] = {'total_engagement': 0, 'items': 0}
            
            engagement = sum(item.metrics.values()) if item.metrics else 0
            platform_engagement[platform]['total_engagement'] += engagement
            platform_engagement[platform]['items'] += 1
        
        # 计算平均参与度
        for platform in platform_engagement:
            stats = platform_engagement[platform]
            stats['avg_engagement'] = stats['total_engagement'] / max(stats['items'], 1)
        
        return {
            'count_distribution': platform_count,
            'engagement_stats': platform_engagement
        }
    
    def _analyze_time_trends(self, items: List[DataItem]) -> Dict[str, Any]:
        """分析时间趋势"""
        hourly_count = {}
        
        for item in items:
            if item.publish_time:
                hour = item.publish_time.hour
                hourly_count[hour] = hourly_count.get(hour, 0) + 1
        
        # 找出活跃时段
        if hourly_count:
            peak_hour = max(hourly_count.items(), key=lambda x: x[1])
            avg_hourly = sum(hourly_count.values()) / len(hourly_count)
        else:
            peak_hour = (0, 0)
            avg_hourly = 0
        
        return {
            'hourly_distribution': hourly_count,
            'peak_hour': peak_hour[0],
            'peak_count': peak_hour[1],
            'average_hourly': avg_hourly
        }
    
    def _identify_hot_topics(self, items: List[DataItem]) -> List[Dict[str, Any]]:
        """识别热点话题"""
        topic_metrics = {}
        
        for item in items:
            # 使用标题作为话题
            topic = item.title
            if topic not in topic_metrics:
                topic_metrics[topic] = {
                    'count': 0,
                    'total_engagement': 0,
                    'platforms': set(),
                    'latest_time': None
                }
            
            metrics = topic_metrics[topic]
            metrics['count'] += 1
            metrics['total_engagement'] += sum(item.metrics.values()) if item.metrics else 0
            metrics['platforms'].add(item.platform)
            
            if not metrics['latest_time'] or (item.publish_time and item.publish_time > metrics['latest_time']):
                metrics['latest_time'] = item.publish_time
        
        # 计算热度分数
        hot_topics = []
        for topic, metrics in topic_metrics.items():
            heat_score = metrics['count'] * 0.3 + metrics['total_engagement'] * 0.0001 + len(metrics['platforms']) * 0.2
            
            hot_topics.append({
                'topic': topic,
                'heat_score': heat_score,
                'mention_count': metrics['count'],
                'total_engagement': metrics['total_engagement'],
                'platform_count': len(metrics['platforms']),
                'platforms': list(metrics['platforms']),
                'latest_time': metrics['latest_time'].isoformat() if metrics['latest_time'] else None
            })
        
        # 按热度排序，返回前10个
        return sorted(hot_topics, key=lambda x: x['heat_score'], reverse=True)[:10]
    
    def _analyze_sentiment_trends(self, items: List[DataItem]) -> Dict[str, Any]:
        """分析情感趋势"""
        sentiment_count = {'positive': 0, 'neutral': 0, 'negative': 0}
        
        for item in items:
            # 简单的情感分析（基于关键词）
            text = f"{item.title} {item.content}".lower()
            
            positive_words = ['好', '棒', '优秀', '成功', '喜欢', '赞', '支持']
            negative_words = ['坏', '差', '失败', '讨厌', '反对', '问题', '错误']
            
            positive_score = sum(1 for word in positive_words if word in text)
            negative_score = sum(1 for word in negative_words if word in text)
            
            if positive_score > negative_score:
                sentiment_count['positive'] += 1
            elif negative_score > positive_score:
                sentiment_count['negative'] += 1
            else:
                sentiment_count['neutral'] += 1
        
        total = sum(sentiment_count.values())
        sentiment_ratio = {
            key: (count / total * 100) if total > 0 else 0
            for key, count in sentiment_count.items()
        }
        
        return {
            'sentiment_count': sentiment_count,
            'sentiment_ratio': sentiment_ratio,
            'dominant_sentiment': max(sentiment_count.items(), key=lambda x: x[1])[0] if total > 0 else 'neutral'
        }
    
    def _get_trending_keywords(self, keyword_freq: Dict[str, int]) -> List[Dict[str, Any]]:
        """获取趋势关键词"""
        trending = []
        
        for keyword, freq in list(keyword_freq.items())[:10]:
            # 计算趋势分数（这里简化为频率）
            trend_score = freq
            
            trending.append({
                'keyword': keyword,
                'frequency': freq,
                'trend_score': trend_score,
                'trend_direction': 'up' if trend_score > 5 else 'stable'
            })
        
        return trending
    
    def _analyze_engagement_metrics(self, items: List[DataItem]) -> Dict[str, Any]:
        """分析参与度指标"""
        total_engagement = 0
        engagement_by_platform = {}
        
        for item in items:
            engagement = sum(item.metrics.values()) if item.metrics else 0
            total_engagement += engagement
            
            platform = item.platform
            if platform not in engagement_by_platform:
                engagement_by_platform[platform] = []
            engagement_by_platform[platform].append(engagement)
        
        # 计算平均参与度
        avg_engagement = total_engagement / len(items) if items else 0
        
        # 计算各平台平均参与度
        platform_avg = {}
        for platform, engagements in engagement_by_platform.items():
            platform_avg[platform] = sum(engagements) / len(engagements) if engagements else 0
        
        return {
            'total_engagement': total_engagement,
            'average_engagement': avg_engagement,
            'platform_average': platform_avg,
            'high_engagement_threshold': avg_engagement * 2
        }

class DataDeduplicator:
    """数据去重器"""
    
    def __init__(self, similarity_threshold: float = 0.8):
        self.similarity_threshold = similarity_threshold
        self.seen_hashes: Set[str] = set()
        self.content_signatures: Dict[str, str] = {}
    
    def deduplicate(self, items: List[DataItem]) -> List[DataItem]:
        """去重数据"""
        unique_items = []
        duplicate_count = 0
        
        for item in items:
            if self._is_duplicate(item):
                duplicate_count += 1
                continue
            
            unique_items.append(item)
            self._add_to_cache(item)
        
        print(f"去重完成：原始 {len(items)} 条，去重后 {len(unique_items)} 条，移除重复 {duplicate_count} 条")
        return unique_items
    
    def _is_duplicate(self, item: DataItem) -> bool:
        """检查是否重复"""
        # 1. 精确匹配检查
        item_hash = self._generate_hash(item)
        if item_hash in self.seen_hashes:
            return True
        
        # 2. 内容相似度检查
        content_sig = self._generate_content_signature(item.content)
        for existing_sig in self.content_signatures.values():
            if self._calculate_similarity(content_sig, existing_sig) > self.similarity_threshold:
                return True
        
        # 3. URL检查
        if item.url and any(existing_item.url == item.url for existing_item in self.content_signatures):
            return True
        
        return False
    
    def _add_to_cache(self, item: DataItem):
        """添加到缓存"""
        item_hash = self._generate_hash(item)
        self.seen_hashes.add(item_hash)
        
        content_sig = self._generate_content_signature(item.content)
        self.content_signatures[item.id] = content_sig
    
    def _generate_hash(self, item: DataItem) -> str:
        """生成项目哈希"""
        content = f"{item.title}{item.content}{item.url}"
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def _generate_content_signature(self, content: str) -> str:
        """生成内容签名"""
        # 简化的内容签名：提取关键词并排序
        keywords = re.findall(r'[\u4e00-\u9fff]{2,}', content)
        return ''.join(sorted(set(keywords))[:10])
    
    def _calculate_similarity(self, sig1: str, sig2: str) -> float:
        """计算相似度"""
        if not sig1 or not sig2:
            return 0.0
        
        # 简单的字符级相似度
        common_chars = set(sig1) & set(sig2)
        total_chars = set(sig1) | set(sig2)
        
        return len(common_chars) / len(total_chars) if total_chars else 0.0

class EnhancedDataCollector:
    """增强数据收集器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.data_sources: Dict[str, BaseDataSource] = {}
        self.trend_analyzer = TrendAnalyzer()
        self.deduplicator = DataDeduplicator()
        self.collected_data: List[DataItem] = []
        self.stats = {
            'total_collected': 0,
            'total_deduplicated': 0,
            'collection_sessions': 0,
            'last_collection_time': None
        }
    
    def register_data_source(self, source_id: str, source: BaseDataSource):
        """注册数据源"""
        self.data_sources[source_id] = source
        print(f"注册数据源: {source_id} ({source.platform})")
    
    def remove_data_source(self, source_id: str):
        """移除数据源"""
        if source_id in self.data_sources:
            del self.data_sources[source_id]
            print(f"移除数据源: {source_id}")
    
    async def collect_data_parallel(self, keywords: List[str], 
                                  source_ids: Optional[List[str]] = None,
                                  limit_per_source: int = 50) -> List[DataItem]:
        """并行收集数据"""
        if not keywords:
            print("警告：未提供关键词")
            return []
        
        # 确定要使用的数据源
        if source_ids:
            sources_to_use = {sid: source for sid, source in self.data_sources.items() if sid in source_ids}
        else:
            sources_to_use = self.data_sources
        
        if not sources_to_use:
            print("警告：没有可用的数据源")
            return []
        
        print(f"开始并行收集数据，关键词: {keywords}，数据源: {list(sources_to_use.keys())}")
        
        # 并行收集
        collection_tasks = []
        for source_id, source in sources_to_use.items():
            async with source:
                task = asyncio.create_task(
                    self._collect_from_source(source, keywords, limit_per_source)
                )
                collection_tasks.append((source_id, task))
        
        # 等待所有任务完成
        all_items = []
        for source_id, task in collection_tasks:
            try:
                items = await task
                all_items.extend(items)
                print(f"数据源 {source_id} 收集完成: {len(items)} 条")
            except Exception as e:
                print(f"数据源 {source_id} 收集失败: {e}")
        
        # 去重
        unique_items = self.deduplicator.deduplicate(all_items)
        
        # 质量评估
        scored_items = self._assess_data_quality(unique_items, keywords)
        
        # 更新统计信息
        self.stats['total_collected'] += len(all_items)
        self.stats['total_deduplicated'] += len(unique_items)
        self.stats['collection_sessions'] += 1
        self.stats['last_collection_time'] = datetime.now()
        
        # 保存到内存
        self.collected_data.extend(scored_items)
        
        print(f"数据收集完成：原始 {len(all_items)} 条，去重后 {len(unique_items)} 条")
        
        return scored_items
    
    async def _collect_from_source(self, source: BaseDataSource, 
                                 keywords: List[str], limit: int) -> List[DataItem]:
        """从单个数据源收集数据"""
        try:
            return await source.collect_data(keywords, limit)
        except Exception as e:
            print(f"数据源 {source.名称} 收集失败: {e}")
            return []
    
    def _assess_data_quality(self, items: List[DataItem], keywords: List[str]) -> List[DataItem]:
        """评估数据质量"""
        for item in items:
            # 计算相关性分数
            item.relevance_score = self._calculate_relevance_score(item, keywords)
            
            # 计算质量分数
            item.quality_score = self._calculate_quality_score(item)
            
            # 简单的情感分析
            item.sentiment_score = self._calculate_sentiment_score(item)
        
        return items
    
    def _calculate_relevance_score(self, item: DataItem, keywords: List[str]) -> float:
        """计算相关性分数"""
        text = f"{item.title} {item.content}".lower()
        
        # 关键词匹配分数
        keyword_matches = sum(1 for keyword in keywords if keyword.lower() in text)
        keyword_score = keyword_matches / len(keywords) if keywords else 0
        
        # 内容长度分数（适中长度得分更高）
        content_length = len(item.content)
        if 100 <= content_length <= 1000:
            length_score = 1.0
        elif content_length < 100:
            length_score = content_length / 100
        else:
            length_score = max(0.5, 1000 / content_length)
        
        # 综合分数
        return (keyword_score * 0.7 + length_score * 0.3)
    
    def _calculate_quality_score(self, item: DataItem) -> float:
        """计算质量分数"""
        score = 0.0
        
        # 标题质量
        if item.title and len(item.title.strip()) > 5:
            score += 0.2
        
        # 内容质量
        if item.content and len(item.content.strip()) > 50:
            score += 0.3
        
        # URL有效性
        if item.url and self._is_valid_url(item.url):
            score += 0.1
        
        # 时间信息
        if item.publish_time:
            score += 0.1
        
        # 作者信息
        if item.author:
            score += 0.1
        
        # 参与度指标
        if item.metrics and sum(item.metrics.values()) > 0:
            score += 0.2
        
        return min(score, 1.0)
    
    def _calculate_sentiment_score(self, item: DataItem) -> float:
        """计算情感分数"""
        text = f"{item.title} {item.content}".lower()
        
        positive_words = ['好', '棒', '优秀', '成功', '喜欢', '赞', '支持', '满意']
        negative_words = ['坏', '差', '失败', '讨厌', '反对', '问题', '错误', '不满']
        
        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        
        if positive_count + negative_count == 0:
            return 0.0  # 中性
        
        return (positive_count - negative_count) / (positive_count + negative_count)
    
    def _is_valid_url(self, url: str) -> bool:
        """检查URL有效性"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def analyze_collected_data(self, time_window: int = 24) -> Dict[str, Any]:
        """分析收集的数据"""
        return self.trend_analyzer.analyze_trends(self.collected_data, time_window)
    
    def get_high_quality_data(self, min_quality_score: float = 0.6, 
                            min_relevance_score: float = 0.5) -> List[DataItem]:
        """获取高质量数据"""
        return [
            item for item in self.collected_data
            if item.quality_score >= min_quality_score and item.relevance_score >= min_relevance_score
        ]
    
    def get_trending_data(self, limit: int = 20) -> List[DataItem]:
        """获取趋势数据"""
        # 按参与度和时间排序
        sorted_data = sorted(
            self.collected_data,
            key=lambda x: (sum(x.metrics.values()) if x.metrics else 0, x.publish_time or datetime.min),
            reverse=True
        )
        
        return sorted_data[:limit]
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self.stats,
            'current_data_count': len(self.collected_data),
            'data_sources_count': len(self.data_sources),
            'data_sources': {sid: source.get_source_info() for sid, source in self.data_sources.items()}
        }
    
    def clear_data(self, older_than_hours: Optional[int] = None):
        """清理数据"""
        if older_than_hours:
            cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
            self.collected_data = [
                item for item in self.collected_data
                if item.collected_at > cutoff_time
            ]
        else:
            self.collected_data.clear()
        
        print(f"数据清理完成，当前数据量: {len(self.collected_data)}")

# 工厂函数
def create_default_collector() -> EnhancedDataCollector:
    """创建默认的数据收集器"""
    collector = EnhancedDataCollector()
    
    # 注册默认数据源
    collector.register_data_source('weibo', WeiboDataSource())
    collector.register_data_source('zhihu', ZhihuDataSource())
    collector.register_data_source('news', NewsDataSource())
    
    return collector

# 测试函数
async def test_enhanced_data_collector():
    """测试增强数据收集器"""
    print("=== 增强数据收集器测试 ===")
    
    # 创建收集器
    collector = create_default_collector()
    
    # 测试数据收集
    keywords = ["人工智能", "机器学习", "深度学习"]
    
    try:
        # 并行收集数据
        collected_data = await collector.collect_data_parallel(
            keywords=keywords,
            limit_per_source=10
        )
        
        print(f"\n收集结果:")
        print(f"总数据量: {len(collected_data)}")
        
        # 显示部分数据
        for i, item in enumerate(collected_data[:3]):
            print(f"\n数据项 {i+1}:")
            print(f"  标题: {item.title}")
            print(f"  平台: {item.platform}")
            print(f"  质量分数: {item.quality_score:.2f}")
            print(f"  相关性分数: {item.relevance_score:.2f}")
            print(f"  情感分数: {item.sentiment_score:.2f}")
        
        # 趋势分析
        trend_analysis = collector.analyze_collected_data()
        print(f"\n=== 趋势分析 ===")
        print(f"分析时间: {trend_analysis.get('analysis_time', 'N/A')}")
        print(f"数据项数量: {trend_analysis.get('total_items', 0)}")
        
        # 热点话题
        hot_topics = trend_analysis.get('hot_topics', [])
        if hot_topics:
            print(f"\n热点话题 (前3个):")
            for i, topic in enumerate(hot_topics[:3]):
                print(f"  {i+1}. {topic['topic'][:50]}... (热度: {topic['heat_score']:.2f})")
        
        # 关键词频率
        keyword_freq = trend_analysis.get('keyword_frequency', {})
        if keyword_freq:
            print(f"\n高频关键词 (前5个):")
            for keyword, freq in list(keyword_freq.items())[:5]:
                print(f"  {keyword}: {freq}次")
        
        # 获取高质量数据
        high_quality_data = collector.get_high_quality_data()
        print(f"\n高质量数据: {len(high_quality_data)} 条")
        
        # 获取趋势数据
        trending_data = collector.get_trending_data(limit=5)
        print(f"趋势数据: {len(trending_data)} 条")
        
        # 统计信息
        stats = collector.get_stats()
        print(f"\n=== 统计信息 ===")
        print(f"总收集数据: {stats['total_collected']}")
        print(f"去重后数据: {stats['total_deduplicated']}")
        print(f"收集会话: {stats['collection_sessions']}")
        print(f"数据源数量: {stats['data_sources_count']}")
        
    except Exception as e:
        print(f"测试失败: {e}")

if __name__ == "__main__":
    asyncio.run(test_enhanced_data_collector())