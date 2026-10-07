#!/usr/bin/env python
"""创建 brands 表迁移脚本"""
from sqlalchemy import create_engine, text

db_path = 'autograph.db'
engine = create_engine(f'sqlite:///{db_path}')

sql = """
CREATE TABLE IF NOT EXISTS brands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name VARCHAR(200) NOT NULL,
    domain VARCHAR(500),
    logo_url VARCHAR(1000),
    description TEXT,
    social_links TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_brands_user_id ON brands(user_id);
CREATE INDEX IF NOT EXISTS idx_brands_is_active ON brands(is_active);
"""

with engine.connect() as conn:
    for s in sql.strip().split(';'):
        if s.strip():
            conn.execute(text(s))
    conn.commit()

print("brands 表创建成功")
