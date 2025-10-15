#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
统一配置API路由
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Union

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from backend.core.database import get_async_db
from middleware.auth_middleware import get_current_user

# 配置日志
logger = logging.getLogger(__name__)

# 创建路由
router = APIRouter()

# 模型定义
class ConfigResponse(BaseModel):
    """配置响应模型"""
    success: bool = True
    message: str = ""
    data: Optional[Dict[str, Any]] = None

class ConfigSaveRequest(BaseModel):
    """配置保存请求模型"""
    config_value: Dict[str, Any] = Field(..., description="配置值")

class ConfigTestRequest(BaseModel):
    """配置测试请求模型"""
    config: Dict[str, Any] = Field(..., description="要测试的配置")

class AIModelConfig(BaseModel):
    """AI模型配置模型"""
    id: str = Field(..., description="模型唯一标识")
    name: str = Field(..., description="模型显示名称")
    provider: str = Field(..., description="AI服务商")
    model_name: str = Field(..., description="模型名称")
    api_key: str = Field(..., description="API密钥")
    api_endpoint: Optional[str] = Field(None, description="API端点")
    max_tokens: int = Field(2000, description="最大令牌数")
    temperature: float = Field(0.7, description="采样温度")
    timeout: int = Field(30, description="超时时间")
    enabled: bool = Field(True, description="是否启用")
    is_default: bool = Field(False, description="是否为默认模型")
    priority: int = Field(1, description="优先级，数字越大优先级越高")
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")

class MultiAIConfig(BaseModel):
    """多AI模型配置"""
    models: List[AIModelConfig] = Field(default_factory=list, description="AI模型列表")
    default_model_id: Optional[str] = Field(None, description="默认模型ID")
    enable_fallback: bool = Field(True, description="启用故障转移")
    fallback_order: List[str] = Field(default_factory=list, description="故障转移顺序")

# API端点
@router.get("/configs/health", response_model=ConfigResponse, tags=["配置管理"])
async def health_check():
    """健康检查"""
    return ConfigResponse(success=True, message="统一配置API正常运行")

