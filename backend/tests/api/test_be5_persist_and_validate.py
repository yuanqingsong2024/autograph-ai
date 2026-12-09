"""BE-5 · D-S2 / D-S4 后端侧回归

目标缺陷（来自 2026-12-09 走查报告，原文）：
- D-S2「保存提示成功但未持久化」两处
  ① 爬虫平台配置：微博「请求频率限制 10 改 9」→「保存配置」→「平台 weibo 配置已更新」，
     重开页面仍为 10（试两次均如此）。
  ② 个人资料偏好设置：「动画效果」关 →「偏好设置已保存」→ 刷新后开关又为开。
- D-S4 品牌配置：品牌名称/品牌网址均空可保存，缺必填校验。

走查者把 ① 归因于「保存没走真实持久化」，但代码里 PUT /crawler/config
只改内存里的 adapter.config（进程运行态），既不落库也没有读回 GET，
重开页面读的还是内存默认 10 ⇒ 真实根因是「改内存不落库」；
走查者把 ② 归因于「保存没真实持久化」，但用户资料 PUT 确实写库了，
真实根因是「前端发的 animationsEnabled 字段后端 Pydantic 模型不认识 →
静默丢弃 → 刷回默认 True」，与 ① 根因不同，本文件分别用例锁死。

本文件三组用例（全部走真实 db_manager / 真实 SQLAlchemy Session）：
- 爬虫配置：改前值 → 改后值 → 重读值 三段实测；写库异常回滚报错；边界校验
- 偏好设置：animationsEnabled=false 持久化 + 重读一致；None 不覆盖旧值
- 品牌档案：空名称创建/更新均拒绝；真实名称才落库
"""

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

from backend.core.database_config import db_manager
from backend.routers import crawler_management
from backend.services.collector_manager import CollectorManager
from backend.services.crawlers.base_crawler_adapter import CrawlerConfig
from backend.services.crawlers.weibo_adapter import WeiboCrawlerAdapter

_QA_KEY_PREFIX = "crawler_platform_config:qawalk-be5-"
# 隔离标记：测试只读写带此前缀的 system_settings 行，不碰真实平台（weibo/zhihu）行
_QA_PLATFORM = "qawalk-be5-platform"


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------
@pytest.fixture
def collector() -> CollectorManager:
    """真实 CollectorManager，只注册 QA 专用平台，避免污染真实 weibo/zhihu 配置。"""
    mgr = CollectorManager.__new__(CollectorManager)
    mgr.config_manager = None
    mgr.user_id = None
    mgr.juhe_adapter = None
    mgr.jina_adapter = None
    mgr.dify_adapter = None
    mgr.rate_limiter = None
    mgr.crawler_cache = None
    mgr.batch_writer = None
    mgr._cost_tracker = None
    # 用真实注册表，保证 crawler_adapters / crawler_status 行为与线上一致
    from backend.services.collector_registry import CrawlerAdapterRegistry

    mgr._crawler_registry = CrawlerAdapterRegistry()
    mgr.crawler_adapters = mgr._crawler_registry.adapters
    mgr.crawler_status = mgr._crawler_registry.statuses
    mgr._crawler_registry.register(
        _QA_PLATFORM, WeiboCrawlerAdapter(CrawlerConfig(enabled=True, rate_limit=10, cache_ttl=300)), None
    )
    return mgr


@pytest.fixture
def client(collector) -> TestClient:
    """挂载 crawler_management 路由，override 鉴权与采集管理器依赖。"""
    app = FastAPI()
    # 与线上 main.py 注册前缀一致：/api/v1/data-collection
    app.include_router(crawler_management.router, prefix="/api/v1/data-collection")
    app.dependency_overrides[crawler_management.get_collector_manager] = lambda: collector
    app.dependency_overrides[crawler_management.get_current_user] = lambda: {"id": 1}
    return TestClient(app)


def _cleanup_platform_rows(platform: str) -> None:
    db_manager.execute_update(
        "DELETE FROM system_settings WHERE setting_key = ?",
        [f"crawler_platform_config:{platform}"],
    )


@pytest.fixture(autouse=True)
def _isolate_platform_config():
    _cleanup_platform_rows(_QA_PLATFORM)
    yield
    _cleanup_platform_rows(_QA_PLATFORM)


