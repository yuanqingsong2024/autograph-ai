"""
热点话题爬虫服务
从各大平台抓取热点话题
"""
import aiohttp
import asyncio
from typing import List, Dict, Any
from datetime import datetime, timedelta
import json
import re
from bs4 import BeautifulSoup

import logging
logger = logging.getLogger(__name__)


class TrendingCrawler:
    """热点话题爬虫"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def fetch_all_trending(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        抓取所有平台的热点话题
        """
        results = {}
        
        # 并行抓取
        tasks = [
            self.fetch_weibo_trending(),
            self.fetch_baidu_trending(),
            self.fetch_zhihu_trending()
        ]
        
        weibo, baidu, zhihu = await asyncio.gather(*tasks, return_exceptions=True)
        
        if not isinstance(weibo, Exception):
            results['weibo'] = weibo
        if not isinstance(baidu, Exception):
            results['baidu'] = baidu
        if not isinstance(zhihu, Exception):
            results['zhihu'] = zhihu
        
        return results
    
    async def fetch_weibo_trending(self) -> List[Dict[str, Any]]:
        """
        抓取微博热搜
        注意：这是模拟数据，实际需要使用微博API或爬虫
        """
        # 模拟数据（实际应该调用微博API或爬虫）
        mock_data = [
            {
                'title': 'AI技术最新突破',
                'description': '人工智能领域取得重大进展',
                'category': '科技',
                'heat_index': 98,
                'rank': 1,
                'trend': 'up',
                'keywords': ['AI', '人工智能', '技术'],
                'source_url': 'https://weibo.com/hot/1'
            },
            {
                'title': '年终奖发放标准',
                'description': '各行业年终奖发放情况调查',
                'category': '职场',
                'heat_index': 95,
                'rank': 2,
                'trend': 'up',
                'keywords': ['年终奖', '职场', '薪资'],
                'source_url': 'https://weibo.com/hot/2'
            },
            {
                'title': '冬季养生指南',
                'description': '专家分享冬季养生小贴士',
                'category': '健康',
                'heat_index': 88,
                'rank': 3,
                'trend': 'stable',
                'keywords': ['养生', '健康', '冬季'],
                'source_url': 'https://weibo.com/hot/3'
            }
        ]
        
        return mock_data
    
    async def fetch_baidu_trending(self) -> List[Dict[str, Any]]:
        """
        抓取百度热搜
        注意：这是模拟数据，实际需要使用百度API或爬虫
        """
        mock_data = [
            {
                'title': '新能源汽车销量创新高',
                'description': '新能源汽车市场持续火爆',
                'category': '汽车',
                'heat_index': 92,
                'rank': 1,
                'trend': 'up',
                'keywords': ['新能源', '汽车', '销量'],
                'source_url': 'https://top.baidu.com/1'
            },
            {
                'title': '教育改革新政策',
                'description': '教育部发布最新改革方案',
                'category': '教育',
                'heat_index': 89,
                'rank': 2,
                'trend': 'new',
                'keywords': ['教育', '改革', '政策'],
                'source_url': 'https://top.baidu.com/2'
            }
        ]
        
        return mock_data
    
    async def fetch_zhihu_trending(self) -> List[Dict[str, Any]]:
        """
        抓取知乎热榜
        注意：这是模拟数据，实际需要使用知乎API或爬虫
        """
        mock_data = [
            {
                'title': '如何提升工作效率',
                'description': '分享实用的工作效率提升方法',
                'category': '职场',
                'heat_index': 85,
                'rank': 1,
                'trend': 'stable',
                'keywords': ['效率', '工作', '方法'],
                'source_url': 'https://zhihu.com/hot/1'
            },
            {
                'title': '程序员如何保持健康',
                'description': '程序员健康生活指南',
                'category': '健康',
                'heat_index': 82,
                'rank': 2,
                'trend': 'up',
                'keywords': ['程序员', '健康', '生活'],
                'source_url': 'https://zhihu.com/hot/2'
            }
        ]
        
        return mock_data
    
    async def save_trending_topics(
        self,
        topics: List[Dict[str, Any]],
        source: str
    ) -> int:
        """
        保存热点话题到数据库
        """
        saved_count = 0
        
        for topic in topics:
            try:
                # 检查是否已存在
                check_query = """
                    SELECT id FROM trending_topics
                    WHERE source = ? AND title = ?
                """
                
                existing = self.db.execute_query(
                    check_query,
                    [source, topic['title']]
                )
                
                if existing:
                    # 更新现有记录
                    update_query = """
                        UPDATE trending_topics
                        SET heat_index = ?,
                            rank_position = ?,
                            trend = ?,
                            updated_at = ?
                        WHERE id = ?
                    """
                    
                    self.db.execute_update(update_query, [
                        topic.get('heat_index', 0),
                        topic.get('rank', 0),
                        topic.get('trend', 'stable'),
                        datetime.now().isoformat(),
                        existing[0]['id']
                    ])
                else:
                    # 插入新记录
                    insert_query = """
                        INSERT INTO trending_topics (
                            title, description, category, source,
                            source_url, heat_index, rank_position, trend,
                            keywords, tags, trending_at, expires_at,
                            status, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    
                    # 设置过期时间（7天后）
                    expires_at = datetime.now() + timedelta(days=7)
                    
                    self.db.execute_update(insert_query, [
                        topic['title'],
                        topic.get('description', ''),
                        topic.get('category', '其他'),
                        source,
                        topic.get('source_url', ''),
                        topic.get('heat_index', 0),
                        topic.get('rank', 0),
                        topic.get('trend', 'stable'),
                        json.dumps(topic.get('keywords', [])),
                        json.dumps(topic.get('keywords', [])),  # tags 使用 keywords
                        datetime.now().isoformat(),
                        expires_at.isoformat(),
                        'active',
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ])
                
                saved_count += 1
            
            except Exception as e:
                logger.error(f"保存话题失败: {topic.get('title', 'unknown')} - {str(e)}")
                continue
        
        return saved_count
    
    async def update_all_trending(self) -> Dict[str, int]:
        """
        更新所有平台的热点话题
        """
        results = {}
        
        # 抓取所有平台
        all_trending = await self.fetch_all_trending()
        
        # 保存到数据库
        for source, topics in all_trending.items():
            count = await self.save_trending_topics(topics, source)
            results[source] = count
        
        # 清理过期话题
        await self.cleanup_expired_topics()
        
        return results
    
    async def cleanup_expired_topics(self) -> int:
        """
        清理过期的热点话题
        """
        query = """
            UPDATE trending_topics
            SET status = 'expired'
            WHERE expires_at < CURRENT_TIMESTAMP
            AND status = 'active'
        """
        
        return self.db.execute_update(query, [])
    
    async def get_topic_suggestions(
        self,
        keyword: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        根据关键词获取话题建议
        """
        query = """
            SELECT id, title, description, category, heat_index
            FROM trending_topics
            WHERE status = 'active'
            AND (title LIKE ? OR description LIKE ? OR keywords LIKE ?)
            ORDER BY heat_index DESC
            LIMIT ?
        """
        
        search_term = f"%{keyword}%"
        results = self.db.execute_query(
            query,
            [search_term, search_term, search_term, limit]
        )
        
        return results if results else []


# 定时任务：每小时更新热点话题
async def scheduled_update_trending(db_manager):
    """
    定时更新热点话题（应该由 Celery 或其他任务调度器调用）
    """
    async with TrendingCrawler(db_manager) as crawler:
        results = await crawler.update_all_trending()
        logger.info(f"热点话题更新完成: {results}")
        return results
