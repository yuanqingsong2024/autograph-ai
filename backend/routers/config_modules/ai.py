"""
AI配置模块
包含AI模型管理和连接测试逻辑
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, Optional
import aiohttp
import logging
from datetime import datetime

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()

# =============================================================================
# Helper Functions
# =============================================================================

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

# =============================================================================
# Router Endpoints
# =============================================================================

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
    """获取AI模型列表 - 与 AIModelManager 同源（ai_providers + ai_provider_models）。

    BE-1 A-S3 根因：本端点原先只读旧表 ai_model_configs，而真实生效的模型
    由 AIModelManager 从新架构表 ai_providers（供应商，含 api_key）+
    ai_provider_models（模型）加载。用户在「设置 → AI 模型」按供应商添加后，
    旧表仍为空 → 创作中心「配置统计 AI 模型 0/0」恒为 0，与真实配置数不同源。

    现优先从新架构表读取（与 manager 同源），无数据时回退旧表（向后兼容）。
    provider 目录条目（builtin、api_key 为空）返回 is_configured=False，
    让「目录里有哪些供应商」与「真正配了 key 可用的供应商」可区分，
    而不是一律显示 0。
    """
    try:
        # ── 优先：从新供应商表读取（与 AIModelManager._load_from_database 同源）──
        providers = db_manager.execute_query(
            """
            SELECT id, provider_key, display_name, base_url, is_enabled,
                   (api_key IS NOT NULL AND api_key <> '') AS has_api_key
            FROM ai_providers
            ORDER BY sort_order ASC, id ASC
            """,
            [],
        )
        if providers:
            provider_by_key = {row["provider_key"]: row for row in providers}
            provider_ids = {row["id"] for row in providers}
            # ⛔ 不使用 PG 专有语法 `= ANY(:pids)`：SQLite 无 ANY 函数（实测
            # `no such function: ANY`），会使本地/dev SQLite 环境的 /ai/models 直接 500。
            # 改为一次取全表 + Python 侧按 provider_id 过滤（供应商模型数量很小），
            # 保证 SQLite 与 PostgreSQL 两种方言行为一致。
            models_rows = db_manager.execute_query(
                """
                SELECT id, provider_id, model_id, display_name, is_enabled,
                       is_default, default_temperature, created_at, updated_at
                FROM ai_provider_models
                ORDER BY sort_order ASC, id ASC
                """,
            ) or []
            models_rows = [
                row for row in models_rows if row.get("provider_id") in provider_ids
            ]

            models = []
            default_model = None
            # 先放供应商目录里已配置 key 的模型
            models_by_provider = {}
            for row in models_rows:
                models_by_provider.setdefault(row["provider_id"], []).append(row)
            for prov in providers:
                pmodels = models_by_provider.get(prov["id"], [])
                for m in pmodels:
                    model = {
                        "id": m["id"],
                        "model_name": m["model_id"],
                        "display_name": m["display_name"],
                        "provider": prov["provider_key"],
                        "model_type": m["model_id"],
                        "base_url": prov.get("base_url"),
                        "max_tokens": None,
                        "temperature": m.get("default_temperature"),
                        "cost_per_1k_tokens": None,
                        "is_default": bool(m["is_default"]),
                        "is_enabled": bool(m["is_enabled"]),
                        "is_available": bool(prov["has_api_key"]),
                        "is_configured": bool(prov["has_api_key"]),
                        "total_requests": 0,
                        "total_tokens": 0,
                        "total_cost": 0.0,
                        "last_used_at": None,
                        "created_at": m.get("created_at"),
                        "updated_at": m.get("updated_at"),
                    }
                    models.append(model)
                    if m["is_default"] and not default_model:
                        default_model = m["model_id"]
            # 目录里尚无模型 / 未配 key 的供应商，作为可配置条目暴露（is_enabled 且无 key）
            for prov in providers:
                if prov["provider_key"] == "custom":
                    continue
                if not models_by_provider.get(prov["id"]) and not prov["has_api_key"]:
                    models.append({
                        "id": f"catalog-{prov['provider_key']}",
                        "model_name": prov["provider_key"],
                        "display_name": prov["display_name"],
                        "provider": prov["provider_key"],
                        "model_type": None,
                        "base_url": prov.get("base_url"),
                        "max_tokens": None,
                        "temperature": None,
                        "cost_per_1k_tokens": None,
                        "is_default": False,
                        # 未配 key 的目录条目不算「已启用」：前端 enabled 统计按
                        # is_enabled!==false 过滤，此处给 True 会虚增「已启用」数。
                        "is_enabled": False,
                        "is_available": False,
                        "is_configured": False,
                        "total_requests": 0,
                        "total_tokens": 0,
                        "total_cost": 0.0,
                        "last_used_at": None,
                        "created_at": None,
                        "updated_at": None,
                    })

            configured_total = len([m for m in models if m.get("is_configured")])
            return {
                "success": True,
                "data": {
                    "models": models,
                    "total": configured_total,
                    "catalog_total": len(models),
                    "default_model": default_model,
                }
            }

        # ── 回退：旧 ai_model_configs 表（向后兼容既有单模型配置）──
        result = db_manager.execute_query(
            """
            SELECT id, model_name, display_name, provider, model_type, base_url,
                   max_tokens, temperature, cost_per_1k_tokens, is_default,
                   is_enabled, is_available, total_requests, total_tokens,
                   total_cost, last_used_at, created_at, updated_at
            FROM ai_model_configs
            ORDER BY is_default DESC, created_at ASC
            """,
            [],
        )

        if result:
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
                    "is_configured": True,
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
                    "catalog_total": len(models),
                    "default_model": default_model
                }
            }
        else:
            # 无任何配置
            return {
                "success": True,
                "data": {
                    "models": [],
                    "total": 0,
                    "catalog_total": 0,
                    "default_model": None
                }
            }

    except Exception as e:
        logger.error(f"获取AI模型列表异常: {e}")
        raise HTTPException(status_code=500, detail=f"获取AI模型列表失败: {str(e)}")

@router.post("/ai/models")
async def save_ai_models(
    config_data: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """保存AI模型配置（创建新模型）- 使用 ai_model_configs 表"""
    try:
        logger.info(f"=== 保存AI模型配置 ===")
        logger.info(f"配置数据: {config_data}")
        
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
            UPDATE ai_model_configs SET is_default = FALSE, updated_at = CURRENT_TIMESTAMP
            WHERE is_default = TRUE
            """
            db_manager.execute_update(clear_default_query, [])
        
        # 插入新模型
        insert_query = """
        INSERT INTO ai_model_configs (
            model_name, display_name, provider, api_key, secret_key, base_url,
            model_type, max_tokens, temperature, cost_per_1k_tokens,
            is_default, is_enabled, is_available, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """
        
        db_manager.execute_update(insert_query, [
            model_name, display_name, provider, encrypted_api_key, encrypted_secret_key,
            base_url, model_type, max_tokens, temperature, cost_per_1k_tokens,
            bool(is_default), bool(is_enabled)  # QA R7: PG 布尔列
        ])
        
        return {
            "success": True,
            "message": "AI模型配置保存成功",
            "data": {"model_name": model_name}
        }
        
    except Exception as e:
        logger.error(f"保存AI模型配置异常: {e}")
        raise HTTPException(status_code=500, detail=f"保存AI模型配置失败: {str(e)}")

