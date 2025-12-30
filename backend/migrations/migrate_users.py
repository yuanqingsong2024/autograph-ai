#!/usr/bin/env python3
"""
从 autograph.db 迁移用户数据到 database/autograph_ai.db
"""

import sqlite3
from pathlib import Path

source_db = 'autograph.db'
target_db = 'database/autograph_ai.db'

print(f"从 {source_db} 迁移用户数据到 {target_db}")
print("=" * 60)

# 连接源数据库
source_conn = sqlite3.connect(source_db)
source_cursor = source_conn.cursor()

# 连接目标数据库
target_conn = sqlite3.connect(target_db)
target_cursor = target_conn.cursor()

# 1. 从源数据库获取所有用户
print("\n【步骤 1】从源数据库获取用户")
print("-" * 60)
source_cursor.execute("SELECT * FROM users")
users = source_cursor.fetchall()

# 获取列名
source_cursor.execute("PRAGMA table_info(users)")
source_columns = [col[1] for col in source_cursor.fetchall()]
print(f"源数据库列: {source_columns}")

# 获取目标数据库列名
target_cursor.execute("PRAGMA table_info(users)")
target_columns = [col[1] for col in target_cursor.fetchall()]
print(f"目标数据库列: {target_columns}")

print(f"\n找到 {len(users)} 个用户")

# 2. 迁移用户数据
print("\n【步骤 2】迁移用户数据")
print("-" * 60)

for user in users:
    user_dict = dict(zip(source_columns, user))
    print(f"\n迁移用户: {user_dict.get('username')}")
    
    # 检查用户是否已存在
    target_cursor.execute(
        "SELECT id FROM users WHERE username = ?",
        (user_dict.get('username'),)
    )
    existing = target_cursor.fetchone()
    
    if existing:
        print(f"  ⚠️  用户已存在,跳过")
        continue
    
    # 准备插入数据
    # 只插入目标数据库中存在的列
    insert_columns = []
    insert_values = []
    
    for col in target_columns:
        if col in source_columns:
            insert_columns.append(col)
            insert_values.append(user_dict.get(col))
        elif col == 'is_active':
            insert_columns.append(col)
            insert_values.append('true')
        elif col == 'is_admin':
            insert_columns.append(col)
            # 如果用户名是admin,设置为管理员
            insert_values.append('true' if user_dict.get('username') == 'admin' else 'false')
    
    # 插入用户
    placeholders = ','.join(['?' for _ in insert_columns])
    columns_str = ','.join(insert_columns)
    
    try:
        target_cursor.execute(
            f"INSERT INTO users ({columns_str}) VALUES ({placeholders})",
            insert_values
        )
        print(f"  ✅ 迁移成功")
    except Exception as e:
        print(f"  ❌ 迁移失败: {e}")

# 3. 提交更改
target_conn.commit()

# 4. 验证迁移结果
print("\n【步骤 3】验证迁移结果")
print("-" * 60)
target_cursor.execute("SELECT id, username, email, avatar_url FROM users")
migrated_users = target_cursor.fetchall()

print(f"目标数据库中现有 {len(migrated_users)} 个用户:")
for user in migrated_users:
    print(f"  ID: {user[0]}, 用户名: {user[1]}, 邮箱: {user[2]}, 头像: {user[3]}")

# 关闭连接
source_conn.close()
target_conn.close()

print("\n" + "=" * 60)
print("迁移完成!")
print("=" * 60)
print("""
下一步:
1. 重启后端服务
2. 登录系统 (admin/admin123)
3. 进入个人资料页面
4. 上传头像
""")
