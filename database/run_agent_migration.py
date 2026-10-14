#!/usr/bin/env python
"""执行 Agent 会话表迁移"""
import sqlite3
import os

DB_PATH = "/Volumes/software/new-code/autograph.ai/database/autograph_ai.db"
MIGRATION_SQL = """
-- 创建 chat_sessions 表
CREATE TABLE IF NOT EXISTS chat_sessions (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL,
    organization_id INTEGER,
    title VARCHAR(200) NOT NULL DEFAULT '新会话',
    scope VARCHAR(32) NOT NULL DEFAULT 'global_agent',
    status VARCHAR(16) NOT NULL DEFAULT 'active',
    route_context TEXT NOT NULL DEFAULT '{}',
    message_count INTEGER NOT NULL DEFAULT 0,
    last_message_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_updated ON chat_sessions(user_id, updated_at);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_org_updated ON chat_sessions(organization_id, updated_at);

-- 创建 chat_messages 表
CREATE TABLE IF NOT EXISTS chat_messages (
    id VARCHAR(36) PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL,
    user_id INTEGER NOT NULL,
    role VARCHAR(16) NOT NULL,
    content TEXT NOT NULL,
    message_type VARCHAR(16) NOT NULL DEFAULT 'text',
    intent VARCHAR(64),
    model VARCHAR(128),
    provider VARCHAR(64),
    tool_calls TEXT NOT NULL DEFAULT '[]',
    attachments TEXT NOT NULL DEFAULT '[]',
    suggestions TEXT NOT NULL DEFAULT '[]',
    citations TEXT NOT NULL DEFAULT '[]',
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    status VARCHAR(16) NOT NULL DEFAULT 'completed',
    error_code VARCHAR(64),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session_created ON chat_messages(session_id, created_at);
CREATE INDEX IF NOT EXISTS idx_chat_messages_user_created ON chat_messages(user_id, created_at);
"""

def run_migration():
    if not os.path.exists(DB_PATH):
        print(f"数据库文件不存在: {DB_PATH}")
        return False

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # 执行迁移 SQL
        cursor.executescript(MIGRATION_SQL)

        # 更新 alembic 版本
        cursor.execute("DELETE FROM alembic_version")
        cursor.execute("INSERT INTO alembic_version (version_num) VALUES (?)", ('2026_10_14_add_agent_chat_tables',))

        conn.commit()

        # 验证
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'chat_%'")
        tables = cursor.fetchall()
        print("创建的表:", [t[0] for t in tables])

        cursor.execute("SELECT * FROM alembic_version")
        version = cursor.fetchone()
        print("当前 alembic 版本:", version[0] if version else "无")

        print("迁移成功!")
        return True

    except Exception as e:
        conn.rollback()
        print(f"迁移失败: {e}")
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    run_migration()
