#!/usr/bin/env python3
"""
直接测试API接口
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from core.database import CollectedData, DATABASE_URL
import json

def test_api_data():
    """测试API数据构建"""
    # 创建数据库连接
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # 模拟API查询
        query_str = "SELECT * FROM collected_data WHERE user_id = :user_id ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
        params = {"user_id": 6, "limit": 1, "offset": 0}
        
        result = db.execute(text(query_str), params)
        items = result.fetchall()
        
        print(f"查询到 {len(items)} 条记录")
        
        # 手动构建响应对象（模拟API代码）
        result_items = []
        for item in items:
            item_dict = {
                "id": item.id,
                "code": item.code,  # 添加 code 字段
                "title": item.title,
                "content": item.content,
                "platform": item.platform,
                "url": item.url,
                "engagement": item.engagement,
                "keywords": item.keywords,
                "collected_at": item.collected_at,  # 添加 collected_at 字段
                "created_at": item.created_at,
                "user_id": item.user_id
            }
            result_items.append(item_dict)
            print(f"构建的数据项: {json.dumps(item_dict, default=str, ensure_ascii=False, indent=2)}")
        
        # 构建完整响应
        response_data = {
            "items": result_items,
            "total": len(result_items),
            "page": 1,
            "page_size": 1
        }
        
        print(f"\n完整响应数据:")
        print(json.dumps(response_data, default=str, ensure_ascii=False, indent=2))
        
        return response_data
            
    except Exception as e:
        print(f'测试出错: {e}')
        import traceback
        traceback.print_exc()
        return None
    finally:
        db.close()

if __name__ == "__main__":
    test_api_data()