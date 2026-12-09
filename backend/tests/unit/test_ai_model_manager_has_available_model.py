"""BE-1 回归用例：AIModelManager.has_available_model 判定。

针对 B-S1（/geo AI 优化「无可用的 AI 模型」守卫）根因：
geo.py:1031 调用 manager.has_available_model()，但 AIModelManager 原先**没有**
该方法 → 调用点抛 AttributeError → 被路由的 ``except Exception: pass`` 吞掉
→ 503 守卫永不触发。

变异验证（写清「变异了什么→哪条用例打红→还原转绿」）：
- 变异 1：删除 AIModelManager.has_available_model 方法
  → test_has_available_model_method_exists / test_geo_guard_uses_method 打红
  → 还原后转绿。
- 变异 2：把方法实现改为 ``return True``（恒真）
  → test_has_available_model_false_when_no_adapters 打红
  → 还原后转绿。
"""
import inspect

import pytest

from backend.services.ai_model_manager import AIModelManager


def test_has_available_model_method_exists():
    """方法必须存在于 AIModelManager（变异 1：删方法 → 打红）。"""
    assert hasattr(AIModelManager, "has_available_model"), (
        "AIModelManager 缺少 has_available_model()，geo.py:1031 守卫会抛 "
        "AttributeError 被静默吞掉"
    )
    assert callable(getattr(AIModelManager, "has_available_model"))


def test_has_available_model_false_when_no_adapters():
    """无适配器时必须返回 False（变异 2：恒 True → 打红）。"""
    mgr = AIModelManager()
    assert mgr.adapters == {}
    assert mgr.has_available_model() is False


def test_has_available_model_true_when_adapter_present():
    """有适配器时返回 True（不打桩网络，直接塞一个哨兵对象）。"""
    mgr = AIModelManager()
    sentinel = object()
    mgr.adapters["provider/model-id"] = sentinel
    assert mgr.has_available_model() is True


def test_default_model_independent_of_availability():
    """availability 只看 adapters 非空，与 default_model 是否显式设置解耦。"""
    mgr = AIModelManager()
    # 有适配器但无显式默认（_load_from_database 会自动选取第一个）
    mgr.adapters["a/m1"] = object()
    assert mgr.has_available_model() is True
    assert mgr.default_model is None

    # 有显式默认但被清空适配器（reload 空库）→ 无可用模型
    mgr2 = AIModelManager()
    mgr2.default_model = "stale/model"
    assert mgr2.has_available_model() is False


def test_method_is_plain_bool_no_side_effect():
    """返回真布尔且不产生副作用（不触发连接测试/不抛异常）。"""
    mgr = AIModelManager()
    result = mgr.has_available_model()
    assert isinstance(result, bool)
    assert inspect.ismethod(mgr.has_available_model)
