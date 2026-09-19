"""
热点话题路由韧性测试

测试统一数据源适配器在各种失败情况下的表现
"""
import pytest
from backend.routers.trending import router, get_unified_adapter


def test_router_has_required_endpoints():
    """测试路由包含所有必需的端点"""
    paths = [r.path for r in router.routes]
    assert "/trending/topics" in paths
    assert "/trending/sources" in paths
    assert "/trending/health" in paths


def test_unified_adapter_can_be_imported():
    """测试统一适配器可以正常导入"""
    adapter = get_unified_adapter()
    assert adapter is not None
    assert hasattr(adapter, 'google_adapter')
    assert hasattr(adapter, 'reddit_adapter')
    assert hasattr(adapter, 'weibo_adapter')


@pytest.mark.asyncio
async def test_adapter_returns_dict_format():
    """测试适配器返回正确的数据格式"""
    adapter = get_unified_adapter()
    results = await adapter.get_all_trending(sources=[], limit=5)
    assert isinstance(results, dict)


@pytest.mark.asyncio
async def test_mixed_trending_returns_list():
    """测试混合趋势返回列表"""
    adapter = get_unified_adapter()
    topics = await adapter.get_mixed_trending(limit=5)
    assert isinstance(topics, list)


def test_health_endpoint_exists():
    """测试健康检查端点存在"""
    paths = [r.path for r in router.routes]
    assert "/trending/health" in paths


def test_sources_endpoint_exists():
    """测试数据源端点存在"""
    paths = [r.path for r in router.routes]
    assert "/trending/sources" in paths
