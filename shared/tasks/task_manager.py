#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
任务管理器

提供任务创建、监控、取消等功能
"""

import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from celery import current_app
from celery.result import AsyncResult
from .celery_app import celery_app, TaskStatus, QueuePriority

class TaskManager:
    """任务管理器"""
    
    def __init__(self):
        self.app = celery_app
    
    def create_task(self, 
                   task_name: str,
                   args: tuple = (),
                   kwargs: dict = None,
                   queue: str = QueuePriority.DEFAULT,
                   priority: int = 5,
                   eta: datetime = None,
                   countdown: int = None,
                   expires: datetime = None,
                   retry: bool = True,
                   max_retries: int = 3,
                   retry_delay: int = 60) -> str:
        """
        创建异步任务
        
        Args:
            task_name: 任务名称
            args: 位置参数
            kwargs: 关键字参数
            queue: 队列名称
            priority: 优先级(0-9, 9最高)
            eta: 指定执行时间
            countdown: 延迟执行秒数
            expires: 过期时间
            retry: 是否允许重试
            max_retries: 最大重试次数
            retry_delay: 重试延迟秒数
            
        Returns:
            任务ID
        """
        try:
            kwargs = kwargs or {}
            
            # 任务选项
            task_options = {
                'queue': queue,
                'priority': priority,
                'retry': retry,
                'max_retries': max_retries,
                'default_retry_delay': retry_delay
            }
            
            # 调度选项
            if eta:
                task_options['eta'] = eta
            elif countdown:
                task_options['countdown'] = countdown
            
            if expires:
                task_options['expires'] = expires
            
            # 发送任务
            result = self.app.send_task(
                task_name,
                args=args,
                kwargs=kwargs,
                **task_options
            )
            
            return result.id
            
        except Exception as e:
            print(f"❌ 创建任务失败: {e}")
            raise
    
    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务状态
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务状态信息
        """
        try:
            result = AsyncResult(task_id, app=self.app)
            
            status_info = {
                'task_id': task_id,
                'status': result.status,
                'result': result.result,
                'traceback': result.traceback,
                'date_done': result.date_done,
                'successful': result.successful(),
                'failed': result.failed(),
                'ready': result.ready()
            }
            
            # 获取任务信息
            if hasattr(result, 'info') and result.info:
                if isinstance(result.info, dict):
                    status_info.update(result.info)
                else:
                    status_info['info'] = str(result.info)
            
            return status_info
            
        except Exception as e:
            return {
                'task_id': task_id,
                'status': 'ERROR',
                'error': str(e)
            }
    
    def cancel_task(self, task_id: str, terminate: bool = False) -> bool:
        """
        取消任务
        
        Args:
            task_id: 任务ID
            terminate: 是否强制终止
            
        Returns:
            是否成功取消
        """
        try:
            result = AsyncResult(task_id, app=self.app)
            
            if terminate:
                result.revoke(terminate=True)
            else:
                result.revoke()
            
            return True
            
        except Exception as e:
            print(f"❌ 取消任务失败: {e}")
            return False
    
    def get_active_tasks(self) -> List[Dict[str, Any]]:
        """获取活跃任务列表"""
        try:
            inspect = self.app.control.inspect()
            active_tasks = inspect.active()
            
            if not active_tasks:
                return []
            
            tasks = []
            for worker, task_list in active_tasks.items():
                for task in task_list:
                    tasks.append({
                        'worker': worker,
                        'task_id': task['id'],
                        'name': task['name'],
                        'args': task['args'],
                        'kwargs': task['kwargs'],
                        'time_start': task.get('time_start'),
                        'acknowledged': task.get('acknowledged', False)
                    })
            
            return tasks
            
        except Exception as e:
            print(f"❌ 获取活跃任务失败: {e}")
            return []
    
    def get_scheduled_tasks(self) -> List[Dict[str, Any]]:
        """获取计划任务列表"""
        try:
            inspect = self.app.control.inspect()
            scheduled_tasks = inspect.scheduled()
            
            if not scheduled_tasks:
                return []
            
            tasks = []
            for worker, task_list in scheduled_tasks.items():
                for task in task_list:
                    tasks.append({
                        'worker': worker,
                        'task_id': task['request']['id'],
                        'name': task['request']['task'],
                        'args': task['request']['args'],
                        'kwargs': task['request']['kwargs'],
                        'eta': task['eta'],
                        'priority': task['priority']
                    })
            
            return tasks
            
        except Exception as e:
            print(f"❌ 获取计划任务失败: {e}")
            return []
    
    def get_worker_stats(self) -> Dict[str, Any]:
        """获取工作进程统计信息"""
        try:
            inspect = self.app.control.inspect()
            
            stats = {
                'workers': {},
                'queues': {},
                'total_workers': 0,
                'total_active_tasks': 0
            }
            
            # 获取工作进程统计
            worker_stats = inspect.stats()
            if worker_stats:
                for worker, stat in worker_stats.items():
                    stats['workers'][worker] = {
                        'pool': stat.get('pool', {}),
                        'rusage': stat.get('rusage', {}),
                        'total_tasks': stat.get('total', {})
                    }
                    stats['total_workers'] += 1
            
            # 获取活跃任务数
            active_tasks = inspect.active()
            if active_tasks:
                for worker, tasks in active_tasks.items():
                    stats['total_active_tasks'] += len(tasks)
            
            # 获取队列信息
            reserved_tasks = inspect.reserved()
            if reserved_tasks:
                for worker, tasks in reserved_tasks.items():
                    for task in tasks:
                        queue = task.get('delivery_info', {}).get('routing_key', 'default')
                        if queue not in stats['queues']:
                            stats['queues'][queue] = 0
                        stats['queues'][queue] += 1
            
            return stats
            
        except Exception as e:
            print(f"❌ 获取工作进程统计失败: {e}")
            return {}
    
    def purge_queue(self, queue_name: str) -> int:
        """
        清空队列
        
        Args:
            queue_name: 队列名称
            
        Returns:
            清空的任务数量
        """
        try:
            purged_count = self.app.control.purge()
            return purged_count or 0
            
        except Exception as e:
            print(f"❌ 清空队列失败: {e}")
            return 0
    
    def broadcast_task(self, 
                      task_name: str,
                      args: tuple = (),
                      kwargs: dict = None) -> List[str]:
        """
        广播任务到所有工作进程
        
        Args:
            task_name: 任务名称
            args: 位置参数
            kwargs: 关键字参数
            
        Returns:
            任务ID列表
        """
        try:
            kwargs = kwargs or {}
            
            # 获取活跃工作进程
            inspect = self.app.control.inspect()
            workers = inspect.ping()
            
            if not workers:
                return []
            
            task_ids = []
            for worker in workers.keys():
                result = self.app.send_task(
                    task_name,
                    args=args,
                    kwargs=kwargs,
                    queue=worker
                )
                task_ids.append(result.id)
            
            return task_ids
            
        except Exception as e:
            print(f"❌ 广播任务失败: {e}")
            return []
    
    def create_periodic_task(self,
                           name: str,
                           task_name: str,
                           schedule: Dict[str, Any],
                           args: tuple = (),
                           kwargs: dict = None,
                           enabled: bool = True) -> bool:
        """
        创建周期性任务
        
        Args:
            name: 任务名称
            task_name: 任务函数名
            schedule: 调度配置
            args: 位置参数
            kwargs: 关键字参数
            enabled: 是否启用
            
        Returns:
            是否创建成功
        """
        try:
            from django_celery_beat.models import PeriodicTask, IntervalSchedule, CrontabSchedule
            import json
            
            kwargs = kwargs or {}
            
            # 创建调度
            if 'interval' in schedule:
                interval_schedule, created = IntervalSchedule.objects.get_or_create(
                    every=schedule['interval']['every'],
                    period=schedule['interval']['period']
                )
                
                # 创建周期任务
                periodic_task, created = PeriodicTask.objects.get_or_create(
                    name=name,
                    defaults={
                        'task': task_name,
                        'interval': interval_schedule,
                        'args': json.dumps(args),
                        'kwargs': json.dumps(kwargs),
                        'enabled': enabled
                    }
                )
            
            elif 'crontab' in schedule:
                crontab_schedule, created = CrontabSchedule.objects.get_or_create(
                    **schedule['crontab']
                )
                
                # 创建周期任务
                periodic_task, created = PeriodicTask.objects.get_or_create(
                    name=name,
                    defaults={
                        'task': task_name,
                        'crontab': crontab_schedule,
                        'args': json.dumps(args),
                        'kwargs': json.dumps(kwargs),
                        'enabled': enabled
                    }
                )
            
            return True
            
        except ImportError:
            print("❌ 未安装django-celery-beat，无法创建周期任务")
            return False
        except Exception as e:
            print(f"❌ 创建周期任务失败: {e}")
            return False

# 全局任务管理器实例
task_manager = TaskManager()