@router.get("/configs/{config_type}", response_model=ConfigResponse, tags=["配置管理"])
async def get_config(
    config_type: str = Path(..., description="配置类型"),
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取指定类型的配置"""
    try:
        # 从数据库获取配置
        query = text("""
        SELECT setting_value FROM user_settings 
        WHERE user_id = :user_id AND setting_type = :setting_type
        """)
        result = await db.execute(query, {"user_id": user["id"], "setting_type": config_type})
        config_row = result.fetchone()
        
        if not config_row:
            # 未找到配置时不提示失败，返回空对象
            return ConfigResponse(
                success=True,
                message="",
                data={"config_value": "{}"}
            )
        
        # 返回配置
        return ConfigResponse(
            success=True,
            message=f"获取{config_type}配置成功",
            data={"config_value": config_row[0]}
        )
    except Exception as e:
        logger.error(f"获取{config_type}配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")

@router.get("/configs", response_model=ConfigResponse, tags=["配置管理"])
async def get_all_configs(
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取所有配置"""
    try:
        # 从数据库获取所有配置
        query = text("""
        SELECT setting_type, setting_key, setting_value FROM user_settings 
        WHERE user_id = :user_id
        """)
        result = await db.execute(query, {"user_id": user["id"]})
        config_rows = result.fetchall()

        # 如果没有任何配置，静默返回空对象
        if not config_rows:
            return ConfigResponse(success=True, message="", data={})

        # 组织配置数据
        configs = {}
        for row in config_rows:
            setting_type, setting_key, setting_value = row
            if setting_type not in configs:
                configs[setting_type] = {}
            configs[setting_type][setting_key] = json.loads(setting_value)

        # 返回所有配置
        return ConfigResponse(
            success=True,
            message="获取所有配置成功",
            data=configs
        )
    except Exception as e:
        logger.error(f"获取所有配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取所有配置失败: {str(e)}")

@router.post("/configs/{config_type}", response_model=ConfigResponse, tags=["配置管理"])
async def save_config(
    config_type: str,
    config: Dict[str, Any],
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """保存配置"""
    try:
        # 检查配置是否存在
        query = text("""
        SELECT id FROM user_settings 
        WHERE user_id = :user_id AND setting_type = :setting_type
        """)
        result = await db.execute(query, {"user_id": user["id"], "setting_type": config_type})
        existing_config = result.fetchone()
        
        # 配置值转为JSON字符串
        config_value = json.dumps(config)
        
        if existing_config:
            # 更新现有配置
            update_query = text("""
            UPDATE user_settings 
            SET setting_value = :setting_value, updated_at = :updated_at
            WHERE user_id = :user_id AND setting_type = :setting_type
            """)
            await db.execute(
                update_query, 
                {
                    "setting_value": config_value,
                    "updated_at": datetime.now(),
                    "user_id": user["id"],
                    "setting_type": config_type
                }
            )
        else:
            # 创建新配置
            insert_query = text("""
            INSERT INTO user_settings 
            (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
            VALUES (:user_id, :setting_type, :setting_key, :setting_value, :is_encrypted, :is_sensitive, :created_at, :created_at)
            """)
            await db.execute(
                insert_query,
                {
                    "user_id": user["id"],
                    "setting_type": config_type,
                    "setting_key": "config",
                    "setting_value": config_value,
                    "is_encrypted": False,
                    "is_sensitive": config_type in ["ai", "security"],
                    "created_at": datetime.now()
                }
            )
        
        # 提交事务
        await db.commit()
        
        return ConfigResponse(
            success=True,
            message=f"保存{config_type}配置成功"
        )
    except Exception as e:
        # 回滚事务
        await db.rollback()
        logger.error(f"保存{config_type}配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存配置失败: {str(e)}")

@router.post("/configs/{config_type}/test", response_model=ConfigResponse, tags=["配置管理"])
async def test_config(
    config_type: str,
    config: ConfigTestRequest,
    user = Depends(get_current_user)
):
    """测试配置"""
    try:
        # 根据配置类型执行不同的测试
        if config_type == "ai":
            # 测试AI配置
            test_result = await _test_ai_config(config.config)
            return ConfigResponse(
                success=test_result["status"] != "error",
                message=test_result["message"],
                data=test_result
            )
        elif config_type == "platforms":
            # 测试平台配置
            test_result = await _test_platform_config(config.config)
            return ConfigResponse(
                success=test_result["status"] != "error",
                message=test_result["message"],
                data=test_result
            )
        else:
            return ConfigResponse(
                success=False,
                message=f"不支持测试{config_type}配置"
            )
    except Exception as e:
        logger.error(f"测试{config_type}配置失败: {e}")
        return ConfigResponse(
            success=False,
            message=f"测试配置失败: {str(e)}"
        )


# 多AI模型配置API端点
@router.get("/configs/ai/models", response_model=ConfigResponse, tags=["AI模型管理"])
async def get_ai_models(
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取AI模型配置列表"""
    try:
        # 从数据库获取多AI模型配置
        query = text("""
        SELECT setting_value FROM user_settings 
        WHERE user_id = :user_id AND setting_type = 'ai_models'
        """)
        result = await db.execute(query, {"user_id": user["id"], "setting_type": "ai_models"})
        config_row = result.fetchone()
        
        if not config_row:
            # 返回默认的空配置
            default_config = MultiAIConfig()
            return ConfigResponse(
                success=True,
                message="",
                data=default_config.dict()
            )
        
        # 解析配置
        config_data = json.loads(config_row[0])
        return ConfigResponse(
            success=True,
            message="获取AI模型配置成功",
            data=config_data
        )
    except Exception as e:
        logger.error(f"获取AI模型配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取AI模型配置失败: {str(e)}")

@router.post("/configs/ai/models", response_model=ConfigResponse, tags=["AI模型管理"])
async def save_ai_models(
    config: MultiAIConfig,
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """保存AI模型配置"""
    try:
        # 验证配置
        if config.default_model_id and config.default_model_id not in [m.id for m in config.models]:
            raise HTTPException(status_code=400, detail="默认模型ID不存在于模型列表中")
        
        # 确保只有一个默认模型
        default_count = sum(1 for m in config.models if m.is_default)
        if default_count > 1:
            raise HTTPException(status_code=400, detail="只能设置一个默认模型")
        
        # 检查配置是否存在
        query = text("""
        SELECT id FROM user_settings 
        WHERE user_id = :user_id AND setting_type = 'ai_models'
        """)
        result = await db.execute(query, {"user_id": user["id"], "setting_type": "ai_models"})
        existing_config = result.fetchone()
        
        # 配置值转为JSON字符串
        config_value = json.dumps(config.dict())
        
        if existing_config:
            # 更新现有配置
            update_query = text("""
            UPDATE user_settings 
            SET setting_value = :setting_value, updated_at = :updated_at
            WHERE user_id = :user_id AND setting_type = 'ai_models'
            """)
            await db.execute(
                update_query, 
                {
                    "setting_value": config_value,
                    "updated_at": datetime.now(),
                    "user_id": user["id"],
                    "setting_type": "ai_models"
                }
            )
        else:
            # 创建新配置
            insert_query = text("""
            INSERT INTO user_settings 
            (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
            VALUES (:user_id, :setting_type, :setting_key, :setting_value, :is_encrypted, :is_sensitive, :created_at, :created_at)
            """)
            await db.execute(
                insert_query,
                {
                    "user_id": user["id"],
                    "setting_type": "ai_models",
                    "setting_key": "config",
                    "setting_value": config_value,
                    "is_encrypted": False,
                    "is_sensitive": True,
                    "created_at": datetime.now()
                }
            )
        
        # 提交事务
        await db.commit()
        
        return ConfigResponse(
            success=True,
            message="保存AI模型配置成功"
        )
    except Exception as e:
        # 回滚事务
        await db.rollback()
        logger.error(f"保存AI模型配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存AI模型配置失败: {str(e)}")

@router.post("/configs/ai/models/test", response_model=ConfigResponse, tags=["AI模型管理"])
async def test_ai_model_config(
    model_config: Dict[str, Any],
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """测试AI模型配置（不需要模型ID）"""
    try:
        # 测试模型连接
        test_result = await _test_single_ai_model(model_config)
        
        return ConfigResponse(
            success=test_result["status"] != "error",
            message=test_result["message"],
            data=test_result
        )
    except Exception as e:
        logger.error(f"测试AI模型失败: {e}")
        raise HTTPException(status_code=500, detail=f"测试AI模型失败: {str(e)}")

@router.post("/configs/ai/models/{model_id}/test", response_model=ConfigResponse, tags=["AI模型管理"])
async def test_ai_model(
    model_id: str,
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """测试指定AI模型"""
    try:
        # 获取模型配置
        query = text("""
        SELECT setting_value FROM user_settings 
        WHERE user_id = :user_id AND setting_type = 'ai_models'
        """)
        result = await db.execute(query, {"user_id": user["id"], "setting_type": "ai_models"})
        config_row = result.fetchone()
        
        if not config_row:
            raise HTTPException(status_code=404, detail="未找到AI模型配置")
        
        # 解析配置并找到指定模型
        config_data = json.loads(config_row[0])
        models = config_data.get("models", [])
        target_model = None
        
        for model in models:
            if model.get("id") == model_id:
                target_model = model
                break
        
        if not target_model:
            raise HTTPException(status_code=404, detail=f"未找到模型ID: {model_id}")
        
        # 测试模型连接
        test_result = await _test_single_ai_model(target_model)
        
        return ConfigResponse(
            success=test_result["status"] != "error",
            message=test_result["message"],
            data=test_result
        )
    except Exception as e:
        logger.error(f"测试AI模型失败: {e}")
        raise HTTPException(status_code=500, detail=f"测试AI模型失败: {str(e)}")

async def _test_single_ai_model(model_config: Dict[str, Any]):
    """测试单个AI模型"""
    # 调用config.py中的AI测试函数
    from .config import _test_ai_provider
    
    provider = model_config.get("provider", "openai")
    api_key = model_config.get("api_key", "")
    api_endpoint = model_config.get("api_endpoint", "")
    model_name = model_config.get("model_name", "")
    
    if not api_key:
        return {
            "status": "error",
            "message": "API密钥不能为空",
            "provider": provider,
            "model": model_name
        }
    
    result = await _test_ai_provider(provider, api_key, api_endpoint)
    result["model"] = model_name
    return result

async def _test_ai_config(config: Dict[str, Any]):
    """测试AI配置（兼容旧版本）"""
    # 调用config.py中的AI测试函数
    from .config import _test_ai_provider
    
    provider = config.get("provider", "openai")
    api_key = config.get("apiKey", "")
    api_endpoint = config.get("apiEndpoint", "")
    
    if not api_key:
        return {
            "status": "error",
            "message": "API密钥不能为空",
            "provider": provider
        }
    
    return await _test_ai_provider(provider, api_key, api_endpoint)


async def _test_platform_config(config: Dict[str, Any]):
    """测试平台配置"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    # 获取平台类型
    platform_type = config.get("type", "")
    
    if not platform_type:
        return {
            "status": "error",
            "message": "平台类型不能为空",
            "response_time": f"{time.time() - start_time:.2f}s"
        }
    
    try:
        if platform_type == "wechat":
            return await _test_wechat_config(config)
        elif platform_type == "weibo":
            return await _test_weibo_config(config)
        elif platform_type == "zhihu":
            return await _test_zhihu_config(config)
        else:
            return {
                "status": "error",
                "message": f"不支持的平台类型: {platform_type}",
                "response_time": f"{time.time() - start_time:.2f}s"
            }
    except Exception as e:
        return {
            "status": "error",
            "message": f"平台连接测试失败: {str(e)}",
            "response_time": f"{time.time() - start_time:.2f}s"
        }


async def _test_wechat_config(config: Dict[str, Any]):
    """测试微信配置"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    app_id = config.get("appId", "")
    app_secret = config.get("appSecret", "")
    
    if not app_id or not app_secret:
        return {
            "platform": "wechat",
            "status": "error",
            "message": "微信AppID和AppSecret不能为空",
            "response_time": f"{time.time() - start_time:.2f}s"
        }
    
    # 测试微信API - 获取access_token
    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {
        "grant_type": "client_credential",
        "appid": app_id,
        "secret": app_secret
    }
    
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.get(url, params=params) as response:
                response_time = f"{time.time() - start_time:.2f}s"
                
                if response.status == 200:
                    data = await response.json()
                    
                    if "access_token" in data:
                        return {
                            "platform": "wechat",
                            "status": "success",
                            "message": "微信API连接成功",
                            "response_time": response_time,
                            "access_token_expires": data.get("expires_in", 0)
                        }
                    else:
                        error_code = data.get("errcode", "unknown")
                        error_msg = data.get("errmsg", "未知错误")
                        
                        # 为常见错误码提供更友好的错误消息
                        friendly_message = ""
                        if error_code == 40013:
                            friendly_message = f"AppID无效，请检查您输入的AppID: {app_id}"
                        elif error_code == 40001:
                            friendly_message = f"AppSecret无效，请检查您输入的AppSecret"
                        elif error_code == 40164:
                            friendly_message = "IP地址不在白名单中，请在微信公众平台添加服务器IP"
                        else:
                            friendly_message = f"微信API认证失败 (错误码: {error_code}): {error_msg}"
                        
                        return {
                            "platform": "wechat",
                            "status": "error",
                            "message": friendly_message,
                            "response_time": response_time
                        }
                else:
                    return {
                        "platform": "wechat",
                        "status": "error",
                        "message": f"微信API请求失败 (状态码: {response.status})",
                        "response_time": response_time
                    }
    except Exception as e:
        return {
            "platform": "wechat",
            "status": "error",
            "message": f"微信连接失败: {str(e)}",
            "response_time": f"{time.time() - start_time:.2f}s"
        }


async def _test_weibo_config(config: Dict[str, Any]):
    """测试微博配置"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    app_key = config.get("appKey", "")
    app_secret = config.get("appSecret", "")
    access_token = config.get("accessToken", "")
    
    if not app_key or not app_secret:
        return {
            "platform": "weibo",
            "status": "error",
            "message": "微博App Key和App Secret不能为空",
            "response_time": f"{time.time() - start_time:.2f}s"
        }
    
    # 如果有access_token，测试token有效性
    if access_token:
        url = "https://api.weibo.com/2/account/get_uid.json"
        params = {"access_token": access_token}
        
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                async with session.get(url, params=params) as response:
                    response_time = f"{time.time() - start_time:.2f}s"
                    
                    if response.status == 200:
                        data = await response.json()
                        
                        if "uid" in data:
                            return {
                                "platform": "weibo",
                                "status": "success",
                                "message": f"微博API连接成功，用户ID: {data['uid']}",
                                "response_time": response_time
                            }
                        else:
                            error_code = data.get("error_code", "unknown")
                            error_msg = data.get("error", "未知错误")
                            return {
                                "platform": "weibo",
                                "status": "error",
                                "message": f"微博API认证失败 (错误码: {error_code}): {error_msg}",
                                "response_time": response_time
                            }
                    else:
                        return {
                            "platform": "weibo",
                            "status": "error",
                            "message": f"微博API请求失败 (状态码: {response.status})",
                            "response_time": response_time
                        }
        except Exception as e:
            return {
                "platform": "weibo",
                "status": "error",
                "message": f"微博连接失败: {str(e)}",
                "response_time": f"{time.time() - start_time:.2f}s"
            }
    else:
        # 没有access_token时，只能验证配置格式
        return {
            "platform": "weibo",
            "status": "warning",
            "message": "微博配置格式正确，但需要Access Token进行完整测试",
            "response_time": f"{time.time() - start_time:.2f}s"
        }


async def _test_zhihu_config(config: Dict[str, Any]):
    """测试知乎配置"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    username = config.get("username", "")
    password = config.get("password", "")
    
    if not username or not password:
        return {
            "platform": "zhihu",
            "status": "error",
            "message": "知乎用户名和密码不能为空",
            "response_time": f"{time.time() - start_time:.2f}s"
        }
    
    # 知乎登录验证比较复杂，这里简化处理
    # 实际应用中需要处理验证码、二次验证等
    try:
        # 模拟登录测试
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            # 获取登录页面
            async with session.get("https://www.zhihu.com/signin", headers=headers) as response:
                response_time = f"{time.time() - start_time:.2f}s"
                
                if response.status == 200:
                    return {
                        "platform": "zhihu",
                        "status": "warning",
                        "message": "知乎配置格式正确，但需要完整的登录流程验证（包括验证码处理）",
                        "response_time": response_time
                    }
                else:
                    return {
                        "platform": "zhihu",
                        "status": "error",
                        "message": f"无法访问知乎登录页面 (状态码: {response.status})",
                        "response_time": response_time
                    }
    except Exception as e:
        return {
            "platform": "zhihu",
            "status": "error",
            "message": f"知乎连接失败: {str(e)}",
            "response_time": f"{time.time() - start_time:.2f}s"
        }

@router.delete("/configs/{config_type}/{config_key}", response_model=ConfigResponse, tags=["配置管理"])
async def delete_config(
    config_type: str,
    config_key: str,
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """删除配置"""
    try:
        # 删除配置
        query = text("""
        DELETE FROM user_settings 
        WHERE user_id = :user_id AND setting_type = :setting_type AND setting_key = :setting_key
        """)
        result = await db.execute(
            query, 
            {
                "user_id": user["id"],
                "setting_type": config_type,
                "setting_key": config_key
            }
        )
        
        # 提交事务
        await db.commit()
        
        if result.rowcount == 0:
            return ConfigResponse(
                success=False,
                message=f"未找到要删除的{config_type}配置"
            )
        
        return ConfigResponse(
            success=True,
            message=f"删除{config_type}配置成功"
        )
    except Exception as e:
        # 回滚事务
        await db.rollback()
        logger.error(f"删除{config_type}配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除配置失败: {str(e)}")

@router.post("/configs/backup", response_model=ConfigResponse, tags=["配置管理"])
async def backup_config(
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """备份用户配置"""
    try:
        # 获取用户所有配置
        query = text("""
        SELECT setting_type, setting_key, setting_value FROM user_settings 
        WHERE user_id = :user_id
        """)
        result = await db.execute(query, {"user_id": user["id"]})
        config_rows = await result.fetchall()
        
        # 组织配置数据
        configs = {}
        for row in config_rows:
            setting_type, setting_key, setting_value = row
            if setting_type not in configs:
                configs[setting_type] = {}
            configs[setting_type][setting_key] = json.loads(setting_value)
        
        # 创建备份记录
        backup_id = f"backup_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        backup_data = json.dumps(configs)
        
        insert_query = text("""
        INSERT INTO user_settings 
        (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
        VALUES (:user_id, 'backup', :backup_id, :backup_data, FALSE, TRUE, :created_at, :created_at)
        """)
        await db.execute(
            insert_query,
            {
                "user_id": user["id"],
                "backup_id": backup_id,
                "backup_data": backup_data,
                "created_at": datetime.now()
            }
        )
        
        # 提交事务
        await db.commit()
        
        return ConfigResponse(
            success=True,
            message="配置备份成功",
            data={"backup_id": backup_id}
        )
    except Exception as e:
        # 回滚事务
        await db.rollback()
        logger.error(f"备份配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"备份配置失败: {str(e)}")

@router.post("/configs/restore/{backup_id}", response_model=ConfigResponse, tags=["配置管理"])
async def restore_config(
    backup_id: str,
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """恢复用户配置"""
    try:
        # 获取备份数据
        query = text("""
        SELECT setting_value FROM user_settings 
        WHERE user_id = :user_id AND setting_type = 'backup' AND setting_key = :backup_id
        """)
        result = await db.execute(query, {"user_id": user["id"], "backup_id": backup_id})
        backup_row = result.fetchone()
        
        if not backup_row:
            return ConfigResponse(
                success=False,
                message="未找到备份数据"
            )
        
        # 解析备份数据
        backup_data = json.loads(backup_row[0])
        
        # 开始事务
        transaction = await db.begin()
        
        try:
            # 删除现有配置（除了备份）
            delete_query = text("""
            DELETE FROM user_settings 
            WHERE user_id = :user_id AND setting_type != 'backup'
            """)
            await db.execute(delete_query, {"user_id": user["id"]})
            
            # 恢复配置
            for setting_type, settings in backup_data.items():
                if setting_type == 'backup':
                    continue
                    
                for setting_key, setting_value in settings.items():
                    insert_query = text("""
                    INSERT INTO user_settings 
                    (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
                    VALUES (:user_id, :setting_type, :setting_key, :setting_value, :is_encrypted, :is_sensitive, :created_at, :created_at)
                    """)
                    await db.execute(
                        insert_query,
                        {
                            "user_id": user["id"],
                            "setting_type": setting_type,
                            "setting_key": setting_key,
                            "setting_value": json.dumps(setting_value),
                            "is_encrypted": False,
                            "is_sensitive": setting_type in ["ai", "security"],
                            "created_at": datetime.now()
                        }
                    )
            
            # 提交事务
            await transaction.commit()
            
            return ConfigResponse(
                success=True,
                message="配置恢复成功"
            )
        except Exception as e:
            # 回滚事务
            await transaction.rollback()
            raise e
    except Exception as e:
        logger.error(f"恢复配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"恢复配置失败: {str(e)}")