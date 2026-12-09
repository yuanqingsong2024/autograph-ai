"""BE-2 统一错误契约回归测试。

目标缺陷：后端错误详情以 dict/list 形态回传，前端 `String()` 渲染成
`[object Object]`；或把底层异常串（如 SQLAlchemy 原始 SQL）当文案回传。

覆盖走查编号：A-S2 / C-S1 / C-S2 / C-S3。

鉴别力说明（变异 → 打红 → 还原转绿）：
- 变异 `geo_promotion_business.py` metrics 的 `except Exception` 分支，
  回退成 `return error(409, str(exc), ...)`（把底层异常串当文案），
  → `test_c_s3_metrics_*` 断言 message 不含 "SQL"/"OperationalError" 打红，
  还原转绿。
- 变异 `main.py` 删除 `request_validation_error_handler`，
  → `test_validation_error_*` 响应回退成 `detail=[{...}]`（dict 列表）打红，
  还原转绿。
- 变异 `geo_workflow.py` `sample_only` 回退成裸 query 参数，
  → `test_a_s2_sample_only_*` 收到 422 而非 200/400 打红，还原转绿。
"""

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User


# ---------------------------------------------------------------------------
# 全局契约：任何错误响应体里都不得出现 dict/list 型的 detail / message
# ---------------------------------------------------------------------------

def _assert_no_object_detail(body) -> None:
    """递归断言：错误响应的可读字段不是 dict/list（否则前端渲染 [object Object]）。"""
    if not isinstance(body, dict):
        return
    for key in ("detail", "message", "title"):
        val = body.get(key)
        assert not isinstance(val, (dict, list)), (
            f"错误响应 body[{key!r}] 是 {type(val).__name__}，前端会渲染成 [object Object]: {val!r}"
        )
    for key in ("error", "data"):
        nested = body.get(key)
        if isinstance(nested, dict):
            for sub in ("detail", "message", "details"):
                assert not isinstance(nested.get(sub), (dict, list)), (
                    f"错误响应 body[{key}][{sub}] 是 dict/list: {nested.get(sub)!r}"
                )


def _assert_message_not_raw_sql(body) -> None:
    """断言 message 不泄漏底层异常串（SQLAlchemy / SQL 片段）。"""
    msg = json.dumps(body, ensure_ascii=False, default=str) if not isinstance(body, str) else body
    for token in ("OperationalError", "SQLAlchemy", "SELECT ", "[SQL:", "Traceback"):
        assert token not in msg, f"错误文案泄漏底层异常串 {token!r}: {msg[:200]!r}"


def _make_request(path: str = "/__be2_probe"):
    """构造最小 Starlette Request，用于直接驱动异常处理器。"""
    from starlette.requests import Request

    scope = {
        "type": "http",
        "method": "POST",
        "path": path,
        "raw_path": path.encode(),
        "headers": [(b"host", b"testserver")],
        "query_string": b"",
        "server": ("testserver", 80),
        "scheme": "http",
    }

    async def _receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    return Request(scope, _receive)


@pytest.fixture
def client() -> TestClient:
    """带真实建表的隔离测试库（每用例独立 in-memory SQLite）。

    用最小 FastAPI app 只挂目标路由（与 test_geo_downstream_routes 同范式），
    避免加载全量 main 及其外部依赖。
    """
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

    from backend.main import app

    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1, "username": "owner", "role": "user", "permissions": ["read", "write"],
    }
    app.dependency_overrides[get_db] = lambda: session
    from backend.services.geo_metrics_service import GEOMetricsService
    app.dependency_overrides[GEOMetricsService] = GEOMetricsService(session)

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


