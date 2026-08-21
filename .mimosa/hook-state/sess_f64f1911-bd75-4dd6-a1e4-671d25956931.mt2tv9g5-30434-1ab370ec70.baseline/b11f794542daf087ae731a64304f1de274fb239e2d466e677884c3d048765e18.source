#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复内容统计数据脚本

重新计算所有历史内容的统计数据
"""

import os
import sys
import sqlite3
import json
from pathlib import Path
from datetime import datetime

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from backend.services.content_analyzer import ContentStatsCalculator


def repair_content_stats():
    """修复内容统计数据"""
    try:
        # 数据库文件路径
        db_path = project_root / 'data' / 'autograph.db'
        
        if not db_path.exists():
            print("❌ 数据库文件不存在")
            return False
        
        print("🔄 开始修复内容统计数据...")
        
        # 连接数据库
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # 初始化统计计算器
        stats_calculator = ContentStatsCalculator()
        
        # 获取所有需要修复的记录
        cursor.execute("""
            SELECT id, title, content, keywords
            FROM generated_contents 
            WHERE (is_deleted = 0 OR is_deleted IS NULL)
            AND (word_count = 0 OR word_count IS NULL 
                 OR quality_score = 0 OR quality_score IS NULL
                 OR char_count = 0 OR char_count IS NULL)
            ORDER BY id
        """)
        
        records = cursor.fetchall()
        total_records = len(records)
        
        if total_records == 0:
            print("✅ 没有需要修复的记录")
            return True
        
        print(f"📊 找到 {total_records} 条需要修复的记录")
        
        repaired_count = 0
        failed_count = 0
        
        for i, (content_id, title, content, keywords_str) in enumerate(records):
            try:
                print(f"🔧 修复记录 {i+1}/{total_records} (ID: {content_id})")
                
                # 处理空值
                title = title or ''
                content = content or ''
                
                # 解析关键词
                keywords = []
                if keywords_str:
                    try:
                        keywords = json.loads(keywords_str)
                    except (json.JSONDecodeError, TypeError):
                        keywords = []
                
                # 重新计算统计数据
                stats = stats_calculator.calculate_all_stats(content, title, keywords)
                
                # 更新数据库
                cursor.execute("""
                    UPDATE generated_contents 
                    SET word_count = ?,
                        char_count = ?,
                        sentence_count = ?,
                        paragraph_count = ?,
                        quality_score = ?,
                        quality_details = ?,
                        seo_score = ?,
                        seo_details = ?,
                        extracted_keywords = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (
                    stats['word_count'],
                    stats['char_count'],
                    stats['sentence_count'],
                    stats['paragraph_count'],
                    stats['quality_score'],
                    json.dumps(stats['quality_details'], ensure_ascii=False),
                    stats['seo_score'],
                    json.dumps(stats['seo_details'], ensure_ascii=False),
                    json.dumps(stats['seo_details'].get('details', {}).get('primary_keywords', []), ensure_ascii=False),
                    datetime.now().isoformat(),
                    content_id
                ))
                
                repaired_count += 1
                
                # 显示进度
                if (i + 1) % 10 == 0 or i == total_records - 1:
                    print(f"📈 进度: {i+1}/{total_records} ({(i+1)/total_records*100:.1f}%)")
                
            except Exception as e:
                print(f"❌ 修复记录 {content_id} 失败: {e}")
                failed_count += 1
        
        # 提交更改
        conn.commit()
        conn.close()
        
        print(f"\n🎉 修复完成!")
        print(f"✅ 成功修复: {repaired_count} 条记录")
        print(f"❌ 修复失败: {failed_count} 条记录")
        print(f"📊 成功率: {repaired_count/(repaired_count+failed_count)*100:.1f}%")
        
        return True
        
    except Exception as e:
        print(f"❌ 修复过程失败: {e}")
        return False


