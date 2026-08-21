#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
执行PostgreSQL数据库迁移脚本
"""

import os
import sys
import psycopg2
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def get_postgresql_connection():
    """获取PostgreSQL连接"""
    try:
        # 使用与后端相同的数据库配置
        from database.models.base import load_database_config
        
        database_url = load_database_config()
        print(f"🔗 数据库URL: {database_url.split('@')[-1] if '@' in database_url else database_url}")
        
        if not database_url.startswith('postgresql'):
            print("⚠️ 当前配置不是PostgreSQL，跳过迁移")
            return None
        
        conn = psycopg2.connect(database_url)
        return conn
        
    except Exception as e:
        print(f"❌ PostgreSQL连接失败: {e}")
        return None

def run_migration_script(conn, script_path):
    """执行迁移脚本"""
    try:
        with open(script_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        cursor = conn.cursor()
        
        # 分割SQL语句并执行
        statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
        
        for i, statement in enumerate(statements):
            if statement.startswith('--') or not statement:
                continue
                
            try:
                cursor.execute(statement)
                print(f"✅ 执行语句 {i+1}: {statement[:50]}...")
                
            except psycopg2.Error as e:
                if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                    print(f"⚠️ 已存在，跳过: {statement[:50]}...")
                else:
                    print(f"❌ 执行失败: {statement[:50]}... - {e}")
                    raise
        
        conn.commit()
        cursor.close()
        
        print("🎉 PostgreSQL迁移完成")
        return True
        
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        conn.rollback()
        return False

def verify_migration(conn):
    """验证迁移结果"""
    try:
        cursor = conn.cursor()
        
        # 检查表结构
        cursor.execute("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns 
            WHERE table_name = 'generated_contents' 
            ORDER BY ordinal_position
        """)
        
        columns = cursor.fetchall()
        
        print("\n📋 generated_contents 表结构:")
        for col in columns:
            print(f"  - {col[0]} ({col[1]}) {'NULL' if col[2] == 'YES' else 'NOT NULL'}")
        
        # 检查新字段是否存在
        new_fields = ['char_count', 'sentence_count', 'paragraph_count', 'quality_score', 'quality_details', 'seo_details', 'keywords', 'extracted_keywords']
        existing_fields = [col[0] for col in columns]
        
        print("\n🔍 新字段检查:")
        for field in new_fields:
            if field in existing_fields:
                print(f"  ✅ {field}")
            else:
                print(f"  ❌ {field} - 缺失")
        
        cursor.close()
        return True
        
    except Exception as e:
        print(f"❌ 验证失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 PostgreSQL数据库迁移工具")
    print("=" * 50)
    
    # 获取连接
    conn = get_postgresql_connection()
    if not conn:
        print("❌ 无法连接到PostgreSQL数据库")
        return
    
    try:
        # 执行初始化脚本（如果需要）
        init_script = project_root / 'database' / 'migrations' / '001_initial_schema_postgresql.sql'
        if init_script.exists():
            print("📋 执行初始化脚本...")
            if not run_migration_script(conn, init_script):
                print("❌ 初始化脚本执行失败")
                return
        
        # 执行迁移脚本
        migration_script = project_root / 'database' / 'migrations' / '002_add_content_stats_fields_postgresql.sql'
        if migration_script.exists():
            print("\n🔄 执行迁移脚本...")
            if run_migration_script(conn, migration_script):
                # 验证迁移结果
                verify_migration(conn)
            else:
                print("❌ 迁移脚本执行失败")
        else:
            print("❌ 迁移脚本不存在")
    
    finally:
        conn.close()

if __name__ == "__main__":
    main()