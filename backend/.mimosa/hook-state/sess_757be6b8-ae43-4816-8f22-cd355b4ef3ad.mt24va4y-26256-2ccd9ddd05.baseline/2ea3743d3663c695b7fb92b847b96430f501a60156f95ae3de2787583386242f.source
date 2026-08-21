#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""设置默认AI模型"""

import sqlite3
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
db_path = project_root / 'database' / 'autograph_ai.db'

try:
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # 清除所有默认标记
    cursor.execute('UPDATE ai_model_configs SET is_default = 0')
    
    # 设置第一个模型为默认
    cursor.execute('UPDATE ai_model_configs SET is_default = 1 WHERE id = (SELECT MIN(id) FROM ai_model_configs)')
    
    conn.commit()
    
    # 显示结果
    cursor.execute('SELECT model_name, display_name FROM ai_model_configs WHERE is_default = 1')
    row = cursor.fetchone()
    
    if row:
        print(f"✅ 已设置 {row[1]} ({row[0]}) 为默认模型")
    else:
        print("⚠️  未找到默认模型")
    
    conn.close()
    sys.exit(0)
    
except Exception as e:
    print(f"❌ 设置失败: {e}")
    sys.exit(1)
