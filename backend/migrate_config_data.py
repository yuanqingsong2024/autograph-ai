#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
配置数据迁移脚本

将现有的配置数据从多个表迁移到统一的user_settings表
"""

import os
import sys
import json
import logging
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../'))

from core.database import (
    get_db, UserConfig, SystemSettings, 
    PlatformSettings, SecuritySettings
)

def migrate_user_config():
    """迁移用户配置数据"""
    logger.info("开始迁移用户配置数据...")
    
    # 获取数据库会话
    db = next(get_db())
    
    try:
        # 查询所有用户配置
        user_configs = db.query(UserConfig).all()
        logger.info(f"找到 {len(user_configs)} 条用户配置记录")
        
        # 迁移计数器
        migrated_count = 0
        
        for config in user_configs:
            # 确定配置类型
            setting_type = "other"
            if config.config_key.startswith("ai_"):
                setting_type = "ai"
            elif config.config_key.startswith("platform_"):
                setting_type = "platform"
            elif config.config_key.startswith("system_"):
                setting_type = "system"
            elif config.config_key.startswith("security_"):
                setting_type = "security"
            
            # 检查是否已存在
            existing = db.execute(text("""
                SELECT id FROM user_settings 
                WHERE user_id = :user_id AND setting_type = :setting_type AND setting_key = :setting_key
            """), {
                "user_id": config.user_id,
                "setting_type": setting_type,
                "setting_key": config.config_key
            }).fetchone()
            
            if existing:
                logger.info(f"配置已存在: {config.config_key}, 跳过")
                continue
            
            # 插入新记录
            db.execute(text("""
                INSERT INTO user_settings 
                (user_id, setting_type, setting_key, setting_value, description, is_active, created_at, updated_at)
                VALUES (:user_id, :setting_type, :setting_key, :setting_value, :description, TRUE, :created_at, :updated_at)
            """), {
                "user_id": config.user_id,
                "setting_type": setting_type,
                "setting_key": config.config_key,
                "setting_value": config.config_value,
                "description": config.description,
                "created_at": config.created_at,
                "updated_at": config.updated_at
            })
            
            migrated_count += 1
        
        # 提交事务
        db.commit()
        logger.info(f"成功迁移 {migrated_count} 条用户配置记录")
        
    except Exception as e:
        db.rollback()
        logger.error(f"迁移用户配置失败: {str(e)}")
        raise
    finally:
        db.close()

def migrate_system_settings():
    """迁移系统设置数据"""
    logger.info("开始迁移系统设置数据...")
    
    # 获取数据库会话
    db = next(get_db())
    
    try:
        # 查询所有系统设置
        system_settings = db.query(SystemSettings).all()
        logger.info(f"找到 {len(system_settings)} 条系统设置记录")
        
        # 获取所有用户ID
        user_ids = [row[0] for row in db.execute(text("SELECT id FROM users")).fetchall()]
        
        if not user_ids:
            logger.warning("未找到任何用户，系统设置迁移将跳过")
            return
        
        # 迁移计数器
        migrated_count = 0
        
        # 为每个用户迁移系统设置
        for user_id in user_ids:
            for setting in system_settings:
                # 检查是否已存在
                existing = db.execute(text("""
                    SELECT id FROM user_settings 
                    WHERE user_id = :user_id AND setting_type = 'system' AND setting_key = :setting_key
                """), {
                    "user_id": user_id,
                    "setting_key": setting.setting_key
                }).fetchone()
                
                if existing:
                    continue
                
                # 插入新记录
                db.execute(text("""
                    INSERT INTO user_settings 
                    (user_id, setting_type, setting_key, setting_value, description, is_active, created_at, updated_at)
                    VALUES (:user_id, 'system', :setting_key, :setting_value, :description, :is_active, :created_at, :updated_at)
                """), {
                    "user_id": user_id,
                    "setting_key": setting.setting_key,
                    "setting_value": setting.setting_value,
                    "description": setting.description,
                    "is_active": setting.is_active,
                    "created_at": setting.created_at,
                    "updated_at": setting.updated_at
                })
                
                migrated_count += 1
        
        # 提交事务
        db.commit()
        logger.info(f"成功迁移 {migrated_count} 条系统设置记录")
        
    except Exception as e:
        db.rollback()
        logger.error(f"迁移系统设置失败: {str(e)}")
        raise
    finally:
        db.close()

def migrate_platform_settings():
    """迁移平台设置数据"""
    logger.info("开始迁移平台设置数据...")
    
    # 获取数据库会话
    db = next(get_db())
    
    try:
        # 查询所有平台设置
        platform_settings = db.query(PlatformSettings).all()
        logger.info(f"找到 {len(platform_settings)} 条平台设置记录")
        
        # 获取所有用户ID
        user_ids = [row[0] for row in db.execute(text("SELECT id FROM users")).fetchall()]
        
        if not user_ids:
            logger.warning("未找到任何用户，平台设置迁移将跳过")
            return
        
        # 迁移计数器
        migrated_count = 0
        
        # 为每个用户迁移平台设置
        for user_id in user_ids:
            for setting in platform_settings:
                # 构建设置键
                setting_key = f"{setting.platform_name}_{setting.setting_key}"
                
                # 检查是否已存在
                existing = db.execute(text("""
                    SELECT id FROM user_settings 
                    WHERE user_id = :user_id AND setting_type = 'platform' AND setting_key = :setting_key
                """), {
                    "user_id": user_id,
                    "setting_key": setting_key
                }).fetchone()
                
                if existing:
                    continue
                
                # 插入新记录
                db.execute(text("""
                    INSERT INTO user_settings 
                    (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, is_active, created_at, updated_at)
                    VALUES (:user_id, 'platform', :setting_key, :setting_value, :is_encrypted, :is_encrypted, :is_active, :created_at, :updated_at)
                """), {
                    "user_id": user_id,
                    "setting_key": setting_key,
                    "setting_value": setting.setting_value,
                    "is_encrypted": setting.is_encrypted,
                    "is_active": setting.is_active,
                    "created_at": setting.created_at,
                    "updated_at": setting.updated_at
                })
                
                migrated_count += 1
        
        # 提交事务
        db.commit()
        logger.info(f"成功迁移 {migrated_count} 条平台设置记录")
        
    except Exception as e:
        db.rollback()
        logger.error(f"迁移平台设置失败: {str(e)}")
        raise
    finally:
        db.close()

def migrate_security_settings():
    """迁移安全设置数据"""
    logger.info("开始迁移安全设置数据...")
    
    # 获取数据库会话
    db = next(get_db())
    
    try:
        # 查询所有安全设置
        security_settings = db.query(SecuritySettings).all()
        logger.info(f"找到 {len(security_settings)} 条安全设置记录")
        
        # 获取所有用户ID
        user_ids = [row[0] for row in db.execute(text("SELECT id FROM users")).fetchall()]
        
        if not user_ids:
            logger.warning("未找到任何用户，安全设置迁移将跳过")
            return
        
        # 迁移计数器
        migrated_count = 0
        
        # 为每个用户迁移安全设置
        for user_id in user_ids:
            for setting in security_settings:
                # 检查是否已存在
                existing = db.execute(text("""
                    SELECT id FROM user_settings 
                    WHERE user_id = :user_id AND setting_type = 'security' AND setting_key = :setting_key
                """), {
                    "user_id": user_id,
                    "setting_key": setting.setting_key
                }).fetchone()
                
                if existing:
                    continue
                
                # 插入新记录
                db.execute(text("""
                    INSERT INTO user_settings 
                    (user_id, setting_type, setting_key, setting_value, is_sensitive, description, is_active, created_at, updated_at)
                    VALUES (:user_id, 'security', :setting_key, :setting_value, :is_sensitive, :description, :is_active, :created_at, :updated_at)
                """), {
                    "user_id": user_id,
                    "setting_key": setting.setting_key,
                    "setting_value": setting.setting_value,
                    "is_sensitive": setting.is_sensitive,
                    "description": setting.description,
                    "is_active": setting.is_active,
                    "created_at": setting.created_at,
                    "updated_at": setting.updated_at
                })
                
                migrated_count += 1
        
        # 提交事务
        db.commit()
        logger.info(f"成功迁移 {migrated_count} 条安全设置记录")
        
    except Exception as e:
        db.rollback()
        logger.error(f"迁移安全设置失败: {str(e)}")
        raise
    finally:
        db.close()

def run_migration():
    """运行所有迁移任务"""
    try:
        logger.info("开始配置数据迁移...")
        
        # 创建统一配置表
        db = next(get_db())
        with open('create_unified_config_tables.sql', 'r', encoding='utf-8') as f:
            sql_script = f.read()
            
        # 执行SQL脚本
        db.execute(text(sql_script))
        db.commit()
        logger.info("统一配置表创建成功")
        
        # 迁移各类配置数据
        migrate_user_config()
        migrate_system_settings()
        migrate_platform_settings()
        migrate_security_settings()
        
        logger.info("配置数据迁移完成")
        
    except Exception as e:
        logger.error(f"迁移过程中发生错误: {str(e)}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    run_migration()