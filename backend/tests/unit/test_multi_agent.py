"""Multi-Agent 协作测试。"""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

import pytest

from backend.services.skills import (
    MultiAgentOrchestrator,
    AgentTask,
    TaskResult,
    CollaborationResult,
    ExecutionMode,
    TaskStatus,
    MessageBus,
    ResultAggregator,
    get_orchestrator,
)


class TestMessageBus:
    """测试消息总线。"""

    def test_publish_subscribe(self):
        """测试发布/订阅。"""
        bus = MessageBus()
        received = []

        def handler(msg):
            received.append(msg)

        bus.subscribe("test_topic", handler)
        bus.publish("test_topic", {"data": "hello"})

        assert len(received) == 1
        assert received[0]["data"] == "hello"

    def test_multiple_subscribers(self):
        """测试多个订阅者。"""
        bus = MessageBus()
        count = [0, 0]

        def handler1(msg):
            count[0] += 1

        def handler2(msg):
            count[1] += 1

        bus.subscribe("topic1", handler1)
        bus.subscribe("topic1", handler2)
        bus.publish("topic1", {"x": 1})

        assert count[0] == 1
        assert count[1] == 1

    def test_get_messages(self):
        """测试获取消息历史。"""
        bus = MessageBus()
        bus.publish("a", {"msg": 1})
        bus.publish("b", {"msg": 2})
        bus.publish("a", {"msg": 3})

        all_msgs = bus.get_messages()
        a_msgs = bus.get_messages("a")

        assert len(all_msgs) == 3
        assert len(a_msgs) == 2


class TestMultiAgentOrchestrator:
    """测试多 Agent 编排器。"""

    @pytest.fixture
    def orchestrator(self):
        """创建编排器。"""
        return MultiAgentOrchestrator()

    @pytest.mark.asyncio
    async def test_parallel_execution(self, orchestrator):
        """测试并行执行。"""
        tasks = [
            AgentTask(task_id="t1", skill_name="seo-analysis", intent="分析 SEO"),
            AgentTask(task_id="t2", skill_name="geo-optimization", intent="优化 GEO"),
            AgentTask(task_id="t3", skill_name="content-generation", intent="生成内容"),
        ]

        result = await orchestrator.execute_parallel(tasks)

        assert result.mode == ExecutionMode.PARALLEL
        assert len(result.task_results) == 3
        assert all(r.status == TaskStatus.SUCCESS for r in result.task_results.values())

    @pytest.mark.asyncio
    async def test_sequential_execution(self, orchestrator):
        """测试串行执行。"""
        tasks = [
            AgentTask(task_id="t1", skill_name="seo-analysis", intent="分析 SEO"),
            AgentTask(task_id="t2", skill_name="geo-optimization", intent="优化 GEO"),
        ]

        result = await orchestrator.execute_sequential(tasks)

        assert result.mode == ExecutionMode.SEQUENTIAL
        assert len(result.task_results) == 2

    @pytest.mark.asyncio
    async def test_pipeline_with_dependencies(self, orchestrator):
        """测试管道执行（带依赖）。"""
        tasks = [
            AgentTask(task_id="analyze", skill_name="seo-analysis", intent="分析"),
            AgentTask(
                task_id="optimize",
                skill_name="geo-optimization",
                intent="优化",
                depends_on=["analyze"],
            ),
            AgentTask(
                task_id="generate",
                skill_name="content-generation",
                intent="生成",
                depends_on=["optimize"],
            ),
        ]

        result = await orchestrator.execute_pipeline(tasks)

        assert result.mode == ExecutionMode.PIPELINE
        assert len(result.task_results) == 3

    @pytest.mark.asyncio
    async def test_topological_sort(self, orchestrator):
        """测试拓扑排序。"""
        tasks = [
            AgentTask(
                task_id="c",
                skill_name="s1",
                intent="C",
                depends_on=["a", "b"],
            ),
            AgentTask(task_id="a", skill_name="s2", intent="A"),
            AgentTask(task_id="b", skill_name="s3", intent="B", depends_on=["a"]),
        ]

        sorted_tasks = orchestrator._topological_sort(tasks)
        sorted_ids = [t.task_id for t in sorted_tasks]

        assert sorted_ids.index("a") < sorted_ids.index("b")
        assert sorted_ids.index("b") < sorted_ids.index("c")
        assert sorted_ids.index("a") < sorted_ids.index("c")

    @pytest.mark.asyncio
    async def test_context_propagation(self, orchestrator):
        """测试上下文传递。"""
        tasks = [
            AgentTask(
                task_id="t1",
                skill_name="seo-analysis",
                intent="分析",
                context={"source": "test"},
            ),
        ]

        result = await orchestrator.execute_parallel(tasks)

        assert result.task_results["t1"].output is not None


