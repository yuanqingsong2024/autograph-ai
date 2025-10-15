#!/usr/bin/env python3
"""
检查数据库中采集数据的content字段内容
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from core.database import CollectedData, DATABASE_URL
import json

def check_content_data():
    """检查采集数据的content字段"""
    # 创建数据库连接
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # 查询最近的几条记录
        query_str = "SELECT id, title, content, platform, LENGTH(content) as content_length FROM collected_data ORDER BY created_at DESC LIMIT 10"
        
        result = db.execute(text(query_str))
        items = result.fetchall()
        
        print(f"查询到 {len(items)} 条记录")
        print("="*80)
        
        for item in items:
            print(f"ID: {item.id}")
            print(f"标题: {item.title}")
            print(f"平台: {item.platform}")
            print(f"内容长度: {item.content_length}")
            
            if item.content:
                # 显示内容的前200个字符
                content_preview = item.content[:200] + "..." if len(item.content) > 200 else item.content
                print(f"内容预览: {content_preview}")
            else:
                print("内容: 无内容或为空")
            
            print("-" * 60)
        
        # 统计有内容和无内容的记录数
        count_query = "SELECT COUNT(*) as total, COUNT(CASE WHEN content IS NOT NULL AND content != '' THEN 1 END) as has_content FROM collected_data"
        result = db.execute(text(count_query))
        stats = result.fetchone()
        
        print(f"\n统计信息:")
        print(f"总记录数: {stats.total}")
        print(f"有内容的记录数: {stats.has_content}")
        print(f"无内容的记录数: {stats.total - stats.has_content}")
            
    except Exception as e:
        print(f'检查出错: {e}')
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    check_content_data()