#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据采集API路由

提供数据采集相关的API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from core.database import get_db, CollectedData
from models.schemas import (
    BaseResponse, ErrorResponse, 
    CollectedDataCreate, CollectedDataResponse, CollectedDataList,
    DataCollectionRequest
)
from routers.auth import get_current_user_from_token

# 导入原有的数据采集模块
try:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../modules'))
    from data_collection.data_collector import DataCollector
except ImportError:
    DataCollector = None

router = APIRouter()

@router.get("/health", response_model=BaseResponse)
async def health_check():
    """健康检查"""
    return BaseResponse(message="数据采集服务正常")

@router.post("/collect", response_model=BaseResponse)
async def collect_data(
    request: DataCollectionRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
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
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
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
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    platform: Optional[str] = Query(None, description="平台筛选"),
    keyword: Optional[str] = Query(None, description="关键词筛选"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取采集数据列表（仅返回当前用户的数据）"""
    try:
        # 构建查询，添加用户ID过滤
        query = db.query(CollectedData).filter(CollectedData.user_id == current_user["id"])
        
        # 添加筛选条件
        if platform:
            query = query.filter(CollectedData.platform == platform)
        if keyword:
            query = query.filter(CollectedData.keywords.contains(keyword))
        
        # 计算总数
        total = query.count()
        
        # 分页查询
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()
        
        return CollectedDataList(
            items=[CollectedDataResponse.from_orm(item) for item in items],
            total=total,
            page=page,
            page_size=page_size
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")

@router.get("/data/{data_id}", response_model=CollectedDataResponse)
async def get_collected_data_by_id(
    data_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取指定采集数据（仅允许访问当前用户的数据）"""
    try:
        data = db.query(CollectedData).filter(
            CollectedData.id == data_id,
            CollectedData.user_id == current_user["id"]  # 添加用户ID过滤
        ).first()
        
        if not data:
            raise HTTPException(status_code=404, detail="数据不存在或无权访问")
        
        return CollectedDataResponse.from_orm(data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")

@router.delete("/data/{data_id}", response_model=BaseResponse)
async def delete_collected_data(
    data_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """删除采集数据（仅允许删除当前用户的数据）"""
    try:
        data = db.query(CollectedData).filter(
            CollectedData.id == data_id,
            CollectedData.user_id == current_user["id"]  # 添加用户ID过滤
        ).first()
        
        if not data:
            raise HTTPException(status_code=404, detail="数据不存在或无权访问")
        
        db.delete(data)
        db.commit()
        
        return BaseResponse(message="数据删除成功")
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")
        
        # 根据平台执行采集
        collected_items = []
        
        if request.platform == "weibo":
            items = collector.collect_weibo_trending(
                keywords=request.keywords,
                max_items=request.max_count
            )
        elif request.platform == "zhihu":
            items = collector.collect_zhihu_trending(
                keywords=request.keywords,
                max_items=request.max_count
            )
        elif request.platform == "baidu":
            items = collector.collect_baidu_trending(
                keywords=request.keywords,
                max_items=request.max_count
            )
        elif request.platform == "toutiao":
            items = collector.collect_toutiao_trending(
                keywords=request.keywords,
                max_items=request.max_count
            )
        elif request.platform == "all":
            # 批量采集所有平台
            items = collector.batch_collect(
                platforms=["weibo", "zhihu", "baidu", "toutiao"],
                keywords=request.keywords,
                max_items_per_platform=request.max_count // 4
            )
        else:
            raise HTTPException(status_code=400, detail=f"不支持的平台: {request.platform}")
        
        # 保存到数据库
        saved_count = 0
        for item in items:
            try:
                db_item = CollectedData(
                    title=item.get('title', ''),
                    content=item.get('content', ''),
                    platform=item.get('platform', request.platform),
                    url=item.get('url', ''),
                    engagement=item.get('engagement', 0),
                    keywords=','.join(request.keywords)
                )
                db.add(db_item)
                saved_count += 1
            except Exception as e:
                print(f"保存数据项失败: {e}")
                continue
        
        db.commit()
        
        return BaseResponse(
            message=f"成功采集并保存 {saved_count} 条数据",
            data={
                "collected_count": len(items),
                "saved_count": saved_count,
                "platform": request.platform,
                "keywords": request.keywords
            }
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"数据采集失败: {str(e)}")

@router.get("/list", response_model=CollectedDataList)
async def get_collected_data(
    platform: Optional[str] = Query(None, description="平台筛选"),
    keyword: Optional[str] = Query(None, description="关键词筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取采集数据列表（仅返回当前用户的数据）"""
    try:
        # 添加用户ID过滤
        query = db.query(CollectedData).filter(CollectedData.user_id == current_user["id"])
        
        # 平台筛选
        if platform:
            query = query.filter(CollectedData.platform == platform)
        
        # 关键词筛选
        if keyword:
            query = query.filter(CollectedData.keywords.contains(keyword))
        
        # 总数统计
        total = query.count()
        
        # 分页查询
        offset = (page - 1) * page_size
        items = query.order_by(CollectedData.created_at.desc()).offset(offset).limit(page_size).all()
        
        return CollectedDataList(
            items=[CollectedDataResponse.from_orm(item) for item in items],
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")

@router.get("/{data_id}", response_model=CollectedDataResponse)
async def get_collected_data_detail(
    data_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取采集数据详情（仅允许访问当前用户的数据）"""
    try:
        item = db.query(CollectedData).filter(
            CollectedData.id == data_id,
            CollectedData.user_id == current_user["id"]  # 添加用户ID过滤
        ).first()
        
        if not item:
            raise HTTPException(status_code=404, detail="数据不存在或无权访问")
        
        return CollectedDataResponse.from_orm(item)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据详情失败: {str(e)}")

@router.delete("/{data_id}", response_model=BaseResponse)
async def delete_collected_data(
    data_id: int,
    db: Session = Depends(get_db)
):
    """删除采集数据"""
    try:
        item = db.query(CollectedData).filter(CollectedData.id == data_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="数据不存在")
        
        db.delete(item)
        db.commit()
        
        return BaseResponse(message="数据删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除数据失败: {str(e)}")

@router.post("/custom-url", response_model=BaseResponse)
async def collect_from_custom_url(
    url: str,
    keywords: Optional[List[str]] = None,
    db: Session = Depends(get_db)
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