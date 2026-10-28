#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI 供应商+模型分层配置表迁移脚本

变更说明:
  - 新增 ai_providers 表（供应商级别，存储 api_key / base_url）
  - 新增 ai_provider_models 表（模型级别，关联供应商）
  - 数据迁移：将旧 ai_model_configs 数据迁移至新表（自动合并同供应商的 key）
  - 保留旧表，待验证通过后可手动删除

执行方式:
  cd backend && python migrations/010_create_ai_providers.py
  # 回滚:
  cd backend && python migrations/010_create_ai_providers.py --rollback
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import text
from backend.core.database import engine, SessionLocal
from dotenv import load_dotenv

load_dotenv()


# 内置供应商预设数据
BUILTIN_PROVIDERS = [
    {
        "provider_key": "openai",
        "display_name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "website": "https://platform.openai.com",
        "docs_url": "https://platform.openai.com/docs",
        "sort_order": 10,
        "models": [
            {"model_id": "gpt-4o", "display_name": "GPT-4o", "group_name": "GPT-4 系列", "context_length": 128000, "max_output": 16384, "input_price": 2.5, "output_price": 10.0, "sort_order": 10},
            {"model_id": "gpt-4o-mini", "display_name": "GPT-4o Mini", "group_name": "GPT-4 系列", "context_length": 128000, "max_output": 16384, "input_price": 0.15, "output_price": 0.6, "sort_order": 20},
            {"model_id": "gpt-4-turbo", "display_name": "GPT-4 Turbo", "group_name": "GPT-4 系列", "context_length": 128000, "max_output": 4096, "input_price": 10.0, "output_price": 30.0, "sort_order": 30},
            {"model_id": "gpt-3.5-turbo", "display_name": "GPT-3.5 Turbo", "group_name": "GPT-3.5 系列", "context_length": 16385, "max_output": 4096, "input_price": 0.5, "output_price": 1.5, "sort_order": 40},
        ]
    },
    {
        "provider_key": "anthropic",
        "display_name": "Anthropic",
        "base_url": "https://api.anthropic.com",
        "website": "https://console.anthropic.com",
        "docs_url": "https://docs.anthropic.com",
        "sort_order": 20,
        "models": [
            {"model_id": "claude-3-5-sonnet-20241022", "display_name": "Claude 3.5 Sonnet", "group_name": "Claude 3.5 系列", "context_length": 200000, "max_output": 8192, "input_price": 3.0, "output_price": 15.0, "sort_order": 10},
            {"model_id": "claude-3-5-haiku-20241022", "display_name": "Claude 3.5 Haiku", "group_name": "Claude 3.5 系列", "context_length": 200000, "max_output": 8192, "input_price": 0.8, "output_price": 4.0, "sort_order": 20},
            {"model_id": "claude-3-opus-20240229", "display_name": "Claude 3 Opus", "group_name": "Claude 3 系列", "context_length": 200000, "max_output": 4096, "input_price": 15.0, "output_price": 75.0, "sort_order": 30},
            {"model_id": "claude-3-haiku-20240307", "display_name": "Claude 3 Haiku", "group_name": "Claude 3 系列", "context_length": 200000, "max_output": 4096, "input_price": 0.25, "output_price": 1.25, "sort_order": 40},
        ]
    },
    {
        "provider_key": "deepseek",
        "display_name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "website": "https://platform.deepseek.com",
        "docs_url": "https://platform.deepseek.com/api-docs",
        "sort_order": 30,
        "models": [
            {"model_id": "deepseek-chat", "display_name": "DeepSeek Chat (V3)", "group_name": "DeepSeek-V3", "context_length": 64000, "max_output": 8192, "input_price": 0.14, "output_price": 0.28, "sort_order": 10},
            {"model_id": "deepseek-reasoner", "display_name": "DeepSeek Reasoner (R1)", "group_name": "DeepSeek-R1", "context_length": 64000, "max_output": 8000, "input_price": 0.55, "output_price": 2.19, "sort_order": 20},
        ]
    },
    {
        "provider_key": "qwen",
        "display_name": "阿里通义千问",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "website": "https://dashscope.console.aliyun.com",
        "docs_url": "https://help.aliyun.com/zh/dashscope",
        "sort_order": 40,
        "models": [
            {"model_id": "qwen-max", "display_name": "Qwen Max", "group_name": "Qwen 旗舰系列", "context_length": 32768, "max_output": 8192, "input_price": 0.04, "output_price": 0.12, "sort_order": 10},
            {"model_id": "qwen-plus", "display_name": "Qwen Plus", "group_name": "Qwen Plus 系列", "context_length": 131072, "max_output": 8192, "input_price": 0.0008, "output_price": 0.002, "sort_order": 20},
            {"model_id": "qwen-turbo", "display_name": "Qwen Turbo", "group_name": "Qwen Turbo 系列", "context_length": 131072, "max_output": 8192, "input_price": 0.0003, "output_price": 0.0006, "sort_order": 30},
            {"model_id": "qwen-long", "display_name": "Qwen Long", "group_name": "Qwen Long 系列", "context_length": 10000000, "max_output": 8192, "input_price": 0.00005, "output_price": 0.0002, "sort_order": 40},
        ]
    },
    {
        "provider_key": "wenxin",
        "display_name": "百度文心一言",
        "base_url": "https://aip.baidubce.com",
        "website": "https://console.bce.baidu.com/qianfan",
        "docs_url": "https://cloud.baidu.com/doc/WENXINWORKSHOP",
        "sort_order": 50,
        "models": [
            {"model_id": "ernie-4.0-8k", "display_name": "ERNIE 4.0 8K", "group_name": "ERNIE 4.0 系列", "context_length": 8192, "max_output": 2048, "input_price": 0.12, "output_price": 0.12, "sort_order": 10},
            {"model_id": "ernie-3.5-8k", "display_name": "ERNIE 3.5 8K", "group_name": "ERNIE 3.5 系列", "context_length": 8192, "max_output": 2048, "input_price": 0.012, "output_price": 0.012, "sort_order": 20},
            {"model_id": "ernie-speed-128k", "display_name": "ERNIE Speed 128K", "group_name": "ERNIE Speed 系列", "context_length": 131072, "max_output": 4096, "input_price": 0.0, "output_price": 0.0, "sort_order": 30},
        ]
    },
    {
        "provider_key": "moonshot",
        "display_name": "月之暗面 Moonshot",
        "base_url": "https://api.moonshot.cn/v1",
        "website": "https://platform.moonshot.cn",
        "docs_url": "https://platform.moonshot.cn/docs",
        "sort_order": 60,
        "models": [
            {"model_id": "moonshot-v1-8k", "display_name": "Moonshot v1 8K", "group_name": "Moonshot v1", "context_length": 8192, "max_output": 4096, "input_price": 0.012, "output_price": 0.012, "sort_order": 10},
            {"model_id": "moonshot-v1-32k", "display_name": "Moonshot v1 32K", "group_name": "Moonshot v1", "context_length": 32768, "max_output": 4096, "input_price": 0.024, "output_price": 0.024, "sort_order": 20},
            {"model_id": "moonshot-v1-128k", "display_name": "Moonshot v1 128K", "group_name": "Moonshot v1", "context_length": 131072, "max_output": 4096, "input_price": 0.06, "output_price": 0.06, "sort_order": 30},
        ]
    },
    {
        "provider_key": "zhipu",
        "display_name": "智谱 AI",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "website": "https://open.bigmodel.cn",
        "docs_url": "https://bigmodel.cn/dev/howuse/introduction",
        "sort_order": 70,
        "models": [
            {"model_id": "glm-4-plus", "display_name": "GLM-4 Plus", "group_name": "GLM-4 系列", "context_length": 128000, "max_output": 4096, "input_price": 0.05, "output_price": 0.05, "sort_order": 10},
            {"model_id": "glm-4-air", "display_name": "GLM-4 Air", "group_name": "GLM-4 系列", "context_length": 128000, "max_output": 4096, "input_price": 0.001, "output_price": 0.001, "sort_order": 20},
            {"model_id": "glm-4-flash", "display_name": "GLM-4 Flash", "group_name": "GLM-4 系列", "context_length": 128000, "max_output": 4096, "input_price": 0.0, "output_price": 0.0, "sort_order": 30},
        ]
    },
    {
        "provider_key": "google",
        "display_name": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "website": "https://aistudio.google.com",
        "docs_url": "https://ai.google.dev/docs",
        "sort_order": 80,
        "models": [
            {"model_id": "gemini-2.0-flash", "display_name": "Gemini 2.0 Flash", "group_name": "Gemini 2.0", "context_length": 1048576, "max_output": 8192, "input_price": 0.0, "output_price": 0.0, "sort_order": 10},
            {"model_id": "gemini-1.5-pro", "display_name": "Gemini 1.5 Pro", "group_name": "Gemini 1.5", "context_length": 2097152, "max_output": 8192, "input_price": 1.25, "output_price": 5.0, "sort_order": 20},
            {"model_id": "gemini-1.5-flash", "display_name": "Gemini 1.5 Flash", "group_name": "Gemini 1.5", "context_length": 1048576, "max_output": 8192, "input_price": 0.075, "output_price": 0.3, "sort_order": 30},
        ]
    },
    {
        "provider_key": "mistral",
        "display_name": "Mistral AI",
        "base_url": "https://api.mistral.ai/v1",
        "website": "https://console.mistral.ai",
        "docs_url": "https://docs.mistral.ai",
        "sort_order": 90,
        "models": [
            {"model_id": "mistral-large-latest", "display_name": "Mistral Large", "group_name": "Mistral Large", "context_length": 131072, "max_output": 4096, "input_price": 2.0, "output_price": 6.0, "sort_order": 10},
            {"model_id": "mistral-nemo", "display_name": "Mistral Nemo", "group_name": "Mistral Nemo", "context_length": 131072, "max_output": 4096, "input_price": 0.15, "output_price": 0.15, "sort_order": 20},
            {"model_id": "codestral-latest", "display_name": "Codestral", "group_name": "Codestral", "context_length": 262144, "max_output": 4096, "input_price": 0.2, "output_price": 0.6, "sort_order": 30},
        ]
    },
    {
        "provider_key": "custom",
        "display_name": "自定义供应商",
        "base_url": "",
        "website": "",
        "docs_url": "",
        "sort_order": 999,
        "models": []
    },
]


