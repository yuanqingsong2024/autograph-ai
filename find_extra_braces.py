#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查找多余的大括号
"""
import re

def find_extra_braces():
    """查找多余的大括号"""
    print("🔍 查找多余的大括号")
    print("=" * 50)
    
    with open('frontend/src/views/Settings.vue', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取script部分
    script_match = re.search(r'<script[^>]*>(.*?)</script>', content, re.DOTALL)
    if not script_match:
        print("❌ 未找到script部分")
        return
    
    script_content = script_match.group(1)
    lines = script_content.split('\n')
    
    # 跟踪大括号
    brace_stack = []
    brace_count = 0
    
    print("🔍 分析大括号匹配:")
    
    for i, line in enumerate(lines, 1):
        line_stripped = line.strip()
        
        # 计算这一行的大括号
        open_braces = line.count('{')
        close_braces = line.count('}')
        
        if open_braces > 0 or close_braces > 0:
            brace_count += open_braces - close_braces
            print(f"第{i:4d}行: {open_braces:2d}开 {close_braces:2d}闭 | 累计: {brace_count:3d} | {line_stripped[:80]}")
            
            # 如果累计为负数，说明有多余的闭合括号
            if brace_count < 0:
                print(f"  ⚠️  第{i}行后出现多余的闭合括号！")
    
    print(f"\n📊 最终统计:")
    total_open = script_content.count('{')
    total_close = script_content.count('}')
    print(f"  • 总开括号: {total_open}")
    print(f"  • 总闭括号: {total_close}")
    print(f"  • 差值: {total_open - total_close}")
    
    if total_open != total_close:
        print(f"\n🔍 查找可能的问题区域:")
        
        # 查找kuaishou配置区域
        kuaishou_start = script_content.find('kuaishou: {')
        if kuaishou_start != -1:
            kuaishou_end = script_content.find('})\\n\\n// 数据库配置', kuaishou_start)
            if kuaishou_end == -1:
                kuaishou_end = script_content.find('})\\n// 数据库配置', kuaishou_start)
            if kuaishou_end == -1:
                kuaishou_end = script_content.find('// 数据库配置', kuaishou_start)
            
            if kuaishou_end != -1:
                kuaishou_section = script_content[kuaishou_start:kuaishou_end + 2]
                kuaishou_open = kuaishou_section.count('{')
                kuaishou_close = kuaishou_section.count('}')
                print(f"  • kuaishou配置区域: {kuaishou_open}开 {kuaishou_close}闭")
                
                if kuaishou_open != kuaishou_close:
                    print("    ⚠️  kuaishou配置区域大括号不匹配")
                    print("    内容预览:")
                    print(kuaishou_section[-200:])

if __name__ == "__main__":
    find_extra_braces()