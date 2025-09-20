#!/usr/bin/env python3
"""
测试远程PostgreSQL和Redis连接
"""

import os
import sys
import asyncio
import psycopg2
import redis
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def test_postgresql_connection():
    """测试PostgreSQL连接"""
    print("🔍 测试PostgreSQL连接...")
    
    try:
        # 从环境变量获取配置
        host = os.getenv('POSTGRES_HOST')
        port = os.getenv('POSTGRES_PORT')
        database = os.getenv('POSTGRES_DB')
        username = os.getenv('POSTGRES_USER')
        password = os.getenv('POSTGRES_PASSWORD')
        
        print(f"连接信息: {username}@{host}:{port}/{database}")
        
        # 使用psycopg2测试连接
        conn = psycopg2.connect(
            host=host,
            port=port,
            database=database,
            user=username,
            password=password,
            connect_timeout=10
        )
        
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"✅ PostgreSQL连接成功!")
        print(f"   版本: {version[0]}")
        
        # 测试数据库权限
        cursor.execute("SELECT current_user, current_database();")
        user_info = cursor.fetchone()
        print(f"   当前用户: {user_info[0]}")
        print(f"   当前数据库: {user_info[1]}")
        
        # 检查现有表
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        tables = cursor.fetchall()
        if tables:
            print(f"   现有表: {[table[0] for table in tables]}")
        else:
            print("   数据库中暂无表")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ PostgreSQL连接失败: {e}")
        return False

def test_redis_connection():
    """测试Redis连接"""
    print("\n🔍 测试Redis连接...")
    
    try:
        # 从环境变量获取配置
        host = os.getenv('REDIS_HOST')
        port = int(os.getenv('REDIS_PORT', 6379))
        password = os.getenv('REDIS_PASSWORD')
        db = int(os.getenv('REDIS_DB', 8))
        
        print(f"连接信息: {host}:{port}/db{db}")
        
        # 创建Redis连接
        r = redis.Redis(
            host=host,
            port=port,
            password=password,
            db=db,
            decode_responses=True,
            socket_timeout=10,
            socket_connect_timeout=10
        )
        
        # 测试连接
        r.ping()
        print("✅ Redis连接成功!")
        
        # 获取Redis信息
        info = r.info()
        print(f"   Redis版本: {info.get('redis_version')}")
        print(f"   内存使用: {info.get('used_memory_human')}")
        
        # 测试读写
        test_key = "test_connection"
        r.set(test_key, "Hello from Autograph.ai", ex=60)
        value = r.get(test_key)
        print(f"   读写测试: {value}")
        r.delete(test_key)
        
        return True
        
    except Exception as e:
        print(f"❌ Redis连接失败: {e}")
        return False

def test_sqlalchemy_connection():
    """测试SQLAlchemy连接"""
    print("\n🔍 测试SQLAlchemy连接...")
    
    try:
        database_url = os.getenv('DATABASE_URL')
        print(f"连接字符串: {database_url.replace(os.getenv('POSTGRES_PASSWORD'), '***')}")
        
        # 创建引擎
        engine = create_engine(
            database_url,
            echo=False,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
            pool_recycle=3600
        )
        
        # 测试连接
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test"))
            test_value = result.fetchone()[0]
            print(f"✅ SQLAlchemy连接成功! 测试查询结果: {test_value}")
            
        return True
        
    except Exception as e:
        print(f"❌ SQLAlchemy连接失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 开始测试远程数据库连接...\n")
    
    # 检查环境变量
    required_vars = [
        'POSTGRES_HOST', 'POSTGRES_PORT', 'POSTGRES_DB', 
        'POSTGRES_USER', 'POSTGRES_PASSWORD',
        'REDIS_HOST', 'REDIS_PORT', 'REDIS_PASSWORD', 'REDIS_DB'
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        print(f"❌ 缺少环境变量: {missing_vars}")
        return False
    
    # 执行测试
    results = []
    results.append(test_postgresql_connection())
    results.append(test_redis_connection())
    results.append(test_sqlalchemy_connection())
    
    # 总结
    print(f"\n📊 测试结果总结:")
    print(f"   PostgreSQL: {'✅ 成功' if results[0] else '❌ 失败'}")
    print(f"   Redis: {'✅ 成功' if results[1] else '❌ 失败'}")
    print(f"   SQLAlchemy: {'✅ 成功' if results[2] else '❌ 失败'}")
    
    if all(results):
        print("\n🎉 所有连接测试通过! 可以开始部署数据库脚本。")
        return True
    else:
        print("\n⚠️  部分连接测试失败，请检查配置和网络连接。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)