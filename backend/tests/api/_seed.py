"""测试数据种子工具（PG 上有 users 外键时需要真实用户行）。"""
from backend.core.database_config import db_manager


def ensure_user(uid: int = 1) -> int:
    if not db_manager.execute_query("SELECT id FROM users WHERE id = ?", [uid]):
        name = f"seed_user_{uid}"
        db_manager.execute_update(
            "INSERT INTO users (id, username, email, password_hash, created_at, updated_at) "
            "VALUES (?, ?, ?, 'x', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [uid, name, f"{name}@example.com"])
        if db_manager.db_type == "postgresql":  # 显式 id 插入后推进序列
            db_manager.execute_query(
                "SELECT setval(pg_get_serial_sequence('users', 'id'), (SELECT MAX(id) FROM users))")
    return uid
