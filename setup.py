#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Autograph.ai MVP版本快速安装脚本

使用方法:
1. python setup.py install  # 安装依赖
2. python setup.py init     # 初始化项目
3. python setup.py run      # 运行应用
"""

import os
import sys
import subprocess
import sqlite3
from pathlib import Path

def install_dependencies():
    """安装项目依赖"""
    print("🔧 正在安装项目依赖...")
    
    try:
        # 升级pip
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        
        # 安装依赖包
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        
        print("✅ 依赖安装完成！")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ 依赖安装失败: {e}")
        return False

def init_project():
    """初始化项目结构和数据库"""
    print("🏗️ 正在初始化项目...")
    
    # 创建必要的目录
    directories = [
        "pages",
        "utils",
        "config",
        "data",
        "logs",
        "exports"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"📁 创建目录: {directory}")
    
    # 初始化数据库
    init_database()
    
    # 创建配置文件
    create_config_files()
    
    print("✅ 项目初始化完成！")

def init_database():
    """初始化SQLite数据库"""
    print("🗄️ 正在初始化数据库...")
    
    db_path = "data/app.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 创建采集数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS collected_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT,
            platform TEXT,
            url TEXT,
            engagement INTEGER DEFAULT 0,
            keywords TEXT,
            collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # 创建生成内容表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS generated_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            summary TEXT,
            tags TEXT,
            platform TEXT,
            content_type TEXT,
            style TEXT,
            status TEXT DEFAULT 'draft',
            source_data_ids TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # 创建发布记录表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS publish_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content_id INTEGER,
            platform TEXT,
            platform_post_id TEXT,
            status TEXT DEFAULT 'pending',
            publish_time TIMESTAMP,
            response_data TEXT,
            error_message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (content_id) REFERENCES generated_content (id)
        )
        """)
        
        # 创建用户配置表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            config_key TEXT UNIQUE NOT NULL,
            config_value TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # 插入默认配置
        default_configs = [
            ('openai_model', 'gpt-3.5-turbo', 'OpenAI模型名称'),
            ('default_platform', '微信公众号', '默认发布平台'),
            ('default_style', '专业严谨', '默认写作风格'),
            ('max_collect_items', '50', '最大采集数量'),
            ('auto_save_draft', 'true', '自动保存草稿')
        ]
        
        for key, value, desc in default_configs:
            cursor.execute("""
            INSERT OR IGNORE INTO user_config (config_key, config_value, description)
            VALUES (?, ?, ?)
            """, (key, value, desc))
        
        conn.commit()
        conn.close()
        
        print("✅ 数据库初始化完成！")
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")

def create_config_files():
    """创建配置文件"""
    print("⚙️ 正在创建配置文件...")
    
    # 创建.env模板文件
    env_template = """
# OpenAI API配置
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1

# 微信公众号配置
WECHAT_APP_ID=your_wechat_app_id
WECHAT_APP_SECRET=your_wechat_app_secret

# 微博API配置
WEIBO_APP_KEY=your_weibo_app_key
WEIBO_APP_SECRET=your_weibo_app_secret
WEIBO_ACCESS_TOKEN=your_weibo_access_token

# 知乎配置（如果需要）
ZHIHU_USERNAME=your_zhihu_username
ZHIHU_PASSWORD=your_zhihu_password

# 应用配置
APP_DEBUG=true
APP_PORT=8501
APP_HOST=localhost

# 数据库配置
DATABASE_URL=sqlite:///data/app.db

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
"""
    
    with open(".env.template", "w", encoding="utf-8") as f:
        f.write(env_template)
    
    # 如果.env文件不存在，复制模板
    if not os.path.exists(".env"):
        with open(".env", "w", encoding="utf-8") as f:
            f.write(env_template)
        print("📝 已创建 .env 配置文件，请填入您的API密钥")
    
    # 创建应用配置文件
    app_config = """
# Autograph.ai 应用配置

app:
  name: "Autograph.ai MVP"
  version: "1.0.0"
  debug: true
  port: 8501
  host: "localhost"

database:
  type: "sqlite"
  path: "data/app.db"
  backup_interval: 24  # 小时

ai:
  default_model: "gpt-3.5-turbo"
  max_tokens: 2000
  temperature: 0.7
  timeout: 30

collector:
  max_items_per_platform: 50
  request_timeout: 10
  retry_times: 3
  delay_between_requests: 1

publisher:
  auto_publish: false
  publish_delay: 5  # 秒
  max_retry: 3

logging:
  level: "INFO"
  file: "logs/app.log"
  max_size: "10MB"
  backup_count: 5
"""
    
    with open("config/app.yaml", "w", encoding="utf-8") as f:
        f.write(app_config)
    
    print("✅ 配置文件创建完成！")

def run_app():
    """运行Streamlit应用"""
    print("🚀 正在启动应用...")
    
    # 检查是否存在app.py
    if not os.path.exists("app.py"):
        print("❌ 未找到 app.py 文件，请先创建主应用文件")
        return False
    
    # 检查环境变量
    if not os.path.exists(".env"):
        print("⚠️ 未找到 .env 文件，请先配置API密钥")
        print("💡 提示: 复制 .env.template 为 .env 并填入您的配置")
    
    try:
        # 启动Streamlit应用
        subprocess.run(["streamlit", "run", "app.py", "--server.port=8501"])
        
    except KeyboardInterrupt:
        print("\n👋 应用已停止")
    except Exception as e:
        print(f"❌ 应用启动失败: {e}")
        return False
    
    return True

def show_help():
    """显示帮助信息"""
    help_text = """
🤖 Autograph.ai MVP版本 - 快速安装脚本

使用方法:
  python setup.py <command>

可用命令:
  install    安装项目依赖包
  init       初始化项目结构和数据库
  run        运行Streamlit应用
  help       显示此帮助信息

快速开始:
  1. python setup.py install
  2. python setup.py init
  3. 编辑 .env 文件，填入您的API密钥
  4. python setup.py run

注意事项:
  - 请确保已安装Python 3.8+
  - 需要有效的OpenAI API密钥
  - 首次运行前请配置 .env 文件

更多信息请查看 README.md 文件。
"""
    print(help_text)

def main():
    """主函数"""
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == "install":
        install_dependencies()
    elif command == "init":
        init_project()
    elif command == "run":
        run_app()
    elif command == "help":
        show_help()
    elif command == "all":
        # 一键安装和初始化
        print("🚀 开始一键安装和初始化...")
        if install_dependencies():
            init_project()
            print("\n✅ 安装完成！")
            print("💡 下一步: 编辑 .env 文件，然后运行 'python setup.py run'")
    else:
        print(f"❌ 未知命令: {command}")
        show_help()

if __name__ == "__main__":
    main()