#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
更新现有采集数据的编码字段
"""

import sys
import os
import sqlite3
import random
import string
from datetime import datetime

# 添加项目根目录到路径
sys.path.append('..')
sys.path.append('../modules')

def generate_unique_code(prefix='DC'):
    """生成唯一编码"""
    # 获取当前日期
    date_str = datetime.now().strftime('%Y%m%d')
    
    # 生成6位随机字符串
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    
    return f"{prefix}{date_str}{random_str}"

def get_db_connection():
    """获取数据库连接"""
    db_path = os.path.join('..', 'data', 'autograph.db')
    if not os.path.exists(db_path):
        # 尝试其他可能的路径
        db_path = os.path.join('data', 'autograph.db')
        if not os.path.exists(db_path):
            db_path = 'autograph.db'
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def update_existing_data():
    """为现有的采集数据生成编码"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 检查表是否存在code列
        cursor.execute("PRAGMA table_info(collected_data)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'code' not in columns:
            print('数据库中没有code列，需要先添加列')
            cursor.execute('ALTER TABLE collected_data ADD COLUMN code TEXT')
            conn.commit()
            print('已添加code列')
        
        # 检查是否有没有code的数据
        cursor.execute('SELECT id FROM collected_data WHERE code IS NULL OR code = ""')
        rows = cursor.fetchall()
        
        print(f'找到 {len(rows)} 条需要更新编码的数据')
        
        # 为每条数据生成编码
        updated_count = 0
        for row in rows:
            data_id = row[0]
            
            # 生成唯一编码，确保不重复
            while True:
                code = generate_unique_code('DC')
                cursor.execute('SELECT COUNT(*) FROM collected_data WHERE code = ?', (code,))
                if cursor.fetchone()[0] == 0:
                    break
            
            cursor.execute('UPDATE collected_data SET code = ? WHERE id = ?', (code, data_id))
            print(f'为数据 ID {data_id} 生成编码: {code}')
            updated_count += 1
        
        conn.commit()
        conn.close()
        print(f'编码更新完成，共更新 {updated_count} 条数据')
        
    except Exception as e:
        print(f'更新编码时出错: {e}')
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == '__main__':
    success = update_existing_data()
    if success:
        print('✅ 编码更新成功')
    else:
        print('❌ 编码更新失败')