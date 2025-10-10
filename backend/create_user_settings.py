#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
创建user_settings表
"""

import os
import sys
from sqlalchemy import text
from core.database import get_db

def create_user_settings_table():
    """创建user_settings表"""
    try:
        # 获取数据库连接
        db = next(get_db())
        
        # 创建user_settings表
        sql = """
        -- 创建统一用户配置表
        CREATE TABLE IF NOT EXISTS user_settings (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL,
            setting_type VARCHAR(50) NOT NULL,
            setting_key VARCHAR(100) NOT NULL,
            setting_value TEXT,
            is_encrypted BOOLEAN DEFAULT FALSE,
            is_sensitive BOOLEAN DEFAULT FALSE,
            description TEXT,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, setting_type, setting_key)
        );

        -- 创建索引以提高查询性能
        CREATE INDEX IF NOT EXISTS idx_user_settings_user_id ON user_settings(user_id);
        CREATE INDEX IF NOT EXISTS idx_user_settings_type ON user_settings(setting_type);
        CREATE INDEX IF NOT EXISTS idx_user_settings_key ON user_settings(setting_key);
        CREATE INDEX IF NOT EXISTS idx_user_settings_active ON user_settings(is_active);

        -- 创建触发器更新updated_at字段
        CREATE OR REPLACE FUNCTION update_user_settings_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER update_user_settings_updated_at 
            BEFORE UPDATE ON user_settings 
            FOR EACH ROW EXECUTE FUNCTION update_user_settings_updated_at();
        """
        
        # 执行SQL
        db.execute(text(sql))
        db.commit()
        
        print("✅ user_settings表创建成功！")
        return True
    except Exception as e:
        print(f"❌ 创建user_settings表失败: {e}")
        return False

if __name__ == "__main__":
    create_user_settings_table()