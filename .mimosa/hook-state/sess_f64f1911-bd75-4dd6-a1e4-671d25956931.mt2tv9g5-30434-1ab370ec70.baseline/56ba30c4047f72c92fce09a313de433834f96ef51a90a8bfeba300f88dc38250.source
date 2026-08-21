#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库管理工具

支持 SQLite 和 PostgreSQL 的统一管理
"""

import os
import sys
import json
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def show_database_status():
    """显示数据库状态"""
    try:
        from database.models.base import load_database_config, get_database_type
        
        database_url = load_database_config()
        db_type = get_database_type()
        environment = os.getenv('ENVIRONMENT', 'development')
        
        print("📊 数据库状态信息")
        print("=" * 50)
        print(f"当前环境: {environment}")
        print(f"数据库类型: {db_type}")
        print(f"连接字符串: {database_url.split('@')[-1] if '@' in database_url else database_url}")
        
        # 检查连接
        try:
            from database.models.base import get_db_session
            session = get_db_session()
            
            # 获取表信息
            from sqlalchemy import text
            if db_type == 'sqlite':
                result = session.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
                tables = [row[0] for row in result.fetchall()]
            elif db_type == 'postgresql':
                result = session.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public'"))
                tables = [row[0] for row in result.fetchall()]
            else:
                tables = []
            
            print(f"数据表数量: {len(tables)}")
            print(f"连接状态: ✅ 正常")
            
            # 显示表统计
            if tables:
                print("\n📋 数据表统计:")
                for table in sorted(tables):
                    try:
                        result = session.execute(text(f"SELECT COUNT(*) FROM {table}"))
                        count = result.fetchone()[0]
                        print(f"  - {table}: {count} 条记录")
                    except:
                        print(f"  - {table}: 无法统计")
            
            session.close()
            
        except Exception as e:
            print(f"连接状态: ❌ 失败 ({e})")
        
    except Exception as e:
        print(f"❌ 获取数据库状态失败: {e}")

def switch_environment(target_env):
    """切换数据库环境"""
    try:
        # 设置环境变量
        os.environ['ENVIRONMENT'] = target_env
        
        # 更新 .env 文件
        env_file = project_root / '.env'
        env_lines = []
        
        if env_file.exists():
            with open(env_file, 'r', encoding='utf-8') as f:
                env_lines = f.readlines()
        
        # 更新或添加 ENVIRONMENT 变量
        found = False
        for i, line in enumerate(env_lines):
            if line.startswith('ENVIRONMENT='):
                env_lines[i] = f'ENVIRONMENT={target_env}\n'
                found = True
                break
        
        if not found:
            env_lines.append(f'ENVIRONMENT={target_env}\n')
        
        # 写回文件
        with open(env_file, 'w', encoding='utf-8') as f:
            f.writelines(env_lines)
        
        print(f"✅ 已切换到 {target_env} 环境")
        
        # 显示新的数据库状态
        show_database_status()
        
    except Exception as e:
        print(f"❌ 切换环境失败: {e}")

def migrate_data(source_env, target_env):
    """在不同环境间迁移数据"""
    print(f"🔄 开始从 {source_env} 迁移数据到 {target_env}")
    
    try:
        # 这里可以实现数据迁移逻辑
        # 1. 从源数据库导出数据
        # 2. 转换数据格式（如果需要）
        # 3. 导入到目标数据库
        
        print("⚠️ 数据迁移功能正在开发中")
        print("💡 建议使用数据库专用工具进行迁移：")
        print("   - SQLite -> PostgreSQL: 使用 pgloader")
        print("   - PostgreSQL -> SQLite: 使用自定义脚本")
        
    except Exception as e:
        print(f"❌ 数据迁移失败: {e}")

def setup_postgresql():
    """设置 PostgreSQL 环境"""
    print("🐘 PostgreSQL 环境设置")
    print("=" * 50)
    
    # 检查配置
    config_file = project_root / 'config' / 'database.json'
    if not config_file.exists():
        print("❌ 数据库配置文件不存在")
        return
    
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    pg_config = config.get('production', {})
    
    print("请确保以下 PostgreSQL 配置正确：")
    print(f"主机: {os.getenv('PG_HOST', 'localhost')}")
    print(f"端口: {os.getenv('PG_PORT', '5432')}")
    print(f"数据库: {os.getenv('PG_DATABASE', 'autograph')}")
    print(f"用户: {os.getenv('PG_USER', 'postgres')}")
    print(f"密码: {'已设置' if os.getenv('PG_PASSWORD') else '未设置'}")
    
    print("\n📝 设置步骤：")
    print("1. 安装 PostgreSQL 服务器")
    print("2. 创建数据库和用户")
    print("3. 配置环境变量（.env 文件）")
    print("4. 运行数据库初始化")
    
    print("\n🔧 示例命令：")
    print("# 创建数据库")
    print("createdb autograph")
    print("# 或使用 SQL")
    print("CREATE DATABASE autograph;")
    print("CREATE USER autograph_user WITH PASSWORD 'your_password';")
    print("GRANT ALL PRIVILEGES ON DATABASE autograph TO autograph_user;")

def optimize_sqlite():
    """优化 SQLite 性能"""
    print("⚡ SQLite 性能优化")
    print("=" * 50)
    
    try:
        import sqlite3
        
        db_path = project_root / 'data' / 'autograph.db'
        if not db_path.exists():
            print("❌ SQLite 数据库文件不存在")
            return
        
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        print("🔧 应用性能优化设置...")
        
        # 性能优化设置
        optimizations = [
            ("PRAGMA journal_mode=WAL", "启用 WAL 模式"),
            ("PRAGMA synchronous=NORMAL", "设置同步模式"),
            ("PRAGMA cache_size=10000", "增加缓存大小"),
            ("PRAGMA temp_store=MEMORY", "内存临时存储"),
            ("PRAGMA mmap_size=268435456", "启用内存映射"),
        ]
        
        for pragma, description in optimizations:
            try:
                cursor.execute(pragma)
                print(f"✅ {description}")
            except Exception as e:
                print(f"❌ {description}: {e}")
        
        # 分析表统计信息
        cursor.execute("ANALYZE")
        print("✅ 更新表统计信息")
        
        conn.commit()
        conn.close()
        
        print("🎉 SQLite 优化完成")
        
    except Exception as e:
        print(f"❌ SQLite 优化失败: {e}")

def backup_database():
    """备份数据库"""
    try:
        from database.scripts.backup_db import main as backup_main
        
        print("💾 开始数据库备份...")
        
        # 调用备份脚本
        import sys
        original_argv = sys.argv
        sys.argv = ['backup_db.py', 'backup']
        
        try:
            backup_main()
        finally:
            sys.argv = original_argv
            
    except Exception as e:
        print(f"❌ 数据库备份失败: {e}")

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='数据库管理工具')
    parser.add_argument('command', choices=[
        'status', 'switch', 'migrate', 'setup-pg', 'optimize-sqlite', 'backup'
    ], help='管理命令')
    parser.add_argument('--env', choices=['development', 'production', 'testing'],
                       help='目标环境')
    parser.add_argument('--source', choices=['development', 'production', 'testing'],
                       help='源环境（用于迁移）')
    
    args = parser.parse_args()
    
    if args.command == 'status':
        show_database_status()
        
    elif args.command == 'switch':
        if not args.env:
            print("❌ 请指定目标环境 --env")
            return
        switch_environment(args.env)
        
    elif args.command == 'migrate':
        if not args.source or not args.env:
            print("❌ 请指定源环境 --source 和目标环境 --env")
            return
        migrate_data(args.source, args.env)
        
    elif args.command == 'setup-pg':
        setup_postgresql()
        
    elif args.command == 'optimize-sqlite':
        optimize_sqlite()
        
    elif args.command == 'backup':
        backup_database()

if __name__ == "__main__":
    main()