#!/usr/bin/env python3
"""
更新现有数据采集记录的编码字段
为所有缺少code字段的记录生成唯一编码
"""

import random
import string
from datetime import datetime
from sqlalchemy import text
from core.database import get_db

def generate_unique_code(length=8):
    """生成唯一编码"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))
    return f"DC{timestamp}{random_part}"

def update_existing_records():
    """为现有记录更新编码字段"""
    db = None
    try:
        # 获取数据库连接
        from core.database import SessionLocal
        db = SessionLocal()
        
        # 查询所有缺少code字段或code为空的记录
        query = text("""
            SELECT id FROM collected_data 
            WHERE code IS NULL OR code = ''
        """)
        
        result = db.execute(query)
        records = result.fetchall()
        
        print(f"找到 {len(records)} 条需要更新的记录")
        
        # 为每条记录生成唯一编码
        updated_count = 0
        for record in records:
            record_id = record[0]
            
            # 生成唯一编码，确保不重复
            while True:
                new_code = generate_unique_code()
                
                # 检查编码是否已存在
                check_query = text("SELECT COUNT(*) FROM collected_data WHERE code = :code")
                existing = db.execute(check_query, {"code": new_code}).scalar()
                
                if existing == 0:
                    break
            
            # 更新记录
            update_query = text("""
                UPDATE collected_data 
                SET code = :code, updated_at = :updated_at
                WHERE id = :id
            """)
            
            db.execute(update_query, {
                "code": new_code,
                "updated_at": datetime.now(),
                "id": record_id
            })
            
            updated_count += 1
            print(f"已更新记录 ID: {record_id}, 编码: {new_code}")
        
        # 提交事务
        db.commit()
        print(f"成功更新了 {updated_count} 条记录")
        
    except Exception as e:
        print(f"更新失败: {str(e)}")
        if db:
            db.rollback()
    finally:
        if db:
            db.close()

if __name__ == "__main__":
    update_existing_records()