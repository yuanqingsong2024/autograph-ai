#!/usr/bin/env python3
"""
最终API测试
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.schemas import CollectedDataResponse, CollectedDataList
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from core.database import CollectedData, DATABASE_URL
import json

def test_final_api():
    """最终API测试"""
    # 创建数据库连接
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # 模拟API查询（与实际API完全一致）
        query_str = "SELECT * FROM collected_data WHERE user_id = :user_id ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
        params = {"user_id": 6, "limit": 1, "offset": 0}
        
        result = db.execute(text(query_str), params)
        items = result.fetchall()
        
        print(f"查询到 {len(items)} 条记录")
        
        # 手动构建响应对象（与API完全一致）
        result_items = []
        for item in items:
            result_items.append({
                "id": item.id,
                "code": item.code,  # 添加 code 字段
                "user_id": item.user_id,  # 添加 user_id 字段
                "title": item.title,
                "content": item.content,
                "platform": item.platform,
                "url": item.url,
                "engagement": item.engagement,
                "keywords": item.keywords,
                "collected_at": item.collected_at,  # 添加 collected_at 字段
                "created_at": item.created_at
            })
        
        print(f"构建的数据项: {json.dumps(result_items[0], default=str, ensure_ascii=False, indent=2)}")
        
        # 测试Pydantic验证
        try:
            response_list = CollectedDataList(
                items=result_items,
                total=len(result_items),
                page=1,
                page_size=1
            )
            print("\n✅ Pydantic验证成功！")
            print(f"验证后的数据项数: {len(response_list.items)}")
            print(f"第一项的code字段: {response_list.items[0].code}")
            
        except Exception as e:
            print(f"\n❌ Pydantic验证失败: {e}")
            import traceback
            traceback.print_exc()
            
    except Exception as e:
        print(f'测试出错: {e}')
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_final_api()