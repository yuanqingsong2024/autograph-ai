#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI模型配置表迁移脚本
创建时间: 2024-11-13
版本: 1.0.0

此脚本创建ai_model_configs表，用于存储AI模型的配置信息
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径（仓库根，双导入收敛：core/services 统一 backend.* 前缀）
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import text
from backend.core.database import engine, SessionLocal
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def run_migration():
    """执行迁移"""
    print("开始执行AI模型配置表迁移...")
    
    # 读取PostgreSQL迁移脚本
    migration_file = project_root.parent / "database" / "migrations" / "006_ai_model_configs_postgresql.sql"
    
    if not migration_file.exists():
        print(f"❌ 迁移文件不存在: {migration_file}")
        return False
    
    try:
        with open(migration_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # 分割SQL语句（按分号分割，但要注意函数定义中的分号）
        # 使用更智能的分割方式
        statements = []
        current_statement = []
        in_function = False
        
        for line in sql_content.split('\n'):
            # 跳过注释行
            if line.strip().startswith('--'):
                continue
            
            # 检测函数定义的开始和结束
            if 'CREATE OR REPLACE FUNCTION' in line or 'CREATE FUNCTION' in line:
                in_function = True
            
            current_statement.append(line)
            
            # 如果在函数定义中，查找$$结束符
            if in_function:
                if '$$' in line and current_statement.count('$$') >= 2:
                    in_function = False
                    # 继续收集到分号
                    continue
            
            # 如果不在函数中，遇到分号就是语句结束
            if not in_function and line.strip().endswith(';'):
                statement = '\n'.join(current_statement)
                if statement.strip():
                    statements.append(statement)
                current_statement = []
        
        # 添加最后一个语句（如果有）
        if current_statement:
            statement = '\n'.join(current_statement)
            if statement.strip():
                statements.append(statement)
        
        # 执行迁移
        db = SessionLocal()
        try:
            for i, statement in enumerate(statements, 1):
                if statement.strip():
                    try:
                        print(f"执行语句 {i}/{len(statements)}...")
                        db.execute(text(statement))
                        db.commit()
                    except Exception as e:
                        # 如果是"已存在"类型的错误，可以忽略
                        error_msg = str(e).lower()
                        if 'already exists' in error_msg or '已存在' in error_msg:
                            print(f"⚠️  语句 {i} 已存在，跳过")
                            db.rollback()
                            continue
                        else:
                            raise
            
            print("✅ AI模型配置表迁移成功完成")
            print("📋 创建的表: ai_model_configs")
            print("📋 创建的索引: 5个")
            print("📋 创建的触发器: 3个")
            return True
            
        except Exception as e:
            db.rollback()
            print(f"❌ 迁移失败: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            db.close()
            
    except Exception as e:
        print(f"❌ 读取迁移文件失败: {e}")
        return False

def rollback_migration():
    """回滚迁移"""
    print("开始回滚AI模型配置表迁移...")
    
    rollback_sql = """
    -- 删除触发器
    DROP TRIGGER IF EXISTS trigger_prevent_delete_default_model ON ai_model_configs;
    DROP TRIGGER IF EXISTS trigger_ensure_single_default_model ON ai_model_configs;
    DROP TRIGGER IF EXISTS trigger_update_ai_model_configs_timestamp ON ai_model_configs;
    
    -- 删除触发器函数
    DROP FUNCTION IF EXISTS prevent_delete_default_model();
    DROP FUNCTION IF EXISTS ensure_single_default_model();
    DROP FUNCTION IF EXISTS update_ai_model_configs_timestamp();
    
    -- 删除表
    DROP TABLE IF EXISTS ai_model_configs;
    """
    
    db = SessionLocal()
    try:
        db.execute(text(rollback_sql))
        db.commit()
        print("✅ 迁移回滚成功")
        return True
    except Exception as e:
        db.rollback()
        print(f"❌ 回滚失败: {e}")
        return False
    finally:
        db.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='AI模型配置表迁移脚本')
    parser.add_argument('--rollback', action='store_true', help='回滚迁移')
    args = parser.parse_args()
    
    if args.rollback:
        success = rollback_migration()
    else:
        success = run_migration()
    
    sys.exit(0 if success else 1)
