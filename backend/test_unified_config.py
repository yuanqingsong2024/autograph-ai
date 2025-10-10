#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试统一配置系统
"""

import asyncio
import json
import logging
import sys
from datetime import datetime

import asyncpg

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("配置系统测试")

# 数据库连接信息
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "postgres",
    "database": "autograph"
}

async def create_user_settings_table():
    """创建user_settings表"""
    conn = await asyncpg.connect(**DB_CONFIG)
    
    try:
        # 检查user_settings表是否存在
        table_exists = await conn.fetchval(
            "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'user_settings')"
        )
        
        if table_exists:
            logger.info("user_settings表已存在，跳过创建")
            return True
            
        # 创建user_settings表
        await conn.execute("""
        CREATE TABLE IF NOT EXISTS user_settings (
            id SERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            setting_type VARCHAR(50) NOT NULL,
            setting_key VARCHAR(255) NOT NULL,
            setting_value TEXT NOT NULL,
            is_encrypted BOOLEAN DEFAULT FALSE,
            is_sensitive BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        );
        
        CREATE INDEX IF NOT EXISTS idx_user_settings_user_id ON user_settings(user_id);
        CREATE INDEX IF NOT EXISTS idx_user_settings_type ON user_settings(setting_type);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_user_settings_unique ON user_settings(user_id, setting_type, setting_key);
        """)
        
        logger.info("user_settings表创建成功")
        return True
    except Exception as e:
        logger.error(f"创建user_settings表失败: {e}")
        return False
    finally:
        await conn.close()

async def create_test_data():
    """创建测试数据"""
    # 先创建表
    if not await create_user_settings_table():
        return False
        
    conn = await asyncpg.connect(**DB_CONFIG)
    
    try:
        # 检查user_settings表是否存在
        table_exists = await conn.fetchval(
            "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'user_settings')"
        )
        
        if not table_exists:
            logger.error("user_settings表不存在，请先运行迁移脚本")
            return False
        
        # 清理测试数据
        await conn.execute("DELETE FROM user_settings WHERE user_id = 'test_user'")
        
        # 插入测试数据
        test_ai_config = {
            "openai_api_key": "test_key",
            "openai_api_base": "https://api.openai.com/v1",
            "model": "gpt-4"
        }
        
        test_platform_config = {
            "platform_name": "测试平台",
            "platform_url": "https://test.example.com",
            "api_key": "test_platform_key"
        }
        
        # 插入AI配置
        await conn.execute(
            """
            INSERT INTO user_settings 
            (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $7)
            """,
            "test_user", "ai", "config", json.dumps(test_ai_config), False, True, datetime.now()
        )
        
        # 插入平台配置
        await conn.execute(
            """
            INSERT INTO user_settings 
            (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $7)
            """,
            "test_user", "platforms", "config", json.dumps(test_platform_config), False, False, datetime.now()
        )
        
        logger.info("测试数据创建成功")
        return True
    except Exception as e:
        logger.error(f"创建测试数据失败: {e}")
        return False
    finally:
        await conn.close()

async def test_get_config():
    """测试获取配置"""
    conn = await asyncpg.connect(**DB_CONFIG)
    
    try:
        # 获取AI配置
        ai_config = await conn.fetchrow(
            """
            SELECT * FROM user_settings 
            WHERE user_id = $1 AND setting_type = $2
            """,
            "test_user", "ai"
        )
        
        if not ai_config:
            logger.error("获取AI配置失败")
            return False
        
        logger.info(f"获取AI配置成功: {ai_config['setting_value']}")
        
        # 获取平台配置
        platform_config = await conn.fetchrow(
            """
            SELECT * FROM user_settings 
            WHERE user_id = $1 AND setting_type = $2
            """,
            "test_user", "platforms"
        )
        
        if not platform_config:
            logger.error("获取平台配置失败")
            return False
        
        logger.info(f"获取平台配置成功: {platform_config['setting_value']}")
        
        return True
    except Exception as e:
        logger.error(f"测试获取配置失败: {e}")
        return False
    finally:
        await conn.close()

async def test_update_config():
    """测试更新配置"""
    conn = await asyncpg.connect(**DB_CONFIG)
    
    try:
        # 更新AI配置
        updated_ai_config = {
            "openai_api_key": "updated_test_key",
            "openai_api_base": "https://api.openai.com/v1",
            "model": "gpt-4-turbo"
        }
        
        await conn.execute(
            """
            UPDATE user_settings 
            SET setting_value = $1, updated_at = $2
            WHERE user_id = $3 AND setting_type = $4
            """,
            json.dumps(updated_ai_config), datetime.now(), "test_user", "ai"
        )
        
        # 验证更新
        updated_config = await conn.fetchval(
            """
            SELECT setting_value FROM user_settings 
            WHERE user_id = $1 AND setting_type = $2
            """,
            "test_user", "ai"
        )
        
        if json.loads(updated_config)["openai_api_key"] != "updated_test_key":
            logger.error("更新AI配置失败")
            return False
        
        logger.info(f"更新AI配置成功: {updated_config}")
        return True
    except Exception as e:
        logger.error(f"测试更新配置失败: {e}")
        return False
    finally:
        await conn.close()

async def test_delete_config():
    """测试删除配置"""
    conn = await asyncpg.connect(**DB_CONFIG)
    
    try:
        # 删除AI配置
        await conn.execute(
            """
            DELETE FROM user_settings 
            WHERE user_id = $1 AND setting_type = $2
            """,
            "test_user", "ai"
        )
        
        # 验证删除
        ai_config = await conn.fetchval(
            """
            SELECT COUNT(*) FROM user_settings 
            WHERE user_id = $1 AND setting_type = $2
            """,
            "test_user", "ai"
        )
        
        if ai_config != 0:
            logger.error("删除AI配置失败")
            return False
        
        logger.info("删除AI配置成功")
        return True
    except Exception as e:
        logger.error(f"测试删除配置失败: {e}")
        return False
    finally:
        await conn.close()

async def cleanup():
    """清理测试数据"""
    conn = await asyncpg.connect(**DB_CONFIG)
    
    try:
        await conn.execute("DELETE FROM user_settings WHERE user_id = 'test_user'")
        logger.info("清理测试数据成功")
        return True
    except Exception as e:
        logger.error(f"清理测试数据失败: {e}")
        return False
    finally:
        await conn.close()

async def main():
    """主函数"""
    logger.info("开始测试统一配置系统")
    
    # 创建测试数据
    if not await create_test_data():
        return
    
    # 测试获取配置
    if not await test_get_config():
        await cleanup()
        return
    
    # 测试更新配置
    if not await test_update_config():
        await cleanup()
        return
    
    # 测试删除配置
    if not await test_delete_config():
        await cleanup()
        return
    
    # 清理测试数据
    await cleanup()
    
    logger.info("统一配置系统测试完成，所有测试通过")

if __name__ == "__main__":
    asyncio.run(main())