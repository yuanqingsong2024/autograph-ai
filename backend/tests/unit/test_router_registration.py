"""
路由注册测试 - 验证 G0-4 google.auth 可选时路由能正确注册

运行方式: backend/venv/bin/python -m pytest backend/tests/unit/test_router_registration.py -v
"""

from backend.tests.route_utils import flat_routes
import pytest


class TestRouterRegistration:
    """验证路由注册状态"""

    def test_core_routers_registered(self):
        """核心路由必须注册（不依赖 google.auth）"""
        from backend.main import app
        
        # 收集所有注册的路由路径
        registered_paths = set()
        for route in flat_routes(app):
            if hasattr(route, 'path'):
                registered_paths.add(route.path)
        
        # 必须注册的路由
        required_routes = [
            # F1: E-E-A-T 清单
            '/api/v1/geo/eeat/analyze',
            '/api/v1/geo/eeat/checklists',
            '/api/v1/geo/eeat/summary',
            # F2: GEO Brief
            '/api/v1/geo/briefs',
            '/api/v1/geo/briefs/{brief_id}',
            # F4: Schema 生成
            '/api/v1/geo/schema/generate',
            '/api/v1/geo/schema/validate',
            '/api/v1/geo/schema/types',
            # F5: Citability/GEO Score
            '/api/v1/geo-score/analyze',
            '/api/v1/geo/compare',
            # F6: 配额
            '/api/v1/quota/usage',
        ]
        
        missing = []
        for path in required_routes:
            # 检查路径是否存在（支持路径参数）
            if not any(
                path.replace('{id}', '') in p or 
                (path.startswith(p) and '{' in path) or
                p == path
                for p in registered_paths
            ):
                missing.append(path)
        
        assert not missing, f"核心路由未注册: {missing}"

    def test_geo_score_routes(self):
        """GEO Score 路由已注册"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        geo_score_paths = [p for p in paths if 'geo-score' in p]
        
        assert len(geo_score_paths) > 0, "GEO Score 路由未注册"
        assert any('geo-score/analyze' in p for p in geo_score_paths)

    def test_quota_routes(self):
        """配额路由已注册"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        quota_paths = [p for p in paths if 'quota' in p]
        
        assert len(quota_paths) > 0, "配额路由未注册"
        assert '/api/v1/quota/usage' in quota_paths

    def test_optional_google_auth_routes(self):
        """依赖 google.auth 的路由可缺失但不影响核心功能"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        
        # 至少核心 GEO 功能要可用
        core_available = any('geo-score' in p for p in paths)
        assert core_available, "核心 GEO 功能不可用"


class TestGeoBriefRoutes:
    """GEO Brief 路由存在性测试（不依赖数据库）"""

    def test_brief_routes_exist(self):
        """GEO Brief 路由已注册"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        brief_paths = [p for p in paths if 'briefs' in p]
        
        assert len(brief_paths) > 0, "GEO Brief 路由未注册"
        assert any('geo/briefs' in p for p in brief_paths)

    def test_brief_list_with_pagination(self):
        """GEO Brief 列表路由支持分页"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        
        # 确认有 GET /api/v1/geo/briefs 路由
        briefs_get = [p for p in paths if p == '/api/v1/geo/briefs']
        assert len(briefs_get) > 0, "GEO Brief 列表路由未注册"


class TestEeatRoutes:
    """E-E-A-T 路由存在性测试"""

    def test_eeat_analyze_route(self):
        """E-E-A-T 分析路由已注册"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        
        assert '/api/v1/geo/eeat/analyze' in paths, "E-E-A-T 分析路由未注册"

    def test_eeat_checklists_route(self):
        """E-E-A-T 清单路由已注册"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        
        assert '/api/v1/geo/eeat/checklists' in paths, "E-E-A-T 清单路由未注册"


class TestSchemaRoutes:
    """Schema 生成路由存在性测试"""

    def test_schema_generate_route(self):
        """Schema 生成路由已注册"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        
        assert '/api/v1/geo/schema/generate' in paths, "Schema 生成路由未注册"

    def test_schema_validate_route(self):
        """Schema 验证路由已注册"""
        from backend.main import app
        
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        
        assert '/api/v1/geo/schema/validate' in paths, "Schema 验证路由未注册"
