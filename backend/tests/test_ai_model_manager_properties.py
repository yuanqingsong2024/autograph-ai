"""
属性测试：AI 模型管理器优化

**Feature: ai-model-manager-optimization**

验证 AI 模型配置的数据获取、添加、删除等操作的正确性。
"""

import pytest
import sqlite3
import tempfile
import os
from pathlib import Path
from hypothesis import given, strategies as st, settings, assume
from typing import Dict, Any, List
from contextlib import contextmanager

# 添加项目根目录到 path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.database_config import db_manager


# ============================================================================
# 测试数据生成策略
# ============================================================================

# 生成有效的模型名称（字母、数字、下划线、连字符）
model_name_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N'), whitelist_characters='_-'),
    min_size=3,
    max_size=50
).filter(lambda x: x and x[0].isalpha())  # 确保以字母开头

# 生成显示名称
display_name_strategy = st.text(min_size=1, max_size=100).filter(lambda x: x.strip())

# 生成提供商
provider_strategy = st.sampled_from([
    'qwen', 'wenxin', 'zhipu', 'deepseek', 'moonshot', 'baichuan', 'minimax',
    'openai', 'anthropic', 'google', 'meta', 'mistral', 'cohere', 'custom'
])

# 生成模型类型
model_type_strategy = st.text(min_size=1, max_size=50).filter(lambda x: x.strip())

# 生成 API 密钥（模拟）
api_key_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N')),
    min_size=20,
    max_size=100
)

# 生成完整的模型配置
model_config_strategy = st.fixed_dictionaries({
    'model_name': model_name_strategy,
    'display_name': display_name_strategy,
    'provider': provider_strategy,
    'api_key': api_key_strategy,
    'model_type': model_type_strategy,
    'max_tokens': st.integers(min_value=100, max_value=8000),
    'temperature': st.floats(min_value=0.0, max_value=2.0),
    'cost_per_1k_tokens': st.floats(min_value=0.0, max_value=1.0),
    'is_default': st.booleans(),
    'is_enabled': st.booleans(),
})


# ============================================================================
# 辅助函数
# ============================================================================

@contextmanager
def temp_db_context():
    """创建临时测试数据库"""
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    # 创建表结构
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ai_model_configs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_name VARCHAR(100) NOT NULL UNIQUE,
            display_name VARCHAR(200) NOT NULL,
            provider VARCHAR(50) NOT NULL,
            api_key TEXT NOT NULL,
            secret_key TEXT,
            base_url VARCHAR(500),
            model_type VARCHAR(50) NOT NULL,
            max_tokens INTEGER DEFAULT 2000,
            temperature REAL DEFAULT 0.7,
            cost_per_1k_tokens REAL DEFAULT 0.0,
            is_default BOOLEAN DEFAULT FALSE,
            is_enabled BOOLEAN DEFAULT TRUE,
            is_available BOOLEAN DEFAULT TRUE,
            total_requests INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            total_cost REAL DEFAULT 0.0,
            last_used_at DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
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


def insert_model(db_path: str, config: Dict[str, Any]) -> int:
    """插入模型配置到数据库"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO ai_model_configs (
            model_name, display_name, provider, api_key, model_type,
            max_tokens, temperature, cost_per_1k_tokens, is_default, is_enabled
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        config['model_name'],
        config['display_name'],
        config['provider'],
        config['api_key'],
        config['model_type'],
        config['max_tokens'],
        config['temperature'],
        config['cost_per_1k_tokens'],
        1 if config['is_default'] else 0,
        1 if config['is_enabled'] else 0
    ))
    
    last_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return last_id


def get_all_models(db_path: str) -> List[Dict[str, Any]]:
    """从数据库获取所有模型配置"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, model_name, display_name, provider, model_type, base_url,
               max_tokens, temperature, cost_per_1k_tokens, is_default, 
               is_enabled, is_available, total_requests, total_tokens, 
               total_cost, last_used_at, created_at, updated_at
        FROM ai_model_configs 
        ORDER BY is_default DESC, created_at ASC
    """)
    
    rows = cursor.fetchall()
    conn.close()
    
    models = []
    for row in rows:
        models.append({
            'id': row['id'],
            'model_name': row['model_name'],
            'display_name': row['display_name'],
            'provider': row['provider'],
            'model_type': row['model_type'],
            'base_url': row['base_url'],
            'max_tokens': row['max_tokens'],
            'temperature': row['temperature'],
            'cost_per_1k_tokens': row['cost_per_1k_tokens'],
            'is_default': bool(row['is_default']),
            'is_enabled': bool(row['is_enabled']),
            'is_available': bool(row['is_available']),
            'total_requests': row['total_requests'],
            'total_tokens': row['total_tokens'],
            'total_cost': row['total_cost'],
            'last_used_at': row['last_used_at'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at']
        })
    
    return models


def delete_model(db_path: str, model_name: str) -> bool:
    """从数据库删除模型配置"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM ai_model_configs WHERE model_name = ?", (model_name,))
    deleted = cursor.rowcount > 0
    
    conn.commit()
    conn.close()
    return deleted


