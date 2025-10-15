#!/usr/bin/env python3
"""
测试Pydantic验证
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.schemas import CollectedDataResponse, CollectedDataList
from datetime import datetime
import json

def test_pydantic_validation():
    """测试Pydantic验证"""
    
    # 测试数据（包含所有必需字段）
    test_data = {
        "id": 64,
        "code": "DC20251013170651ZI6EF4",
        "user_id": 6,
        "title": "AI技术咨询需求激增",
        "content": "今日热点：AI技术咨询需求激增成为网络热议话题。",
        "platform": "微博",
        "url": "https://weibo.com/mock/19",
        "engagement": 73267,
        "keywords": "AI咨询",
        "collected_at": datetime.now(),
        "created_at": datetime.now()
    }
    
    print("测试数据:")
    print(json.dumps(test_data, default=str, ensure_ascii=False, indent=2))
    
    try:
        # 测试单个响应模型
        response_item = CollectedDataResponse(**test_data)
        print("\n✅ CollectedDataResponse 验证成功")
        print(f"验证后的数据: {response_item.model_dump()}")
        
        # 测试列表响应模型
        list_data = {
            "items": [test_data],
            "total": 1,
            "page": 1,
            "page_size": 1
        }
        
        response_list = CollectedDataList(**list_data)
        print("\n✅ CollectedDataList 验证成功")
        print(f"列表数据项数: {len(response_list.items)}")
        
    except Exception as e:
        print(f"\n❌ Pydantic验证失败: {e}")
        import traceback
        traceback.print_exc()
    
    # 测试缺少code字段的情况
    print("\n" + "="*50)
    print("测试缺少code字段的情况:")
    
    test_data_missing_code = test_data.copy()
    del test_data_missing_code["code"]
    
    try:
        response_item = CollectedDataResponse(**test_data_missing_code)
        print("✅ 意外成功（不应该发生）")
    except Exception as e:
        print(f"❌ 预期的验证错误: {e}")

if __name__ == "__main__":
    test_pydantic_validation()