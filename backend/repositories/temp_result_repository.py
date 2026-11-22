#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
临时采集结果数据访问层

提供临时采集结果的数据库操作接口
用于存储采集任务完成后的临时结果，等待用户筛选保留

需求: 5.1, 5.5
"""

import json
from backend.core import compat_db
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Any
from pathlib import Path

from backend.core.database_config import db_manager

import logging
logger = logging.getLogger(__name__)


class TempResultRepository:
    """临时采集结果数据访问层"""
    
    # 默认过期时间（小时）
    DEFAULT_EXPIRY_HOURS = 24
    
    def __init__(self, db_path: str = None):
        """
        初始化临时结果仓库
        
        Args:
            db_path: 数据库路径，如果为None则使用默认配置
        """
        self.db_manager = db_manager
        # QA R4 BUG-024: 显式路径优先；否则 SQLite 用配置文件，PostgreSQL 走应用引擎
        if db_path:
            self.db_path = db_path
        elif getattr(self.db_manager, "db_type", "sqlite") == "sqlite":
            self.db_path = str(self.db_manager.config.sqlite_path)
        else:
            self.db_path = None

    def _get_connection(self):
        """获取数据库连接（应用配置的 SQLAlchemy 引擎）"""
        return compat_db.connect(self.db_path)
    
    def generate_session_id(self) -> str:
        """生成新的会话ID"""
        return str(uuid.uuid4())
    
    def create(self, result_data: Dict[str, Any], user_id: int, session_id: str = None) -> Dict[str, Any]:
        """
        创建临时采集结果记录
        
        Args:
            result_data: 采集结果数据
            user_id: 用户ID
            session_id: 会话ID，如果为None则自动生成
            
        Returns:
            创建的记录
        """
        if session_id is None:
            session_id = self.generate_session_id()
        
        # 计算过期时间
        # BUG-COLLECT-TZ-01 缺陷 B 修复：过期时间统一 UTC（aware，isoformat 带 +00:00），
        # 与 PG 会话时区（core/db_timezone.py 强制 UTC）及 SQLite CURRENT_TIMESTAMP（UTC 语义）对齐。
        # 旧写法 datetime.now()（进程本地 naive）写入无时区墙钟字面量，判定结果依赖进程时区
        # （PG UTC 存 vs 本地 CST 读 → 提前 8 小时误判过期；反向 → 晚 8 小时）。
        expires_at = datetime.now(timezone.utc) + timedelta(hours=self.DEFAULT_EXPIRY_HOURS)
        
        # 提取数据
        title = result_data.get('title', '')
        content = result_data.get('content', '')
        source = result_data.get('source', '')
        source_url = result_data.get('source_url', '')
        author = result_data.get('author', '')
        images = result_data.get('images', [])
        featured_image = result_data.get('featured_image')
        metadata = result_data.get('metadata', {})
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            query = """
            INSERT INTO temp_collection_results (
                session_id, user_id, title, content, source, source_url,
                author, images, featured_image, metadata, created_at, expires_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            cursor.execute(query, (
                session_id,
                user_id,
                title,
                content,
                source,
                source_url,
                author,
                json.dumps(images, ensure_ascii=False) if images else None,
                json.dumps(featured_image, ensure_ascii=False) if featured_image else None,
                json.dumps(metadata, ensure_ascii=False) if metadata else None,
                datetime.now().isoformat(),
                expires_at.isoformat()
            ))
            
            result_id = cursor.lastrowid
            conn.commit()
            
            return self.get_by_id(result_id)
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"创建临时结果失败: {str(e)}")
        finally:
            conn.close()

    def create_batch(self, results: List[Dict[str, Any]], user_id: int, session_id: str = None) -> List[Dict[str, Any]]:
        """
        批量创建临时采集结果记录
        
        Args:
            results: 采集结果列表
            user_id: 用户ID
            session_id: 会话ID，如果为None则自动生成
            
        Returns:
            创建的记录列表
        """
        if session_id is None:
            session_id = self.generate_session_id()
        
        created_results = []
        for result_data in results:
            created = self.create(result_data, user_id, session_id)
            if created:
                created_results.append(created)
        
        return created_results
    
    def get_by_id(self, result_id: int) -> Optional[Dict[str, Any]]:
        """
        根据ID获取临时结果
        
        Args:
            result_id: 结果ID
            
        Returns:
            结果记录或None
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            query = """
            SELECT id, session_id, user_id, title, content, source, source_url,
                   author, images, featured_image, metadata, created_at, expires_at
            FROM temp_collection_results
            WHERE id = ?
            """
            
            cursor.execute(query, (result_id,))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            return self._row_to_dict(row)
            
        finally:
            conn.close()
    
    def get_by_session(self, session_id: str, user_id: int = None) -> List[Dict[str, Any]]:
        """
        根据会话ID获取所有临时结果
        
        Args:
            session_id: 会话ID
            user_id: 用户ID（可选，用于验证会话所有权）
            
        Returns:
            结果列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                query = """
                SELECT id, session_id, user_id, title, content, source, source_url,
                       author, images, featured_image, metadata, created_at, expires_at
                FROM temp_collection_results
                WHERE session_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """
                cursor.execute(query, (session_id, user_id))
            else:
                query = """
                SELECT id, session_id, user_id, title, content, source, source_url,
                       author, images, featured_image, metadata, created_at, expires_at
                FROM temp_collection_results
                WHERE session_id = ?
                ORDER BY created_at DESC
                """
                cursor.execute(query, (session_id,))
            
            rows = cursor.fetchall()
            return [self._row_to_dict(row) for row in rows]
            
        finally:
            conn.close()
    
    def get_by_user(self, user_id: int, include_expired: bool = False) -> List[Dict[str, Any]]:
        """
        获取用户的所有临时结果
        
        Args:
            user_id: 用户ID
            include_expired: 是否包含已过期的结果
            
        Returns:
            结果列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if include_expired:
                query = """
                SELECT id, session_id, user_id, title, content, source, source_url,
                       author, images, featured_image, metadata, created_at, expires_at
                FROM temp_collection_results
                WHERE user_id = ?
                ORDER BY created_at DESC
                """
                cursor.execute(query, (user_id,))
            else:
                query = """
                SELECT id, session_id, user_id, title, content, source, source_url,
                       author, images, featured_image, metadata, created_at, expires_at
                FROM temp_collection_results
                WHERE user_id = ? AND expires_at > ?
                ORDER BY created_at DESC
                """
                cursor.execute(query, (user_id, datetime.now(timezone.utc).isoformat()))
            
            rows = cursor.fetchall()
            return [self._row_to_dict(row) for row in rows]
            
        finally:
            conn.close()
    
    def get_by_ids(self, result_ids: List[int], user_id: int = None, session_id: str = None) -> List[Dict[str, Any]]:
        """
        根据ID列表获取多个临时结果
        
        Args:
            result_ids: 结果ID列表
            user_id: 用户ID（可选，用于验证所有权）
            
        Returns:
            结果列表
        """
        if not result_ids:
            return []
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            placeholders = ','.join(['?' for _ in result_ids])
            
            if user_id is not None:
                query = f"""
                SELECT id, session_id, user_id, title, content, source, source_url,
                       author, images, featured_image, metadata, created_at, expires_at
                FROM temp_collection_results
                WHERE id IN ({placeholders}) AND user_id = ?
                {"AND session_id = ?" if session_id is not None else ""}
                ORDER BY created_at DESC
                """
                params = result_ids + [user_id]
                if session_id is not None:
                    params.append(session_id)
                cursor.execute(query, params)
            else:
                query = f"""
                SELECT id, session_id, user_id, title, content, source, source_url,
                       author, images, featured_image, metadata, created_at, expires_at
                FROM temp_collection_results
                WHERE id IN ({placeholders})
                ORDER BY created_at DESC
                """
                cursor.execute(query, result_ids)
            
            rows = cursor.fetchall()
            return [self._row_to_dict(row) for row in rows]
            
        finally:
            conn.close()

    def delete_by_id(self, result_id: int, user_id: int = None) -> bool:
        """
        删除单个临时结果
        
        Args:
            result_id: 结果ID
            user_id: 用户ID（可选，用于验证所有权）
            
        Returns:
            是否删除成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                query = "DELETE FROM temp_collection_results WHERE id = ? AND user_id = ?"
                cursor.execute(query, (result_id, user_id))
            else:
                query = "DELETE FROM temp_collection_results WHERE id = ?"
                cursor.execute(query, (result_id,))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"删除临时结果失败: {str(e)}")
        finally:
            conn.close()
    
    def delete_by_session(self, session_id: str, user_id: int = None) -> int:
        """
        删除会话的所有临时结果
        
        Args:
            session_id: 会话ID
            user_id: 用户ID（可选，用于验证会话所有权）
            
        Returns:
            删除的记录数
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                query = "DELETE FROM temp_collection_results WHERE session_id = ? AND user_id = ?"
                cursor.execute(query, (session_id, user_id))
            else:
                query = "DELETE FROM temp_collection_results WHERE session_id = ?"
                cursor.execute(query, (session_id,))
            
            conn.commit()
            return cursor.rowcount
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"删除会话临时结果失败: {str(e)}")
        finally:
            conn.close()
    
    def delete_by_ids(self, result_ids: List[int], user_id: int = None) -> int:
        """
        批量删除临时结果
        
        Args:
            result_ids: 结果ID列表
            user_id: 用户ID（可选，用于验证所有权）
            
        Returns:
            删除的记录数
        """
        if not result_ids:
            return 0
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            placeholders = ','.join(['?' for _ in result_ids])
            
            if user_id is not None:
                query = f"DELETE FROM temp_collection_results WHERE id IN ({placeholders}) AND user_id = ?"
                cursor.execute(query, result_ids + [user_id])
            else:
                query = f"DELETE FROM temp_collection_results WHERE id IN ({placeholders})"
                cursor.execute(query, result_ids)
            
            conn.commit()
            return cursor.rowcount
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"批量删除临时结果失败: {str(e)}")
        finally:
            conn.close()
    
    def cleanup_expired(self) -> int:
        """
        清理过期的临时结果
        
        Returns:
            清理的记录数
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            query = "DELETE FROM temp_collection_results WHERE expires_at < ?"
            cursor.execute(query, (datetime.now(timezone.utc).isoformat(),))
            
            conn.commit()
            deleted_count = cursor.rowcount
            
            if deleted_count > 0:
                logger.info(f"🧹 已清理 {deleted_count} 条过期的临时采集结果")
            
            return deleted_count
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"清理过期结果失败: {str(e)}")
        finally:
            conn.close()
    
    def session_exists(self, session_id: str, user_id: int = None) -> bool:
        """
        检查会话是否存在
        
        Args:
            session_id: 会话ID
            user_id: 用户ID（可选）
            
        Returns:
            会话是否存在
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                query = "SELECT COUNT(*) FROM temp_collection_results WHERE session_id = ? AND user_id = ?"
                cursor.execute(query, (session_id, user_id))
            else:
                query = "SELECT COUNT(*) FROM temp_collection_results WHERE session_id = ?"
                cursor.execute(query, (session_id,))
            
            count = cursor.fetchone()[0]
            return count > 0
            
        finally:
            conn.close()
    
    def is_session_expired(self, session_id: str) -> bool:
        """
        检查会话是否已过期
        
        Args:
            session_id: 会话ID
            
        Returns:
            会话是否已过期
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            query = """
            SELECT MIN(expires_at) as min_expires
            FROM temp_collection_results
            WHERE session_id = ?
            """
            cursor.execute(query, (session_id,))
            row = cursor.fetchone()
            
            if not row or not row[0]:
                return True  # 会话不存在视为已过期

            # BUG-COLLECT-TZ-01 缺陷 B 修复：过期判定统一 UTC 基准。
            # - PG 列 timestamp without time zone 回读为 naive（无偏移）：其墙钟为 UTC
            #   （写入侧统一 UTC + 会话时区被 core/db_timezone.py 强制 UTC），显式补 UTC。
            # - SQLite TEXT 回读修复后写入的字符串带 +00:00（aware），直接用。
            # 旧写法 datetime.now()（进程本地 naive）与库内 UTC 墙钟字面量比较 →
            # 判定结果依赖进程时区（CST 进程提前 8 小时误判过期 / UTC 进程晚 8 小时）。
            expires_at = datetime.fromisoformat(row[0])
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            return datetime.now(timezone.utc) > expires_at
            
        finally:
            conn.close()
    
    def get_session_count(self, session_id: str, user_id: int = None) -> int:
        """
        获取会话中的结果数量
        
        Args:
            session_id: 会话ID
            user_id: 用户ID（可选）
            
        Returns:
            结果数量
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                query = "SELECT COUNT(*) FROM temp_collection_results WHERE session_id = ? AND user_id = ?"
                cursor.execute(query, (session_id, user_id))
            else:
                query = "SELECT COUNT(*) FROM temp_collection_results WHERE session_id = ?"
                cursor.execute(query, (session_id,))
            
            return cursor.fetchone()[0]
            
        finally:
            conn.close()

    def update(self, result_id: int, update_data: Dict[str, Any], user_id: int = None) -> Optional[Dict[str, Any]]:
        """
        更新临时结果
        
        Args:
            result_id: 结果ID
            update_data: 更新数据
            user_id: 用户ID（可选，用于验证所有权）
            
        Returns:
            更新后的记录或None
        """
        # 构建更新字段
        update_fields = []
        params = []
        
        field_mapping = {
            'title': 'title',
            'content': 'content',
            'source': 'source',
            'source_url': 'source_url',
            'author': 'author'
        }
        
        for key, column in field_mapping.items():
            if key in update_data:
                update_fields.append(f"{column} = ?")
                params.append(update_data[key])
        
        # JSON字段特殊处理
        if 'images' in update_data:
            update_fields.append("images = ?")
            params.append(json.dumps(update_data['images'], ensure_ascii=False) if update_data['images'] else None)
        
        if 'featured_image' in update_data:
            update_fields.append("featured_image = ?")
            params.append(json.dumps(update_data['featured_image'], ensure_ascii=False) if update_data['featured_image'] else None)
        
        if 'metadata' in update_data:
            update_fields.append("metadata = ?")
            params.append(json.dumps(update_data['metadata'], ensure_ascii=False) if update_data['metadata'] else None)
        
        if not update_fields:
            return self.get_by_id(result_id)
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                query = f"UPDATE temp_collection_results SET {', '.join(update_fields)} WHERE id = ? AND user_id = ?"
                params.extend([result_id, user_id])
            else:
                query = f"UPDATE temp_collection_results SET {', '.join(update_fields)} WHERE id = ?"
                params.append(result_id)
            
            cursor.execute(query, params)
            conn.commit()
            
            if cursor.rowcount == 0:
                return None
            
            return self.get_by_id(result_id)
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"更新临时结果失败: {str(e)}")
        finally:
            conn.close()
    
    def extend_expiry(self, session_id: str, hours: int = None, user_id: int = None) -> bool:
        """
        延长会话过期时间
        
        Args:
            session_id: 会话ID
            hours: 延长的小时数，默认使用DEFAULT_EXPIRY_HOURS
            user_id: 用户ID（可选）
            
        Returns:
            是否成功
        """
        if hours is None:
            hours = self.DEFAULT_EXPIRY_HOURS
        
        # BUG-COLLECT-TZ-01 缺陷 B 修复：延长过期时间统一 UTC（与 create/is_session_expired 一致）
        new_expires_at = datetime.now(timezone.utc) + timedelta(hours=hours)
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                query = "UPDATE temp_collection_results SET expires_at = ? WHERE session_id = ? AND user_id = ?"
                cursor.execute(query, (new_expires_at.isoformat(), session_id, user_id))
            else:
                query = "UPDATE temp_collection_results SET expires_at = ? WHERE session_id = ?"
                cursor.execute(query, (new_expires_at.isoformat(), session_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"延长过期时间失败: {str(e)}")
        finally:
            conn.close()
    
    def get_user_sessions(self, user_id: int, include_expired: bool = False) -> List[Dict[str, Any]]:
        """
        获取用户的所有会话信息
        
        Args:
            user_id: 用户ID
            include_expired: 是否包含已过期的会话
            
        Returns:
            会话信息列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if include_expired:
                query = """
                SELECT session_id, 
                       COUNT(*) as item_count,
                       MIN(created_at) as created_at,
                       MAX(expires_at) as expires_at
                FROM temp_collection_results
                WHERE user_id = ?
                GROUP BY session_id
                ORDER BY created_at DESC
                """
                cursor.execute(query, (user_id,))
            else:
                query = """
                SELECT session_id, 
                       COUNT(*) as item_count,
                       MIN(created_at) as created_at,
                       MAX(expires_at) as expires_at
                FROM temp_collection_results
                WHERE user_id = ? AND expires_at > ?
                GROUP BY session_id
                ORDER BY created_at DESC
                """
                cursor.execute(query, (user_id, datetime.now(timezone.utc).isoformat()))
            
            rows = cursor.fetchall()
            
            sessions = []
            for row in rows:
                sessions.append({
                    'session_id': row[0],
                    'item_count': row[1],
                    'created_at': row[2],
                    'expires_at': row[3]
                })
            
            return sessions
            
        finally:
            conn.close()
    
    def _row_to_dict(self, row) -> Dict[str, Any]:
        """
        将数据库行转换为字典
        
        Args:
            row: 数据库行
            
        Returns:
            字典格式的数据
        """
        # 解析JSON字段
        images = []
        featured_image = None
        metadata = {}
        
        if row['images']:
            try:
                images = json.loads(row['images'])
            except (json.JSONDecodeError, TypeError):
                images = []
        
        if row['featured_image']:
            try:
                featured_image = json.loads(row['featured_image'])
            except (json.JSONDecodeError, TypeError):
                featured_image = None
        
        if row['metadata']:
            try:
                metadata = json.loads(row['metadata'])
            except (json.JSONDecodeError, TypeError):
                metadata = {}
        
        return {
            'id': row['id'],
            'session_id': row['session_id'],
            'user_id': row['user_id'],
            'title': row['title'] or '',
            'content': row['content'] or '',
            'source': row['source'] or '',
            'source_url': row['source_url'] or '',
            'author': row['author'] or '',
            'images': images,
            'featured_image': featured_image,
            'metadata': metadata,
            'created_at': row['created_at'],
            'expires_at': row['expires_at']
        }


def get_temp_result_repository(db_path: str = None) -> TempResultRepository:
    """
    获取临时结果仓库实例
    
    Args:
        db_path: 数据库路径（可选）
        
    Returns:
        TempResultRepository实例
    """
    return TempResultRepository(db_path)
