"""
数据采集路由 - 集成真实采集系统
"""
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import time
import json
from datetime import datetime

# 支持相对导入和绝对导入
try:
    from backend.services.config_manager import ConfigManager
    from backend.services.collector_manager import CollectorManager, CollectorStrategy
    from backend.services.data_validator import DataValidator
    from middleware.auth_middleware import get_current_user
    from repositories.temp_result_repository import TempResultRepository
except ImportError:
    from backend.services.config_manager import ConfigManager
    from backend.services.collector_manager import CollectorManager, CollectorStrategy
    from backend.services.data_validator import DataValidator
    from backend.middleware.auth_middleware import get_current_user
    from backend.repositories.temp_result_repository import TempResultRepository

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# 服务状态相关模型
# ============================================================================

class ServiceStatusResponse(BaseModel):
    """服务状态响应模型"""
    name: str
    display_name: str
    description: str
    configured: bool
    enabled: bool
    last_test_time: Optional[str] = None
    last_test_result: Optional[bool] = None
    total_calls: int = 0
    total_cost: float = 0.0
    supported_platforms: List[str] = []
    icon: str = ""
    color: str = ""

# 全局实例（应该在应用启动时初始化）
_config_manager: Optional[ConfigManager] = None
_collector_manager: Optional[CollectorManager] = None
_collector_manager_user_id: Optional[int] = None  # 跟踪当前初始化的用户ID
_data_validator: Optional[DataValidator] = None
_temp_result_repository: Optional[TempResultRepository] = None


def get_temp_result_repository() -> TempResultRepository:
    """获取临时结果仓库实例"""
    global _temp_result_repository
    if _temp_result_repository is None:
        _temp_result_repository = TempResultRepository()
    return _temp_result_repository


async def get_collector_manager(
    current_user: dict = Depends(get_current_user)
) -> CollectorManager:
    """
    获取采集管理器实例
    
    根据当前用户ID初始化采集管理器，确保使用用户配置的API密钥
    如果用户ID变化，会重新初始化管理器以加载新用户的配置
    
    需求: 1.1, 1.2, 1.3, 1.5
    """
    global _collector_manager, _config_manager, _collector_manager_user_id
    
    user_id = current_user.get("id") if current_user else None
    
    # 如果管理器不存在，或者用户ID变化，需要重新初始化
    if _collector_manager is None or _collector_manager_user_id != user_id:
        if _config_manager is None:
            _config_manager = ConfigManager()
        
        # 如果已有管理器，先清理资源
        if _collector_manager is not None:
            try:
                await _collector_manager.cleanup()
            except Exception as e:
                logger.warning(f"清理旧采集管理器失败: {str(e)}")
        
        _collector_manager = CollectorManager(_config_manager, user_id=user_id)
        await _collector_manager.initialize(user_id=user_id)
        _collector_manager_user_id = user_id
        
        logger.info(f"采集管理器已初始化 - user_id: {user_id}")
    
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
    source_type: str = Field(default="auto", description="数据源类型: api(仅API采集)/crawler(仅爬虫采集)/ai(AI智能采集)/auto(自动选择)")


# ============================================================================
# 服务状态查询接口
# ============================================================================

# 服务配置信息
SERVICE_INFO = {
    "juhe": {
        "display_name": "聚合数据API",
        "description": "提供微博、知乎、百度等平台的热搜数据API服务",
        "supported_platforms": ["weibo", "zhihu", "baidu"],
        "icon": "api",
        "color": "#1890ff",
        "cost_per_call": 0.01
    },
    "jina_reader": {
        "display_name": "Jina Reader",
        "description": "智能网页内容提取服务，支持任意URL内容采集",
        "supported_platforms": ["custom_url"],
        "icon": "read",
        "color": "#52c41a",
        "cost_per_call": 0.0
    },
    "dify": {
        "display_name": "Dify AI",
        "description": "AI智能内容优化服务，提供关键词提取、摘要生成等功能",
        "supported_platforms": ["ai_optimization"],
        "icon": "robot",
        "color": "#722ed1",
        "cost_per_call": 0.02
    },
    "crawler": {
        "display_name": "爬虫采集",
        "description": "免费的网页爬虫采集服务，支持微博、知乎、抖音等平台",
        "supported_platforms": ["weibo", "zhihu", "douyin"],
        "icon": "bug",
        "color": "#fa8c16",
        "cost_per_call": 0.0
    }
}