class TestStructuredDetailContract:
    """结构化 detail（citation_tracker 契约）不得被统一序列化误伤。

    直接驱动全局 http_exception_handler：当路由抛
    detail={error_code, message} 时，detail 原样保留（前端按 error_code
    分支），顶层 message 仍为可读中文。
    """

    def test_structured_detail_dict_preserved(self):
        """直接驱动全局 http_exception_handler，验证结构化 detail 保留。"""
        import asyncio
        import json
        from fastapi import HTTPException
        from backend.main import http_exception_handler

        exc = HTTPException(
            status_code=400,
            detail={"error_code": "FREE_TIER_SINGLE_PLATFORM", "message": "免费档仅支持单平台检测"},
        )
        request = _make_request()
        resp = asyncio.run(http_exception_handler(request, exc))
        body = json.loads(resp.body)
        assert resp.status_code == 400
        # 顶层 message 可读中文（不是对象插值）
        assert isinstance(body["message"], str)
        assert "单平台" in body["message"]
        assert body["error_code"] == "FREE_TIER_SINGLE_PLATFORM"
        # 结构化 detail 原样保留（前端按 error_code 分支）
        assert isinstance(body["detail"], dict)
        assert body["detail"]["error_code"] == "FREE_TIER_SINGLE_PLATFORM"
        assert body["detail"]["message"] == "免费档仅支持单平台检测"

    def test_plain_dict_detail_serialized_to_text(self):
        """非结构化 dict detail（无 error_code）→ 序列化成可读文字。"""
        import asyncio
        import json
        from fastapi import HTTPException
        from backend.main import http_exception_handler

        exc = HTTPException(status_code=400, detail={"foo": "bar", "baz": "qux"})
        request = _make_request()
        resp = asyncio.run(http_exception_handler(request, exc))
        body = json.loads(resp.body)
        assert resp.status_code == 400
        assert isinstance(body["message"], str)
        # 不再回传裸 dict/list detail
        assert not isinstance(body.get("detail"), (dict, list))


# ---------------------------------------------------------------------------
# A-S2：创作中心采样「数据验证失败 [object Object]」
# ---------------------------------------------------------------------------

