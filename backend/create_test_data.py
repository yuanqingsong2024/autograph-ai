#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
import bcrypt

load_dotenv()

def create_test_data():
    # 连接数据库
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    print('=== 创建测试用户 ===')

    # 创建测试用户1
    password_hash1 = bcrypt.hashpw('password123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    cursor.execute('''
        INSERT INTO users (username, email, password_hash, full_name, is_active, is_admin, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (username) DO NOTHING
        RETURNING id;
    ''', ('testuser1', 'testuser1@example.com', password_hash1, 'Test User 1', 'true', 'false', datetime.now()))

    result1 = cursor.fetchone()
    if result1:
        user1_id = result1['id']
        print('创建测试用户1成功，ID: ' + str(user1_id))
    else:
        # 获取已存在用户的ID
        cursor.execute('SELECT id FROM users WHERE username = %s', ('testuser1',))
        user1_id = cursor.fetchone()['id']
        print('测试用户1已存在，ID: ' + str(user1_id))

    # 创建测试用户2
    password_hash2 = bcrypt.hashpw('password456'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    cursor.execute('''
        INSERT INTO users (username, email, password_hash, full_name, is_active, is_admin, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (username) DO NOTHING
        RETURNING id;
    ''', ('testuser2', 'testuser2@example.com', password_hash2, 'Test User 2', 'true', 'false', datetime.now()))

    result2 = cursor.fetchone()
    if result2:
        user2_id = result2['id']
        print('创建测试用户2成功，ID: ' + str(user2_id))
    else:
        # 获取已存在用户的ID
        cursor.execute('SELECT id FROM users WHERE username = %s', ('testuser2',))
        user2_id = cursor.fetchone()['id']
        print('测试用户2已存在，ID: ' + str(user2_id))

    print('\n=== 创建测试数据 ===')

    # 为用户1创建测试数据
    cursor.execute('''
        INSERT INTO collected_data (user_id, title, content, platform, url, engagement, keywords, collected_at, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ''', (user1_id, '用户1的测试数据1', '这是用户1的第一条测试内容', 'weibo', 'http://example.com/1', 100, '测试,用户1', datetime.now(), datetime.now()))

    cursor.execute('''
        INSERT INTO collected_data (user_id, title, content, platform, url, engagement, keywords, collected_at, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ''', (user1_id, '用户1的测试数据2', '这是用户1的第二条测试内容', 'zhihu', 'http://example.com/2', 200, '测试,用户1', datetime.now(), datetime.now()))

    # 为用户2创建测试数据
    cursor.execute('''
        INSERT INTO collected_data (user_id, title, content, platform, url, engagement, keywords, collected_at, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ''', (user2_id, '用户2的测试数据1', '这是用户2的第一条测试内容', 'weibo', 'http://example.com/3', 300, '测试,用户2', datetime.now(), datetime.now()))

    cursor.execute('''
        INSERT INTO collected_data (user_id, title, content, platform, url, engagement, keywords, collected_at, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ''', (user2_id, '用户2的测试数据2', '这是用户2的第二条测试内容', 'baidu', 'http://example.com/4', 400, '测试,用户2', datetime.now(), datetime.now()))

    conn.commit()

    print('测试数据创建完成')
    print('用户1 (ID: ' + str(user1_id) + ') 创建了2条数据')
    print('用户2 (ID: ' + str(user2_id) + ') 创建了2条数据')

    # 验证数据隔离
    print('\n=== 验证数据隔离 ===')
    cursor.execute('SELECT COUNT(*) as count FROM collected_data WHERE user_id = %s', (user1_id,))
    user1_count = cursor.fetchone()['count']
    print('用户1的数据数量: ' + str(user1_count))

    cursor.execute('SELECT COUNT(*) as count FROM collected_data WHERE user_id = %s', (user2_id,))
    user2_count = cursor.fetchone()['count']
    print('用户2的数据数量: ' + str(user2_count))

    cursor.execute('SELECT COUNT(*) as count FROM collected_data')
    total_count = cursor.fetchone()['count']
    print('总数据数量: ' + str(total_count))

    cursor.close()
    conn.close()
    
    return user1_id, user2_id

if __name__ == "__main__":
    create_test_data()