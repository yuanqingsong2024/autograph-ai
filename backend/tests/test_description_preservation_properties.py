"""
属性测试：description 字段保留

**Feature: hot-topics-first-load-optimization, Property 6: Description field preservation**
**Validates: Requirements 5.3, 5.4**

验证 description 字段在以下数据流中被正确保留：
1. RSSHub 数据 -> TrendingService._convert_to_topic()
2. Topic 数据 -> TrendingRepository.upsert_topics()
3. 数据库 -> TrendingRepository._row_to_dict()
"""

import pytest
import sqlite3
import tempfile
import os
from pathlib import Path
from hypothesis import given, strategies as st, settings, assume
from typing import Dict, Any

# 添加项目根目录到 path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trending_service import TrendingService
from repositories.trending_repository import TrendingRepository


# ============================================================================
# 测试数据生成策略
# ============================================================================

# 生成非空字符串（用于 description）
non_empty_text = st.text(
    alphabet=st.characters(
        whitelist_categories=('L', 'N', 'P', 'S', 'Z'),  # 字母、数字、标点、符号、空格
        blacklist_characters='\x00'  # 排除 NULL 字符
    ),
    min_size=1,
    max_size=500
).filter(lambda x: x.strip())  # 确保不是纯空白

# 生成平台名称
platform_strategy = st.sampled_from([
    'weibo', 'zhihu', 'baidu', '36kr', 
    'huxiu', 'sspai', 'ithome', 'wallstreetcn', 'cls'
])

# 生成 RSSHub 数据项
rsshub_item_strategy = st.fixed_dictionaries({
    'title': st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
    'link': st.text(min_size=1, max_size=200).filter(lambda x: x.strip()),
    'content': non_empty_text,  # 非空 description/content
    'hot_value': st.integers(min_value=100, max_value=100000) | st.none(),
})

# 生成带 description 的 RSSHub 数据项（使用 description 字段而非 content）
rsshub_item_with_description_strategy = st.fixed_dictionaries({
    'title': st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
    'link': st.text(min_size=1, max_size=200).filter(lambda x: x.strip()),
    'description': non_empty_text,  # 使用 description 字段
    'hot_value': st.integers(min_value=100, max_value=100000) | st.none(),
})


# ============================================================================
# Property 6: Description field preservation
# ============================================================================

class TestDescriptionFieldPreservation:
    """
    **Feature: hot-topics-first-load-optimization, Property 6: Description field preservation**
    **Validates: Requirements 5.3, 5.4**
    
    *For any* topic with non-empty description from RSSHub, 
    the description field SHALL be preserved through database storage and API response.
    """
    
    @given(
        item=rsshub_item_strategy,
        platform=platform_strategy,
        rank=st.integers(min_value=1, max_value=50)
    )
    @settings(max_examples=100, deadline=None)
    def test_convert_to_topic_preserves_content_as_description(
        self, 
        item: Dict[str, Any], 
        platform: str, 
        rank: int
    ):
        """
        Property 6.1: _convert_to_topic 保留 content 字段作为 description
        
        当 RSSHub 数据包含 content 字段时，转换后的 topic 应该：
        1. description 字段等于原始 content
        2. content 字段等于原始 content
        """
        # Arrange
        service = TrendingService()
        original_content = item['content']
        
        # Act
        topic = service._convert_to_topic(item, platform, rank)
        
        # Assert
        assert topic['description'] == original_content, \
            f"description 应该等于原始 content: {original_content}"
        assert topic['content'] == original_content, \
            f"content 应该等于原始 content: {original_content}"
    
    @given(
        item=rsshub_item_with_description_strategy,
        platform=platform_strategy,
        rank=st.integers(min_value=1, max_value=50)
    )
    @settings(max_examples=100, deadline=None)
    def test_convert_to_topic_preserves_description_field(
        self, 
        item: Dict[str, Any], 
        platform: str, 
        rank: int
    ):
        """
        Property 6.2: _convert_to_topic 保留 description 字段
        
        当 RSSHub 数据包含 description 字段（而非 content）时，
        转换后的 topic 应该正确获取 description。
        """
        # Arrange
        service = TrendingService()
        original_description = item['description']
        
        # Act
        topic = service._convert_to_topic(item, platform, rank)
        
        # Assert
        assert topic['description'] == original_description, \
            f"description 应该等于原始 description: {original_description}"
        assert topic['content'] == original_description, \
            f"content 应该等于原始 description: {original_description}"


