#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
热门话题数据访问层

提供热门话题的数据库操作接口，支持 SQLite 和 PostgreSQL

Requirements: 1.1, 2.4
"""

from backend.core.db_path import get_sqlite_db_path
import hashlib
import logging
from backend.core import compat_db
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path

logger = logging.getLogger(__name__)


class TrendingRepository:
    """
    热门话题数据库仓库
    
    负责热门话题的 CRUD 操作，支持：
    - 获取所有活跃话题（按热度排序）
    - 按平台获取话题
    - 批量插入或更新话题（基于 source + source_id 去重）
    - 获取最后更新时间
    - 标记和删除过期话题
    """
    
    def __init__(self, db_path: str = None):
        """
        初始化仓库
        
        Args:
            db_path: 数据库路径，None 时使用默认路径
        """
        # QA R4 BUG-024: SQLite 时为文件路径；PostgreSQL 时为 None（走应用引擎）
        self.db_path = compat_db.resolve_db_path(str(db_path) if db_path else None)
        logger.info(f"TrendingRepository 初始化，数据库路径: {self.db_path}")
    
    def _get_connection(self) -> "compat_db.Connection":
        """获取数据库连接（应用配置的 SQLAlchemy 引擎）"""
        return compat_db.connect(self.db_path)
    
    async def get_all_topics(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        获取所有活跃的热门话题，按热度排序
        
        Args:
            limit: 返回数量限制
            
        Returns:
            话题列表
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            SELECT id, title, description, category, source, source_url, 
                   source_id, heat_index, rank_position, trend, status,
                   trending_at, expires_at, created_at, updated_at
            FROM trending_topics
            WHERE status = 'active'
            ORDER BY heat_index DESC, rank_position ASC
            LIMIT ?
            """
            
            cursor.execute(query, (limit,))
            rows = cursor.fetchall()
            conn.close()
            
            return [self._row_to_dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"获取热门话题失败: {str(e)}")
            return []
    
    async def get_topics_by_platform(
        self, 
        platform: str, 
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        获取指定平台的热门话题
        
        Args:
            platform: 平台名称（weibo, zhihu, baidu 等）
            limit: 返回数量限制
            
        Returns:
            话题列表
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            SELECT id, title, description, category, source, source_url, 
                   source_id, heat_index, rank_position, trend, status,
                   trending_at, expires_at, created_at, updated_at
            FROM trending_topics
            WHERE source = ? AND status = 'active'
            ORDER BY heat_index DESC, rank_position ASC
            LIMIT ?
            """
            
            cursor.execute(query, (platform, limit))
            rows = cursor.fetchall()
            conn.close()
            
            return [self._row_to_dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"获取平台 {platform} 热门话题失败: {str(e)}")
            return []

    async def upsert_topics(self, topics: List[Dict[str, Any]]) -> int:
        """
        批量插入或更新话题（基于 source + source_id 去重）
        
        **Property 3: Upsert prevents duplicate entries**
        使用 ON CONFLICT upsert 确保同一 (source, source_id) 只有一条记录
        
        Args:
            topics: 话题列表，每个话题包含：
                - title: 标题
                - platform/source: 平台
                - url/source_url: 来源链接
                - heatIndex/heat_index: 热度值
                - rank: 排名
                - description: 描述（可选）
                - category: 分类（可选）
                
        Returns:
            成功插入/更新的数量
        """
        if not topics:
            return 0
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            now = datetime.now().isoformat()
            params_list = []
            
            for topic in topics:
                try:
                    # 标准化字段名
                    title = topic.get('title', '')
                    platform = topic.get('platform') or topic.get('source', '')
                    url = topic.get('url') or topic.get('source_url', '')
                    heat_index = topic.get('heatIndex') or topic.get('heat_index', 0)
                    rank = topic.get('rank') or topic.get('rank_position', 0)
                    description = topic.get('description', '')
                    category = topic.get('category', '')
                    trend = topic.get('trend', 'stable')
                    
                    # 生成 source_id（基于标题和平台的 hash）
                    source_id = topic.get('source_id') or topic.get('id')
                    if not source_id:
                        source_id = self._generate_source_id(platform, title, url)
                    
                    params_list.append((
                        title, description, category, platform, url,
                        source_id, heat_index, rank, trend, now, now
                    ))
                    
                except Exception as e:
                    logger.warning(f"处理话题数据失败: {topic.get('title', 'unknown')}, 错误: {str(e)}")
                    continue
            
            query = """
            INSERT INTO trending_topics (
                title, description, category, source, source_url,
                source_id, heat_index, rank_position, trend, status,
                trending_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            ON CONFLICT (source, source_id) DO UPDATE SET
                title = excluded.title,
                description = excluded.description,
                category = excluded.category,
                source_url = excluded.source_url,
                heat_index = excluded.heat_index,
                rank_position = excluded.rank_position,
                trend = excluded.trend,
                status = 'active',
                trending_at = excluded.trending_at,
                updated_at = excluded.updated_at
            """
            # QA R4 BUG-024: INSERT OR REPLACE 仅 SQLite 支持；ON CONFLICT 在 SQLite(>=3.24) 与 PostgreSQL 通用
            
            if params_list:
                cursor.executemany(query, params_list)
                affected = cursor.rowcount
                # cursor.rowcount for executemany isn't always reliable for exact "upserted" count in sqlite 
                # depending on driver, but usually returns total changes. 
                # For INSERT OR REPLACE, it might count deletions + insertions.
                # simpler to assume success if no exception.
                # However, for checking sake let's just return len(params_list) as success roughly.
                success_count = len(params_list) 
                
                conn.commit()
            else:
                success_count = 0
            
            conn.close()
            
            logger.info(f"成功批量 upsert {success_count} 条话题")
            return success_count
            
        except Exception as e:
            logger.error(f"批量 upsert 话题失败: {str(e)}")
            return 0
    
    async def get_last_update_time(self) -> Optional[datetime]:
        """
        获取最后更新时间
        
        Returns:
            最后更新时间，如果没有数据则返回 None
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            SELECT MAX(updated_at) as last_update
            FROM trending_topics
            WHERE status = 'active'
            """
            
            cursor.execute(query)
            row = cursor.fetchone()
            conn.close()
            
            if row and row['last_update']:
                # 解析 ISO 格式时间字符串
                return datetime.fromisoformat(row['last_update'])
            
            return None
            
        except Exception as e:
            logger.error(f"获取最后更新时间失败: {str(e)}")
            return None
    
    async def is_data_stale(self, max_age_minutes: int = 30) -> bool:
        """
        检查数据是否过期
        
        Args:
            max_age_minutes: 最大数据年龄（分钟）
            
        Returns:
            True 如果数据过期或为空，False 如果数据新鲜
        """
        last_update = await self.get_last_update_time()
        
        if last_update is None:
            return True
        
        age = datetime.now() - last_update
        return age > timedelta(minutes=max_age_minutes)
    
    async def get_topic_count(self) -> int:
        """
        获取活跃话题数量
        
        Returns:
            活跃话题数量
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = "SELECT COUNT(*) as count FROM trending_topics WHERE status = 'active'"
            cursor.execute(query)
            row = cursor.fetchone()
            conn.close()
            
            return row['count'] if row else 0
            
        except Exception as e:
            logger.error(f"获取话题数量失败: {str(e)}")
            return 0
    
    async def mark_stale_topics(self, older_than: datetime):
        """
        标记过期话题为 expired 状态
        
        Args:
            older_than: 早于此时间的话题将被标记为过期
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            UPDATE trending_topics
            SET status = 'expired', updated_at = ?
            WHERE status = 'active' AND updated_at < ?
            """
            
            now = datetime.now().isoformat()
            cursor.execute(query, (now, older_than.isoformat()))
            
            affected = cursor.rowcount
            conn.commit()
            conn.close()
            
            if affected > 0:
                logger.info(f"标记 {affected} 条话题为过期")
            
        except Exception as e:
            logger.error(f"标记过期话题失败: {str(e)}")
    
    async def delete_expired_topics(self, older_than: datetime):
        """
        删除过期话题
        
        Args:
            older_than: 早于此时间的过期话题将被删除
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            DELETE FROM trending_topics
            WHERE status = 'expired' AND updated_at < ?
            """
            
            cursor.execute(query, (older_than.isoformat(),))
            
            affected = cursor.rowcount
            conn.commit()
            conn.close()
            
            if affected > 0:
                logger.info(f"删除 {affected} 条过期话题")
            
        except Exception as e:
            logger.error(f"删除过期话题失败: {str(e)}")
    
    async def clear_platform_topics(self, platform: str):
        """
        清除指定平台的所有话题（用于刷新前清理）
        
        Args:
            platform: 平台名称
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = "DELETE FROM trending_topics WHERE source = ?"
            cursor.execute(query, (platform,))
            
            affected = cursor.rowcount
            conn.commit()
            conn.close()
            
            logger.debug(f"清除平台 {platform} 的 {affected} 条话题")
            
        except Exception as e:
            logger.error(f"清除平台话题失败: {str(e)}")
    
    def _generate_source_id(self, platform: str, title: str, url: str) -> str:
        """
        生成话题唯一 ID
        
        Args:
            platform: 平台
            title: 标题
            url: URL
            
        Returns:
            唯一 ID
        """
        content = f"{platform}:{title}:{url}"
        return hashlib.md5(content.encode()).hexdigest()[:16]
    
    def _row_to_dict(self, row) -> Dict[str, Any]:
        """
        将数据库行转换为字典
        
        转换为前端期望的格式
        """
        return {
            'id': row['source_id'] or str(row['id']),
            'title': row['title'],
            'description': row['description'],
            'content': row['description'],  # 同时提供 content 字段
            'category': row['category'],
            'platform': row['source'],
            'url': row['source_url'],
            'heatIndex': row['heat_index'],
            'rank': row['rank_position'],
            'trend': row['trend'],
            'status': row['status'],
            'trendingAt': row['trending_at'],
            'expiresAt': row['expires_at'],
            'createdAt': row['created_at'],
            'updatedAt': row['updated_at']
        }


# 全局仓库实例
_trending_repository: Optional[TrendingRepository] = None


def get_trending_repository() -> TrendingRepository:
    """获取热门话题仓库实例"""
    global _trending_repository
    if _trending_repository is None:
        _trending_repository = TrendingRepository()
    return _trending_repository


def init_trending_repository(db_path: str = None) -> TrendingRepository:
    """
    初始化热门话题仓库
    
    Args:
        db_path: 数据库路径
        
    Returns:
        仓库实例
    """
    global _trending_repository
    _trending_repository = TrendingRepository(db_path)
    return _trending_repository
