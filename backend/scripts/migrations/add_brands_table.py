#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
迁移脚本：为 brands 表创建数据库结构

用法:
    cd /path/to/autograph.ai/backend
    PYTHONPATH=. python scripts/migrations/add_brands_table.py
"""
import sys
import os

# 添加 backend 目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
try:
    from backend.core.database import engine, SessionLocal
except ImportError:
    from core.database import engine, SessionLocal


def upgrade():
    """创建 brands 表"""
    sql = """
    CREATE TABLE IF NOT EXISTS brands (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name VARCHAR(200) NOT NULL,
        domain VARCHAR(500),
        logo_url VARCHAR(1000),
        description TEXT,
        social_links TEXT,
        is_active BOOLEAN NOT NULL DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    # 创建索引
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_brands_user_id ON brands(user_id);",
        "CREATE INDEX IF NOT EXISTS idx_brands_is_active ON brands(is_active);",
    ]

    with engine.connect() as conn:
        try:
            conn.execute(text(sql))
            for idx_sql in indexes:
                conn.execute(text(idx_sql))
            conn.commit()
            print("✅ brands 表创建成功")
        except Exception as e:
            print(f"❌ 创建失败: {e}")
            raise


def downgrade():
    """删除 brands 表"""
    sql = "DROP TABLE IF EXISTS brands;"
    with engine.connect() as conn:
        try:
            conn.execute(text(sql))
            conn.commit()
            print("✅ brands 表已删除")
        except Exception as e:
            print(f"❌ 删除失败: {e}")
            raise


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--downgrade", action="store_true", help="回滚迁移")
    args = parser.parse_args()

    if args.downgrade:
        downgrade()
    else:
        upgrade()
