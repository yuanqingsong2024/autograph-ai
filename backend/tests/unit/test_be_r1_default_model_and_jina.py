"""BE-R1 · 默认模型可取 + Jina 鉴权三态 用例。

鉴别力原则（BE-R1-6）：每条用例都对应一个可变异的实现点；
变异该实现点 → 对应用例打红 → 还原后转绿。不 mock 成固定成功。

覆盖：
- BE-R1-1：缺配置时报错可读可操作（不再是无指引的「未配置任何AI模型」）；
  配置就绪（provider+model+is_default）后业务链路能取到默认模型。
- BE-R1-3：Jina 鉴权三态可区分——①未配置 key ②key 无效(401/403) ③上游故障(其他状态码)；
  三态均抛可读中文，且绝不静默降级成「检测完成」。
"""

import asyncio

import pytest

from backend.services.ai_model_manager import AIModelManager
from backend.services.citation_tracker_service import CitationTracker, JinaAuthError


# ---------------------------------------------------------------------------
# BE-R1-1 · 默认模型可取
# ---------------------------------------------------------------------------

def test_get_adapter_without_any_model_raises_readable_guidance():
    """变异点：get_adapter 缺默认模型时退回无指引文案「未配置任何AI模型」。

    期望：报错为可读可操作中文，写明「未配置」并给出入口路径（设置 → AI 模型），
    且不含旧的无指引文案。
    """
    mgr = AIModelManager()
    # 模拟全站无任何适配器（线上测试库三表 0 行的真实空态）
    mgr.adapters = {}
    mgr.default_model = None

    with pytest.raises(Exception) as exc:
        mgr.get_adapter()

    msg = str(exc.value)
    assert "未配置" in msg
    # 可操作：给出配置入口路径
    assert "设置" in msg and "AI 模型" in msg
    # 不再是无指引文案
    assert msg.strip() != "未配置任何AI模型"


def test_get_adapter_with_models_but_no_default_gives_set_default_guidance():
    """有适配器但未设默认 → 提示「设为默认」，与「完全未配置」区分开。"""
    mgr = AIModelManager()
    mgr.adapters = {"dummy": object()}  # 有适配器
    mgr.default_model = None

    with pytest.raises(Exception) as exc:
        mgr.get_adapter()

    msg = str(exc.value)
    assert "默认模型" in msg
    assert "设置" in msg


def test_get_adapter_returns_default_when_configured():
    """配置就绪（有适配器 + 设了默认）⇒ 业务链路能取到该默认模型（注入式，非线上真实数据）。"""
    mgr = AIModelManager()
    sentinel = object()
    mgr.adapters = {"provider/model-x": sentinel}
    mgr.default_model = "provider/model-x"

    adapter = mgr.get_adapter()  # 不传 model，应回落到默认
    assert adapter is sentinel


# ---------------------------------------------------------------------------
# BE-R1-3 · Jina 鉴权三态
# ---------------------------------------------------------------------------

def _make_tracker(with_key: bool) -> CitationTracker:
    """构造 tracker，控制是否带 jina key（_search_with_jina 与平台无关）。"""
    return CitationTracker(jina_api_key=("k" if with_key else None))


def test_jina_without_key_raises_configurable_readable_error():
    """三态①：未配置 key → 可读中文，写明「未配置」+ 配置项名，绝不能降级成检测完成。"""
    t = _make_tracker(with_key=False)
    with pytest.raises(JinaAuthError) as exc:
        asyncio.run(t._search_with_jina("测试关键词", "正文", "标题"))
    msg = str(exc.value)
    assert "未配置" in msg
    assert "JINA_READER_API_KEY" in msg


def test_jina_401_raises_invalid_key_not_generic():
    """三态②：key 已配置但上游返回 401 → 区分为「key 无效」，不是笼统「Jina API error: 401」。"""
    t = _make_tracker(with_key=True)

    class _Resp:
        status_code = 401
        def json(self):
            return {}

    class _Client:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *a):
            return False
        async def get(self, *a, **k):
            return _Resp()

    import httpx
    orig = httpx.AsyncClient
    httpx.AsyncClient = lambda *a, **k: _Client()
    try:
        with pytest.raises(JinaAuthError) as exc:
            asyncio.run(t._search_with_jina("kw", "content", "title"))
    finally:
        httpx.AsyncClient = orig
    msg = str(exc.value)
    assert "无效" in msg or "过期" in msg
    assert "401" in msg


def test_jina_500_raises_upstream_fault_distinct_from_auth():
    """三态③：key 已配置、上游 500 → 归为「上游故障」，与「key 无效」用不同文案区分。"""
    t = _make_tracker(with_key=True)

    class _Resp:
        status_code = 500
        def json(self):
            return {}

    class _Client:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *a):
            return False
        async def get(self, *a, **k):
            return _Resp()

    import httpx
    orig = httpx.AsyncClient
    httpx.AsyncClient = lambda *a, **k: _Client()
    try:
        # 上游故障抛普通 Exception（非 JinaAuthError），文案含「上游」
        with pytest.raises(Exception) as exc:
            asyncio.run(t._search_with_jina("kw", "content", "title"))
    finally:
        httpx.AsyncClient = orig
    msg = str(exc.value)
    assert "上游" in msg
    assert "500" in msg
    # 上游故障不应被误判成鉴权错误
    assert not isinstance(exc.value, JinaAuthError)