#!/usr/bin/env python3
"""
添加bio列到users表
"""

import sqlite3

db_path = 'database/autograph_ai.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 检查bio列是否存在
cursor.execute("PRAGMA table_info(users)")
columns = [col[1] for col in cursor.fetchall()]

print("当前users表的列:")
for col in columns:
    print(f"  - {col}")

if 'bio' not in columns:
    print("\n添加bio列...")
    cursor.execute("ALTER TABLE users ADD COLUMN bio TEXT")
    conn.commit()
    print("✅ bio列添加成功!")
else:
    print("\n✅ bio列已存在")

# 验证
cursor.execute("PRAGMA table_info(users)")
columns = [col[1] for col in cursor.fetchall()]
print("\n更新后的users表的列:")
for col in columns:
    print(f"  - {col}")

conn.close()
