#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
执行数据库迁移脚本
"""

import os
import sys
import sqlite3
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def run_sqlite_migration():
    """执行SQLite迁移"""
    try:
        # 数据库文件路径
        db_path = project_root / 'data' / 'autograph.db'
        
        if not db_path.exists():
            print("❌ 数据库文件不存在")
            return False
        
        print("🔄 开始执行数据库迁移...")
        
        # 连接数据库
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # 执行迁移SQL
        migration_sql = """
        -- 添加内容统计字段
        ALTER TABLE generated_contents ADD COLUMN char_count INTEGER DEFAULT 0;
        ALTER TABLE generated_contents ADD COLUMN sentence_count INTEGER DEFAULT 0;
        ALTER TABLE generated_contents ADD COLUMN paragraph_count INTEGER DEFAULT 0;
        ALTER TABLE generated_contents ADD COLUMN quality_details TEXT;
        ALTER TABLE generated_contents ADD COLUMN seo_details TEXT;
        ALTER TABLE generated_contents ADD COLUMN keywords TEXT;
        ALTER TABLE generated_contents ADD COLUMN extracted_keywords TEXT;
        
        -- 更新现有记录的默认值
        UPDATE generated_contents 
        SET char_count = 0, 
            sentence_count = 0, 
            paragraph_count = 0,
            quality_details = '{}',
            seo_details = '{}',
            keywords = '[]',
            extracted_keywords = '[]'
        WHERE char_count IS NULL 
           OR sentence_count IS NULL 
           OR paragraph_count IS NULL;
        
        -- 创建索引
        CREATE INDEX IF NOT EXISTS idx_generated_quality_score ON generated_contents(quality_score);
        CREATE INDEX IF NOT EXISTS idx_generated_seo_score ON generated_contents(seo_score);
        CREATE INDEX IF NOT EXISTS idx_generated_word_count ON generated_contents(word_count);
        """
        
        # 分别执行每个SQL语句
        statements = [stmt.strip() for stmt in migration_sql.split(';') if stmt.strip()]
        
        for i, statement in enumerate(statements):
            try:
                if statement.startswith('--') or not statement:
                    continue
                    
                cursor.execute(statement)
                print(f"✅ 执行语句 {i+1}: {statement[:50]}...")
                
            except sqlite3.OperationalError as e:
                if "duplicate column name" in str(e).lower():
                    print(f"⚠️ 字段已存在，跳过: {statement[:50]}...")
                elif "already exists" in str(e).lower():
                    print(f"⚠️ 索引已存在，跳过: {statement[:50]}...")
                else:
                    print(f"❌ 执行失败: {statement[:50]}... - {e}")
            except Exception as e:
                print(f"❌ 执行失败: {statement[:50]}... - {e}")
        
        conn.commit()
        conn.close()
        
        print("🎉 数据库迁移完成")
        return True
        
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        return False

def verify_migration():
    """验证迁移结果"""
    try:
        db_path = project_root / 'data' / 'autograph.db'
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # 检查表结构
        cursor.execute("PRAGMA table_info(generated_contents)")
        columns = cursor.fetchall()
        
        print("\n📋 generated_contents 表结构:")
        for col in columns:
            print(f"  - {col[1]} ({col[2]})")
        
        # 检查新字段是否存在
        new_fields = ['char_count', 'sentence_count', 'paragraph_count', 'quality_details', 'seo_details', 'keywords', 'extracted_keywords']
        existing_fields = [col[1] for col in columns]
        
        print("\n🔍 新字段检查:")
        for field in new_fields:
            if field in existing_fields:
                print(f"  ✅ {field}")
            else:
                print(f"  ❌ {field} - 缺失")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 验证失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 数据库迁移工具")
    print("=" * 50)
    
    # 执行迁移
    if run_sqlite_migration():
        # 验证迁移结果
        verify_migration()
    else:
        print("❌ 迁移失败，请检查错误信息")

if __name__ == "__main__":
    main()