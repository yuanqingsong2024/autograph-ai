"""BE-6 字段文案与数据补全（D-S3 / C-S8 / C-S9 后端侧）回归测试。

覆盖：
- T-BE6-1 format_size：B/KB/MB/GB 边界 + 负数/None 兜底；禁止出现无单位裸数字。
- T-BE6-2 GET /api/v1/storage/files：每条记录返回 name（文件名）+ storage（可读存储）+
  size（带单位），并新增同源 summary（file_count / total_size_bytes / total_size_human）。
- T-BE6-3 运行列表与详情：返回 engine + engine_label，禁止 raw 技术码出现在文案字段。
- T-BE6-4 GET /api/v1/geo/dashboard/platforms：平台清单与 /api/v1/geo/platforms 全枚举同源。

每条用例都写明「变异了什么 → 哪条用例打红 → 还原转绿」以便评审。
"""
from __future__ import annotations

import pytest
from typing import Any
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.routers.geo_dashboard import router as geo_dashboard_router
from backend.routers.geo import router as geo_router
from backend.routers.storage import router as storage_router
from backend.services.storage.size_utils import format_size


# ---------------------------------------------------------------------------
# T-BE6-1 format_size 单位正确性
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "raw,expected",
    [
        (0, "0 B"),
        (512, "512 B"),
        (1024, "1.00 KB"),
        (1462, "1.43 KB"),  # 走查报告里两行的裸数字之一
        (1496, "1.46 KB"),  # 走查报告里两行的裸数字之二
        (1024 * 1024, "1.00 MB"),
        (3 * 1024 * 1024 * 1024, "3.00 GB"),
        (-100, "0 B"),       # 负数兜底
        (None, "0 B"),       # None 兜底
        ("abc", "0 B"),      # 非数字兜底
    ],
)
def test_tb6_1_format_size_has_unit(raw, expected):
    """变异：删除 format_size 单位后缀（裸数字）→ 本用例打红；还原转绿。"""
    out = format_size(raw)
    assert out == expected
    assert any(u in out for u in ("B", "KB", "MB", "GB", "TB", "PB"))
    # 不得返回「无单位裸数字」
    assert out.split()[-1] not in ("", "0", "1462", "1496")


# ---------------------------------------------------------------------------
# T-BE6-2 storage/files 字段补全 + 汇总同源
# ---------------------------------------------------------------------------
class _FakeStorageManager:
    """模拟存储后端，list_files 返回 raw file_path + 裸字节 + storage_type。"""

    def list_files(self, *, prefix: str = "", limit: int = 100):
        return [
            {
                "file_path": "avatars/qa_upload_a.txt",
                "size": 1462,
                "storage_type": "local",
                "last_modified": "2026-12-09T10:00:00",
            },
            {
                "file_path": "exports/report_b.csv",
                "size": 1496,
                "storage_type": "local",
                "last_modified": "2026-12-09T11:00:00",
            },
        ]


@pytest.fixture
def storage_client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add(User(id=1, username="owner", password_hash="hash"))
    session.commit()

    app = FastAPI()
    app.include_router(storage_router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}

    # 注入假存储管理器（避免依赖 MinIO/本地目录）
    import backend.routers.storage as storage_module
    original = storage_module._storage_manager
    storage_module._storage_manager = _FakeStorageManager()
    with TestClient(app) as client:
        yield client
    storage_module._storage_manager = original
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def test_tb6_2_storage_files_fields_and_summary(storage_client):
    """变异：把 _normalize_file_record 移除（恢复裸 size/file_path/storage_type）→ 本用例打红。"""
    resp = storage_client.get("/api/v1/storage/files")
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    files = data["files"]
    assert len(files) == 2

    for f in files:
        # 文件名列：必须有 name，且不能是空字符串
        assert f.get("name"), f"文件名缺失: {f}"
        # 存储列：必须是可读中文标签，不能是技术码
        assert f.get("storage") == "本地存储", f"存储位置缺失/技术码: {f}"
        # 大小列：必须带单位
        assert f.get("size", "").endswith(("B", "KB", "MB", "GB", "TB", "PB")), f
        assert f["size"] not in ("1462", "1496"), f"裸数字未格式化: {f}"

    # 同源汇总：file_count 与 total_size_bytes 必须能从上面同一组数据算出来
    summary = data["summary"]
    assert summary["file_count"] == len(files) == 2
    assert summary["total_size_bytes"] == 1462 + 1496
    assert summary["total_size_human"] == format_size(1462 + 1496)