@router.get("/services/status")
async def get_services_status(
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    获取所有采集服务的配置状态
    
    返回所有采集服务的配置状态，包括：
    - 服务名称、显示名称、描述
    - 是否已配置、是否启用
    - 调用统计（总调用次数、总成本）
    - 支持的平台列表
    
    需求: 10.1, 10.2
    """
    try:
        services_status = []
        
        # 获取成本统计
        cost_stats = collector.get_cost_stats()
        call_stats = cost_stats.get("call_stats", {})
        
        # 1. 聚合数据API状态
        juhe_info = SERVICE_INFO["juhe"]
        juhe_configured = collector.juhe_adapter is not None
        services_status.append({
            "name": "juhe",
            "displayName": juhe_info["display_name"],
            "description": juhe_info["description"],
            "configured": juhe_configured,
            "enabled": juhe_configured,
            "lastTestTime": None,
            "lastTestResult": None,
            "totalCalls": call_stats.get("juhe", 0),
            "totalCost": round(call_stats.get("juhe", 0) * juhe_info["cost_per_call"], 4),
            "supportedPlatforms": juhe_info["supported_platforms"],
            "icon": juhe_info["icon"],
            "color": juhe_info["color"]
        })
        
        # 2. Jina Reader状态
        jina_info = SERVICE_INFO["jina_reader"]
        jina_configured = collector.jina_adapter is not None
        services_status.append({
            "name": "jina_reader",
            "displayName": jina_info["display_name"],
            "description": jina_info["description"],
            "configured": jina_configured,
            "enabled": jina_configured,
            "lastTestTime": None,
            "lastTestResult": None,
            "totalCalls": call_stats.get("jina", 0),
            "totalCost": round(call_stats.get("jina", 0) * jina_info["cost_per_call"], 4),
            "supportedPlatforms": jina_info["supported_platforms"],
            "icon": jina_info["icon"],
            "color": jina_info["color"]
        })
        
        # 3. Dify AI状态
        dify_info = SERVICE_INFO["dify"]
        dify_configured = collector.dify_adapter is not None
        services_status.append({
            "name": "dify",
            "displayName": dify_info["display_name"],
            "description": dify_info["description"],
            "configured": dify_configured,
            "enabled": dify_configured,
            "lastTestTime": None,
            "lastTestResult": None,
            "totalCalls": call_stats.get("dify", 0),
            "totalCost": round(call_stats.get("dify", 0) * dify_info["cost_per_call"], 4),
            "supportedPlatforms": dify_info["supported_platforms"],
            "icon": dify_info["icon"],
            "color": dify_info["color"]
        })
        
        # 4. 爬虫采集状态
        crawler_info = SERVICE_INFO["crawler"]
        crawler_configured = len(collector.crawler_adapters) > 0
        crawler_enabled_count = sum(
            1 for status in collector.crawler_status.values() 
            if status.enabled
        )
        services_status.append({
            "name": "crawler",
            "displayName": crawler_info["display_name"],
            "description": crawler_info["description"],
            "configured": crawler_configured,
            "enabled": crawler_enabled_count > 0,
            "lastTestTime": None,
            "lastTestResult": None,
            "totalCalls": call_stats.get("crawler", 0),
            "totalCost": 0.0,  # 爬虫免费
            "supportedPlatforms": list(collector.crawler_adapters.keys()) if crawler_configured else crawler_info["supported_platforms"],
            "icon": crawler_info["icon"],
            "color": crawler_info["color"]
        })
        
        return {
            "status": "success",
            "data": services_status
        }
        
    except Exception as e:
        logger.error(f"获取服务状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取服务状态失败: {str(e)}")


class URLCollectionRequest(BaseModel):
    """URL采集请求"""
    url: str = Field(..., description="目标URL")
    use_ai_optimization: bool = Field(default=False, description="是否使用AI优化")


# ============================================================================
# 成本预估相关模型
# ============================================================================

class CostEstimateRequest(BaseModel):
    """成本预估请求模型"""
    platforms: List[str] = Field(..., description="平台列表")
    count: int = Field(default=10, ge=1, le=100, description="每个平台采集数量")
    method: str = Field(default="auto", description="采集方式: api/crawler/ai/auto")
    use_ai_optimization: bool = Field(default=False, description="是否使用AI优化")


class CostBreakdownItem(BaseModel):
    """成本明细项"""
    service: str
    display_name: str
    cost: float
    calls: int
    unit_price: float


class CostEstimateResponse(BaseModel):
    """成本预估响应模型"""
    total_cost: float
    currency: str = "CNY"
    breakdown: List[CostBreakdownItem]
    is_free: bool
    warning: Optional[str] = None


@router.post("/collect")
async def collect_data(
    request: CollectionRequest,
    background_tasks: BackgroundTasks,
    collector: CollectorManager = Depends(get_collector_manager),
    validator: DataValidator = Depends(get_data_validator),
    current_user: dict = Depends(get_current_user)
):
    """
    执行数据采集
    
    - **platforms**: 平台列表 (weibo, zhihu, baidu, douyin)
    - **keywords**: 关键词列表（可选）
    - **max_count**: 每个平台最大采集数量
    - **use_ai_optimization**: 是否使用AI优化
    - **strategy**: 采集策略
    - **source_type**: 数据源类型 (api: 仅API采集, crawler: 仅爬虫采集, ai: AI智能采集, auto: 自动选择)
    
    响应包含:
    - **session_id**: 采集会话ID，用于后续保留或丢弃操作
    - **is_temp**: 标记为临时结果，需要用户确认保留
    - **method_used**: 实际使用的采集方式信息
      - primary: 主要采集方式
      - fallback_used: 是否使用了故障转移
      - per_platform: 各平台使用的具体采集方式
    - **cost**: 实际产生的成本
    
    需求: 5.1, 9.1, 9.2, 9.3, 9.4, 9.5, 12.1, 12.2, 12.3, 12.4
    """
    try:
        logger.info(f"开始数据采集 - 平台: {request.platforms}, 数量: {request.max_count}, 数据源: {request.source_type}")
        
        # 获取用户ID
        user_id = current_user.get("id") if current_user else 1
        
        # 验证source_type参数
        valid_source_types = ["api", "crawler", "ai", "auto"]
        if request.source_type not in valid_source_types:
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "INVALID_SOURCE_TYPE",
                    "message": f"无效的source_type: {request.source_type}",
                    "valid_types": valid_source_types
                }
            )
        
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
        
        # 提取method_used信息
        method_used = result.metadata.get("method_used", {
            "primary": request.source_type,
            "fallback_used": False,
            "per_platform": {}
        })
        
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
            
            # 获取临时结果仓库并生成会话ID
            temp_repo = get_temp_result_repository()
            session_id = temp_repo.generate_session_id()
            
            # [DEBUG] 记录采集结果数量 - 需求 3.1 诊断
            logger.info(f"[DEBUG] 准备存储临时结果 - fixed_items数量: {len(fixed_items)}, session_id: {session_id}")
            
            # 将采集结果存储到临时表 - 需求: 5.1
            temp_items = []
            for idx, item in enumerate(fixed_items):
                # 准备临时结果数据
                temp_data = {
                    'title': item.get('title', ''),
                    'content': item.get('content', ''),
                    'source': item.get('source', item.get('platform', '')),
                    'source_url': item.get('source_url', item.get('url', '')),
                    'author': item.get('author', ''),
                    'images': item.get('images', []),
                    'featured_image': item.get('featured_image'),
                    'metadata': {
                        'keywords': result.search_keywords or [],
                        'platform': item.get('platform', item.get('source', '')),
                        'hot_value': item.get('hot_value'),
                        'rank': item.get('rank'),
                        'method_used': method_used,
                        'original_data': item
                    }
                }
                
                # 创建临时记录
                try:
                    created_result = temp_repo.create(temp_data, user_id, session_id)
                    if created_result:
                        temp_items.append(created_result)
                    else:
                        logger.warning(f"[DEBUG] 临时结果创建返回None - idx: {idx}, title: {temp_data.get('title', '')[:30]}")
                except Exception as create_error:
                    logger.error(f"[DEBUG] 临时结果创建失败 - idx: {idx}, error: {str(create_error)}")
            
            # [DEBUG] 记录存储结果 - 需求 3.1 诊断
            logger.info(f"[DEBUG] 临时结果存储完成 - 成功: {len(temp_items)}/{len(fixed_items)}")
            
            # 如果临时表存储失败，直接返回原始数据（带临时ID）
            # 这样用户仍然可以看到采集结果 - 需求 3.1 降级处理
            if len(temp_items) == 0 and len(fixed_items) > 0:
                logger.warning(f"[DEBUG] 临时表存储失败，使用原始数据作为临时结果")
                # 为原始数据添加临时ID
                for idx, item in enumerate(fixed_items):
                    item['id'] = idx + 1  # 临时ID
                    item['session_id'] = session_id
                temp_items = fixed_items
            
            # 确保 collected_count 等于 items 数组长度 - Requirements: 2.1, 2.2
            actual_collected_count = len(temp_items)
            logger.info(f"采集结果已存储到临时表 - session_id: {session_id}, 数量: {actual_collected_count}")
            
            # [DEBUG] 记录返回数据结构 - 需求 2.1, 2.2 诊断
            logger.info(f"[DEBUG] /collect 接口返回数据: is_temp={True}, session_id={session_id}, "
                       f"collected_count={actual_collected_count}, items_length={len(temp_items)}, "
                       f"keyword_search_supported={result.keyword_search_supported}, "
                       f"fallback_warning={result.fallback_warning}")
            
            return {
                "status": "success",
                "message": f"数据采集完成，共采集 {actual_collected_count} 条数据",
                "data": {
                    "session_id": session_id,
                    "is_temp": True,
                    "collected_count": actual_collected_count,  # 确保等于 items 数组长度
                    "items": temp_items,
                    "cost": result.cost,
                    "strategy_used": result.strategy_used,
                    "method_used": method_used,
                    "errors": result.errors,
                    "validation": validation_summary,
                    # 关键词搜索相关字段 - Requirements: 1.1, 1.2, 1.3
                    "search_keywords": result.search_keywords,
                    "is_keyword_search": result.is_keyword_search,
                    # 关键词搜索支持状态 - Requirements: 1.2
                    "keyword_search_supported": result.keyword_search_supported,
                    "fallback_warning": result.fallback_warning
                }
            }
        else:
            return {
                "status": "error",
                "message": "数据采集失败",
                "data": {
                    "session_id": None,
                    "is_temp": False,
                    "collected_count": 0,
                    "items": [],
                    "cost": result.cost,
                    "method_used": method_used,
                    "errors": result.errors,
                    # 关键词搜索相关字段 - Requirements: 1.1, 1.2, 1.3
                    "search_keywords": result.search_keywords,
                    "is_keyword_search": result.is_keyword_search,
                    # 关键词搜索支持状态 - Requirements: 1.2
                    "keyword_search_supported": result.keyword_search_supported,
                    "fallback_warning": result.fallback_warning
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"数据采集失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"数据采集失败: {str(e)}")


@router.post("/collect-url")
async def collect_from_url(
    request: URLCollectionRequest,
    collector: CollectorManager = Depends(get_collector_manager),
    validator: DataValidator = Depends(get_data_validator),
    current_user: dict = Depends(get_current_user),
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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    获取支持的平台列表（包含API、爬虫和AI采集方式支持信息）
    
    返回每个平台支持的采集方式：
    - supports_api: 是否支持API采集
    - supports_crawler: 是否支持爬虫采集
    - supports_ai: 是否支持AI智能采集
    - recommended_method: 推荐的采集方式
    
    需求: 14.1, 14.2, 14.3
    """
    try:
        # 获取API平台
        api_platforms = collector.get_available_platforms()
        
        # 获取爬虫平台
        crawler_platforms = collector.list_crawler_adapters()
        
        # 平台信息映射（包含采集方式支持信息）
        # supports_ai: AI智能采集通过Jina Reader支持任意URL，所以所有平台都支持
        # recommended_method: 根据平台特点推荐最佳采集方式
        platform_info = {
            "weibo": {
                "name": "微博",
                "description": "新浪微博热搜",
                "supports_api": True,
                "supports_crawler": True,
                "supports_ai": True,
                "recommended_method": "api"  # API数据最稳定
            },
            "zhihu": {
                "name": "知乎",
                "description": "知乎热榜",
                "supports_api": True,
                "supports_crawler": True,
                "supports_ai": True,
                "recommended_method": "api"  # API数据最稳定
            },
            "baidu": {
                "name": "百度",
                "description": "百度热搜",
                "supports_api": True,
                "supports_crawler": False,
                "supports_ai": True,
                "recommended_method": "api"  # 仅支持API
            },
            "douyin": {
                "name": "抖音",
                "description": "抖音热点",
                "supports_api": False,
                "supports_crawler": True,
                "supports_ai": True,
                "recommended_method": "crawler"  # 仅支持爬虫
            }
        }
        
        # 合并所有平台
        all_platforms = set(api_platforms + crawler_platforms)
        
        result = []
        for platform in all_platforms:
            # 获取平台信息，如果不存在则使用默认值
            info = platform_info.get(platform, None)
            
            if info:
                supports_api = info.get("supports_api", False)
                supports_crawler = info.get("supports_crawler", False)
                supports_ai = info.get("supports_ai", True)  # 默认支持AI采集
                recommended_method = info.get("recommended_method", "auto")
            else:
                # 动态判断支持情况
                supports_api = platform in api_platforms
                supports_crawler = platform in crawler_platforms
                supports_ai = True  # AI采集通过Jina Reader支持任意URL
                # 推荐方式：优先API，其次爬虫，最后AI
                if supports_api:
                    recommended_method = "api"
                elif supports_crawler:
                    recommended_method = "crawler"
                else:
                    recommended_method = "ai"
            
            result.append({
                "id": platform,
                "name": info.get("name", platform) if info else platform,
                "description": info.get("description", "") if info else "",
                "enabled": True,
                "supports_api": supports_api,
                "supports_crawler": supports_crawler,
                "supports_ai": supports_ai,
                "recommended_method": recommended_method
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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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


@router.get("/stats")
async def get_collection_stats(
    current_user: dict = Depends(get_current_user),
):
    """获取数据采集统计摘要。"""
    return {
        "status": "success",
        "data": {
            "total": 0,
            "today": 0,
            "growth": 0,
        },
    }


@router.get("/cost-stats")
async def get_cost_stats(
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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
    request: CostEstimateRequest,
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    估算采集成本
    
    根据采集参数计算预估成本，包括：
    - 平台数量、采集数量、采集方式等因素
    - 各服务的单独成本和总成本
    - 免费采集方式（爬虫）返回成本为0
    
    需求: 11.1, 11.2, 11.3, 11.4
    """
    try:
        breakdown = []
        total_cost = 0.0
        platform_count = len(request.platforms)
        items_per_platform = request.count
        method = request.method.lower()
        
        # 根据采集方式计算成本
        if method == "crawler":
            # 爬虫采集免费
            crawler_info = SERVICE_INFO["crawler"]
            breakdown.append({
                "service": "crawler",
                "display_name": crawler_info["display_name"],
                "cost": 0.0,
                "calls": platform_count,
                "unit_price": 0.0
            })
        
        elif method == "api":
            # API采集成本
            juhe_info = SERVICE_INFO["juhe"]
            api_cost = platform_count * juhe_info["cost_per_call"]
            total_cost += api_cost
            breakdown.append({
                "service": "juhe",
                "display_name": juhe_info["display_name"],
                "cost": round(api_cost, 4),
                "calls": platform_count,
                "unit_price": juhe_info["cost_per_call"]
            })
        
        elif method == "ai":
            # AI采集成本（使用Jina Reader + 可选Dify优化）
            jina_info = SERVICE_INFO["jina_reader"]
            jina_cost = platform_count * jina_info["cost_per_call"]
            total_cost += jina_cost
            breakdown.append({
                "service": "jina_reader",
                "display_name": jina_info["display_name"],
                "cost": round(jina_cost, 4),
                "calls": platform_count,
                "unit_price": jina_info["cost_per_call"]
            })
        
        else:  # auto 模式
            # 自动模式：优先使用API，不可用时使用爬虫
            # 计算API成本作为预估
            juhe_info = SERVICE_INFO["juhe"]
            if collector.juhe_adapter:
                api_cost = platform_count * juhe_info["cost_per_call"]
                total_cost += api_cost
                breakdown.append({
                    "service": "juhe",
                    "display_name": juhe_info["display_name"],
                    "cost": round(api_cost, 4),
                    "calls": platform_count,
                    "unit_price": juhe_info["cost_per_call"]
                })
            else:
                # API未配置，使用爬虫（免费）
                crawler_info = SERVICE_INFO["crawler"]
                breakdown.append({
                    "service": "crawler",
                    "display_name": crawler_info["display_name"],
                    "cost": 0.0,
                    "calls": platform_count,
                    "unit_price": 0.0
                })
        
        # AI优化成本（如果启用）
        if request.use_ai_optimization:
            dify_info = SERVICE_INFO["dify"]
            total_items = platform_count * items_per_platform
            ai_cost = total_items * dify_info["cost_per_call"]
            total_cost += ai_cost
            breakdown.append({
                "service": "dify",
                "display_name": dify_info["display_name"],
                "cost": round(ai_cost, 4),
                "calls": total_items,
                "unit_price": dify_info["cost_per_call"]
            })
        
        # 判断是否免费
        is_free = total_cost == 0.0
        
        # 成本警告（超过10元）
        warning = None
        if total_cost > 10.0:
            warning = f"预估成本较高（{total_cost:.2f}元），请确认是否继续"
        
        return {
            "status": "success",
            "data": {
                "totalCost": round(total_cost, 4),
                "currency": "CNY",
                "breakdown": breakdown,
                "isFree": is_free,
                "warning": warning
            }
        }
        
    except Exception as e:
        logger.error(f"成本估算失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"成本估算失败: {str(e)}")


