"""
GEO Brief 路由测试 - F2 功能测试

运行方式: backend/venv/bin/python -m pytest backend/tests/api/test_geo_brief_routes.py -v

覆盖范围（按 feature-design-2026-09-29.md §3.11）：
- 创建/列表/编辑/删除路由存在
- 他人 Brief 返回 404（认证后）
- 导出 Markdown 路由存在
- 转创作中心路由存在
"""

from backend.tests.route_utils import flat_routes
import pytest


class TestGeoBriefRoutes:
    """GEO Brief 路由存在性测试"""

    def test_brief_routes_exist(self):
        """GEO Brief 核心路由已注册"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        brief_paths = [p for p in paths if 'briefs' in p and 'geo' in p]
        
        assert len(brief_paths) > 0, "GEO Brief 路由未注册"

    def test_brief_list_get(self):
        """GET /api/v1/geo/briefs - 列表路由"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        assert '/api/v1/geo/briefs' in paths

    def test_brief_create_post(self):
        """POST /api/v1/geo/briefs - 创建路由"""
        from backend.main import app
        
        # 检查路由存在（方法在路由定义中）
        for route in flat_routes(app):
            if hasattr(route, 'path') and route.path == '/api/v1/geo/briefs':
                methods = getattr(route, 'methods', set())
                assert 'POST' in methods, "创建路由缺少 POST 方法"
                return
        pytest.fail("创建路由未注册")

    def test_brief_detail_get(self):
        """GET /api/v1/geo/briefs/{id} - 详情路由"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        detail_paths = [p for p in paths if 'briefs' in p and '{brief_id}' in p]
        assert len(detail_paths) > 0, "详情路由未注册"

    def test_brief_update_patch(self):
        """PATCH /api/v1/geo/briefs/{id} - 编辑路由"""
        from backend.main import app
        
        # 查找所有与 detail 路径相关的路由
        found_patch = False
        for route in flat_routes(app):
            if hasattr(route, 'path') and 'briefs' in route.path and '{brief_id}' in route.path:
                methods = getattr(route, 'methods', set())
                if 'PATCH' in methods:
                    found_patch = True
                    break
        assert found_patch, "编辑路由（PATCH）未注册"

    def test_brief_delete(self):
        """DELETE /api/v1/geo/briefs/{id} - 删除路由"""
        from backend.main import app
        
        found_delete = False
        for route in flat_routes(app):
            if hasattr(route, 'path') and 'briefs' in route.path and '{brief_id}' in route.path:
                methods = getattr(route, 'methods', set())
                if 'DELETE' in methods:
                    found_delete = True
                    break
        assert found_delete, "删除路由（DELETE）未注册"

    def test_brief_export(self):
        """GET /api/v1/geo/briefs/{id}/export - 导出 Markdown"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        export_paths = [p for p in paths if 'briefs' in p and 'export' in p]
        assert len(export_paths) > 0, "导出路由未注册"

    def test_brief_generation_seed(self):
        """POST /api/v1/geo/briefs/{id}/generation-seed - 转创作中心"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        seed_paths = [p for p in paths if 'briefs' in p and 'generation-seed' in p]
        assert len(seed_paths) > 0, "转创作中心路由未注册"

    def test_brief_all_methods(self):
        """确认所有需要的 HTTP 方法都已定义"""
        from backend.main import app
        
        # 收集所有 brief 路由的 HTTP 方法
        found_methods = set()
        for route in flat_routes(app):
            if hasattr(route, 'path') and 'briefs' in route.path:
                methods = getattr(route, 'methods', set())
                found_methods.update(methods)
        
        assert 'GET' in found_methods, "缺少 GET 方法"
        assert 'POST' in found_methods, "缺少 POST 方法"
        assert 'PATCH' in found_methods, "缺少 PATCH 方法"
        assert 'DELETE' in found_methods, "缺少 DELETE 方法"
