#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI模型配置数据迁移脚本 (SQLite版本)
从环境变量迁移到数据库

此脚本读取.env文件中的AI模型配置，并将其迁移到ai_model_configs表中
支持API密钥加密存储
"""

import os
import sys
import sqlite3
from pathlib import Path
from datetime import datetime

# 添加项目根目录到Python路径（仓库根；不注入 backend/ —— 避免 services/core
# 双命名加载成第二份模块对象）
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

# 加载环境变量
env_path = project_root / '.env'
if env_path.exists():
    load_dotenv(env_path)
else:
    print(f"⚠️  .env文件不存在: {env_path}")
    sys.exit(1)

# 导入配置管理器用于加密
try:
    from backend.services.config_manager import ConfigManager
    config_manager = ConfigManager()
except Exception as e:
    print(f"❌ 无法导入ConfigManager: {e}")
    print("   将使用明文存储API密钥（不推荐）")
    config_manager = None


def get_env_value(key, default=''):
    """获取环境变量值"""
    return os.getenv(key, default)


def get_db_connection():
    """获取SQLite数据库连接"""
    db_path = os.getenv('SQLITE_DATABASE_PATH', './database/autograph_ai.db')
    db_file = project_root / db_path
    
    if not db_file.exists():
        print(f"❌ 数据库文件不存在: {db_file}")
        return None
    
    try:
        conn = sqlite3.connect(str(db_file))
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        print(f"❌ 连接数据库失败: {e}")
        return None


def create_table_if_not_exists(conn):
    """创建ai_model_configs表（如果不存在）"""
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                
                -- 模型标识
                model_name VARCHAR(100) NOT NULL UNIQUE,
                display_name VARCHAR(200) NOT NULL,
                provider VARCHAR(50) NOT NULL,
                
                -- API配置
                api_key TEXT NOT NULL,
                secret_key TEXT,
                base_url VARCHAR(500),
                
                -- 模型参数
                model_type VARCHAR(50) NOT NULL,
                max_tokens INTEGER DEFAULT 2000,
                temperature REAL DEFAULT 0.7,
                
                -- 成本配置
                cost_per_1k_tokens REAL DEFAULT 0.0,
                
                -- 状态管理
                is_default BOOLEAN DEFAULT 0,
                is_enabled BOOLEAN DEFAULT 1,
                is_available BOOLEAN DEFAULT 1,
                
                -- 使用统计
                total_requests INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                total_cost REAL DEFAULT 0.0,
                last_used_at DATETIME,
                
                -- 系统字段
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ai_model_provider ON ai_model_configs(provider)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ai_model_enabled ON ai_model_configs(is_enabled)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ai_model_default ON ai_model_configs(is_default)")
        
        conn.commit()
        print("✓ ai_model_configs表已就绪")
        return True
    except Exception as e:
        print(f"❌ 创建表失败: {e}")
        return False


def migrate_ai_models():
    """从环境变量迁移AI模型配置到数据库"""
    print("="*60)
    print("开始从环境变量迁移AI模型配置...")
    print(f"读取环境变量文件: {env_path}")
    print("="*60)
    
    # 定义需要迁移的模型配置
    models_to_migrate = []
    
    # 1. 通义千问配置 (支持QWEN_API_KEY和DASHSCOPE_API_KEY)
    qwen_api_key = get_env_value('DASHSCOPE_API_KEY') or get_env_value('QWEN_API_KEY')
    if qwen_api_key and qwen_api_key not in ['your_qwen_api_key_here', 'your_dashscope_api_key_here', '']:
        qwen_model = get_env_value('DASHSCOPE_MODEL') or get_env_value('QWEN_MODEL', 'qwen-turbo')
        models_to_migrate.append({
            'model_name': qwen_model,
            'display_name': f'通义千问 {qwen_model}',
            'provider': 'qwen',
            'api_key': qwen_api_key,
            'model_type': qwen_model,
            'max_tokens': int(get_env_value('QWEN_MAX_TOKENS', '2000')),
            'temperature': float(get_env_value('QWEN_TEMPERATURE', '0.7')),
            'cost_per_1k_tokens': 0.002,
            'is_default': True,  # 默认使用通义千问
            'is_enabled': True
        })
        print(f"✓ 找到通义千问配置: {qwen_model}")
    
    # 2. 文心一言配置
    wenxin_api_key = get_env_value('WENXIN_API_KEY')
    wenxin_secret_key = get_env_value('WENXIN_SECRET_KEY')
    if wenxin_api_key and wenxin_api_key not in ['your_wenxin_api_key_here', '']:
        wenxin_model = get_env_value('WENXIN_MODEL', 'ERNIE-Bot-turbo')
        models_to_migrate.append({
            'model_name': wenxin_model,
            'display_name': f'文心一言 {wenxin_model}',
            'provider': 'wenxin',
            'api_key': wenxin_api_key,
            'secret_key': wenxin_secret_key if wenxin_secret_key and wenxin_secret_key != 'your_wenxin_secret_key_here' else None,
            'model_type': wenxin_model,
            'max_tokens': int(get_env_value('WENXIN_MAX_TOKENS', '2000')),
            'temperature': float(get_env_value('WENXIN_TEMPERATURE', '0.7')),
            'cost_per_1k_tokens': 0.003,
            'is_default': False,
            'is_enabled': True
        })
        print(f"✓ 找到文心一言配置: {wenxin_model}")
    
    # 3. 智谱AI配置
    zhipu_api_key = get_env_value('ZHIPU_API_KEY')
    if zhipu_api_key and zhipu_api_key not in ['your_zhipu_api_key_here', '']:
        zhipu_model = get_env_value('ZHIPU_MODEL', 'glm-4-flash')
        models_to_migrate.append({
            'model_name': zhipu_model,
            'display_name': f'智谱AI {zhipu_model}',
            'provider': 'zhipu',
            'api_key': zhipu_api_key,
            'model_type': zhipu_model,
            'max_tokens': int(get_env_value('ZHIPU_MAX_TOKENS', '2000')),
            'temperature': float(get_env_value('ZHIPU_TEMPERATURE', '0.7')),
            'cost_per_1k_tokens': 0.005,
            'is_default': False,
            'is_enabled': True
        })
        print(f"✓ 找到智谱AI配置: {zhipu_model}")
    
    # 4. OpenAI/DeepSeek配置
    openai_api_key = get_env_value('OPENAI_API_KEY')
    if openai_api_key and openai_api_key not in ['your_openai_api_key_here', '']:
        openai_model = get_env_value('OPENAI_MODEL', 'gpt-3.5-turbo')
        openai_base_url = get_env_value('OPENAI_BASE_URL', 'https://api.openai.com/v1')
        
        # 判断是DeepSeek还是OpenAI
        if 'deepseek' in openai_base_url.lower():
            display_name = f'DeepSeek {openai_model}'
            provider = 'openai'  # 使用openai provider，因为API兼容
        else:
            display_name = f'OpenAI {openai_model}'
            provider = 'openai'
        
        # 如果没有其他模型，设置为默认
        is_default = len(models_to_migrate) == 0
        
        models_to_migrate.append({
            'model_name': openai_model,
            'display_name': display_name,
            'provider': provider,
            'api_key': openai_api_key,
            'base_url': openai_base_url,
            'model_type': openai_model,
            'max_tokens': int(get_env_value('OPENAI_MAX_TOKENS', '2000')),
            'temperature': float(get_env_value('OPENAI_TEMPERATURE', '0.7')),
            'cost_per_1k_tokens': 0.002,
            'is_default': is_default,
            'is_enabled': True
        })
        print(f"✓ 找到OpenAI/DeepSeek配置: {openai_model}")
    
    if not models_to_migrate:
        print("\n⚠️  未找到需要迁移的AI模型配置")
        print("请检查.env文件中是否配置了以下任一AI模型的API密钥:")
        print("  - DASHSCOPE_API_KEY (通义千问)")
        print("  - WENXIN_API_KEY (文心一言)")
        print("  - ZHIPU_API_KEY (智谱AI)")
        print("  - OPENAI_API_KEY (OpenAI/DeepSeek)")
        return False
    
    print(f"\n找到 {len(models_to_migrate)} 个模型配置需要迁移\n")
    
    # 连接数据库
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        # 确保表存在
        if not create_table_if_not_exists(conn):
            return False
        
        cursor = conn.cursor()
        migrated_count = 0
        skipped_count = 0
        error_count = 0
        
        for model in models_to_migrate:
            try:
                # 检查模型是否已存在
                cursor.execute("SELECT COUNT(*) FROM ai_model_configs WHERE model_name = ?", (model['model_name'],))
                exists = cursor.fetchone()[0] > 0
                
                if exists:
                    print(f"⚠️  模型 {model['model_name']} 已存在，跳过")
                    skipped_count += 1
                    continue
                
                # 加密API密钥
                if config_manager:
                    print(f"正在加密 {model['display_name']} 的API密钥...")
                    encrypted_api_key = config_manager.encrypt_api_key(model['api_key'])
                    encrypted_secret_key = None
                    if model.get('secret_key'):
                        encrypted_secret_key = config_manager.encrypt_api_key(model['secret_key'])
                else:
                    # 如果无法加密，使用明文（不推荐）
                    encrypted_api_key = model['api_key']
                    encrypted_secret_key = model.get('secret_key')
                
                # 插入模型配置
                cursor.execute("""
                    INSERT INTO ai_model_configs (
                        model_name, display_name, provider, api_key, secret_key, base_url,
                        model_type, max_tokens, temperature, cost_per_1k_tokens,
                        is_default, is_enabled, is_available,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """, (
                    model['model_name'],
                    model['display_name'],
                    model['provider'],
                    encrypted_api_key,
                    encrypted_secret_key,
                    model.get('base_url'),
                    model['model_type'],
                    model['max_tokens'],
                    model['temperature'],
                    model['cost_per_1k_tokens'],
                    1 if model['is_default'] else 0,
                    1 if model['is_enabled'] else 0,
                    1  # is_available
                ))
                
                print(f"✅ 成功迁移模型: {model['display_name']} ({model['model_name']})")
                migrated_count += 1
                
            except Exception as e:
                print(f"❌ 迁移模型 {model.get('model_name', 'unknown')} 失败: {str(e)}")
                error_count += 1
                continue
        
        conn.commit()
        
        print(f"\n{'='*60}")
        print("迁移完成:")
        print(f"  ✅ 成功迁移: {migrated_count} 个模型")
        print(f"  ⚠️  跳过已存在: {skipped_count} 个模型")
        if error_count > 0:
            print(f"  ❌ 迁移失败: {error_count} 个模型")
        print(f"{'='*60}")
        
        # 显示迁移后的模型列表
        print("\n当前数据库中的AI模型配置:")
        cursor.execute("""
            SELECT model_name, display_name, provider, is_default, is_enabled 
            FROM ai_model_configs 
            ORDER BY is_default DESC, created_at ASC
        """)
        
        rows = cursor.fetchall()
        if rows:
            for row in rows:
                default_mark = " [默认]" if row[3] else ""
                enabled_mark = " [启用]" if row[4] else " [禁用]"
                print(f"  - {row[1]} ({row[0]}) - {row[2]}{default_mark}{enabled_mark}")
        else:
            print("  (无)")
        
        return migrated_count > 0
        
    except Exception as e:
        conn.rollback()
        print(f"❌ 迁移失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        conn.close()


def verify_migration():
    """验证迁移结果"""
    print(f"\n{'='*60}")
    print("验证迁移结果...")
    print(f"{'='*60}\n")
    
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        # 检查表是否存在
        cursor.execute("""
            SELECT COUNT(*) 
            FROM sqlite_master 
            WHERE type='table' AND name='ai_model_configs'
        """)
        table_exists = cursor.fetchone()[0] > 0
        
        if not table_exists:
            print("❌ ai_model_configs表不存在")
            print("   请先运行迁移脚本")
            return False
        
        print("✓ ai_model_configs表存在")
        
        # 检查数据
        cursor.execute("SELECT COUNT(*) FROM ai_model_configs")
        count = cursor.fetchone()[0]
        
        if count == 0:
            print("⚠️  ai_model_configs表中没有数据")
            print("   这可能是因为.env文件中没有配置AI模型的API密钥")
            return False
        
        print(f"✓ 表中有 {count} 个模型配置")
        
        # 检查是否有默认模型
        cursor.execute("SELECT COUNT(*) FROM ai_model_configs WHERE is_default = 1")
        default_count = cursor.fetchone()[0]
        
        if default_count == 0:
            print("⚠️  没有设置默认模型")
            print("   建议至少设置一个模型为默认模型")
            return False
        elif default_count > 1:
            print(f"⚠️  有 {default_count} 个默认模型，这可能导致问题")
            print("   建议只保留一个默认模型")
            return False
        
        print(f"✓ 有 {default_count} 个默认模型")
        
        # 检查API密钥是否已加密
        cursor.execute("SELECT api_key FROM ai_model_configs LIMIT 1")
        sample_key = cursor.fetchone()[0]
        
        if sample_key:
            # 加密的密钥应该是base64编码的，通常包含特殊字符
            is_encrypted = len(sample_key) > 50 and ('=' in sample_key or '_' in sample_key or '-' in sample_key)
            if is_encrypted:
                print("✓ API密钥已加密存储")
            else:
                print("⚠️  API密钥可能未加密（明文存储）")
        
        # 显示详细信息
        print("\n模型配置详情:")
        cursor.execute("""
            SELECT model_name, display_name, provider, is_default, is_enabled, is_available
            FROM ai_model_configs 
            ORDER BY is_default DESC, created_at ASC
        """)
        
        for row in cursor.fetchall():
            status_parts = []
            if row[3]:  # is_default
                status_parts.append("默认")
            if row[4]:  # is_enabled
                status_parts.append("启用")
            else:
                status_parts.append("禁用")
            if row[5]:  # is_available
                status_parts.append("可用")
            else:
                status_parts.append("不可用")
            
            status = ", ".join(status_parts)
            print(f"  - {row[1]} ({row[0]}) - {row[2]} [{status}]")
        
        print(f"\n{'='*60}")
        print("✅ 验证通过: 迁移成功完成")
        print(f"{'='*60}")
        return True
        
    except Exception as e:
        print(f"\n❌ 验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='AI模型配置数据迁移脚本 (SQLite)')
    parser.add_argument('--verify', action='store_true', help='仅验证迁移结果')
    args = parser.parse_args()
    
    if args.verify:
        success = verify_migration()
    else:
        success = migrate_ai_models()
        if success:
            verify_migration()
    
    sys.exit(0 if success else 1)