# ---------------------------------------------------------------------------
# D-S2 · 爬虫平台配置
# ---------------------------------------------------------------------------
class TestCrawlerConfigPersistence:
    def test_save_then_reread_is_consistent(self, client):
        """改前值 → 改后值 → 重读值 三段实测（核心验收）。"""
        # ① 改前值：未持久化时读回默认 rate_limit=10
        before = client.get(f"/api/v1/data-collection/crawler/config/{_QA_PLATFORM}").json()
        assert before["status"] == "success"
        assert before["data"]["rate_limit"] == 10

        # ② 改后值：10 → 9，接口必须返回 9
        saved = client.put(
            f"/api/v1/data-collection/crawler/config/{_QA_PLATFORM}",
            params={"rate_limit": 9},
        ).json()
        assert saved["status"] == "success"
        assert saved["data"]["rate_limit"] == 9

        # ③ 重读值：重新请求配置接口（等价于「重开页面」），仍必须是 9
        reread = client.get(f"/api/v1/data-collection/crawler/config/{_QA_PLATFORM}").json()
        assert reread["data"]["rate_limit"] == 9

        # 真实落库证据：直接查 system_settings
        rows = db_manager.execute_query(
            "SELECT setting_value FROM system_settings WHERE setting_key = ?",
            [f"crawler_platform_config:{_QA_PLATFORM}"],
        )
        assert rows, "PUT 后 system_settings 必须出现该平台的配置行"
        persisted = json.loads(rows[0]["setting_value"])
        assert persisted["rate_limit"] == 9

        # cache_ttl 同口径
        client.put(
            f"/api/v1/data-collection/crawler/config/{_QA_PLATFORM}",
            params={"cache_ttl": 120},
        )
        reread2 = client.get(f"/api/v1/data-collection/crawler/config/{_QA_PLATFORM}").json()
        assert reread2["data"]["cache_ttl"] == 120

    def test_save_failure_rolls_back_and_reports_error(self, client, monkeypatch, collector):
        """写库失败：必须报错 + 内存运行态不被污染，不得先报成功。"""
        from backend.core import database_config

        def _boom(*args, **kwargs):
            raise RuntimeError("simulated db down")

        # 第一次调用（SELECT existing）放行，第二次（真实写入）炸掉
        real_query = db_manager.execute_query
        calls = {"n": 0}

        def _flaky_query(query, params=None):
            if "system_settings" in query:
                calls["n"] += 1
                if calls["n"] >= 2:
                    raise RuntimeError("simulated db down")
            return real_query(query, params)

        monkeypatch.setattr(database_config.db_manager, "execute_query", _flaky_query)
        monkeypatch.setattr(database_config.db_manager, "execute_update", _boom)

        resp = client.put(
            f"/api/v1/data-collection/crawler/config/{_QA_PLATFORM}",
            params={"rate_limit": 42},
        )
        assert resp.status_code == 500, "写库失败必须返回错误，不得 200 假成功"
        body = resp.json()
        assert "失败" in body["detail"] or "失败" in str(body)

        # 内存运行态回滚：仍是夹具初始值 10
        adapter = collector.crawler_adapters[_QA_PLATFORM]
        assert adapter.config.rate_limit == 10

    def test_invalid_rate_limit_rejected_without_persisting(self, client):
        resp = client.put(
            f"/api/v1/data-collection/crawler/config/{_QA_PLATFORM}",
            params={"rate_limit": 0},
        )
        assert resp.status_code == 422
        rows = db_manager.execute_query(
            "SELECT setting_value FROM system_settings WHERE setting_key = ?",
            [f"crawler_platform_config:{_QA_PLATFORM}"],
        )
        assert not rows, "非法值不得落库"

    def test_unknown_platform_404(self, client):
        resp = client.put("/api/v1/data-collection/crawler/config/nope", params={"rate_limit": 5})
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# D-S2 · 个人资料偏好设置（动画效果）
# ---------------------------------------------------------------------------
class TestPreferencesPersistence:
    @pytest.fixture
    def qa_user_id(self):
        """真实 users 行，跑完即清，不碰 QA复验-/QA走查- 数据。"""
        username = "qawalk-be5-pref-user"
        db_manager.execute_update("DELETE FROM users WHERE username = ?", [username])
        db_manager.execute_update(
            "INSERT INTO users (username, email, password_hash, created_at, updated_at) "
            "VALUES (?, ?, 'x', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
            [username, f"{username}@example.com"],
        )
        row = db_manager.execute_query("SELECT id FROM users WHERE username = ?", [username])
        uid = row[0]["id"]
        yield uid
        db_manager.execute_update("DELETE FROM users WHERE id = ?", [uid])

    async def _update(self, uid, payload: dict) -> dict:
        from backend.routers.user_profile import PreferencesUpdateRequest, update_preferences

        req = PreferencesUpdateRequest(**payload)
        return await update_preferences(req, {"id": uid})

    async def test_animations_disabled_persists(self, qa_user_id):
        """核心：前端发 animationsEnabled=false → 后端必须真正落库并可重读。"""
        result = await self._update(qa_user_id, {"animationsEnabled": False})
        assert result["success"] is True
        assert result["data"]["animationsEnabled"] is False

        # 模拟刷新页面：重新 GET 偏好设置
        from backend.routers.user_profile import get_preferences

        reread = await get_preferences({"id": qa_user_id})
        assert reread["data"]["animationsEnabled"] is False, "刷新后动画效果应仍为关"

        # 真实落库证据
        row = db_manager.execute_query(
            "SELECT preferences FROM users WHERE id = ?", [qa_user_id]
        )
        persisted = json.loads(row[0]["preferences"])
        assert persisted["animationsEnabled"] is False

    async def test_animations_disabled_snake_case_alias(self, qa_user_id):
        """snake_case 调用方（populate_by_name）也应生效。"""
        result = await self._update(qa_user_id, {"animations_enabled": False})
        assert result["data"]["animationsEnabled"] is False

    async def test_theme_persists_and_rereads(self, qa_user_id):
        result = await self._update(qa_user_id, {"theme": "dark"})
        assert result["data"]["theme"] == "dark"
        from backend.routers.user_profile import get_preferences

        reread = await get_preferences({"id": qa_user_id})
        assert reread["data"]["theme"] == "dark"

    async def test_none_does_not_clobber_existing_animations(self, qa_user_id):
        """先关 → 再只改主题（不带 animationsEnabled）→ 动画仍是关。"""
        await self._update(qa_user_id, {"animationsEnabled": False})
        result = await self._update(qa_user_id, {"theme": "dark"})
        assert result["data"]["animationsEnabled"] is False


