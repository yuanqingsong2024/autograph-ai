"""
后台任务调度器
负责定时执行热门话题数据预加载

Requirements: 1.1, 2.1, 4.4, 5.1
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional, Callable, Any, Dict
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class SchedulerStatus:
    """调度器状态数据类"""
    is_running: bool = False
    last_refresh_time: Optional[datetime] = None
    next_refresh_time: Optional[datetime] = None
    last_refresh_duration: Optional[float] = None  # 秒
    last_refresh_success_count: int = 0
    last_refresh_total_count: int = 0
    last_error: Optional[str] = None


class BackgroundScheduler:
    """
    后台任务调度器
    
    负责定时执行数据预加载任务，支持：
    - 启动时检查数据库数据新鲜度
    - 数据过期或为空时立即触发刷新
    - 按间隔（默认 30 分钟）定时执行
    - 手动触发刷新（非阻塞）
    - 状态查询
    
    **Feature: hot-topics-database-cache, Property 2: Startup freshness check triggers refresh when stale**
    启动时检查数据新鲜度，过期则立即刷新
    
    **Feature: hot-topics-preload-optimization, Property 6: Background task continues after errors**
    即使任务执行出错，调度器也会继续运行并执行下一次调度
    """
    
    def __init__(
        self,
        refresh_callback: Callable[[], Any],
        interval: int = 1800,
        name: str = "BackgroundScheduler",
        repository=None
    ):
        """
        初始化后台调度器
        
        Args:
            refresh_callback: 刷新回调函数（异步函数）
            interval: 刷新间隔（秒），默认 1800 秒（30分钟）
            name: 调度器名称，用于日志
            repository: TrendingRepository 实例，用于检查数据新鲜度
        """
        self._refresh_callback = refresh_callback
        self._interval = interval
        self._name = name
        self._repository = repository
        
        self._status = SchedulerStatus()
        self._task: Optional[asyncio.Task] = None
        self._refresh_tasks: set[asyncio.Task] = set()
        self._stop_event = asyncio.Event()
        
        logger.info(f"[{self._name}] 初始化完成，刷新间隔: {interval}秒")
    
    async def start(self):
        """
        启动调度器
        
        **Feature: hot-topics-database-cache, Property 2: Startup freshness check triggers refresh when stale**
        启动时检查数据库数据新鲜度，过期或为空时立即触发刷新
        
        Requirements: 4.1 - 记录调度器启动
        """
        if self._status.is_running:
            logger.warning(f"[{self._name}] 调度器已在运行中，跳过启动")
            return
        
        self._status.is_running = True
        self._stop_event.clear()
        
        # Requirements 4.1: 记录调度器启动信息
        logger.info(
            f"[{self._name}] 调度器启动 | "
            f"刷新间隔: {self._interval}秒 | "
            f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        # 启动后台任务
        self._task = asyncio.create_task(self._run_loop())
    
    def set_repository(self, repository):
        """设置数据库仓库"""
        self._repository = repository
        logger.info(f"[{self._name}] 已关联数据库仓库")
    
    async def stop(self):
        """
        停止调度器
        
        Requirements: 4.1 - 记录调度器停止
        """
        if not self._status.is_running:
            logger.warning(f"[{self._name}] 调度器未在运行，跳过停止")
            return
        
        logger.info(
            f"[{self._name}] 正在停止调度器... | "
            f"停止时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        self._stop_event.set()
        self._status.is_running = False
        
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        for refresh_task in tuple(self._refresh_tasks):
            refresh_task.cancel()
        if self._refresh_tasks:
            await asyncio.gather(*self._refresh_tasks, return_exceptions=True)
        self._refresh_tasks.clear()
        self._status.next_refresh_time = None
        logger.info(f"[{self._name}] 调度器已停止")
    
    async def trigger_refresh(self):
        """
        手动触发刷新（非阻塞）
        
        立即返回，后台执行刷新任务
        """
        if not self._status.is_running:
            logger.warning(f"[{self._name}] 调度器未运行，无法触发刷新")
            return
        
        logger.info(f"[{self._name}] 手动触发刷新")
        # 跟踪后台任务，确保停止时可以取消并清理
        task = asyncio.create_task(self._execute_refresh())
        self._refresh_tasks.add(task)
        task.add_done_callback(self._refresh_tasks.discard)
    
    def get_status(self) -> Dict[str, Any]:
        """
        获取调度器状态
        
        Returns:
            状态字典，包含：
            - is_running: 是否运行中
            - last_refresh_time: 上次刷新时间（ISO 格式字符串）
            - next_refresh_time: 下次刷新时间（ISO 格式字符串）
            - last_refresh_duration: 上次刷新耗时（秒）
            - last_refresh_success_count: 上次刷新成功数量
            - last_refresh_total_count: 上次刷新总数量
            - last_error: 上次错误信息
        """
        return {
            'is_running': self._status.is_running,
            'last_refresh_time': (
                self._status.last_refresh_time.isoformat()
                if self._status.last_refresh_time else None
            ),
            'next_refresh_time': (
                self._status.next_refresh_time.isoformat()
                if self._status.next_refresh_time else None
            ),
            'last_refresh_duration': self._status.last_refresh_duration,
            'last_refresh_success_count': self._status.last_refresh_success_count,
            'last_refresh_total_count': self._status.last_refresh_total_count,
            'last_error': self._status.last_error
        }
    
    @property
    def interval(self) -> int:
        """获取刷新间隔（秒）"""
        return self._interval
    
    @interval.setter
    def interval(self, value: int):
        """设置刷新间隔（秒）"""
        if value < 60:
            raise ValueError("刷新间隔不能小于 60 秒")
        self._interval = value
        logger.info(f"[{self._name}] 刷新间隔已更新为 {value} 秒")
    
    async def _run_loop(self):
        """
        主循环
        
        **Feature: hot-topics-database-cache, Property 2: Startup freshness check triggers refresh when stale**
        启动时检查数据新鲜度，过期或为空时立即刷新
        """
        # 检查数据库数据新鲜度
        should_refresh_immediately = True
        
        if self._repository:
            try:
                # 检查数据是否过期（>30分钟）或为空
                is_stale = await self._repository.is_data_stale(max_age_minutes=30)
                topic_count = await self._repository.get_topic_count()
                
                if is_stale or topic_count == 0:
                    logger.info(
                        f"[{self._name}] 数据需要刷新 | "
                        f"过期: {is_stale}, 数量: {topic_count}"
                    )
                    should_refresh_immediately = True
                else:
                    logger.info(
                        f"[{self._name}] 数据库数据新鲜 | "
                        f"数量: {topic_count}, 跳过启动刷新"
                    )
                    should_refresh_immediately = False
                    
            except Exception as e:
                logger.warning(f"[{self._name}] 检查数据新鲜度失败: {str(e)}, 将执行刷新")
                should_refresh_immediately = True
        
        # 根据检查结果决定是否立即刷新
        if should_refresh_immediately:
            await self._execute_refresh()
        
        while not self._stop_event.is_set():
            # 计算下次执行时间
            self._status.next_refresh_time = datetime.now() + timedelta(seconds=self._interval)
            
            try:
                # 等待间隔时间或停止信号
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self._interval
                )
                # 如果 wait 返回，说明收到停止信号
                break
            except asyncio.TimeoutError:
                # 超时说明到了执行时间
                pass
            
            # 执行刷新任务
            if not self._stop_event.is_set():
                await self._execute_refresh()
    
    async def _execute_refresh(self):
        """
        执行刷新任务
        
        **Property 6: Background task continues after errors**
        即使出错也不会中断调度器运行
        
        Requirements: 4.1, 4.2, 4.3 - 详细日志记录
        """
        start_time = datetime.now()
        
        # Requirements 4.1: 记录任务开始时间和目标平台
        logger.info(
            f"[{self._name}] 后台刷新任务开始 | "
            f"开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')} | "
            f"目标: 所有支持的平台"
        )
        
        try:
            # 执行回调
            result = await self._refresh_callback()
            
            # 更新状态
            self._status.last_refresh_time = start_time
            self._status.last_refresh_duration = (datetime.now() - start_time).total_seconds()
            self._status.last_error = None
            
            # 如果回调返回了结果，尝试提取成功/失败计数
            if isinstance(result, dict):
                success_platforms = result.get('success_platforms', [])
                failed_platforms = result.get('failed_platforms', [])
                
                self._status.last_refresh_success_count = len(success_platforms)
                self._status.last_refresh_total_count = (
                    self._status.last_refresh_success_count +
                    len(failed_platforms)
                )
                
                # Requirements 4.2: 记录每个平台的获取结果
                if success_platforms:
                    logger.info(
                        f"[{self._name}] 平台获取成功 | "
                        f"成功平台: {', '.join(success_platforms)} | "
                        f"数量: {len(success_platforms)}"
                    )
                
                if failed_platforms:
                    logger.warning(
                        f"[{self._name}] 平台获取失败 | "
                        f"失败平台: {', '.join(failed_platforms)} | "
                        f"数量: {len(failed_platforms)}"
                    )
            
            # Requirements 4.3: 记录任务完成时的总成功数量和耗时
            logger.info(
                f"[{self._name}] 后台刷新任务完成 | "
                f"成功: {self._status.last_refresh_success_count}/{self._status.last_refresh_total_count} 个平台 | "
                f"耗时: {self._status.last_refresh_duration:.2f}秒"
            )
            
        except Exception as e:
            # 记录错误但不中断调度器
            error_msg = str(e)
            self._status.last_error = error_msg
            self._status.last_refresh_time = start_time
            self._status.last_refresh_duration = (datetime.now() - start_time).total_seconds()
            
            # Requirements 4.2, 4.3: 记录失败信息
            logger.error(
                f"[{self._name}] 后台刷新任务失败 | "
                f"错误: {error_msg} | "
                f"耗时: {self._status.last_refresh_duration:.2f}秒",
                exc_info=True
            )
            # 不抛出异常，让调度器继续运行


# 全局调度器实例
_scheduler: Optional[BackgroundScheduler] = None


def get_scheduler() -> Optional[BackgroundScheduler]:
    """获取全局调度器实例"""
    return _scheduler


def set_scheduler(scheduler: BackgroundScheduler):
    """设置全局调度器实例"""
    global _scheduler
    _scheduler = scheduler


async def init_scheduler(
    refresh_callback: Callable[[], Any],
    interval: int = 1800,
    auto_start: bool = True,
    repository=None
) -> BackgroundScheduler:
    """
    初始化并启动后台调度器
    
    Args:
        refresh_callback: 刷新回调函数
        interval: 刷新间隔（秒）
        auto_start: 是否自动启动
        repository: TrendingRepository 实例
        
    Returns:
        调度器实例
    """
    global _scheduler
    
    _scheduler = BackgroundScheduler(
        refresh_callback=refresh_callback,
        interval=interval,
        name="TrendingScheduler",
        repository=repository
    )
    
    if auto_start:
        await _scheduler.start()
    
    return _scheduler


async def shutdown_scheduler():
    """关闭全局调度器"""
    global _scheduler
    if _scheduler:
        await _scheduler.stop()
        _scheduler = None
