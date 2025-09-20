#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库重置脚本
删除现有数据库并重新创建，支持SQLite和PostgreSQL
"""

import os
import sys
from pathlib import Path
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.database import Base, engine, init_database, DATABASE_URL

def reset_postgresql_database():
    """重置PostgreSQL数据库"""
    try:
        # 解析数据库连接信息
        from urllib.parse import urlparse
        parsed = urlparse(DATABASE_URL)
        
        db_config = {
            'host': parsed.hostname or 'localhost',
            'port': parsed.port or 5432,
            'user': parsed.username,
            'password': parsed.password,
            'database': parsed.path[1:] if parsed.path else 'autograph_db'  # 移除开头的 '/'
        }
        
        print(f"🔗 连接到PostgreSQL服务器: {db_config['host']}:{db_config['port']}")
        
        # 连接到PostgreSQL服务器（不指定数据库）
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database='postgres'  # 连接到默认数据库
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # 终止所有连接到目标数据库的会话
        cursor.execute(f"""
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = '{db_config['database']}' AND pid <> pg_backend_pid()
        """)
        
        # 删除数据库（如果存在）
        cursor.execute(f"DROP DATABASE IF EXISTS {db_config['database']}")
        print(f"✅ 已删除数据库: {db_config['database']}")
        
        # 创建新数据库
        cursor.execute(f"CREATE DATABASE {db_config['database']}")
        print(f"✅ 已创建数据库: {db_config['database']}")
        
        cursor.close()
        conn.close()
        
        # 重新创建所有表
        Base.metadata.create_all(bind=engine)
        print("✅ 已重新创建所有数据库表")
        
        return True
        
    except Exception as e:
        print(f"❌ PostgreSQL数据库重置失败: {e}")
        return False

def reset_sqlite_database():
    """重置SQLite数据库"""
    try:
        # 删除现有数据库文件
        db_file = "autograph.db"
        if os.path.exists(db_file):
            os.remove(db_file)
            print(f"✅ 已删除现有数据库文件: {db_file}")
        
        # 删除所有表（如果存在）
        Base.metadata.drop_all(bind=engine)
        print("✅ 已删除所有数据库表")
        
        # 重新创建所有表
        Base.metadata.create_all(bind=engine)
        print("✅ 已重新创建所有数据库表")
        
        return True
        
    except Exception as e:
        print(f"❌ SQLite数据库重置失败: {e}")
        return False

def reset_database():
    """重置数据库（自动检测数据库类型）"""
    try:
        print("🚀 开始重置数据库...")
        print(f"📊 数据库类型: {'PostgreSQL' if DATABASE_URL.startswith('postgresql') else 'SQLite'}")
        
        # 根据数据库类型选择重置方法
        if DATABASE_URL.startswith('postgresql'):
            success = reset_postgresql_database()
        else:
            success = reset_sqlite_database()
        
        if not success:
            return False
        
        # 验证表结构
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"✅ 数据库表列表: {tables}")
        
        # 检查每个表的列
        for table_name in tables:
            columns = inspector.get_columns(table_name)
            print(f"📋 表 {table_name} 的列:")
            for column in columns:
                nullable_info = '' if column['nullable'] else ' (NOT NULL)'
                print(f"  - {column['name']}: {column['type']}{nullable_info}")
        
        print("🎉 数据库重置完成！")
        return True
        
    except Exception as e:
        print(f"❌ 数据库重置失败: {e}")
        return False

if __name__ == "__main__":
    reset_database()