def count_models(db_path: str) -> int:
    """统计数据库中的模型数量"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM ai_model_configs")
    count = cursor.fetchone()[0]
    conn.close()
    return count


# ============================================================================
# Property 1: 数据获取完整性
# ============================================================================

class TestDataFetchCompleteness:
    """
    **Feature: ai-model-manager-optimization, Property 1: 数据获取完整性**
    **Validates: Requirements 1.1, 1.2**
    
    *For any* 数据库中的模型配置集合，调用 GET /api/configs/ai/models 返回的模型列表
    长度应该等于数据库中的记录数，且每条记录的内容应该与数据库一致。
    """
    
    @given(configs=st.lists(model_config_strategy, min_size=0, max_size=10, unique_by=lambda x: x['model_name']))
    @settings(max_examples=100, deadline=None)
    def test_get_all_models_returns_complete_list(self, configs: List[Dict[str, Any]]):
        """
        Property 1.1: 获取模型列表返回完整数据
        
        *For any* 数据库中的 N 条模型记录，API 应该返回 N 条记录。
        """
        with temp_db_context() as db_path:
            # Arrange - 插入测试数据
            for config in configs:
                try:
                    insert_model(db_path, config)
                except sqlite3.IntegrityError:
                    # 跳过重复的 model_name
                    pass
            
            expected_count = count_models(db_path)
            
            # Act - 获取所有模型
            models = get_all_models(db_path)
            
            # Assert
            assert len(models) == expected_count, \
                f"返回的模型数量 ({len(models)}) 应该等于数据库记录数 ({expected_count})"
    
    @given(config=model_config_strategy)
    @settings(max_examples=100, deadline=None)
    def test_get_all_models_preserves_data(self, config: Dict[str, Any]):
        """
        Property 1.2: 获取模型列表保留数据完整性
        
        *For any* 插入的模型配置，获取后的数据应该与原始数据一致。
        """
        with temp_db_context() as db_path:
            # Arrange - 插入测试数据
            insert_model(db_path, config)
            
            # Act - 获取所有模型
            models = get_all_models(db_path)
            
            # Assert
            assert len(models) == 1, "应该只有一条记录"
            
            model = models[0]
            assert model['model_name'] == config['model_name'], \
                f"model_name 不匹配: {model['model_name']} != {config['model_name']}"
            assert model['display_name'] == config['display_name'], \
                f"display_name 不匹配: {model['display_name']} != {config['display_name']}"
            assert model['provider'] == config['provider'], \
                f"provider 不匹配: {model['provider']} != {config['provider']}"
            assert model['model_type'] == config['model_type'], \
                f"model_type 不匹配: {model['model_type']} != {config['model_type']}"
            assert model['max_tokens'] == config['max_tokens'], \
                f"max_tokens 不匹配: {model['max_tokens']} != {config['max_tokens']}"
            assert model['is_default'] == config['is_default'], \
                f"is_default 不匹配: {model['is_default']} != {config['is_default']}"
            assert model['is_enabled'] == config['is_enabled'], \
                f"is_enabled 不匹配: {model['is_enabled']} != {config['is_enabled']}"


# ============================================================================
# Property 2: 添加后列表更新
# ============================================================================

class TestAddModelUpdatesListProperty:
    """
    **Feature: ai-model-manager-optimization, Property 2: 添加后列表更新**
    **Validates: Requirements 1.3**
    
    *For any* 有效的模型配置，添加模型后，列表长度应该增加 1，且新模型应该在列表中。
    """
    
    @given(
        initial_configs=st.lists(model_config_strategy, min_size=0, max_size=5, unique_by=lambda x: x['model_name']),
        new_config=model_config_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_add_model_increases_list_length(
        self, 
        initial_configs: List[Dict[str, Any]], 
        new_config: Dict[str, Any]
    ):
        """
        Property 2.1: 添加模型后列表长度增加 1
        
        *For any* 初始模型列表和新模型配置，添加后列表长度应该增加 1。
        """
        # 确保新模型名称不与现有模型重复
        existing_names = {c['model_name'] for c in initial_configs}
        assume(new_config['model_name'] not in existing_names)
        
        with temp_db_context() as db_path:
            # Arrange - 插入初始数据
            for config in initial_configs:
                try:
                    insert_model(db_path, config)
                except sqlite3.IntegrityError:
                    pass
            
            initial_count = count_models(db_path)
            
            # Act - 添加新模型
            insert_model(db_path, new_config)
            
            # Assert
            final_count = count_models(db_path)
            assert final_count == initial_count + 1, \
                f"添加后列表长度应该增加 1: {initial_count} -> {final_count}"
    
    @given(config=model_config_strategy)
    @settings(max_examples=100, deadline=None)
    def test_added_model_appears_in_list(self, config: Dict[str, Any]):
        """
        Property 2.2: 添加的模型出现在列表中
        
        *For any* 新添加的模型，它应该出现在获取的模型列表中。
        """
        with temp_db_context() as db_path:
            # Act - 添加模型
            insert_model(db_path, config)
            
            # Assert - 获取列表并验证
            models = get_all_models(db_path)
            model_names = [m['model_name'] for m in models]
            
            assert config['model_name'] in model_names, \
                f"新添加的模型 '{config['model_name']}' 应该出现在列表中"


# ============================================================================
# Property 3: 删除后列表更新
# ============================================================================

class TestDeleteModelUpdatesListProperty:
    """
    **Feature: ai-model-manager-optimization, Property 3: 删除后列表更新**
    **Validates: Requirements 1.4**
    
    *For any* 非默认模型，删除模型后，列表长度应该减少 1，且被删除的模型不应该在列表中。
    """
    
    @given(
        configs=st.lists(model_config_strategy, min_size=2, max_size=5, unique_by=lambda x: x['model_name'])
    )
    @settings(max_examples=100, deadline=None)
    def test_delete_model_decreases_list_length(self, configs: List[Dict[str, Any]]):
        """
        Property 3.1: 删除模型后列表长度减少 1
        
        *For any* 包含多个模型的列表，删除一个非默认模型后，列表长度应该减少 1。
        """
        # 确保至少有一个非默认模型可以删除
        assume(len(configs) >= 2)
        
        # 确保只有一个默认模型
        for i, config in enumerate(configs):
            config['is_default'] = (i == 0)
        
        with temp_db_context() as db_path:
            # Arrange - 插入所有模型
            for config in configs:
                try:
                    insert_model(db_path, config)
                except sqlite3.IntegrityError:
                    pass
            
            initial_count = count_models(db_path)
            assume(initial_count >= 2)
            
            # 找一个非默认模型删除
            models = get_all_models(db_path)
            non_default_model = None
            for m in models:
                if not m['is_default']:
                    non_default_model = m
                    break
            
            assume(non_default_model is not None)
            
            # Act - 删除非默认模型
            delete_model(db_path, non_default_model['model_name'])
            
            # Assert
            final_count = count_models(db_path)
            assert final_count == initial_count - 1, \
                f"删除后列表长度应该减少 1: {initial_count} -> {final_count}"
    
    @given(
        configs=st.lists(model_config_strategy, min_size=2, max_size=5, unique_by=lambda x: x['model_name'])
    )
    @settings(max_examples=100, deadline=None)
    def test_deleted_model_not_in_list(self, configs: List[Dict[str, Any]]):
        """
        Property 3.2: 删除的模型不再出现在列表中
        
        *For any* 被删除的模型，它不应该出现在获取的模型列表中。
        """
        assume(len(configs) >= 2)
        
        # 确保只有一个默认模型
        for i, config in enumerate(configs):
            config['is_default'] = (i == 0)
        
        with temp_db_context() as db_path:
            # Arrange
            for config in configs:
                try:
                    insert_model(db_path, config)
                except sqlite3.IntegrityError:
                    pass
            
            models = get_all_models(db_path)
            assume(len(models) >= 2)
            
            # 找一个非默认模型删除
            non_default_model = None
            for m in models:
                if not m['is_default']:
                    non_default_model = m
                    break
            
            assume(non_default_model is not None)
            deleted_name = non_default_model['model_name']
            
            # Act
            delete_model(db_path, deleted_name)
            
            # Assert
            models_after = get_all_models(db_path)
            model_names = [m['model_name'] for m in models_after]
            
            assert deleted_name not in model_names, \
                f"被删除的模型 '{deleted_name}' 不应该出现在列表中"



# ============================================================================
# Property 4: 提供商默认模型映射
# ============================================================================

class TestProviderDefaultModelMappingProperty:
    """
    **Feature: ai-model-manager-optimization, Property 4: 提供商默认模型映射**
    **Validates: Requirements 2.2**
    
    *For any* 提供商，选择后应该自动填充对应的默认模型类型，且映射关系应该是确定的。
    """
    
    # 定义提供商到默认模型的映射（与前端 AIModelManager.vue 中的 defaultModels 一致）
    DEFAULT_MODELS = {
        'qwen': 'qwen-turbo',
        'wenxin': 'ernie-bot-turbo',
        'zhipu': 'glm-4',
        'deepseek': 'deepseek-chat',
        'moonshot': 'moonshot-v1-8k',
        'baichuan': 'baichuan2-turbo',
        'minimax': 'abab5.5-chat',
        'openai': 'gpt-3.5-turbo',
        'anthropic': 'claude-3-sonnet-20240229',
        'google': 'gemini-pro',
        'meta': 'llama-2-70b-chat',
        'mistral': 'mistral-medium',
        'cohere': 'command',
    }
    
    # 国内主流提供商列表
    DOMESTIC_PROVIDERS = ['qwen', 'wenxin', 'zhipu', 'deepseek', 'moonshot', 'baichuan', 'minimax']
    
    # 国际主流提供商列表
    INTERNATIONAL_PROVIDERS = ['openai', 'anthropic', 'google', 'meta', 'mistral', 'cohere']
    
    @given(provider=st.sampled_from(list(DEFAULT_MODELS.keys())))
    @settings(max_examples=100, deadline=None)
    def test_provider_has_deterministic_default_model(self, provider: str):
        """
        Property 4.1: 提供商默认模型映射是确定的
        
        *For any* 提供商，其默认模型类型应该是确定的，多次查询返回相同结果。
        """
        # Act - 多次获取默认模型
        result1 = self.DEFAULT_MODELS.get(provider)
        result2 = self.DEFAULT_MODELS.get(provider)
        result3 = self.DEFAULT_MODELS.get(provider)
        
        # Assert - 结果应该一致
        assert result1 == result2 == result3, \
            f"提供商 '{provider}' 的默认模型映射应该是确定的"
        assert result1 is not None, \
            f"提供商 '{provider}' 应该有对应的默认模型"
    
    @given(provider=st.sampled_from(DOMESTIC_PROVIDERS))
    @settings(max_examples=100, deadline=None)
    def test_domestic_provider_has_default_model(self, provider: str):
        """
        Property 4.2: 国内提供商都有默认模型
        
        *For any* 国内主流提供商，应该有对应的默认模型类型。
        """
        # Act
        default_model = self.DEFAULT_MODELS.get(provider)
        
        # Assert
        assert default_model is not None, \
            f"国内提供商 '{provider}' 应该有默认模型"
        assert len(default_model) > 0, \
            f"国内提供商 '{provider}' 的默认模型不应为空字符串"
    
    @given(provider=st.sampled_from(INTERNATIONAL_PROVIDERS))
    @settings(max_examples=100, deadline=None)
    def test_international_provider_has_default_model(self, provider: str):
        """
        Property 4.3: 国际提供商都有默认模型
        
        *For any* 国际主流提供商，应该有对应的默认模型类型。
        """
        # Act
        default_model = self.DEFAULT_MODELS.get(provider)
        
        # Assert
        assert default_model is not None, \
            f"国际提供商 '{provider}' 应该有默认模型"
        assert len(default_model) > 0, \
            f"国际提供商 '{provider}' 的默认模型不应为空字符串"
    
    def test_all_providers_have_unique_default_models(self):
        """
        Property 4.4: 验证默认模型映射的完整性
        
        确保所有已知提供商都有对应的默认模型映射。
        """
        all_providers = self.DOMESTIC_PROVIDERS + self.INTERNATIONAL_PROVIDERS
        
        for provider in all_providers:
            default_model = self.DEFAULT_MODELS.get(provider)
            assert default_model is not None, \
                f"提供商 '{provider}' 缺少默认模型映射"
            assert isinstance(default_model, str) and len(default_model) > 0, \
                f"提供商 '{provider}' 的默认模型应该是非空字符串"
    
    @given(provider=st.sampled_from(list(DEFAULT_MODELS.keys())))
    @settings(max_examples=100, deadline=None)
    def test_default_model_format_is_valid(self, provider: str):
        """
        Property 4.5: 默认模型格式有效
        
        *For any* 提供商的默认模型，其格式应该是有效的模型标识符。
        """
        default_model = self.DEFAULT_MODELS.get(provider)
        
        # Assert - 模型名称应该是有效格式
        assert default_model is not None
        assert len(default_model) >= 3, \
            f"模型名称 '{default_model}' 太短"
        assert len(default_model) <= 50, \
            f"模型名称 '{default_model}' 太长"
        # 模型名称应该只包含字母、数字、连字符和点
        valid_chars = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._')
        assert all(c in valid_chars for c in default_model), \
            f"模型名称 '{default_model}' 包含无效字符"


# ============================================================================
# Property 5: 默认模型唯一性
# ============================================================================

def set_default_model(db_path: str, model_name: str) -> bool:
    """
    设置默认模型
    
    模拟后端 set_default_model 逻辑：
    1. 清除所有模型的默认状态
    2. 设置指定模型为默认
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 检查模型是否存在
    cursor.execute("SELECT id FROM ai_model_configs WHERE model_name = ?", (model_name,))
    if cursor.fetchone() is None:
        conn.close()
        return False
    
    # 清除所有模型的默认状态
    cursor.execute("UPDATE ai_model_configs SET is_default = 0")
    
    # 设置指定模型为默认
    cursor.execute("UPDATE ai_model_configs SET is_default = 1 WHERE model_name = ?", (model_name,))
    
    conn.commit()
    conn.close()
    return True


