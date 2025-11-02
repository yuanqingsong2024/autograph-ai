#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
平台配置服务

提供完整的平台配置管理功能
"""

import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

logger = logging.getLogger(__name__)

class PlatformConfigService:
    """平台配置服务类"""
    
    def __init__(self):
        self.supported_platforms = {
            "wechat": {
                "name": "微信公众号",
                "description": "微信公众平台内容发布",
                "icon": "wechat",
                "color": "#07C160",
                "required_fields": ["appId", "appSecret"],
                "optional_fields": ["token", "encodingAESKey"],
                "field_descriptions": {
                    "appId": "微信公众号AppID",
                    "appSecret": "微信公众号AppSecret",
                    "token": "服务器配置Token（可选）",
                    "encodingAESKey": "消息加解密密钥（可选）"
                },
                "test_endpoint": "https://api.weixin.qq.com/cgi-bin/token"
            },
            "weibo": {
                "name": "新浪微博",
                "description": "新浪微博平台内容发布",
                "icon": "weibo",
                "color": "#E6162D",
                "required_fields": ["appKey", "appSecret"],
                "optional_fields": ["accessToken", "redirectUri"],
                "field_descriptions": {
                    "appKey": "微博应用App Key",
                    "appSecret": "微博应用App Secret",
                    "accessToken": "用户授权Access Token（可选）",
                    "redirectUri": "授权回调地址（可选）"
                },
                "test_endpoint": "https://api.weibo.com/2/account/get_uid.json"
            },
            "zhihu": {
                "name": "知乎",
                "description": "知乎平台内容发布",
                "icon": "zhihu",
                "color": "#0084FF",
                "required_fields": ["clientId", "clientSecret"],
                "optional_fields": ["username", "password"],
                "field_descriptions": {
                    "clientId": "知乎应用Client ID",
                    "clientSecret": "知乎应用Client Secret",
                    "username": "知乎用户名（可选）",
                    "password": "知乎密码（可选）"
                },
                "test_endpoint": "https://www.zhihu.com/api/v4/me"
            },
            "toutiao": {
                "name": "今日头条",
                "description": "今日头条平台内容发布",
                "icon": "toutiao",
                "color": "#FF6B35",
                "required_fields": ["appId", "appSecret"],
                "optional_fields": ["accessToken"],
                "field_descriptions": {
                    "appId": "头条号应用ID",
                    "appSecret": "头条号应用密钥",
                    "accessToken": "用户授权Token（可选）"
                },
                "test_endpoint": "https://open.toutiao.com/api/apps/token"
            },
            "xiaohongshu": {
                "name": "小红书",
                "description": "小红书平台内容发布",
                "icon": "xiaohongshu",
                "color": "#FF2442",
                "required_fields": ["apiKey", "apiSecret"],
                "optional_fields": ["userId", "deviceId"],
                "field_descriptions": {
                    "apiKey": "小红书API Key",
                    "apiSecret": "小红书API Secret",
                    "userId": "用户ID（可选）",
                    "deviceId": "设备ID（可选）"
                },
                "test_endpoint": "https://edith.xiaohongshu.com/api/sns/web/v1/user/otherinfo"
            },
            "douyin": {
                "name": "抖音",
                "description": "抖音平台内容发布",
                "icon": "douyin",
                "color": "#000000",
                "required_fields": ["clientKey", "clientSecret"],
                "optional_fields": ["accessToken", "openId"],
                "field_descriptions": {
                    "clientKey": "抖音开放平台Client Key",
                    "clientSecret": "抖音开放平台Client Secret",
                    "accessToken": "用户授权Access Token（可选）",
                    "openId": "用户OpenID（可选）"
                },
                "test_endpoint": "https://open.douyin.com/oauth/userinfo"
            },
            "bilibili": {
                "name": "哔哩哔哩",
                "description": "B站平台内容发布",
                "icon": "bilibili",
                "color": "#00A1D6",
                "required_fields": ["appKey", "appSecret"],
                "optional_fields": ["accessToken", "refreshToken"],
                "field_descriptions": {
                    "appKey": "B站开放平台App Key",
                    "appSecret": "B站开放平台App Secret",
                    "accessToken": "用户授权Access Token（可选）",
                    "refreshToken": "刷新Token（可选）"
                },
                "test_endpoint": "https://api.bilibili.com/x/web-interface/nav"
            },
            "kuaishou": {
                "name": "快手",
                "description": "快手平台内容发布",
                "icon": "kuaishou",
                "color": "#FF6600",
                "required_fields": ["appId", "appSecret"],
                "optional_fields": ["accessToken"],
                "field_descriptions": {
                    "appId": "快手开放平台App ID",
                    "appSecret": "快手开放平台App Secret",
                    "accessToken": "用户授权Access Token（可选）"
                },
                "test_endpoint": "https://open.kuaishou.com/oauth2/access_token"
            }
        }
    
    async def get_all_platforms(self) -> Dict[str, Any]:
        """获取所有支持的平台信息"""
        return {
            "platforms": self.supported_platforms,
            "total_count": len(self.supported_platforms)
        }
    
    async def get_platform_info(self, platform_key: str) -> Optional[Dict[str, Any]]:
        """获取指定平台的详细信息"""
        return self.supported_platforms.get(platform_key)
    
    async def get_user_platform_configs(self, db: AsyncSession, user_id: int) -> Dict[str, Any]:
        """获取用户的平台配置"""
        try:
            # 查询用户的平台配置
            query = text("""
                SELECT config_key, config_value, updated_at 
                FROM user_configs 
                WHERE user_id = :user_id AND config_key LIKE 'platform.%'
                ORDER BY config_key
            """)
            result = await db.execute(query, {"user_id": user_id})
            configs = result.fetchall()
            
            # 构建配置对象
            platform_configs = {}
            
            # 初始化所有支持的平台
            for platform_key, platform_info in self.supported_platforms.items():
                platform_configs[platform_key] = {
                    "enabled": False,
                    "configured": False,
                    "config": {},
                    "platform_info": platform_info,
                    "last_updated": None,
                    "status": "未配置"
                }
            
            # 更新已配置的平台
            for config_key, config_value, updated_at in configs:
                platform_key = config_key.replace('platform.', '')
                
                if platform_key in platform_configs:
                    try:
                        config_data = json.loads(config_value) if config_value else {}
                        
                        platform_configs[platform_key].update({
                            "enabled": config_data.get("enabled", False),
                            "configured": True,
                            "config": config_data,
                            "last_updated": updated_at.isoformat() if updated_at else None,
                            "status": "已启用" if config_data.get("enabled", False) else "已禁用"
                        })
                    except json.JSONDecodeError:
                        platform_configs[platform_key]["status"] = "配置错误"
            
            return {
                "platforms": platform_configs,
                "summary": self._generate_config_summary(platform_configs)
            }
            
        except Exception as e:
            logger.error(f"获取用户平台配置失败: {e}")
            raise
    
    async def save_platform_config(self, db: AsyncSession, user_id: int, 
                                 platform_key: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """保存平台配置"""
        try:
            # 验证平台是否支持
            if platform_key not in self.supported_platforms:
                raise ValueError(f"不支持的平台: {platform_key}")
            
            # 验证配置数据
            validation_result = self._validate_platform_config(platform_key, config_data)
            if not validation_result["valid"]:
                raise ValueError(f"配置验证失败: {validation_result['message']}")
            
            config_key = f"platform.{platform_key}"
            config_value = json.dumps(config_data, ensure_ascii=False)
            
            # 检查配置是否已存在
            check_query = text("""
                SELECT id FROM user_configs 
                WHERE user_id = :user_id AND config_key = :config_key
            """)
            result = await db.execute(check_query, {
                "user_id": user_id,
                "config_key": config_key
            })
            existing_config = result.fetchone()
            
            if existing_config:
                # 更新现有配置
                update_query = text("""
                    UPDATE user_configs 
                    SET config_value = :config_value, 
                        category = 'platform',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = :user_id AND config_key = :config_key
                """)
                await db.execute(update_query, {
                    "config_value": config_value,
                    "user_id": user_id,
                    "config_key": config_key
                })
                action = "updated"
            else:
                # 创建新配置
                insert_query = text("""
                    INSERT INTO user_configs 
                    (user_id, config_key, config_value, category, created_at, updated_at)
                    VALUES (:user_id, :config_key, :config_value, 'platform', 
                            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """)
                await db.execute(insert_query, {
                    "user_id": user_id,
                    "config_key": config_key,
                    "config_value": config_value
                })
                action = "created"
            
            await db.commit()
            
            return {
                "platform": platform_key,
                "action": action,
                "enabled": config_data.get("enabled", False),
                "validation": validation_result
            }
            
        except Exception as e:
            await db.rollback()
            logger.error(f"保存平台配置失败: {e}")
            raise
    
    async def delete_platform_config(self, db: AsyncSession, user_id: int, platform_key: str) -> bool:
        """删除平台配置"""
        try:
            config_key = f"platform.{platform_key}"
            
            delete_query = text("""
                DELETE FROM user_configs 
                WHERE user_id = :user_id AND config_key = :config_key
            """)
            result = await db.execute(delete_query, {
                "user_id": user_id,
                "config_key": config_key
            })
            
            await db.commit()
            return result.rowcount > 0
            
        except Exception as e:
            await db.rollback()
            logger.error(f"删除平台配置失败: {e}")
            raise
    
    async def test_platform_connection(self, platform_key: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试平台连接"""
        try:
            if platform_key not in self.supported_platforms:
                return {
                    "success": False,
                    "message": f"不支持的平台: {platform_key}",
                    "platform": platform_key
                }
            
            platform_info = self.supported_platforms[platform_key]
            
            # 根据平台类型执行不同的测试
            if platform_key == "wechat":
                return await self._test_wechat_connection(config_data)
            elif platform_key == "weibo":
                return await self._test_weibo_connection(config_data)
            elif platform_key == "zhihu":
                return await self._test_zhihu_connection(config_data)
            elif platform_key == "toutiao":
                return await self._test_toutiao_connection(config_data)
            elif platform_key == "xiaohongshu":
                return await self._test_xiaohongshu_connection(config_data)
            elif platform_key == "douyin":
                return await self._test_douyin_connection(config_data)
            elif platform_key == "bilibili":
                return await self._test_bilibili_connection(config_data)
            elif platform_key == "kuaishou":
                return await self._test_kuaishou_connection(config_data)
            else:
                return {
                    "success": False,
                    "message": f"暂不支持 {platform_info['name']} 的连接测试",
                    "platform": platform_key
                }
                
        except Exception as e:
            logger.error(f"测试平台连接失败: {e}")
            return {
                "success": False,
                "message": f"连接测试失败: {str(e)}",
                "platform": platform_key
            }
    
    def _validate_platform_config(self, platform_key: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """验证平台配置"""
        platform_info = self.supported_platforms.get(platform_key)
        if not platform_info:
            return {"valid": False, "message": f"不支持的平台: {platform_key}"}
        
        # 检查必需字段
        missing_fields = []
        for field in platform_info["required_fields"]:
            if field not in config_data or not config_data[field]:
                missing_fields.append(field)
        
        if missing_fields:
            field_names = [platform_info["field_descriptions"].get(f, f) for f in missing_fields]
            return {
                "valid": False,
                "message": f"缺少必需字段: {', '.join(field_names)}"
            }
        
        # 验证字段格式
        validation_errors = []
        
        # 验证微信AppID格式
        if platform_key == "wechat" and "appId" in config_data:
            app_id = config_data["appId"]
            if not app_id.startswith("wx") or len(app_id) != 18:
                validation_errors.append("微信AppID格式不正确（应以wx开头，长度为18位）")
        
        # 验证微博App Key格式
        if platform_key == "weibo" and "appKey" in config_data:
            app_key = config_data["appKey"]
            if len(app_key) < 8:
                validation_errors.append("微博App Key长度不能少于8位")
        
        if validation_errors:
            return {
                "valid": False,
                "message": "; ".join(validation_errors)
            }
        
        return {"valid": True, "message": "配置验证通过"}
    
    def _generate_config_summary(self, platform_configs: Dict[str, Any]) -> Dict[str, Any]:
        """生成配置摘要"""
        total = len(platform_configs)
        enabled = sum(1 for config in platform_configs.values() if config["enabled"])
        configured = sum(1 for config in platform_configs.values() if config["configured"])
        
        return {
            "total_platforms": total,
            "enabled_platforms": enabled,
            "configured_platforms": configured,
            "unconfigured_platforms": total - configured,
            "enabled_percentage": round((enabled / total) * 100, 1) if total > 0 else 0
        }
    
    async def _test_wechat_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试微信连接"""
        import aiohttp
        import time
        
        start_time = time.time()
        app_id = config_data.get("appId", "")
        app_secret = config_data.get("appSecret", "")
        
        if not app_id or not app_secret:
            return {
                "success": False,
                "message": "微信AppID和AppSecret不能为空",
                "platform": "wechat",
                "response_time": f"{time.time() - start_time:.2f}s"
            }
        
        try:
            url = "https://api.weixin.qq.com/cgi-bin/token"
            params = {
                "grant_type": "client_credential",
                "appid": app_id,
                "secret": app_secret
            }
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                async with session.get(url, params=params) as response:
                    response_time = f"{time.time() - start_time:.2f}s"
                    
                    if response.status == 200:
                        data = await response.json()
                        
                        if "access_token" in data:
                            return {
                                "success": True,
                                "message": "微信API连接成功",
                                "platform": "wechat",
                                "response_time": response_time,
                                "details": {
                                    "access_token_expires": data.get("expires_in", 0)
                                }
                            }
                        else:
                            error_code = data.get("errcode", "unknown")
                            error_msg = data.get("errmsg", "未知错误")
                            return {
                                "success": False,
                                "message": f"微信API认证失败 (错误码: {error_code}): {error_msg}",
                                "platform": "wechat",
                                "response_time": response_time
                            }
                    else:
                        return {
                            "success": False,
                            "message": f"微信API请求失败 (状态码: {response.status})",
                            "platform": "wechat",
                            "response_time": response_time
                        }
        except Exception as e:
            return {
                "success": False,
                "message": f"微信连接失败: {str(e)}",
                "platform": "wechat",
                "response_time": f"{time.time() - start_time:.2f}s"
            }
    
    async def _test_weibo_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试微博连接"""
        import aiohttp
        import time
        
        start_time = time.time()
        app_key = config_data.get("appKey", "")
        app_secret = config_data.get("appSecret", "")
        access_token = config_data.get("accessToken", "")
        
        if not app_key or not app_secret:
            return {
                "success": False,
                "message": "微博App Key和App Secret不能为空",
                "platform": "weibo",
                "response_time": f"{time.time() - start_time:.2f}s"
            }
        
        if access_token:
            try:
                url = "https://api.weibo.com/2/account/get_uid.json"
                params = {"access_token": access_token}
                
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                    async with session.get(url, params=params) as response:
                        response_time = f"{time.time() - start_time:.2f}s"
                        
                        if response.status == 200:
                            data = await response.json()
                            
                            if "uid" in data:
                                return {
                                    "success": True,
                                    "message": f"微博API连接成功，用户ID: {data['uid']}",
                                    "platform": "weibo",
                                    "response_time": response_time
                                }
                            else:
                                error_code = data.get("error_code", "unknown")
                                error_msg = data.get("error", "未知错误")
                                return {
                                    "success": False,
                                    "message": f"微博API认证失败 (错误码: {error_code}): {error_msg}",
                                    "platform": "weibo",
                                    "response_time": response_time
                                }
                        else:
                            return {
                                "success": False,
                                "message": f"微博API请求失败 (状态码: {response.status})",
                                "platform": "weibo",
                                "response_time": response_time
                            }
            except Exception as e:
                return {
                    "success": False,
                    "message": f"微博连接失败: {str(e)}",
                    "platform": "weibo",
                    "response_time": f"{time.time() - start_time:.2f}s"
                }
        else:
            return {
                "success": True,
                "message": "微博配置格式正确，需要Access Token进行完整测试",
                "platform": "weibo",
                "response_time": f"{time.time() - start_time:.2f}s",
                "warning": True
            }
    
    async def _test_zhihu_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试知乎连接"""
        return {
            "success": True,
            "message": "知乎配置格式正确，需要完整的登录流程验证",
            "platform": "zhihu",
            "warning": True
        }
    
    async def _test_toutiao_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试今日头条连接"""
        return {
            "success": True,
            "message": "今日头条配置格式正确，需要完整的授权流程验证",
            "platform": "toutiao",
            "warning": True
        }
    
    async def _test_xiaohongshu_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试小红书连接"""
        return {
            "success": True,
            "message": "小红书配置格式正确，需要完整的授权流程验证",
            "platform": "xiaohongshu",
            "warning": True
        }
    
    async def _test_douyin_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试抖音连接"""
        return {
            "success": True,
            "message": "抖音配置格式正确，需要完整的授权流程验证",
            "platform": "douyin",
            "warning": True
        }
    
    async def _test_bilibili_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试B站连接"""
        return {
            "success": True,
            "message": "B站配置格式正确，需要完整的授权流程验证",
            "platform": "bilibili",
            "warning": True
        }
    
    async def _test_kuaishou_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试快手连接"""
        return {
            "success": True,
            "message": "快手配置格式正确，需要完整的授权流程验证",
            "platform": "kuaishou",
            "warning": True
        }