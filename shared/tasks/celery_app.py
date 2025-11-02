#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Celery应用配置

配置异步任务队列和消息代理
"""

import os
from celery import Celery
from kombu import Queue

# Redis配置
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))
REDIS_DB = int(os.getenv('REDIS_DB', '0'))
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')

# 构建Redis URL
if REDIS_PASSWORD:
    REDIS_URL = f'redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}'
else:
    REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}'

# 创建Celery应用
celery_app = Celery('autograph_ai')

# Celery配置
celery_app.conf.update(
    # 消息代理配置
    broker_url=REDIS_URL,
    result_backend=REDIS_URL,
    
    # 任务序列化
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
    
    # 任务路由
    task_routes={
        'autograph_ai.data_collection.*': {'queue': 'data_collection'},
        'autograph_ai.content_generation.*': {'queue': 'content_generation'},
        'autograph_ai.publishing.*': {'queue': 'publishing'},
        'autograph_ai.analytics.*': {'queue': 'analytics'},
    },
    
    # 队列配置
    task_default_queue='default',
    task_queues=(
        Queue('default', routing_key='default'),
        Queue('data_collection', routing_key='data_collection'),
        Queue('content_generation', routing_key='content_generation'),
        Queue('publishing', routing_key='publishing'),
        Queue('analytics', routing_key='analytics'),
        Queue('high_priority', routing_key='high_priority'),
    ),
    
    # 工作进程配置
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_max_tasks_per_child=1000,
    
    # 任务执行配置
    task_soft_time_limit=300,  # 5分钟软限制
    task_time_limit=600,       # 10分钟硬限制
    task_reject_on_worker_lost=True,
    
    # 结果后端配置
    result_expires=3600,  # 结果保存1小时
    result_backend_transport_options={
        'master_name': 'mymaster',
        'visibility_timeout': 3600,
    },
    
    # 监控配置
    worker_send_task_events=True,
    task_send_sent_event=True,
    
    # 重试配置
    task_default_retry_delay=60,  # 默认重试延迟60秒
    task_max_retries=3,           # 默认最大重试3次
    
    # 任务压缩
    task_compression='gzip',
    result_compression='gzip',
)

# 自动发现任务
celery_app.autodiscover_tasks([
    'data_collection.tasks',
    'ai_engine.tasks', 
    'publisher.tasks',
    'shared.tasks'
])

# 任务状态常量
class TaskStatus:
    PENDING = 'PENDING'
    STARTED = 'STARTED'
    SUCCESS = 'SUCCESS'
    FAILURE = 'FAILURE'
    RETRY = 'RETRY'
    REVOKED = 'REVOKED'

# 队列优先级
class QueuePriority:
    HIGH = 'high_priority'
    DEFAULT = 'default'
    DATA_COLLECTION = 'data_collection'
    CONTENT_GENERATION = 'content_generation'
    PUBLISHING = 'publishing'
    ANALYTICS = 'analytics'

@celery_app.task(bind=True)
def debug_task(self):
    """调试任务"""
    print(f'Request: {self.request!r}')
    return 'Debug task completed'

if __name__ == '__main__':
    celery_app.start()