# ---------------------------------------------------------------------------
# D-S4 · 品牌档案必填校验
# ---------------------------------------------------------------------------
class TestBrandRequiredValidation:
    @pytest.fixture
    def db(self):
        """真实 SQLAlchemy Session + Brand 模型（走真实测试库，跑完回滚）。"""
        from backend.core.database import SessionLocal
        from backend.models.db_models import Brand

        session = SessionLocal()
        try:
            yield session, Brand
        finally:
            session.rollback()
            session.close()

    @pytest.fixture
    def qa_user_id(self):
        username = "qawalk-be5-brand-user"
        db_manager.execute_update("DELETE FROM users WHERE username = ?", [username])
        db_manager.execute_update(
            "INSERT INTO users (username, email, password_hash, created_at, updated_at) "
            "VALUES (?, ?, 'x', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
            [username, f"{username}@example.com"],
        )
        row = db_manager.execute_query("SELECT id FROM users WHERE username = ?", [username])
        uid = row[0]["id"]
        yield uid
        db_manager.execute_update("DELETE FROM brands WHERE user_id = ?", [uid])
        db_manager.execute_update("DELETE FROM users WHERE id = ?", [uid])

    def test_create_blank_name_rejected(self, db):
        from backend.routers.brand import CreateBrandRequest
        from pydantic import ValidationError

        with pytest.raises(ValidationError) as exc:
            CreateBrandRequest(name="")
        assert "品牌名称不能为空" in str(exc.value) or "at least 1 character" in str(exc.value)

        with pytest.raises(ValidationError):
            CreateBrandRequest(name="   ")  # 纯空白同样拒绝

    def test_create_missing_name_rejected(self):
        from backend.routers.brand import CreateBrandRequest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            CreateBrandRequest()  # name 是必填字段

    def test_update_blank_name_rejected(self):
        from backend.routers.brand import UpdateBrandRequest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            UpdateBrandRequest(name="")  # 不得借更新路径清空名称

        # name=None（不更新该字段）合法
        req = UpdateBrandRequest()
        assert req.name is None

    def test_valid_name_stripped_and_persisted(self, db, qa_user_id):
        """真实名称去掉首尾空白后落库并重读。"""
        from backend.models.db_models import Brand
        from backend.routers.brand import CreateBrandRequest

        session, Brand = db
        req = CreateBrandRequest(name="  QA走查-品牌校验  ")
        assert req.name == "QA走查-品牌校验"

        brand = Brand(user_id=qa_user_id, name=req.name, is_active=True)
        session.add(brand)
        session.commit()
        brand_id = brand.id
        session.expire_all()

        reread = session.query(Brand).filter(Brand.id == brand_id).first()
        assert reread is not None
        assert reread.name == "QA走查-品牌校验"
        session.rollback()

    def test_update_endpoint_rejects_blank_name_http(self, db, qa_user_id):
        """真实 HTTP 层：PUT 品牌名称为空必须 422，不得保存成功。"""
        from backend.core.database import get_db
        from backend.middleware.auth_middleware import get_current_user
        from backend.models.db_models import Brand
        from backend.routers.brand import router as brand_router

        session, Brand = db
        brand = Brand(user_id=qa_user_id, name="QA走查-原名称", is_active=True)
        session.add(brand)
        session.commit()
        brand_id = brand.id
        session.expire_all()

        app = FastAPI()
        app.include_router(brand_router)

        def _override_db():
            yield session

        app.dependency_overrides[get_current_user] = lambda: {"id": qa_user_id}
        app.dependency_overrides[get_db] = _override_db

        with TestClient(app) as client:
            resp = client.put(f"/api/v1/brands/{brand_id}", json={"name": ""})
            assert resp.status_code == 422, f"空名称应被拒绝，实际 {resp.status_code}: {resp.text}"

            # 原名称未被清空（真实读库校验）
            row = db_manager.execute_query(
                "SELECT name FROM brands WHERE id = ?", [brand_id]
            )
            assert row[0]["name"] == "QA走查-原名称"

            # 合法更新成功 + 重读一致
            ok = client.put(f"/api/v1/brands/{brand_id}", json={"name": "QA走查-新名称"})
            assert ok.status_code == 200
            row2 = db_manager.execute_query(
                "SELECT name FROM brands WHERE id = ?", [brand_id]
            )
            assert row2[0]["name"] == "QA走查-新名称"

        session.rollback()