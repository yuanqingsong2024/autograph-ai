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
    from services.config_manager import ConfigManager
    from services.collector_manager import CollectorManager, CollectorStrategy
    from services.data_validator import DataValidator
    from middleware.no_auth_middleware import get_current_user
    from repositories.temp_result_repository import TempResultRepository
except ImportError:
    from backend.services.config_manager import ConfigManager
    from backend.services.collector_manager import CollectorManager, CollectorStrategy
    from backend.services.data_validator import DataValidator
    from backend.middleware.no_auth_middleware import get_current_user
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
    collector: CollectorManager = Depends(get_collector_manager)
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
    request: CostEstimateRequest,
    collector: CollectorManager = Depends(get_collector_manager)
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
        
        # 执行爬虫采集 - 返回格式已更新为字典
        crawler_result = await collector._collect_from_crawler(platform, count)
        items = crawler_result.get("items", [])
        keyword_search_supported = crawler_result.get("keyword_search_supported", True)
        fallback_warning = crawler_result.get("fallback_warning")
        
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
                    "validation": validation_summary,
                    "keyword_search_supported": keyword_search_supported,
                    "fallback_warning": fallback_warning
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
    """
    健康检查 - 测试所有适配器连接（API和爬虫）
    
    返回每个服务的详细测试信息：
    - connected: 连接状态（布尔值）
    - response_time_ms: 响应时间（毫秒）
    - error: 错误信息（如果有）
    - timestamp: 测试时间戳
    
    需求: 13.1, 13.2, 13.4
    """
    try:
        test_timestamp = datetime.now().isoformat()
        services_detail = []
        api_results = {}
        crawler_results = {}
        
        # 测试聚合数据API
        juhe_detail = {
            "name": "juhe",
            "display_name": SERVICE_INFO["juhe"]["display_name"],
            "connected": False,
            "response_time_ms": None,
            "error": None,
            "timestamp": test_timestamp
        }
        if collector.juhe_adapter:
            try:
                start_time = time.time()
                juhe_result = await collector.juhe_adapter.test_connection()
                response_time = (time.time() - start_time) * 1000  # 转换为毫秒
                juhe_detail["connected"] = juhe_result
                juhe_detail["response_time_ms"] = round(response_time, 2)
                api_results["juhe"] = juhe_result
            except Exception as e:
                logger.error(f"JuheAPI测试失败: {str(e)}")
                juhe_detail["error"] = str(e)
                api_results["juhe"] = False
        else:
            juhe_detail["error"] = "服务未配置"
            api_results["juhe"] = False
        services_detail.append(juhe_detail)
        
        # 测试Jina Reader
        jina_detail = {
            "name": "jina_reader",
            "display_name": SERVICE_INFO["jina_reader"]["display_name"],
            "connected": False,
            "response_time_ms": None,
            "error": None,
            "timestamp": test_timestamp
        }
        if collector.jina_adapter:
            try:
                start_time = time.time()
                jina_result = await collector.jina_adapter.test_connection()
                response_time = (time.time() - start_time) * 1000
                jina_detail["connected"] = jina_result
                jina_detail["response_time_ms"] = round(response_time, 2)
                api_results["jina"] = jina_result
            except Exception as e:
                logger.error(f"JinaReader测试失败: {str(e)}")
                jina_detail["error"] = str(e)
                api_results["jina"] = False
        else:
            jina_detail["error"] = "服务未配置"
            api_results["jina"] = False
        services_detail.append(jina_detail)
        
        # 测试Dify AI
        dify_detail = {
            "name": "dify",
            "display_name": SERVICE_INFO["dify"]["display_name"],
            "connected": False,
            "response_time_ms": None,
            "error": None,
            "timestamp": test_timestamp
        }
        if collector.dify_adapter:
            try:
                start_time = time.time()
                dify_result = await collector.dify_adapter.test_connection()
                response_time = (time.time() - start_time) * 1000
                dify_detail["connected"] = dify_result
                dify_detail["response_time_ms"] = round(response_time, 2)
                api_results["dify"] = dify_result
            except Exception as e:
                logger.error(f"Dify测试失败: {str(e)}")
                dify_detail["error"] = str(e)
                api_results["dify"] = False
        else:
            dify_detail["error"] = "服务未配置"
            api_results["dify"] = False
        services_detail.append(dify_detail)
        
        # 测试爬虫适配器
        for platform, adapter in collector.crawler_adapters.items():
            crawler_detail = {
                "name": f"crawler_{platform}",
                "display_name": f"爬虫采集 - {platform}",
                "connected": False,
                "response_time_ms": None,
                "error": None,
                "timestamp": test_timestamp
            }
            try:
                start_time = time.time()
                crawler_result = await adapter.test_connection()
                response_time = (time.time() - start_time) * 1000
                crawler_detail["connected"] = crawler_result
                crawler_detail["response_time_ms"] = round(response_time, 2)
                crawler_results[f"crawler_{platform}"] = crawler_result
            except Exception as e:
                logger.error(f"爬虫 {platform} 测试失败: {str(e)}")
                crawler_detail["error"] = str(e)
                crawler_results[f"crawler_{platform}"] = False
            services_detail.append(crawler_detail)
        
        # 合并结果
        all_results = {**api_results, **crawler_results}
        all_healthy = all(all_results.values()) if all_results else False
        
        # 计算统计信息
        total_services = len(services_detail)
        healthy_services = sum(1 for s in services_detail if s["connected"])
        avg_response_time = None
        response_times = [s["response_time_ms"] for s in services_detail if s["response_time_ms"] is not None]
        if response_times:
            avg_response_time = round(sum(response_times) / len(response_times), 2)
        
        return {
            "status": "success" if all_healthy else "warning",
            "message": "所有服务正常" if all_healthy else f"{healthy_services}/{total_services} 服务可用",
            "data": {
                "services": services_detail,
                "adapters": all_results,
                "api_adapters": api_results,
                "crawler_adapters": crawler_results,
                "summary": {
                    "total_services": total_services,
                    "healthy_services": healthy_services,
                    "avg_response_time_ms": avg_response_time
                },
                "timestamp": test_timestamp
            }
        }
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return {
            "status": "error",
            "message": str(e),
            "data": {
                "services": [],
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


# ============================================================================
# 用户采集偏好相关模型和接口
# ============================================================================

class CollectionPreferenceRequest(BaseModel):
    """采集偏好请求模型"""
    default_method: str = Field(default="auto", description="默认采集方式: api/crawler/ai/auto")
    remember_choice: bool = Field(default=True, description="是否记住选择")
    cost_warning_threshold: float = Field(default=10.0, ge=0, description="成本警告阈值（元）")


class CollectionPreferenceResponse(BaseModel):
    """采集偏好响应模型"""
    default_method: str
    remember_choice: bool
    cost_warning_threshold: float


# 导入数据库管理器
try:
    from core.database_config import db_manager
except ImportError:
    from backend.core.database_config import db_manager


def _get_user_id_from_request() -> int:
    """
    获取当前用户ID
    
    注意：在实际应用中，这应该从认证中间件获取
    这里暂时返回默认用户ID 1
    """
    # TODO: 从认证中间件获取真实用户ID
    return 1


@router.get("/preferences")
async def get_collection_preferences():
    """
    获取用户采集偏好设置
    
    返回用户保存的采集方式偏好设置，包括：
    - default_method: 默认采集方式
    - remember_choice: 是否记住选择
    - cost_warning_threshold: 成本警告阈值
    
    如果用户未设置偏好，返回默认配置
    
    需求: 15.3, 15.4
    """
    try:
        user_id = _get_user_id_from_request()
        
        # 查询用户偏好
        query = """
            SELECT default_method, remember_choice, cost_warning_threshold, updated_at
            FROM user_collection_preferences
            WHERE user_id = ?
        """
        
        result = db_manager.execute_query(query, (user_id,))
        
        if result and len(result) > 0:
            preference = result[0]
            return {
                "status": "success",
                "data": {
                    "defaultMethod": preference.get("default_method", "auto"),
                    "rememberChoice": bool(preference.get("remember_choice", True)),
                    "costWarningThreshold": float(preference.get("cost_warning_threshold", 10.0)),
                    "updatedAt": preference.get("updated_at")
                }
            }
        else:
            # 返回默认配置
            return {
                "status": "success",
                "data": {
                    "defaultMethod": "auto",
                    "rememberChoice": True,
                    "costWarningThreshold": 10.0,
                    "updatedAt": None
                }
            }
            
    except Exception as e:
        logger.error(f"获取采集偏好失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取采集偏好失败: {str(e)}")


@router.post("/preferences")
async def save_collection_preferences(request: CollectionPreferenceRequest):
    """
    保存用户采集偏好设置
    
    保存用户的采集方式偏好设置到数据库，包括：
    - default_method: 默认采集方式 (api/crawler/ai/auto)
    - remember_choice: 是否记住选择
    - cost_warning_threshold: 成本警告阈值（元）
    
    需求: 15.1, 15.3
    """
    try:
        user_id = _get_user_id_from_request()
        
        # 验证 default_method 参数
        valid_methods = ["api", "crawler", "ai", "auto"]
        if request.default_method not in valid_methods:
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "INVALID_METHOD",
                    "message": f"无效的采集方式: {request.default_method}",
                    "valid_methods": valid_methods
                }
            )
        
        # 检查是否已存在偏好记录
        check_query = """
            SELECT id FROM user_collection_preferences WHERE user_id = ?
        """
        existing = db_manager.execute_query(check_query, (user_id,))
        
        if existing and len(existing) > 0:
            # 更新现有记录
            update_query = """
                UPDATE user_collection_preferences
                SET default_method = ?,
                    remember_choice = ?,
                    cost_warning_threshold = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """
            db_manager.execute_update(
                update_query,
                (request.default_method, request.remember_choice, request.cost_warning_threshold, user_id)
            )
            logger.info(f"用户 {user_id} 采集偏好已更新")
        else:
            # 插入新记录
            insert_query = """
                INSERT INTO user_collection_preferences 
                (user_id, default_method, remember_choice, cost_warning_threshold)
                VALUES (?, ?, ?, ?)
            """
            db_manager.execute_update(
                insert_query,
                (user_id, request.default_method, request.remember_choice, request.cost_warning_threshold)
            )
            logger.info(f"用户 {user_id} 采集偏好已创建")
        
        return {
            "status": "success",
            "message": "采集偏好保存成功",
            "data": {
                "defaultMethod": request.default_method,
                "rememberChoice": request.remember_choice,
                "costWarningThreshold": request.cost_warning_threshold
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存采集偏好失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"保存采集偏好失败: {str(e)}")


@router.delete("/preferences")
async def delete_collection_preferences():
    """
    删除用户采集偏好设置（重置为默认）
    
    删除用户保存的偏好设置，使其恢复为默认配置
    
    需求: 5.4 (提供"重新选择"按钮清除保存的偏好)
    """
    try:
        user_id = _get_user_id_from_request()
        
        # 删除偏好记录
        delete_query = """
            DELETE FROM user_collection_preferences WHERE user_id = ?
        """
        rows_affected = db_manager.execute_update(delete_query, (user_id,))
        
        if rows_affected > 0:
            logger.info(f"用户 {user_id} 采集偏好已删除")
            return {
                "status": "success",
                "message": "采集偏好已重置为默认设置"
            }
        else:
            return {
                "status": "success",
                "message": "用户未设置偏好，无需重置"
            }
            
    except Exception as e:
        logger.error(f"删除采集偏好失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"删除采集偏好失败: {str(e)}")


# ============================================================================
# 数据列表接口
# ============================================================================

# 内存存储采集的数据（生产环境应使用数据库）
_collected_data_store: List[Dict[str, Any]] = []
_next_id = 1


@router.get("/list")
async def get_data_collection_list(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query("", description="搜索关键词"),
    source: Optional[str] = Query(None, description="数据来源平台"),
    status: Optional[str] = Query(None, description="状态筛选"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期")
):
    """
    获取数据采集列表
    
    支持分页、关键词搜索、平台筛选、状态筛选和日期范围筛选
    
    - **page**: 页码，从1开始
    - **size**: 每页数量，1-100
    - **keyword**: 搜索关键词（可选）
    - **source**: 数据来源平台（可选）
    - **status**: 状态筛选（可选）
    - **start_date**: 开始日期（可选）
    - **end_date**: 结束日期（可选）
    """
    try:
        # 初始模拟数据
        initial_mock_items = [
            {
                "id": 1,
                "title": "示例采集内容1",
                "content": "这是一个示例采集内容",
                "source": "weibo",
                "url": "https://weibo.com/1",
                "created_at": "2024-01-01 12:00:00",
                "status": "success"
            },
            {
                "id": 2,
                "title": "示例采集内容2", 
                "content": "这是另一个示例采集内容",
                "source": "weibo",
                "url": "https://weibo.com/2",
                "created_at": "2024-01-01 11:00:00",
                "status": "success"
            },
            {
                "id": 3,
                "title": "知乎热门问题1",
                "content": "这是知乎采集的内容",
                "source": "zhihu",
                "url": "https://zhihu.com/question/1",
                "created_at": "2024-01-02 10:00:00",
                "status": "success"
            }
        ]
        
        # 合并初始数据和采集的数据
        all_items = initial_mock_items + _collected_data_store
        
        # 过滤已删除的数据
        all_items = [item for item in all_items if item.get("id") not in _deleted_ids]
        
        # 应用筛选条件
        filtered_items = all_items
        
        # 关键词搜索
        if keyword:
            keyword_lower = keyword.lower()
            filtered_items = [
                item for item in filtered_items
                if keyword_lower in item.get("title", "").lower() 
                or keyword_lower in item.get("content", "").lower()
            ]
        
        # 平台筛选
        if source:
            filtered_items = [
                item for item in filtered_items
                if item.get("source") == source
            ]
        
        # 状态筛选
        if status:
            filtered_items = [
                item for item in filtered_items
                if item.get("status") == status
            ]
        
        # 日期范围筛选
        if start_date:
            filtered_items = [
                item for item in filtered_items
                if item.get("created_at", "") >= start_date
            ]
        
        if end_date:
            filtered_items = [
                item for item in filtered_items
                if item.get("created_at", "") <= end_date
            ]
        
        # 按创建时间倒序排序
        filtered_items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        
        # 计算分页
        total = len(filtered_items)
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        page_items = filtered_items[start_idx:end_idx]
        
        return {
            "status": "success",
            "data": {
                "items": page_items,
                "total": total,
                "page": page,
                "size": size,
                "pages": (total + size - 1) // size if total > 0 else 1
            }
        }
        
    except Exception as e:
        logger.error(f"获取数据采集列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取数据采集列表失败: {str(e)}")


@router.post("/reinitialize")
async def reinitialize_adapters(
    current_user: dict = Depends(get_current_user)
):
    """
    重新初始化API适配器
    
    当API配置发生变更后调用此接口，重新加载配置并初始化适配器
    
    需求: 1.5 - 当API密钥配置发生变更时，下次采集使用更新后的配置
    """
    global _collector_manager, _collector_manager_user_id
    
    try:
        user_id = current_user.get("id") if current_user else None
        
        if _collector_manager is None:
            # 如果管理器不存在，创建新的
            return await get_collector_manager(current_user)
        
        # 重新初始化适配器
        await _collector_manager.reinitialize_adapters(user_id=user_id)
        _collector_manager_user_id = user_id
        
        # 获取配置状态
        configured_services = _collector_manager.get_configured_services()
        
        return {
            "status": "success",
            "message": "API适配器已重新初始化",
            "data": {
                "user_id": user_id,
                "configured_services": configured_services
            }
        }
        
    except Exception as e:
        logger.error(f"重新初始化适配器失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"重新初始化失败: {str(e)}")


@router.get("/check-config")
async def check_api_configuration(
    collector: CollectorManager = Depends(get_collector_manager)
):
    """
    检查API配置状态
    
    返回各服务的配置状态，用于前端判断是否需要显示配置引导
    
    需求: 1.4 - 未配置任何API密钥时显示配置引导提示
    """
    try:
        configured_services = collector.get_configured_services()
        has_any_configured = collector.has_any_api_configured()
        
        return {
            "status": "success",
            "data": {
                "has_any_configured": has_any_configured,
                "services": configured_services,
                "message": None if has_any_configured else "请先配置至少一个采集服务的API密钥"
            }
        }
        
    except Exception as e:
        logger.error(f"检查API配置状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"检查配置状态失败: {str(e)}")


# ============================================================================
# 数据存储和删除相关
# ============================================================================

# 内存中的数据存储（用于跟踪已删除的ID）
_deleted_ids: set = set()


@router.delete("/{item_id}")
async def delete_data_item(item_id: int):
    """
    删除数据项
    
    - **item_id**: 数据项ID
    """
    try:
        _deleted_ids.add(item_id)
        logger.info(f"数据项 {item_id} 已标记为删除")
        return {
            "status": "success",
            "message": f"数据项 {item_id} 已删除"
        }
    except Exception as e:
        logger.error(f"删除数据项失败: {str(e)}")
        raise HTTPException(status_code=500, detail="删除数据项失败")


class BatchDeleteRequest(BaseModel):
    """批量删除请求"""
    ids: List[int] = Field(..., description="要删除的数据项ID列表")


@router.delete("/batch-delete")
async def batch_delete_data_items(request: BatchDeleteRequest):
    """
    批量删除数据项
    
    - **ids**: 要删除的数据项ID列表
    """
    try:
        _deleted_ids.update(request.ids)
        logger.info(f"批量删除 {len(request.ids)} 个数据项: {request.ids}")
        return {
            "status": "success",
            "message": f"已删除 {len(request.ids)} 条数据",
            "deleted_count": len(request.ids)
        }
    except Exception as e:
        logger.error(f"批量删除数据项失败: {str(e)}")
        raise HTTPException(status_code=500, detail="批量删除数据项失败")


def is_item_deleted(item_id: int) -> bool:
    """检查数据项是否已被删除"""
    return item_id in _deleted_ids


# ============================================================================
# 临时结果保留相关模型和接口
# ============================================================================

class RetainRequest(BaseModel):
    """保留采集结果请求模型"""
    session_id: str = Field(..., description="采集会话ID")
    item_ids: Optional[List[int]] = Field(default=None, description="要保留的项目ID列表，为空时需要设置retain_all=True")
    retain_all: bool = Field(default=False, description="是否保留全部")


class RetainResponse(BaseModel):
    """保留采集结果响应模型"""
    retained_count: int
    items: List[Dict[str, Any]]


@router.post("/retain")
async def retain_collection_results(
    request: RetainRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    保留采集结果到采集历史
    
    将临时采集结果转移到正式采集历史表（collected_contents）
    
    - **session_id**: 采集会话ID
    - **item_ids**: 要保留的项目ID列表（可选，与retain_all二选一）
    - **retain_all**: 是否保留全部（可选，与item_ids二选一）
    
    需求: 5.3, 5.4
    """
    try:
        user_id = current_user.get("id") if current_user else 1
        temp_repo = get_temp_result_repository()
        
        # 验证会话是否存在
        if not temp_repo.session_exists(request.session_id, user_id):
            raise HTTPException(
                status_code=404,
                detail={
                    "error_code": "SESSION_NOT_FOUND",
                    "message": f"会话 {request.session_id} 不存在或不属于当前用户"
                }
            )
        
        # 检查会话是否已过期
        if temp_repo.is_session_expired(request.session_id):
            raise HTTPException(
                status_code=410,
                detail={
                    "error_code": "SESSION_EXPIRED",
                    "message": f"会话 {request.session_id} 已过期"
                }
            )
        
        # 验证请求参数
        if not request.retain_all and (not request.item_ids or len(request.item_ids) == 0):
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "INVALID_REQUEST",
                    "message": "必须指定要保留的项目ID列表或设置retain_all=True"
                }
            )
        
        # 获取要保留的临时结果
        if request.retain_all:
            temp_results = temp_repo.get_by_session(request.session_id, user_id)
        else:
            temp_results = temp_repo.get_by_ids(request.item_ids, user_id)
            
            # 验证所有请求的ID都存在
            found_ids = {r['id'] for r in temp_results}
            missing_ids = set(request.item_ids) - found_ids
            if missing_ids:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error_code": "INVALID_ITEM_IDS",
                        "message": f"以下项目ID不存在或不属于当前会话: {list(missing_ids)}"
                    }
                )
        
        if not temp_results:
            return {
                "status": "success",
                "message": "没有需要保留的结果",
                "data": {
                    "retained_count": 0,
                    "items": []
                }
            }
        
        # 将临时结果转移到正式采集历史表
        retained_items = []
        retained_ids = []
        
        conn = temp_repo._get_connection()
        cursor = conn.cursor()
        
        try:
            for temp_result in temp_results:
                # 插入到 collected_contents 表
                insert_query = """
                INSERT INTO collected_contents (
                    title, content, source_platform, source_url, author,
                    keywords, quality_score, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                # 准备数据
                keywords_json = None
                if temp_result.get('metadata'):
                    keywords_json = json.dumps(temp_result['metadata'].get('keywords', []), ensure_ascii=False)
                
                cursor.execute(insert_query, (
                    temp_result.get('title', ''),
                    temp_result.get('content', ''),
                    temp_result.get('source', ''),
                    temp_result.get('source_url', ''),
                    temp_result.get('author', ''),
                    keywords_json,
                    0.0,  # 默认质量分数
                    datetime.now().isoformat(),
                    datetime.now().isoformat()
                ))
                
                new_id = cursor.lastrowid
                retained_ids.append(temp_result['id'])
                
                # 构建返回的保留项
                retained_item = {
                    'id': new_id,
                    'title': temp_result.get('title', ''),
                    'content': temp_result.get('content', ''),
                    'source': temp_result.get('source', ''),
                    'source_url': temp_result.get('source_url', ''),
                    'author': temp_result.get('author', ''),
                    'images': temp_result.get('images', []),
                    'created_at': datetime.now().isoformat()
                }
                retained_items.append(retained_item)
            
            conn.commit()
            
            # 删除已保留的临时结果
            if retained_ids:
                temp_repo.delete_by_ids(retained_ids, user_id)
            
            logger.info(f"用户 {user_id} 保留了 {len(retained_items)} 条采集结果，会话: {request.session_id}")
            
            return {
                "status": "success",
                "message": f"成功保留 {len(retained_items)} 条采集结果",
                "data": {
                    "retained_count": len(retained_items),
                    "items": retained_items
                }
            }
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"保存采集结果失败: {str(e)}")
        finally:
            conn.close()
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保留采集结果失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "DB_WRITE_ERROR",
                "message": f"保留采集结果失败: {str(e)}"
            }
        )


@router.delete("/temp/{session_id}")
async def discard_temp_results(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    丢弃临时采集结果
    
    清理指定会话的所有临时结果，不保存到采集历史
    
    - **session_id**: 采集会话ID
    
    需求: 5.5
    """
    try:
        user_id = current_user.get("id") if current_user else 1
        temp_repo = get_temp_result_repository()
        
        # 验证会话是否存在
        if not temp_repo.session_exists(session_id, user_id):
            raise HTTPException(
                status_code=404,
                detail={
                    "error_code": "SESSION_NOT_FOUND",
                    "message": f"会话 {session_id} 不存在或不属于当前用户"
                }
            )
        
        # 获取会话中的结果数量（用于返回信息）
        result_count = temp_repo.get_session_count(session_id, user_id)
        
        # 删除会话的所有临时结果
        deleted_count = temp_repo.delete_by_session(session_id, user_id)
        
        logger.info(f"用户 {user_id} 丢弃了会话 {session_id} 的 {deleted_count} 条临时结果")
        
        return {
            "status": "success",
            "message": f"成功丢弃 {deleted_count} 条临时采集结果",
            "data": {
                "session_id": session_id,
                "discarded_count": deleted_count
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"丢弃临时结果失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "DB_WRITE_ERROR",
                "message": f"丢弃临时结果失败: {str(e)}"
            }
        )
