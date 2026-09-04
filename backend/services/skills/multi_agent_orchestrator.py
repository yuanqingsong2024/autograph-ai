"""Multi-Agent 协作引擎 - 多 Skill 并行/串行执行。

功能：
- 并行执行多个 Skills
- 串行执行依赖链
- 结果聚合
- 冲突处理
- Agent 间通信
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable
from threading import Lock

logger = logging.getLogger(__name__)


class ExecutionMode(Enum):
    """执行模式。"""
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"
    PIPELINE = "pipeline"


class TaskStatus(Enum):
    """任务状态。"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class AgentTask:
    """Agent 任务。"""
    task_id: str
    skill_name: str
    intent: str
    context: dict[str, Any] = field(default_factory=dict)
    depends_on: list[str] = field(default_factory=list)
    priority: int = 0
    timeout_ms: int = 60000


@dataclass
class TaskResult:
    """任务结果。"""
    task_id: str
    status: TaskStatus
    output: Any = None
    error: str | None = None
    duration_ms: int = 0
    tokens_consumed: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class CollaborationResult:
    """协作执行结果。"""
    mode: ExecutionMode
    task_results: dict[str, TaskResult]
    total_duration_ms: int
    total_tokens: int
    summary: str
    suggestions: list[str] = field(default_factory=list)


class MessageBus:
    """Agent 间消息总线。"""

    def __init__(self):
        self._subscribers: dict[str, list[Callable]] = {}
        self._lock = Lock()
        self._messages: list[dict[str, Any]] = []

    def subscribe(self, topic: str, callback: Callable) -> None:
        """订阅主题。"""
        with self._lock:
            if topic not in self._subscribers:
                self._subscribers[topic] = []
            self._subscribers[topic].append(callback)

    def publish(self, topic: str, message: dict[str, Any]) -> None:
        """发布消息。"""
        with self._lock:
            self._messages.append({"topic": topic, "data": message, "timestamp": time.time()})

            if topic in self._subscribers:
                for callback in self._subscribers[topic]:
                    try:
                        callback(message)
                    except Exception as e:
                        logger.error(f"消息处理失败: {e}")

    def get_messages(self, topic: str | None = None) -> list[dict[str, Any]]:
        """获取消息历史。"""
        with self._lock:
            if topic:
                return [m for m in self._messages if m["topic"] == topic]
            return self._messages.copy()