def verify_repair_results():
    """验证修复结果"""
    try:
        db_path = project_root / 'data' / 'autograph.db'
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        print("\n🔍 验证修复结果...")
        
        # 统计修复后的数据
        cursor.execute("""
            SELECT 
                COUNT(*) as total_records,
                COUNT(CASE WHEN word_count > 0 THEN 1 END) as has_word_count,
                COUNT(CASE WHEN quality_score > 0 THEN 1 END) as has_quality_score,
                COUNT(CASE WHEN seo_score > 0 THEN 1 END) as has_seo_score,
                COUNT(CASE WHEN char_count > 0 THEN 1 END) as has_char_count,
                AVG(word_count) as avg_word_count,
                AVG(quality_score) as avg_quality_score,
                AVG(seo_score) as avg_seo_score
            FROM generated_contents 
            WHERE (is_deleted = 0 OR is_deleted IS NULL)
        """)
        
        result = cursor.fetchone()
        
        if result:
            total, has_word, has_quality, has_seo, has_char, avg_word, avg_quality, avg_seo = result
            
            print(f"📊 统计结果:")
            print(f"  总记录数: {total}")
            print(f"  有字数统计: {has_word}/{total} ({has_word/total*100:.1f}%)")
            print(f"  有质量评分: {has_quality}/{total} ({has_quality/total*100:.1f}%)")
            print(f"  有SEO评分: {has_seo}/{total} ({has_seo/total*100:.1f}%)")
            print(f"  有字符统计: {has_char}/{total} ({has_char/total*100:.1f}%)")
            print(f"  平均字数: {avg_word:.1f}")
            print(f"  平均质量评分: {avg_quality:.1f}")
            print(f"  平均SEO评分: {avg_seo:.1f}")
        
        # 检查仍有问题的记录
        cursor.execute("""
            SELECT id, title, word_count, quality_score, seo_score
            FROM generated_contents 
            WHERE (is_deleted = 0 OR is_deleted IS NULL)
            AND (word_count = 0 OR word_count IS NULL 
                 OR quality_score = 0 OR quality_score IS NULL)
            LIMIT 5
        """)
        
        problem_records = cursor.fetchall()
        
        if problem_records:
            print(f"\n⚠️ 仍有问题的记录 (前5条):")
            for record in problem_records:
                content_id, title, word_count, quality_score, seo_score = record
                title_short = title[:30] + '...' if len(title) > 30 else title
                print(f"  ID {content_id}: {title_short} (字数:{word_count}, 质量:{quality_score}, SEO:{seo_score})")
        else:
            print("\n✅ 所有记录都已正确修复!")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 验证失败: {e}")
        return False


def show_sample_records():
    """显示修复后的示例记录"""
    try:
        db_path = project_root / 'data' / 'autograph.db'
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        print("\n📋 修复后的示例记录:")
        
        cursor.execute("""
            SELECT id, title, word_count, char_count, quality_score, seo_score, quality_details
            FROM generated_contents 
            WHERE (is_deleted = 0 OR is_deleted IS NULL)
            AND word_count > 0 AND quality_score > 0
            ORDER BY updated_at DESC
            LIMIT 3
        """)
        
        records = cursor.fetchall()
        
        for i, record in enumerate(records, 1):
            content_id, title, word_count, char_count, quality_score, seo_score, quality_details = record
            title_short = title[:40] + '...' if len(title) > 40 else title
            
            print(f"\n{i}. ID {content_id}: {title_short}")
            print(f"   字数: {word_count}, 字符: {char_count}")
            print(f"   质量评分: {quality_score:.1f}, SEO评分: {seo_score:.1f}")
            
            # 显示质量详情
            if quality_details:
                try:
                    details = json.loads(quality_details)
                    if 'details' in details:
                        detail_info = details['details']
                        print(f"   详情: 句子数={detail_info.get('sentence_count', 0)}, 段落数={detail_info.get('paragraph_count', 0)}")
                except (json.JSONDecodeError, KeyError):
                    pass
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 显示示例失败: {e}")
        return False


def main():
    """主函数"""
    print("🚀 内容统计数据修复工具")
    print("=" * 50)
    
    # 执行修复
    if repair_content_stats():
        # 验证修复结果
        verify_repair_results()
        
        # 显示示例记录
        show_sample_records()
        
        print("\n🎯 修复完成! 现在可以测试前端数据显示功能了。")
    else:
        print("❌ 修复失败，请检查错误信息")


if __name__ == "__main__":
    main()