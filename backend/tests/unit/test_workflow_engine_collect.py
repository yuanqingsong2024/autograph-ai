#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUG-COLLECT-TZ-01 缺陷 A 回归测试：workflow_engine collect 节点必须构造
CollectorManager(config_manager, user_id=...) 并正确消费 CollectionResult。

缺陷根因（backend/services/workflow_engine.py:200 旧代码）：
- `CollectorManager()` 缺必需参数 config_manager ⇒
  `TypeError: __init__() missing 1 required positional argument: 'config_manager'`
  （QA 实测 workflow_runs.status='failed'）
- 即便补上参数，旧返回处理 `len(results)` 也会崩——collect() 返回
  CollectionResult（dataclass，无 __len__）。

鉴别力（变异）自证：
- test_legacy_missing_config_manager_raises ：旧写法 CollectorManager() → TypeError（红钉）
- test_legacy_len_on_result_raises          ：旧返回处理 len(CollectionResult) → TypeError（红钉）
- 主用例（修复版）                           ：config_manager/user_id 正确传递、execution success（绿）
"""
import json

import pytest

from backend.services.collector_manager import CollectorManager, CollectionResult
from backend.services.workflow_engine import NodeConfig, NodeExecutor, WorkflowEngine


class FakeConfigManager:
    """替身 ConfigManager：仅验证被传入 CollectorManager"""

    def __init__(self):
        self.get_api_config_calls = []

    async def get_api_config(self, service: str, user_id=None):
        self.get_api_config_calls.append((service, user_id))
        return {}


class FakeCollectorManager:
    """替身 CollectorManager：类级 instances 捕获每次构造，便于断言生命周期。"""

    instances = []

    def __init__(self, config_manager, user_id=None):
        self.config_manager = config_manager
        self.user_id = user_id
        self.initialized = False
        self.cleaned = False
        self.collect_kwargs = None
        self.init_user_id = None
        FakeCollectorManager.instances.append(self)

    async def initialize(self, user_id=None):
        self.init_user_id = user_id
        self.initialized = True

    async def collect(self, platforms=None, keywords=None, max_count=10):
        self.collect_kwargs = {"platforms": platforms, "keywords": keywords, "max_count": max_count}
        return CollectionResult(
            success=True,
            items=[
                {"title": "t1", "content": "c1", "source": "weibo"},
                {"title": "t2", "content": "c2", "source": "weibo"},
            ],
        )

    async def cleanup(self):
        self.cleaned = True


@pytest.fixture
def fake_collector_env(monkeypatch):
    """把 workflow_engine._exec_collect 函数体内的惰性 import 指向替身。"""
    import backend.services.collector_manager as cm_mod
    import backend.services.config_manager as cfg_mod

    FakeCollectorManager.instances = []
    monkeypatch.setattr(cm_mod, "CollectorManager", FakeCollectorManager)
    monkeypatch.setattr(cfg_mod, "ConfigManager", FakeConfigManager)
    return monkeypatch


# =============================================================================
# 主用例（修复版）：构造传参 + 生命周期 + 返回结构
# =============================================================================

class TestCollectNodeFixed:
    @pytest.mark.asyncio
    async def test_collect_passes_config_manager_and_user_id(self, fake_collector_env):
        """CollectorManager 必须收到 config_manager 与 node.params['user_id']（run() 注入）。"""
        node = NodeConfig(id="c1", type="collect", params={
            "platforms": ["weibo", "zhihu"],
            "keywords": ["ai"],
            "max_count": 5,
            "user_id": 42,  # WorkflowEngine.run() 注入
        })
        executor = NodeExecutor()

        result = await executor.execute(node, context={})

        # 返回值：collected_count / items 来自 CollectionResult 字段
        assert result == {"collected_count": 2, "items": [
            {"title": "t1", "content": "c1", "source": "weibo"},
            {"title": "t2", "content": "c2", "source": "weibo"},
        ]}
        # 构造参数
        inst = FakeCollectorManager.instances[-1]
        assert inst.config_manager is not None, "config_manager 必须传入（缺陷 A）"
        assert inst.user_id == 42, "user_id 必须从 node.params 传入"
        assert inst.init_user_id == 42
        assert inst.initialized is True, "构造后必须 initialize（加载用户 API 配置）"
        assert inst.cleaned is True, "执行后必须 cleanup（释放适配器资源）"
        assert inst.collect_kwargs == {
            "platforms": ["weibo", "zhihu"], "keywords": ["ai"], "max_count": 5,
        }

    @pytest.mark.asyncio
    async def test_workflow_run_collect_node_success(self, fake_collector_env):
        """端到端：WorkflowEngine.run() 执行含 collect 节点的 DAG → 节点 status=success（验收标准）。"""
        dag = {
            "nodes": [{
                "id": "c1", "type": "collect",
                "params": {"platforms": ["weibo"], "keywords": ["k"], "max_count": 3},
            }],
            "edges": [],
        }
        engine = WorkflowEngine()
        results = await engine.run(json.dumps(dag), user_id=42, run_id=1)

        assert "c1" in results
        assert results["c1"].status == "success", f"collect 节点应成功，实际: {results['c1'].error}"
        assert results["c1"].output["collected_count"] == 2
        assert len(results["c1"].output["items"]) == 2


# =============================================================================
# 变异鉴别：旧写法必须红
# =============================================================================

class TestCollectNodeLegacyVariants:
    def test_legacy_missing_config_manager_raises(self):
        """旧写法 `CollectorManager()` 无参必崩（缺陷 A 根因钉住）。"""
        with pytest.raises(TypeError, match="config_manager"):
            CollectorManager()  # noqa: 显式复刻旧缺陷写法

    @pytest.mark.asyncio
    async def test_legacy_len_on_collection_result_raises(self, fake_collector_env):
        """变异：只补 config_manager 但返回处理仍用 len(results) → CollectionResult 无 __len__ → 崩。"""
        import backend.services.workflow_engine as wf_mod

        # 变异版 _exec_collect：构造正确，但返回 len(results)（旧代码第二处缺陷）
        async def mutated_exec_collect(self, node, context):
            from backend.services.collector_manager import CollectorManager as CM
            from backend.services.config_manager import ConfigManager as CFG

            params = node.params
            collector = CM(CFG(), user_id=params.get("user_id"))
            try:
                await collector.initialize(user_id=params.get("user_id"))
                results = await collector.collect(
                    platforms=params.get("platforms", ["weibo"]),
                    keywords=params.get("keywords", []),
                    max_count=params.get("max_count", 10),
                )
            finally:
                await collector.cleanup()
            return {  # 旧写法：len(dataclass) → TypeError
                "collected_count": len(results) if results else 0,
                "items": results or [],
            }

        monkeypatch = fake_collector_env
        monkeypatch.setattr(wf_mod.NodeExecutor, "_exec_collect", mutated_exec_collect)

        node = NodeConfig(id="c1", type="collect", params={"user_id": 1})
        with pytest.raises(TypeError):
            await NodeExecutor().execute(node, context={})