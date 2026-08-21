#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""检查 AI 模型配置"""

import sqlite3
import json

def check_ai_models():
    conn = sqlite3.connect('database/autograph_ai.db')
    cursor = conn.cursor()
    
    print("=" * 60)
    print("1. user_configs 表中的 ai_models 配置:")
    print("=" * 60)
    cursor.execute('SELECT id, user_id, config_key, config_value FROM user_configs WHERE config_key = ?', ('ai_models',))
    rows = cursor.fetchall()
    for r in rows:
        print(f"  ID={r[0]}, user_id={r[1]}, config_key={r[2]}")
        if r[3]:
            try:
                config = json.loads(r[3])
                models = config.get('models', [])
                print(f"  模型数量: {len(models)}")
                for m in models:
                    print(f"    - {m.get('display_name', m.get('name', 'unknown'))} ({m.get('model_name', 'unknown')})")
            except:
                print(f"  配置值: {r[3][:200]}...")
    
    print()
    print("=" * 60)
    print("2. ai_model_configs 表中的配置:")
    print("=" * 60)
    cursor.execute('SELECT id, model_name, display_name, provider, is_default FROM ai_model_configs')
    rows = cursor.fetchall()
    print(f"  模型数量: {len(rows)}")
    for r in rows:
        print(f"    - ID={r[0]}, model_name={r[1]}, display_name={r[2]}, provider={r[3]}, is_default={r[4]}")
    
    conn.close()

if __name__ == "__main__":
    check_ai_models()
