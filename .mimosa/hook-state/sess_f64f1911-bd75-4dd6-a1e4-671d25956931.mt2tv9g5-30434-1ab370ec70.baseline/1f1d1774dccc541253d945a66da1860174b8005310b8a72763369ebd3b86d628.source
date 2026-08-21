#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
创建SQLite数据库

为了解决PostgreSQL连接问题，创建一个本地SQLite数据库用于开发和演示
"""

import sqlite3
import os
import json
from datetime import datetime
from pathlib import Path

# 项目根目录
project_root = Path(__file__).parent.parent
database_dir = project_root / "database"
database_file = database_dir / "autograph_ai.db"

def create_database():
    """创建SQLite数据库和表"""
    print("🚀 创建SQLite数据库...")
    
    # 确保数据库目录存在
    database_dir.mkdir(exist_ok=True)
    
    # 连接数据库（如果不存在会自动创建）
    conn = sqlite3.connect(database_file)
    cursor = conn.cursor()
    
    try:
        # 创建用户表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(50) UNIQUE NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                is_active BOOLEAN DEFAULT TRUE,
                is_admin BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 创建用户配置表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                config_key VARCHAR(255) NOT NULL,
                config_value TEXT,
                category VARCHAR(100) DEFAULT 'general',
                description TEXT,
                is_encrypted BOOLEAN DEFAULT FALSE,
                is_sensitive BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, config_key),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        
        # 创建用户设置表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                setting_type VARCHAR(100) NOT NULL,
                setting_key VARCHAR(255) NOT NULL,
                setting_value TEXT,
                is_encrypted BOOLEAN DEFAULT FALSE,
                is_sensitive BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, setting_type, setting_key),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        
        # 创建生成内容表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS generated_contents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title VARCHAR(255) NOT NULL,
                content TEXT NOT NULL,
                content_type VARCHAR(50) DEFAULT 'article',
                word_count INTEGER DEFAULT 0,
                status VARCHAR(20) DEFAULT 'draft',
                tags TEXT,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        
        # 创建发布记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS publish_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content_id INTEGER NOT NULL,
                platform VARCHAR(50) NOT NULL,
                platform_post_id VARCHAR(255),
                title VARCHAR(255),
                status VARCHAR(20) DEFAULT 'pending',
                published_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                response_data TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (content_id) REFERENCES generated_contents (id)
            )
        """)
        
        # 创建通知表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title VARCHAR(255) NOT NULL,
                message TEXT NOT NULL,
                type VARCHAR(50) DEFAULT 'info',
                is_read BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        
        # 创建数据收集表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS data_collections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                source VARCHAR(100) NOT NULL,
                data_type VARCHAR(50) NOT NULL,
                raw_data TEXT NOT NULL,
                processed_data TEXT,
                status VARCHAR(20) DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        
        print("✅ 数据库表创建成功")
        
        # 插入示例用户
        cursor.execute("""
            INSERT OR IGNORE INTO users (id, username, email, password_hash, is_admin) 
            VALUES (1, 'admin', 'admin@example.com', 'demo_hash', TRUE)
        """)
        
        # 插入平台配置示例数据
        platform_configs = [
            (1, 'platform.wechat', json.dumps({
                "enabled": True, 
                "configured": True, 
                "status": "已启用", 
                "config": {
                    "appId": "wx1234567890abcdef", 
                    "appSecret": "demo_secret", 
                    "account_name": "AI科技公众号"
                }
            }), 'platform', '微信公众号平台配置'),
            
            (1, 'platform.weibo', json.dumps({
                "enabled": True, 
                "configured": True, 
                "status": "已启用", 
                "config": {
                    "appKey": "12345678", 
                    "appSecret": "demo_secret", 
                    "account_name": "AI科技微博"
                }
            }), 'platform', '新浪微博平台配置'),
            
            (1, 'platform.zhihu', json.dumps({
                "enabled": True, 
                "configured": True, 
                "status": "已启用", 
                "config": {
                    "clientId": "zhihu_client_123", 
                    "clientSecret": "demo_secret", 
                    "account_name": "AI技术专栏"
                }
            }), 'platform', '知乎平台配置'),
            
            (1, 'platform.xiaohongshu', json.dumps({
                "enabled": False, 
                "configured": False, 
                "status": "未配置", 
                "config": {}
            }), 'platform', '小红书平台配置'),
            
            (1, 'platform.toutiao', json.dumps({
                "enabled": False, 
                "configured": False, 
                "status": "未配置", 
                "config": {}
            }), 'platform', '今日头条平台配置'),
            
            (1, 'platform.douyin', json.dumps({
                "enabled": False, 
                "configured": False, 
                "status": "未配置", 
                "config": {}
            }), 'platform', '抖音平台配置')
        ]
        
        cursor.executemany("""
            INSERT OR IGNORE INTO user_configs 
            (user_id, config_key, config_value, category, description) 
            VALUES (?, ?, ?, ?, ?)
        """, platform_configs)
        
        # 插入AI配置示例
        ai_configs = [
            (1, 'ai_provider', '"openai"', 'ai', 'AI服务提供商'),
            (1, 'ai_apiKey', '"demo_api_key"', 'ai', 'AI API密钥'),
            (1, 'ai_apiEndpoint', '"https://api.openai.com/v1"', 'ai', 'AI API端点'),
            (1, 'ai_defaultModel', '"gpt-4"', 'ai', '默认AI模型'),
            (1, 'ai_maxTokens', '4000', 'ai', '最大Token数'),
            (1, 'ai_temperature', '0.7', 'ai', 'AI生成温度参数')
        ]
        
        cursor.executemany("""
            INSERT OR IGNORE INTO user_configs 
            (user_id, config_key, config_value, category, description) 
            VALUES (?, ?, ?, ?, ?)
        """, ai_configs)
        
        # 插入示例生成内容
        sample_contents = [
            (1, 'AI技术发展趋势分析', 
             '人工智能技术正在快速发展，深度学习、机器学习等技术不断突破，为各行各业带来了前所未有的机遇。从自动驾驶到智能医疗，从金融科技到教育创新，AI正在重塑我们的生活方式。然而，随着技术的进步，我们也需要关注AI伦理、数据隐私等重要议题，确保技术发展能够真正造福人类社会。', 
             'article', 250, 'draft', '人工智能,科技,趋势'),
            
            (1, '数字化转型实践指南', 
             '数字化转型已成为企业发展的必然趋势，通过技术创新和业务模式变革，企业可以提升效率、降低成本、增强竞争力。本文将从战略规划、技术选型、组织变革、人才培养等多个维度，为企业数字化转型提供实用的指导建议。', 
             'article', 180, 'draft', '数字化,转型,企业'),
            
            (1, '未来科技展望', 
             '未来科技将呈现多元化发展趋势，量子计算、生物技术、新能源等领域将迎来重大突破。这些技术的融合发展将为人类社会带来前所未有的变革，我们需要积极拥抱变化，做好充分准备。', 
             'article', 120, 'approved', '科技,未来,创新')
        ]
        
        cursor.executemany("""
            INSERT OR IGNORE INTO generated_contents 
            (user_id, title, content, content_type, word_count, status, tags) 
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, sample_contents)
        
        # 提交事务
        conn.commit()
        print("✅ 示例数据插入成功")
        
        # 验证数据
        cursor.execute("SELECT COUNT(*) FROM user_configs WHERE category = 'platform'")
        platform_count = cursor.fetchone()[0]
        print(f"📊 平台配置数量: {platform_count}")
        
        cursor.execute("SELECT COUNT(*) FROM generated_contents")
        content_count = cursor.fetchone()[0]
        print(f"📊 生成内容数量: {content_count}")
        
        print(f"✅ SQLite数据库创建完成: {database_file}")
        return True
        
    except Exception as e:
        print(f"❌ 数据库创建失败: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def test_database():
    """测试数据库连接和查询"""
    print("\n🧪 测试数据库功能...")
    
    try:
        conn = sqlite3.connect(database_file)
        cursor = conn.cursor()
        
        # 测试平台配置查询
        cursor.execute("""
            SELECT config_key, config_value 
            FROM user_configs 
            WHERE user_id = 1 AND config_key LIKE 'platform.%'
            ORDER BY config_key
        """)
        
        configs = cursor.fetchall()
        print(f"📊 找到 {len(configs)} 个平台配置:")
        
        for config_key, config_value in configs:
            try:
                config_data = json.loads(config_value)
                status = config_data.get('status', '未知')
                enabled = config_data.get('enabled', False)
                platform_name = config_key.replace('platform.', '')
                print(f"  - {platform_name}: {status} (启用: {enabled})")
            except:
                print(f"  - {config_key}: 配置格式错误")
        
        # 测试内容查询
        cursor.execute("SELECT title, word_count, status FROM generated_contents LIMIT 3")
        contents = cursor.fetchall()
        print(f"\n📝 示例内容 ({len(contents)} 篇):")
        for title, word_count, status in contents:
            print(f"  - {title} ({word_count}字, {status})")
        
        conn.close()
        print("✅ 数据库功能测试通过!")
        return True
        
    except Exception as e:
        print(f"❌ 数据库测试失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🗄️ SQLite数据库创建工具")
    print("=" * 60)
    
    # 创建数据库
    if create_database():
        # 测试数据库
        if test_database():
            print("\n🎉 SQLite数据库创建和测试完成!")
            print(f"\n📁 数据库文件位置: {database_file}")
            print("\n📝 后续步骤:")
            print("1. 更新应用配置以使用SQLite数据库")
            print("2. 重启Streamlit应用")
            print("3. 测试发布内容页面功能")
        else:
            print("\n⚠️ 数据库创建成功但测试失败")
    else:
        print("\n❌ 数据库创建失败")

if __name__ == "__main__":
    main()