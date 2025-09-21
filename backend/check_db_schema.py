#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor

load_dotenv()

def check_database_schema():
    # 连接数据库
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    print('=== 检查所有表 ===')
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = cursor.fetchall()
    for table in tables:
        print('表: ' + table["table_name"])

    print('\n=== 检查collected_data表结构 ===')
    cursor.execute("""
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'collected_data'
        ORDER BY ordinal_position;
    """)
    columns = cursor.fetchall()
    if columns:
        for col in columns:
            print('列: ' + col["column_name"] + ' | 类型: ' + col["data_type"] + ' | 可空: ' + col["is_nullable"] + ' | 默认值: ' + str(col["column_default"]))
    else:
        print('collected_data表不存在')

    print('\n=== 检查users表结构 ===')
    cursor.execute("""
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'users'
        ORDER BY ordinal_position;
    """)
    columns = cursor.fetchall()
    if columns:
        for col in columns:
            print('列: ' + col["column_name"] + ' | 类型: ' + col["data_type"] + ' | 可空: ' + col["is_nullable"] + ' | 默认值: ' + str(col["column_default"]))
    else:
        print('users表不存在')

    # 检查collected_data表中的数据
    print('\n=== 检查collected_data表中的数据 ===')
    try:
        cursor.execute("SELECT COUNT(*) as count FROM collected_data;")
        count = cursor.fetchone()
        print('collected_data表中共有 ' + str(count["count"]) + ' 条记录')
        
        if count["count"] > 0:
            cursor.execute("SELECT * FROM collected_data LIMIT 3;")
            samples = cursor.fetchall()
            print('前3条记录:')
            for i, sample in enumerate(samples, 1):
                print('记录' + str(i) + ': ' + str(dict(sample)))
    except Exception as e:
        print('查询collected_data表数据时出错: ' + str(e))

    cursor.close()
    conn.close()

if __name__ == "__main__":
    check_database_schema()