"""跨方言（SQLite / PostgreSQL）测试夹具公共助手（BUG-TESTDIALECT-01）。

集中处理 SQLite 与 PostgreSQL 在**默认行为**上的三处差异 —— 这些差异在
SQLite 下**永远不会报错**，因此只会以「假绿」的形式掩盖真实缺陷：

1. **外键强制**：SQLite 的 ``PRAGMA foreign_keys`` 默认 OFF ⇒ 引用不存在的行也不报错；
   PostgreSQL 始终强制 ⇒ 夹具必须先把被引用的行补齐。
2. **自增序列**：SQLite 无序列概念；PostgreSQL 的 ``nextval`` 不知道夹具用
   **显式 id** 插过行 ⇒ 后续自增插入撞主键。
3. **元数据查询**���``PRAGMA table_info`` 是 SQLite 专有；PG 用 ``information_schema``。

⚠️ 本模块只提供**测试层**助手，不得被业务代码 import。
"""

from backend.core.database_config import db_manager


# ---------------------------------------------------------------------------
# 元数据（列名）
# ---------------------------------------------------------------------------

def table_column_names(table: str) -> set:
    """跨方言取表列名（SQLite 用 PRAGMA / PG 用 information_schema）。"""
    if db_manager.db_type == "sqlite":
        rows = db_manager.execute_query(f"PRAGMA table_info({table})")
        return {r["name"] for r in rows} if rows else set()
    rows = db_manager.execute_query(
        "SELECT column_name AS name FROM information_schema.columns "
        "WHERE table_name = ?",
        [table],
    )
    return {r["name"] for r in rows} if rows else set()


# ---------------------------------------------------------------------------
# 自增序列推进
# ---------------------------------------------------------------------------

def bump_pg_sequence(table: str, col: str = "id") -> None:
    """PG：把自增序列推进到当前 max(col) 之上（留 1000 间隙）。

    ⚠️ 夹具用**显式 id**插行 ⇒ PG 的 ``nextval`` 仍在 1,2,3… ⇒ 后续任何自增插入
    都会撞主键（``UniqueViolation: duplicate key value violates unique constraint
    "…_pkey"``）。留 1000 间隙是为了避免「夹具下一个显式 id」正好等于 setval 后的
    nextval。SQLite 无序列概念 ⇒ 该分支直接跳过。
    """
    if db_manager.db_type == "sqlite":
        return
    db_manager.execute_update(
        "SELECT setval(pg_get_serial_sequence(?, ?), "
        "GREATEST((SELECT COALESCE(MAX(" + col + ") + 1000, 1000) FROM " + table + "), 1000))",
        [table, col],
    )


# ---------------------------------------------------------------------------
# 外键目标行补齐
# ---------------------------------------------------------------------------

def ensure_user(uid: int, org_id=None, password_hash: str = "x") -> int:
    """确保 ``users`` 表存在该 id 的行（幂等），并推进 PG 序列。

    ``organization_id`` 传 None ⇒ 用户无组织归属（配额口径落到 ``user:{id}``）。
    """
    db_manager.execute_update(
        "INSERT INTO users (id, username, password_hash, organization_id, "
        "created_at, updated_at) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO NOTHING",
        [uid, f"test_fixture_u{uid}", password_hash, org_id],
    )
    bump_pg_sequence("users", "id")
    return uid


def ensure_generated_content(cid: int, uid: int, org_id=None) -> int:
    """确保 ``generated_contents`` 表存在该 id 的行（``publish_records.content_id`` 的 FK 目标）。"""
    db_manager.execute_update(
        "INSERT INTO generated_contents (id, user_id, organization_id, title, content, "
        "created_at, updated_at) VALUES (?, ?, ?, ?, 'x', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO NOTHING",
        [cid, uid, org_id, f"fixture-gc-{cid}"],
    )
    bump_pg_sequence("generated_contents", "id")
    return cid
