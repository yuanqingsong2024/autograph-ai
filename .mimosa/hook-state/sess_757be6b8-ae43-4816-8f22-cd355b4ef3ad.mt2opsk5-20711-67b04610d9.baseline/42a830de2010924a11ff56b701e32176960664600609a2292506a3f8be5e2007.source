#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI 供应商配置迁移 - 独立脚本（使用 sqlite3 标准库，无任何外部依赖）

用法:
  python migrations/run_010_ai_providers.py              # 执行迁移
  python migrations/run_010_ai_providers.py --rollback   # 回滚
"""
import sys
import sqlite3
import os
from pathlib import Path
from datetime import datetime

# 数据库路径（与 .env SQLITE_DATABASE_PATH 一致）
POSSIBLE_PATHS = [
    Path(__file__).parent.parent.parent / "database" / "autograph_ai.db",
    Path(__file__).parent.parent / "autograph.db",
    Path(__file__).parent.parent / "database" / "autograph_ai.db",
]


def find_db() -> Path:
    for p in POSSIBLE_PATHS:
        if p.exists():
            return p
    raise FileNotFoundError(
        f"找不到 SQLite 数据库，已尝试路径: {[str(p) for p in POSSIBLE_PATHS]}"
    )


BUILTIN_PROVIDERS = [
    ("openai",    "OpenAI",              "https://api.openai.com/v1",                          "https://platform.openai.com",      "https://platform.openai.com/docs",           10),
    ("anthropic", "Anthropic",           "https://api.anthropic.com",                          "https://console.anthropic.com",    "https://docs.anthropic.com",                 20),
    ("deepseek",  "DeepSeek",            "https://api.deepseek.com/v1",                        "https://platform.deepseek.com",    "https://platform.deepseek.com/api-docs",     30),
    ("qwen",      "阿里通义千问",          "https://dashscope.aliyuncs.com/compatible-mode/v1", "https://dashscope.console.aliyun.com", "https://help.aliyun.com/zh/dashscope",   40),
    ("wenxin",    "百度文心一言",          "https://aip.baidubce.com",                          "https://console.bce.baidu.com/qianfan", "https://cloud.baidu.com/doc/WENXINWORKSHOP", 50),
    ("moonshot",  "月之暗面 Moonshot",     "https://api.moonshot.cn/v1",                        "https://platform.moonshot.cn",     "https://platform.moonshot.cn/docs",          60),
    ("zhipu",     "智谱 AI",              "https://open.bigmodel.cn/api/paas/v4",              "https://open.bigmodel.cn",         "https://bigmodel.cn/dev/howuse/introduction", 70),
    ("google",    "Google Gemini",       "https://generativelanguage.googleapis.com/v1beta/openai", "https://aistudio.google.com", "https://ai.google.dev/docs",               80),
    ("mistral",   "Mistral AI",          "https://api.mistral.ai/v1",                         "https://console.mistral.ai",       "https://docs.mistral.ai",                    90),
    ("custom",    "自定义供应商",          "",                                                  "",                                 "",                                           999),
]

BUILTIN_MODELS = {
    "openai": [
        ("gpt-4o",          "GPT-4o",          "GPT-4 系列", 128000, 16384, 2.5,  10.0, 10),
        ("gpt-4o-mini",     "GPT-4o Mini",     "GPT-4 系列", 128000, 16384, 0.15, 0.6,  20),
        ("gpt-4-turbo",     "GPT-4 Turbo",     "GPT-4 系列", 128000, 4096,  10.0, 30.0, 30),
        ("gpt-3.5-turbo",   "GPT-3.5 Turbo",   "GPT-3.5 系列", 16385, 4096,  0.5,  1.5,  40),
    ],
    "anthropic": [
        ("claude-3-5-sonnet-20241022", "Claude 3.5 Sonnet", "Claude 3.5 系列", 200000, 8192, 3.0,  15.0, 10),
        ("claude-3-5-haiku-20241022",  "Claude 3.5 Haiku",  "Claude 3.5 系列", 200000, 8192, 0.8,  4.0,  20),
        ("claude-3-opus-20240229",     "Claude 3 Opus",     "Claude 3 系列",   200000, 4096, 15.0, 75.0, 30),
        ("claude-3-haiku-20240307",    "Claude 3 Haiku",    "Claude 3 系列",   200000, 4096, 0.25, 1.25, 40),
    ],
    "deepseek": [
        ("deepseek-chat",     "DeepSeek Chat (V3)", "DeepSeek-V3", 64000, 8192, 0.14, 0.28, 10),
        ("deepseek-reasoner", "DeepSeek Reasoner (R1)", "DeepSeek-R1", 64000, 8000, 0.55, 2.19, 20),
    ],
    "qwen": [
        ("qwen-max",   "Qwen Max",   "Qwen 旗舰系列",    32768,   8192, 0.04,   0.12,   10),
        ("qwen-plus",  "Qwen Plus",  "Qwen Plus 系列",  131072,  8192, 0.0008, 0.002,  20),
        ("qwen-turbo", "Qwen Turbo", "Qwen Turbo 系列", 131072,  8192, 0.0003, 0.0006, 30),
        ("qwen-long",  "Qwen Long",  "Qwen Long 系列",  10000000, 8192, 0.00005, 0.0002, 40),
    ],
    "wenxin": [
        ("ernie-4.0-8k",     "ERNIE 4.0 8K",     "ERNIE 4.0 系列", 8192,   2048, 0.12, 0.12, 10),
        ("ernie-3.5-8k",     "ERNIE 3.5 8K",     "ERNIE 3.5 系列", 8192,   2048, 0.012, 0.012, 20),
        ("ernie-speed-128k", "ERNIE Speed 128K", "ERNIE Speed 系列", 131072, 4096, 0.0,  0.0,  30),
    ],
    "moonshot": [
        ("moonshot-v1-8k",   "Moonshot v1 8K",   "Moonshot v1", 8192,   4096, 0.012, 0.012, 10),
        ("moonshot-v1-32k",  "Moonshot v1 32K",  "Moonshot v1", 32768,  4096, 0.024, 0.024, 20),
        ("moonshot-v1-128k", "Moonshot v1 128K", "Moonshot v1", 131072, 4096, 0.06,  0.06,  30),
    ],
    "zhipu": [
        ("glm-4-plus",  "GLM-4 Plus",  "GLM-4 系列", 128000, 4096, 0.05,  0.05,  10),
        ("glm-4-air",   "GLM-4 Air",   "GLM-4 系列", 128000, 4096, 0.001, 0.001, 20),
        ("glm-4-flash", "GLM-4 Flash", "GLM-4 系列", 128000, 4096, 0.0,   0.0,   30),
    ],
    "google": [
        ("gemini-2.0-flash", "Gemini 2.0 Flash", "Gemini 2.0", 1048576,  8192, 0.0,  0.0,  10),
        ("gemini-1.5-pro",   "Gemini 1.5 Pro",   "Gemini 1.5", 2097152,  8192, 1.25, 5.0,  20),
        ("gemini-1.5-flash", "Gemini 1.5 Flash", "Gemini 1.5", 1048576,  8192, 0.075, 0.3, 30),
    ],
    "mistral": [
        ("mistral-large-latest", "Mistral Large", "Mistral Large", 131072, 4096, 2.0, 6.0,  10),
        ("mistral-nemo",         "Mistral Nemo",  "Mistral Nemo",  131072, 4096, 0.15, 0.15, 20),
        ("codestral-latest",     "Codestral",     "Codestral",     262144, 4096, 0.2,  0.6,  30),
    ],
}


def run_migration(db_path: Path):
    print("=" * 60)
    print(f"🚀 执行 AI 供应商配置迁移 (010)")
    print(f"   数据库: {db_path}")
    print("=" * 60)

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        # 1. 创建供应商表
        print("\n📦 Step 1: 创建 ai_providers 表...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS ai_providers (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                provider_key VARCHAR(50)  NOT NULL UNIQUE,
                display_name VARCHAR(100) NOT NULL,
                api_key      TEXT         NOT NULL DEFAULT '',
                secret_key   TEXT,
                base_url     VARCHAR(500),
                icon_url     VARCHAR(500),
                website      VARCHAR(500),
                docs_url     VARCHAR(500),
                is_enabled   INTEGER      NOT NULL DEFAULT 1,
                is_builtin   INTEGER      NOT NULL DEFAULT 1,
                sort_order   INTEGER      NOT NULL DEFAULT 0,
                created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        print("   ✅ ai_providers 表就绪")

        # 2. 创建模型表
        print("\n📦 Step 2: 创建 ai_provider_models 表...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS ai_provider_models (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                provider_id         INTEGER NOT NULL REFERENCES ai_providers(id) ON DELETE CASCADE,
                model_id            VARCHAR(100) NOT NULL,
                display_name        VARCHAR(200) NOT NULL,
                group_name          VARCHAR(50),
                capabilities        TEXT    DEFAULT '["chat"]',
                context_length      INTEGER DEFAULT 4096,
                max_output          INTEGER DEFAULT 2048,
                input_price         REAL    DEFAULT 0.0,
                output_price        REAL    DEFAULT 0.0,
                default_temperature REAL    DEFAULT 0.7,
                is_enabled          INTEGER NOT NULL DEFAULT 1,
                is_default          INTEGER NOT NULL DEFAULT 0,
                is_builtin          INTEGER NOT NULL DEFAULT 1,
                sort_order          INTEGER NOT NULL DEFAULT 0,
                created_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (provider_id, model_id)
            )
        """)
        conn.commit()
        print("   ✅ ai_provider_models 表就绪")

        # 3. 创建索引
        print("\n📦 Step 3: 创建索引...")
        for idx_sql in [
            "CREATE INDEX IF NOT EXISTS idx_ai_providers_key ON ai_providers (provider_key)",
            "CREATE INDEX IF NOT EXISTS idx_ai_providers_enabled ON ai_providers (is_enabled)",
            "CREATE INDEX IF NOT EXISTS idx_ai_provider_models_provider ON ai_provider_models (provider_id)",
            "CREATE INDEX IF NOT EXISTS idx_ai_provider_models_enabled ON ai_provider_models (is_enabled)",
            "CREATE INDEX IF NOT EXISTS idx_ai_provider_models_default ON ai_provider_models (is_default)",
        ]:
            cur.execute(idx_sql)
        conn.commit()
        print("   ✅ 索引创建完成")

        # 4. 写入内置供应商
        print("\n📦 Step 4: 写入内置供应商预设数据...")
        for (pkey, pname, base_url, website, docs_url, sort_order) in BUILTIN_PROVIDERS:
            existing = cur.execute(
                "SELECT id FROM ai_providers WHERE provider_key = ?", (pkey,)
            ).fetchone()

            if existing:
                provider_id = existing["id"]
                print(f"   ⏭️  已存在，跳过: {pname}")
            else:
                cur.execute(
                    """INSERT INTO ai_providers
                       (provider_key, display_name, base_url, website, docs_url, sort_order, api_key)
                       VALUES (?, ?, ?, ?, ?, ?, '')""",
                    (pkey, pname, base_url, website, docs_url, sort_order)
                )
                conn.commit()
                provider_id = cur.lastrowid
                print(f"   ✅ 创建供应商: {pname}")

            # 写入该供应商的预设模型
            for model_row in BUILTIN_MODELS.get(pkey, []):
                mid, mname, group, ctx, max_out, in_p, out_p, msort = model_row
                exists = cur.execute(
                    "SELECT 1 FROM ai_provider_models WHERE provider_id=? AND model_id=?",
                    (provider_id, mid)
                ).fetchone()
                if not exists:
                    cur.execute(
                        """INSERT INTO ai_provider_models
                           (provider_id, model_id, display_name, group_name,
                            context_length, max_output, input_price, output_price, sort_order)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (provider_id, mid, mname, group, ctx, max_out, in_p, out_p, msort)
                    )
            conn.commit()

        # 5. 数据迁移（旧表 → 新表）
        print("\n📦 Step 5: 从旧表 ai_model_configs 迁移数据...")
        old_exists = cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_model_configs'"
        ).fetchone()

        if old_exists:
            old_models = cur.execute(
                "SELECT * FROM ai_model_configs WHERE is_enabled = 1"
            ).fetchall()

            if old_models:
                migrated = 0
                for row in old_models:
                    row = dict(row)
                    pkey = row.get("provider", "custom")
                    api_key = row.get("api_key", "")
                    secret_key = row.get("secret_key")
                    base_url = row.get("base_url")
                    model_type = row.get("model_type", row.get("model_name", "unknown"))

                    p_row = cur.execute(
                        "SELECT id, api_key FROM ai_providers WHERE provider_key=?", (pkey,)
                    ).fetchone()

                    if p_row:
                        pid = p_row["id"]
                        if api_key and not p_row["api_key"]:
                            cur.execute(
                                """UPDATE ai_providers SET api_key=?, secret_key=?,
                                   base_url=COALESCE(NULLIF(base_url,''), ?),
                                   updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                                (api_key, secret_key, base_url, pid)
                            )
                    else:
                        cur.execute(
                            """INSERT INTO ai_providers
                               (provider_key, display_name, api_key, secret_key, base_url, is_builtin, sort_order)
                               VALUES (?, ?, ?, ?, ?, 0, 500)""",
                            (pkey, pkey.capitalize(), api_key or "", secret_key, base_url)
                        )
                        conn.commit()
                        pid = cur.lastrowid

                    exists_model = cur.execute(
                        "SELECT 1 FROM ai_provider_models WHERE provider_id=? AND model_id=?",
                        (pid, model_type)
                    ).fetchone()
                    if not exists_model:
                        cur.execute(
                            """INSERT INTO ai_provider_models
                               (provider_id, model_id, display_name, default_temperature, is_default, is_builtin)
                               VALUES (?, ?, ?, ?, ?, 0)""",
                            (pid, model_type, row.get("display_name", model_type),
                             row.get("temperature", 0.7), 1 if row.get("is_default") else 0)
                        )
                        migrated += 1

                conn.commit()
                print(f"   ✅ 已迁移 {migrated} 条旧模型配置")
            else:
                print("   ℹ️  旧表中无启用数据，跳过迁移")
        else:
            print("   ℹ️  旧表不存在，跳过迁移")

        # 统计结果
        p_count = cur.execute("SELECT COUNT(*) FROM ai_providers").fetchone()[0]
        m_count = cur.execute("SELECT COUNT(*) FROM ai_provider_models").fetchone()[0]

        print("\n" + "=" * 60)
        print("✅ 迁移 010 执行成功！")
        print(f"   ai_providers 记录数: {p_count}")
        print(f"   ai_provider_models 记录数: {m_count}")
        print("=" * 60)
        return True

    except Exception as e:
        conn.rollback()
        import traceback
        print(f"\n❌ 迁移失败: {e}")
        traceback.print_exc()
        return False
    finally:
        conn.close()


def rollback_migration(db_path: Path):
    print("🔄 回滚迁移 010...")
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("DROP TABLE IF EXISTS ai_provider_models")
        conn.execute("DROP TABLE IF EXISTS ai_providers")
        conn.commit()
        print("✅ 回滚成功")
        return True
    except Exception as e:
        print(f"❌ 回滚失败: {e}")
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        db = find_db()
    except FileNotFoundError as e:
        print(f"❌ {e}")
        print("请手动指定数据库路径：python run_010_ai_providers.py --db /path/to/db.db")
        sys.exit(1)

    rollback = "--rollback" in sys.argv
    success = rollback_migration(db) if rollback else run_migration(db)
    sys.exit(0 if success else 1)