# ---------------------------------------------------------------------------
# T-BE6-4 geo/dashboard/platforms 与 geo/platforms 全枚举同源
# ---------------------------------------------------------------------------
@pytest.fixture
def geo_client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, expire_on_commit=False)()
    session.add(User(id=1, username="owner", password_hash="hash"))
    session.commit()

    app = FastAPI()
    app.include_router(geo_router)
    app.include_router(geo_dashboard_router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def test_tb6_4_dashboard_platforms_matches_geo_platforms(geo_client):
    """变异：dashboard 平台清单恢复为写死 4 个 → 本用例打红。"""
    full = geo_client.get("/api/v1/geo/platforms").json()
    lite = geo_client.get("/api/v1/geo/dashboard/platforms").json()

    full_ids = {p["id"] for p in full["data"]["platforms"]}
    lite_ids = {p["id"] for p in lite["data"]["platforms"]}

    # 全枚举 15 个平台（10 CN + 5 GLOBAL），dashboard 不再缩水成 4 个
    assert len(full_ids) == 15
    assert lite_ids == full_ids, f"dashboard 平台清单缺失: {full_ids - lite_ids}"

    # 每个平台必须有 status，且取值在合法集合里
    for p in lite["data"]["platforms"]:
        assert p["status"] in {"active", "inactive", "coming_soon"}, p


# ---------------------------------------------------------------------------
# T-BE6-3 运行列表/详情暴露 engine_label（自建 app + in-memory sqlite，隔离配额）
# ---------------------------------------------------------------------------
def _be6_api_client() -> tuple[FastAPI, Any, Any]:
    """自建追踪器域 app + in-memory sqlite + 覆盖配额依赖，避免触真实配额/全局库。"""
    from backend.core.database import get_db
    from backend.middleware.quota_middleware import require_quota
    from backend.routers.geo_promotion import router as geo_promotion_router
    from backend.routers.geo_promotion_support import reset_idempotency

    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, expire_on_commit=False)()
    session.add(User(id=1, username="owner", password_hash="hash"))
    session.commit()

    app = FastAPI()
    app.include_router(geo_promotion_router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}

    def _override_get_db():
        yield session

    app.dependency_overrides[get_db] = _override_get_db
    # 覆盖配额依赖：不消耗真实配额，专注验证 engine_label 文案
    async def _pass_quota():
        return None

    app.dependency_overrides[require_quota("ai_visibility_sample")] = _pass_quota

    reset_idempotency()
    app.state.test_session = session
    return app, session, engine


def test_tb6_3_run_row_exposes_engine_label():
    """变异：从 _run_row 移除 engine_label 字段 → 本用例打红；还原转绿。"""
    from backend.tests.api.test_ai_visibility_api import build_brand_and_frozen_set

    app, session, engine = _be6_api_client()
    try:
        with TestClient(app) as api_client:
            ids = build_brand_and_frozen_set(api_client)
            brand_id = ids["brand_id"]
            campaign_id = ids["campaign_id"]
            set_id = ids["question_set_id"]

            # 建追踪器（engines 默认 own_model_api）
            r = api_client.post(
                "/api/v1/geo-promotion/ai-trackers",
                json={
                    "campaign_id": campaign_id,
                    "brand_profile_id": brand_id,
                    "name": "BE-6 引擎文案回归",
                    "question_set_id": set_id,
                },
            )
            assert r.status_code == 201, r.text
            tracker_id = r.json()["data"]["tracker"]["id"]

            # 发起一次运行（会建 pending observations）
            run_resp = api_client.post(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs", json={})
            assert run_resp.status_code in (200, 201, 202), run_resp.text
            payload = run_resp.json().get("data", {})
            run_id = payload["run"]["id"] if "run" in payload else payload.get("id")

            list_resp = api_client.get(f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs")
            assert list_resp.status_code == 200
            runs = list_resp.json()["data"]["runs"]
            assert runs, "运行列表不应为空"
            row = next((x for x in runs if x["id"] == run_id), runs[0])
            assert row.get("engine") == "own_model_api"
            # 关键：文案字段必须是中文可读名，不能是裸技术码
            assert row.get("engine_label") == "自有模型 API"
            assert "own_model_api" not in (row.get("engine_label") or "")

            # 详情接口也要一致
            detail = api_client.get(
                f"/api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{row['id']}"
            )
            assert detail.status_code == 200
            d = detail.json()["data"]
            assert d.get("engine_label") == "自有模型 API"
    finally:
        app.dependency_overrides.clear()
        session.close()
        engine.dispose()
