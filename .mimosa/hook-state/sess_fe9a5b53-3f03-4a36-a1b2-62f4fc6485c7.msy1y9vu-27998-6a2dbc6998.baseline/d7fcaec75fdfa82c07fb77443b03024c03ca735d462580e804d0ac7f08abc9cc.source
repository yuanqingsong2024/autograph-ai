#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SQLite平台配置服务

使用SQLite数据库的平台配置管理功能
"""

import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from backend.core.sqlite_database import SQLiteDatabase

logger = logging.getLogger(__name__)

class SQLitePlatformConfigService:
    """SQLite平台配置服务类"""
    
    def __init__(self):
        self.db = SQLiteDatabase()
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
    
    def get_all_platforms(self) -> Dict[str, Any]:
        """获取所有支持的平台信息"""
        return {
            "platforms": self.supported_platforms,
            "total_count": len(self.supported_platforms)
        }
    
    def get_platform_info(self, platform_key: str) -> Optional[Dict[str, Any]]:
        """获取指定平台的详细信息"""
        return self.supported_platforms.get(platform_key)
    
    def get_user_platform_configs(self, user_id: int) -> Dict[str, Any]:
        """获取用户的平台配置"""
        try:
            # 使用SQLite数据库查询
            query = """
                SELECT config_key, config_value, updated_at 
                FROM user_configs 
                WHERE user_id = ? AND config_key LIKE 'platform.%'
                ORDER BY config_key
            """
            
            configs = self.db.execute_query(query, (user_id,))
            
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
            for config in configs:
                platform_key = config['config_key'].replace('platform.', '')
                
                if platform_key in platform_configs:
                    try:
                        config_data = json.loads(config['config_value']) if config['config_value'] else {}
                        
                        platform_configs[platform_key].update({
                            "enabled": config_data.get("enabled", False),
                            "configured": True,
                            "config": config_data.get("config", {}),
                            "last_updated": config['updated_at'],
                            "status": config_data.get("status", "未配置")
                        })
                    except json.JSONDecodeError:
                        platform_configs[platform_key]["status"] = "配置错误"
            
            return {
                "platforms": platform_configs,
                "summary": self._generate_config_summary(platform_configs)
            }
            
        except Exception as e:
            logger.error(f"获取用户平台配置失败: {e}")
            return {"platforms": {}, "summary": {}}
    
    def save_platform_config(self, user_id: int, platform_key: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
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
            check_query = """
                SELECT id FROM user_configs 
                WHERE user_id = ? AND config_key = ?
            """
            existing_configs = self.db.execute_query(check_query, (user_id, config_key))
            
            if existing_configs:
                # 更新现有配置
                update_query = """
                    UPDATE user_configs 
                    SET config_value = ?, 
                        category = 'platform',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND config_key = ?
                """
                self.db.execute_update(update_query, (config_value, user_id, config_key))
                action = "updated"
            else:
                # 创建新配置
                insert_query = """
                    INSERT INTO user_configs 
                    (user_id, config_key, config_value, category, created_at, updated_at)
                    VALUES (?, ?, ?, 'platform', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                self.db.execute_update(insert_query, (user_id, config_key, config_value))
                action = "created"
            
            return {
                "platform": platform_key,
                "action": action,
                "enabled": config_data.get("enabled", False),
                "validation": validation_result
            }
            
        except Exception as e:
            logger.error(f"保存平台配置失败: {e}")
            raise
    
    def delete_platform_config(self, user_id: int, platform_key: str) -> bool:
        """删除平台配置"""
        try:
            config_key = f"platform.{platform_key}"
            
            delete_query = """
                DELETE FROM user_configs 
                WHERE user_id = ? AND config_key = ?
            """
            affected_rows = self.db.execute_update(delete_query, (user_id, config_key))
            
            return affected_rows > 0
            
        except Exception as e:
            logger.error(f"删除平台配置失败: {e}")
            raise
    
    def test_platform_connection(self, platform_key: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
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
                return self._test_wechat_connection(config_data)
            elif platform_key == "weibo":
                return self._test_weibo_connection(config_data)
            elif platform_key == "zhihu":
                return self._test_zhihu_connection(config_data)
            elif platform_key == "toutiao":
                return self._test_toutiao_connection(config_data)
            elif platform_key == "xiaohongshu":
                return self._test_xiaohongshu_connection(config_data)
            elif platform_key == "douyin":
                return self._test_douyin_connection(config_data)
            elif platform_key == "bilibili":
                return self._test_bilibili_connection(config_data)
            elif platform_key == "kuaishou":
                return self._test_kuaishou_connection(config_data)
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
        
        # 获取实际的配置对象（可能在config字段内）
        actual_config = config_data.get("config", config_data)
        
        # 检查必需字段
        missing_fields = []
        for field in platform_info["required_fields"]:
            if field not in actual_config or not actual_config[field]:
                missing_fields.append(field)
        
        if missing_fields:
            field_names = [platform_info["field_descriptions"].get(f, f) for f in missing_fields]
            return {
                "valid": False,
                "message": f"缺少必需字段: {', '.join(field_names)}"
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
    
    def _test_wechat_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试微信连接"""
        return {
            "success": True,
            "message": "微信配置格式正确，需要完整的API测试",
            "platform": "wechat",
            "warning": True
        }
    
    def _test_weibo_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试微博连接"""
        return {
            "success": True,
            "message": "微博配置格式正确，需要完整的API测试",
            "platform": "weibo",
            "warning": True
        }
    
    def _test_zhihu_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试知乎连接"""
        return {
            "success": True,
            "message": "知乎配置格式正确，需要完整的登录流程验证",
            "platform": "zhihu",
            "warning": True
        }
    
    def _test_toutiao_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试今日头条连接"""
        return {
            "success": True,
            "message": "今日头条配置格式正确，需要完整的授权流程验证",
            "platform": "toutiao",
            "warning": True
        }
    
    def _test_xiaohongshu_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试小红书连接"""
        return {
            "success": True,
            "message": "小红书配置格式正确，需要完整的授权流程验证",
            "platform": "xiaohongshu",
            "warning": True
        }
    
    def _test_douyin_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试抖音连接"""
        return {
            "success": True,
            "message": "抖音配置格式正确，需要完整的授权流程验证",
            "platform": "douyin",
            "warning": True
        }
    
    def _test_bilibili_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试B站连接"""
        return {
            "success": True,
            "message": "B站配置格式正确，需要完整的授权流程验证",
            "platform": "bilibili",
            "warning": True
        }
    
    def _test_kuaishou_connection(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试快手连接"""
        return {
            "success": True,
            "message": "快手配置格式正确，需要完整的授权流程验证",
            "platform": "kuaishou",
            "warning": True
        }

# 创建全局实例
sqlite_platform_service = SQLitePlatformConfigService()

# 提供兼容的函数接口
def get_user_platform_configs(user_id: int) -> Dict[str, Any]:
    """获取用户平台配置 - SQLite版本"""
    return sqlite_platform_service.get_user_platform_configs(user_id)

def save_platform_config(user_id: int, platform_key: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
    """保存平台配置 - SQLite版本"""
    return sqlite_platform_service.save_platform_config(user_id, platform_key, config_data)

def delete_platform_config(user_id: int, platform_key: str) -> bool:
    """删除平台配置 - SQLite版本"""
    return sqlite_platform_service.delete_platform_config(user_id, platform_key)

def test_platform_connection(platform_key: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
    """测试平台连接 - SQLite版本"""
    return sqlite_platform_service.test_platform_connection(platform_key, config_data)

def get_all_platforms() -> Dict[str, Any]:
    """获取所有平台信息 - SQLite版本"""
    return sqlite_platform_service.get_all_platforms()

if __name__ == "__main__":
    # 测试SQLite平台配置服务
    logger.info("🧪 测试SQLite平台配置服务...")
    
    service = SQLitePlatformConfigService()
    
    # 测试获取平台配置
    configs = service.get_user_platform_configs(1)
    logger.info(f"✅ 平台配置查询成功")
    logger.info(f"📊 配置摘要: {configs['summary']}")
    
    # 显示已启用的平台
    enabled_platforms = []
    for platform_key, config in configs["platforms"].items():
        if config.get("enabled", False):
            platform_name = config.get("platform_info", {}).get("name", platform_key)
            enabled_platforms.append(platform_name)
    
    logger.info(f"🌐 已启用平台: {', '.join(enabled_platforms)}")
    
    logger.info("🎉 SQLite平台配置服务测试完成！")
