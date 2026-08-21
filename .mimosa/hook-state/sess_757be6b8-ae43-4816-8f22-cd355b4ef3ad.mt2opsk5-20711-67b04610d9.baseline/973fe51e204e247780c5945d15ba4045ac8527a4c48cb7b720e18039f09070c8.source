#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库表结构同步脚本

确保SQLite数据库表结构与最新的schema保持一致
"""

import os
import sys
import sqlite3
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from backend.core.database_config import db_manager

class DatabaseSchemaSyncer:
    """数据库表结构同步器"""
    
    def __init__(self):
        self.db_path = db_manager.sqlite_path
        
    def get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_table_info(self, table_name: str):
        """获取表结构信息"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table_name})")
            return cursor.fetchall()
    
    def table_exists(self, table_name: str):
        """检查表是否存在"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
            return cursor.fetchone() is not None
    
    def add_column_if_not_exists(self, table_name: str, column_name: str, column_type: str, default_value: str = None):
        """如果列不存在则添加"""
        table_info = self.get_table_info(table_name)
        existing_columns = [col[1] for col in table_info]
        
        if column_name not in existing_columns:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                alter_sql = f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
                if default_value:
                    alter_sql += f" DEFAULT {default_value}"
                
                try:
                    cursor.execute(alter_sql)
                    conn.commit()
                    print(f"✅ 添加列: {table_name}.{column_name}")
                    return True
                except Exception as e:
                    print(f"❌ 添加列失败: {table_name}.{column_name} - {e}")
                    return False
        else:
            print(f"ℹ️ 列已存在: {table_name}.{column_name}")
            return True
    
    def create_table_if_not_exists(self, table_name: str, create_sql: str):
        """如果表不存在则创建"""
        if not self.table_exists(table_name):
            with self.get_connection() as conn:
                cursor = conn.cursor()
                try:
                    cursor.execute(create_sql)
                    conn.commit()
                    print(f"✅ 创建表: {table_name}")
                    return True
                except Exception as e:
                    print(f"❌ 创建表失败: {table_name} - {e}")
                    return False
        else:
            print(f"ℹ️ 表已存在: {table_name}")
            return True
    
    def sync_users_table(self):
        """同步users表结构"""
        print("🔄 同步users表结构...")
        
        # 添加缺失的列
        self.add_column_if_not_exists('users', 'full_name', 'VARCHAR(200)')
        self.add_column_if_not_exists('users', 'avatar_url', 'VARCHAR(500)')
        self.add_column_if_not_exists('users', 'bio', 'TEXT')
        self.add_column_if_not_exists('users', 'role', 'VARCHAR(50)', "'user'")
        self.add_column_if_not_exists('users', 'is_verified', 'BOOLEAN', 'FALSE')
        self.add_column_if_not_exists('users', 'last_login', 'DATETIME')
        self.add_column_if_not_exists('users', 'login_count', 'INTEGER', '0')
        self.add_column_if_not_exists('users', 'github_id', 'VARCHAR(50)')
        self.add_column_if_not_exists('users', 'google_id', 'VARCHAR(50)')
    
    def sync_user_configs_table(self):
        """同步user_configs表结构"""
        print("🔄 同步user_configs表结构...")
        
        self.add_column_if_not_exists('user_configs', 'category', 'VARCHAR(50)')
        self.add_column_if_not_exists('user_configs', 'is_active', 'BOOLEAN', 'TRUE')
    
    def sync_generated_contents_table(self):
        """同步generated_contents表结构"""
        print("🔄 同步generated_contents表结构...")
        
        self.add_column_if_not_exists('generated_contents', 'summary', 'TEXT')
        self.add_column_if_not_exists('generated_contents', 'platform', 'VARCHAR(50)')
        self.add_column_if_not_exists('generated_contents', 'style', 'VARCHAR(50)')
        self.add_column_if_not_exists('generated_contents', 'source_data_ids', 'TEXT')
        self.add_column_if_not_exists('generated_contents', 'generation_params', 'TEXT')
        self.add_column_if_not_exists('generated_contents', 'ai_model', 'VARCHAR(100)')
        self.add_column_if_not_exists('generated_contents', 'quality_score', 'REAL', '0.0')
        self.add_column_if_not_exists('generated_contents', 'seo_score', 'REAL', '0.0')
        self.add_column_if_not_exists('generated_contents', 'char_count', 'INTEGER', '0')
        self.add_column_if_not_exists('generated_contents', 'quality_details', 'TEXT')
        self.add_column_if_not_exists('generated_contents', 'seo_details', 'TEXT')
    
    def create_missing_tables(self):
        """创建缺失的表"""
        print("🔄 创建缺失的表...")
        
        # 采集内容表
        collected_contents_sql = """
        CREATE TABLE IF NOT EXISTS collected_contents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title VARCHAR(500) NOT NULL,
            content TEXT,
            source_platform VARCHAR(50),
            source_url VARCHAR(1000),
            author VARCHAR(200),
            publish_time DATETIME,
            engagement_metrics TEXT,
            keywords TEXT,
            sentiment_score REAL DEFAULT 0.0,
            quality_score REAL DEFAULT 0.0,
            category VARCHAR(100),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.create_table_if_not_exists('collected_contents', collected_contents_sql)
        
        # 内容模板表
        content_templates_sql = """
        CREATE TABLE IF NOT EXISTS content_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(200) NOT NULL,
            description TEXT,
            template_content TEXT NOT NULL,
            variables TEXT,
            category VARCHAR(100),
            is_active BOOLEAN DEFAULT TRUE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.create_table_if_not_exists('content_templates', content_templates_sql)
        
        # 平台账号表
        platform_accounts_sql = """
        CREATE TABLE IF NOT EXISTS platform_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform VARCHAR(50) NOT NULL,
            account_name VARCHAR(200),
            credentials TEXT,
            status VARCHAR(20) DEFAULT 'active',
            last_used DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.create_table_if_not_exists('platform_accounts', platform_accounts_sql)
        
        # 发布任务表
        publish_tasks_sql = """
        CREATE TABLE IF NOT EXISTS publish_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content_id INTEGER NOT NULL,
            platform VARCHAR(50) NOT NULL,
            platform_account_id INTEGER,
            status VARCHAR(20) DEFAULT 'pending',
            scheduled_time DATETIME,
            published_time DATETIME,
            platform_post_id VARCHAR(200),
            platform_post_url VARCHAR(1000),
            error_message TEXT,
            retry_count INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.create_table_if_not_exists('publish_tasks', publish_tasks_sql)
        
        # 内容分析表
        content_analytics_sql = """
        CREATE TABLE IF NOT EXISTS content_analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content_id INTEGER NOT NULL,
            views INTEGER DEFAULT 0,
            likes INTEGER DEFAULT 0,
            shares INTEGER DEFAULT 0,
            comments INTEGER DEFAULT 0,
            engagement_rate REAL DEFAULT 0.0,
            click_through_rate REAL DEFAULT 0.0,
            conversion_rate REAL DEFAULT 0.0,
            analyzed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.create_table_if_not_exists('content_analytics', content_analytics_sql)
        
        # 发布分析表
        publish_analytics_sql = """
        CREATE TABLE IF NOT EXISTS publish_analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            publish_task_id INTEGER NOT NULL,
            platform_views INTEGER DEFAULT 0,
            platform_likes INTEGER DEFAULT 0,
            platform_shares INTEGER DEFAULT 0,
            platform_comments INTEGER DEFAULT 0,
            reach INTEGER DEFAULT 0,
            impressions INTEGER DEFAULT 0,
            engagement_rate REAL DEFAULT 0.0,
            analyzed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.create_table_if_not_exists('publish_analytics', publish_analytics_sql)
    
    def sync_all_tables(self):
        """同步所有表结构"""
        print("🚀 开始同步数据库表结构...")
        
        # 创建缺失的表
        self.create_missing_tables()
        
        # 同步现有表结构
        self.sync_users_table()
        self.sync_user_configs_table()
        self.sync_generated_contents_table()
        
        print("✅ 数据库表结构同步完成")
    
    def show_database_info(self):
        """显示数据库信息"""
        print("\n📊 数据库信息:")
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 获取所有表
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = cursor.fetchall()
            
            print(f"📋 表数量: {len(tables)}")
            
            for table in tables:
                table_name = table[0]
                if table_name != 'sqlite_sequence':
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = cursor.fetchone()[0]
                    print(f"  - {table_name}: {count} 条记录")

def main():
    """主函数"""
    print("=" * 60)
    print("数据库表结构同步工具")
    print("=" * 60)
    
    syncer = DatabaseSchemaSyncer()
    
    try:
        # 同步表结构
        syncer.sync_all_tables()
        
        # 显示数据库信息
        syncer.show_database_info()
        
        print("\n🎉 数据库表结构同步完成！")
        
    except Exception as e:
        print(f"❌ 同步过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()