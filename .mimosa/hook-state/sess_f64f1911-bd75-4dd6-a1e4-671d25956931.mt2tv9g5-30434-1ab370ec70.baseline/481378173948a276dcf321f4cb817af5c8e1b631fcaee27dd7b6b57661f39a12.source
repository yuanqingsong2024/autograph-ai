#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Celery启动脚本

用于启动Celery工作进程和监控
"""

import os
import sys
import subprocess
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def check_redis_connection():
    """检查Redis连接"""
    try:
        import redis
        
        redis_host = os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(os.getenv('REDIS_PORT', '6379'))
        redis_db = int(os.getenv('REDIS_DB', '0'))
        redis_password = os.getenv('REDIS_PASSWORD', '')
        
        # 创建Redis连接
        if redis_password:
            r = redis.Redis(host=redis_host, port=redis_port, db=redis_db, password=redis_password)
        else:
            r = redis.Redis(host=redis_host, port=redis_port, db=redis_db)
        
        # 测试连接
        r.ping()
        print(f"✅ Redis连接成功: {redis_host}:{redis_port}")
        return True
        
    except ImportError:
        print("❌ 未安装redis包，请运行: pip install redis")
        return False
    except Exception as e:
        print(f"❌ Redis连接失败: {e}")
        print("💡 请确保Redis服务正在运行，或检查连接配置")
        return False

def start_celery_worker():
    """启动Celery工作进程"""
    try:
        print("🚀 启动Celery工作进程...")
        
        # Celery工作进程命令
        cmd = [
            sys.executable, '-m', 'celery',
            'worker',
            '-A', 'shared.tasks.celery_app',
            '--loglevel=info',
            '--concurrency=2',
            '--queues=default,data_collection,content_generation,publishing,analytics'
        ]
        
        # 在Windows上添加pool参数
        if os.name == 'nt':
            cmd.extend(['--pool=solo'])
        
        print(f"执行命令: {' '.join(cmd)}")
        
        # 启动进程
        process = subprocess.Popen(cmd, cwd=project_root)
        
        print(f"✅ Celery工作进程已启动，PID: {process.pid}")
        print("💡 按 Ctrl+C 停止工作进程")
        
        # 等待进程结束
        process.wait()
        
    except KeyboardInterrupt:
        print("\n🛑 收到停止信号，正在关闭Celery工作进程...")
        if 'process' in locals():
            process.terminate()
    except Exception as e:
        print(f"❌ 启动Celery工作进程失败: {e}")

def start_celery_beat():
    """启动Celery定时任务调度器"""
    try:
        print("🚀 启动Celery定时任务调度器...")
        
        cmd = [
            sys.executable, '-m', 'celery',
            'beat',
            '-A', 'shared.tasks.celery_app',
            '--loglevel=info'
        ]
        
        print(f"执行命令: {' '.join(cmd)}")
        
        process = subprocess.Popen(cmd, cwd=project_root)
        
        print(f"✅ Celery定时任务调度器已启动，PID: {process.pid}")
        
        process.wait()
        
    except KeyboardInterrupt:
        print("\n🛑 收到停止信号，正在关闭定时任务调度器...")
        if 'process' in locals():
            process.terminate()
    except Exception as e:
        print(f"❌ 启动定时任务调度器失败: {e}")

def start_celery_flower():
    """启动Celery监控面板"""
    try:
        print("🚀 启动Celery监控面板...")
        
        cmd = [
            sys.executable, '-m', 'celery',
            'flower',
            '-A', 'shared.tasks.celery_app',
            '--port=5555'
        ]
        
        print(f"执行命令: {' '.join(cmd)}")
        
        process = subprocess.Popen(cmd, cwd=project_root)
        
        print(f"✅ Celery监控面板已启动，PID: {process.pid}")
        print("🌐 访问地址: http://localhost:5555")
        
        process.wait()
        
    except KeyboardInterrupt:
        print("\n🛑 收到停止信号，正在关闭监控面板...")
        if 'process' in locals():
            process.terminate()
    except Exception as e:
        print(f"❌ 启动监控面板失败: {e}")

def test_celery_tasks():
    """测试Celery任务"""
    try:
        print("🧪 测试Celery任务...")
        
        from shared.tasks.test_tasks import test_basic_task, test_data_collection_task
        
        # 测试基础任务
        print("测试基础任务...")
        result = test_basic_task.delay("Hello from Celery!")
        print(f"任务ID: {result.id}")
        print(f"任务结果: {result.get(timeout=10)}")
        
        # 测试数据采集任务
        print("测试数据采集任务...")
        result = test_data_collection_task.delay(['Python', 'Celery'], 'test')
        print(f"任务ID: {result.id}")
        print(f"任务结果: {result.get(timeout=10)}")
        
        print("✅ 任务测试完成")
        
    except Exception as e:
        print(f"❌ 任务测试失败: {e}")

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Celery管理工具')
    parser.add_argument('command', choices=['worker', 'beat', 'flower', 'test'], 
                       help='要执行的命令')
    parser.add_argument('--check-redis', action='store_true', 
                       help='检查Redis连接')
    
    args = parser.parse_args()
    
    # 检查Redis连接
    if args.check_redis or args.command != 'test':
        if not check_redis_connection():
            print("❌ Redis连接失败，无法启动Celery")
            sys.exit(1)
    
    # 执行命令
    if args.command == 'worker':
        start_celery_worker()
    elif args.command == 'beat':
        start_celery_beat()
    elif args.command == 'flower':
        start_celery_flower()
    elif args.command == 'test':
        test_celery_tasks()

if __name__ == "__main__":
    main()