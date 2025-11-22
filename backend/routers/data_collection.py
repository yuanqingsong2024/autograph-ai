"""
数据采集路由 - 集成真实采集系统
"""
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional
import logging
from datetime import datetime

from backend.services.config_manager import ConfigManager
from backend.services.collector_manager import CollectorManager, CollectorStrategy
from backend.services.data_validator import DataValidator

logger = logging.getLogger(__name__)

router = APIRouter()

# 全局实例（应该在应用启动时初始化）
_config_manager: Optional[ConfigManager] = None
_collector_manager: Optional[CollectorManager] = None
_data_validator: Optional[DataValidator] = None


async def get_collector_manager() -> CollectorManager:
    """获取采集管理器实例"""
    global _collector_manager, _config_manager
    
    if _collector_manager is None:
        if _config_manager is None:
            _config_manager = ConfigManager()
        
        _collector_manager = CollectorManager(_config_manager)
        await _collector_manager.initialize()
    
    return _collector_manager


async def get_data_validator() -> DataValidator:
    """获取数据验证器实例"""
    global _data_validator
    
    if _data_validator is None:
        _data_validator = DataValidator()
    
    return _data_validator


class CollectionRequest(BaseModel):
    """采集请求"""
    platforms: List[str] = Field(..., description="平台列表")
    keywords: Optional[List[str]] = Field(default=[], description="关键词列表")
    max_count: int = Field(default=10, ge=1, le=100, description="每个平台最大采集数量")
    use_ai_optimization: bool = Field(default=False, description="是否使用AI优化")
    strategy: str = Field(default="auto", description="采集策略: auto/api_only/ai_only/hybrid")
    source_type: str = Field(default="auto", description="数据源类型: auto/api/crawler")


class URLCollectionRequest(BaseModel):
    """URL采集请求"""
    url: str = Field(..., description="目标URL")
    use_ai_optimization: bool = Field(default=False, description="是否使用AI优化")


