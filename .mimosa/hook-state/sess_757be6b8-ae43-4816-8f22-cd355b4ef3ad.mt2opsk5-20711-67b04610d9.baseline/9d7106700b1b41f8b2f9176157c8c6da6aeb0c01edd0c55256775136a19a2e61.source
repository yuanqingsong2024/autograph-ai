#!/usr/bin/env python3
"""执行所有数据库迁移"""
import sqlite3
import os

import logging
logger = logging.getLogger(__name__)

def run_migrations():
    db_path = "autograph.db"
    migrations = [
        "../database/migrations/001_initial_schema.sql",
        "../database/migrations/002_content_versions.sql",
        "../database/migrations/003_create_user_configs_table.sql",
        "../database/migrations/004_recommendation_system.sql",
        "../database/migrations/005_optimization_history.sql",
    ]
    
    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        for migration_file in migrations:
            if not os.path.exists(migration_file):
                logger.warning(f"⚠️  迁移文件不存在: {migration_file}")
                continue
                
            logger.info(f"📝 执行迁移: {migration_file}")
            
            try:
                # 读取迁移文件
                with open(migration_file, 'r', encoding='utf-8') as f:
                    migration_sql = f.read()
                
                # 执行迁移
                cursor.executescript(migration_sql)
                conn.commit()
                logger.info(f"✅ 迁移成功: {migration_file}")
                
            except Exception as e:
                logger.error(f"❌ 迁移失败: {migration_file}")
                logger.info(f"   错误: {e}")
                # 继续执行下一个迁移
                conn.rollback()
        
        # 检查关键表
        logger.info("\n📊 检查数据库表:")
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' 
            ORDER BY name
        """)
        tables = cursor.fetchall()
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
            count = cursor.fetchone()[0]
            logger.info(f"  - {table[0]}: {count} 条记录")
        
    except Exception as e:
        logger.error(f"❌ 错误: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    run_migrations()