class TestDescriptionDatabaseRoundTrip:
    """
    **Feature: hot-topics-first-load-optimization, Property 6: Description field preservation**
    **Validates: Requirements 5.3, 5.4**
    
    测试 description 字段在数据库存储和读取过程中的保留。
    """
    
    @staticmethod
    def _create_temp_db():
        """创建临时测试数据库"""
        from contextlib import contextmanager
        
        @contextmanager
        def temp_db_context():
            # 创建临时文件
            fd, db_path = tempfile.mkstemp(suffix='.db')
            os.close(fd)
            
            # 创建表结构
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trending_topics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    category TEXT,
                    source TEXT NOT NULL,
                    source_url TEXT,
                    source_id TEXT,
                    heat_index INTEGER,
                    rank_position INTEGER,
                    trend TEXT DEFAULT 'stable',
                    status TEXT DEFAULT 'active',
                    trending_at TEXT,
                    expires_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(source, source_id)
                )
            """)
            conn.commit()
            conn.close()
            
            try:
                yield db_path
            finally:
                # 清理
                try:
                    os.unlink(db_path)
                except:
                    pass
        
        return temp_db_context()
    
    @given(
        description=non_empty_text,
        title=st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
        platform=platform_strategy,
        rank=st.integers(min_value=1, max_value=50),
        heat_index=st.integers(min_value=100, max_value=100000)
    )
    @settings(max_examples=50, deadline=None)
    def test_description_preserved_through_database_roundtrip(
        self,
        description: str,
        title: str,
        platform: str,
        rank: int,
        heat_index: int
    ):
        """
        Property 6.3: description 字段在数据库存储和读取后保持不变
        
        *For any* topic with non-empty description:
        1. 存储到数据库
        2. 从数据库读取
        3. 读取的 description 应该等于原始值
        """
        with self._create_temp_db() as db_path:
            # Arrange
            repo = TrendingRepository(db_path=db_path)
            
            topic = {
                'title': title,
                'description': description,
                'platform': platform,
                'url': f'https://example.com/{platform}/topic',
                'heatIndex': heat_index,
                'rank': rank,
                'trend': 'stable'
            }
            
            # Act - 存储
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                saved_count = loop.run_until_complete(repo.upsert_topics([topic]))
                assert saved_count == 1, "应该成功保存 1 条记录"
                
                # Act - 读取
                topics = loop.run_until_complete(repo.get_topics_by_platform(platform, limit=10))
                
                # Assert
                assert len(topics) >= 1, "应该至少读取到 1 条记录"
                
                # 找到我们刚存储的话题
                found_topic = None
                for t in topics:
                    if t['title'] == title:
                        found_topic = t
                        break
                
                assert found_topic is not None, f"应该找到标题为 '{title}' 的话题"
                assert found_topic['description'] == description, \
                    f"description 应该保持不变: 期望 '{description}', 实际 '{found_topic['description']}'"
                assert found_topic['content'] == description, \
                    f"content 应该等于 description: 期望 '{description}', 实际 '{found_topic['content']}'"
            finally:
                loop.close()


class TestDescriptionEndToEnd:
    """
    **Feature: hot-topics-first-load-optimization, Property 6: Description field preservation**
    **Validates: Requirements 5.3, 5.4**
    
    端到端测试：从 RSSHub 数据格式到数据库再到 API 响应格式。
    """
    
    @staticmethod
    def _create_temp_db():
        """创建临时测试数据库"""
        from contextlib import contextmanager
        
        @contextmanager
        def temp_db_context():
            fd, db_path = tempfile.mkstemp(suffix='.db')
            os.close(fd)
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trending_topics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    category TEXT,
                    source TEXT NOT NULL,
                    source_url TEXT,
                    source_id TEXT,
                    heat_index INTEGER,
                    rank_position INTEGER,
                    trend TEXT DEFAULT 'stable',
                    status TEXT DEFAULT 'active',
                    trending_at TEXT,
                    expires_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(source, source_id)
                )
            """)
            conn.commit()
            conn.close()
            
            try:
                yield db_path
            finally:
                try:
                    os.unlink(db_path)
                except:
                    pass
        
        return temp_db_context()
    
    @given(
        rsshub_item=rsshub_item_strategy,
        platform=platform_strategy,
        rank=st.integers(min_value=1, max_value=50)
    )
    @settings(max_examples=50, deadline=None)
    def test_description_preserved_end_to_end(
        self,
        rsshub_item: Dict[str, Any],
        platform: str,
        rank: int
    ):
        """
        Property 6.4: description 字段端到端保留
        
        完整流程：
        1. RSSHub 数据 -> TrendingService._convert_to_topic()
        2. Topic -> TrendingRepository.upsert_topics()
        3. 数据库 -> TrendingRepository.get_topics_by_platform()
        4. 验证最终 description 等于原始 content
        """
        with self._create_temp_db() as db_path:
            # Arrange
            service = TrendingService()
            repo = TrendingRepository(db_path=db_path)
            original_content = rsshub_item['content']
            
            # Step 1: 转换 RSSHub 数据
            topic = service._convert_to_topic(rsshub_item, platform, rank)
            
            # 验证转换后 description 正确
            assert topic['description'] == original_content
            
            # Step 2 & 3: 存储和读取
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                # 存储
                saved_count = loop.run_until_complete(repo.upsert_topics([topic]))
                assert saved_count == 1
                
                # 读取
                topics = loop.run_until_complete(repo.get_topics_by_platform(platform, limit=10))
                
                # Step 4: 验证
                assert len(topics) >= 1
                
                found_topic = None
                for t in topics:
                    if t['title'] == rsshub_item['title']:
                        found_topic = t
                        break
                
                assert found_topic is not None
                assert found_topic['description'] == original_content, \
                    f"端到端 description 保留失败: 期望 '{original_content}', 实际 '{found_topic['description']}'"
                assert found_topic['content'] == original_content, \
                    f"端到端 content 保留失败: 期望 '{original_content}', 实际 '{found_topic['content']}'"
            finally:
                loop.close()
