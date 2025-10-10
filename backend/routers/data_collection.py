#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据采集API路由

提供数据采集相关的API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import List, Optional
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from core.database import get_async_db, CollectedData
from models.schemas import (
    BaseResponse, ErrorResponse, 
    CollectedDataCreate, CollectedDataResponse, CollectedDataList,
    DataCollectionRequest
)
from middleware.auth_middleware import get_current_user

# 尝试导入数据采集模块
try:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../modules'))
    from data_collection.data_collector import DataCollector
except ImportError:
    DataCollector = None

router = APIRouter()

@router.get("/health", response_model=BaseResponse)
async def health_check():
    """健康检查"""
    return BaseResponse(message="数据采集服务正常运行")

@router.post("/collect", response_model=BaseResponse)
async def collect_data(
    request: DataCollectionRequest,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """执行数据采集"""
    try:
        if not DataCollector:
            raise HTTPException(status_code=500, detail="数据采集模块未正确加载")
        
        collector = DataCollector()
        
        # 执行数据采集
        results = collector.collect_data(
            sources=request.sources,
            keywords=request.keywords,
            limit=request.limit
        )
        
        # 保存采集结果到数据库，添加用户ID
        saved_count = 0
        for result in results:
            db_item = CollectedData(
                user_id=current_user["id"],  # 添加用户ID
                title=result.get('title', ''),
                content=result.get('content', ''),
                platform=result.get('platform', ''),
                url=result.get('url', ''),
                engagement=result.get('engagement', 0),
                keywords=','.join(request.keywords) if request.keywords else ''
            )
            db.add(db_item)
            saved_count += 1
        
        db.commit()
        
        return BaseResponse(
            message=f"数据采集完成，共采集到 {len(results)} 条数据，保存 {saved_count} 条",
            data={
                "collected_count": len(results),
                "saved_count": saved_count,
                "user_id": current_user["id"]
            }
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"数据采集失败: {str(e)}")

@router.post("/data", response_model=BaseResponse)
async def create_collected_data(
    data: CollectedDataCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """创建采集数据"""
    try:
        db_data = CollectedData(
            user_id=current_user["id"],  # 添加用户ID
            title=data.title,
            content=data.content,
            platform=data.platform,
            url=data.url,
            engagement=data.engagement,
            keywords=data.keywords
        )
        db.add(db_data)
        db.commit()
        db.refresh(db_data)
        
        return BaseResponse(
            message="采集数据创建成功",
            data={"id": db_data.id, "user_id": current_user["id"]}
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")

@router.get("/data", response_model=CollectedDataList)
async def get_collected_data(
    platform: Optional[str] = Query(None, description="平台筛选"),
    keyword: Optional[str] = Query(None, description="关键词筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量", alias="size"),
    data_type: Optional[str] = Query(None, description="数据类型筛选"),
    source: Optional[str] = Query(None, description="数据源筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取采集数据列表（仅返回当前用户的数据）"""
    try:
        # 构建查询条件
        query_str = "SELECT * FROM collected_data WHERE user_id = :user_id"
        params = {"user_id": current_user["id"]}
        
        # 平台筛选
        if platform:
            query_str += " AND platform = :platform"
            params["platform"] = platform
        
        # 关键词筛选
        if keyword:
            query_str += " AND keywords LIKE :keyword"
            params["keyword"] = f"%{keyword}%"
        
        # 总数统计
        count_query = query_str.replace("SELECT *", "SELECT COUNT(*)")
        result = await db.execute(text(count_query), params)
        total = result.scalar()
        
        # 分页查询
        offset = (page - 1) * page_size
        query_str += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
        params["limit"] = page_size
        params["offset"] = offset
        
        result = await db.execute(text(query_str), params)
        items = result.fetchall()
        
        # 手动构建响应对象
        result_items = []
        for item in items:
            result_items.append({
                "id": item.id,
                "title": item.title,
                "content": item.content,
                "platform": item.platform,
                "url": item.url,
                "engagement": item.engagement,
                "keywords": item.keywords,
                "created_at": item.created_at,
                "updated_at": item.updated_at,
                "user_id": item.user_id
            })
        
        return CollectedDataList(
            items=result_items,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")

@router.get("/list", response_model=CollectedDataList)
async def get_collected_data_list(
    platform: Optional[str] = Query(None, description="平台筛选"),
    keyword: Optional[str] = Query(None, description="关键词筛选"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    data_type: Optional[str] = Query(None, description="数据类型筛选"),
    source: Optional[str] = Query(None, description="数据源筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取采集数据列表（兼容 /list 路径与 size 参数）"""
    return await get_collected_data(
        platform=platform,
        keyword=keyword,
        page=page,
        page_size=size,
        data_type=data_type,
        source=source,
        search=search,
        db=db,
        current_user=current_user
    )

@router.get("/{data_id}", response_model=CollectedDataResponse)
async def get_collected_data_detail(
    data_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取采集数据详情（仅允许访问当前用户的数据）"""
    try:
        query_str = "SELECT * FROM collected_data WHERE id = :data_id AND user_id = :user_id"
        result = await db.execute(text(query_str), {"data_id": data_id, "user_id": current_user["id"]})
        item = result.fetchone()
        
        if not item:
            raise HTTPException(status_code=404, detail="数据不存在或无权访问")
        
        return {
            "id": item.id,
            "title": item.title,
            "content": item.content,
            "platform": item.platform,
            "url": item.url,
            "engagement": item.engagement,
            "keywords": item.keywords,
            "created_at": item.created_at,
            "updated_at": item.updated_at,
            "user_id": item.user_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据详情失败: {str(e)}")

@router.delete("/{data_id}", response_model=BaseResponse)
async def delete_collected_data(
    data_id: int,
    db: AsyncSession = Depends(get_async_db)
):
    """删除采集数据"""
    try:
        query_str = "SELECT * FROM collected_data WHERE id = :data_id"
        result = await db.execute(text(query_str), {"data_id": data_id})
        item = result.fetchone()
        
        if not item:
            raise HTTPException(status_code=404, detail="数据不存在")
        
        delete_query = "DELETE FROM collected_data WHERE id = :data_id"
        await db.execute(text(delete_query), {"data_id": data_id})
        await db.commit()
        
        return BaseResponse(message="数据删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"删除数据失败: {str(e)}")

@router.post("/custom-url", response_model=BaseResponse)
async def collect_from_custom_url(
    url: str,
    keywords: Optional[List[str]] = None,
    db: AsyncSession = Depends(get_async_db)
):
    """从自定义URL采集数据"""
    try:
        if not DataCollector:
            raise HTTPException(status_code=500, detail="数据采集模块未正确加载")
        
        collector = DataCollector()
        items = collector.collect_custom_url(url, keywords or [])
        
        # 保存到数据库
        saved_count = 0
        for item in items:
            try:
                db_item = CollectedData(
                    title=item.get('title', ''),
                    content=item.get('content', ''),
                    platform='custom',
                    url=item.get('url', url),
                    engagement=item.get('engagement', 0),
                    keywords=','.join(keywords or [])
                )
                db.add(db_item)
                saved_count += 1
            except Exception as e:
                print(f"保存数据项失败: {e}")
                continue
        
        db.commit()
        
        return BaseResponse(
            message=f"成功从自定义URL采集并保存 {saved_count} 条数据",
            data={
                "collected_count": len(items),
                "saved_count": saved_count,
                "url": url
            }
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"自定义URL采集失败: {str(e)}")

@router.get("/platforms/list", response_model=BaseResponse)
async def get_supported_platforms():
    """获取支持的采集平台列表"""
    platforms = [
        {"key": "weibo", "name": "微博热搜", "description": "采集微博热搜榜数据"},
        {"key": "zhihu", "name": "知乎热榜", "description": "采集知乎热榜数据"},
        {"key": "baidu", "name": "百度热点", "description": "采集百度热点数据"},
        {"key": "toutiao", "name": "今日头条", "description": "采集今日头条热点数据"},
        {"key": "all", "name": "全平台", "description": "采集所有平台数据"}
    ]
    
    return BaseResponse(
        message="获取平台列表成功",
        data=platforms
    )