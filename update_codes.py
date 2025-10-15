#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
更新现有采集数据的编码字段
"""

import sys
import os
sys.path.append('.')

from modules.core.database import get_db_connection, generate_unique_code

def update_existing_data():
    """为现有的采集数据生成编码"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 检查是否有没有code的数据
        cursor.execute('SELECT id FROM collected_data WHERE code IS NULL OR code = ""')
        rows = cursor.fetchall()
        
        print(f'找到 {len(rows)} 条需要更新编码的数据')
        
        # 为每条数据生成编码
        updated_count = 0
        for row in rows:
            data_id = row[0]
            code = generate_unique_code('DC')
            cursor.execute('UPDATE collected_data SET code = ? WHERE id = ?', (code, data_id))
            print(f'为数据 ID {data_id} 生成编码: {code}')
            updated_count += 1
        
        conn.commit()
        conn.close()
        print(f'编码更新完成，共更新 {updated_count} 条数据')
        
    except Exception as e:
        print(f'更新编码时出错: {e}')
        return False
    
    return True

if __name__ == '__main__':
    success = update_existing_data()
    if success:
        print('✅ 编码更新成功')
    else:
        print('❌ 编码更新失败')