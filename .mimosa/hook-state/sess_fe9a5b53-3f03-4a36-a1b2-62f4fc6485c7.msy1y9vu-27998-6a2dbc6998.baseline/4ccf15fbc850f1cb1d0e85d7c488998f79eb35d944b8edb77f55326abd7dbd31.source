"""
热门话题 API 路由

提供热门话题数据的 RESTful API 接口

Requirements: 5.1, 5.2
"""
import asyncio
import logging
from typing import Optional
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Any

try:
    from backend.services.trending_service import get_trending_service, TrendingService
    from backend.services.collectors.rsshub_adapter import RSSHubAdapter
    from backend.services.background_scheduler import get_scheduler
except ImportError:
    from services.trending_service import get_trending_service, TrendingService
    from services.collectors.rsshub_adapter import RSSHubAdapter
    from services.background_scheduler import get_scheduler

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trending", tags=["trending"])


class TrendingTopic(BaseModel):
    """热门话题数据模型"""
    id: str
    title: str
    platform: str
    heatIndex: Optional[int] = None
    trend: Optional[str] = None
    url: str
    rank: int
    description: Optional[str] = None  # 话题详细内容/摘要
    content: Optional[str] = None  # 完整内容（如果有）


class TrendingTopicsData(BaseModel):
    """热门话题响应数据
    
    **Feature: hot-topics-preload-optimization, Property 4: Partial success returns only successful data**
    部分成功时只返回成功数据，不包含 warning/error 字段
    
    **Feature: hot-topics-preload-optimization, Property 5: All-fail returns error**
    全部失败时返回错误响应
    """
    topics: List[TrendingTopic]
    lastUpdated: str
    source: str


class TrendingTopicsResponse(BaseModel):
    """热门话题 API 响应"""
    status: str
    data: TrendingTopicsData
    message: Optional[str] = None


class SupportedPlatformsResponse(BaseModel):
    """支持的平台列表响应"""
    status: str
    data: List[str]


class SchedulerStatusData(BaseModel):
    """调度器状态数据"""
    is_running: bool
    last_refresh_time: Optional[str] = None
    next_refresh_time: Optional[str] = None
    last_refresh_duration: Optional[float] = None
    last_refresh_success_count: int = 0
    last_refresh_total_count: int = 0
    last_error: Optional[str] = None


class CacheStatusData(BaseModel):
    """缓存状态数据"""
    exists: bool
    is_valid: bool
    ttl_remaining: float = 0
    topic_count: int = 0
    last_updated: Optional[str] = None


class RSSHubHealthData(BaseModel):
    """RSSHub 健康状态数据"""
    is_initialized: bool
    base_url: Optional[str] = None


class ServiceStatusData(BaseModel):
    """服务状态数据
    
    **Feature: hot-topics-preload-optimization, Property 7: Status API returns required fields**
    状态 API 必须返回 last_refresh_time 和 next_refresh_time 字段
    """
    scheduler: SchedulerStatusData
    cache: CacheStatusData
    rsshub: RSSHubHealthData


class ServiceStatusResponse(BaseModel):
    """服务状态 API 响应"""
    status: str
    data: ServiceStatusData


# 全局 RSSHub 适配器实例
_rsshub_adapter: Optional[RSSHubAdapter] = None


async def get_rsshub_adapter() -> RSSHubAdapter:
    """获取或创建 RSSHub 适配器"""
    global _rsshub_adapter
    if _rsshub_adapter is None:
        _rsshub_adapter = RSSHubAdapter()
        await _rsshub_adapter.__aenter__()
    return _rsshub_adapter


@router.get("/topics", response_model=TrendingTopicsResponse)
async def get_trending_topics(
    platform: Optional[str] = Query(
        None,
        description="平台名称，如 weibo, zhihu, baidu 等，不指定则获取所有平台"
    ),
    limit: int = Query(
        20,
        ge=1,
        le=100,
        description="返回数量，默认 20，最大 100"
    ),
    forceRefresh: bool = Query(
        False,
        description="是否强制刷新缓存"
    )
):
    """
    获取热门话题
    
    从 RSSHub 获取各平台的热门话题数据，支持：
    - 按平台过滤
    - 数量限制
    - 强制刷新缓存
    
    **Feature: hot-topics-preload-optimization, Property 4: Partial success returns only successful data**
    部分成功时只返回成功数据，不包含 warning/error 字段
    
    **Feature: hot-topics-preload-optimization, Property 5: All-fail returns error**
    全部失败时返回错误响应
    
    Returns:
        热门话题列表和元数据
    """
    try:
        # 获取服务实例
        service = get_trending_service()
        
        # 确保 RSSHub 适配器已初始化
        if service.rsshub is None:
            adapter = await get_rsshub_adapter()
            service.set_rsshub_adapter(adapter)
        
        # 验证平台参数
        if platform and platform not in service.get_supported_platforms():
            raise HTTPException(
                status_code=400,
                detail={
                    'error': f'不支持的平台: {platform}',
                    'supported_platforms': service.get_supported_platforms()
                }
            )
        
        # 获取热门话题
        result = await service.get_trending_topics(
            platform=platform,
            limit=limit,
            force_refresh=forceRefresh
        )
        
        # 检查是否全部失败（有 error 字段且无话题）
        if result.get('error') and not result['topics']:
            raise HTTPException(
                status_code=503,
                detail={
                    'error': result['error'],
                    'source': result.get('source', 'none')
                }
            )
        
        # 构建响应 - 部分成功时只返回成功数据，不包含 warning/error
        response_data = TrendingTopicsData(
            topics=[TrendingTopic(**t) for t in result['topics']],
            lastUpdated=result['lastUpdated'],
            source=result['source']
        )
        
        return TrendingTopicsResponse(
            status='success',
            data=response_data,
            message=None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取热门话题失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取热门话题失败: {str(e)}"
        )


