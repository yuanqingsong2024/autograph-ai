#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
简化的内容数据访问层

使用SQLite数据库的同步操作
"""

import json
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path

from backend.services.content_analyzer import ContentStatsCalculator


class SimpleContentRepository:
    """简化的内容数据访问层"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            # 默认数据库路径
            project_root = Path(__file__).parent.parent.parent
            db_path = project_root / 'data' / 'autograph.db'
        self.db_path = str(db_path)
        self.stats_calculator = ContentStatsCalculator()
    
    def _get_connection(self):
        """获取数据库连接"""
        return sqlite3.connect(self.db_path)
    
    def create_content(self, content_data: Dict) -> Dict:
        """创建新的生成内容记录"""
        try:
            # 提取基本信息
            title = content_data.get('title', '')
            content = content_data.get('content', '')
            content_type = content_data.get('content_type', 'article')
            target_platform = content_data.get('target_platform', '')
            keywords = content_data.get('keywords', [])
            source_data_ids = content_data.get('source_data_ids', [])
            
            # 计算统计数据
            stats = self.stats_calculator.calculate_all_stats(content, title, keywords)
            
            # 执行插入
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            INSERT INTO generated_contents (
                title, content, content_type, target_platform, 
                word_count, char_count, sentence_count, paragraph_count,
                quality_score, quality_details, seo_score, seo_details,
                keywords, extracted_keywords, source_data_ids, status,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            cursor.execute(query, (
                title, content, content_type, target_platform,
                stats['word_count'], stats['char_count'], stats['sentence_count'], stats['paragraph_count'],
                stats['quality_score'], json.dumps(stats['quality_details'], ensure_ascii=False),
                stats['seo_score'], json.dumps(stats['seo_details'], ensure_ascii=False),
                json.dumps(keywords, ensure_ascii=False),
                json.dumps(stats['seo_details'].get('details', {}).get('primary_keywords', []), ensure_ascii=False),
                ','.join(map(str, source_data_ids)) if source_data_ids else '',
                'completed',
                datetime.now().isoformat(),
                datetime.now().isoformat()
            ))
            
            content_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            # 返回完整的内容记录
            return self.get_content_by_id(content_id)
            
        except Exception as e:
            raise Exception(f"创建内容失败: {str(e)}")
    
    def get_content_by_id(self, content_id: int) -> Optional[Dict]:
        """根据ID获取内容记录"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            SELECT id, title, content, content_type, target_platform,
                   word_count, char_count, sentence_count, paragraph_count,
                   quality_score, quality_details, seo_score, seo_details,
                   keywords, extracted_keywords, source_data_ids, status,
                   created_at, updated_at
            FROM generated_contents 
            WHERE id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
            """
            
            cursor.execute(query, (content_id,))
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return None
            
            return self._row_to_dict(row)
            
        except Exception as e:
            raise Exception(f"获取内容失败: {str(e)}")
    
    def get_content_list(self, 
                        user_id: Optional[int] = None,
                        page: int = 1, 
                        page_size: int = 20,
                        status: Optional[str] = None,
                        content_type: Optional[str] = None,
                        platform: Optional[str] = None) -> Dict:
        """获取生成内容列表"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 构建查询条件
            conditions = ["(is_deleted = 0 OR is_deleted IS NULL)"]
            params = []
            
            if status:
                conditions.append("status = ?")
                params.append(status)
            
            if content_type:
                conditions.append("content_type = ?")
                params.append(content_type)
            
            if platform:
                conditions.append("target_platform = ?")
                params.append(platform)
            
            where_clause = " AND ".join(conditions)
            
            # 计算总数
            count_query = f"""
            SELECT COUNT(*) FROM generated_contents 
            WHERE {where_clause}
            """
            
            cursor.execute(count_query, params)
            total = cursor.fetchone()[0]
            
            # 获取分页数据
            offset = (page - 1) * page_size
            
            list_query = f"""
            SELECT id, title, content, content_type, target_platform,
                   word_count, char_count, sentence_count, paragraph_count,
                   quality_score, quality_details, seo_score, seo_details,
                   keywords, extracted_keywords, source_data_ids, status,
                   created_at, updated_at
            FROM generated_contents 
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
            """
            
            cursor.execute(list_query, params + [page_size, offset])
            rows = cursor.fetchall()
            conn.close()
            
            items = [self._row_to_dict(row) for row in rows]
            
            return {
                'items': items,
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size
            }
            
        except Exception as e:
            raise Exception(f"获取内容列表失败: {str(e)}")
    
    def update_content_stats(self, content_id: int, content: str, title: str = "", keywords: List[str] = None) -> Optional[Dict]:
        """更新内容统计数据"""
        try:
            if keywords is None:
                keywords = []
            
            # 重新计算统计数据
            stats = self.stats_calculator.calculate_all_stats(content, title, keywords)
            
            # 更新数据库
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            UPDATE generated_contents 
            SET content = ?,
                title = ?,
                word_count = ?,
                char_count = ?,
                sentence_count = ?,
                paragraph_count = ?,
                quality_score = ?,
                quality_details = ?,
                seo_score = ?,
                seo_details = ?,
                keywords = ?,
                extracted_keywords = ?,
                updated_at = ?
            WHERE id = ?
            """
            
            cursor.execute(query, (
                content,
                title,
                stats['word_count'],
                stats['char_count'],
                stats['sentence_count'],
                stats['paragraph_count'],
                stats['quality_score'],
                json.dumps(stats['quality_details'], ensure_ascii=False),
                stats['seo_score'],
                json.dumps(stats['seo_details'], ensure_ascii=False),
                json.dumps(keywords, ensure_ascii=False),
                json.dumps(stats['seo_details'].get('details', {}).get('primary_keywords', []), ensure_ascii=False),
                datetime.now().isoformat(),
                content_id
            ))
            
            if cursor.rowcount == 0:
                conn.close()
                raise ValueError(f"Content with id {content_id} not found")
            
            conn.commit()
            conn.close()
            
            # 返回更新后的记录
            return self.get_content_by_id(content_id)
            
        except Exception as e:
            raise Exception(f"更新内容统计失败: {str(e)}")
    
    def get_content_statistics(self, user_id: Optional[int] = None) -> Dict:
        """获取内容统计信息"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            SELECT 
                COUNT(*) as total_contents,
                AVG(word_count) as avg_word_count,
                AVG(quality_score) as avg_quality_score,
                AVG(seo_score) as avg_seo_score,
                MAX(word_count) as max_word_count,
                MIN(word_count) as min_word_count,
                COUNT(CASE WHEN quality_score >= 80 THEN 1 END) as high_quality_count,
                COUNT(CASE WHEN seo_score >= 80 THEN 1 END) as high_seo_count,
                COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed_count,
                COUNT(CASE WHEN status = 'draft' THEN 1 END) as draft_count
            FROM generated_contents 
            WHERE (is_deleted = 0 OR is_deleted IS NULL)
            """
            
            cursor.execute(query)
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return {}
            
            return {
                'total_contents': row[0] or 0,
                'avg_word_count': round(row[1] or 0, 1),
                'avg_quality_score': round(row[2] or 0, 1),
                'avg_seo_score': round(row[3] or 0, 1),
                'max_word_count': row[4] or 0,
                'min_word_count': row[5] or 0,
                'high_quality_count': row[6] or 0,
                'high_seo_count': row[7] or 0,
                'completed_count': row[8] or 0,
                'draft_count': row[9] or 0
            }
            
        except Exception as e:
            raise Exception(f"获取统计信息失败: {str(e)}")
    
    def _row_to_dict(self, row) -> Dict:
        """将数据库行转换为字典"""
        try:
            # 解析JSON字段
            quality_details = {}
            seo_details = {}
            keywords = []
            extracted_keywords = []
            
            if len(row) > 11 and row[11]:  # quality_details
                try:
                    quality_details = json.loads(row[11])
                except (json.JSONDecodeError, TypeError):
                    quality_details = {}
            
            if len(row) > 13 and row[13]:  # seo_details
                try:
                    seo_details = json.loads(row[13])
                except (json.JSONDecodeError, TypeError):
                    seo_details = {}
            
            if len(row) > 14 and row[14]:  # keywords
                try:
                    keywords = json.loads(row[14])
                except (json.JSONDecodeError, TypeError):
                    keywords = []
            
            if len(row) > 15 and row[15]:  # extracted_keywords
                try:
                    extracted_keywords = json.loads(row[15])
                except (json.JSONDecodeError, TypeError):
                    extracted_keywords = []
            
            # 处理source_data_ids
            source_data_ids = []
            if len(row) > 16 and row[16]:  # source_data_ids
                try:
                    source_data_ids = [int(x) for x in row[16].split(',') if x.strip()]
                except (ValueError, AttributeError):
                    source_data_ids = []
            
            return {
                'id': row[0],
                'user_id': 1,  # 默认用户ID
                'title': row[1] or '',
                'content': row[2] or '',
                'content_type': row[3] or 'article',
                'platform': row[4] or '',
                'word_count': row[5] or 0,
                'char_count': row[6] or 0,
                'sentence_count': row[7] or 0,
                'paragraph_count': row[8] or 0,
                'quality_score': row[9] or 0.0,
                'quality_details': quality_details,
                'seo_score': row[12] if isinstance(row[12], (int, float)) else (seo_details.get('overall_score', 0.0) if seo_details else 0.0),
                'seo_details': seo_details,
                'keywords': keywords,
                'extracted_keywords': extracted_keywords,
                'source_data_ids': source_data_ids,
                'status': row[17] if len(row) > 17 else 'draft',
                'created_at': row[18] if len(row) > 18 else None,
                'updated_at': row[19] if len(row) > 19 else None
            }
            
        except Exception as e:
            # 如果解析失败，返回基本信息
            return {
                'id': row[0] if len(row) > 0 else 0,
                'user_id': 1,
                'title': row[1] if len(row) > 1 else '',
                'content': row[2] if len(row) > 2 else '',
                'content_type': row[3] if len(row) > 3 else 'article',
                'platform': row[4] if len(row) > 4 else '',
                'word_count': row[5] if len(row) > 5 else 0,
                'char_count': row[6] if len(row) > 6 else 0,
                'sentence_count': row[7] if len(row) > 7 else 0,
                'paragraph_count': row[8] if len(row) > 8 else 0,
                'quality_score': row[9] if len(row) > 9 else 0.0,
                'quality_details': {},
                'seo_score': row[12] if len(row) > 12 else 0.0,
                'seo_details': {},
                'keywords': [],
                'extracted_keywords': [],
                'source_data_ids': [],
                'status': 'draft',
                'created_at': None,
                'updated_at': None
            }


def get_simple_content_repository() -> SimpleContentRepository:
    """获取简化内容数据访问层实例"""
    return SimpleContentRepository()