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
    
    - **platforms**: 平台列表 (weibo, zhihu, baidu)
    - **keywords**: 关键词列表（可选）
    - **max_count**: 每个平台最大采集数量
    - **use_ai_optimization**: 是否使用AI优化
    - **strategy**: 采集策略
    """
    try:
        logger.info(f"开始数据采集 - 平台: {request.platforms}, 数量: {request.max_count}")
        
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
            strategy=strategy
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
    """获取支持的平台列表"""
    try:
        platforms = collector.get_available_platforms()
        
        # 平台信息映射
        platform_info = {
            "weibo": {"name": "微博", "description": "新浪微博热搜"},
            "zhihu": {"name": "知乎", "description": "知乎热榜"},
            "baidu": {"name": "百度", "description": "百度热搜"}
        }
        
        result = [
            {
                "id": platform,
                "name": platform_info.get(platform, {}).get("name", platform),
                "description": platform_info.get(platform, {}).get("description", ""),
                "enabled": True
            }
            for platform in platforms
        ]
        
        return {
            "status": "success",
            "data": result
        }
    except Exception as e:
        logger.error(f"获取平台列表失败: {str(e)}")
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


@router.get("/health")
async def health_check(
    collector: CollectorManager = Depends(get_collector_manager)
):
    """健康检查 - 测试所有适配器连接"""
    try:
        test_results = await collector.test_adapters()
        
        all_healthy = all(test_results.values())
        
        return {
            "status": "success" if all_healthy else "warning",
            "message": "所有服务正常" if all_healthy else "部分服务不可用",
            "data": {
                "adapters": test_results,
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