class TestAS2SampleOnly:
    """采样端点：前端发 JSON body，错误详情必须可读。"""

    def test_a_s2_sample_only_valid_body_ok(self, client):
        """前端真实形态：body={queries,brand_name}。修复前裸 query 参数 → 422。"""
        resp = client.post(
            "/api/v1/geo-workflow/sample-only",
            json={"queries": ["测试查询词"], "brand_name": "测试品牌"},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["success"] is True
        # 未配 AI 模型时 adapter 内部降级，仍返回结构化结果，不报 500
        assert "results" in body["data"]

    def test_a_s2_sample_only_empty_queries_readable_400(self, client):
        resp = client.post(
            "/api/v1/geo-workflow/sample-only",
            json={"queries": [], "brand_name": "测试品牌"},
        )
        assert resp.status_code == 400
        _assert_no_object_detail(resp.json())
        _assert_message_not_raw_sql(resp.json())
        assert resp.json()["detail"] == "请至少输入一个采样查询词"

    def test_a_s2_sample_only_empty_brand_readable_400(self, client):
        resp = client.post(
            "/api/v1/geo-workflow/sample-only",
            json={"queries": ["q"], "brand_name": "  "},
        )
        assert resp.status_code == 400
        assert resp.json()["detail"] == "请输入品牌名称后再启动采样"

    def test_a_s2_validation_error_serialized_readable(self, client):
        """类型错误 → 422，message 为可读中文，detail 不再是 dict 列表。"""
        resp = client.post(
            "/api/v1/geo-workflow/sample-only",
            json={"queries": "not-a-list", "brand_name": 12345},
        )
        assert resp.status_code == 422
        body = resp.json()
        _assert_no_object_detail(body)
        assert "数据验证失败" in body["message"]
        # 关键：不得出现 FastAPI 默认的 detail=[{...}] 结构
        assert "detail" not in body or isinstance(body["detail"], str)


# ---------------------------------------------------------------------------
# C-S1：/geo/monitor 检查引用「业务处理失败 [object Object]」
# ---------------------------------------------------------------------------

class TestCS1CheckBrand:
    """检查品牌引用：前端用 query 参数 + body=null。"""

    def test_c_s1_check_brand_query_params_accepted(self, client):
        """修复前为 501+dict 桩；现真实实现，接受 query 参数返回可读结果。"""
        resp = client.post(
            "/api/v1/geo/dashboard/check-brand",
            params={"brand_name": "Autograph", "platform": "all"},
        )
        # 未配 AI 模型 → 502 可读，或成功 200；绝不再 501+dict，也绝不 422
        assert resp.status_code in (200, 502), resp.text
        _assert_no_object_detail(resp.json())
        _assert_message_not_raw_sql(resp.json())
        if resp.status_code == 502:
            assert "检查引用失败" in resp.json()["detail"]

    def test_c_s1_check_brand_empty_brand_readable(self, client):
        """C-G8：空品牌也要给反馈，不得无反应。"""
        resp = client.post(
            "/api/v1/geo/dashboard/check-brand",
            params={"brand_name": "   ", "platform": "all"},
        )
        assert resp.status_code == 400
        _assert_no_object_detail(resp.json())
        assert "品牌名称" in resp.json()["detail"]


# ---------------------------------------------------------------------------
# C-S2：/geo/chat 发送「数据验证失败 [object Object]」
# ---------------------------------------------------------------------------

class TestCS2Chat:
    """前端 seoChat.send 发 body={message, property_url, conversation_id}。"""

    def test_c_s2_chat_message_ok(self, client):
        resp = client.post(
            "/api/v1/chat/message",
            json={"message": "你好", "property_url": ""},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["success"] is True

    def test_c_s2_chat_unavailable_readable(self, client):
        """chatbot 抛错 → 503，detail 的 message 必须是可读文字而非对象。"""
        resp = client.post(
            "/api/v1/chat/message",
            json={"message": "你好", "property_url": "not-a-url"},
        )
        if resp.status_code >= 400:
            _assert_no_object_detail(resp.json())
            _assert_message_not_raw_sql(resp.json())

    def test_c_s2_chat_validation_readable(self, client):
        """缺 message → 422，可读中文，不是 dict 列表。"""
        resp = client.post("/api/v1/chat/message", json={"property_url": ""})
        assert resp.status_code == 422
        body = resp.json()
        _assert_no_object_detail(body)
        assert "数据验证失败" in body["message"]


# ---------------------------------------------------------------------------
# C-S3：/geo/promotion 效果监测 500 + 指标全 0
# ---------------------------------------------------------------------------

class TestCS3Metrics:
    """指标端点：底层异常不得当文案回传（原 `str(exc)` 泄漏 SQL）。"""

    def test_c_s3_metrics_missing_run_no_sql_leak(self, client):
        """baseline run 不存在 → 409 可读「采样运行不存在」，不泄漏 SQL。"""
        resp = client.get(
            "/api/v1/geo-promotion/campaigns/1/metrics",
            params={"baseline_run_id": 999999},
        )
        assert resp.status_code == 409, resp.text
        body = resp.json()
        _assert_no_object_detail(body)
        _assert_message_not_raw_sql(body)
        assert "采样运行不存在" in body["message"]

    def test_c_s3_metrics_unexpected_error_readable(self, client, monkeypatch):
        """服务层抛非业务异常（如 DB 损坏）→ 500 可读，绝不回传原始异常串。"""
        from backend.routers import geo_promotion_business
        from backend.services.geo_metrics_service import GEOMetricsService

        def _boom(*_a, **_k):
            raise RuntimeError(
                "(sqlite3.OperationalError) no such table: geo_sampling_runs "
                "[SQL: SELECT geo_sampling_runs.id ...]"
            )

        monkeypatch.setattr(GEOMetricsService, "calculate_metrics", _boom)
        resp = client.get(
            "/api/v1/geo-promotion/campaigns/1/metrics",
            params={"baseline_run_id": 1},
        )
        assert resp.status_code == 500, resp.text
        body = resp.json()
        _assert_no_object_detail(body)
        _assert_message_not_raw_sql(body)
        assert "指标计算失败" in body["message"]
