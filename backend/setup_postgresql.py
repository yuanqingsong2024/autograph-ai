#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PostgreSQL数据库初始化脚本
用于创建数据库、用户和初始数据
"""

import os
import sys
from pathlib import Path
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import bcrypt

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def create_database_and_user():
    """创建PostgreSQL数据库和用户"""
    try:
        # 从环境变量获取配置
        postgres_host = os.getenv('POSTGRES_HOST', 'localhost')
        postgres_port = int(os.getenv('POSTGRES_PORT', 5432))
        postgres_user = os.getenv('POSTGRES_USER', 'autograph_user')
        postgres_password = os.getenv('POSTGRES_PASSWORD', 'autograph_pass')
        postgres_db = os.getenv('POSTGRES_DB', 'autograph_db')
        
        print(f"🔗 连接到PostgreSQL服务器: {postgres_host}:{postgres_port}")
        
        # 连接到PostgreSQL服务器（使用postgres数据库）
        conn = psycopg2.connect(
            host=postgres_host,
            port=postgres_port,
            user='postgres',  # 需要超级用户权限
            password=input("请输入PostgreSQL超级用户密码: "),
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # 创建用户（如果不存在）
        try:
            cursor.execute(f"""
                CREATE USER {postgres_user} WITH PASSWORD '{postgres_password}'
            """)
            print(f"✅ 已创建用户: {postgres_user}")
        except psycopg2.errors.DuplicateObject:
            print(f"ℹ️ 用户已存在: {postgres_user}")
        
        # 创建数据库（如果不存在）
        try:
            cursor.execute(f"CREATE DATABASE {postgres_db} OWNER {postgres_user}")
            print(f"✅ 已创建数据库: {postgres_db}")
        except psycopg2.errors.DuplicateDatabase:
            print(f"ℹ️ 数据库已存在: {postgres_db}")
        
        # 授予权限
        cursor.execute(f"GRANT ALL PRIVILEGES ON DATABASE {postgres_db} TO {postgres_user}")
        print(f"✅ 已授予权限给用户: {postgres_user}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ 创建数据库和用户失败: {e}")
        return False

def initialize_tables():
    """初始化数据库表结构"""
    try:
        from core.database import Base, engine, SessionLocal
        from core.database import User
        
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        print("✅ 已创建所有数据库表")
        
        # 创建默认用户
        db = SessionLocal()
        try:
            # 检查是否已有用户
            existing_admin = db.query(User).filter(User.username == 'admin').first()
            if not existing_admin:
                # 创建管理员用户
                admin_password = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())
                admin_user = User(
                    username='admin',
                    email='admin@autograph.ai',
                    password_hash=admin_password.decode('utf-8'),
                    full_name='系统管理员',
                    is_admin='true'
                )
                db.add(admin_user)
                print("✅ 已创建管理员用户: admin")
            
            existing_user = db.query(User).filter(User.username == 'user').first()
            if not existing_user:
                # 创建普通用户
                user_password = bcrypt.hashpw('user123'.encode('utf-8'), bcrypt.gensalt())
                normal_user = User(
                    username='user',
                    email='user@autograph.ai',
                    password_hash=user_password.decode('utf-8'),
                    full_name='普通用户',
                    is_admin='false'
                )
                db.add(normal_user)
                print("✅ 已创建普通用户: user")
            
            db.commit()
            
        finally:
            db.close()
        
        return True
        
    except Exception as e:
        print(f"❌ 初始化表结构失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 PostgreSQL数据库初始化开始...")
    
    # 步骤1: 创建数据库和用户
    if not create_database_and_user():
        print("❌ 数据库和用户创建失败，退出")
        return False
    
    # 步骤2: 初始化表结构
    if not initialize_tables():
        print("❌ 表结构初始化失败，退出")
        return False
    
    print("🎉 PostgreSQL数据库初始化完成！")
    print("\n📋 数据库信息:")
    print(f"  - 主机: {os.getenv('POSTGRES_HOST', 'localhost')}")
    print(f"  - 端口: {os.getenv('POSTGRES_PORT', 5432)}")
    print(f"  - 数据库: {os.getenv('POSTGRES_DB', 'autograph_db')}")
    print(f"  - 用户: {os.getenv('POSTGRES_USER', 'autograph_user')}")
    print("\n👤 默认账号:")
    print("  - 管理员: admin / admin123")
    print("  - 普通用户: user / user123")
    
    return True

if __name__ == "__main__":
    main()