#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
重试管理器

提供任务重试策略和错误处理机制
"""

import time
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from celery.exceptions import Retry
from .celery_app import celery_app

class RetryStrategy:
    """重试策略基类"""
    
    def get_delay(self, retry_count: int) -> int:
        """获取重试延迟时间"""
        raise NotImplementedError
    
    def should_retry(self, retry_count: int, max_retries: int, exception: Exception) -> bool:
        """判断是否应该重试"""
        return retry_count < max_retries

class FixedDelayStrategy(RetryStrategy):
    """固定延迟重试策略"""
    
    def __init__(self, delay: int = 60):
        self.delay = delay
    
    def get_delay(self, retry_count: int) -> int:
        return self.delay

class ExponentialBackoffStrategy(RetryStrategy):
    """指数退避重试策略"""
    
    def __init__(self, base_delay: int = 60, max_delay: int = 3600, multiplier: float = 2.0):
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.multiplier = multiplier
    
    def get_delay(self, retry_count: int) -> int:
        delay = self.base_delay * (self.multiplier ** retry_count)
        return min(int(delay), self.max_delay)

class LinearBackoffStrategy(RetryStrategy):
    """线性退避重试策略"""
    
    def __init__(self, base_delay: int = 60, increment: int = 30, max_delay: int = 1800):
        self.base_delay = base_delay
        self.increment = increment
        self.max_delay = max_delay
    
    def get_delay(self, retry_count: int) -> int:
        delay = self.base_delay + (self.increment * retry_count)
        return min(delay, self.max_delay)

class RandomJitterStrategy(RetryStrategy):
    """随机抖动重试策略"""
    
    def __init__(self, base_delay: int = 60, jitter_range: int = 30):
        self.base_delay = base_delay
        self.jitter_range = jitter_range
    
    def get_delay(self, retry_count: int) -> int:
        jitter = random.randint(-self.jitter_range, self.jitter_range)
        return max(1, self.base_delay + jitter)

class RetryManager:
    """重试管理器"""
    
    def __init__(self):
        self.strategies = {
            'fixed': FixedDelayStrategy(),
            'exponential': ExponentialBackoffStrategy(),
            'linear': LinearBackoffStrategy(),
            'random': RandomJitterStrategy()
        }
        
        # 不同类型错误的重试策略
        self.error_strategies = {
            'network': ExponentialBackoffStrategy(base_delay=30, max_delay=1800),
            'rate_limit': LinearBackoffStrategy(base_delay=300, increment=300, max_delay=3600),
            'temporary': FixedDelayStrategy(delay=60),
            'api_error': ExponentialBackoffStrategy(base_delay=60, max_delay=3600),
            'database': FixedDelayStrategy(delay=30)
        }
        
        # 不可重试的错误类型
        self.non_retryable_errors = {
            'authentication_error',
            'permission_denied',
            'invalid_input',
            'not_found',
            'validation_error'
        }
    
    def get_retry_strategy(self, strategy_name: str) -> RetryStrategy:
        """获取重试策略"""
        return self.strategies.get(strategy_name, self.strategies['fixed'])
    
    def should_retry_error(self, error_type: str, exception: Exception) -> bool:
        """判断错误是否可以重试"""
        if error_type in self.non_retryable_errors:
            return False
        
        # 检查特定异常类型
        if isinstance(exception, (KeyboardInterrupt, SystemExit)):
            return False
        
        return True
    
    def get_error_strategy(self, error_type: str) -> RetryStrategy:
        """根据错误类型获取重试策略"""
        return self.error_strategies.get(error_type, self.strategies['exponential'])
    
    def execute_with_retry(self,
                          func: Callable,
                          args: tuple = (),
                          kwargs: dict = None,
                          max_retries: int = 3,
                          strategy: str = 'exponential',
                          error_type: str = 'general',
                          on_retry: Callable = None,
                          on_failure: Callable = None) -> Any:
        """
        执行函数并处理重试
        
        Args:
            func: 要执行的函数
            args: 位置参数
            kwargs: 关键字参数
            max_retries: 最大重试次数
            strategy: 重试策略
            error_type: 错误类型
            on_retry: 重试时的回调函数
            on_failure: 失败时的回调函数
            
        Returns:
            函数执行结果
        """
        kwargs = kwargs or {}
        retry_count = 0
        last_exception = None
        
        # 获取重试策略
        if error_type in self.error_strategies:
            retry_strategy = self.get_error_strategy(error_type)
        else:
            retry_strategy = self.get_retry_strategy(strategy)
        
        while retry_count <= max_retries:
            try:
                return func(*args, **kwargs)
                
            except Exception as e:
                last_exception = e
                
                # 检查是否可以重试
                if not self.should_retry_error(error_type, e):
                    if on_failure:
                        on_failure(e, retry_count)
                    raise e
                
                # 检查是否达到最大重试次数
                if retry_count >= max_retries:
                    if on_failure:
                        on_failure(e, retry_count)
                    raise e
                
                # 计算延迟时间
                delay = retry_strategy.get_delay(retry_count)
                
                # 执行重试回调
                if on_retry:
                    on_retry(e, retry_count, delay)
                
                # 等待后重试
                time.sleep(delay)
                retry_count += 1
        
        # 如果所有重试都失败了
        if on_failure:
            on_failure(last_exception, retry_count)
        raise last_exception
    
    def create_retry_decorator(self,
                             max_retries: int = 3,
                             strategy: str = 'exponential',
                             error_type: str = 'general'):
        """
        创建重试装饰器
        
        Args:
            max_retries: 最大重试次数
            strategy: 重试策略
            error_type: 错误类型
            
        Returns:
            装饰器函数
        """
        def decorator(func):
            def wrapper(*args, **kwargs):
                return self.execute_with_retry(
                    func=func,
                    args=args,
                    kwargs=kwargs,
                    max_retries=max_retries,
                    strategy=strategy,
                    error_type=error_type
                )
            return wrapper
        return decorator
    
    def create_celery_retry_decorator(self,
                                    max_retries: int = 3,
                                    strategy: str = 'exponential',
                                    error_type: str = 'general'):
        """
        创建Celery任务重试装饰器
        
        Args:
            max_retries: 最大重试次数
            strategy: 重试策略
            error_type: 错误类型
            
        Returns:
            装饰器函数
        """
        def decorator(task_func):
            def wrapper(self, *args, **kwargs):
                try:
                    return task_func(self, *args, **kwargs)
                    
                except Exception as e:
                    # 检查是否可以重试
                    if not self.should_retry_error(error_type, e):
                        raise e
                    
                    # 获取重试策略
                    if error_type in self.error_strategies:
                        retry_strategy = self.get_error_strategy(error_type)
                    else:
                        retry_strategy = self.get_retry_strategy(strategy)
                    
                    # 计算延迟时间
                    retry_count = self.request.retries
                    delay = retry_strategy.get_delay(retry_count)
                    
                    # 执行Celery重试
                    raise self.retry(
                        exc=e,
                        countdown=delay,
                        max_retries=max_retries
                    )
            
            return wrapper
        return decorator
    
    def log_retry_attempt(self, 
                         task_id: str,
                         exception: Exception,
                         retry_count: int,
                         delay: int):
        """记录重试尝试"""
        log_data = {
            'task_id': task_id,
            'exception': str(exception),
            'exception_type': type(exception).__name__,
            'retry_count': retry_count,
            'delay': delay,
            'timestamp': datetime.now().isoformat()
        }
        
        print(f"🔄 任务重试: {log_data}")
        
        # 这里可以添加更详细的日志记录逻辑
        # 比如写入数据库或发送到日志服务
    
    def get_retry_statistics(self) -> Dict[str, Any]:
        """获取重试统计信息"""
        # 这里可以实现从日志或数据库中获取重试统计
        # 目前返回模拟数据
        return {
            'total_retries': 0,
            'success_after_retry': 0,
            'failed_after_max_retries': 0,
            'retry_by_error_type': {},
            'average_retry_delay': 0
        }

# 全局重试管理器实例
retry_manager = RetryManager()

# 常用重试装饰器
network_retry = retry_manager.create_retry_decorator(
    max_retries=5,
    strategy='exponential',
    error_type='network'
)

api_retry = retry_manager.create_retry_decorator(
    max_retries=3,
    strategy='exponential',
    error_type='api_error'
)

database_retry = retry_manager.create_retry_decorator(
    max_retries=3,
    strategy='fixed',
    error_type='database'
)

rate_limit_retry = retry_manager.create_retry_decorator(
    max_retries=10,
    strategy='linear',
    error_type='rate_limit'
)