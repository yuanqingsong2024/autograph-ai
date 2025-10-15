#!/usr/bin/env python3
"""
数据库迁移脚本：为collected_data表添加code字段
"""

import random
import string
from datetime import datetime
from sqlalchemy import text
from core.database import SessionLocal

def generate_unique_code():
    """生成唯一编码"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"DC{timestamp}{random_suffix}"

def migrate_database():
    """执行数据库迁移"""
    db = None
    try:
        # 获取数据库连接
        db = SessionLocal()
        
        # 检查code字段是否已存在
        check_column_query = text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'collected_data' AND column_name = 'code'
        """)
        
        result = db.execute(check_column_query)
        column_exists = result.fetchone()
        
        if not column_exists:
            print("添加code字段到collected_data表...")
            
            # 添加code字段
            add_column_query = text("""
                ALTER TABLE collected_data 
                ADD COLUMN code VARCHAR(50)
            """)
            db.execute(add_column_query)
            
            # 为现有记录生成唯一编码
            print("为现有记录生成唯一编码...")
            
            # 获取所有现有记录
            get_records_query = text("SELECT id FROM collected_data WHERE code IS NULL")
            records = db.execute(get_records_query).fetchall()
            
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
                    SET code = :code
                    WHERE id = :id
                """)
                
                db.execute(update_query, {
                    "code": new_code,
                    "id": record_id
                })
                
                updated_count += 1
                print(f"已更新记录 ID: {record_id}, 编码: {new_code}")
            
            # 添加唯一约束
            print("添加唯一约束...")
            add_unique_constraint_query = text("""
                ALTER TABLE collected_data 
                ADD CONSTRAINT uk_collected_data_code UNIQUE (code)
            """)
            db.execute(add_unique_constraint_query)
            
            # 设置字段为NOT NULL
            print("设置code字段为NOT NULL...")
            set_not_null_query = text("""
                ALTER TABLE collected_data 
                ALTER COLUMN code SET NOT NULL
            """)
            db.execute(set_not_null_query)
            
            # 提交事务
            db.commit()
            print(f"迁移完成！成功更新了 {updated_count} 条记录")
            
        else:
            print("code字段已存在，检查是否有空值需要更新...")
            
            # 检查是否有空值记录
            check_null_query = text("SELECT COUNT(*) FROM collected_data WHERE code IS NULL OR code = ''")
            null_count = db.execute(check_null_query).scalar()
            
            if null_count > 0:
                print(f"发现 {null_count} 条记录的code字段为空，正在更新...")
                
                # 获取空值记录
                get_null_records_query = text("SELECT id FROM collected_data WHERE code IS NULL OR code = ''")
                records = db.execute(get_null_records_query).fetchall()
                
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
                        SET code = :code
                        WHERE id = :id
                    """)
                    
                    db.execute(update_query, {
                        "code": new_code,
                        "id": record_id
                    })
                    
                    updated_count += 1
                    print(f"已更新记录 ID: {record_id}, 编码: {new_code}")
                
                # 提交事务
                db.commit()
                print(f"更新完成！成功更新了 {updated_count} 条记录")
            else:
                print("所有记录的code字段都已有值，无需更新")
        
    except Exception as e:
        print(f"迁移失败: {str(e)}")
        if db:
            db.rollback()
        raise
    finally:
        if db:
            db.close()

if __name__ == "__main__":
    migrate_database()