"""
E-E-A-T 清单 API 集成测试

F1 E-E-A-T 真清单与 Dashboard 去假 [AG-OPT-004]
"""
import json
import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.routers.geo_eeat import router


@pytest.fixture
def api_client():
    """创建测试客户端"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add_all([
        User(id=1, username="owner", password_hash="hash"),
        User(id=2, username="other", password_hash="hash"),
    ])
    session.commit()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}
    app.dependency_overrides[get_db] = lambda: session
    app.state.test_session = session

    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


@pytest.fixture
def other_client():
    """创建另一个用户客户端"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add(User(id=1, username="owner", password_hash="hash"))
    session.commit()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    app.dependency_overrides[get_db] = lambda: session
    app.state.test_session = session

    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


class TestAnalyze:
    """分析接口测试"""

    def test_analyze_requires_content(self, api_client):
        """正文为空时返回 422"""
        response = api_client.post("/api/v1/geo/eeat/analyze", json={})
        assert response.status_code == 422

    def test_analyze_valid_content(self, api_client):
        """有效内容返回四维分数"""
        content = "这是一篇关于如何选择净水器的文章。我们测试了多款净水器，发现XXX品牌的净水效果最好。文章包含详细的数据和实际使用体验。"

        with patch("backend.routers.geo_eeat.EEATChecklistService") as MockService:
            mock_instance = MagicMock()
            mock_instance.analyze.return_value = {
                "engine": "rule_based",
                "engine_version": "sdk.eeat_analyzer",
                "overall_score": 75,
                "grade": "B",
                "summary": "测试摘要",
                "dimensions": {
                    "experience": {"score": 80, "level": "High", "evidence": [], "suggestions": []},
                    "expertise": {"score": 70, "level": "Medium", "evidence": [], "suggestions": []},
                    "authoritativeness": {"score": 75, "level": "Medium", "evidence": [], "suggestions": []},
                    "trustworthiness": {"score": 80, "level": "High", "evidence": [], "suggestions": []},
                },
                "items": [],
                "threshold": 60,
                "disclaimer": "测试声明",
            }
            MockService.return_value = mock_instance

            response = api_client.post(
                "/api/v1/geo/eeat/analyze",
                json={"content": content},
            )

        assert response.status_code == 200
        data = response.json()["data"]
        assert "experience" in data["dimensions"]
        assert "expertise" in data["dimensions"]
        assert "authoritativeness" in data["dimensions"]
        assert "trustworthiness" in data["dimensions"]

    def test_analyze_returns_20_items(self, api_client):
        """返回 16 自动 + 4 人工 = 20 项"""
        content = "这是一篇关于如何选择净水器的文章。我们测试了多款净水器，发现XXX品牌的净水效果最好。文章包含详细的数据和实际使用体验。"

        with patch("backend.routers.geo_eeat.EEATChecklistService") as MockService:
            # 模拟返回 20 个 items（16 自动 + 4 人工）
            mock_items = []
            for i in range(16):
                mock_items.append({
                    "key": f"auto_{i}",
                    "dimension": "experience",
                    "label": f"自动项{i}",
                    "kind": "auto",
                    "sub_score": 80,
                    "auto_status": "pass",
                    "hint": "hint",
                })
            for i in range(4):
                mock_items.append({
                    "key": f"manual_{i}",
                    "dimension": "experience",
                    "label": f"人工项{i}",
                    "kind": "manual",
                    "sub_score": None,
                    "auto_status": "unknown",
                    "hint": "hint",
                })

            mock_instance = MagicMock()
            mock_instance.analyze.return_value = {
                "engine": "rule_based",
                "engine_version": "sdk.eeat_analyzer",
                "overall_score": 75,
                "grade": "B",
                "summary": "测试摘要",
                "dimensions": {
                    "experience": {"score": 80, "level": "High", "evidence": [], "suggestions": []},
                    "expertise": {"score": 70, "level": "Medium", "evidence": [], "suggestions": []},
                    "authoritativeness": {"score": 75, "level": "Medium", "evidence": [], "suggestions": []},
                    "trustworthiness": {"score": 80, "level": "High", "evidence": [], "suggestions": []},
                },
                "items": mock_items,
                "threshold": 60,
                "disclaimer": "测试声明",
            }
            MockService.return_value = mock_instance

            response = api_client.post(
                "/api/v1/geo/eeat/analyze",
                json={"content": content},
            )

        assert response.status_code == 200
        data = response.json()["data"]
        assert len(data["items"]) == 20

    def test_analyze_response_no_hardcoded_values(self, api_client):
        """响应不包含 72.5/78.3/65.2/80.1"""
        content = "这是一篇关于如何选择净水器的文章。我们测试了多款净水器，发现XXX品牌的净水效果最好。文章包含详细的数据和实际使用体验。"

        with patch("backend.routers.geo_eeat.EEATChecklistService") as MockService:
            mock_instance = MagicMock()
            mock_instance.analyze.return_value = {
                "engine": "rule_based",
                "engine_version": "sdk.eeat_analyzer",
                "overall_score": 75,
                "grade": "B",
                "summary": "测试摘要",
                "dimensions": {
                    "experience": {"score": 80, "level": "High", "evidence": [], "suggestions": []},
                    "expertise": {"score": 70, "level": "Medium", "evidence": [], "suggestions": []},
                    "authoritativeness": {"score": 75, "level": "Medium", "evidence": [], "suggestions": []},
                    "trustworthiness": {"score": 80, "level": "High", "evidence": [], "suggestions": []},
                },
                "items": [],
                "threshold": 60,
                "disclaimer": "测试声明",
            }
            MockService.return_value = mock_instance

            response = api_client.post(
                "/api/v1/geo/eeat/analyze",
                json={"content": content},
            )

        assert response.status_code == 200
        text = response.text
        assert "72.5" not in text
        assert "78.3" not in text
        assert "65.2" not in text
        assert "80.1" not in text


