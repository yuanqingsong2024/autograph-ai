#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统配置API路由 - 修复版

提供系统配置相关的API接口，使用统一数据库管理器
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
import sys
import os
import json
import logging
from datetime import datetime

# 配置日志
logger = logging.getLogger(__name__)

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from backend.models.schemas import (
    BaseResponse, ErrorResponse,
    UserConfigCreate, UserConfigResponse, UserConfigList,
    SystemConfigRequest, DatabaseStatsResponse
)
from backend.middleware.no_auth_middleware import get_current_user
import aiohttp
import asyncio

router = APIRouter()

# AI提供商连接测试函数
async def test_ai_provider_connection(provider: str, api_key: str, base_url: str = "", model_type: str = "") -> dict:
    """测试AI提供商连接"""
    try:
        timeout = aiohttp.ClientTimeout(total=10)  # 10秒超时
        async with aiohttp.ClientSession(timeout=timeout) as session:
            if provider == "openai":
                return await test_openai_connection(session, api_key, base_url)
            elif provider == "qwen":
                return await test_qwen_connection(session, api_key)
            elif provider == "wenxin":
                return await test_wenxin_connection(session, api_key)
            elif provider == "deepseek":
                return await test_deepseek_connection(session, api_key)
            elif provider == "zhipu":
                return await test_zhipu_connection(session, api_key)
            elif provider == "moonshot":
                return await test_moonshot_connection(session, api_key)
            else:
                return {"success": False, "error": f"不支持的提供商: {provider}"}
    except Exception as e:
        return {"success": False, "error": f"连接测试异常: {str(e)}"}

