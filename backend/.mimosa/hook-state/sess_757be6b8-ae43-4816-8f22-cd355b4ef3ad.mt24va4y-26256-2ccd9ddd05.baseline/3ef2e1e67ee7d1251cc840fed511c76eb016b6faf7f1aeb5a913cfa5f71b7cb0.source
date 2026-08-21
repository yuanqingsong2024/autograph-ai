#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
创建临时采集结果表迁移脚本

需求: 5.1
用途: 存储采集任务完成后的临时结果，等待用户筛选保留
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
    CREATE TABLE IF NOT EXISTS temp_collection_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id VARCHAR(36) NOT NULL,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        content TEXT,
        source VARCHAR(50),
        source_url TEXT,
        author VARCHAR(100),
        images TEXT,
        featured_image TEXT,
        metadata TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        expires_at DATETIME,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """
    
    indexes = [
        """CREATE INDEX IF NOT EXISTS idx_temp_collection_results_session_id 
           ON temp_collection_results(session_id)""",
        """CREATE INDEX IF NOT EXISTS idx_temp_collection_results_user_id 
           ON temp_collection_results(user_id)""",
        """CREATE INDEX IF NOT EXISTS idx_temp_collection_results_expires_at 
           ON temp_collection_results(expires_at)""",
        """CREATE INDEX IF NOT EXISTS idx_temp_collection_results_session_user 
           ON temp_collection_results(session_id, user_id)"""
    ]
    
    try:
        # 创建表
        db_manager.execute_update(create_table_sql)
        print("✅ 表 temp_collection_results 创建成功")
        
        # 创建索引
        for index_sql in indexes:
            db_manager.execute_update(index_sql)
        print("✅ 索引创建成功")
        
        # 验证表是否创建成功
        result = db_manager.execute_query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='temp_collection_results'"
        )
        
        if result:
            print("✅ 迁移完成: temp_collection_results 表已创建")
        else:
            print("❌ 迁移失败: 表未创建")
            
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        raise


def run_postgresql_migration():
    """运行PostgreSQL迁移"""
    print("📦 执行PostgreSQL迁移...")
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS temp_collection_results (
        id SERIAL PRIMARY KEY,
        session_id VARCHAR(36) NOT NULL,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        content TEXT,
        source VARCHAR(50),
        source_url TEXT,
        author VARCHAR(100),
        images JSONB,
        featured_image JSONB,
        metadata JSONB,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP,
        CONSTRAINT fk_temp_collection_results_user
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """
    
    indexes = [
        """CREATE INDEX IF NOT EXISTS idx_temp_collection_results_session_id 
           ON temp_collection_results(session_id)""",
        """CREATE INDEX IF NOT EXISTS idx_temp_collection_results_user_id 
           ON temp_collection_results(user_id)""",
        """CREATE INDEX IF NOT EXISTS idx_temp_collection_results_expires_at 
           ON temp_collection_results(expires_at)""",
        """CREATE INDEX IF NOT EXISTS idx_temp_collection_results_session_user 
           ON temp_collection_results(session_id, user_id)"""
    ]
    
    try:
        # 创建表
        db_manager.execute_update(create_table_sql)
        print("✅ 表 temp_collection_results 创建成功")
        
        # 创建索引
        for index_sql in indexes:
            db_manager.execute_update(index_sql)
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
            "SELECT name FROM sqlite_master WHERE type='table' AND name='temp_collection_results'"
        )
    else:
        result = db_manager.execute_query(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename='temp_collection_results'"
        )
    
    return len(result) > 0


if __name__ == "__main__":
    print("🚀 开始执行临时采集结果表迁移...")
    
    if check_table_exists():
        print("ℹ️ 表 temp_collection_results 已存在，跳过迁移")
    else:
        run_migration()
    
    print("🎉 迁移脚本执行完成")
