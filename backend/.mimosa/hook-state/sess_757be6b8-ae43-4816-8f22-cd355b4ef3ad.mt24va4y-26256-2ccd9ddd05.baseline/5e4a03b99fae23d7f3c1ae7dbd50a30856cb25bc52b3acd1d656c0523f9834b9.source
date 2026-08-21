#!/usr/bin/env python3
"""
重置用户密码
"""

import sqlite3
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 连接数据库
db_path = 'database/autograph_ai.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 查看当前用户
cursor.execute("SELECT id, username, email FROM users")
users = cursor.fetchall()

print("当前用户:")
for user in users:
    print(f"  ID: {user[0]}, 用户名: {user[1]}, 邮箱: {user[2]}")

# 重置 yuanqingsong 的密码为 admin123
new_password = "admin123"
password_hash = pwd_context.hash(new_password)

cursor.execute(
    "UPDATE users SET password_hash = ? WHERE username = ?",
    (password_hash, "yuanqingsong")
)

conn.commit()

print(f"\n✅ 已将 yuanqingsong 的密码重置为: {new_password}")

# 验证
cursor.execute("SELECT username, password_hash FROM users WHERE username = 'yuanqingsong'")
user = cursor.fetchone()
if user:
    print(f"\n验证密码哈希:")
    print(f"  用户名: {user[0]}")
    print(f"  密码哈希: {user[1][:50]}...")
    
    # 测试密码
    if pwd_context.verify(new_password, user[1]):
        print(f"  ✅ 密码验证成功!")
    else:
        print(f"  ❌ 密码验证失败!")

conn.close()
