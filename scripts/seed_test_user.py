#!/usr/bin/env python3
"""
Autograph AI · 线上测试版 —— 种子数据脚本

用途：在已迁移到 head 的数据库上创建一个可登录的测试账号，
      让线上测试版打开即可登录、查看 AI Visibility 等页面。

设计要点：
  1. 幂等：按 username 查已存在则跳过（不覆盖已有密码）。
  2. 密码用 bcrypt 哈希，与 backend/routers/auth.py 的 hash_password 完全一致
     （bcrypt.hashpw(password, bcrypt.gensalt())），保证登录端点能校验通过。
  3. 凭据从环境变量读取，不写死在代码里：
       SEED_USERNAME / SEED_PASSWORD / SEED_EMAIL
  4. 幂等地确保用户具备 admin 角色（测试版需要看后台页面）。

用法（在 compose 的 backend 容器内执行）：
    SEED_USERNAME=xxx SEED_PASSWORD=yyy python -m scripts.seed_test_user
或（宿主机直连 compose 网络外）：
    DATABASE_URL=postgresql://... python scripts/seed_test_user.py
"""
import os
import sys


def _bootstrap_sys_path() -> None:
    """把仓库根与 backend/ 都放进 sys.path，保证 `from backend...` 可导入。

    与 backend/alembic/env.py 的做法一致（该文件把 REPO_DIR 插入 sys.path）。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(os.path.dirname(here))
    for p in (repo_root, os.path.join(repo_root, "backend")):
        if p not in sys.path:
            sys.path.insert(0, p)


def main() -> int:
    _bootstrap_sys_path()

    username = os.getenv("SEED_USERNAME", "").strip()
    password = os.getenv("SEED_PASSWORD", "")
    email = os.getenv("SEED_EMAIL", "").strip() or f"{username}@autograph.test"
    make_admin = os.getenv("SEED_ADMIN", "true").lower() == "true"

    if not username or not password:
        print("✗ 需要 SEED_USERNAME 与 SEED_PASSWORD 两个环境变量")
        return 2

    # 密码长度要求：与注册端点保持一致的下限，避免建出无法登录的账号
    if len(password) < 8:
        print(f"✗ SEED_PASSWORD 长度 {len(password)} < 8，无法用于登录")
        return 2

    import bcrypt

    from backend.core.database_config import db_manager

    # 1) 幂等检查
    existing = db_manager.execute_query(
        "SELECT id, username, is_admin FROM users WHERE username = ?",
        [username],
    )
    if existing:
        uid = existing[0]["id"]
        if make_admin and str(existing[0].get("is_admin")) != "true":
            db_manager.execute_update(
                "UPDATE users SET is_admin = ? WHERE id = ?", ["true", uid]
            )
            print(f"↻ 用户已存在（id={uid}），已提升为管理员")
        else:
            print(f"↻ 用户已存在（id={uid}），跳过创建")
        print(f"   username={username}")
        return 0

    # 2) 创建（bcrypt，与 auth.hash_password 同算法同参数形态）
    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    db_manager.execute_update(
        """
        INSERT INTO users (username, email, password_hash, full_name,
                           is_active, is_admin, created_at, updated_at)
        VALUES (?, ?, ?, ?, 'true', ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """,
        [username, email, password_hash, username, "true" if make_admin else "false"],
    )

    row = db_manager.execute_query(
        "SELECT id, username, email, is_admin FROM users WHERE username = ?", [username]
    )
    if not row:
        print("✗ 用户创建失败（写入后查不到）")
        return 1

    print("✓ 测试账号已创建")
    print(f"   id={row[0]['id']}  username={row[0]['username']}  "
          f"email={row[0]['email']}  is_admin={row[0]['is_admin']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