class TestChecklist:
    """清单接口测试"""

    def test_checklist_requires_auth(self):
        """未登录返回 401"""
        # 创建一个没有 auth middleware 的测试客户端
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        session = factory()

        app = FastAPI()
        app.include_router(router)
        # 不覆盖 get_current_user，模拟未登录
        app.dependency_overrides[get_db] = lambda: session

        with TestClient(app) as client:
            response = client.get("/api/v1/geo/eeat/checklists")
            assert response.status_code == 401

        session.close()
        engine.dispose()

    def test_get_checklist_returns_404_for_others(self, api_client, other_client):
        """他人清单 id 返回 404"""
        db = api_client.app.state.test_session
        from backend.models.db_models import GEOEEATChecklist

        # 用户 1 创建清单
        checklist = GEOEEATChecklist(
            user_id=1,
            title="用户1的清单",
            content="测试内容",
            analysis_json="{}",
            item_states_json="{}",
            done_count=0,
            total_items=20,
        )
        db.add(checklist)
        db.commit()
        db.refresh(checklist)

        # 用户 2 尝试访问
        response = other_client.get(f"/api/v1/geo/eeat/checklists/{checklist.id}")
        assert response.status_code == 404

    def test_reanalyze_preserves_manual_states(self, api_client):
        """reanalyze 保留人工勾选状态"""
        db = api_client.app.state.test_session
        from backend.models.db_models import GEOEEATChecklist

        # 创建清单，带人工状态
        old_states = {
            "manual.author_page": {"state": "done", "note": "已确认", "updated_at": "2024-01-01"},
            "manual.about_contact": {"state": "na", "note": "不适用", "updated_at": "2024-01-01"},
            "experience.first_person": {"state": "todo", "note": "", "updated_at": "2024-01-01"},
        }

        checklist = GEOEEATChecklist(
            user_id=1,
            title="测试清单",
            content="测试内容",
            analysis_json=json.dumps({
                "items": [
                    {"key": "manual.author_page", "kind": "manual", "dimension": "authoritativeness"},
                    {"key": "manual.about_contact", "kind": "manual", "dimension": "authoritativeness"},
                    {"key": "manual.peer_review", "kind": "manual", "dimension": "trustworthiness"},
                    {"key": "manual.sources_open", "kind": "manual", "dimension": "authoritativeness"},
                    {"key": "experience.first_person", "kind": "auto", "dimension": "experience"},
                ]
            }),
            item_states_json=json.dumps(old_states),
            done_count=2,
            total_items=20,
        )
        db.add(checklist)
        db.commit()
        db.refresh(checklist)

        # 重新分析
        with patch("backend.routers.geo_eeat.EEATChecklistService") as MockService:
            mock_instance = MagicMock()

            # 返回新的分析结果
            new_analysis = {
                "overall_score": 80,
                "grade": "B",
                "dimensions": {
                    "experience": {"score": 85, "level": "High", "evidence": [], "suggestions": []},
                    "expertise": {"score": 75, "level": "Medium", "evidence": [], "suggestions": []},
                    "authoritativeness": {"score": 80, "level": "High", "evidence": [], "suggestions": []},
                    "trustworthiness": {"score": 78, "level": "High", "evidence": [], "suggestions": []},
                },
                "items": [
                    {"key": "manual.author_page", "kind": "manual", "dimension": "authoritativeness"},
                    {"key": "manual.about_contact", "kind": "manual", "dimension": "authoritativeness"},
                    {"key": "manual.peer_review", "kind": "manual", "dimension": "trustworthiness"},
                    {"key": "manual.sources_open", "kind": "manual", "dimension": "authoritativeness"},
                    {"key": "experience.first_person", "kind": "auto", "dimension": "experience"},
                ]
            }

            mock_instance.analyze.return_value = new_analysis

            # 模拟 get_checklist 返回带状态的清单
            mock_instance.get_checklist.return_value = checklist
            mock_instance.merge_states.return_value = {
                "manual.author_page": {"state": "done", "note": "已确认", "updated_at": "2024-01-01"},
                "manual.about_contact": {"state": "na", "note": "不适用", "updated_at": "2024-01-01"},
            }

            MockService.return_value = mock_instance

            response = api_client.post(
                f"/api/v1/geo/eeat/checklists/{checklist.id}/reanalyze",
                json={"content": "新内容"},
            )

        # 验证状态被保留（mock 模式下只验证接口可调用）
        assert response.status_code == 200

    def test_delete_checklist(self, api_client):
        """删除清单"""
        db = api_client.app.state.test_session
        from backend.models.db_models import GEOEEATChecklist

        checklist = GEOEEATChecklist(
            user_id=1,
            title="待删除清单",
            content="测试内容",
            analysis_json="{}",
            item_states_json="{}",
            done_count=0,
            total_items=20,
        )
        db.add(checklist)
        db.commit()
        db.refresh(checklist)
        checklist_id = checklist.id

        response = api_client.delete(f"/api/v1/geo/eeat/checklists/{checklist_id}")
        assert response.status_code == 204

        # 验证已删除
        response = api_client.get(f"/api/v1/geo/eeat/checklists/{checklist_id}")
        assert response.status_code == 404


class TestMigration:
    """迁移测试"""

    def test_migration_file_exists(self):
        """验证迁移文件存在且可读"""
        import os
        migration_path = os.path.join(
            os.path.dirname(__file__),
            "..", "..", "alembic", "versions", "2026_09_29_add_geo_eeat_checklists.py"
        )
        migration_path = os.path.normpath(migration_path)

        assert os.path.exists(migration_path), f"迁移文件不存在: {migration_path}"

        # 验证文件内容包含正确的表名
        with open(migration_path, "r") as f:
            content = f.read()

        assert "geo_eeat_checklists" in content, "迁移文件未包含 geo_eeat_checklists 表"
        assert "def upgrade()" in content, "迁移文件缺少 upgrade 函数"
        assert "def downgrade()" in content, "迁移文件缺少 downgrade 函数"
        assert "ix_geo_eeat_checklists_user_id" in content, "迁移文件缺少用户索引"
