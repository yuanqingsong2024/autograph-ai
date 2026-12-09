"""
爬虫管理路由 - 从 data_collection.py 拆分

管理爬虫适配器的启用/禁用、配置更新、连接测试和统计信息
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging
import time
import json

try:
    from backend.services.config_manager import ConfigManager
    from backend.services.collector_manager import CollectorManager
    from backend.services.data_validator import DataValidator
    from middleware.auth_middleware import get_current_user
except ImportError:
    from backend.services.config_manager import ConfigManager
    from backend.services.collector_manager import CollectorManager
    from backend.services.data_validator import DataValidator
    from backend.middleware.auth_middleware import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


# 依赖注入：复用 data_collection 的全局实例获取函数
try:
    from routers.data_collection import get_collector_manager, get_data_validator
except ImportError:
    from backend.routers.data_collection import get_collector_manager, get_data_validator

@router.post("/crawler/collect")
async def collect_from_crawler(
    platform: str = Query(..., description="平台名称"),
    count: int = Query(default=20, ge=1, le=100, description="采集数量"),
    collector: CollectorManager = Depends(get_collector_manager),
    validator: DataValidator = Depends(get_data_validator),
    current_user: dict = Depends(get_current_user),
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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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


# 平台爬虫配置的可持久化字段与校验边界（D-S2）。
# 内存里的 adapter.config 只是进程内运行态，重启/重开页面即丢；
# 必须落 system_settings 才算真实持久化。
_PLATFORM_CONFIG_FIELDS = ("enabled", "rate_limit", "cache_ttl")
_PLATFORM_CONFIG_LIMITS = {
    "rate_limit": (1, 60),
    "cache_ttl": (0, 3600),
}
_PLATFORM_CONFIG_DEFAULTS = {
    "enabled": True,
    "rate_limit": 10,
    "cache_ttl": 300,
}


def _platform_config_key(platform: str) -> str:
    """system_settings 中存放平台爬虫配置的 key。"""
    return f"crawler_platform_config:{platform}"


def _read_persisted_platform_config(platform: str) -> Dict[str, Any]:
    """从 system_settings 读回某平台的持久化配置（缺失则回退默认值）。"""
    persisted: Dict[str, Any] = {}
    try:
        from backend.core.database_config import db_manager

        rows = db_manager.execute_query(
            "SELECT setting_value FROM system_settings WHERE setting_key = ?",
            [_platform_config_key(platform)],
        )
        if rows:
            persisted = json.loads(rows[0].get("setting_value") or "{}")
    except Exception as e:  # 读失败不阻断接口，按默认值兜底
        logger.warning(f"读取平台 {platform} 持久化配置失败: {str(e)}")

    result = dict(_PLATFORM_CONFIG_DEFAULTS)
    for field in _PLATFORM_CONFIG_FIELDS:
        if field in persisted and persisted[field] is not None:
            result[field] = persisted[field]
    return result


def _save_platform_config(platform: str, config: Dict[str, Any]) -> None:
    """把平台爬虫配置原子写入 system_settings。

    失败抛异常，由调用方回滚内存改动并向用户报错 —— 禁止「提示成功但没写库」。
    """
    from backend.core.database_config import db_manager

    payload = {field: config[field] for field in _PLATFORM_CONFIG_FIELDS}
    key = _platform_config_key(platform)
    now = datetime.now().isoformat()
    value = json.dumps(payload, ensure_ascii=False)

    try:
        existing = db_manager.execute_query(
            "SELECT id FROM system_settings WHERE setting_key = ?",
            [key],
        )
        if existing:
            db_manager.execute_update(
                "UPDATE system_settings "
                "SET setting_value = ?, setting_type = 'json', updated_at = ? "
                "WHERE setting_key = ?",
                [value, now, key],
            )
        else:
            db_manager.execute_update(
                "INSERT INTO system_settings "
                "(setting_key, setting_value, setting_type, description, is_active, created_at, updated_at) "
                "VALUES (?, ?, 'json', ?, ?, ?, ?)",
                [key, value, f"爬虫平台 {platform} 的运行配置", True, now, now],
            )
    except Exception as e:
        raise RuntimeError(f"平台 {platform} 配置写入数据库失败: {str(e)}") from e


@router.get("/crawler/config/{platform}")
async def get_crawler_config(
    platform: str,
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    读取爬虫平台配置（以持久化值为准，供「重开页面/重读」校验一致）。

    - **platform**: 平台名称
    """
    if platform not in collector.crawler_adapters:
        raise HTTPException(status_code=404, detail=f"平台 {platform} 不存在")

    config = _read_persisted_platform_config(platform)
    return {
        "status": "success",
        "data": {"platform": platform, **config},
    }


