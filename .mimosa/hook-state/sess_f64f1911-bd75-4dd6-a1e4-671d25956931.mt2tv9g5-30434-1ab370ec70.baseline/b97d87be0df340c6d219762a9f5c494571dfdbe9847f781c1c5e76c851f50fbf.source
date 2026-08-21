#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
为 collected_contents 表添加图片字段
"""

import sqlite3
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../'))

def add_images_fields():
    """添加图片相关字段"""
    db_path = "data/autograph.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("开始添加图片字段...")
        
        # 检查字段是否已存在
        cursor.execute("PRAGMA table_info(collected_contents)")
        columns = [column[1] for column in cursor.fetchall()]
        
        # 添加图片字段
        if 'images' not in columns:
            cursor.execute("""
                ALTER TABLE collected_contents 
                ADD COLUMN images JSON
            """)
            print("✅ 添加 images 字段成功")
        else:
            print("⚠️ images 字段已存在")
        
        if 'featured_image' not in columns:
            cursor.execute("""
                ALTER TABLE collected_contents 
                ADD COLUMN featured_image JSON
            """)
            print("✅ 添加 featured_image 字段成功")
        else:
            print("⚠️ featured_image 字段已存在")
        
        if 'has_images' not in columns:
            cursor.execute("""
                ALTER TABLE collected_contents 
                ADD COLUMN has_images BOOLEAN DEFAULT FALSE
            """)
            print("✅ 添加 has_images 字段成功")
        else:
            print("⚠️ has_images 字段已存在")
        
        # 提交更改
        conn.commit()
        print("🎉 图片字段添加完成！")
        
        # 显示更新后的表结构
        cursor.execute("PRAGMA table_info(collected_contents)")
        columns = cursor.fetchall()
        print("\n📋 更新后的表结构:")
        for column in columns:
            print(f"  - {column[1]} ({column[2]})")
        
    except Exception as e:
        print(f"❌ 添加字段失败: {str(e)}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    add_images_fields()