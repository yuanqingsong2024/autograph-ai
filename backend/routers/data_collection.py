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
from datetime import datetime
import random
import string
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

# 修复导入路径 - 使用绝对导入
from backend.core.database import get_async_db, CollectedData
# 从modules/core导入数据采集模块
sys.path.append(os.path.join(os.path.dirname(__file__), '../../modules'))

from models.schemas import (
    BaseResponse, ErrorResponse, 
    CollectedDataCreate, CollectedDataResponse, CollectedDataList,
    DataCollectionRequest
)
from middleware.auth_middleware import get_current_user

def generate_unique_code(prefix='DC'):
    """生成唯一编码"""
    # 获取当前日期
    date_str = datetime.now().strftime('%Y%m%d')
    
    # 生成6位随机字符串
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    
    return f"{prefix}{date_str}{random_str}"

# 尝试导入数据采集模块
try:
    import sys
    import os
    # 添加modules目录到Python路径
    modules_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../modules'))
    if modules_path not in sys.path:
        sys.path.insert(0, modules_path)
    
    from data_collection.data_collector import DataCollector
    print(f"DataCollector imported successfully from {modules_path}")
except ImportError as e:
    print(f"Failed to import DataCollector: {e}")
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
        # 使用请求中的多个平台
        sources = request.platforms if request.platforms else ['weibo']
        
        results = collector.collect_data(
            sources=sources,
            keywords=request.keywords,
            limit=request.max_count
        )
        
        # 保存采集结果到数据库，添加用户ID和编码
        saved_count = 0
        for result in results:
            # 生成唯一编码
            code = generate_unique_code('DC')
            
            db_item = CollectedData(
                code=code,  # 添加编码
                user_id=current_user["id"],  # 添加用户ID
                title=result.get('title', ''),
                content=result.get('content', ''),
                platform=result.get('platform', ''),
                url=result.get('url', ''),
                engagement=result.get('engagement', 0),
                keywords=','.join(request.keywords) if request.keywords else '',
                status='success'  # 设置采集状态为成功
            )
            db.add(db_item)
            saved_count += 1
        
        await db.commit()
        
        return BaseResponse(
            message=f"数据采集完成，共采集到 {len(results)} 条数据，保存 {saved_count} 条",
            data={
                "collected_count": len(results),
                "saved_count": saved_count,
                "user_id": current_user["id"]
            }
        )
        
    except Exception as e:
        await db.rollback()
        
        # 保存失败状态到数据库
        try:
            code = generate_unique_code('DC')
            db_item = CollectedData(
                code=code,
                user_id=current_user["id"],
                title=f"采集失败 - {', '.join(request.keywords) if request.keywords else '未知'}",
                content=f"采集失败原因: {str(e)}",
                platform=request.platforms[0] if request.platforms else 'unknown',
                url='',
                engagement=0,
                keywords=','.join(request.keywords) if request.keywords else '',
                status='failed'  # 设置采集状态为失败
            )
            db.add(db_item)
            await db.commit()
        except:
            pass  # 如果保存失败记录也失败，则忽略
        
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
        await db.commit()
        await db.refresh(db_data)
        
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
    status: Optional[str] = Query(None, description="状态筛选"),
    keyword: Optional[str] = Query(None, description="关键词筛选"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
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
        
        # 平台筛选 - 支持中英文平台名称映射
        if platform:
            # 创建平台名称映射
            platform_mapping = {
                'weibo': ['weibo', '微博'],
                '微博': ['weibo', '微博'],
                'zhihu': ['zhihu', '知乎'],
                '知乎': ['zhihu', '知乎'],
                'baidu': ['baidu', '百度'],
                '百度': ['baidu', '百度']
            }
            
            # 获取对应的平台名称列表
            platform_names = platform_mapping.get(platform, [platform])
            
            # 构建IN查询
            platform_placeholders = ','.join([f':platform_{i}' for i in range(len(platform_names))])
            query_str += f" AND platform IN ({platform_placeholders})"
            
            # 添加参数
            for i, name in enumerate(platform_names):
                params[f"platform_{i}"] = name
        
        # 状态筛选
        if status:
            query_str += " AND status = :status"
            params["status"] = status
        
        # 关键词筛选
        if keyword:
            query_str += " AND keywords LIKE :keyword"
            params["keyword"] = f"%{keyword}%"
        
        # 日期筛选
        if start_date:
            query_str += " AND created_at >= :start_date"
            # 将ISO字符串转换为datetime对象，并移除时区信息以匹配数据库字段类型
            try:
                dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                # 移除时区信息，转换为naive datetime
                params["start_date"] = dt.replace(tzinfo=None)
            except ValueError:
                # 如果转换失败，尝试其他格式
                dt = datetime.fromisoformat(start_date)
                params["start_date"] = dt.replace(tzinfo=None) if dt.tzinfo else dt
        
        if end_date:
            query_str += " AND created_at <= :end_date"
            # 将ISO字符串转换为datetime对象，并移除时区信息以匹配数据库字段类型
            try:
                dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                # 移除时区信息，转换为naive datetime
                params["end_date"] = dt.replace(tzinfo=None)
            except ValueError:
                # 如果转换失败，尝试其他格式
                dt = datetime.fromisoformat(end_date)
                params["end_date"] = dt.replace(tzinfo=None) if dt.tzinfo else dt
        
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
    status: Optional[str] = Query(None, description="状态筛选"),
    keyword: Optional[str] = Query(None, description="关键词筛选"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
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
        status=status,
        keyword=keyword,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=size,
        data_type=data_type,
        source=source,
        search=search,
        db=db,
        current_user=current_user
    )

# 批量删除接口 - 必须放在参数化路径之前
@router.delete("/batch-delete", response_model=BaseResponse)
async def batch_delete_collected_data_v2(
    request: dict,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """批量删除采集数据（仅允许删除当前用户的数据）"""
    try:
        ids = request.get("ids", [])
        if not ids:
            raise HTTPException(status_code=400, detail="请提供要删除的数据ID列表")
        
        # 验证所有ID都属于当前用户
        query_str = "SELECT id FROM collected_data WHERE id = ANY(:ids) AND user_id = :user_id"
        result = await db.execute(text(query_str), {"ids": ids, "user_id": current_user["id"]})
        valid_ids = [row.id for row in result.fetchall()]
        
        if len(valid_ids) != len(ids):
            raise HTTPException(status_code=403, detail="部分数据不存在或无权删除")
        
        # 执行批量删除
        delete_query = "DELETE FROM collected_data WHERE id = ANY(:ids) AND user_id = :user_id"
        await db.execute(text(delete_query), {"ids": ids, "user_id": current_user["id"]})
        await db.commit()
        
        return BaseResponse(
            message=f"成功删除 {len(ids)} 条数据",
            data={"deleted_count": len(ids)}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"批量删除失败: {str(e)}")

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
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据详情失败: {str(e)}")

@router.delete("/{data_id}", response_model=BaseResponse)
async def delete_collected_data(
    data_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """删除采集数据"""
    try:
        query_str = "SELECT * FROM collected_data WHERE id = :data_id AND user_id = :user_id"
        result = await db.execute(text(query_str), {"data_id": data_id, "user_id": current_user["id"]})
        item = result.fetchone()
        
        if not item:
            raise HTTPException(status_code=404, detail="数据不存在或无权限删除")
        
        delete_query = "DELETE FROM collected_data WHERE id = :data_id AND user_id = :user_id"
        await db.execute(text(delete_query), {"data_id": data_id, "user_id": current_user["id"]})
        await db.commit()
        
        return BaseResponse(message="数据删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"删除数据失败: {str(e)}")

@router.delete("/batch", response_model=BaseResponse)
async def batch_delete_collected_data(
    data_ids: List[int],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """批量删除采集数据"""
    try:
        if not data_ids:
            raise HTTPException(status_code=400, detail="请提供要删除的数据ID列表")
        
        # 检查数据是否存在且属于当前用户
        check_query = "SELECT id FROM collected_data WHERE id IN ({}) AND user_id = :user_id".format(
            ','.join([':id_{}'.format(i) for i in range(len(data_ids))])
        )
        params = {f'id_{i}': data_id for i, data_id in enumerate(data_ids)}
        params['user_id'] = current_user["id"]
        
        result = await db.execute(text(check_query), params)
        existing_ids = [row[0] for row in result.fetchall()]
        
        if not existing_ids:
            raise HTTPException(status_code=404, detail="没有找到可删除的数据")
        
        # 执行批量删除
        delete_query = "DELETE FROM collected_data WHERE id IN ({}) AND user_id = :user_id".format(
            ','.join([':del_id_{}'.format(i) for i in range(len(existing_ids))])
        )
        delete_params = {f'del_id_{i}': data_id for i, data_id in enumerate(existing_ids)}
        delete_params['user_id'] = current_user["id"]
        
        await db.execute(text(delete_query), delete_params)
        await db.commit()
        
        return BaseResponse(
            message=f"成功删除 {len(existing_ids)} 条数据",
            data={
                "deleted_count": len(existing_ids),
                "deleted_ids": existing_ids,
                "requested_count": len(data_ids)
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"批量删除数据失败: {str(e)}")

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
        
        await db.commit()
        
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