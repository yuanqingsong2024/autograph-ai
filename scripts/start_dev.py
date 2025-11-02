#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
开发环境启动脚本

同时启动前端和后端服务
"""

import os
import sys
import subprocess
import time
import signal
from pathlib import Path
from threading import Thread

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

class ServiceManager:
    """服务管理器"""
    
    def __init__(self):
        self.processes = []
        self.running = True
        
    def start_backend(self):
        """启动后端服务"""
        print("🚀 启动后端服务...")
        
        try:
            # 切换到后端目录
            backend_dir = project_root / 'backend'
            
            # 检查依赖
            requirements_file = backend_dir / 'requirements.txt'
            if requirements_file.exists():
                print("📦 检查后端依赖...")
                # 这里可以添加依赖检查逻辑
            
            # 启动后端
            cmd = [sys.executable, 'main.py']
            process = subprocess.Popen(
                cmd,
                cwd=backend_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            self.processes.append(('backend', process))
            
            # 实时输出日志
            def log_output():
                for line in iter(process.stdout.readline, ''):
                    if self.running:
                        print(f"[后端] {line.rstrip()}")
                    else:
                        break
            
            Thread(target=log_output, daemon=True).start()
            
            print("✅ 后端服务启动成功 (http://localhost:8888)")
            
        except Exception as e:
            print(f"❌ 后端服务启动失败: {e}")
    
    def start_frontend(self):
        """启动前端服务"""
        print("🚀 启动前端服务...")
        
        try:
            # 切换到前端目录
            frontend_dir = project_root / 'frontend'
            
            # 检查 node_modules
            node_modules = frontend_dir / 'node_modules'
            if not node_modules.exists():
                print("📦 安装前端依赖...")
                install_process = subprocess.run(
                    ['npm', 'install'],
                    cwd=frontend_dir,
                    capture_output=True,
                    text=True
                )
                
                if install_process.returncode != 0:
                    print(f"❌ 前端依赖安装失败: {install_process.stderr}")
                    return
                
                print("✅ 前端依赖安装完成")
            
            # 启动前端开发服务器
            cmd = ['npm', 'run', 'dev']
            process = subprocess.Popen(
                cmd,
                cwd=frontend_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            self.processes.append(('frontend', process))
            
            # 实时输出日志
            def log_output():
                for line in iter(process.stdout.readline, ''):
                    if self.running:
                        print(f"[前端] {line.rstrip()}")
                    else:
                        break
            
            Thread(target=log_output, daemon=True).start()
            
            print("✅ 前端服务启动成功 (http://localhost:5173)")
            
        except Exception as e:
            print(f"❌ 前端服务启动失败: {e}")
    
    def start_streamlit(self):
        """启动 Streamlit MVP 版本"""
        print("🚀 启动 Streamlit MVP...")
        
        try:
            cmd = [sys.executable, '-m', 'streamlit', 'run', 'app.py', '--server.port=8501']
            process = subprocess.Popen(
                cmd,
                cwd=project_root,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            self.processes.append(('streamlit', process))
            
            # 实时输出日志
            def log_output():
                for line in iter(process.stdout.readline, ''):
                    if self.running:
                        print(f"[Streamlit] {line.rstrip()}")
                    else:
                        break
            
            Thread(target=log_output, daemon=True).start()
            
            print("✅ Streamlit 服务启动成功 (http://localhost:8501)")
            
        except Exception as e:
            print(f"❌ Streamlit 服务启动失败: {e}")
    
    def check_services(self):
        """检查服务状态"""
        print("\n📊 服务状态检查:")
        
        # 检查后端
        try:
            import requests
            response = requests.get('http://localhost:8888/api/health', timeout=5)
            if response.status_code == 200:
                print("✅ 后端服务: 正常运行")
            else:
                print("⚠️ 后端服务: 响应异常")
        except:
            print("❌ 后端服务: 无法连接")
        
        # 检查前端
        try:
            import requests
            response = requests.get('http://localhost:5173', timeout=5)
            if response.status_code == 200:
                print("✅ 前端服务: 正常运行")
            else:
                print("⚠️ 前端服务: 响应异常")
        except:
            print("❌ 前端服务: 无法连接")
        
        # 检查 Streamlit
        try:
            import requests
            response = requests.get('http://localhost:8501', timeout=5)
            if response.status_code == 200:
                print("✅ Streamlit: 正常运行")
            else:
                print("⚠️ Streamlit: 响应异常")
        except:
            print("❌ Streamlit: 无法连接")
    
    def stop_all_services(self):
        """停止所有服务"""
        print("\n🛑 正在停止所有服务...")
        self.running = False
        
        for name, process in self.processes:
            try:
                print(f"停止 {name} 服务...")
                process.terminate()
                
                # 等待进程结束
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    print(f"强制终止 {name} 服务...")
                    process.kill()
                    
            except Exception as e:
                print(f"停止 {name} 服务时出错: {e}")
        
        print("✅ 所有服务已停止")

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Autograph.ai 开发环境启动工具')
    parser.add_argument('--mode', choices=['full', 'backend', 'frontend', 'streamlit'], 
                       default='full', help='启动模式')
    parser.add_argument('--check', action='store_true', help='检查服务状态')
    
    args = parser.parse_args()
    
    service_manager = ServiceManager()
    
    # 设置信号处理
    def signal_handler(signum, frame):
        service_manager.stop_all_services()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("🎉 Autograph.ai 开发环境启动工具")
    print("=" * 50)
    
    try:
        if args.mode == 'full':
            print("🚀 启动完整开发环境...")
            service_manager.start_backend()
            time.sleep(3)  # 等待后端启动
            service_manager.start_frontend()
            time.sleep(2)  # 等待前端启动
            service_manager.start_streamlit()
            
        elif args.mode == 'backend':
            service_manager.start_backend()
            
        elif args.mode == 'frontend':
            service_manager.start_frontend()
            
        elif args.mode == 'streamlit':
            service_manager.start_streamlit()
        
        # 等待服务启动完成
        time.sleep(5)
        
        # 检查服务状态
        if args.check or args.mode == 'full':
            service_manager.check_services()
        
        print("\n🎯 服务访问地址:")
        if args.mode in ['full', 'backend']:
            print("  - 后端 API: http://localhost:8888")
            print("  - API 文档: http://localhost:8888/docs")
        if args.mode in ['full', 'frontend']:
            print("  - 前端界面: http://localhost:5173")
        if args.mode in ['full', 'streamlit']:
            print("  - Streamlit: http://localhost:8501")
        
        print("\n💡 按 Ctrl+C 停止所有服务")
        
        # 保持运行
        while service_manager.running:
            time.sleep(1)
            
    except KeyboardInterrupt:
        service_manager.stop_all_services()
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        service_manager.stop_all_services()

if __name__ == "__main__":
    main()