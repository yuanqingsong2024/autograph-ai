"""
批量处理器
优化HTML解析和数据库操作的批量处理，提高性能和内存效率
"""
import asyncio
import logging
from typing import List, Dict, Any, Callable, Optional, TypeVar, Generic
from dataclasses import dataclass
from datetime import datetime
import gc

logger = logging.getLogger(__name__)

T = TypeVar('T')
R = TypeVar('R')


@dataclass
class BatchConfig:
    """批处理配置"""
    batch_size: int = 50  # 批次大小
    max_concurrent: int = 3  # 最大并发批次数
    enable_gc: bool = True  # 是否启用垃圾回收
    gc_threshold: int = 100  # 垃圾回收阈值


class BatchProcessor(Generic[T, R]):
    """批量处理器（泛型）"""
    
    def __init__(self, config: Optional[BatchConfig] = None):
        """
        初始化批量处理器
        
        Args:
            config: 批处理配置
        """
        self.config = config or BatchConfig()
        self._processed_count = 0
        self._failed_count = 0
        self._total_time = 0.0
        
        logger.info(
            f"批量处理器初始化: 批次大小={self.config.batch_size}, "
            f"最大并发={self.config.max_concurrent}"
        )
    
    async def process_batch(
        self,
        items: List[T],
        process_func: Callable[[List[T]], R],
        error_handler: Optional[Callable[[Exception, List[T]], None]] = None
    ) -> List[R]:
        """
        批量处理数据
        
        Args:
            items: 待处理的数据列表
            process_func: 处理函数，接收一批数据，返回处理结果
            error_handler: 错误处理函数（可选）
            
        Returns:
            处理结果列表
        """
        if not items:
            return []
        
        start_time = datetime.now()
        results = []
        
        # 分批处理
        batches = self._split_into_batches(items)
        logger.info(f"开始批量处理: {len(items)} 项，分为 {len(batches)} 批")
        
        # 使用信号量限制并发批次数
        semaphore = asyncio.Semaphore(self.config.max_concurrent)
        
        async def process_single_batch(batch_items: List[T], batch_idx: int):
            """处理单个批次"""
            async with semaphore:
                try:
                    batch_start = datetime.now()
                    
                    # 如果是同步函数，在线程池中执行
                    if asyncio.iscoroutinefunction(process_func):
                        result = await process_func(batch_items)
                    else:
                        loop = asyncio.get_event_loop()
                        result = await loop.run_in_executor(None, process_func, batch_items)
                    
                    batch_duration = (datetime.now() - batch_start).total_seconds()
                    self._processed_count += len(batch_items)
                    
                    logger.debug(
                        f"批次 {batch_idx + 1}/{len(batches)} 处理完成: "
                        f"{len(batch_items)} 项，耗时 {batch_duration:.2f}秒"
                    )
                    
                    return result
                    
                except Exception as e:
                    self._failed_count += len(batch_items)
                    logger.error(f"批次 {batch_idx + 1} 处理失败: {str(e)}")
                    
                    if error_handler:
                        try:
                            error_handler(e, batch_items)
                        except Exception as eh_error:
                            logger.error(f"错误处理器失败: {str(eh_error)}")
                    
                    return None
        
        # 并发处理所有批次
        tasks = [
            process_single_batch(batch, idx)
            for idx, batch in enumerate(batches)
        ]
        batch_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 收集结果
        for result in batch_results:
            if result is not None and not isinstance(result, Exception):
                if isinstance(result, list):
                    results.extend(result)
                else:
                    results.append(result)
        
        # 垃圾回收
        if self.config.enable_gc and self._processed_count >= self.config.gc_threshold:
            collected = gc.collect()
            logger.debug(f"垃圾回收: 回收了 {collected} 个对象")
            self._processed_count = 0
        
        duration = (datetime.now() - start_time).total_seconds()
        self._total_time += duration
        
        logger.info(
            f"批量处理完成: {len(results)} 项成功, "
            f"{self._failed_count} 项失败, 耗时 {duration:.2f}秒"
        )
        
        return results
    
    def _split_into_batches(self, items: List[T]) -> List[List[T]]:
        """
        将数据分割成批次
        
        Args:
            items: 数据列表
            
        Returns:
            批次列表
        """
        batches = []
        for i in range(0, len(items), self.config.batch_size):
            batch = items[i:i + self.config.batch_size]
            batches.append(batch)
        return batches
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取处理统计信息
        
        Returns:
            统计数据
        """
        return {
            'processed_count': self._processed_count,
            'failed_count': self._failed_count,
            'total_time': round(self._total_time, 2),
            'avg_time_per_item': (
                round(self._total_time / self._processed_count, 4)
                if self._processed_count > 0 else 0
            ),
            'batch_size': self.config.batch_size,
            'max_concurrent': self.config.max_concurrent,
        }
    
    def reset_statistics(self):
        """重置统计信息"""
        self._processed_count = 0
        self._failed_count = 0
        self._total_time = 0.0


class HTMLBatchParser:
    """HTML批量解析器"""
    
    def __init__(self, batch_size: int = 50):
        """
        初始化HTML批量解析器
        
        Args:
            batch_size: 批次大小
        """
        self.batch_processor = BatchProcessor(
            BatchConfig(batch_size=batch_size, max_concurrent=3)
        )
    
    async def parse_batch(
        self,
        html_list: List[str],
        parse_func: Callable[[str], Any]
    ) -> List[Any]:
        """
        批量解析HTML
        
        Args:
            html_list: HTML字符串列表
            parse_func: 解析函数，接收单个HTML字符串
            
        Returns:
            解析结果列表
        """
        def batch_parse(batch_html: List[str]) -> List[Any]:
            """批量解析函数"""
            results = []
            for html in batch_html:
                try:
                    result = parse_func(html)
                    if result:
                        results.append(result)
                except Exception as e:
                    logger.warning(f"HTML解析失败: {str(e)}")
            return results
        
        return await self.batch_processor.process_batch(
            html_list,
            batch_parse
        )


class DatabaseBatchWriter:
    """数据库批量写入器"""
    
    def __init__(self, batch_size: int = 100):
        """
        初始化数据库批量写入器
        
        Args:
            batch_size: 批次大小
        """
        self.batch_processor = BatchProcessor(
            BatchConfig(batch_size=batch_size, max_concurrent=2)
        )
    
    async def write_batch(
        self,
        items: List[Dict[str, Any]],
        write_func: Callable[[List[Dict[str, Any]]], int]
    ) -> int:
        """
        批量写入数据库
        
        Args:
            items: 数据项列表
            write_func: 写入函数，接收一批数据，返回写入数量
            
        Returns:
            总写入数量
        """
        results = await self.batch_processor.process_batch(
            items,
            write_func
        )
        
        # 统计总写入数量
        total_written = sum(r for r in results if isinstance(r, int))
        return total_written


class MemoryOptimizer:
    """内存优化器"""
    
    @staticmethod
    def chunk_iterator(items: List[Any], chunk_size: int):
        """
        生成器：分块迭代，减少内存占用
        
        Args:
            items: 数据列表
            chunk_size: 块大小
            
        Yields:
            数据块
        """
        for i in range(0, len(items), chunk_size):
            yield items[i:i + chunk_size]
    
    @staticmethod
    def clear_large_objects(*objects):
        """
        清理大对象，释放内存
        
        Args:
            *objects: 需要清理的对象
        """
        for obj in objects:
            if obj is not None:
                del obj
        gc.collect()
    
    @staticmethod
    def get_memory_usage() -> Dict[str, Any]:
        """
        获取内存使用情况
        
        Returns:
            内存使用信息
        """
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        memory_info = process.memory_info()
        
        return {
            'rss_mb': round(memory_info.rss / 1024 / 1024, 2),  # 物理内存
            'vms_mb': round(memory_info.vms / 1024 / 1024, 2),  # 虚拟内存
            'percent': round(process.memory_percent(), 2),
        }


# 便捷函数
async def batch_process(
    items: List[Any],
    process_func: Callable,
    batch_size: int = 50,
    max_concurrent: int = 3
) -> List[Any]:
    """
    便捷的批量处理函数
    
    Args:
        items: 待处理的数据列表
        process_func: 处理函数
        batch_size: 批次大小
        max_concurrent: 最大并发数
        
    Returns:
        处理结果列表
    """
    config = BatchConfig(batch_size=batch_size, max_concurrent=max_concurrent)
    processor = BatchProcessor(config)
    return await processor.process_batch(items, process_func)
