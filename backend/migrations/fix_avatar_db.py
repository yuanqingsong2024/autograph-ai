#!/usr/bin/env python3
"""
修复头像数据库问题
"""

import sqlite3
from pathlib import Path

# 使用正确的数据库
db_path = 'database/autograph_ai.db'

print(f"连接数据库: {db_path}")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 1. 检查users表结构
print("\n【步骤 1】检查users表结构")
print("-" * 60)
cursor.execute("PRAGMA table_info(users)")
columns = cursor.fetchall()
print("users表的列:")
for col in columns:
    print(f"  {col[1]} ({col[2]})")

# 2. 检查是否有admin用户
print("\n【步骤 2】检查admin用户")
print("-" * 60)
cursor.execute("SELECT * FROM users WHERE username = 'admin'")
admin_user = cursor.fetchone()

if admin_user:
    print("找到admin用户:")
    print(f"  数据: {admin_user}")
else:
    print("❌ 没有找到admin用户")
    print("需要先创建admin用户或从其他数据库迁移")

# 3. 检查头像文件
print("\n【步骤 3】检查头像文件")
print("-" * 60)
avatar_dir = Path("backend/storage/avatars")
if avatar_dir.exists():
    avatar_files = list(avatar_dir.glob("*.jpg"))
    if avatar_files:
        print(f"找到 {len(avatar_files)} 个头像文件:")
        for file in avatar_files:
            print(f"  - {file.name} ({file.stat().st_size} bytes)")
    else:
        print("❌ 没有找到头像文件")
else:
    print("❌ 头像目录不存在")

# 4. 如果有头像文件但数据库中没有记录,提供修复建议
print("\n【步骤 4】修复建议")
print("-" * 60)

if not admin_user:
    print("""
需要执行以下操作之一:

选项1: 从 autograph.db 迁移用户数据
  python migrate_users.py

选项2: 重新创建admin用户并上传头像
  1. 访问系统注册页面
  2. 创建admin用户
  3. 登录后上传头像

选项3: 手动在数据库中创建用户记录
  (需要密码哈希)
    """)
else:
    # 检查avatar_url字段
    cursor.execute("SELECT id, username, avatar_url FROM users WHERE username = 'admin'")
    user_data = cursor.fetchone()
    if user_data[2] is None:
        print("""
admin用户存在但没有头像URL!

修复方法:
1. 登录系统
2. 进入个人资料页面
3. 上传头像

或者手动更新数据库:
  UPDATE users SET avatar_url = '/api/storage/avatars/1_xxxxx.jpg' WHERE id = 1;
        """)
    else:
        print(f"✅ admin用户有头像URL: {user_data[2]}")

conn.close()
