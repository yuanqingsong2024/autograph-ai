#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SQLite数据库连接和操作

提供SQLite数据库的连接和基本操作功能
"""

import sqlite3
import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# 导入统一数据库配置
from backend.core.database_config import db_manager, get_database_info

import logging
logger = logging.getLogger(__name__)

class SQLiteDatabase:
    """SQLite数据库操作类"""
    
    def __init__(self, db_path: str = None):
        # 使用统一配置管理器
        self.db_manager = db_manager
        self.db_path = db_path or self.db_manager.sqlite_path
        
    def get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 使结果可以通过列名访问
        return conn
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """执行查询并返回结果"""
        # 使用统一数据库管理器
        return self.db_manager.execute_query(query, params)
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """执行更新操作并返回影响的行数"""
        # 使用统一数据库管理器
        return self.db_manager.execute_update(query, params)

# 全局数据库实例
db = SQLiteDatabase()

def get_user_platform_configs(user_id: int) -> Dict[str, Any]:
    """获取用户的平台配置"""
    try:
        query = """
            SELECT config_key, config_value, updated_at 
            FROM user_configs 
            WHERE user_id = ? AND config_key LIKE 'platform.%'
            ORDER BY config_key
        """
        
        configs = db.execute_query(query, (user_id,))
        
        # 构建配置对象
        platform_configs = {}
        
        # 支持的平台信息
        supported_platforms = {
            "wechat": {"name": "微信公众号", "color": "#07C160"},
            "weibo": {"name": "新浪微博", "color": "#E6162D"},
            "zhihu": {"name": "知乎", "color": "#0084FF"},
            "toutiao": {"name": "今日头条", "color": "#FF6B35"},
            "xiaohongshu": {"name": "小红书", "color": "#FF2442"},
            "douyin": {"name": "抖音", "color": "#000000"},
            "bilibili": {"name": "哔哩哔哩", "color": "#00A1D6"},
            "kuaishou": {"name": "快手", "color": "#FF6600"}
        }
        
        # 初始化所有支持的平台
        for platform_key, platform_info in supported_platforms.items():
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
        
        # 生成配置摘要
        total = len(platform_configs)
        enabled = sum(1 for config in platform_configs.values() if config["enabled"])
        configured = sum(1 for config in platform_configs.values() if config["configured"])
        
        summary = {
            "total_platforms": total,
            "enabled_platforms": enabled,
            "configured_platforms": configured,
            "unconfigured_platforms": total - configured,
            "enabled_percentage": round((enabled / total) * 100, 1) if total > 0 else 0
        }
        
        return {
            "platforms": platform_configs,
            "summary": summary
        }
        
    except Exception as e:
        logger.error(f"获取用户平台配置失败: {e}")
        return {"platforms": {}, "summary": {}}

def get_generated_content(user_id: int = 1, limit: int = 50) -> List[Dict]:
    """获取生成的内容"""
    try:
        query = """
            SELECT id, title, content, content_type, word_count, status, tags, created_at, updated_at
            FROM generated_contents 
            WHERE user_id = ?
            ORDER BY created_at DESC 
            LIMIT ?
        """
        
        contents = db.execute_query(query, (user_id, limit))
        
        # 处理数据格式
        for content in contents:
            # 确保created_at字段存在
            if 'created_at' not in content:
                content['created_at'] = datetime.now().isoformat()
            
            # 确保word_count字段存在
            if 'word_count' not in content or content['word_count'] is None:
                content['word_count'] = len(content.get('content', ''))
        
        return contents
        
    except Exception as e:
        logger.error(f"获取生成内容失败: {e}")
        return []

def save_publish_record(content_id: int, platform: str, platform_post_id: str = '', 
                       status: str = 'pending', response_data: str = None, 
                       error_message: str = None, user_id: int = 1) -> bool:
    """保存发布记录"""
    try:
        # 获取内容标题
        content_query = "SELECT title FROM generated_contents WHERE id = ?"
        content_result = db.execute_query(content_query, (content_id,))
        title = content_result[0]['title'] if content_result else '未知标题'
        
        query = """
            INSERT INTO publish_records 
            (user_id, content_id, platform, platform_post_id, title, status, response_data, error_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        db.execute_update(query, (
            user_id, content_id, platform, platform_post_id, 
            title, status, response_data, error_message
        ))
        
        return True
        
    except Exception as e:
        logger.error(f"保存发布记录失败: {e}")
        return False

def get_publish_records(user_id: int = 1, limit: int = 50) -> List[Dict]:
    """获取发布记录"""
    try:
        query = """
            SELECT id, content_id, platform, platform_post_id, title, status, 
                   published_at, error_message, created_at
            FROM publish_records 
            WHERE user_id = ?
            ORDER BY published_at DESC 
            LIMIT ?
        """
        
        records = db.execute_query(query, (user_id, limit))
        return records
        
    except Exception as e:
        logger.error(f"获取发布记录失败: {e}")
        return []

def test_database_connection():
    """测试数据库连接"""
    try:
        # 测试基本查询
        result = db.execute_query("SELECT COUNT(*) as count FROM user_configs")
        config_count = result[0]['count'] if result else 0
        
        result = db.execute_query("SELECT COUNT(*) as count FROM generated_contents")
        content_count = result[0]['count'] if result else 0
        
        logger.info(f"✅ 数据库连接成功")
        logger.info(f"📊 配置数量: {config_count}")
        logger.info(f"📊 内容数量: {content_count}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 数据库连接失败: {e}")
        return False

if __name__ == "__main__":
    # 测试数据库功能
    logger.info("🧪 测试SQLite数据库功能...")
    
    if test_database_connection():
        logger.info("\n📊 测试平台配置查询...")
        configs = get_user_platform_configs(1)
        logger.info(f"平台配置摘要: {configs['summary']}")
        
        logger.info("\n📝 测试内容查询...")
        contents = get_generated_content(1, 3)
        logger.info(f"找到 {len(contents)} 篇内容")
        
        logger.info("\n📚 测试发布记录查询...")
        records = get_publish_records(1, 5)
        logger.info(f"找到 {len(records)} 条发布记录")
        
        logger.info("\n🎉 所有测试通过!")
    else:
        logger.error("\n❌ 数据库测试失败")
