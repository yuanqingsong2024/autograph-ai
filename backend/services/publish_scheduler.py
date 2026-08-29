"""
自动化发布调度器
支持定时发布和批量发布
"""
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum
import json


class ScheduleStatus(str, Enum):
    """调度状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PublishStatus(str, Enum):
    """发布状态"""
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"  # 部分成功
    PENDING = "pending"
    CANCELLED = "cancelled"


@dataclass
class PublishTask:
    """发布任务"""
    id: str
    platform: str
    content: str
    title: Optional[str] = None
    scheduled_time: Optional[datetime] = None
    status: PublishStatus = PublishStatus.PENDING
    result: Optional[dict] = None
    error: Optional[str] = None
    retry_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ScheduleJob:
    """调度任务"""
    id: str
    name: str
    tasks: List[PublishTask] = field(default_factory=list)
    status: ScheduleStatus = ScheduleStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    recurrence: Optional[str] = None  # 定期策略


class PublishScheduler:
    """发布调度器"""
    
    def __init__(self):
        self._tasks: dict[str, PublishTask] = {}
        self._jobs: dict[str, ScheduleJob] = {}
        self._running = False
        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._executing: set[str] = set()
    
    async def schedule_single(
        self,
        platform: str,
        content: str,
        title: Optional[str] = None,
        scheduled_time: Optional[datetime] = None,
        publish_handler: Optional[Callable] = None
    ) -> str:
        """
        调度单个发布任务
        
        Args:
            platform: 目标平台
            content: 发布内容
            title: 标题
            scheduled_time: 计划发布时间
            publish_handler: 发布处理函数
        
        Returns:
            task_id: 任务 ID
        """
        import secrets
        task_id = secrets.token_urlsafe(8)
        
        task = PublishTask(
            id=task_id,
            platform=platform,
            content=content,
            title=title,
            scheduled_time=scheduled_time
        )
        
        self._tasks[task_id] = task
        
        # 所有任务都入队；无计划时间或已到期任务立即执行
        delay = max(0, (scheduled_time - datetime.now()).total_seconds()) if scheduled_time else 0
        await self._task_queue.put((task_id, delay))
        
        return task_id
    
    async def schedule_batch(
        self,
        tasks: List[dict],
        name: str = "批量发布"
    ) -> str:
        """
        批量调度发布任务
        
        Args:
            tasks: 任务列表 [{platform, content, title, scheduled_time}]
            name: 任务组名称
        
        Returns:
            job_id: 任务组 ID
        """
        import secrets
        job_id = secrets.token_urlsafe(8)
        
        job_tasks = []
        for task_data in tasks:
            task_id = secrets.token_urlsafe(8)
            task = PublishTask(
                id=task_id,
                platform=task_data["platform"],
                content=task_data["content"],
                title=task_data.get("title"),
                scheduled_time=task_data.get("scheduled_time")
            )
            self._tasks[task_id] = task
            job_tasks.append(task)
            delay = (
                max(0, (task.scheduled_time - datetime.now()).total_seconds())
                if task.scheduled_time else 0
            )
            await self._task_queue.put((task_id, delay))
        
        job = ScheduleJob(
            id=job_id,
            name=name,
            tasks=job_tasks
        )
        self._jobs[job_id] = job
        
        return job_id
    
    async def execute_task(
        self,
        task_id: str,
        publish_handler: Callable
    ) -> dict:
        """
        执行单个发布任务
        
        Args:
            task_id: 任务 ID
            publish_handler: 发布处理函数
        
        Returns:
            执行结果
        """
        task = self._tasks.get(task_id)
        if not task:
            return {"success": False, "error": "Task not found"}
        if task.status == PublishStatus.CANCELLED:
            return {"success": False, "error": "Task cancelled"}
        
        if task_id in self._executing:
            return {"success": False, "error": "Task already running"}
        self._executing.add(task_id)
        task.status = PublishStatus.PENDING
        
        try:
            # 调用发布处理函数
            if asyncio.iscoroutinefunction(publish_handler):
                result = await publish_handler(
                    platform=task.platform,
                    content=task.content,
                    title=task.title
                )
            else:
                result = publish_handler(
                    platform=task.platform,
                    content=task.content,
                    title=task.title
                )
            
            if task.status == PublishStatus.CANCELLED:
                return {"success": False, "error": "Task cancelled"}
            task.status = PublishStatus.SUCCESS
            task.result = result
            return {"success": True, "result": result}

        except Exception as e:
            task.status = PublishStatus.FAILED
            task.error = str(e)
            task.retry_count += 1

            # 如果重试次数未超限，重新加入队列
            if task.retry_count < 3:
                await self._task_queue.put((task_id, 60))  # 60秒后重试
            
            return {"success": False, "error": str(e)}
        finally:
            self._executing.discard(task_id)

    async def process_queue(self, publish_handler: Callable, once: bool = False):
        """消费到期队列项；队列项以秒为单位延迟。"""
        while True:
            task_id, delay = await self._task_queue.get()
            try:
                if delay > 0:
                    await asyncio.sleep(delay)
                await self.execute_task(task_id, publish_handler)
            finally:
                self._task_queue.task_done()
            if once:
                return

    def cleanup(self, max_age: timedelta = timedelta(days=1)) -> int:
        """删除超过保留期的终态任务及其空任务组。"""
        cutoff = datetime.now() - max_age
        removed = 0
        for task_id, task in list(self._tasks.items()):
            if task.created_at < cutoff and task.status in (PublishStatus.SUCCESS, PublishStatus.FAILED, PublishStatus.CANCELLED):
                del self._tasks[task_id]
                removed += 1
        for job_id, job in list(self._jobs.items()):
            job.tasks = [task for task in job.tasks if task.id in self._tasks]
            if not job.tasks and job.created_at < cutoff:
                del self._jobs[job_id]
        return removed
    
    def get_task_status(self, task_id: str) -> Optional[dict]:
        """获取任务状态"""
        task = self._tasks.get(task_id)
        if not task:
            return None
        
        return {
            "id": task.id,
            "platform": task.platform,
            "status": task.status.value,
            "result": task.result,
            "error": task.error,
            "retry_count": task.retry_count,
            "created_at": task.created_at.isoformat(),
            "scheduled_time": task.scheduled_time.isoformat() if task.scheduled_time else None
        }
    
    def get_job_status(self, job_id: str) -> Optional[dict]:
        """获取任务组状态"""
        job = self._jobs.get(job_id)
        if not job:
            return None
        
        completed = sum(1 for t in job.tasks if t.status in [PublishStatus.SUCCESS, PublishStatus.FAILED])
        
        return {
            "id": job.id,
            "name": job.name,
            "status": job.status.value,
            "total_tasks": len(job.tasks),
            "completed_tasks": completed,
            "progress": completed / len(job.tasks) * 100 if job.tasks else 0,
            "created_at": job.created_at.isoformat(),
            "start_time": job.start_time.isoformat() if job.start_time else None,
            "end_time": job.end_time.isoformat() if job.end_time else None,
            "tasks": [self.get_task_status(t.id) for t in job.tasks]
        }
    
    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        task = self._tasks.get(task_id)
        if not task:
            return False
        
        if task.status == PublishStatus.SUCCESS:
            return False  # 已完成的任务不能取消
        
        task.status = PublishStatus.CANCELLED
        return True
    
    def cancel_job(self, job_id: str) -> bool:
        """取消任务组"""
        job = self._jobs.get(job_id)
        if not job:
            return False
        
        job.status = ScheduleStatus.CANCELLED
        for task in job.tasks:
            if task.status == PublishStatus.PENDING:
                task.status = PublishStatus.CANCELLED
        
        return True
    
    def list_pending_tasks(self) -> List[dict]:
        """列出待执行任务"""
        return [
            self.get_task_status(task_id)
            for task_id, task in self._tasks.items()
            if task.status == PublishStatus.PENDING
        ]
    
    def list_history(self, limit: int = 50) -> List[dict]:
        """列出发布历史"""
        sorted_tasks = sorted(
            self._tasks.values(),
            key=lambda t: t.created_at,
            reverse=True
        )
        return [
            self.get_task_status(task.id)
            for task in sorted_tasks[:limit]
        ]


# 全局实例
_scheduler: Optional[PublishScheduler] = None


def get_publish_scheduler() -> PublishScheduler:
    """获取发布调度器实例"""
    global _scheduler
    if _scheduler is None:
        _scheduler = PublishScheduler()
    return _scheduler
