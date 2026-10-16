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
