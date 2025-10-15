#!/usr/bin/env python3
"""
检查数据库中缺失code字段的记录
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.database import CollectedData, DATABASE_URL

def check_missing_codes():
    """检查缺失code字段的记录"""
    # 创建数据库连接
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # 查询ID 46-64的记录
        records = db.query(CollectedData).filter(CollectedData.id.between(46, 64)).all()
        print(f'找到 {len(records)} 条记录 (ID 46-64)')
        
        missing_code_records = []
        for record in records:
            if not record.code:
                missing_code_records.append(record.id)
                print(f'ID {record.id}: code字段为空 - {record.title[:30]}...')
            else:
                print(f'ID {record.id}: code={record.code} - {record.title[:30]}...')
        
        print(f'\n缺少code字段的记录数量: {len(missing_code_records)}')
        if missing_code_records:
            print(f'缺少code字段的ID: {missing_code_records}')
            
        return missing_code_records
            
    except Exception as e:
        print(f'查询出错: {e}')
        return []
    finally:
        db.close()

if __name__ == "__main__":
    missing_ids = check_missing_codes()
    if missing_ids:
        print(f"\n需要为 {len(missing_ids)} 条记录生成code字段")
    else:
        print("\n所有记录都已有code字段")