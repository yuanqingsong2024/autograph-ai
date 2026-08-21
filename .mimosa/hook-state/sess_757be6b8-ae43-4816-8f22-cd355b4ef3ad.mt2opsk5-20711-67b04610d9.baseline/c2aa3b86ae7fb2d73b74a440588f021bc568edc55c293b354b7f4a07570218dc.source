#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
创建用户采集偏好表迁移脚本

需求: 15.1, 15.2
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from backend.core.database_config import db_manager, get_database_info


def run_migration():
    """运行迁移"""
    db_info = get_database_info()
    
    print(f"🗄️ 数据库类型: {db_info['type']}")
    
    if db_info['is_sqlite']:
        run_sqlite_migration()
    else:
        run_postgresql_migration()


def run_sqlite_migration():
    """运行SQLite迁移"""
    print("📦 执行SQLite迁移...")
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS user_collection_preferences (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE,
        default_method VARCHAR(20) DEFAULT 'auto',
        remember_choice BOOLEAN DEFAULT TRUE,
        cost_warning_threshold REAL DEFAULT 10.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """
    
    create_index_sql = """
    CREATE INDEX IF NOT EXISTS idx_user_collection_preferences_user_id 
        ON user_collection_preferences(user_id)
    """
    
    try:
        # 创建表
        db_manager.execute_update(create_table_sql)
        print("✅ 表 user_collection_preferences 创建成功")
        
        # 创建索引
        db_manager.execute_update(create_index_sql)
        print("✅ 索引创建成功")
        
        # 验证表是否创建成功
        result = db_manager.execute_query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='user_collection_preferences'"
        )
        
        if result:
            print("✅ 迁移完成: user_collection_preferences 表已创建")
        else:
            print("❌ 迁移失败: 表未创建")
            
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        raise


def run_postgresql_migration():
    """运行PostgreSQL迁移"""
    print("📦 执行PostgreSQL迁移...")
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS user_collection_preferences (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL UNIQUE,
        default_method VARCHAR(20) DEFAULT 'auto',
        remember_choice BOOLEAN DEFAULT TRUE,
        cost_warning_threshold DECIMAL(10, 2) DEFAULT 10.0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_user_collection_preferences_user
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """
    
    create_index_sql = """
    CREATE INDEX IF NOT EXISTS idx_user_collection_preferences_user_id 
        ON user_collection_preferences(user_id)
    """
    
    try:
        # 创建表
        db_manager.execute_update(create_table_sql)
        print("✅ 表 user_collection_preferences 创建成功")
        
        # 创建索引
        db_manager.execute_update(create_index_sql)
        print("✅ 索引创建成功")
        
        print("✅ PostgreSQL迁移完成")
        
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        raise


def check_table_exists():
    """检查表是否存在"""
    db_info = get_database_info()
    
    if db_info['is_sqlite']:
        result = db_manager.execute_query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='user_collection_preferences'"
        )
    else:
        result = db_manager.execute_query(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename='user_collection_preferences'"
        )
    
    return len(result) > 0


if __name__ == "__main__":
    print("🚀 开始执行用户采集偏好表迁移...")
    
    if check_table_exists():
        print("ℹ️ 表 user_collection_preferences 已存在，跳过迁移")
    else:
        run_migration()
    
    print("🎉 迁移脚本执行完成")
