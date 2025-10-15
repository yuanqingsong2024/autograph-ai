#!/usr/bin/env python3
"""
检查数据库中所有缺失code字段的记录
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, or_
from sqlalchemy.orm import sessionmaker
from core.database import CollectedData, DATABASE_URL

def check_all_missing_codes():
    """检查所有缺失code字段的记录"""
    # 创建数据库连接
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # 查询所有记录的总数
        total_count = db.query(CollectedData).count()
        print(f'数据库中总记录数: {total_count}')
        
        # 查询所有缺失code字段的记录
        missing_code_records = db.query(CollectedData).filter(
            or_(CollectedData.code.is_(None), CollectedData.code == '')
        ).all()
        
        print(f'\n缺少code字段的记录数量: {len(missing_code_records)}')
        
        if missing_code_records:
            print('\n缺少code字段的记录详情:')
            for record in missing_code_records:
                print(f'ID {record.id}: {record.title[:50]}... (创建时间: {record.created_at})')
            
            # 获取这些记录的ID列表
            missing_ids = [record.id for record in missing_code_records]
            print(f'\n缺少code字段的ID列表: {missing_ids}')
            
        return missing_code_records
            
    except Exception as e:
        print(f'查询出错: {e}')
        return []
    finally:
        db.close()

if __name__ == "__main__":
    missing_records = check_all_missing_codes()
    if missing_records:
        print(f"\n需要为 {len(missing_records)} 条记录生成code字段")
    else:
        print("\n所有记录都已有code字段")