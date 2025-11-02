#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容数据访问层

提供生成内容的数据库操作接口
"""

import json
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from backend.services.content_analyzer import ContentStatsCalculator


class ContentRepository:
    """内容数据访问层"""
    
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
            generation_params = content_data.get('generation_params', {})
            user_id = content_data.get('user_id', 1)  # 默认用户ID
            
            # 计算统计数据
            stats = self.stats_calculator.calculate_all_stats(content, title, keywords)
            
            # 准备插入数据
            insert_data = {
                'user_id': user_id,
                'title': title,
                'content': content,
                'content_type': content_type,
                'platform': target_platform,
                'word_count': stats['word_count'],
                'char_count': stats['char_count'],
                'sentence_count': stats['sentence_count'],
                'paragraph_count': stats['paragraph_count'],
                'quality_score': stats['quality_score'],
                'quality_details': json.dumps(stats['quality_details'], ensure_ascii=False),
                'seo_score': stats['seo_score'],
                'seo_details': json.dumps(stats['seo_details'], ensure_ascii=False),
                'keywords': json.dumps(keywords, ensure_ascii=False),
                'extracted_keywords': json.dumps(stats['seo_details'].get('details', {}).get('primary_keywords', []), ensure_ascii=False),
                'source_data_ids': ','.join(map(str, source_data_ids)) if source_data_ids else '',
                'status': 'completed',
                'created_at': datetime.now(),
                'updated_at': datetime.now()
            }
            
            # 执行插入
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = """
            INSERT INTO generated_contents (
                title, content, content_type, platform, 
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
            SELECT id, 1 as user_id, title, content, content_type, platform,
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
                conditions.append("platform = ?")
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
            SELECT id, 1 as user_id, title, content, content_type, platform,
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
    
    async def update_content(self, content_id: int, update_data: Dict) -> Optional[Dict]:
        """更新内容记录"""
        try:
            # 获取现有记录
            existing_content = await self.get_content_by_id(content_id)
            if not existing_content:
                raise ValueError(f"Content with id {content_id} not found")
            
            # 准备更新数据
            update_fields = []
            params = {'content_id': content_id, 'updated_at': datetime.now()}
            
            # 基本字段更新
            for field in ['title', 'content', 'content_type', 'platform', 'status']:
                if field in update_data:
                    update_fields.append(f"{field} = :{field}")
                    params[field] = update_data[field]
            
            # 如果内容或标题有更新，重新计算统计数据
            if 'content' in update_data or 'title' in update_data:
                new_content = update_data.get('content', existing_content['content'])
                new_title = update_data.get('title', existing_content['title'])
                keywords = update_data.get('keywords', [])
                
                # 重新计算统计
                stats = self.stats_calculator.calculate_all_stats(new_content, new_title, keywords)
                
                # 添加统计字段到更新列表
                stat_fields = {
                    'word_count': stats['word_count'],
                    'char_count': stats['char_count'],
                    'sentence_count': stats['sentence_count'],
                    'paragraph_count': stats['paragraph_count'],
                    'quality_score': stats['quality_score'],
                    'quality_details': json.dumps(stats['quality_details'], ensure_ascii=False),
                    'seo_score': stats['seo_score'],
                    'seo_details': json.dumps(stats['seo_details'], ensure_ascii=False),
                    'extracted_keywords': json.dumps(stats['seo_details'].get('details', {}).get('primary_keywords', []), ensure_ascii=False)
                }
                
                for field, value in stat_fields.items():
                    update_fields.append(f"{field} = :{field}")
                    params[field] = value
            
            # 关键词更新
            if 'keywords' in update_data:
                update_fields.append("keywords = :keywords")
                params['keywords'] = json.dumps(update_data['keywords'], ensure_ascii=False)
            
            # 源数据ID更新
            if 'source_data_ids' in update_data:
                update_fields.append("source_data_ids = :source_data_ids")
                params['source_data_ids'] = ','.join(map(str, update_data['source_data_ids'])) if update_data['source_data_ids'] else ''
            
            if not update_fields:
                return existing_content
            
            # 添加更新时间
            update_fields.append("updated_at = :updated_at")
            
            # 执行更新
            update_query = f"""
            UPDATE generated_contents 
            SET {', '.join(update_fields)}
            WHERE id = :content_id
            """
            
            await self.db.execute(update_query, params)
            await self.db.commit()
            
            # 返回更新后的记录
            return await self.get_content_by_id(content_id)
            
        except Exception as e:
            await self.db.rollback()
            raise Exception(f"更新内容失败: {str(e)}")
    
    async def delete_content(self, content_id: int) -> bool:
        """删除内容记录（软删除）"""
        try:
            query = """
            UPDATE generated_contents 
            SET is_deleted = TRUE, updated_at = :updated_at
            WHERE id = :content_id
            """
            
            result = await self.db.execute(query, {
                'content_id': content_id,
                'updated_at': datetime.now()
            })
            
            await self.db.commit()
            return result.rowcount > 0
            
        except Exception as e:
            await self.db.rollback()
            raise Exception(f"删除内容失败: {str(e)}")
    
    async def update_content_stats(self, content_id: int, content: str, title: str = "", keywords: List[str] = None) -> Optional[Dict]:
        """更新内容统计数据"""
        try:
            if keywords is None:
                keywords = []
            
            # 重新计算统计数据
            stats = self.stats_calculator.calculate_all_stats(content, title, keywords)
            
            # 更新数据库
            query = """
            UPDATE generated_contents 
            SET content = :content,
                title = :title,
                word_count = :word_count,
                char_count = :char_count,
                sentence_count = :sentence_count,
                paragraph_count = :paragraph_count,
                quality_score = :quality_score,
                quality_details = :quality_details,
                seo_score = :seo_score,
                seo_details = :seo_details,
                keywords = :keywords,
                extracted_keywords = :extracted_keywords,
                updated_at = :updated_at
            WHERE id = :content_id
            """
            
            params = {
                'content_id': content_id,
                'content': content,
                'title': title,
                'word_count': stats['word_count'],
                'char_count': stats['char_count'],
                'sentence_count': stats['sentence_count'],
                'paragraph_count': stats['paragraph_count'],
                'quality_score': stats['quality_score'],
                'quality_details': json.dumps(stats['quality_details'], ensure_ascii=False),
                'seo_score': stats['seo_score'],
                'seo_details': json.dumps(stats['seo_details'], ensure_ascii=False),
                'keywords': json.dumps(keywords, ensure_ascii=False),
                'extracted_keywords': json.dumps(stats['seo_details'].get('details', {}).get('primary_keywords', []), ensure_ascii=False),
                'updated_at': datetime.now()
            }
            
            result = await self.db.execute(query, params)
            
            if result.rowcount == 0:
                raise ValueError(f"Content with id {content_id} not found")
            
            await self.db.commit()
            
            # 返回更新后的记录
            return await self.get_content_by_id(content_id)
            
        except Exception as e:
            await self.db.rollback()
            raise Exception(f"更新内容统计失败: {str(e)}")
    
    async def get_content_statistics(self, user_id: Optional[int] = None) -> Dict:
        """获取内容统计信息"""
        try:
            conditions = ["(is_deleted = FALSE OR is_deleted IS NULL)"]
            params = {}
            
            if user_id:
                conditions.append("user_id = :user_id")
                params['user_id'] = user_id
            
            where_clause = " AND ".join(conditions)
            
            query = f"""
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
            WHERE {where_clause}
            """
            
            result = await self.db.execute(query, params)
            row = result.fetchone()
            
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
            
            if row[11]:  # quality_details
                try:
                    quality_details = json.loads(row[11])
                except (json.JSONDecodeError, TypeError):
                    quality_details = {}
            
            if row[13]:  # seo_details
                try:
                    seo_details = json.loads(row[13])
                except (json.JSONDecodeError, TypeError):
                    seo_details = {}
            
            if row[14]:  # keywords
                try:
                    keywords = json.loads(row[14])
                except (json.JSONDecodeError, TypeError):
                    keywords = []
            
            if row[15]:  # extracted_keywords
                try:
                    extracted_keywords = json.loads(row[15])
                except (json.JSONDecodeError, TypeError):
                    extracted_keywords = []
            
            # 处理source_data_ids
            source_data_ids = []
            if row[16]:  # source_data_ids
                try:
                    source_data_ids = [int(x) for x in row[16].split(',') if x.strip()]
                except (ValueError, AttributeError):
                    source_data_ids = []
            
            return {
                'id': row[0],
                'user_id': row[1],
                'title': row[2] or '',
                'content': row[3] or '',
                'content_type': row[4] or 'article',
                'platform': row[5] or '',
                'word_count': row[6] or 0,
                'char_count': row[7] or 0,
                'sentence_count': row[8] or 0,
                'paragraph_count': row[9] or 0,
                'quality_score': row[10] or 0.0,
                'quality_details': quality_details,
                'seo_score': row[12] or 0.0,
                'seo_details': seo_details,
                'keywords': keywords,
                'extracted_keywords': extracted_keywords,
                'source_data_ids': source_data_ids,
                'status': row[17] or 'draft',
                'created_at': row[18].isoformat() if row[18] else None,
                'updated_at': row[19].isoformat() if row[19] else None
            }
            
        except Exception as e:
            # 如果解析失败，返回基本信息
            return {
                'id': row[0] if len(row) > 0 else 0,
                'user_id': row[1] if len(row) > 1 else 1,
                'title': row[2] if len(row) > 2 else '',
                'content': row[3] if len(row) > 3 else '',
                'content_type': row[4] if len(row) > 4 else 'article',
                'platform': row[5] if len(row) > 5 else '',
                'word_count': row[6] if len(row) > 6 else 0,
                'char_count': row[7] if len(row) > 7 else 0,
                'sentence_count': row[8] if len(row) > 8 else 0,
                'paragraph_count': row[9] if len(row) > 9 else 0,
                'quality_score': row[10] if len(row) > 10 else 0.0,
                'quality_details': {},
                'seo_score': row[12] if len(row) > 12 else 0.0,
                'seo_details': {},
                'keywords': [],
                'extracted_keywords': [],
                'source_data_ids': [],
                'status': row[17] if len(row) > 17 else 'draft',
                'created_at': row[18].isoformat() if len(row) > 18 and row[18] else None,
                'updated_at': row[19].isoformat() if len(row) > 19 and row[19] else None
            }


async def get_content_repository(db: AsyncSession = None) -> ContentRepository:
    """获取内容数据访问层实例"""
    if db is None:
        db = await get_async_db().__anext__()
    return ContentRepository(db)