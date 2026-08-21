#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
执行简化的PostgreSQL迁移脚本
只添加必要的字段，不创建扩展
"""

import os
import sys
import psycopg2
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def get_postgresql_connection():
    """获取PostgreSQL连接"""
    try:
        # 使用与后端相同的数据库配置
        from database.models.base import load_database_config
        
        database_url = load_database_config()
        print(f"🔗 数据库URL: {database_url.split('@')[-1] if '@' in database_url else database_url}")
        
        if not database_url.startswith('postgresql'):
            print("⚠️ 当前配置不是PostgreSQL，跳过迁移")
            return None
        
        conn = psycopg2.connect(database_url)
        return conn
        
    except Exception as e:
        print(f"❌ PostgreSQL连接失败: {e}")
        return None

def run_simple_migration(conn):
    """执行简化迁移"""
    try:
        cursor = conn.cursor()
        
        # 简化的迁移SQL，只添加必要字段
        migration_sql = """
        -- 检查表是否存在，如果不存在则创建
        CREATE TABLE IF NOT EXISTS generated_contents (
            id SERIAL PRIMARY KEY,
            title VARCHAR(500) NOT NULL,
            content TEXT NOT NULL,
            summary TEXT,
            content_type VARCHAR(50),
            target_platform VARCHAR(50),
            writing_style VARCHAR(50),
            target_audience VARCHAR(100),
            source_data_ids JSONB,
            generation_params JSONB,
            ai_model VARCHAR(100),
            template_id INTEGER,
            word_count INTEGER DEFAULT 0,
            reading_time INTEGER,
            seo_score REAL DEFAULT 0.0,
            readability_score REAL,
            status VARCHAR(20) DEFAULT 'draft',
            version INTEGER DEFAULT 1,
            is_deleted BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        );
        
        -- 添加新字段（如果不存在）
        DO $$ 
        BEGIN
            -- char_count
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='generated_contents' AND column_name='char_count') THEN
                ALTER TABLE generated_contents ADD COLUMN char_count INTEGER DEFAULT 0;
            END IF;
            
            -- sentence_count
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='generated_contents' AND column_name='sentence_count') THEN
                ALTER TABLE generated_contents ADD COLUMN sentence_count INTEGER DEFAULT 0;
            END IF;
            
            -- paragraph_count
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='generated_contents' AND column_name='paragraph_count') THEN
                ALTER TABLE generated_contents ADD COLUMN paragraph_count INTEGER DEFAULT 0;
            END IF;
            
            -- quality_score
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='generated_contents' AND column_name='quality_score') THEN
                ALTER TABLE generated_contents ADD COLUMN quality_score REAL DEFAULT 0.0;
            END IF;
            
            -- quality_details
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='generated_contents' AND column_name='quality_details') THEN
                ALTER TABLE generated_contents ADD COLUMN quality_details JSONB;
            END IF;
            
            -- seo_details
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='generated_contents' AND column_name='seo_details') THEN
                ALTER TABLE generated_contents ADD COLUMN seo_details JSONB;
            END IF;
            
            -- keywords
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='generated_contents' AND column_name='keywords') THEN
                ALTER TABLE generated_contents ADD COLUMN keywords JSONB;
            END IF;
            
            -- extracted_keywords
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='generated_contents' AND column_name='extracted_keywords') THEN
                ALTER TABLE generated_contents ADD COLUMN extracted_keywords JSONB;
            END IF;
        END $$;
        
        -- 更新现有记录的默认值
        UPDATE generated_contents 
        SET char_count = COALESCE(char_count, 0), 
            sentence_count = COALESCE(sentence_count, 0), 
            paragraph_count = COALESCE(paragraph_count, 0), 
            quality_score = COALESCE(quality_score, 0.0),
            seo_score = COALESCE(seo_score, 0.0),
            quality_details = COALESCE(quality_details, '{}'),
            seo_details = COALESCE(seo_details, '{}'),
            keywords = COALESCE(keywords, '[]'),
            extracted_keywords = COALESCE(extracted_keywords, '[]');
        
        -- 创建索引（如果不存在）
        CREATE INDEX IF NOT EXISTS idx_generated_quality_score ON generated_contents(quality_score);
        CREATE INDEX IF NOT EXISTS idx_generated_seo_score ON generated_contents(seo_score);
        CREATE INDEX IF NOT EXISTS idx_generated_word_count ON generated_contents(word_count);
        CREATE INDEX IF NOT EXISTS idx_generated_char_count ON generated_contents(char_count);
        """
        
        print("🔄 执行简化迁移...")
        cursor.execute(migration_sql)
        conn.commit()
        cursor.close()
        
        print("🎉 简化迁移完成")
        return True
        
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        conn.rollback()
        return False

def verify_migration(conn):
    """验证迁移结果"""
    try:
        cursor = conn.cursor()
        
        # 检查表结构
        cursor.execute("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns 
            WHERE table_name = 'generated_contents' 
            ORDER BY ordinal_position
        """)
        
        columns = cursor.fetchall()
        
        print("\n📋 generated_contents 表结构:")
        for col in columns:
            print(f"  - {col[0]} ({col[1]})")
        
        # 检查新字段是否存在
        new_fields = ['char_count', 'sentence_count', 'paragraph_count', 'quality_score', 'quality_details', 'seo_details', 'keywords', 'extracted_keywords']
        existing_fields = [col[0] for col in columns]
        
        print("\n🔍 新字段检查:")
        all_exist = True
        for field in new_fields:
            if field in existing_fields:
                print(f"  ✅ {field}")
            else:
                print(f"  ❌ {field} - 缺失")
                all_exist = False
        
        cursor.close()
        return all_exist
        
    except Exception as e:
        print(f"❌ 验证失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 简化PostgreSQL迁移工具")
    print("=" * 50)
    
    # 获取连接
    conn = get_postgresql_connection()
    if not conn:
        print("❌ 无法连接到PostgreSQL数据库")
        return
    
    try:
        # 执行简化迁移
        if run_simple_migration(conn):
            # 验证迁移结果
            if verify_migration(conn):
                print("\n🎉 所有字段添加成功！")
            else:
                print("\n⚠️ 部分字段可能缺失")
        else:
            print("❌ 迁移失败")
    
    finally:
        conn.close()

if __name__ == "__main__":
    main()