class TestResultAggregator:
    """测试结果聚合器。"""

    def test_merge_strategy(self):
        """测试合并策略。"""
        aggregator = ResultAggregator()

        results = [
            TaskResult(task_id="t1", status=TaskStatus.SUCCESS, output={"a": 1}),
            TaskResult(task_id="t2", status=TaskStatus.SUCCESS, output={"b": 2}),
        ]

        merged = aggregator.aggregate(results, strategy="merge")

        assert merged["success"] is True
        assert merged["count"] == 2

    def test_first_strategy(self):
        """测试第一个策略。"""
        aggregator = ResultAggregator()

        results = [
            TaskResult(task_id="t1", status=TaskStatus.SUCCESS, output={"value": "first"}),
            TaskResult(task_id="t2", status=TaskStatus.SUCCESS, output={"value": "second"}),
        ]

        result = aggregator.aggregate(results, strategy="first")

        assert result["status"] == "success"
        assert result["output"]["value"] == "first"
        assert result["source"] == "t1"

    def test_first_fallback(self):
        """测试第一个失败时回退。"""
        aggregator = ResultAggregator()

        results = [
            TaskResult(task_id="t1", status=TaskStatus.FAILED, error="failed"),
            TaskResult(task_id="t2", status=TaskStatus.SUCCESS, output={"value": "ok"}),
        ]

        result = aggregator.aggregate(results, strategy="first")

        assert result["status"] == "success"
        assert result["source"] == "t2"

    def test_vote_strategy(self):
        """测试投票策略。"""
        aggregator = ResultAggregator()

        results = [
            TaskResult(task_id="t1", status=TaskStatus.SUCCESS, output={"category": "tech", "priority": "high"}),
            TaskResult(task_id="t2", status=TaskStatus.SUCCESS, output={"category": "tech", "priority": "low"}),
            TaskResult(task_id="t3", status=TaskStatus.SUCCESS, output={"category": "business"}),
        ]

        result = aggregator.aggregate(results, strategy="vote")

        assert result["status"] == "success"
        assert "category" in result["votes"]
        assert result["votes"]["category"] == 3

    def test_chain_strategy(self):
        """测试链式策略。"""
        aggregator = ResultAggregator()

        results = [
            TaskResult(task_id="step1", status=TaskStatus.SUCCESS, output={"step": 1}),
            TaskResult(task_id="step2", status=TaskStatus.SUCCESS, output={"step": 2}),
        ]

        result = aggregator.aggregate(results, strategy="chain")

        assert result["status"] == "success"
        assert result["length"] == 2
        assert len(result["chain"]) == 2


class TestIntegration:
    """集成测试。"""

    @pytest.mark.asyncio
    async def test_full_workflow(self):
        """测试完整工作流。"""
        orchestrator = get_orchestrator()

        tasks = [
            AgentTask(task_id="collect", skill_name="seo-analysis", intent="采集数据"),
            AgentTask(task_id="analyze", skill_name="geo-optimization", intent="分析", depends_on=["collect"]),
            AgentTask(task_id="optimize", skill_name="content-generation", intent="优化", depends_on=["analyze"]),
        ]

        result = await orchestrator.execute_pipeline(tasks)

        assert len(result.task_results) == 3
        assert result.total_duration_ms >= 0

    def test_orchestrator_singleton(self):
        """测试编排器单例。"""
        o1 = get_orchestrator()
        o2 = get_orchestrator()

        assert o1 is o2