@router.put("/ai/models/{model_name}")
async def update_ai_model(
    model_name: str,
    config_data: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """更新AI模型配置 - 使用 ai_model_configs 表"""
    try:
        logger.info(f"=== 更新AI模型配置: {model_name} ===")
        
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
            params.append(bool(config_data['is_enabled']))
        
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
            UPDATE ai_model_configs SET is_default = FALSE, updated_at = CURRENT_TIMESTAMP
            WHERE is_default = TRUE
            """
            db_manager.execute_update(clear_default_query, [])
            update_fields.append("is_default = TRUE")
        
        if update_fields:
            update_fields.append("updated_at = CURRENT_TIMESTAMP")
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
        logger.error(f"更新AI模型配置异常: {e}")
        raise HTTPException(status_code=500, detail=f"更新AI模型配置失败: {str(e)}")

@router.delete("/ai/models/{model_name}")
async def delete_ai_model(
    model_name: str,
    current_user: dict = Depends(get_current_user)
):
    """删除AI模型配置 - 使用 ai_model_configs 表"""
    try:
        logger.info(f"=== 删除AI模型配置: {model_name} ===")
        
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
        logger.error(f"删除AI模型配置异常: {e}")
        raise HTTPException(status_code=500, detail=f"删除AI模型配置失败: {str(e)}")
