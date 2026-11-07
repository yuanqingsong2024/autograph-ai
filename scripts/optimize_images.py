#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片压缩优化脚本
- 压缩大图片（>1MB）到合理尺寸
- 保持视觉质量，优化文件大小
"""

import os
import sys
from pathlib import Path
from PIL import Image

# 设置控制台输出编码为 UTF-8
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def optimize_image(image_path, max_width=1920, max_height=1080, quality=85):
    """
    优化图片：调整尺寸并压缩
    
    Args:
        image_path: 图片路径
        max_width: 最大宽度
        max_height: 最大高度
        quality: JPEG 质量 (1-100)
    """
    try:
        # 打开图片
        img = Image.open(image_path)
        original_size = os.path.getsize(image_path)
        
        # 获取原始尺寸
        width, height = img.size
        
        # 计算新尺寸（保持宽高比）
        if width > max_width or height > max_height:
            ratio = min(max_width / width, max_height / height)
            new_width = int(width * ratio)
            new_height = int(height * ratio)
            
            # 调整尺寸（使用高质量重采样）
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            print(f"  调整尺寸: {width}x{height} -> {new_width}x{new_height}")
        
        # 保存优化后的图片
        image_path_str = str(image_path)
        if image_path_str.lower().endswith('.png'):
            # PNG 优化
            img.save(image_path_str, 'PNG', optimize=True)
        else:
            # JPEG 优化
            img.save(image_path_str, 'JPEG', quality=quality, optimize=True)
        
        new_size = os.path.getsize(image_path)
        reduction = ((original_size - new_size) / original_size) * 100
        
        print(f"  压缩: {original_size/1024/1024:.2f}MB -> {new_size/1024/1024:.2f}MB (减少 {reduction:.1f}%)")
        
        return True
    except Exception as e:
        print(f"  错误: {e}")
        return False

def main():
    """主函数：扫描并优化大图片"""
    
    # 项目根目录
    project_root = Path(__file__).parent.parent
    frontend_dir = project_root / "frontend"
    
    # 需要优化的图片列表
    # 注意：public/app-logo.png 与 public/logo3|logo4|Gemini_Generaten|login-bg-ai-tech|login-bg-light.png
    # 已于 PERF-PURGE-IMG-01 删除（全仓运行时零引用），不要再加回本列表。
    images_to_optimize = [
        # 登录背景图（最大）
        frontend_dir / "src/assets/login.png",
        # Logo 图片（Navbar.vue 运行时引用 /logo.png，保留）
        frontend_dir / "public/logo.png",
    ]
    
    print("🖼️  开始图片优化...\n")
    
    total_original = 0
    total_optimized = 0
    success_count = 0
    
    for img_path in images_to_optimize:
        if not img_path.exists():
            print(f"⚠️  文件不存在: {img_path.name}")
            continue
        
        original_size = os.path.getsize(img_path)
        total_original += original_size
        
        print(f"📦 优化: {img_path.name}")
        
        # 根据文件类型设置不同的优化参数
        if "login" in img_path.name.lower():
            # 登录背景图：适合网页显示的尺寸
            success = optimize_image(img_path, max_width=1920, max_height=1080, quality=85)
        elif "logo" in img_path.name.lower() or "app-logo" in img_path.name.lower():
            # Logo 图：保持较高分辨率但压缩质量
            success = optimize_image(img_path, max_width=1000, max_height=1000, quality=90)
        else:
            # 其他图片
            success = optimize_image(img_path, max_width=1920, max_height=1080, quality=85)
        
        if success:
            success_count += 1
            total_optimized += os.path.getsize(img_path)
        
        print()
    
    # 输出总结
    print("=" * 60)
    print(f"✅ 优化完成: {success_count}/{len(images_to_optimize)} 个文件")
    print(f"📊 总体积: {total_original/1024/1024:.2f}MB -> {total_optimized/1024/1024:.2f}MB")
    
    if total_original > 0:
        total_reduction = ((total_original - total_optimized) / total_original) * 100
        print(f"💾 节省空间: {(total_original - total_optimized)/1024/1024:.2f}MB ({total_reduction:.1f}%)")
    
    print("\n💡 提示: 构建后的图片（dist/、dist-electron/）会在下次构建时自动更新")

if __name__ == "__main__":
    main()
