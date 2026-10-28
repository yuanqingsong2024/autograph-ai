#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI模型配置数据迁移脚本
从环境变量迁移到数据库

此脚本读取.env文件中的AI模型配置，并将其迁移到ai_model_configs表中
支持API密钥加密存储
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到Python路径（仓库根，双导入收敛：services.core 统一 backend.* 前缀）
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import text
from backend.core.database import SessionLocal
from dotenv import load_dotenv
from backend.services.config_manager import ConfigManager

# 加载环境变量
env_path = project_root / '.env'
if env_path.exists():
    load_dotenv(env_path)
else:
    print(f"⚠️  .env文件不存在: {env_path}")
    load_dotenv()

# 初始化配置管理器用于加密
config_manager = ConfigManager()

def get_env_value(key, default=''):
    """获取环境变量值"""
    return os.getenv(key, default)

def migrate_ai_models():
    """从环境变量迁移AI模型配置到数据库"""
    print("开始从环境变量迁移AI模型配置...")
    print(f"读取环境变量文件: {env_path}")
    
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
    
    # 4. OpenAI配置
    openai_api_key = get_env_value('OPENAI_API_KEY')
    if openai_api_key and openai_api_key not in ['your_openai_api_key_here', '']:
        openai_model = get_env_value('OPENAI_MODEL', 'gpt-3.5-turbo')
        models_to_migrate.append({
            'model_name': openai_model,
            'display_name': f'OpenAI {openai_model}',
            'provider': 'openai',
            'api_key': openai_api_key,
            'base_url': get_env_value('OPENAI_BASE_URL', 'https://api.openai.com/v1'),
            'model_type': openai_model,
            'max_tokens': int(get_env_value('OPENAI_MAX_TOKENS', '2000')),
            'temperature': float(get_env_value('OPENAI_TEMPERATURE', '0.7')),
            'cost_per_1k_tokens': 0.002,
            'is_default': False,
            'is_enabled': True
        })
        print(f"✓ 找到OpenAI配置: {openai_model}")
    
    if not models_to_migrate:
        print("\n⚠️  未找到需要迁移的AI模型配置")
        print("请检查.env文件中是否配置了以下任一AI模型的API密钥:")
        print("  - DASHSCOPE_API_KEY (通义千问)")
        print("  - WENXIN_API_KEY (文心一言)")
        print("  - ZHIPU_API_KEY (智谱AI)")
        print("  - OPENAI_API_KEY (OpenAI)")
        return False
    
    print(f"\n找到 {len(models_to_migrate)} 个模型配置需要迁移\n")
    
    # 执行迁移
    db = SessionLocal()
    try:
        migrated_count = 0
        skipped_count = 0
        error_count = 0
        
        for model in models_to_migrate:
            try:
                # 检查模型是否已存在
                check_sql = text("SELECT COUNT(*) FROM ai_model_configs WHERE model_name = :model_name")
                result = db.execute(check_sql, {'model_name': model['model_name']})
                exists = result.scalar() > 0
                
                if exists:
                    print(f"⚠️  模型 {model['model_name']} 已存在，跳过")
                    skipped_count += 1
                    continue
                
                # 加密API密钥
                print(f"正在加密 {model['display_name']} 的API密钥...")
                encrypted_api_key = config_manager.encrypt_api_key(model['api_key'])
                encrypted_secret_key = None
                if model.get('secret_key'):
                    encrypted_secret_key = config_manager.encrypt_api_key(model['secret_key'])
                
                # 插入模型配置
                insert_sql = text("""
                    INSERT INTO ai_model_configs (
                        model_name, display_name, provider, api_key, secret_key, base_url,
                        model_type, max_tokens, temperature, cost_per_1k_tokens,
                        is_default, is_enabled, is_available,
                        created_at, updated_at
                    ) VALUES (
                        :model_name, :display_name, :provider, :api_key, :secret_key, :base_url,
                        :model_type, :max_tokens, :temperature, :cost_per_1k_tokens,
                        :is_default, :is_enabled, TRUE,
                        CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                    )
                """)
                
                db.execute(insert_sql, {
                    'model_name': model['model_name'],
                    'display_name': model['display_name'],
                    'provider': model['provider'],
                    'api_key': encrypted_api_key,
                    'secret_key': encrypted_secret_key,
                    'base_url': model.get('base_url'),
                    'model_type': model['model_type'],
                    'max_tokens': model['max_tokens'],
                    'temperature': model['temperature'],
                    'cost_per_1k_tokens': model['cost_per_1k_tokens'],
                    'is_default': model['is_default'],
                    'is_enabled': model['is_enabled']
                })
                
                print(f"✅ 成功迁移模型: {model['display_name']} ({model['model_name']})")
                migrated_count += 1
                
            except Exception as e:
                print(f"❌ 迁移模型 {model.get('model_name', 'unknown')} 失败: {str(e)}")
                error_count += 1
                continue
        
        db.commit()
        
        print(f"\n{'='*60}")
        print("迁移完成:")
        print(f"  ✅ 成功迁移: {migrated_count} 个模型")
        print(f"  ⚠️  跳过已存在: {skipped_count} 个模型")
        if error_count > 0:
            print(f"  ❌ 迁移失败: {error_count} 个模型")
        print(f"{'='*60}")
        
        # 显示迁移后的模型列表
        print("\n当前数据库中的AI模型配置:")
        result = db.execute(text("""
            SELECT model_name, display_name, provider, is_default, is_enabled 
            FROM ai_model_configs 
            ORDER BY is_default DESC, created_at ASC
        """))
        
        rows = result.fetchall()
        if rows:
            for row in rows:
                default_mark = " [默认]" if row[3] else ""
                enabled_mark = " [启用]" if row[4] else " [禁用]"
                print(f"  - {row[1]} ({row[0]}) - {row[2]}{default_mark}{enabled_mark}")
        else:
            print("  (无)")
        
        return migrated_count > 0
        
    except Exception as e:
        db.rollback()
        print(f"❌ 迁移失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

def verify_migration():
    """验证迁移结果"""
    print(f"\n{'='*60}")
    print("验证迁移结果...")
    print(f"{'='*60}\n")
    
    db = SessionLocal()
    try:
        # 检查表是否存在 (兼容SQLite和PostgreSQL)
        try:
            # 尝试SQLite方式
            result = db.execute(text("""
                SELECT COUNT(*) 
                FROM sqlite_master 
                WHERE type='table' AND name='ai_model_configs'
            """))
            table_exists = result.scalar() > 0
        except:
            # 尝试PostgreSQL方式
            try:
                result = db.execute(text("""
                    SELECT COUNT(*) 
                    FROM information_schema.tables 
                    WHERE table_name = 'ai_model_configs'
                """))
                table_exists = result.scalar() > 0
            except:
                # 直接尝试查询表
                try:
                    db.execute(text("SELECT 1 FROM ai_model_configs LIMIT 1"))
                    table_exists = True
                except:
                    table_exists = False
        
        if not table_exists:
            print("❌ ai_model_configs表不存在")
            print("   请先运行表迁移脚本: python backend/migrations/006_create_ai_model_configs.py")
            return False
        
        print("✓ ai_model_configs表存在")
        
        # 检查数据
        result = db.execute(text("SELECT COUNT(*) FROM ai_model_configs"))
        count = result.scalar()
        
        if count == 0:
            print("⚠️  ai_model_configs表中没有数据")
            print("   这可能是因为.env文件中没有配置AI模型的API密钥")
            return False
        
        print(f"✓ 表中有 {count} 个模型配置")
        
        # 检查是否有默认模型
        result = db.execute(text("SELECT COUNT(*) FROM ai_model_configs WHERE is_default = 1 OR is_default = TRUE"))
        default_count = result.scalar()
        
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
        result = db.execute(text("SELECT api_key FROM ai_model_configs LIMIT 1"))
        sample_key = result.scalar()
        
        if sample_key:
            # 加密的密钥应该是base64编码的，通常包含特殊字符
            is_encrypted = len(sample_key) > 50 and ('=' in sample_key or '_' in sample_key or '-' in sample_key)
            if is_encrypted:
                print("✓ API密钥已加密存储")
            else:
                print("⚠️  API密钥可能未加密（明文存储）")
        
        # 显示详细信息
        print("\n模型配置详情:")
        result = db.execute(text("""
            SELECT model_name, display_name, provider, is_default, is_enabled, is_available
            FROM ai_model_configs 
            ORDER BY is_default DESC, created_at ASC
        """))
        
        for row in result:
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
        db.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='AI模型配置数据迁移脚本')
    parser.add_argument('--verify', action='store_true', help='仅验证迁移结果')
    args = parser.parse_args()
    
    if args.verify:
        success = verify_migration()
    else:
        success = migrate_ai_models()
        if success:
            verify_migration()
    
    sys.exit(0 if success else 1)