@router.get("/platforms", response_model=SupportedPlatformsResponse)
async def get_supported_platforms():
    """
    获取支持的平台列表
    
    Returns:
        支持的平台名称列表
    """
    service = get_trending_service()
    return SupportedPlatformsResponse(
        status='success',
        data=service.get_supported_platforms()
    )


@router.get("/status", response_model=ServiceStatusResponse)
async def get_service_status():
    """
    获取服务状态
    
    返回调度器状态、缓存状态和 RSSHub 健康状态。
    
    **Feature: hot-topics-preload-optimization, Property 7: Status API returns required fields**
    状态 API 必须返回 last_refresh_time 和 next_refresh_time 字段
    
    Returns:
        服务状态信息，包含：
        - scheduler: 调度器状态（上次刷新时间、下次刷新时间等）
        - cache: 缓存状态
        - rsshub: RSSHub 健康状态
    """
    try:
        service = get_trending_service()
        scheduler = get_scheduler()
        
        # 获取调度器状态
        if scheduler:
            scheduler_status = scheduler.get_status()
        else:
            scheduler_status = {
                'is_running': False,
                'last_refresh_time': None,
                'next_refresh_time': None,
                'last_refresh_duration': None,
                'last_refresh_success_count': 0,
                'last_refresh_total_count': 0,
                'last_error': None
            }
        
        # 获取缓存状态
        cache_key = service._get_cache_key(None)  # 获取 "all" 平台的缓存状态
        cache_info = service.get_cache_info(cache_key)
        
        # 获取 RSSHub 健康状态
        rsshub_health = {
            'is_initialized': service.rsshub is not None,
            'base_url': getattr(service.rsshub, 'base_url', None) if service.rsshub else None
        }
        
        return ServiceStatusResponse(
            status='success',
            data=ServiceStatusData(
                scheduler=SchedulerStatusData(**scheduler_status),
                cache=CacheStatusData(**cache_info),
                rsshub=RSSHubHealthData(**rsshub_health)
            )
        )
        
    except Exception as e:
        logger.error(f"获取服务状态失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取服务状态失败: {str(e)}"
        )


@router.post("/refresh")
async def refresh_trending_topics(
    platform: Optional[str] = Query(None, description="指定平台，不指定则刷新所有")
):
    """
    强制刷新热门话题缓存（非阻塞）
    
    立即返回，后台执行刷新任务。
    
    **Feature: hot-topics-preload-optimization, Property 8: Manual refresh is non-blocking**
    手动刷新 API 调用应该立即返回，不等待刷新完成
    
    Args:
        platform: 指定平台
        
    Returns:
        刷新触发确认
    """
    try:
        service = get_trending_service()
        scheduler = get_scheduler()
        
        # 确保 RSSHub 适配器已初始化
        if service.rsshub is None:
            adapter = await get_rsshub_adapter()
            service.set_rsshub_adapter(adapter)
        
        # 清除缓存
        service.clear_cache(platform)
        
        # 如果有调度器且正在运行，使用调度器的非阻塞刷新
        if scheduler and scheduler.get_status()['is_running']:
            await scheduler.trigger_refresh()
            return {
                'status': 'success',
                'message': f'已触发 {platform or "所有平台"} 的后台刷新',
                'async': True
            }
        
        # 否则创建后台任务执行刷新（非阻塞）
        async def background_refresh():
            try:
                await service.get_trending_topics(
                    platform=platform,
                    force_refresh=True
                )
                logger.info(f"后台刷新完成: {platform or '所有平台'}")
            except Exception as e:
                logger.error(f"后台刷新失败: {str(e)}")
        
        # 创建后台任务，不等待完成
        asyncio.create_task(background_refresh())
        
        return {
            'status': 'success',
            'message': f'已触发 {platform or "所有平台"} 的后台刷新',
            'async': True
        }
        
    except Exception as e:
        logger.error(f"触发刷新失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"触发刷新失败: {str(e)}"
        )
