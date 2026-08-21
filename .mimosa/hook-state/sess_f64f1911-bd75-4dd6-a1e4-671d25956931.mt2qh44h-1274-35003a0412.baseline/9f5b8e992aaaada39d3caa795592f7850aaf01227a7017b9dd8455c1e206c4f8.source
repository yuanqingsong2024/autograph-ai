#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库初始化脚本

根据配置初始化SQLite或PostgreSQL数据库
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from backend.core.database_config import db_manager, get_database_info

def init_sqlite_database():
    """初始化SQLite数据库"""
    print("🗄️ 初始化SQLite数据库...")
    
    # 确保数据库目录存在
    db_dir = os.path.dirname(db_manager.sqlite_path)
    os.makedirs(db_dir, exist_ok=True)
    
    # 读取建表脚本
    schema_file = project_root / "database" / "migrations" / "001_initial_schema.sql"
    
    if not schema_file.exists():
        print(f"❌ 找不到SQLite建表脚本: {schema_file}")
        return False
    
    try:
        with open(schema_file, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
        
        with db_manager.get_sqlite_connection() as conn:
            cursor = conn.cursor()
            
            # 分割并执行SQL语句
            statements = schema_sql.split(';')
            for statement in statements:
                statement = statement.strip()
                if statement and not statement.startswith('--'):
                    try:
                        cursor.execute(statement)
                    except Exception as e:
                        print(f"⚠️ 执行SQL语句失败: {statement[:50]}... - {e}")
            
            conn.commit()
            print("✅ SQLite数据库初始化成功")
            
            # 验证表创建
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            print(f"📋 创建了 {len(tables)} 个表: {', '.join([t[0] for t in tables])}")
            
            return True
            
    except Exception as e:
        print(f"❌ SQLite数据库初始化失败: {e}")
        return False

def init_postgresql_database():
    """初始化PostgreSQL数据库"""
    print("🐘 初始化PostgreSQL数据库...")
    
    try:
        from backend.core.database import init_database
        return init_database()
    except Exception as e:
        print(f"❌ PostgreSQL数据库初始化失败: {e}")
        return False

def create_sample_data():
    """创建示例数据"""
    print("📝 创建示例数据...")
    
    try:
        # 创建默认用户
        user_query = """
            INSERT OR IGNORE INTO users 
            (id, username, email, password_hash, full_name, is_active, is_admin, created_at)
            VALUES (1, 'admin', 'admin@autograph.ai', 'hashed_password', '管理员', 'true', 'true', datetime('now'))
        """
        
        db_manager.execute_update(user_query)
        
        # 创建示例配置
        config_queries = [
            """
            INSERT OR IGNORE INTO user_configs 
            (user_id, config_key, config_value, category, created_at, updated_at)
            VALUES (1, 'system.initialized', 'true', 'system', datetime('now'), datetime('now'))
            """,
            """
            INSERT OR IGNORE INTO user_configs 
            (user_id, config_key, config_value, category, created_at, updated_at)
            VALUES (1, 'platform.wechat', '{"enabled": false, "config": {}}', 'platform', datetime('now'), datetime('now'))
            """,
            """
            INSERT OR IGNORE INTO user_configs 
            (user_id, config_key, config_value, category, created_at, updated_at)
            VALUES (1, 'platform.weibo', '{"enabled": false, "config": {}}', 'platform', datetime('now'), datetime('now'))
            """
        ]
        
        for query in config_queries:
            db_manager.execute_update(query)
        
        print("✅ 示例数据创建成功")
        return True
        
    except Exception as e:
        print(f"❌ 创建示例数据失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("数据库初始化工具")
    print("=" * 60)
    
    # 显示当前配置
    db_info = get_database_info()
    print(f"🗄️ 数据库类型: {db_info['type'].upper()}")
    
    if db_info['is_sqlite']:
        print(f"📁 SQLite路径: {db_info['sqlite_path']}")
    else:
        print(f"🐘 PostgreSQL URL: {db_info['postgresql_url']}")
    
    # 初始化数据库
    if db_info['is_sqlite']:
        success = init_sqlite_database()
    else:
        success = init_postgresql_database()
    
    if not success:
        print("❌ 数据库初始化失败")
        return
    
    # 测试连接
    if db_manager.test_connection():
        print("✅ 数据库连接测试成功")
        
        # 创建示例数据
        create_sample_data()
        
        # 显示统计信息
        try:
            if db_info['is_sqlite']:
                tables_result = db_manager.execute_query("SELECT name FROM sqlite_master WHERE type='table'")
                table_count = len(tables_result)
            else:
                tables_result = db_manager.execute_query("SELECT tablename FROM pg_tables WHERE schemaname='public'")
                table_count = len(tables_result)
            
            config_result = db_manager.execute_query("SELECT COUNT(*) as count FROM user_configs")
            config_count = config_result[0]['count'] if config_result else 0
            
            print(f"📊 数据库统计:")
            print(f"  - 表数量: {table_count}")
            print(f"  - 配置数量: {config_count}")
            
        except Exception as e:
            print(f"⚠️ 获取统计信息失败: {e}")
        
        print("\n🎉 数据库初始化完成！")
        
        if db_info['is_sqlite']:
            print("💡 提示: 当前使用SQLite数据库，适合开发环境")
            print("💡 生产环境可设置 DATABASE_TYPE=postgresql 切换到PostgreSQL")
        else:
            print("💡 提示: 当前使用PostgreSQL数据库，适合生产环境")
            print("💡 开发环境可设置 DATABASE_TYPE=sqlite 切换到SQLite")
    else:
        print("❌ 数据库连接测试失败")

if __name__ == "__main__":
    main()