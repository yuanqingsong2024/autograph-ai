#!/usr/bin/env python3
"""
测试数据详情API接口
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.schemas import CollectedDataResponse
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from core.database import CollectedData, DATABASE_URL
import json

def test_detail_api():
    """测试数据详情API接口"""
    # 创建数据库连接
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # 模拟API查询（获取最新的一条记录）
        query_str = "SELECT * FROM collected_data WHERE user_id = :user_id ORDER BY created_at DESC LIMIT 1"
        params = {"user_id": 6}
        
        result = db.execute(text(query_str), params)
        item = result.fetchone()
        
        if not item:
            print("❌ 没有找到数据记录")
            return
        
        print(f"找到记录 ID: {item.id}")
        print(f"标题: {item.title}")
        print(f"平台: {item.platform}")
        
        # 模拟API返回的数据结构
        api_response = {
            "id": item.id,
            "code": item.code,
            "title": item.title,
            "content": item.content,
            "platform": item.platform,
            "url": item.url,
            "engagement": item.engagement,
            "keywords": item.keywords,
            "collected_at": item.collected_at,
            "created_at": item.created_at,
            "user_id": item.user_id
        }
        
        print(f"\nAPI返回的数据:")
        print(json.dumps(api_response, default=str, ensure_ascii=False, indent=2))
        
        # 检查content字段
        if api_response["content"]:
            print(f"\n✅ content字段有内容，长度: {len(api_response['content'])}")
            print(f"内容预览: {api_response['content'][:100]}...")
        else:
            print(f"\n❌ content字段为空或None")
        
        # 测试Pydantic验证
        try:
            response_obj = CollectedDataResponse(**api_response)
            print(f"\n✅ Pydantic验证成功")
            print(f"验证后的content: {response_obj.content[:100] if response_obj.content else 'None'}...")
        except Exception as e:
            print(f"\n❌ Pydantic验证失败: {e}")
            
    except Exception as e:
        print(f'测试出错: {e}')
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_detail_api()