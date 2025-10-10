#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import psycopg2
import os
from dotenv import load_dotenv

def create_system_tables():
    """创建系统设置相关数据库表"""
    
    # 加载环境变量
    load_dotenv()
    
    # 连接数据库
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        print("数据库连接成功！")
        
        # 读取并执行SQL文件
        with open('create_system_tables.sql', 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # 执行SQL语句
        cur.execute(sql_content)
        conn.commit()
        print("系统设置相关表创建成功！")
        
        # 验证表是否创建成功
        cur.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND table_name IN ('system_settings', 'platform_settings', 'security_settings', 'backup_records', 'database_settings')
        ORDER BY table_name;
        """)
        
        tables = cur.fetchall()
        print("已创建的表:")
        for table in tables:
            print(f"- {table[0]}")
        
        # 检查每个表的记录数
        table_names = ['system_settings', 'platform_settings', 'security_settings', 'backup_records', 'database_settings']
        print("\n表记录统计:")
        for table_name in table_names:
            try:
                cur.execute(f"SELECT COUNT(*) FROM {table_name};")
                count = cur.fetchone()[0]
                print(f"- {table_name}: {count} 条记录")
            except Exception as e:
                print(f"- {table_name}: 表不存在或查询失败")
        
        cur.close()
        conn.close()
        print("\n数据库表创建完成！")
        
    except Exception as e:
        print(f"创建表时发生错误: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()

if __name__ == "__main__":
    create_system_tables()