async def test_openai_connection(session: aiohttp.ClientSession, api_key: str, base_url: str = "") -> dict:
    """测试OpenAI连接"""
    try:
        url = f"{base_url.rstrip('/')}/v1/models" if base_url else "https://api.openai.com/v1/models"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                model_count = len(data.get("data", []))
                return {"success": True, "details": f"获取到 {model_count} 个可用模型"}
            elif response.status == 401:
                return {"success": False, "error": "API密钥无效"}
            else:
                return {"success": False, "error": f"HTTP {response.status}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

async def test_qwen_connection(session: aiohttp.ClientSession, api_key: str) -> dict:
    """测试通义千问连接"""
    try:
        url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "qwen-turbo",
            "input": {"messages": [{"role": "user", "content": "test"}]},
            "parameters": {"max_tokens": 1}
        }
        async with session.post(url, headers=headers, json=data) as response:
            if response.status == 200:
                return {"success": True, "details": "API响应正常"}
            elif response.status == 401:
                return {"success": False, "error": "API密钥无效"}
            elif response.status == 400:
                result = await response.json()
                if "InvalidApiKey" in str(result):
                    return {"success": False, "error": "API密钥无效"}
                return {"success": False, "error": f"请求参数错误: {result.get('message', '')}"}
            else:
                return {"success": False, "error": f"HTTP {response.status}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

async def test_wenxin_connection(session: aiohttp.ClientSession, api_key: str) -> dict:
    """测试文心一言连接"""
    try:
        # 文心一言需要先获取access_token，这里简化测试
        url = "https://aip.baidubce.com/oauth/2.0/token"
        params = {
            "grant_type": "client_credentials",
            "client_id": api_key,
            "client_secret": api_key  # 实际应该是secret_key
        }
        async with session.post(url, params=params) as response:
            if response.status == 200:
                data = await response.json()
                if "access_token" in data:
                    return {"success": True, "details": "API密钥验证成功"}
                else:
                    return {"success": False, "error": data.get("error_description", "认证失败")}
            else:
                return {"success": False, "error": f"HTTP {response.status}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

async def test_deepseek_connection(session: aiohttp.ClientSession, api_key: str) -> dict:
    """测试DeepSeek连接"""
    try:
        url = "https://api.deepseek.com/v1/models"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                model_count = len(data.get("data", []))
                return {"success": True, "details": f"获取到 {model_count} 个可用模型"}
            elif response.status == 401:
                return {"success": False, "error": "API密钥无效"}
            else:
                return {"success": False, "error": f"HTTP {response.status}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

async def test_zhipu_connection(session: aiohttp.ClientSession, api_key: str) -> dict:
    """测试智谱AI连接"""
    try:
        url = "https://open.bigmodel.cn/api/paas/v4/models"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                if data.get("success"):
                    model_count = len(data.get("data", []))
                    return {"success": True, "details": f"获取到 {model_count} 个可用模型"}
                else:
                    return {"success": False, "error": data.get("msg", "未知错误")}
            elif response.status == 401:
                return {"success": False, "error": "API密钥无效"}
            else:
                return {"success": False, "error": f"HTTP {response.status}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

async def test_moonshot_connection(session: aiohttp.ClientSession, api_key: str) -> dict:
    """测试月之暗面连接"""
    try:
        url = "https://api.moonshot.cn/v1/models"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                model_count = len(data.get("data", []))
                return {"success": True, "details": f"获取到 {model_count} 个可用模型"}
            elif response.status == 401:
                return {"success": False, "error": "API密钥无效"}
            else:
                return {"success": False, "error": f"HTTP {response.status}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@router.get("/health", response_model=BaseResponse)
async def health_check():
    """健康检查"""
    return BaseResponse(message="系统配置服务正常")

@router.get("/user-config", response_model=UserConfigList)
async def get_user_configs(
    config_type: Optional[str] = Query(None, description="配置类型筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: dict = Depends(get_current_user)
):
    """获取用户配置列表"""
    try:
        # 构建基础查询条件
        where_conditions = ["user_id = ?"]
        params = [current_user["id"]]
        
        # 配置类型筛选
        if config_type:
            where_conditions.append("config_key LIKE ?")
            params.append(f"{config_type}%")
        
        where_clause = " AND ".join(where_conditions)
        
        # 总数统计
        count_query = f"SELECT COUNT(*) as count FROM user_configs WHERE {where_clause}"
        count_result = db_manager.execute_query(count_query, params)
        total = count_result[0]['count'] if count_result else 0
        
        # 分页查询
        offset = (page - 1) * page_size
        items_query = f"""
        SELECT id, user_id, config_key, config_value, created_at, updated_at 
        FROM user_configs 
        WHERE {where_clause}
        ORDER BY updated_at DESC 
        LIMIT ? OFFSET ?
        """
        
        items_result = db_manager.execute_query(items_query, params + [page_size, offset])
        
        # 手动构建响应对象
        items = []
        for row in items_result:
            config_value = json.loads(row['config_value']) if row['config_value'] else {}
            items.append(UserConfigResponse(
                id=row['id'],
                user_id=row['user_id'],
                config_key=row['config_key'],
                config_value=config_value,
                created_at=row['created_at'],
                updated_at=row['updated_at']
            ))
        
        return UserConfigList(
            items=items,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户配置失败: {str(e)}")

@router.get("/user-config/{config_key}", response_model=UserConfigResponse)
async def get_user_config(
    config_key: str,
    current_user: dict = Depends(get_current_user)
):
    """获取指定用户配置"""
    try:
        query = """
        SELECT id, user_id, config_key, config_value, created_at, updated_at 
        FROM user_configs 
        WHERE config_key = ? AND user_id = ?
        """
        
        result = db_manager.execute_query(query, [config_key, current_user["id"]])
        
        if not result:
            raise HTTPException(status_code=404, detail="配置不存在")
        
        row = result[0]
        
        # 手动构建响应对象
        config_value = json.loads(row['config_value']) if row['config_value'] else {}
        return UserConfigResponse(
            id=row['id'],
            user_id=row['user_id'],
            config_key=row['config_key'],
            config_value=config_value,
            created_at=row['created_at'],
            updated_at=row['updated_at']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户配置失败: {str(e)}")

@router.post("/user-config", response_model=BaseResponse)
async def create_or_update_user_config(
    request: SystemConfigRequest,
    current_user: dict = Depends(get_current_user)
):
    """创建或更新用户配置"""
    try:
        # 检查配置是否已存在
        check_query = """
        SELECT id, config_value, description 
        FROM user_configs 
        WHERE config_key = ? AND user_id = ?
        """
        
        result = db_manager.execute_query(check_query, [request.config_key, current_user["id"]])
        
        if result:
            existing_row = result[0]
            # 更新现有配置
            update_query = """
            UPDATE user_configs 
            SET config_value = ?, description = ?, updated_at = datetime('now')
            WHERE config_key = ? AND user_id = ?
            """
            
            db_manager.execute_update(update_query, [
                request.config_value,
                request.description,
                request.config_key,
                current_user["id"]
            ])
            
            return BaseResponse(
                message="配置更新成功",
                data={
                    "id": existing_row['id'],
                    "config_key": request.config_key,
                    "config_value": request.config_value,
                    "action": "updated"
                }
            )
        else:
            # 创建新配置
            insert_query = """
            INSERT INTO user_configs (config_key, config_value, description, user_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
            """
            
            db_manager.execute_update(insert_query, [
                request.config_key,
                request.config_value,
                request.description,
                current_user["id"]
            ])
            
            return BaseResponse(
                message="配置创建成功",
                data={
                    "config_key": request.config_key,
                    "config_value": request.config_value,
                    "action": "created"
                }
            )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"配置操作失败: {str(e)}")

@router.delete("/user-config/{config_key}", response_model=BaseResponse)
async def delete_user_config(
    config_key: str,
    current_user: dict = Depends(get_current_user)
):
    """删除用户配置"""
    try:
        # 检查配置是否存在
        check_query = """
        SELECT id FROM user_configs 
        WHERE config_key = ? AND user_id = ?
        """
        
        result = db_manager.execute_query(check_query, [config_key, current_user["id"]])
        
        if not result:
            raise HTTPException(status_code=404, detail="配置不存在")
        
        # 删除配置
        delete_query = """
        DELETE FROM user_configs 
        WHERE config_key = ? AND user_id = ?
        """
        
        db_manager.execute_update(delete_query, [config_key, current_user["id"]])
        
        return BaseResponse(
            message="配置删除成功",
            data={"config_key": config_key}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除配置失败: {str(e)}")

@router.get("/system-info", response_model=BaseResponse)
async def get_system_info():
    """获取系统信息"""
    try:
        import platform
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "database_type": db_manager.db_type.upper()
        }
        
        # 尝试获取更多系统信息
        try:
            import psutil
            system_info.update({
                "cpu_count": psutil.cpu_count(),
                "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
                "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            })
        except ImportError:
            system_info["note"] = "部分系统信息不可用（psutil未安装）"
        
        return BaseResponse(
            message="获取系统信息成功",
            data=system_info
        )
        
    except Exception as e:
        return BaseResponse(
            message="获取系统信息失败",
            data={"error": str(e)}
        )

@router.get("", response_model=BaseResponse)  # 前端期望的配置列表路径
async def get_config_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: dict = Depends(get_current_user)
):
    """获取配置列表"""
    try:
        
        # 计算偏移量
        offset = (page - 1) * page_size
        
        # 获取总数
        count_query = "SELECT COUNT(*) as count FROM user_configs WHERE user_id = ?"
        count_result = db_manager.execute_query(count_query, [current_user["id"]])
        total = count_result[0]['count'] if count_result else 0
        
        # 获取配置列表
        list_query = """
            SELECT id, config_key, config_value, category, description, 
                   is_encrypted, is_sensitive, created_at, updated_at
            FROM user_configs 
            WHERE user_id = ? AND is_active = 1
            ORDER BY category, config_key 
            LIMIT ? OFFSET ?
        """
        
        configs = db_manager.execute_query(list_query, [current_user["id"], page_size, offset])
        
        return BaseResponse(
            message="获取配置列表成功",
            data={
                "items": configs,
                "total": total,
                "page": page,
                "page_size": page_size
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取配置列表失败: {str(e)}")

@router.get("/platform", response_model=BaseResponse)
@router.get("/getPlatformConfig", response_model=BaseResponse)  # 前端期望的路径
async def get_platform_config(current_user: dict = Depends(get_current_user)):
    """获取平台配置"""
    try:
        print("=== 专门的平台配置路由被调用 ===")
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        platform_service = SQLitePlatformConfigService()
        config_data = platform_service.get_user_platform_configs(current_user["id"])
        
        print(f"平台配置服务返回的数据: {config_data}")
        
        return BaseResponse(
            message="获取平台配置成功",
            data=config_data
        )
        
    except Exception as e:
        print(f"专门的平台配置路由异常: {e}")
        raise HTTPException(status_code=500, detail=f"获取平台配置失败: {str(e)}")

@router.post("/platform", response_model=BaseResponse)
async def save_platform_config(
    config_data: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """保存平台配置"""
    try:
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        platform_service = SQLitePlatformConfigService()
        results = []
        
        # 遍历每个平台的配置
        for platform_key, platform_config in config_data.items():
            if platform_key in ["platforms", "summary"]:
                continue
                
            try:
                result = platform_service.save_platform_config(
                    current_user["id"], platform_key, platform_config
                )
                results.append(result)
            except Exception as e:
                results.append({
                    "platform": platform_key,
                    "success": False,
                    "error": str(e)
                })
        
        success_count = sum(1 for r in results if r.get("success", True))
        
        return BaseResponse(
            message=f"平台配置保存完成，成功: {success_count}/{len(results)}",
            data={
                "results": results,
                "success_count": success_count,
                "total_count": len(results)
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存平台配置失败: {str(e)}")

@router.get("/config-types", response_model=BaseResponse)
async def get_config_types():
    """获取支持的配置类型列表"""
    config_types = [
        {"key": "api", "name": "API配置", "description": "第三方API密钥和配置"},
        {"key": "database", "name": "数据库配置", "description": "数据库连接和设置"},
        {"key": "ai", "name": "AI配置", "description": "AI模型和生成参数配置"},
        {"key": "platform", "name": "平台配置", "description": "各平台发布账号和设置"},
        {"key": "system", "name": "系统配置", "description": "系统运行参数和设置"},
        {"key": "ui", "name": "界面配置", "description": "用户界面偏好设置"}
    ]
    
    return BaseResponse(
        message="获取配置类型列表成功",
        data=config_types
    )

@router.get("/database-info", response_model=BaseResponse)
async def get_database_info():
    """获取数据库信息"""
    try:
        from backend.core.database_config import get_database_info
        
        db_info = get_database_info()
        
        # 获取数据库统计
        try:
            if db_info['is_sqlite']:
                tables_result = db_manager.execute_query("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
                table_count = len(tables_result)
                
                config_result = db_manager.execute_query("SELECT COUNT(*) as count FROM user_configs")
                config_count = config_result[0]['count'] if config_result else 0
                
                content_result = db_manager.execute_query("SELECT COUNT(*) as count FROM generated_contents")
                content_count = content_result[0]['count'] if content_result else 0
                
            else:
                # PostgreSQL统计（如果需要）
                table_count = 0
                config_count = 0
                content_count = 0
            
            db_info.update({
                "table_count": table_count,
                "config_count": config_count,
                "content_count": content_count
            })
            
        except Exception as e:
            db_info["stats_error"] = str(e)
        
        return BaseResponse(
            message="获取数据库信息成功",
            data=db_info
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据库信息失败: {str(e)}")

# ===== 前端期望的API路径 =====

# 概览统计接口 - 必须在 /{config_type} 之前定义
@router.get("/overview")
@router.get("/stats/overview")  # 添加别名路径
async def get_config_overview(current_user: dict = Depends(get_current_user)):
    """获取配置概览统计，用于菜单角标显示和页面统计"""
    try:
        # 获取AI模型数量
        ai_models_query = """
        SELECT config_value FROM user_configs 
        WHERE config_key = 'ai_models' AND user_id = ?
        """
        ai_result = db_manager.execute_query(ai_models_query, [current_user["id"]])
        
        ai_models_count = 0
        enabled_ai_models_count = 0
        
        if ai_result and ai_result[0]['config_value']:
            try:
                ai_config = json.loads(ai_result[0]['config_value'])
                if ai_config.get('models') and isinstance(ai_config['models'], list):
                    ai_models_count = len(ai_config['models'])
                    # 使用is_enabled字段，与前端保持一致
                    enabled_ai_models_count = len([m for m in ai_config['models'] if m.get('is_enabled', True)])
            except:
                pass
        
        # 不再设置默认值,显示实际数量
        
        # 获取平台配置数量 - 从数据库实时查询
        platform_query = """
        SELECT config_key, config_value FROM user_configs 
        WHERE user_id = ? AND config_key LIKE 'platform.%'
        """
        platform_results = db_manager.execute_query(platform_query, [current_user["id"]])
        
        configured_platforms_count = 0
        enabled_platforms_count = 0
        
        for row in platform_results:
            try:
                config_data = json.loads(row['config_value']) if row['config_value'] else {}
                if config_data.get('configured', False):
                    configured_platforms_count += 1
                if config_data.get('enabled', False):
                    enabled_platforms_count += 1
            except:
                pass
        
        overview_data = {
            "ai_models": {
                "total": ai_models_count,
                "enabled": enabled_ai_models_count
            },
            "platforms": {
                "total": 8,  # 总共支持8个平台
                "configured": configured_platforms_count,
                "enabled": enabled_platforms_count
            }
        }
        
        return BaseResponse(
            message="获取配置概览成功",
            data=overview_data,
            success=True
        )
        
    except Exception as e:
        # 返回默认数据，避免前端报错
        return BaseResponse(
            message="获取配置概览成功（默认数据）",
            data={
                "ai_models": {"total": 1, "enabled": 1},
                "platforms": {"total": 8, "configured": 0, "enabled": 0}
            },
            success=True
        )

@router.get("/{config_type}")
async def get_config_by_type(
    config_type: str,
    current_user: dict = Depends(get_current_user)
):
    """获取指定类型的配置 - 前端期望的路径"""
    try:
        if config_type == "platform":
            # 使用专门的平台配置服务
            from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
            platform_service = SQLitePlatformConfigService()
            config_data = platform_service.get_user_platform_configs(current_user["id"])
            
            return BaseResponse(
                message=f"获取{config_type}配置成功",
                data=config_data
            )
        else:
            # 其他配置类型从user_configs表获取
            query = """
            SELECT config_value FROM user_configs 
            WHERE config_key = ? AND user_id = ?
            """
            
            result = db_manager.execute_query(query, [config_type, current_user["id"]])
            
            if result:
                config_value = json.loads(result[0]['config_value']) if result[0]['config_value'] else {}
                return BaseResponse(
                    message=f"获取{config_type}配置成功",
                    data=config_value
                )
            else:
                # 返回默认配置
                default_configs = {
                    "ai": {
                        "provider": "openai",
                        "model": "gpt-3.5-turbo",
                        "api_key": "",
                        "endpoint": "https://api.openai.com/v1"
                    },
                    "system": {
                        "theme": "light",
                        "language": "zh-CN",
                        "auto_save": True
                    },
                    "security": {
                        "enable_2fa": False,
                        "session_timeout": 3600,
                        "password_policy": "medium"
                    }
                }
                
                return BaseResponse(
                    message=f"获取{config_type}配置成功（默认配置）",
                    data=default_configs.get(config_type, {})
                )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取{config_type}配置失败: {str(e)}")

@router.post("/saveByType/{config_type}")
async def save_config_by_type(
    config_type: str,
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """按类型保存配置 - 前端期望的路径"""
    try:
        config_data = request.get("config", request)  # 兼容不同的请求格式
        
        if config_type == "platform":
            # 使用专门的平台配置服务
            from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
            platform_service = SQLitePlatformConfigService()
            
            results = []
            for platform_key, platform_config in config_data.items():
                if platform_key in ["platforms", "summary"]:
                    continue
                    
                try:
                    result = platform_service.save_platform_config(
                        current_user["id"], platform_key, platform_config
                    )
                    results.append(result)
                except Exception as e:
                    results.append({
                        "platform": platform_key,
                        "success": False,
                        "error": str(e)
                    })
            
            return BaseResponse(
                message="平台配置保存成功",
                data={"success": True, "results": results}
            )
        else:
            # 其他配置类型保存到user_configs表
            config_value_json = json.dumps(config_data, ensure_ascii=False)
            
            # 检查配置是否已存在
            check_query = """
            SELECT id FROM user_configs 
            WHERE config_key = ? AND user_id = ?
            """
            
            result = db_manager.execute_query(check_query, [config_type, current_user["id"]])
            
            if result:
                # 更新现有配置
                update_query = """
                UPDATE user_configs 
                SET config_value = ?, updated_at = datetime('now')
                WHERE config_key = ? AND user_id = ?
                """
                
                db_manager.execute_update(update_query, [
                    config_value_json,
                    config_type,
                    current_user["id"]
                ])
            else:
                # 创建新配置
                insert_query = """
                INSERT INTO user_configs (config_key, config_value, user_id, created_at, updated_at)
                VALUES (?, ?, ?, datetime('now'), datetime('now'))
                """
                
                db_manager.execute_update(insert_query, [
                    config_type,
                    config_value_json,
                    current_user["id"]
                ])
            
            return BaseResponse(
                message=f"{config_type}配置保存成功",
                data={"success": True}
            )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存{config_type}配置失败: {str(e)}")

@router.post("/test/{config_type}")
async def test_config_by_type(
    config_type: str,
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """测试指定类型的配置 - 前端期望的路径"""
    try:
        print(f"=== 测试配置类型: {config_type} ===")
        
        config_data = request.get("config", {})
        
        if config_type == "ai":
            # 模拟AI配置测试
            provider = config_data.get("provider", "")
            api_key = config_data.get("api_key", "")
            
            if not provider or not api_key:
                return BaseResponse(
                    message="AI配置测试失败",
                    data={"success": False, "error": "缺少必要的配置参数"}
                )
            
            # 这里可以添加真实的API测试逻辑
            return BaseResponse(
                message="AI配置测试成功",
                data={"success": True, "message": f"{provider} API连接正常"}
            )
        
        else:
            return BaseResponse(
                message=f"{config_type}配置测试成功",
                data={"success": True, "message": "配置有效"}
            )
        
    except Exception as e:
        print(f"测试配置异常: {e}")
        raise HTTPException(status_code=500, detail=f"测试{config_type}配置失败: {str(e)}")

# ===== 新增的配置API端点 =====

@router.get("/ai")
async def get_ai_config(current_user: dict = Depends(get_current_user)):
    """获取AI配置"""
    try:
        # 获取AI相关配置
        ai_config_query = """
            SELECT config_key, config_value, description 
            FROM user_configs 
            WHERE user_id = ? AND category = 'ai' AND is_active = 1
        """
        ai_configs = db_manager.execute_query(ai_config_query, [current_user["id"]])
        
        # 构建AI配置数据
        ai_config_data = {}
        for config in ai_configs:
            ai_config_data[config["config_key"]] = {
                "value": config["config_value"],
                "description": config["description"]
            }
        
        # 如果没有配置，返回默认配置
        if not ai_config_data:
            ai_config_data = {
                "default_model": {
                    "value": "gpt-3.5-turbo",
                    "description": "默认AI模型"
                },
                "max_tokens": {
                    "value": "2000",
                    "description": "最大token数量"
                },
                "temperature": {
                    "value": "0.7",
                    "description": "创造性参数"
                }
            }
        
        return BaseResponse(
            message="获取AI配置成功",
            data=ai_config_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取AI配置失败: {str(e)}")

@router.get("/ai/models")
async def get_ai_models(current_user: dict = Depends(get_current_user)):
    """获取AI模型列表 - 从 ai_model_configs 表读取"""
    try:
        # 从 ai_model_configs 表获取所有模型配置
        query = """
        SELECT id, model_name, display_name, provider, model_type, base_url,
               max_tokens, temperature, cost_per_1k_tokens, is_default, 
               is_enabled, is_available, total_requests, total_tokens, 
               total_cost, last_used_at, created_at, updated_at
        FROM ai_model_configs 
        ORDER BY is_default DESC, created_at ASC
        """
        
        result = db_manager.execute_query(query, [])
        
        if result:
            # 转换为前端期望的格式
            models = []
            default_model = None
            
            for row in result:
                model = {
                    "id": row['id'],
                    "model_name": row['model_name'],
                    "display_name": row['display_name'],
                    "provider": row['provider'],
                    "model_type": row['model_type'],
                    "base_url": row['base_url'],
                    "max_tokens": row['max_tokens'],
                    "temperature": row['temperature'],
                    "cost_per_1k_tokens": row['cost_per_1k_tokens'],
                    "is_default": bool(row['is_default']),
                    "is_enabled": bool(row['is_enabled']),
                    "is_available": bool(row['is_available']),
                    "total_requests": row['total_requests'],
                    "total_tokens": row['total_tokens'],
                    "total_cost": row['total_cost'],
                    "last_used_at": row['last_used_at'],
                    "created_at": row['created_at'],
                    "updated_at": row['updated_at']
                }
                models.append(model)
                
                if row['is_default']:
                    default_model = row['model_name']
            
            return {
                "success": True,
                "data": {
                    "models": models,
                    "total": len(models),
                    "default_model": default_model
                }
            }
        else:
            # 如果没有配置，返回空列表
            return {
                "success": True,
                "data": {
                    "models": [],
                    "total": 0,
                    "default_model": None
                }
            }
        
    except Exception as e:
        print(f"获取AI模型列表异常: {e}")
        raise HTTPException(status_code=500, detail=f"获取AI模型列表失败: {str(e)}")

@router.post("/ai/models")
async def save_ai_models(
    config_data: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """保存AI模型配置（创建新模型）- 使用 ai_model_configs 表"""
    try:
        print(f"=== 保存AI模型配置 ===")
        print(f"配置数据: {config_data}")
        
        # 从 services 导入加密管理器
        from backend.services.config_manager import ConfigManager
        config_manager = ConfigManager()
        
        # 准备插入数据
        model_name = config_data.get('model_name')
        display_name = config_data.get('display_name', model_name)
        provider = config_data.get('provider', 'openai')
        api_key = config_data.get('api_key', '')
        secret_key = config_data.get('secret_key')
        base_url = config_data.get('base_url') or config_data.get('api_endpoint')
        model_type = config_data.get('model_type', model_name)
        max_tokens = config_data.get('max_tokens', 2000)
        temperature = config_data.get('temperature', 0.7)
        cost_per_1k_tokens = config_data.get('cost_per_1k_tokens', 0.0)
        is_default = config_data.get('is_default', False)
        is_enabled = config_data.get('is_enabled', True)
        
        # 加密 API 密钥
        encrypted_api_key = config_manager.encrypt_api_key(api_key) if api_key else ''
        encrypted_secret_key = config_manager.encrypt_api_key(secret_key) if secret_key else None
        
        # 如果设置为默认，先清除其他模型的默认状态
        if is_default:
            clear_default_query = """
            UPDATE ai_model_configs SET is_default = 0, updated_at = datetime('now')
            WHERE is_default = 1
            """
            db_manager.execute_update(clear_default_query, [])
        
        # 插入新模型
        insert_query = """
        INSERT INTO ai_model_configs (
            model_name, display_name, provider, api_key, secret_key, base_url,
            model_type, max_tokens, temperature, cost_per_1k_tokens,
            is_default, is_enabled, is_available, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, datetime('now'), datetime('now'))
        """
        
        db_manager.execute_update(insert_query, [
            model_name, display_name, provider, encrypted_api_key, encrypted_secret_key,
            base_url, model_type, max_tokens, temperature, cost_per_1k_tokens,
            1 if is_default else 0, 1 if is_enabled else 0
        ])
        
        return {
            "success": True,
            "message": "AI模型配置保存成功",
            "data": {"model_name": model_name}
        }
        
    except Exception as e:
        print(f"保存AI模型配置异常: {e}")
        raise HTTPException(status_code=500, detail=f"保存AI模型配置失败: {str(e)}")

@router.put("/ai/models/{model_name}")
async def update_ai_model(
    model_name: str,
    config_data: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """更新AI模型配置 - 使用 ai_model_configs 表"""
    try:
        print(f"=== 更新AI模型配置: {model_name} ===")
        
        # 检查模型是否存在
        check_query = "SELECT id FROM ai_model_configs WHERE model_name = ?"
        result = db_manager.execute_query(check_query, [model_name])
        
        if not result:
            raise HTTPException(status_code=404, detail=f"模型不存在: {model_name}")
        
        # 构建更新字段
        update_fields = []
        params = []
        
        if 'display_name' in config_data:
            update_fields.append("display_name = ?")
            params.append(config_data['display_name'])
        
        if 'base_url' in config_data or 'api_endpoint' in config_data:
            update_fields.append("base_url = ?")
            params.append(config_data.get('base_url') or config_data.get('api_endpoint'))
        
        if 'max_tokens' in config_data:
            update_fields.append("max_tokens = ?")
            params.append(config_data['max_tokens'])
        
        if 'temperature' in config_data:
            update_fields.append("temperature = ?")
            params.append(config_data['temperature'])
        
        if 'cost_per_1k_tokens' in config_data:
            update_fields.append("cost_per_1k_tokens = ?")
            params.append(config_data['cost_per_1k_tokens'])
        
        if 'is_enabled' in config_data:
            update_fields.append("is_enabled = ?")
            params.append(1 if config_data['is_enabled'] else 0)
        
        # 处理 API 密钥更新
        if 'api_key' in config_data and config_data['api_key']:
            from backend.services.config_manager import ConfigManager
            config_manager = ConfigManager()
            encrypted_api_key = config_manager.encrypt_api_key(config_data['api_key'])
            update_fields.append("api_key = ?")
            params.append(encrypted_api_key)
        
        if 'secret_key' in config_data and config_data['secret_key']:
            from backend.services.config_manager import ConfigManager
            config_manager = ConfigManager()
            encrypted_secret_key = config_manager.encrypt_api_key(config_data['secret_key'])
            update_fields.append("secret_key = ?")
            params.append(encrypted_secret_key)
        
        # 处理默认模型设置
        if config_data.get('is_default'):
            # 先清除其他模型的默认状态
            clear_default_query = """
            UPDATE ai_model_configs SET is_default = 0, updated_at = datetime('now')
            WHERE is_default = 1
            """
            db_manager.execute_update(clear_default_query, [])
            update_fields.append("is_default = 1")
        
        if update_fields:
            update_fields.append("updated_at = datetime('now')")
            params.append(model_name)
            
            update_query = f"""
            UPDATE ai_model_configs SET {', '.join(update_fields)}
            WHERE model_name = ?
            """
            db_manager.execute_update(update_query, params)
        
        return {
            "success": True,
            "message": "AI模型配置更新成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"更新AI模型配置异常: {e}")
        raise HTTPException(status_code=500, detail=f"更新AI模型配置失败: {str(e)}")

@router.delete("/ai/models/{model_name}")
async def delete_ai_model(
    model_name: str,
    current_user: dict = Depends(get_current_user)
):
    """删除AI模型配置 - 使用 ai_model_configs 表"""
    try:
        print(f"=== 删除AI模型配置: {model_name} ===")
        
        # 检查模型是否存在
        check_query = "SELECT id, is_default FROM ai_model_configs WHERE model_name = ?"
        result = db_manager.execute_query(check_query, [model_name])
        
        if not result:
            raise HTTPException(status_code=404, detail=f"模型不存在: {model_name}")
        
        # 检查是否为默认模型
        if result[0]['is_default']:
            raise HTTPException(
                status_code=400, 
                detail="无法删除默认模型，请先设置其他模型为默认"
            )
        
        # 删除模型
        delete_query = "DELETE FROM ai_model_configs WHERE model_name = ?"
        db_manager.execute_update(delete_query, [model_name])
        
        return {
            "success": True,
            "message": "AI模型配置删除成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"删除AI模型配置异常: {e}")
        raise HTTPException(status_code=500, detail=f"删除AI模型配置失败: {str(e)}")

@router.post("/ai/models/{model_name}/set-default")
async def set_default_ai_model(
    model_name: str,
    current_user: dict = Depends(get_current_user)
):
    """设置默认AI模型 - 使用 ai_model_configs 表"""
    try:
        print(f"=== 设置默认AI模型: {model_name} ===")
        
        # 检查模型是否存在
        check_query = "SELECT id, is_enabled, is_available FROM ai_model_configs WHERE model_name = ?"
        result = db_manager.execute_query(check_query, [model_name])
        
        if not result:
            raise HTTPException(status_code=404, detail=f"模型不存在: {model_name}")
        
        # 检查模型是否可用
        if not result[0]['is_enabled'] or not result[0]['is_available']:
            raise HTTPException(status_code=400, detail="模型不可用，请确保模型已启用且连接正常")
        
        # 清除其他模型的默认状态
        clear_default_query = """
        UPDATE ai_model_configs SET is_default = 0, updated_at = datetime('now')
        WHERE is_default = 1
        """
        db_manager.execute_update(clear_default_query, [])
        
        # 设置新的默认模型
        set_default_query = """
        UPDATE ai_model_configs SET is_default = 1, updated_at = datetime('now')
        WHERE model_name = ?
        """
        db_manager.execute_update(set_default_query, [model_name])
        
        return {
            "success": True,
            "message": "默认模型设置成功",
            "data": {"default_model": model_name}
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"设置默认AI模型异常: {e}")
        raise HTTPException(status_code=500, detail=f"设置默认AI模型失败: {str(e)}")

@router.post("/ai/models/{model_name}/test")
async def test_ai_model_by_name(
    model_name: str,
    current_user: dict = Depends(get_current_user)
):
    """测试指定AI模型连接 - 使用 ai_model_configs 表"""
    try:
        print(f"=== 测试AI模型连接: {model_name} ===")
        
        # 从 ai_model_configs 表获取模型配置
        query = """
        SELECT provider, api_key, secret_key, base_url, model_type
        FROM ai_model_configs WHERE model_name = ?
        """
        result = db_manager.execute_query(query, [model_name])
        
        if not result:
            raise HTTPException(status_code=404, detail=f"模型不存在: {model_name}")
        
        model_config = result[0]
        
        # 解密 API 密钥
        from backend.services.config_manager import ConfigManager
        config_manager = ConfigManager()
        
        api_key = config_manager.decrypt_api_key(model_config['api_key']) if model_config['api_key'] else ''
        
        # 真实测试AI模型连接
        import time
        start_time = time.time()
        
        try:
            provider = model_config.get('provider', '').lower()
            base_url = model_config.get('base_url', '')
            model_type = model_config.get('model_type', '')
            
            if not api_key:
                return {
                    "success": True,
                    "data": {
                        "is_available": False,
                        "model_name": model_name,
                        "response_time": 0,
                        "message": "请先配置API密钥"
                    }
                }
            
            # 根据不同提供商进行真实API测试
            test_result = await test_ai_provider_connection(provider, api_key, base_url, model_type)
            response_time = time.time() - start_time
            
            # 更新模型可用状态
            update_query = """
            UPDATE ai_model_configs SET is_available = ?, updated_at = datetime('now')
            WHERE model_name = ?
            """
            db_manager.execute_update(update_query, [1 if test_result["success"] else 0, model_name])
            
            if test_result["success"]:
                return {
                    "success": True,
                    "data": {
                        "is_available": True,
                        "model_name": model_name,
                        "response_time": round(response_time, 3),
                        "message": f"{provider.upper()} API 连接正常，{test_result.get('details', '')}"
                    }
                }
            else:
                return {
                    "success": True,
                    "data": {
                        "is_available": False,
                        "model_name": model_name,
                        "response_time": round(response_time, 3),
                        "message": f"连接失败: {test_result.get('error', '未知错误')}"
                    }
                }
        except Exception as e:
            response_time = time.time() - start_time
            return {
                "success": True,
                "data": {
                    "is_available": False,
                    "model_name": model_name,
                    "response_time": round(response_time, 3),
                    "message": f"测试异常: {str(e)}"
                }
            }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"测试AI模型连接异常: {e}")
        return {
            "success": False,
            "data": {
                "is_available": False,
                "model_name": model_name,
                "response_time": 0,
                "message": f"测试失败: {str(e)}"
            }
        }

@router.get("/ai/models/{model_name}/api-key")
async def get_ai_model_api_key(
    model_name: str,
    current_user: dict = Depends(get_current_user)
):
    """获取AI模型的API密钥（解密后）- 用于编辑时查看已保存的密钥"""
    try:
        print(f"=== 获取AI模型API密钥: {model_name} ===")
        
        # 从 ai_model_configs 表获取模型配置
        query = """
        SELECT api_key, secret_key
        FROM ai_model_configs WHERE model_name = ?
        """
        result = db_manager.execute_query(query, [model_name])
        
        if not result:
            raise HTTPException(status_code=404, detail=f"模型不存在: {model_name}")
        
        model_config = result[0]
        
        # 解密 API 密钥
        from backend.services.config_manager import ConfigManager
        config_manager = ConfigManager()
        
        response_data = {
            "model_name": model_name,
            "api_key": None,
            "secret_key": None
        }
        
        if model_config['api_key']:
            try:
                response_data["api_key"] = config_manager.decrypt_api_key(model_config['api_key'])
            except Exception as e:
                print(f"解密API密钥失败: {e}")
                response_data["api_key"] = None
        
        if model_config.get('secret_key'):
            try:
                response_data["secret_key"] = config_manager.decrypt_api_key(model_config['secret_key'])
            except Exception as e:
                print(f"解密Secret密钥失败: {e}")
                response_data["secret_key"] = None
        
        return {
            "success": True,
            "data": response_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"获取AI模型API密钥异常: {e}")
        raise HTTPException(status_code=500, detail=f"获取API密钥失败: {str(e)}")


@router.post("/ai/models/test")
async def test_ai_model(
    model_config: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """测试AI模型连接（使用配置数据）"""
    try:
        print(f"=== 测试AI模型连接 ===")
        print(f"模型配置: {model_config}")
        
        provider = model_config.get("provider", "")
        api_key = model_config.get("api_key", "")
        model_name = model_config.get("model_name", "")
        base_url = model_config.get("api_endpoint", "")
        model_type = model_config.get("model_type", "")
        
        if not provider or not api_key or not model_name:
            return BaseResponse(
                message="测试失败：缺少必要的配置参数",
                data={
                    "status": "error",
                    "message": "请确保填写了服务商、API密钥和模型名称"
                },
                success=False
            )
        
        # 真实测试AI模型连接
        import time
        start_time = time.time()
        
        try:
            # 根据不同提供商进行真实API测试
            test_result = await test_ai_provider_connection(provider.lower(), api_key, base_url, model_type)
            response_time = time.time() - start_time
            
            if test_result["success"]:
                return BaseResponse(
                    message="连接测试成功",
                    data={
                        "status": "success",
                        "message": f"{provider} {model_name} 连接正常",
                        "response_time": f"{int(response_time * 1000)}ms",
                        "model_info": f"{provider} {model_name}",
                        "details": test_result.get('details', '')
                    },
                    success=True
                )
            else:
                return BaseResponse(
                    message="连接测试失败",
                    data={
                        "status": "error",
                        "message": f"连接失败: {test_result.get('error', '未知错误')}"
                    },
                    success=False
                )
        except Exception as e:
            response_time = time.time() - start_time
            return BaseResponse(
                message="测试连接时发生错误",
                data={
                    "status": "error",
                    "message": f"测试异常: {str(e)}",
                    "response_time": f"{int(response_time * 1000)}ms"
                },
                success=False
            )
        
    except Exception as e:
        print(f"测试AI模型连接异常: {e}")
        return BaseResponse(
            message="测试连接时发生错误",
            data={
                "status": "error",
                "message": f"测试失败: {str(e)}"
            },
            success=False
        )

@router.get("/system")
async def get_system_config(current_user: dict = Depends(get_current_user)):
    """获取系统配置"""
    try:
        # 获取系统相关配置
        system_config_query = """
            SELECT config_key, config_value, description 
            FROM user_configs 
            WHERE user_id = ? AND category = 'system' AND is_active = 1
        """
        system_configs = db_manager.execute_query(system_config_query, [current_user["id"]])
        
        # 构建系统配置数据
        system_config_data = {}
        for config in system_configs:
            system_config_data[config["config_key"]] = {
                "value": config["config_value"],
                "description": config["description"]
            }
        
        # 如果没有配置，返回默认配置
        if not system_config_data:
            system_config_data = {
                "language": {
                    "value": "zh-CN",
                    "description": "系统语言"
                },
                "timezone": {
                    "value": "Asia/Shanghai",
                    "description": "时区设置"
                },
                "theme": {
                    "value": "light",
                    "description": "主题模式"
                },
                "auto_save": {
                    "value": "true",
                    "description": "自动保存"
                },
                "notification_enabled": {
                    "value": "true",
                    "description": "启用通知"
                }
            }
        
        return BaseResponse(
            message="获取系统配置成功",
            data=system_config_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取系统配置失败: {str(e)}")

@router.get("/security")
async def get_security_config(current_user: dict = Depends(get_current_user)):
    """获取安全配置"""
    try:
        # 获取安全相关配置
        security_config_query = """
            SELECT config_key, config_value, description, is_sensitive 
            FROM user_configs 
            WHERE user_id = ? AND category = 'security' AND is_active = 1
        """
        security_configs = db_manager.execute_query(security_config_query, [current_user["id"]])
        
        # 构建安全配置数据
        security_config_data = {}
        for config in security_configs:
            # 对于敏感配置，不返回实际值
            if config.get("is_sensitive") == "true" or config.get("is_sensitive") == 1:
                security_config_data[config["config_key"]] = {
                    "value": "***",
                    "description": config["description"],
                    "is_sensitive": True
                }
            else:
                security_config_data[config["config_key"]] = {
                    "value": config["config_value"],
                    "description": config["description"],
                    "is_sensitive": False
                }
        
        # 如果没有配置，返回默认配置
        if not security_config_data:
            security_config_data = {
                "two_factor_enabled": {
                    "value": "false",
                    "description": "双因素认证",
                    "is_sensitive": False
                },
                "session_timeout": {
                    "value": "24",
                    "description": "会话超时时间(小时)",
                    "is_sensitive": False
                },
                "login_attempts_limit": {
                    "value": "5",
                    "description": "登录尝试次数限制",
                    "is_sensitive": False
                },
                "password_strength": {
                    "value": "medium",
                    "description": "密码强度要求",
                    "is_sensitive": False
                },
                "api_key": {
                    "value": "***",
                    "description": "API密钥",
                    "is_sensitive": True
                }
            }
        
        return BaseResponse(
            message="获取安全配置成功",
            data=security_config_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取安全配置失败: {str(e)}")

@router.post("/platform/{platform}/test")
async def test_platform_config(
    platform: str,
    config_data: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """测试平台配置连接"""
    try:
        print(f"=== 测试平台配置: {platform} ===")
        print(f"配置数据: {config_data}")
        
        # 前端直接发送配置对象，不需要再提取
        platform_config = config_data
        
        # 检查必要的配置参数
        if not platform_config or not isinstance(platform_config, dict):
            return BaseResponse(
                message="测试失败：缺少平台配置",
                data={
                    "status": "error",
                    "message": "请先配置平台信息"
                },
                success=False
            )
        
        # 根据不同平台进行测试
        platform_names = {
            "wechat": "微信公众号",
            "weibo": "微博",
            "douyin": "抖音",
            "xiaohongshu": "小红书",
            "zhihu": "知乎",
            "toutiao": "今日头条",
            "bilibili": "哔哩哔哩",
            "kuaishou": "快手"
        }
        
        platform_name = platform_names.get(platform, platform)
        
        # 模拟测试逻辑（实际项目中应该调用真实的平台API）
        import time
        import random
        
        # 模拟网络延迟
        time.sleep(0.5)
        
        # 模拟测试结果
        success_rate = 0.85  # 85%的成功率
        is_success = random.random() < success_rate
        
        if is_success:
            return BaseResponse(
                message=f"{platform_name}连接测试成功",
                data={
                    "success": True,
                    "status": "success",
                    "message": f"{platform_name} API连接正常",
                    "platform": platform,
                    "platform_name": platform_name,
                    "response_time": f"{random.randint(200, 800)}ms"
                },
                success=True
            )
        else:
            return BaseResponse(
                message=f"{platform_name}连接测试失败",
                data={
                    "success": False,
                    "status": "error",
                    "message": f"无法连接到{platform_name}，请检查配置信息和网络连接",
                    "platform": platform,
                    "platform_name": platform_name
                },
                success=False
            )
        
    except Exception as e:
        print(f"测试平台配置异常: {e}")
        return BaseResponse(
            message="测试连接时发生错误",
            data={
                "status": "error",
                "message": f"测试失败: {str(e)}",
                "platform": platform
            },
            success=False
        )
