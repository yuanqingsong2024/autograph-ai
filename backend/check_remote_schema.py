#!/usr/bin/env python3
"""
检查远程PostgreSQL数据库表结构
"""

import os
import psycopg2
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def check_table_structure():
    """检查数据库表结构"""
    print("🔍 检查远程数据库表结构...")
    
    try:
        # 连接数据库
        conn = psycopg2.connect(
            host=os.getenv('POSTGRES_HOST'),
            port=os.getenv('POSTGRES_PORT'),
            database=os.getenv('POSTGRES_DB'),
            user=os.getenv('POSTGRES_USER'),
            password=os.getenv('POSTGRES_PASSWORD')
        )
        
        cursor = conn.cursor()
        
        # 获取所有表
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        tables = [table[0] for table in cursor.fetchall()]
        print(f"📋 现有表: {tables}")
        
        # 检查每个表的结构
        for table_name in tables:
            print(f"\n📊 表 '{table_name}' 结构:")
            
            cursor.execute("""
                SELECT 
                    column_name,
                    data_type,
                    is_nullable,
                    column_default,
                    character_maximum_length
                FROM information_schema.columns 
                WHERE table_name = %s 
                ORDER BY ordinal_position;
            """, (table_name,))
            
            columns = cursor.fetchall()
            for col in columns:
                col_name, data_type, nullable, default, max_length = col
                length_info = f"({max_length})" if max_length else ""
                null_info = "NULL" if nullable == "YES" else "NOT NULL"
                default_info = f" DEFAULT {default}" if default else ""
                print(f"   {col_name}: {data_type}{length_info} {null_info}{default_info}")
            
            # 检查外键约束
            cursor.execute("""
                SELECT
                    kcu.column_name,
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name
                FROM information_schema.table_constraints AS tc
                JOIN information_schema.key_column_usage AS kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage AS ccu
                    ON ccu.constraint_name = tc.constraint_name
                    AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_name = %s;
            """, (table_name,))
            
            foreign_keys = cursor.fetchall()
            if foreign_keys:
                print("   外键约束:")
                for fk in foreign_keys:
                    print(f"     {fk[0]} -> {fk[1]}.{fk[2]}")
        
        # 检查索引
        print(f"\n🔍 索引信息:")
        cursor.execute("""
            SELECT 
                schemaname,
                tablename,
                indexname,
                indexdef
            FROM pg_indexes 
            WHERE schemaname = 'public'
            ORDER BY tablename, indexname;
        """)
        
        indexes = cursor.fetchall()
        current_table = None
        for idx in indexes:
            schema, table, index_name, index_def = idx
            if table != current_table:
                print(f"\n   表 '{table}':")
                current_table = table
            print(f"     {index_name}: {index_def}")
        
        # 检查数据统计
        print(f"\n📈 数据统计:")
        for table_name in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
            count = cursor.fetchone()[0]
            print(f"   {table_name}: {count} 条记录")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ 检查失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 开始检查远程数据库结构...\n")
    
    success = check_table_structure()
    
    if success:
        print("\n✅ 数据库结构检查完成!")
    else:
        print("\n❌ 数据库结构检查失败!")
    
    return success

if __name__ == "__main__":
    main()