class MultiAgentOrchestrator:
    """多 Agent 协作编排器。

    支持：
    - 并行执行独立 Tasks
    - 串行执行依赖链
    - 结果聚合
    - 冲突处理策略
    """

    def __init__(self, skill_executor=None):
        self._skill_executor = skill_executor
        self._message_bus = MessageBus()
        self._results: dict[str, TaskResult] = {}
        self._lock = Lock()

    @property
    def message_bus(self) -> MessageBus:
        """获取消息总线。"""
        return self._message_bus

    async def execute_parallel(
        self,
        tasks: list[AgentTask],
        on_task_complete: Callable[[str, TaskResult], None] | None = None,
    ) -> CollaborationResult:
        """并行执行多个任务。

        Args:
            tasks: 任务列表
            on_task_complete: 任务完成回调

        Returns:
            协作执行结果
        """
        start_time = time.time()
        results: dict[str, TaskResult] = {}

        logger.info(f"[MultiAgent] 并行执行 {len(tasks)} 个任务")

        async def run_task(task: AgentTask) -> TaskResult:
            return await self._execute_single_task(task)

        task_coroutines = [run_task(task) for task in tasks]
        completed_results = await asyncio.gather(*task_coroutines, return_exceptions=True)

        for task, result in zip(tasks, completed_results):
            if isinstance(result, Exception):
                results[task.task_id] = TaskResult(
                    task_id=task.task_id,
                    status=TaskStatus.FAILED,
                    error=str(result),
                    duration_ms=0,
                )
            else:
                results[task.task_id] = result

            if on_task_complete:
                try:
                    on_task_complete(task.task_id, results[task.task_id])
                except Exception as e:
                    logger.error(f"回调执行失败: {e}")

        total_duration = int((time.time() - start_time) * 1000)
        total_tokens = sum(r.tokens_consumed for r in results.values())

        return CollaborationResult(
            mode=ExecutionMode.PARALLEL,
            task_results=results,
            total_duration_ms=total_duration,
            total_tokens=total_tokens,
            summary=f"并行执行 {len(tasks)} 个任务，{sum(1 for r in results.values() if r.status == TaskStatus.SUCCESS)} 成功",
        )

    async def execute_sequential(
        self,
        tasks: list[AgentTask],
    ) -> CollaborationResult:
        """串行执行任务（按顺序）。

        Args:
            tasks: 任务列表

        Returns:
            协作执行结果
        """
        start_time = time.time()
        results: dict[str, TaskResult] = {}

        logger.info(f"[MultiAgent] 串行执行 {len(tasks)} 个任务")

        shared_context: dict[str, Any] = {}

        for task in tasks:
            task.context.update(shared_context)
            result = await self._execute_single_task(task)
            results[task.task_id] = result

            if result.status == TaskStatus.SUCCESS and result.output:
                shared_context[f"{task.task_id}_output"] = result.output

        total_duration = int((time.time() - start_time) * 1000)
        total_tokens = sum(r.tokens_consumed for r in results.values())

        return CollaborationResult(
            mode=ExecutionMode.SEQUENTIAL,
            task_results=results,
            total_duration_ms=total_duration,
            total_tokens=total_tokens,
            summary=f"串行执行 {len(tasks)} 个任务",
        )

    async def execute_pipeline(
        self,
        tasks: list[AgentTask],
        aggregate_strategy: str = "merge",
    ) -> CollaborationResult:
        """管道执行（自动解析依赖并拓扑排序）。

        Args:
            tasks: 任务列表
            aggregate_strategy: 聚合策略 (merge/first/best)

        Returns:
            协作执行结果
        """
        start_time = time.time()

        sorted_tasks = self._topological_sort(tasks)
        results: dict[str, TaskResult] = {}
        aggregated_output: dict[str, Any] = {}

        logger.info(f"[MultiAgent] 管道执行 {len(sorted_tasks)} 个任务")

        for task in sorted_tasks:
            task.context.update(aggregated_output)
            result = await self._execute_single_task(task)
            results[task.task_id] = result

            if result.status == TaskStatus.SUCCESS and result.output:
                aggregated_output[task.skill_name] = result.output

                if aggregate_strategy == "merge" and isinstance(result.output, dict):
                    aggregated_output.update(result.output)

        total_duration = int((time.time() - start_time) * 1000)
        total_tokens = sum(r.tokens_consumed for r in results.values())

        return CollaborationResult(
            mode=ExecutionMode.PIPELINE,
            task_results=results,
            total_duration_ms=total_duration,
            total_tokens=total_tokens,
            summary=f"管道执行 {len(tasks)} 个任务",
            suggestions=self._generate_suggestions(results),
        )

    async def _execute_single_task(self, task: AgentTask) -> TaskResult:
        """执行单个任务。"""
        start_time = time.time()
        status = TaskStatus.SUCCESS
        output = None
        error = None
        tokens = 0

        try:
            self._message_bus.publish("task_start", {"task_id": task.task_id, "skill": task.skill_name})

            if self._skill_executor:
                skill_result = await self._skill_executor.execute_skill(
                    skill_name=task.skill_name,
                    task=task.intent,
                    context=task.context,
                )
                output = skill_result
            else:
                await asyncio.sleep(0.01)
                output = {"status": "mock", "task_id": task.task_id}

            self._message_bus.publish("task_complete", {"task_id": task.task_id, "status": "success"})

        except Exception as e:
            status = TaskStatus.FAILED
            error = str(e)
            self._message_bus.publish("task_error", {"task_id": task.task_id, "error": error})

        duration = int((time.time() - start_time) * 1000)

        return TaskResult(
            task_id=task.task_id,
            status=status,
            output=output,
            error=error,
            duration_ms=duration,
            tokens_consumed=tokens,
        )

    def _topological_sort(self, tasks: list[AgentTask]) -> list[AgentTask]:
        """拓扑排序任务。"""
        task_map = {t.task_id: t for t in tasks}
        in_degree = {t.task_id: 0 for t in tasks}
        adjacency: dict[str, list[str]] = {t.task_id: [] for t in tasks}

        for task in tasks:
            for dep in task.depends_on:
                if dep in task_map:
                    in_degree[task.task_id] += 1
                    adjacency[dep].append(task.task_id)

        queue = [tid for tid, deg in in_degree.items() if deg == 0]
        sorted_ids = []

        while queue:
            current = queue.pop(0)
            sorted_ids.append(current)
            for neighbor in adjacency[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return [task_map[tid] for tid in sorted_ids]

    def _generate_suggestions(self, results: dict[str, TaskResult]) -> list[str]:
        """生成建议。"""
        suggestions = []

        failed = [tid for tid, r in results.items() if r.status == TaskStatus.FAILED]
        if failed:
            suggestions.append(f"有 {len(failed)} 个任务失败，建议检查: {', '.join(failed)}")

        slow_tasks = [
            (tid, r.duration_ms)
            for tid, r in results.items()
            if r.duration_ms > 10000
        ]
        if slow_tasks:
            suggestions.append(f"慢任务: {', '.join(f'{t[0]}({t[1]}ms)' for t in slow_tasks)}")

        total_tokens = sum(r.tokens_consumed for r in results.values())
        if total_tokens > 50000:
            suggestions.append(f"Token 消耗较高 ({total_tokens})，建议开启压缩")

        return suggestions


class ResultAggregator:
    """结果聚合器。"""

    STRATEGIES = ["merge", "first", "best", "vote", "chain"]

    def aggregate(
        self,
        results: list[TaskResult],
        strategy: str = "merge",
    ) -> dict[str, Any]:
        """聚合多个结果。

        Args:
            results: 结果列表
            strategy: 聚合策略

        Returns:
            聚合后的结果
        """
        if strategy == "merge":
            return self._merge(results)
        elif strategy == "first":
            return self._first(results)
        elif strategy == "best":
            return self._best(results)
        elif strategy == "vote":
            return self._vote(results)
        elif strategy == "chain":
            return self._chain(results)
        else:
            return self._merge(results)

    def _merge(self, results: list[TaskResult]) -> dict[str, Any]:
        """合并所有结果。"""
        merged = {
            "success": all(r.status == TaskStatus.SUCCESS for r in results),
            "count": len(results),
            "results": [],
        }

        for r in results:
            merged["results"].append({
                "task_id": r.task_id,
                "status": r.status.value,
                "output": r.output,
                "error": r.error,
            })

        return merged

    def _first(self, results: list[TaskResult]) -> dict[str, Any]:
        """返回第一个成功结果。"""
        for r in results:
            if r.status == TaskStatus.SUCCESS:
                return {"status": "success", "output": r.output, "source": r.task_id}
        return {"status": "failed", "error": "All tasks failed"}

    def _best(self, results: list[TaskResult]) -> dict[str, Any]:
        """返回最高质量结果。"""
        candidates = [r for r in results if r.status == TaskStatus.SUCCESS]
        if not candidates:
            return {"status": "failed", "error": "All tasks failed"}

        best = max(candidates, key=lambda r: r.tokens_consumed / max(r.duration_ms, 1))
        return {"status": "success", "output": best.output, "source": best.task_id}

    def _vote(self, results: list[TaskResult]) -> dict[str, Any]:
        """投票聚合（用于分类/选择类任务）。"""
        votes: dict[str, int] = {}

        for r in results:
            if r.status == TaskStatus.SUCCESS and isinstance(r.output, dict):
                for key, value in r.output.items():
                    if isinstance(value, (str, int, float)):
                        votes[key] = votes.get(key, 0) + 1

        top_votes = sorted(votes.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            "status": "success",
            "votes": dict(top_votes),
            "total_voters": len(results),
        }

    def _chain(self, results: list[TaskResult]) -> dict[str, Any]:
        """链式聚合（保留顺序）。"""
        chain = []
        for r in results:
            chain.append({
                "task_id": r.task_id,
                "status": r.status.value,
                "output": r.output if r.status == TaskStatus.SUCCESS else None,
            })

        return {
            "status": "success",
            "chain": chain,
            "length": len(chain),
        }


# 单例
_orchestrator: MultiAgentOrchestrator | None = None


def get_orchestrator() -> MultiAgentOrchestrator:
    """获取编排器单例。"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = MultiAgentOrchestrator()
    return _orchestrator