@router.put("/crawler/config/{platform}")
async def update_crawler_config(
    platform: str,
    enabled: Optional[bool] = Query(None, description="是否启用"),
    rate_limit: Optional[int] = Query(None, ge=1, le=60, description="每分钟请求数"),
    cache_ttl: Optional[int] = Query(None, ge=0, le=3600, description="缓存时间(秒)"),
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    更新爬虫配置

    - **platform**: 平台名称
    - **enabled**: 是否启用（可选）
    - **rate_limit**: 每分钟请求数（可选）
    - **cache_ttl**: 缓存时间（可选）

    持久化（D-S2）：新配置必须先真实写入 system_settings 并重读校验，
    成功后才应用到内存运行态；写库失败则回滚内存改动并报错，禁止先报成功。
    """
    if platform not in collector.crawler_adapters:
        raise HTTPException(status_code=404, detail=f"平台 {platform} 不存在")

    adapter = collector.crawler_adapters[platform]
    status = collector.crawler_status.get(platform)

    # 合并请求字段：未显式提供的字段沿用「持久化值」，避免与内存运行态漂移。
    # 内存里的 adapter.config 是进程态，可能在本次会话中被 enable/disable 等接口改过
    # 而没有重读校验；以持久化值为基线更符合「保存 → 重读 → 值一致」语义。
    persisted_before = _read_persisted_platform_config(platform)
    requested: Dict[str, Any] = {field: persisted_before[field] for field in _PLATFORM_CONFIG_FIELDS}
    if enabled is not None:
        requested["enabled"] = enabled
    if rate_limit is not None:
        requested["rate_limit"] = rate_limit
    if cache_ttl is not None:
        requested["cache_ttl"] = cache_ttl

    # 边界校验（Query 已挡一层，这里兜底便于服务层复用与测试直调）
    for field, (low, high) in _PLATFORM_CONFIG_LIMITS.items():
        if not (low <= requested[field] <= high):
            raise HTTPException(
                status_code=422,
                detail=f"{field} 必须在 {low}~{high} 之间",
            )

    # 先落库并重读校验，成功前不动内存运行态
    try:
        _save_platform_config(platform, requested)
    except RuntimeError as e:
        logger.error(f"平台 {platform} 配置保存失败（已回滚内存）: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

    persisted = _read_persisted_platform_config(platform)
    for field in _PLATFORM_CONFIG_FIELDS:
        if persisted.get(field) != requested.get(field):
            logger.error(
                f"平台 {platform} 配置重读不一致: {field} "
                f"写入 {requested.get(field)} / 读回 {persisted.get(field)}"
            )
            raise HTTPException(
                status_code=500,
                detail=f"平台 {platform} 配置保存后重读不一致，请重试",
            )

    # 重读通过才应用内存运行态
    try:
        adapter.config.enabled = persisted["enabled"]
        if status:
            status.enabled = persisted["enabled"]
        if adapter._rate_limiter:
            adapter._rate_limiter.max_requests_per_minute = persisted["rate_limit"]
        if adapter._cache:
            adapter._cache.default_ttl = persisted["cache_ttl"]
    except Exception as e:
        # 内存应用失败不影响已落库的配置，如实报错
        logger.error(f"平台 {platform} 内存运行态应用失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"配置已保存但内存应用失败: {str(e)}")

    logger.info(
        f"平台 {platform} 配置已持久化: enabled={persisted['enabled']} "
        f"rate_limit={persisted['rate_limit']} cache_ttl={persisted['cache_ttl']}"
    )
    return {
        "status": "success",
        "message": f"平台 {platform} 配置已更新",
        "data": {
            "platform": platform,
            "enabled": persisted["enabled"],
            "rate_limit": persisted["rate_limit"],
            "cache_ttl": persisted["cache_ttl"],
        },
    }


@router.post("/crawler/enable/{platform}")
async def enable_crawler(
    platform: str,
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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

        # 持久化 enabled（D-S2）：否则重开页面/重启后回到持久化旧值。
        # 以持久化值为基线合并，避免用内存里可能漂移的 rate_limit/cache_ttl 覆盖。
        _current = _read_persisted_platform_config(platform)
        try:
            _save_platform_config(platform, {
                "enabled": True,
                "rate_limit": _current["rate_limit"],
                "cache_ttl": _current["cache_ttl"],
            })
        except RuntimeError as e:
            logger.error(f"平台 {platform} 启用状态持久化失败: {str(e)}")
            raise HTTPException(status_code=500, detail=str(e))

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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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

        # 持久化 enabled（D-S2）：否则重开页面/重启后回到持久化旧值。
        # 以持久化值为基线合并，避免用内存里可能漂移的 rate_limit/cache_ttl 覆盖。
        _current = _read_persisted_platform_config(platform)
        try:
            _save_platform_config(platform, {
                "enabled": False,
                "rate_limit": _current["rate_limit"],
                "cache_ttl": _current["cache_ttl"],
            })
        except RuntimeError as e:
            logger.error(f"平台 {platform} 禁用状态持久化失败: {str(e)}")
            raise HTTPException(status_code=500, detail=str(e))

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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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
async def get_status(current_user: dict = Depends(get_current_user)):
    """获取服务状态"""
    return {
        "status": "success",
        "message": "数据采集服务正常运行",
        "version": "2.0.0"
    }


@router.get("/stats")
async def get_stats(
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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

        # 记录开始时间（异常分支兜底计耗时；正常分支用 run_test 返回的耗时）
        start_time = datetime.now()

        try:
            # 执行测试采集 —— 统一走 run_test：计时 + 归类（成功/降级/失败）
            # + 记入统计。无论是否降级都会计数，且响应时间为实际耗时。
            # R1 的降级标记透出复用这里的 outcome / is_fallback / fallback_reason。
            test_result = await adapter.run_test(count)
            items = test_result["items"]
            outcome = test_result["outcome"]
            is_fallback = test_result["is_fallback"]
            fallback_reason = test_result["fallback_reason"]
            response_time = test_result["response_time"]

            # R1-1 契约：顶层透出本次实际数据源与真实抓取时刻。
            # data_source 取自逐条 item 的 source（缓存命中时 fetched_at 已是真实抓取时刻）。
            data_source = next(
                (it.get("source") for it in items if isinstance(it, dict) and it.get("source")),
                None,
            )
            fetched_at = next(
                (it.get("fetched_at") for it in items if isinstance(it, dict) and it.get("fetched_at")),
                datetime.now().isoformat(),
            )

            # 获取统计信息（已含本次测试的计数）
            stats = adapter.get_statistics()

            return {
                "status": "success",
                "message": (
                    f"测试完成，但采集源被反爬拦截，返回的是占位数据，不是真实热搜内容"
                    if is_fallback
                    else f"测试成功，采集到 {len(items)} 条数据"
                ),
                "data": {
                    "platform": platform,
                    "success": True,
                    "outcome": outcome,
                    # 降级标记提到顶层，前端/测试弹窗直接消费，
                    # 不再靠 items_preview 逐条推断（R1 也依赖此标记做文案）
                    "is_fallback": is_fallback,
                    "fallback_reason": fallback_reason,
                    "response_time": round(response_time, 4),
                    "items_count": len(items),
                    "items_preview": items[:count],  # 返回预览数据
                    "statistics": stats,
                    # R1-1：本次实际数据源标识 + 真实抓取时刻
                    "data_source": data_source,
                    "fetched_at": fetched_at,
                    "timestamp": datetime.now().isoformat()
                }
            }

        except Exception as e:
            # 测试失败（fetch_trending 抛异常已由 run_test 计为 failure）
            response_time = (datetime.now() - start_time).total_seconds()

            return {
                "status": "error",
                "message": f"测试失败: {str(e)}",
                "data": {
                    "platform": platform,
                    "success": False,
                    "outcome": "failure",
                    "is_fallback": False,
                    "fallback_reason": None,
                    "response_time": round(response_time, 4),
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "statistics": adapter.get_statistics(),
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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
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