CREATE_PROVIDERS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS ai_providers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_key    VARCHAR(50)  NOT NULL UNIQUE,
    display_name    VARCHAR(100) NOT NULL,
    api_key         TEXT         NOT NULL DEFAULT '',
    secret_key      TEXT,
    base_url        VARCHAR(500),
    icon_url        VARCHAR(500),
    website         VARCHAR(500),
    docs_url        VARCHAR(500),
    is_enabled      INTEGER      NOT NULL DEFAULT 1,
    is_builtin      INTEGER      NOT NULL DEFAULT 1,
    sort_order      INTEGER      NOT NULL DEFAULT 0,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_PROVIDER_MODELS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS ai_provider_models (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_id         INTEGER      NOT NULL REFERENCES ai_providers(id) ON DELETE CASCADE,
    model_id            VARCHAR(100) NOT NULL,
    display_name        VARCHAR(200) NOT NULL,
    group_name          VARCHAR(50),
    capabilities        TEXT         DEFAULT '["chat"]',
    context_length      INTEGER      DEFAULT 4096,
    max_output          INTEGER      DEFAULT 2048,
    input_price         REAL         DEFAULT 0.0,
    output_price        REAL         DEFAULT 0.0,
    default_temperature REAL         DEFAULT 0.7,
    is_enabled          INTEGER      NOT NULL DEFAULT 1,
    is_default          INTEGER      NOT NULL DEFAULT 0,
    is_builtin          INTEGER      NOT NULL DEFAULT 1,
    sort_order          INTEGER      NOT NULL DEFAULT 0,
    created_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (provider_id, model_id)
);
"""

CREATE_INDEXES_SQL = [
    "CREATE INDEX IF NOT EXISTS idx_ai_providers_key ON ai_providers (provider_key);",
    "CREATE INDEX IF NOT EXISTS idx_ai_providers_enabled ON ai_providers (is_enabled);",
    "CREATE INDEX IF NOT EXISTS idx_ai_provider_models_provider ON ai_provider_models (provider_id);",
    "CREATE INDEX IF NOT EXISTS idx_ai_provider_models_enabled ON ai_provider_models (is_enabled);",
    "CREATE INDEX IF NOT EXISTS idx_ai_provider_models_default ON ai_provider_models (is_default);",
]


def run_migration():
    """执行迁移"""
    print("=" * 60)
    print("🚀 开始执行 AI 供应商分层配置迁移 (010)")
    print("=" * 60)

    db = SessionLocal()
    try:
        # 1. 创建供应商表
        print("\n📦 Step 1: 创建 ai_providers 表...")
        db.execute(text(CREATE_PROVIDERS_TABLE_SQL))
        db.commit()
        print("   ✅ ai_providers 表创建成功")

        # 2. 创建模型表
        print("\n📦 Step 2: 创建 ai_provider_models 表...")
        db.execute(text(CREATE_PROVIDER_MODELS_TABLE_SQL))
        db.commit()
        print("   ✅ ai_provider_models 表创建成功")

        # 3. 创建索引
        print("\n📦 Step 3: 创建索引...")
        for sql in CREATE_INDEXES_SQL:
            db.execute(text(sql))
        db.commit()
        print("   ✅ 索引创建成功")

        # 4. 写入内置供应商预设数据（跳过已存在的）
        print("\n📦 Step 4: 写入内置供应商预设数据...")
        for provider_data in BUILTIN_PROVIDERS:
            # 检查是否已存在
            existing = db.execute(
                text("SELECT id FROM ai_providers WHERE provider_key = :key"),
                {"key": provider_data["provider_key"]}
            ).fetchone()

            if existing:
                print(f"   ⏭️  供应商已存在，跳过: {provider_data['display_name']}")
                provider_id = existing[0]
            else:
                result = db.execute(
                    text("""
                        INSERT INTO ai_providers
                            (provider_key, display_name, base_url, website, docs_url, sort_order, api_key)
                        VALUES
                            (:key, :name, :base_url, :website, :docs_url, :sort, :api_key)
                    """),
                    {
                        "key": provider_data["provider_key"],
                        "name": provider_data["display_name"],
                        "base_url": provider_data.get("base_url", ""),
                        "website": provider_data.get("website", ""),
                        "docs_url": provider_data.get("docs_url", ""),
                        "sort": provider_data.get("sort_order", 0),
                        "api_key": "",  # 初始为空，用户配置时填写
                    }
                )
                db.commit()
                provider_id = result.lastrowid
                print(f"   ✅ 创建供应商: {provider_data['display_name']}")

            # 写入该供应商的预设模型
            for model_data in provider_data.get("models", []):
                existing_model = db.execute(
                    text("""
                        SELECT id FROM ai_provider_models
                        WHERE provider_id = :pid AND model_id = :mid
                    """),
                    {"pid": provider_id, "mid": model_data["model_id"]}
                ).fetchone()

                if not existing_model:
                    db.execute(
                        text("""
                            INSERT INTO ai_provider_models
                                (provider_id, model_id, display_name, group_name,
                                 context_length, max_output, input_price, output_price,
                                 sort_order, is_builtin)
                            VALUES
                                (:pid, :mid, :name, :group,
                                 :ctx, :max_out, :in_price, :out_price,
                                 :sort, 1)
                        """),
                        {
                            "pid": provider_id,
                            "mid": model_data["model_id"],
                            "name": model_data["display_name"],
                            "group": model_data.get("group_name", ""),
                            "ctx": model_data.get("context_length", 4096),
                            "max_out": model_data.get("max_output", 2048),
                            "in_price": model_data.get("input_price", 0.0),
                            "out_price": model_data.get("output_price", 0.0),
                            "sort": model_data.get("sort_order", 0),
                        }
                    )
            db.commit()

        # 5. 数据迁移：将旧 ai_model_configs 数据映射到新表
        print("\n📦 Step 5: 从旧表 ai_model_configs 迁移数据...")
        old_table_exists = db.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='ai_model_configs'")
        ).fetchone()

        if old_table_exists:
            old_models = db.execute(
                text("SELECT * FROM ai_model_configs WHERE is_enabled = 1")
            ).fetchall()

            if old_models:
                print(f"   发现 {len(old_models)} 条旧模型配置，开始迁移...")
                migrated = 0
                for row in old_models:
                    # row 字段: id, model_name, display_name, provider, api_key, secret_key,
                    #           base_url, model_type, max_tokens, temperature, ...
                    col_names = [
                        "id", "model_name", "display_name", "provider", "api_key", "secret_key",
                        "base_url", "model_type", "max_tokens", "temperature",
                        "cost_per_1k_tokens", "is_default", "is_enabled", "is_available",
                        "total_requests", "total_tokens", "total_cost", "last_used_at",
                        "created_at", "updated_at"
                    ]
                    row_dict = {}
                    for i, col in enumerate(col_names):
                        if i < len(row):
                            row_dict[col] = row[i]

                    provider_key = row_dict.get("provider", "custom")
                    api_key = row_dict.get("api_key", "")
                    secret_key = row_dict.get("secret_key")
                    base_url = row_dict.get("base_url")

                    # 找到或创建供应商，将 api_key 更新到首次遇到的供应商
                    provider_row = db.execute(
                        text("SELECT id, api_key FROM ai_providers WHERE provider_key = :key"),
                        {"key": provider_key}
                    ).fetchone()

                    if provider_row:
                        provider_id = provider_row[0]
                        # 如果供应商还没有 api_key 且旧数据有，则更新
                        if api_key and not provider_row[1]:
                            db.execute(
                                text("""
                                    UPDATE ai_providers
                                    SET api_key = :key, secret_key = :skey,
                                        base_url = COALESCE(NULLIF(base_url, ''), :burl),
                                        updated_at = CURRENT_TIMESTAMP
                                    WHERE id = :pid
                                """),
                                {"key": api_key, "skey": secret_key, "burl": base_url, "pid": provider_id}
                            )
                    else:
                        # 未知供应商，创建自定义供应商条目
                        result = db.execute(
                            text("""
                                INSERT INTO ai_providers
                                    (provider_key, display_name, api_key, secret_key,
                                     base_url, is_builtin, sort_order)
                                VALUES
                                    (:key, :name, :api_key, :skey, :burl, 0, 500)
                            """),
                            {
                                "key": provider_key,
                                "name": provider_key.capitalize(),
                                "api_key": api_key or "",
                                "skey": secret_key,
                                "burl": base_url,
                            }
                        )
                        db.commit()
                        provider_id = result.lastrowid

                    # 在供应商下添加模型（如果不存在）
                    model_id = row_dict.get("model_type", row_dict.get("model_name", "unknown"))
                    existing_model = db.execute(
                        text("""
                            SELECT id FROM ai_provider_models
                            WHERE provider_id = :pid AND model_id = :mid
                        """),
                        {"pid": provider_id, "mid": model_id}
                    ).fetchone()

                    if not existing_model:
                        db.execute(
                            text("""
                                INSERT INTO ai_provider_models
                                    (provider_id, model_id, display_name,
                                     default_temperature, is_default, is_builtin)
                                VALUES
                                    (:pid, :mid, :name, :temp, :is_def, 0)
                            """),
                            {
                                "pid": provider_id,
                                "mid": model_id,
                                "name": row_dict.get("display_name", model_id),
                                "temp": row_dict.get("temperature", 0.7),
                                "is_def": 1 if row_dict.get("is_default") else 0,
                            }
                        )
                        migrated += 1

                db.commit()
                print(f"   ✅ 成功迁移 {migrated} 条模型配置")
            else:
                print("   ℹ️  旧表中没有启用的模型配置，跳过迁移")
        else:
            print("   ℹ️  旧表 ai_model_configs 不存在，跳过数据迁移")

        print("\n" + "=" * 60)
        print("✅ 迁移 010 执行成功！")
        print("   新增表: ai_providers, ai_provider_models")
        print("   写入内置供应商预设: 10 家")
        print("=" * 60)
        return True

    except Exception as e:
        db.rollback()
        print(f"\n❌ 迁移失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


def rollback_migration():
    """回滚迁移（删除新表，不影响旧表）"""
    print("🔄 开始回滚迁移 010...")
    db = SessionLocal()
    try:
        db.execute(text("DROP TABLE IF EXISTS ai_provider_models;"))
        db.execute(text("DROP TABLE IF EXISTS ai_providers;"))
        db.commit()
        print("✅ 回滚成功：ai_provider_models, ai_providers 表已删除")
        return True
    except Exception as e:
        db.rollback()
        print(f"❌ 回滚失败: {e}")
        return False
    finally:
        db.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="AI 供应商分层配置表迁移脚本 (010)")
    parser.add_argument("--rollback", action="store_true", help="回滚迁移")
    args = parser.parse_args()

    success = rollback_migration() if args.rollback else run_migration()
    sys.exit(0 if success else 1)
