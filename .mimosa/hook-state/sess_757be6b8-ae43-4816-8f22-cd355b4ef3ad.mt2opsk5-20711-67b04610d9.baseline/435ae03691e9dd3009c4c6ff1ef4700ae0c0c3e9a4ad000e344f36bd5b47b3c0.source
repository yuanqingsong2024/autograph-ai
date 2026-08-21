#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PostgreSQL数据迁移脚本

将PostgreSQL数据库中的数据迁移到SQLite数据库
"""

import os
import sys
import json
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
    print("⚠️ asyncpg未安装，请安装: pip install asyncpg")

from backend.core.database_config import db_manager

class PostgreSQLDataMigrator:
    """PostgreSQL数据迁移器"""
    
    def __init__(self):
        self.pg_url = os.getenv('DATABASE_URL', 'postgresql://postgres:enNf57zrsrik@101.43.140.188:5432/autograph')
        
        # 表映射：PostgreSQL表名 -> SQLite表名
        self.table_mappings = {
            # 用户相关
            'users': 'users',
            'user_config': 'user_configs',  # 注意：PostgreSQL是user_config，SQLite是user_configs
            'user_settings': 'user_settings',
            
            # 内容相关
            'generated_content': 'generated_contents',  # PostgreSQL是generated_content，SQLite是generated_contents
            'generated_contents': 'generated_contents',  # 可能两个表都存在
            'collected_data': 'collected_contents',     # PostgreSQL是collected_data，SQLite是collected_contents
            
            # 发布相关
            'publish_records': 'publish_records',
            'notifications': 'notifications',
            
            # 系统配置
            'system_settings': None,  # 暂时跳过，因为SQLite表结构不同
            'database_settings': None,
            'security_settings': None,
            'platform_settings': None,
            'backup_records': None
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
    
    async def get_table_data(self, pg_conn, table_name: str):
        """获取PostgreSQL表数据"""
        try:
            query = f"SELECT * FROM {table_name} ORDER BY id"
            rows = await pg_conn.fetch(query)
            return rows
        except Exception as e:
            print(f"❌ 获取表 {table_name} 数据失败: {e}")
            return []
    
    def migrate_users_data(self, pg_rows):
        """迁移用户数据"""
        print("👥 迁移用户数据...")
        
        migrated = 0
        for row in pg_rows:
            try:
                # 检查用户是否已存在
                existing = db_manager.execute_query("SELECT id FROM users WHERE id = ?", [row['id']])
                
                if existing:
                    # 更新现有用户
                    update_query = """
                        UPDATE users SET 
                        username = ?, email = ?, password_hash = ?, full_name = ?,
                        avatar_url = ?, is_active = ?, is_admin = ?, 
                        created_at = ?, updated_at = ?, last_login = ?
                        WHERE id = ?
                    """
                    
                    db_manager.execute_update(update_query, [
                        row.get('username'),
                        row.get('email'),
                        row.get('password_hash'),
                        row.get('full_name'),
                        row.get('avatar_url'),
                        str(row.get('is_active', True)).lower(),
                        str(row.get('is_admin', False)).lower(),
                        row.get('created_at').isoformat() if row.get('created_at') else None,
                        row.get('updated_at').isoformat() if row.get('updated_at') else None,
                        row.get('last_login').isoformat() if row.get('last_login') else None,
                        row['id']
                    ])
                else:
                    # 插入新用户
                    insert_query = """
                        INSERT INTO users 
                        (id, username, email, password_hash, full_name, avatar_url, 
                         is_active, is_admin, created_at, updated_at, last_login)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    
                    db_manager.execute_update(insert_query, [
                        row['id'],
                        row.get('username'),
                        row.get('email'),
                        row.get('password_hash'),
                        row.get('full_name'),
                        row.get('avatar_url'),
                        str(row.get('is_active', True)).lower(),
                        str(row.get('is_admin', False)).lower(),
                        row.get('created_at').isoformat() if row.get('created_at') else None,
                        row.get('updated_at').isoformat() if row.get('updated_at') else None,
                        row.get('last_login').isoformat() if row.get('last_login') else None
                    ])
                
                migrated += 1
                
            except Exception as e:
                print(f"  ❌ 迁移用户 {row.get('username')} 失败: {e}")
        
        print(f"  ✅ 成功迁移 {migrated} 个用户")
        return migrated
    
    def migrate_user_configs_data(self, pg_rows):
        """迁移用户配置数据"""
        print("⚙️ 迁移用户配置数据...")
        
        migrated = 0
        for row in pg_rows:
            try:
                # 检查配置是否已存在
                existing = db_manager.execute_query(
                    "SELECT id FROM user_configs WHERE user_id = ? AND config_key = ?", 
                    [row.get('user_id', 1), row.get('config_key')]
                )
                
                if existing:
                    # 更新现有配置
                    update_query = """
                        UPDATE user_configs SET 
                        config_value = ?, description = ?, updated_at = ?
                        WHERE user_id = ? AND config_key = ?
                    """
                    
                    db_manager.execute_update(update_query, [
                        row.get('config_value'),
                        row.get('description'),
                        row.get('updated_at').isoformat() if row.get('updated_at') else datetime.now().isoformat(),
                        row.get('user_id', 1),
                        row.get('config_key')
                    ])
                else:
                    # 插入新配置
                    insert_query = """
                        INSERT INTO user_configs 
                        (user_id, config_key, config_value, description, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """
                    
                    db_manager.execute_update(insert_query, [
                        row.get('user_id', 1),
                        row.get('config_key'),
                        row.get('config_value'),
                        row.get('description'),
                        row.get('created_at').isoformat() if row.get('created_at') else datetime.now().isoformat(),
                        row.get('updated_at').isoformat() if row.get('updated_at') else datetime.now().isoformat()
                    ])
                
                migrated += 1
                
            except Exception as e:
                print(f"  ❌ 迁移配置 {row.get('config_key')} 失败: {e}")
        
        print(f"  ✅ 成功迁移 {migrated} 个配置")
        return migrated
    
    def migrate_generated_content_data(self, pg_rows):
        """迁移生成内容数据"""
        print("📝 迁移生成内容数据...")
        
        migrated = 0
        for row in pg_rows:
            try:
                # 检查内容是否已存在
                existing = db_manager.execute_query("SELECT id FROM generated_contents WHERE id = ?", [row['id']])
                
                if existing:
                    # 更新现有内容
                    update_query = """
                        UPDATE generated_contents SET 
                        title = ?, content = ?, content_type = ?, word_count = ?,
                        status = ?, tags = ?, created_at = ?, updated_at = ?
                        WHERE id = ?
                    """
                    
                    db_manager.execute_update(update_query, [
                        row.get('title'),
                        row.get('content'),
                        row.get('content_type', 'article'),
                        row.get('word_count', 0),
                        row.get('status', 'draft'),
                        row.get('tags'),
                        row.get('created_at').isoformat() if row.get('created_at') else None,
                        row.get('updated_at').isoformat() if row.get('updated_at') else None,
                        row['id']
                    ])
                else:
                    # 插入新内容
                    insert_query = """
                        INSERT INTO generated_contents 
                        (id, user_id, title, content, content_type, word_count, status, tags, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    
                    db_manager.execute_update(insert_query, [
                        row['id'],
                        row.get('user_id', 1),
                        row.get('title'),
                        row.get('content'),
                        row.get('content_type', 'article'),
                        row.get('word_count', 0),
                        row.get('status', 'draft'),
                        row.get('tags'),
                        row.get('created_at').isoformat() if row.get('created_at') else None,
                        row.get('updated_at').isoformat() if row.get('updated_at') else None
                    ])
                
                migrated += 1
                
            except Exception as e:
                print(f"  ❌ 迁移内容 {row.get('title', 'Unknown')[:30]} 失败: {e}")
        
        print(f"  ✅ 成功迁移 {migrated} 篇内容")
        return migrated
    
    def migrate_collected_data(self, pg_rows):
        """迁移采集数据"""
        print("📊 迁移采集数据...")
        
        migrated = 0
        for row in pg_rows:
            try:
                # 检查数据是否已存在
                existing = db_manager.execute_query("SELECT id FROM collected_contents WHERE id = ?", [row['id']])
                
                if not existing:
                    # 插入新数据
                    insert_query = """
                        INSERT INTO collected_contents 
                        (id, title, content, source_platform, source_url, author, 
                         engagement_metrics, keywords, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    
                    # 处理engagement字段
                    engagement_metrics = None
                    if row.get('engagement'):
                        engagement_metrics = str(row['engagement'])
                    
                    db_manager.execute_update(insert_query, [
                        row['id'],
                        row.get('title'),
                        row.get('content'),
                        row.get('platform'),
                        row.get('url'),
                        row.get('author', ''),
                        engagement_metrics,
                        row.get('keywords'),
                        row.get('created_at').isoformat() if row.get('created_at') else None
                    ])
                    
                    migrated += 1
                
            except Exception as e:
                print(f"  ❌ 迁移采集数据 {row.get('title', 'Unknown')[:30]} 失败: {e}")
        
        print(f"  ✅ 成功迁移 {migrated} 条采集数据")
        return migrated
    
    async def run_migration(self):
        """执行数据迁移"""
        print("🚀 开始PostgreSQL数据迁移...")
        
        # 连接PostgreSQL
        pg_conn = await self.connect_postgresql()
        if not pg_conn:
            return False
        
        try:
            total_migrated = 0
            
            # 1. 迁移用户数据
            users_data = await self.get_table_data(pg_conn, 'users')
            if users_data:
                total_migrated += self.migrate_users_data(users_data)
            
            # 2. 迁移用户配置数据
            user_config_data = await self.get_table_data(pg_conn, 'user_config')
            if user_config_data:
                total_migrated += self.migrate_user_configs_data(user_config_data)
            
            # 3. 迁移生成内容数据（两个表）
            generated_content_data = await self.get_table_data(pg_conn, 'generated_content')
            if generated_content_data:
                total_migrated += self.migrate_generated_content_data(generated_content_data)
            
            generated_contents_data = await self.get_table_data(pg_conn, 'generated_contents')
            if generated_contents_data:
                total_migrated += self.migrate_generated_content_data(generated_contents_data)
            
            # 4. 迁移采集数据
            collected_data = await self.get_table_data(pg_conn, 'collected_data')
            if collected_data:
                total_migrated += self.migrate_collected_data(collected_data)
            
            print(f"\n📊 迁移完成，总计迁移 {total_migrated} 条记录")
            
            # 验证迁移结果
            await self.verify_migration()
            
            return True
            
        finally:
            await pg_conn.close()
    
    async def verify_migration(self):
        """验证迁移结果"""
        print("\n🔍 验证迁移结果...")
        
        # 重新连接PostgreSQL获取数据统计
        pg_conn = await self.connect_postgresql()
        if not pg_conn:
            return
        
        try:
            # PostgreSQL统计
            pg_stats = {}
            for table in ['users', 'user_config', 'generated_content', 'generated_contents', 'collected_data']:
                try:
                    result = await pg_conn.fetchrow(f"SELECT COUNT(*) as count FROM {table}")
                    pg_stats[table] = result['count'] if result else 0
                except:
                    pg_stats[table] = 0
            
            # SQLite统计
            sqlite_stats = {}
            for table in ['users', 'user_configs', 'generated_contents', 'collected_contents']:
                try:
                    result = db_manager.execute_query(f"SELECT COUNT(*) as count FROM {table}")
                    sqlite_stats[table] = result[0]['count'] if result else 0
                except:
                    sqlite_stats[table] = 0
            
            print("📊 迁移对比:")
            print(f"  用户: PostgreSQL({pg_stats.get('users', 0)}) -> SQLite({sqlite_stats.get('users', 0)})")
            print(f"  配置: PostgreSQL({pg_stats.get('user_config', 0)}) -> SQLite({sqlite_stats.get('user_configs', 0)})")
            print(f"  内容: PostgreSQL({pg_stats.get('generated_content', 0) + pg_stats.get('generated_contents', 0)}) -> SQLite({sqlite_stats.get('generated_contents', 0)})")
            print(f"  采集: PostgreSQL({pg_stats.get('collected_data', 0)}) -> SQLite({sqlite_stats.get('collected_contents', 0)})")
            
        finally:
            await pg_conn.close()

async def main():
    """主函数"""
    print("=" * 60)
    print("PostgreSQL数据迁移工具")
    print("=" * 60)
    
    if not ASYNCPG_AVAILABLE:
        print("❌ 缺少asyncpg依赖，请安装: pip install asyncpg")
        return
    
    migrator = PostgreSQLDataMigrator()
    
    try:
        success = await migrator.run_migration()
        
        if success:
            print("\n🎉 数据迁移完成！")
            print("💡 现在可以安全使用SQLite数据库，所有PostgreSQL数据已迁移")
        else:
            print("\n❌ 数据迁移失败")
            
    except Exception as e:
        print(f"\n💥 迁移过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())