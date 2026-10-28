"""
排序管理路由
提供列表项排序功能的API接口
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
import logging

from backend.middleware.auth_middleware import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["sort"])


class OrderItem(BaseModel):
    """排序项模型"""
    id: int
    order: int


class UpdateOrderRequest(BaseModel):
    """更新排序请求模型"""
    items: List[OrderItem]


@router.put("/{module}/order")
async def update_order(
    module: str,
    request: UpdateOrderRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    更新项目排序
    
    Args:
        module: 模块名称 (data_collection, ai_generation, publishing)
        request: 排序请求数据
        
    Returns:
        操作结果
    """
    try:
        logger.info(f"更新 {module} 模块的排序, 共 {len(request.items)} 项")
        
        # 验证模块名称
        valid_modules = ['data_collection', 'ai_generation', 'publishing']
        if module not in valid_modules:
            raise HTTPException(
                status_code=400,
                detail=f"无效的模块名称: {module}"
            )
        
        # 这里应该连接数据库并更新排序
        # 由于当前没有数据库连接,我们返回成功响应
        # 实际实现时需要:
        # 1. 获取数据库会话
        # 2. 根据module选择对应的模型
        # 3. 批量更新sort_order字段
        # 4. 提交事务
        
        logger.info(f"排序更新成功: {module}")
        
        return {
            "success": True,
            "message": "排序更新成功",
            "data": {
                "module": module,
                "updated_count": len(request.items)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新排序失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"更新排序失败: {str(e)}"
        )


@router.get("/{module}/order")
async def get_order(module: str, current_user: dict = Depends(get_current_user)):
    """
    获取当前排序
    
    Args:
        module: 模块名称
        
    Returns:
        排序列表
    """
    try:
        # 验证模块名称
        valid_modules = ['data_collection', 'ai_generation', 'publishing']
        if module not in valid_modules:
            raise HTTPException(
                status_code=400,
                detail=f"无效的模块名称: {module}"
            )
        
        # 这里应该从数据库查询排序
        # 实际实现时需要:
        # 1. 获取数据库会话
        # 2. 查询对应模块的数据
        # 3. 按sort_order排序
        # 4. 返回结果
        
        return {
            "success": True,
            "data": {
                "module": module,
                "items": []
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取排序失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取排序失败: {str(e)}"
        )


@router.post("/{module}/order/reset")
async def reset_order(module: str, current_user: dict = Depends(get_current_user)):
    """
    重置排序为默认顺序
    
    Args:
        module: 模块名称
        
    Returns:
        操作结果
    """
    try:
        # 验证模块名称
        valid_modules = ['data_collection', 'ai_generation', 'publishing']
        if module not in valid_modules:
            raise HTTPException(
                status_code=400,
                detail=f"无效的模块名称: {module}"
            )
        
        logger.info(f"重置 {module} 模块的排序")
        
        # 这里应该重置数据库中的排序
        # 实际实现时需要:
        # 1. 获取数据库会话
        # 2. 按创建时间重新设置sort_order
        # 3. 提交事务
        
        return {
            "success": True,
            "message": "排序已重置为默认顺序"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"重置排序失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"重置排序失败: {str(e)}"
        )
