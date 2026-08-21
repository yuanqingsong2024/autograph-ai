#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PostgreSQL到SQLite数据迁移脚本

将PostgreSQL数据库中的所有数据迁移到SQLite数据库
"""

import os
import sys
import json
import sqlite3
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from dotenv import load_dotenv
load_dotenv()

# PostgreSQL连接
try:
    import asyncpg
    ASYNCPG_AVAILABLE = True
except ImportError:
    ASYNCPG_AVAILABLE = False
    print("⚠️ asyncpg未安装，将跳过PostgreSQL数据迁移")

# SQLite数据库路径
SQLITE_DB_PATH = project_root / "database" / "autograph_ai.db"

class DatabaseMigrator:
    """数据库迁移器"""
    
    def __init__(self):
        self.pg_url = os.getenv('DATABASE_URL', 'postgresql://postgres:enNf57zrsrik@101.43.140.188:5432/autograph')
        self.sqlite_path = str(SQLITE_DB_PATH)
        
        # 确保SQLite数据库目录存在
        os.makedirs(os.path.dirname(self.sqlite_path), exist_ok=True)
        
        # 表映射配置
        self.table_mappings = {
            'users': {
                'columns': ['id', 'username', 'email', 'password_hash', 'full_name', 'avatar_url', 
                          'is_active', 'is_admin', 'github_id', 'google_id', 'created_at', 'updated_at', 'last_login'],
                'primary_key': 'id'
            },
            'user_configs': {
                'columns': ['id', 'user_id', 'config_key', 'config_value', 'description', 'category', 'created_at', 'updated_at'],
                'primary_key': 'id'
            },
            'collected_contents': {
                'columns': ['id', 'title', 'content', 'source_platform', 'source_url', 'author', 
                          'publish_time', 'engagement_metrics', 'keywords', 'sentiment_score', 
                          'quality_score', 'created_at'],
                'primary_key': 'id'
            },
            'generated_contents': {
                'columns': ['id', 'title', 'content', 'content_type', 'source_data_ids', 
                          'generation_params', 'ai_model', 'word_count', 'status', 'tags',
                          'quality_score', 'seo_score', 'created_at', 'updated_at'],
                'primary_key': 'id'
            },
            'publish_tasks': {
                'columns': ['id', 'content_id', 'platform', 'platform_account_id', 'status',
                          'scheduled_time', 'published_time', 'platform_post_id', 'platform_post_url',
                          'error_message', 'retry_count', 'created_at'],
                'primary_key': 'id'
            },
            'platform_accounts': {
                'columns': ['id', 'platform', 'account_name', 'credentials', 'status', 'last_used', 'created_at'],
                'primary_key': 'id'
            },
            'content_templates': {
                'columns': ['id', 'name', 'description', 'template_content', 'variables', 
                          'category', 'is_active', 'created_at', 'updated_at'],
                'primary_key': 'id'
            },
            'content_analytics': {
                'columns': ['id', 'content_id', 'views', 'likes', 'shares', 'comments', 
                          'engagement_rate', 'click_through_rate', 'conversion_rate', 
                          'analyzed_at', 'created_at'],
                'primary_key': 'id'
            },
            'publish_analytics': {
                'columns': ['id', 'publish_task_id', 'platform_views', 'platform_likes', 
                          'platform_shares', 'platform_comments', 'reach', 'impressions', 
                          'engagement_rate', 'analyzed_at', 'created_at'],
                'primary_key': 'id'
            }
        }
    
    async def connect_postgresql(self):
        """连接PostgreSQL数据库"""
        if not ASYNCPG_AVAILABLE:
            return None
        
        try:
            conn = await asyncpg.connect(self.pg_url)
            print("✅ PostgreSQL连接成功")
            return conn
        except Exception as e:
            print(f"❌ PostgreSQL连接失败: {e}")
            return None
    
    def connect_sqlite(self):
        """连接SQLite数据库"""
        try:
            conn = sqlite3.connect(self.sqlite_path)
            conn.row_factory = sqlite3.Row
            print("✅ SQLite连接成功")
            return conn
        except Exception as e:
            print(f"❌ SQLite连接失败: {e}")
            return None
    
    def create_sqlite_tables(self):
        """创建SQLite表结构"""
        print("📋 创建SQLite表结构...")
        
        # 读取SQLite建表脚本
        schema_file = project_root / "database" / "migrations" / "001_initial_schema.sql"
        
        if not schema_file.exists():
            print(f"❌ 找不到SQLite建表脚本: {schema_file}")
            return False
        
        try:
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            with self.connect_sqlite() as conn:
                cursor = conn.cursor()
                
                # 分割并执行SQL语句
                statements = schema_sql.split(';')
                for statement in statements:
                    statement = statement.strip()
                    if statement and not statement.startswith('--'):
                        cursor.execute(statement)
                
                conn.commit()
                print("✅ SQLite表结构创建成功")
                return True
                
        except Exception as e:
            print(f"❌ 创建SQLite表结构失败: {e}")
            return False
    
    async def get_postgresql_tables(self, pg_conn):
        """获取PostgreSQL中的所有表"""
        try:
            query = """
                SELECT tablename 
                FROM pg_tables 
                WHERE schemaname = 'public'
                ORDER BY tablename
            """
            
            rows = await pg_conn.fetch(query)
            tables = [row['tablename'] for row in rows]
            print(f"📊 PostgreSQL中找到 {len(tables)} 个表: {', '.join(tables)}")
            return tables
            
        except Exception as e:
            print(f"❌ 获取PostgreSQL表列表失败: {e}")
            return []
    
    async def migrate_table_data(self, pg_conn, table_name: str):
        """迁移单个表的数据"""
        print(f"🔄 迁移表: {table_name}")
        
        try:
            # 获取PostgreSQL表数据
            pg_query = f"SELECT * FROM {table_name} ORDER BY id"
            pg_rows = await pg_conn.fetch(pg_query)
            
            if not pg_rows:
                print(f"  ℹ️ 表 {table_name} 无数据")
                return True
            
            print(f"  📊 找到 {len(pg_rows)} 条记录")
            
            # 获取表结构信息
            table_info = self.table_mappings.get(table_name)
            if not table_info:
                print(f"  ⚠️ 未配置表 {table_name} 的映射信息，跳过")
                return True
            
            # 准备SQLite插入语句
            columns = table_info['columns']
            placeholders = ', '.join(['?' for _ in columns])
            insert_query = f"INSERT OR REPLACE INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"
            
            # 连接SQLite并插入数据
            with self.connect_sqlite() as sqlite_conn:
                cursor = sqlite_conn.cursor()
                
                migrated_count = 0
                for row in pg_rows:
                    try:
                        # 准备数据
                        values = []
                        for col in columns:
                            value = row.get(col)
                            
                            # 处理特殊数据类型
                            if value is not None:
                                if isinstance(value, dict) or isinstance(value, list):
                                    value = json.dumps(value, ensure_ascii=False)
                                elif isinstance(value, datetime):
                                    value = value.isoformat()
                            
                            values.append(value)
                        
                        # 插入数据
                        cursor.execute(insert_query, values)
                        migrated_count += 1
                        
                    except Exception as e:
                        print(f"    ❌ 插入记录失败: {e}")
                        continue
                
                sqlite_conn.commit()
                print(f"  ✅ 成功迁移 {migrated_count}/{len(pg_rows)} 条记录")
                
            return True
            
        except Exception as e:
            print(f"  ❌ 迁移表 {table_name} 失败: {e}")
            return False
    
    async def verify_migration(self):
        """验证迁移结果"""
        print("🔍 验证迁移结果...")
        
        # 连接两个数据库
        pg_conn = await self.connect_postgresql()
        if not pg_conn:
            print("❌ 无法连接PostgreSQL，跳过验证")
            return
        
        sqlite_conn = self.connect_sqlite()
        if not sqlite_conn:
            print("❌ 无法连接SQLite，跳过验证")
            return
        
        try:
            verification_results = {}
            
            for table_name in self.table_mappings.keys():
                try:
                    # 获取PostgreSQL记录数
                    pg_count_query = f"SELECT COUNT(*) as count FROM {table_name}"
                    pg_result = await pg_conn.fetchrow(pg_count_query)
                    pg_count = pg_result['count'] if pg_result else 0
                    
                    # 获取SQLite记录数
                    sqlite_cursor = sqlite_conn.cursor()
                    sqlite_cursor.execute(f"SELECT COUNT(*) as count FROM {table_name}")
                    sqlite_result = sqlite_cursor.fetchone()
                    sqlite_count = sqlite_result[0] if sqlite_result else 0
                    
                    verification_results[table_name] = {
                        'postgresql_count': pg_count,
                        'sqlite_count': sqlite_count,
                        'match': pg_count == sqlite_count
                    }
                    
                    status = "✅" if pg_count == sqlite_count else "❌"
                    print(f"  {status} {table_name}: PostgreSQL({pg_count}) -> SQLite({sqlite_count})")
                    
                except Exception as e:
                    print(f"  ❌ 验证表 {table_name} 失败: {e}")
                    verification_results[table_name] = {
                        'postgresql_count': 0,
                        'sqlite_count': 0,
                        'match': False,
                        'error': str(e)
                    }
            
            # 统计结果
            total_tables = len(verification_results)
            matched_tables = sum(1 for result in verification_results.values() if result['match'])
            
            print(f"\n📊 验证结果: {matched_tables}/{total_tables} 个表数据一致")
            
            if matched_tables == total_tables:
                print("🎉 所有表数据迁移成功！")
            else:
                print("⚠️ 部分表数据不一致，请检查迁移日志")
            
        finally:
            await pg_conn.close()
            sqlite_conn.close()
    
    async def run_migration(self):
        """执行完整的数据迁移"""
        print("🚀 开始PostgreSQL到SQLite数据迁移...")
        print(f"📍 PostgreSQL: {self.pg_url}")
        print(f"📁 SQLite: {self.sqlite_path}")
        
        # 1. 创建SQLite表结构
        if not self.create_sqlite_tables():
            print("❌ 创建SQLite表结构失败，迁移终止")
            return False
        
        # 2. 连接PostgreSQL
        pg_conn = await self.connect_postgresql()
        if not pg_conn:
            print("❌ 无法连接PostgreSQL，迁移终止")
            return False
        
        try:
            # 3. 获取PostgreSQL表列表
            tables = await self.get_postgresql_tables(pg_conn)
            
            # 4. 迁移每个表的数据
            success_count = 0
            for table_name in tables:
                if table_name in self.table_mappings:
                    if await self.migrate_table_data(pg_conn, table_name):
                        success_count += 1
                else:
                    print(f"⚠️ 跳过未配置的表: {table_name}")
            
            print(f"\n📊 迁移完成: {success_count}/{len([t for t in tables if t in self.table_mappings])} 个表成功")
            
            # 5. 验证迁移结果
            await self.verify_migration()
            
            return success_count > 0
            
        finally:
            await pg_conn.close()

async def main():
    """主函数"""
    print("=" * 60)
    print("PostgreSQL到SQLite数据迁移工具")
    print("=" * 60)
    
    if not ASYNCPG_AVAILABLE:
        print("❌ 缺少asyncpg依赖，请安装: pip install asyncpg")
        return
    
    migrator = DatabaseMigrator()
    
    try:
        success = await migrator.run_migration()
        
        if success:
            print("\n🎉 数据迁移完成！")
            print("💡 提示: 可以通过设置环境变量 DATABASE_TYPE=sqlite 来使用SQLite数据库")
        else:
            print("\n❌ 数据迁移失败")
            
    except Exception as e:
        print(f"\n💥 迁移过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())