import sqlite3
from pathlib import Path

# 检查多个可能的数据库位置
db_paths = [
    'autograph.db',
    'backend/database.db',
    'backend/autograph.db',
    'data/autograph.db',
    'database/autograph_ai.db'
]

for db_path in db_paths:
    if not Path(db_path).exists():
        continue
        
    print(f"\n{'='*60}")
    print(f"检查数据库: {db_path}")
    print('='*60)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 查看所有表
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    print("数据库中的表:")
    for table in tables:
        print(f"  - {table[0]}")

    # 如果有users表,查看数据
    if any('users' in str(t) for t in tables):
        cursor.execute("SELECT id, username, avatar_url FROM users WHERE username = 'admin'")
        user = cursor.fetchone()
        if user:
            print(f"\nadmin用户信息:")
            print(f"  ID: {user[0]}")
            print(f"  用户名: {user[1]}")
            print(f"  头像URL: {user[2]}")
        else:
            print("\n没有找到admin用户")

    conn.close()
