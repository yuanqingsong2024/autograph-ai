#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
前端依赖分析脚本
分析 package.json 中的依赖，识别未使用和可优化的包
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from collections import defaultdict

# 设置控制台输出编码为 UTF-8
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def read_package_json(file_path):
    """读取 package.json"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def search_imports(src_dir, package_name):
    """搜索包的导入语句"""
    patterns = [
        f'from "{package_name}"',
        f'from \'{package_name}\'',
        f'import "{package_name}"',
        f'import \'{package_name}\'',
        f'require("{package_name}")',
        f'require(\'{package_name}\')',
    ]
    
    found_files = []
    for pattern in patterns:
        try:
            result = subprocess.run(
                ['powershell', '-Command', 
                 f'Get-ChildItem -Path "{src_dir}" -Recurse -Include "*.vue","*.js","*.ts" | Select-String -Pattern "{pattern}" -SimpleMatch | Select-Object -ExpandProperty Path'],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.stdout.strip():
                found_files.extend(result.stdout.strip().split('\n'))
        except Exception as e:
            continue
    
    return list(set(found_files))

def analyze_dependencies(package_json_path, src_dir):
    """分析依赖使用情况"""
    data = read_package_json(package_json_path)
    dependencies = data.get('dependencies', {})
    
    # 分类依赖
    categorized = {
        '协同编辑': [],
        'Markdown': [],
        'Tiptap编辑器': [],
        'Electron': [],
        'UI框架': [],
        '工具库': [],
        '其他': []
    }
    
    for pkg in dependencies.keys():
        if 'collaboration' in pkg or pkg in ['yjs', 'y-websocket']:
            categorized['协同编辑'].append(pkg)
        elif 'markdown' in pkg or pkg in ['turndown']:
            categorized['Markdown'].append(pkg)
        elif '@tiptap' in pkg and 'collaboration' not in pkg:
            categorized['Tiptap编辑器'].append(pkg)
        elif 'electron' in pkg:
            categorized['Electron'].append(pkg)
        elif pkg in ['element-plus', '@element-plus/icons-vue', 'vue', 'vue-router', 'pinia', '@vueuse/core']:
            categorized['UI框架'].append(pkg)
        else:
            categorized['工具库'].append(pkg)
    
    return categorized, dependencies

def get_package_size(package_name):
    """获取包的大约大小（简化版，仅估算）"""
    # 常见包的大小估算（MB）
    size_estimates = {
        'yjs': 0.5,
        'y-websocket': 0.2,
        '@tiptap/extension-collaboration': 0.1,
        '@tiptap/extension-collaboration-cursor': 0.1,
        'markdown-it': 0.8,
        'turndown': 0.3,
        'electron-updater': 2.0,
        'express': 0.5,
        'jsonwebtoken': 0.5,
        'echarts': 3.0,
    }
    return size_estimates.get(package_name, 0.1)

def main():
    """主函数"""
    project_root = Path(__file__).parent.parent
    frontend_dir = project_root / "frontend"
    package_json = frontend_dir / "package.json"
    src_dir = frontend_dir / "src"
    
    print("=" * 70)
    print("前端依赖分析报告")
    print("=" * 70)
    print()
    
    categorized, dependencies = analyze_dependencies(package_json, src_dir)
    
    # 统计信息
    total_deps = len(dependencies)
    print(f"📊 依赖统计")
    print("-" * 70)
    print(f"运行时依赖总数: {total_deps}")
    print()
    
    # 按分类展示
    print("📋 依赖分类")
    print("-" * 70)
    for category, pkgs in categorized.items():
        if pkgs:
            print(f"\n{category} ({len(pkgs)} 个):")
            for pkg in pkgs:
                print(f"  - {pkg}")
    
    print()
    print("=" * 70)
    print("🔍 重点关注的依赖")
    print("-" * 70)
    print()
    
    # 协同编辑功能分析
    if categorized['协同编辑']:
        collab_size = sum(get_package_size(pkg) for pkg in categorized['协同编辑'])
        print(f"1. 协同编辑依赖 ({len(categorized['协同编辑'])} 个，约 {collab_size:.1f} MB)")
        for pkg in categorized['协同编辑']:
            print(f"   - {pkg}")
        print()
        print("   ⚠️ 分析:")
        print("   - 这些包用于多用户实时协同编辑")
        print("   - 如果目标用户是个人创作者，不需要协同编辑功能")
        print("   - 建议: 评估实际需求，如不需要可移除")
        print(f"   - 预期收益: -{collab_size:.1f} MB")
        print()
    
    # Markdown 工具分析
    if categorized['Markdown']:
        md_size = sum(get_package_size(pkg) for pkg in categorized['Markdown'])
        print(f"2. Markdown 工具 ({len(categorized['Markdown'])} 个，约 {md_size:.1f} MB)")
        for pkg in categorized['Markdown']:
            print(f"   - {pkg}")
        print()
        print("   ⚠️ 分析:")
        print("   - markdown-it: Markdown → HTML（用于预览）")
        print("   - turndown: HTML → Markdown（用于编辑器导出）")
        print("   - 建议: 检查是否同时需要双向转换")
        print("   - 如果只需要单向，可移除一个")
        print(f"   - 预期收益: 如移除 turndown，约 -0.3 MB")
        print()
    
    # Electron 自动更新分析
    if 'electron-updater' in dependencies:
        print("3. Electron 自动更新 (electron-updater，约 2.0 MB)")
        print("   - electron-updater")
        print()
        print("   ⚠️ 分析:")
        print("   - 用于 Electron 应用的自动更新功能")
        print("   - 如果不做公开分发，此功能可能用不上")
        print("   - 建议: 评估是否需要自动更新")
        print("   - 预期收益: 如移除，约 -2.0 MB")
        print()
    
    # Express 服务器分析
    if 'express' in dependencies:
        print("4. Express 服务器 (express，约 0.5 MB)")
        print("   - express")
        print()
        print("   ⚠️ 分析:")
        print("   - Electron 应用通常不需要内置 HTTP 服务器")
        print("   - 如果用于 OAuth 回调，可以使用更轻量的方案")
        print("   - 建议: 检查实际用途，考虑替代方案")
        print("   - 预期收益: 如移除，约 -0.5 MB")
        print()
    
    # JWT 分析
    if 'jsonwebtoken' in dependencies:
        print("5. JWT 处理 (jsonwebtoken，约 0.5 MB)")
        print("   - jsonwebtoken")
        print()
        print("   ⚠️ 分析:")
        print("   - 前端通常不需要生成 JWT，只需验证")
        print("   - 后端应该负责 JWT 的生成和签名")
        print("   - 建议: 检查是否真的需要在前端生成 JWT")
        print("   - 预期收益: 如移除，约 -0.5 MB")
        print()
    
    print("=" * 70)
    print("💡 优化建议总结")
    print("-" * 70)
    print()
    
    total_potential_savings = 0
    
    print("优先级排序:")
    print()
    print("🔴 高优先级（建议移除）")
    print("  1. electron-updater (2.0 MB) - 如果不做公开分发")
    total_potential_savings += 2.0
    
    print()
    print("🟡 中优先级（评估后决定）")
    if categorized['协同编辑']:
        collab_size = sum(get_package_size(pkg) for pkg in categorized['协同编辑'])
        print(f"  2. 协同编辑依赖 ({collab_size:.1f} MB) - 如果不需要多人协作")
        total_potential_savings += collab_size
    
    print(f"  3. jsonwebtoken (0.5 MB) - 如果只需验证不需生成")
    total_potential_savings += 0.5
    
    print(f"  4. express (0.5 MB) - 如果有更轻量的替代方案")
    total_potential_savings += 0.5
    
    print()
    print("🟢 低优先级（可选）")
    print("  5. turndown (0.3 MB) - 如果只需 Markdown → HTML")
    total_potential_savings += 0.3
    
    print()
    print("=" * 70)
    print(f"📈 预期总收益: 约 {total_potential_savings:.1f} MB")
    print("-" * 70)
    print("注意: 实际收益取决于功能需求评估")
    print("建议: 先评估功能使用情况，再决定是否移除")
    print()

if __name__ == "__main__":
    main()