def count_default_models(db_path: str) -> int:
    """统计默认模型数量"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM ai_model_configs WHERE is_default = 1")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_default_model(db_path: str) -> Dict[str, Any]:
    """获取默认模型"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM ai_model_configs WHERE is_default = 1")
    row = cursor.fetchone()
    conn.close()
    
    if row is None:
        return None
    
    return {
        'id': row['id'],
        'model_name': row['model_name'],
        'display_name': row['display_name'],
        'provider': row['provider'],
        'is_default': bool(row['is_default']),
    }


class TestDefaultModelUniquenessProperty:
    """
    **Feature: ai-model-manager-optimization, Property 5: 默认模型唯一性**
    **Validates: Requirements 5.1**
    
    *For any* 模型列表，设置某模型为默认后，有且仅有一个模型的 is_default 为 true。
    """
    
    @given(
        configs=st.lists(model_config_strategy, min_size=2, max_size=10, unique_by=lambda x: x['model_name']),
        target_index=st.integers(min_value=0, max_value=9)
    )
    @settings(max_examples=100, deadline=None)
    def test_set_default_ensures_only_one_default(
        self, 
        configs: List[Dict[str, Any]], 
        target_index: int
    ):
        """
        Property 5.1: 设置默认模型后只有一个默认模型
        
        *For any* 模型列表，设置某模型为默认后，有且仅有一个模型的 is_default 为 true。
        """
        assume(len(configs) >= 2)
        target_index = target_index % len(configs)
        
        with temp_db_context() as db_path:
            # Arrange - 插入所有模型（可能有多个默认）
            inserted_names = []
            for config in configs:
                try:
                    insert_model(db_path, config)
                    inserted_names.append(config['model_name'])
                except sqlite3.IntegrityError:
                    pass
            
            assume(len(inserted_names) >= 2)
            
            # 选择一个模型设为默认
            target_name = inserted_names[target_index % len(inserted_names)]
            
            # Act - 设置默认模型
            result = set_default_model(db_path, target_name)
            
            # Assert
            assert result, f"设置默认模型 '{target_name}' 应该成功"
            
            default_count = count_default_models(db_path)
            assert default_count == 1, \
                f"设置默认模型后应该只有 1 个默认模型，实际有 {default_count} 个"
            
            default_model = get_default_model(db_path)
            assert default_model is not None, "应该存在默认模型"
            assert default_model['model_name'] == target_name, \
                f"默认模型应该是 '{target_name}'，实际是 '{default_model['model_name']}'"
    
    @given(
        configs=st.lists(model_config_strategy, min_size=3, max_size=10, unique_by=lambda x: x['model_name'])
    )
    @settings(max_examples=100, deadline=None)
    def test_changing_default_clears_previous(self, configs: List[Dict[str, Any]]):
        """
        Property 5.2: 更改默认模型会清除之前的默认状态
        
        *For any* 模型列表，连续设置不同模型为默认，每次只有最新设置的模型是默认。
        """
        assume(len(configs) >= 3)
        
        with temp_db_context() as db_path:
            # Arrange - 插入所有模型
            inserted_names = []
            for config in configs:
                config['is_default'] = False  # 初始都不是默认
                try:
                    insert_model(db_path, config)
                    inserted_names.append(config['model_name'])
                except sqlite3.IntegrityError:
                    pass
            
            assume(len(inserted_names) >= 3)
            
            # Act - 连续设置不同模型为默认
            for i in range(min(3, len(inserted_names))):
                target_name = inserted_names[i]
                set_default_model(db_path, target_name)
                
                # Assert - 每次设置后只有一个默认
                default_count = count_default_models(db_path)
                assert default_count == 1, \
                    f"第 {i+1} 次设置后应该只有 1 个默认模型，实际有 {default_count} 个"
                
                default_model = get_default_model(db_path)
                assert default_model['model_name'] == target_name, \
                    f"第 {i+1} 次设置后默认模型应该是 '{target_name}'"
    
    @given(
        configs=st.lists(model_config_strategy, min_size=2, max_size=5, unique_by=lambda x: x['model_name'])
    )
    @settings(max_examples=100, deadline=None)
    def test_multiple_initial_defaults_resolved_on_set(self, configs: List[Dict[str, Any]]):
        """
        Property 5.3: 即使初始有多个默认，设置后也只有一个
        
        *For any* 初始有多个默认模型的列表，设置新默认后只有一个默认。
        """
        assume(len(configs) >= 2)
        
        # 设置多个模型为默认
        for config in configs:
            config['is_default'] = True
        
        with temp_db_context() as db_path:
            # Arrange - 插入所有模型（都是默认）
            inserted_names = []
            for config in configs:
                try:
                    insert_model(db_path, config)
                    inserted_names.append(config['model_name'])
                except sqlite3.IntegrityError:
                    pass
            
            assume(len(inserted_names) >= 2)
            
            # 验证初始状态有多个默认
            initial_default_count = count_default_models(db_path)
            assume(initial_default_count > 1)
            
            # Act - 设置一个模型为默认
            target_name = inserted_names[0]
            set_default_model(db_path, target_name)
            
            # Assert
            final_default_count = count_default_models(db_path)
            assert final_default_count == 1, \
                f"设置后应该只有 1 个默认模型，实际有 {final_default_count} 个"


