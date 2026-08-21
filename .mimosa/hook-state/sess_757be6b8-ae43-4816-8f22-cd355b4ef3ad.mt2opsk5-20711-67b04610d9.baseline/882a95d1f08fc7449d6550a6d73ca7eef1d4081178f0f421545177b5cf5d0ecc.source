#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据采集API配置表迁移脚本
创建时间: 2024-12-15
"""

import sqlite3
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


def run_migration_sqlite(db_path: str = "./database/autograph_ai.db"):
    """
    运行SQLite迁移
    
    Args:
        db_path: 数据库文件路径
    """
    print(f"开始迁移SQLite数据库: {db_path}")
    
    # 读取SQL文件
    sql_file = project_root / "database" / "migrations" / "007_data_collection_api_configs.sql"
    
    if not sql_file.exists():
        print(f"错误: SQL文件不存在: {sql_file}")
        return False
    
    with open(sql_file, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # 执行SQL语句
        cursor.executescript(sql_content)
        conn.commit()
        print("✓ 数据采集API配置表创建成功")
        
        # 验证表是否创建成功
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='data_collection_api_configs'
        """)
        
        if cursor.fetchone():
            print("✓ 表验证成功")
            
            # 显示表结构
            cursor.execute("PRAGMA table_info(data_collection_api_configs)")
            columns = cursor.fetchall()
            print("\n表结构:")
            for col in columns:
                print(f"  - {col[1]} ({col[2]})")
            
            return True
        else:
            print("✗ 表验证失败")
            return False
            
    except Exception as e:
        print(f"✗ 迁移失败: {str(e)}")
        conn.rollback()
        return False
    finally:
        conn.close()


def run_migration_postgresql():
    """
    运行PostgreSQL迁移
    """
    try:
        import psycopg2
        from dotenv import load_dotenv
        
        # 加载环境变量
        load_dotenv()
        
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            print("错误: 未找到DATABASE_URL环境变量")
            return False
        
        print(f"开始迁移PostgreSQL数据库")
        
        # 读取SQL文件
        sql_file = project_root / "database" / "migrations" / "007_data_collection_api_configs_postgresql.sql"
        
        if not sql_file.exists():
            print(f"错误: SQL文件不存在: {sql_file}")
            return False
        
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # 连接数据库
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        try:
            # 执行SQL语句
            cursor.execute(sql_content)
            conn.commit()
            print("✓ 数据采集API配置表创建成功")
            
            # 验证表是否创建成功
            cursor.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' AND table_name = 'data_collection_api_configs'
            """)
            
            if cursor.fetchone():
                print("✓ 表验证成功")
                
                # 显示表结构
                cursor.execute("""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_name = 'data_collection_api_configs'
                    ORDER BY ordinal_position
                """)
                columns = cursor.fetchall()
                print("\n表结构:")
                for col in columns:
                    print(f"  - {col[0]} ({col[1]})")
                
                return True
            else:
                print("✗ 表验证失败")
                return False
                
        except Exception as e:
            print(f"✗ 迁移失败: {str(e)}")
            conn.rollback()
            return False
        finally:
            cursor.close()
            conn.close()
            
    except ImportError:
        print("警告: psycopg2未安装，跳过PostgreSQL迁移")
        return False
    except Exception as e:
        print(f"✗ PostgreSQL迁移失败: {str(e)}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("数据采集API配置表迁移")
    print("=" * 60)
    print()
    
    # 检查数据库类型
    from dotenv import load_dotenv
    load_dotenv()
    
    database_type = os.getenv('DATABASE_TYPE', 'sqlite').lower()
    
    if database_type == 'sqlite':
        # SQLite迁移
        db_path = os.getenv('SQLITE_DATABASE_PATH', './database/autograph_ai.db')
        success = run_migration_sqlite(db_path)
    elif database_type == 'postgresql':
        # PostgreSQL迁移
        success = run_migration_postgresql()
    else:
        print(f"错误: 不支持的数据库类型: {database_type}")
        success = False
    
    print()
    if success:
        print("=" * 60)
        print("迁移完成！")
        print("=" * 60)
    else:
        print("=" * 60)
        print("迁移失败！")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