@router.post("/collect")
async def collect_data(
    request: CollectionRequest,
    background_tasks: BackgroundTasks,
    collector: CollectorManager = Depends(get_collector_manager),
    validator: DataValidator = Depends(get_data_validator)
):
    """
    执行数据采集
    
    - **platforms**: 平台列表 (weibo, zhihu, baidu, douyin)
    - **keywords**: 关键词列表（可选）
    - **max_count**: 每个平台最大采集数量
    - **use_ai_optimization**: 是否使用AI优化
    - **strategy**: 采集策略
    - **source_type**: 数据源类型 (auto: 自动选择, api: 仅API, crawler: 仅爬虫)
    """
    try:
        logger.info(f"开始数据采集 - 平台: {request.platforms}, 数量: {request.max_count}, 数据源: {request.source_type}")
        
        # 解析策略
        try:
            strategy = CollectorStrategy(request.strategy)
        except ValueError:
            strategy = CollectorStrategy.AUTO
        
        # 执行采集
        result = await collector.collect(
            platforms=request.platforms,
            keywords=request.keywords,
            max_count=request.max_count,
            use_ai_optimization=request.use_ai_optimization,
            strategy=strategy,
            source_type=request.source_type
        )
        
        # 验证数据质量
        if result.success and result.items:
            validation_results = validator.validate_batch(result.items, auto_fix=True)
            
            # 使用修复后的数据
            fixed_items = [
                v.fixed_data if v.fixed_data else item
                for v, item in zip(validation_results, result.items)
            ]
            
            # 获取验证摘要
            validation_summary = validator.get_validation_summary(validation_results)
            
            return {
                "status": "success",
                "message": f"数据采集完成，共采集 {result.collected_count} 条数据",
                "data": {
                    "collected_count": result.collected_count,
                    "items": fixed_items,
                    "cost": result.cost,
                    "strategy_used": result.strategy_used,
                    "errors": result.errors,
                    "validation": validation_summary
                }
            }
        else:
            return {
                "status": "error",
                "message": "数据采集失败",
                "data": {
                    "collected_count": 0,
                    "items": [],
                    "errors": result.errors
                }
            }
            
    except Exception as e:
        logger.error(f"数据采集失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"数据采集失败: {str(e)}")


@router.post("/collect-url")
async def collect_from_url(
    request: URLCollectionRequest,
    collector: CollectorManager = Depends(get_collector_manager),
    validator: DataValidator = Depends(get_data_validator)
):
    """
    从自定义URL采集数据
    
    - **url**: 目标URL
    - **use_ai_optimization**: 是否使用AI优化
    """
    try:
        logger.info(f"从URL采集: {request.url}")
        
        # 执行采集
        result = await collector.collect_from_url(
            url=request.url,
            use_ai_optimization=request.use_ai_optimization
        )
        
        # 验证数据
        if result.success and result.items:
            validation_results = validator.validate_batch(result.items, auto_fix=True)
            fixed_items = [
                v.fixed_data if v.fixed_data else item
                for v, item in zip(validation_results, result.items)
            ]
            
            return {
                "status": "success",
                "message": "URL采集完成",
                "data": {
                    "items": fixed_items,
                    "cost": result.cost,
                    "strategy_used": result.strategy_used
                }
            }
        else:
            return {
                "status": "error",
                "message": "URL采集失败",
                "data": {
                    "errors": result.errors
                }
            }
            
    except Exception as e:
        logger.error(f"URL采集失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"URL采集失败: {str(e)}")



@router.get("/platforms")
async def get_supported_platforms(
    collector: CollectorManager = Depends(get_collector_manager)
):
    """获取支持的平台列表（包含API和爬虫）"""
    try:
        # 获取API平台
        api_platforms = collector.get_available_platforms()
        
        # 获取爬虫平台
        crawler_platforms = collector.list_crawler_adapters()
        
        # 平台信息映射
        platform_info = {
            "weibo": {"name": "微博", "description": "新浪微博热搜", "supports_api": True, "supports_crawler": True},
            "zhihu": {"name": "知乎", "description": "知乎热榜", "supports_api": True, "supports_crawler": True},
            "baidu": {"name": "百度", "description": "百度热搜", "supports_api": True, "supports_crawler": False},
            "douyin": {"name": "抖音", "description": "抖音热点", "supports_api": False, "supports_crawler": True}
        }
        
        # 合并所有平台
        all_platforms = set(api_platforms + crawler_platforms)
        
        result = []
        for platform in all_platforms:
            info = platform_info.get(platform, {
                "name": platform,
                "description": "",
                "supports_api": platform in api_platforms,
                "supports_crawler": platform in crawler_platforms
            })
            
            result.append({
                "id": platform,
                "name": info.get("name", platform),
                "description": info.get("description", ""),
                "enabled": True,
                "supports_api": info.get("supports_api", platform in api_platforms),
                "supports_crawler": info.get("supports_crawler", platform in crawler_platforms)
            })
        
        return {
            "status": "success",
            "data": result
        }
    except Exception as e:
        logger.error(f"获取平台列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/crawler/status")
async def get_crawler_status(
    platform: Optional[str] = Query(None, description="平台名称，不指定则返回所有平台"),
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    获取爬虫状态
    
    - **platform**: 平台名称（可选），不指定则返回所有平台状态
    """
    try:
        if platform:
            # 获取单个平台状态
            if platform not in collector.crawler_status:
                raise HTTPException(status_code=404, detail=f"平台 {platform} 不存在")
            
            status = collector.crawler_status[platform]
            return {
                "status": "success",
                "data": status.to_dict()
            }
        else:
            # 获取所有平台状态
            all_status = {
                platform: status.to_dict()
                for platform, status in collector.crawler_status.items()
            }
            
            return {
                "status": "success",
                "data": all_status
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取爬虫状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cost-stats")
async def get_cost_stats(
    collector: CollectorManager = Depends(get_collector_manager)
):
    """获取成本统计"""
    try:
        stats = collector.get_cost_stats()
        
        return {
            "status": "success",
            "data": stats
        }
    except Exception as e:
        logger.error(f"获取成本统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cost-estimate")
async def estimate_cost(
    request: CollectionRequest,
    collector: CollectorManager = Depends(get_collector_manager)
):
    """估算采集成本"""
    try:
        cost = collector.estimate_collection_cost(
            platform_count=len(request.platforms),
            items_per_platform=request.max_count,
            use_ai_optimization=request.use_ai_optimization
        )
        
        return {
            "status": "success",
            "data": {
                "estimated_cost": cost,
                "currency": "CNY"
            }
        }
    except Exception as e:
        logger.error(f"成本估算失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crawler/collect")
async def collect_from_crawler(
    platform: str = Query(..., description="平台名称"),
    count: int = Query(default=20, ge=1, le=100, description="采集数量"),
    collector: CollectorManager = Depends(get_collector_manager),
    validator: DataValidator = Depends(get_data_validator)
):
    """
    使用爬虫采集数据
    
    - **platform**: 平台名称 (weibo, zhihu, douyin)
    - **count**: 采集数量
    """
    try:
        logger.info(f"爬虫采集 - 平台: {platform}, 数量: {count}")
        
        # 检查平台是否支持
        if platform not in collector.crawler_adapters:
            raise HTTPException(
                status_code=400,
                detail=f"平台 {platform} 不支持爬虫采集"
            )
        
        # 执行爬虫采集
        items = await collector._collect_from_crawler(platform, count)
        
        # 验证数据
        if items:
            validation_results = validator.validate_batch(items, auto_fix=True)
            fixed_items = [
                v.fixed_data if v.fixed_data else item
                for v, item in zip(validation_results, items)
            ]
            
            validation_summary = validator.get_validation_summary(validation_results)
            
            return {
                "status": "success",
                "message": f"爬虫采集完成，共采集 {len(fixed_items)} 条数据",
                "data": {
                    "platform": platform,
                    "source_type": "crawler",
                    "collected_count": len(fixed_items),
                    "items": fixed_items,
                    "validation": validation_summary
                }
            }
        else:
            return {
                "status": "error",
                "message": "爬虫采集失败，未获取到数据",
                "data": {
                    "platform": platform,
                    "collected_count": 0,
                    "items": []
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"爬虫采集失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"爬虫采集失败: {str(e)}")


@router.get("/health")
async def health_check(
    collector: CollectorManager = Depends(get_collector_manager)
):
    """健康检查 - 测试所有适配器连接（API和爬虫）"""
    try:
        # 测试API适配器
        api_results = await collector.test_adapters()
        
        # 测试爬虫适配器
        crawler_results = {}
        for platform, adapter in collector.crawler_adapters.items():
            try:
                crawler_results[f"crawler_{platform}"] = await adapter.test_connection()
            except Exception as e:
                logger.error(f"爬虫 {platform} 测试失败: {str(e)}")
                crawler_results[f"crawler_{platform}"] = False
        
        # 合并结果
        all_results = {**api_results, **crawler_results}
        all_healthy = all(all_results.values())
        
        return {
            "status": "success" if all_healthy else "warning",
            "message": "所有服务正常" if all_healthy else "部分服务不可用",
            "data": {
                "adapters": all_results,
                "api_adapters": api_results,
                "crawler_adapters": crawler_results,
                "timestamp": datetime.now().isoformat()
            }
        }
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return {
            "status": "error",
            "message": str(e),
            "data": {
                "adapters": {},
                "timestamp": datetime.now().isoformat()
            }
        }


@router.post("/reset-stats")
async def reset_statistics(
    collector: CollectorManager = Depends(get_collector_manager)
):
    """重置统计信息"""
    try:
        collector.reset_stats()
        
        return {
            "status": "success",
            "message": "统计信息已重置"
        }
    except Exception as e:
        logger.error(f"重置统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/crawler/config/{platform}")
async def update_crawler_config(
    platform: str,
    enabled: Optional[bool] = Query(None, description="是否启用"),
    rate_limit: Optional[int] = Query(None, ge=1, le=60, description="每分钟请求数"),
    cache_ttl: Optional[int] = Query(None, ge=0, le=3600, description="缓存时间(秒)"),
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    更新爬虫配置
    
    - **platform**: 平台名称
    - **enabled**: 是否启用（可选）
    - **rate_limit**: 每分钟请求数（可选）
    - **cache_ttl**: 缓存时间（可选）
    """
    try:
        if platform not in collector.crawler_adapters:
            raise HTTPException(status_code=404, detail=f"平台 {platform} 不存在")
        
        adapter = collector.crawler_adapters[platform]
        status = collector.crawler_status.get(platform)
        
        # 更新配置
        if enabled is not None:
            adapter.config.enabled = enabled
            if status:
                status.enabled = enabled
            logger.info(f"平台 {platform} 爬虫{'启用' if enabled else '禁用'}")
        
        if rate_limit is not None:
            adapter.config.rate_limit = rate_limit
            # 更新频率限制器
            if adapter._rate_limiter:
                adapter._rate_limiter.max_requests_per_minute = rate_limit
            logger.info(f"平台 {platform} 频率限制更新为 {rate_limit}/分钟")
        
        if cache_ttl is not None:
            adapter.config.cache_ttl = cache_ttl
            # 更新缓存管理器
            if adapter._cache:
                adapter._cache.default_ttl = cache_ttl
            logger.info(f"平台 {platform} 缓存时间更新为 {cache_ttl}秒")
        
        return {
            "status": "success",
            "message": f"平台 {platform} 配置已更新",
            "data": {
                "platform": platform,
                "enabled": adapter.config.enabled,
                "rate_limit": adapter.config.rate_limit,
                "cache_ttl": adapter.config.cache_ttl
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新爬虫配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crawler/enable/{platform}")
async def enable_crawler(
    platform: str,
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    启用爬虫
    
    - **platform**: 平台名称
    """
    try:
        if platform not in collector.crawler_adapters:
            raise HTTPException(status_code=404, detail=f"平台 {platform} 不存在")
        
        adapter = collector.crawler_adapters[platform]
        adapter.config.enabled = True
        
        status = collector.crawler_status.get(platform)
        if status:
            status.enabled = True
        
        logger.info(f"平台 {platform} 爬虫已启用")
        
        return {
            "status": "success",
            "message": f"平台 {platform} 爬虫已启用"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启用爬虫失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crawler/disable/{platform}")
async def disable_crawler(
    platform: str,
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    禁用爬虫
    
    - **platform**: 平台名称
    """
    try:
        if platform not in collector.crawler_adapters:
            raise HTTPException(status_code=404, detail=f"平台 {platform} 不存在")
        
        adapter = collector.crawler_adapters[platform]
        adapter.config.enabled = False
        
        status = collector.crawler_status.get(platform)
        if status:
            status.enabled = False
        
        logger.info(f"平台 {platform} 爬虫已禁用")
        
        return {
            "status": "success",
            "message": f"平台 {platform} 爬虫已禁用"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"禁用爬虫失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/crawler/statistics")
async def get_crawler_statistics(
    platform: Optional[str] = Query(None, description="平台名称，不指定则返回所有平台"),
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    获取爬虫统计信息
    
    - **platform**: 平台名称（可选），不指定则返回所有平台统计
    """
    try:
        if platform:
            # 获取单个平台统计
            if platform not in collector.crawler_adapters:
                raise HTTPException(status_code=404, detail=f"平台 {platform} 不存在")
            
            adapter = collector.crawler_adapters[platform]
            stats = adapter.get_statistics()
            
            # 添加状态信息
            status = collector.crawler_status.get(platform)
            if status:
                stats.update({
                    "enabled": status.enabled,
                    "health_status": status.health_status.value,
                    "last_success_time": status.last_success_time.isoformat() if status.last_success_time else None,
                    "last_failure_time": status.last_failure_time.isoformat() if status.last_failure_time else None
                })
            
            return {
                "status": "success",
                "data": stats
            }
        else:
            # 获取所有平台统计
            all_stats = {}
            for platform_name, adapter in collector.crawler_adapters.items():
                stats = adapter.get_statistics()
                
                # 添加状态信息
                status = collector.crawler_status.get(platform_name)
                if status:
                    stats.update({
                        "enabled": status.enabled,
                        "health_status": status.health_status.value,
                        "last_success_time": status.last_success_time.isoformat() if status.last_success_time else None,
                        "last_failure_time": status.last_failure_time.isoformat() if status.last_failure_time else None
                    })
                
                all_stats[platform_name] = stats
            
            return {
                "status": "success",
                "data": all_stats
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取爬虫统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 保留原有的兼容接口
@router.get("/")
async def get_status():
    """获取服务状态"""
    return {
        "status": "success",
        "message": "数据采集服务正常运行",
        "version": "2.0.0"
    }


@router.get("/stats")
async def get_stats(
    collector: CollectorManager = Depends(get_collector_manager)
):
    """获取统计信息"""
    try:
        cost_stats = collector.get_cost_stats()
        
        return {
            "status": "success",
            "data": {
                "total_cost": cost_stats["total_cost"],
                "call_stats": cost_stats["call_stats"],
                "timestamp": cost_stats["timestamp"]
            }
        }
    except Exception as e:
        logger.error(f"获取统计信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crawler/test/{platform}")
async def test_crawler(
    platform: str,
    count: int = Query(default=5, ge=1, le=10, description="测试采集数量"),
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    测试单个平台爬虫
    
    - **platform**: 平台名称
    - **count**: 测试采集数量（默认5条）
    
    返回实时采集结果预览
    """
    try:
        logger.info(f"测试爬虫 - 平台: {platform}, 数量: {count}")
        
        if platform not in collector.crawler_adapters:
            raise HTTPException(
                status_code=404,
                detail=f"平台 {platform} 不支持爬虫采集"
            )
        
        adapter = collector.crawler_adapters[platform]
        
        # 记录开始时间
        start_time = datetime.now()
        
        try:
            # 执行测试采集
            items = await adapter.fetch_trending(count)
            
            # 计算响应时间
            response_time = (datetime.now() - start_time).total_seconds()
            
            # 获取统计信息
            stats = adapter.get_statistics()
            
            return {
                "status": "success",
                "message": f"测试成功，采集到 {len(items)} 条数据",
                "data": {
                    "platform": platform,
                    "success": True,
                    "response_time": round(response_time, 2),
                    "items_count": len(items),
                    "items_preview": items[:count],  # 返回预览数据
                    "statistics": stats,
                    "timestamp": datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            # 测试失败
            response_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "status": "error",
                "message": f"测试失败: {str(e)}",
                "data": {
                    "platform": platform,
                    "success": False,
                    "response_time": round(response_time, 2),
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "timestamp": datetime.now().isoformat()
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"测试爬虫失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crawler/test-connection/{platform}")
async def test_crawler_connection(
    platform: str,
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    测试爬虫连接
    
    - **platform**: 平台名称
    
    仅测试连接是否正常，不返回数据
    """
    try:
        logger.info(f"测试爬虫连接 - 平台: {platform}")
        
        if platform not in collector.crawler_adapters:
            raise HTTPException(
                status_code=404,
                detail=f"平台 {platform} 不支持爬虫采集"
            )
        
        adapter = collector.crawler_adapters[platform]
        
        # 记录开始时间
        start_time = datetime.now()
        
        # 测试连接
        is_connected = await adapter.test_connection()
        
        # 计算响应时间
        response_time = (datetime.now() - start_time).total_seconds()
        
        if is_connected:
            return {
                "status": "success",
                "message": f"平台 {platform} 连接正常",
                "data": {
                    "platform": platform,
                    "connected": True,
                    "response_time": round(response_time, 2),
                    "timestamp": datetime.now().isoformat()
                }
            }
        else:
            return {
                "status": "error",
                "message": f"平台 {platform} 连接失败",
                "data": {
                    "platform": platform,
                    "connected": False,
                    "response_time": round(response_time, 2),
                    "timestamp": datetime.now().isoformat()
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"测试连接失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crawler/test-all")
async def test_all_crawlers(
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    测试所有爬虫连接
    
    返回所有平台的连接测试结果
    """
    try:
        logger.info("测试所有爬虫连接")
        
        results = {}
        
        for platform, adapter in collector.crawler_adapters.items():
            start_time = datetime.now()
            
            try:
                is_connected = await adapter.test_connection()
                response_time = (datetime.now() - start_time).total_seconds()
                
                results[platform] = {
                    "connected": is_connected,
                    "response_time": round(response_time, 2),
                    "error": None
                }
            except Exception as e:
                response_time = (datetime.now() - start_time).total_seconds()
                
                results[platform] = {
                    "connected": False,
                    "response_time": round(response_time, 2),
                    "error": str(e)
                }
        
        # 统计结果
        total_count = len(results)
        success_count = sum(1 for r in results.values() if r["connected"])
        
        all_connected = success_count == total_count
        
        return {
            "status": "success" if all_connected else "warning",
            "message": f"测试完成: {success_count}/{total_count} 个平台连接正常",
            "data": {
                "total_count": total_count,
                "success_count": success_count,
                "failure_count": total_count - success_count,
                "results": results,
                "timestamp": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"测试所有爬虫失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