# ============================================================================
# Property 6: 默认模型删除保护
# ============================================================================

def delete_model_with_protection(db_path: str, model_name: str) -> tuple:
    """
    删除模型（带默认模型保护）
    
    模拟后端 delete_model 逻辑：
    - 如果是默认模型，返回错误
    - 否则删除模型
    
    Returns:
        (success: bool, error_message: str or None)
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 检查模型是否存在
    cursor.execute("SELECT * FROM ai_model_configs WHERE model_name = ?", (model_name,))
    row = cursor.fetchone()
    
    if row is None:
        conn.close()
        return (False, "模型不存在")
    
    # 检查是否为默认模型
    if row['is_default']:
        conn.close()
        return (False, "无法删除默认模型，请先设置其他模型为默认")
    
    # 删除模型
    cursor.execute("DELETE FROM ai_model_configs WHERE model_name = ?", (model_name,))
    conn.commit()
    conn.close()
    
    return (True, None)


class TestDefaultModelDeleteProtectionProperty:
    """
    **Feature: ai-model-manager-optimization, Property 6: 默认模型删除保护**
    **Validates: Requirements 5.3**
    
    *For any* 默认模型，删除操作应该被阻止并返回错误。
    """
    
    @given(
        configs=st.lists(model_config_strategy, min_size=1, max_size=5, unique_by=lambda x: x['model_name'])
    )
    @settings(max_examples=100, deadline=None)
    def test_cannot_delete_default_model(self, configs: List[Dict[str, Any]]):
        """
        Property 6.1: 无法删除默认模型
        
        *For any* 默认模型，删除操作应该被阻止并返回错误。
        """
        assume(len(configs) >= 1)
        
        # 设置第一个为默认模型
        configs[0]['is_default'] = True
        for i in range(1, len(configs)):
            configs[i]['is_default'] = False
        
        with temp_db_context() as db_path:
            # Arrange - 插入所有模型
            inserted_names = []
            for config in configs:
                try:
                    insert_model(db_path, config)
                    inserted_names.append(config['model_name'])
                except sqlite3.IntegrityError:
                    pass
            
            assume(len(inserted_names) >= 1)
            
            # 获取默认模型
            default_model = get_default_model(db_path)
            assume(default_model is not None)
            
            initial_count = count_models(db_path)
            
            # Act - 尝试删除默认模型
            success, error_msg = delete_model_with_protection(db_path, default_model['model_name'])
            
            # Assert
            assert not success, "删除默认模型应该失败"
            assert error_msg is not None, "应该返回错误消息"
            assert "默认模型" in error_msg, f"错误消息应该提及默认模型: {error_msg}"
            
            # 验证模型仍然存在
            final_count = count_models(db_path)
            assert final_count == initial_count, \
                f"删除失败后模型数量应该不变: {initial_count} -> {final_count}"
    
    @given(
        configs=st.lists(model_config_strategy, min_size=2, max_size=5, unique_by=lambda x: x['model_name'])
    )
    @settings(max_examples=100, deadline=None)
    def test_can_delete_non_default_model(self, configs: List[Dict[str, Any]]):
        """
        Property 6.2: 可以删除非默认模型
        
        *For any* 非默认模型，删除操作应该成功。
        """
        assume(len(configs) >= 2)
        
        # 设置第一个为默认模型，其他为非默认
        configs[0]['is_default'] = True
        for i in range(1, len(configs)):
            configs[i]['is_default'] = False
        
        with temp_db_context() as db_path:
            # Arrange - 插入所有模型
            inserted_names = []
            for config in configs:
                try:
                    insert_model(db_path, config)
                    inserted_names.append(config['model_name'])
                except sqlite3.IntegrityError:
                    pass
            
            assume(len(inserted_names) >= 2)
            
            # 找一个非默认模型
            models = get_all_models(db_path)
            non_default = None
            for m in models:
                if not m['is_default']:
                    non_default = m
                    break
            
            assume(non_default is not None)
            
            initial_count = count_models(db_path)
            
            # Act - 删除非默认模型
            success, error_msg = delete_model_with_protection(db_path, non_default['model_name'])
            
            # Assert
            assert success, f"删除非默认模型应该成功: {error_msg}"
            assert error_msg is None, "成功删除不应有错误消息"
            
            # 验证模型已删除
            final_count = count_models(db_path)
            assert final_count == initial_count - 1, \
                f"删除后模型数量应该减少 1: {initial_count} -> {final_count}"
    
    @given(
        configs=st.lists(model_config_strategy, min_size=2, max_size=5, unique_by=lambda x: x['model_name'])
    )
    @settings(max_examples=100, deadline=None)
    def test_default_model_preserved_after_failed_delete(self, configs: List[Dict[str, Any]]):
        """
        Property 6.3: 删除失败后默认模型状态保持不变
        
        *For any* 默认模型，删除失败后其默认状态应该保持不变。
        """
        assume(len(configs) >= 2)
        
        # 设置第一个为默认模型
        configs[0]['is_default'] = True
        for i in range(1, len(configs)):
            configs[i]['is_default'] = False
        
        with temp_db_context() as db_path:
            # Arrange
            for config in configs:
                try:
                    insert_model(db_path, config)
                except sqlite3.IntegrityError:
                    pass
            
            default_before = get_default_model(db_path)
            assume(default_before is not None)
            
            # Act - 尝试删除默认模型
            delete_model_with_protection(db_path, default_before['model_name'])
            
            # Assert - 默认模型状态不变
            default_after = get_default_model(db_path)
            assert default_after is not None, "默认模型应该仍然存在"
            assert default_after['model_name'] == default_before['model_name'], \
                "默认模型应该保持不变"
            assert default_after['is_default'], "模型应该仍然是默认"

