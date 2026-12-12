"""BE-1 回归用例：三处「未配置 AI 模型/provider」判定的端到端验证。

覆盖走查编号 A-S3 / B-S1 / B-S2 的判定逻辑（接口级，非仅方法级）：

- B-S1 `/api/v1/geo/optimize/ai`：无可用 AI 模型时必须返回 **503** 且文案含
  可操作入口。根因修复见 ai_model_manager.has_available_model（此前
  AttributeError 被 except 吞掉致守卫永不触发）。
- A-S3 `/api/v1/configs/ai/models`：统计与真实配置数**同源**——
  供应商配了 key+模型 ⇒ total/enabled 正确；供应商仅建目录未配 key ⇒
  不计入 enabled（避免「配置统计虚高」）。
- B-S2 `/api/v1/seo/keywords/*`：三个端点接通真实内置研究引擎后
  **不再恒返回「provider 未配置」**；provider 字段标注 builtin。

变异证明（写清「变异了什么 → 哪条用例打红 → 还原转绿」）见文件末尾 docstring。
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import geo as geo_router
from backend.routers import seo_keywords as seo_router
from backend.routers.config_modules import ai as ai_config_router
from backend.services import ai_model_manager as amm_module


# ──────────────────────────── 测试用 FastAPI 应用 ────────────────────────────

def _make_client(
    *,
    providers_rows,
    models_rows,
    adapters,
):
    """构建独立 app：注入供应商/模型表数据 + manager 适配器，隔离真实库与配额。

    providers_rows / models_rows 模拟 db_manager.execute_query 对新架构表
    ai_providers / ai_provider_models 的返回（与 A-S3 同源数据源）。
    adapters 模拟 AIModelManager.adapters（B-S1 可用性判定依据）。
    """
    app = FastAPI()
    app.include_router(geo_router.router)
    app.include_router(seo_router.router)
    # 主 app 将 config_modules.ai 挂在 /api/v1/configs 前缀（main.py:796），
    # 独立 app 需显式补齐，端点才与线上一致
    app.include_router(ai_config_router.router, prefix="/api/v1/configs")

    async def _user():
        return {"id": 1, "role": "user", "username": "tester"}

    app.dependency_overrides[get_current_user] = _user
    # geo 503 守卫端点带配额依赖（Depends(require_quota(...)) 返回新闭包，无法用
    # dependency_overrides 固定 key override）→ 改为 monkeypatch 底层配额服务，
    # 让 check_quota 恒放行，隔离真实配额表。
    import backend.services.geo_quota_service as gqs
    original_gqs = gqs.get_geo_quota_service

    class _FakeQuotaService:
        async def check_quota(self, user_id, quota_type, *a, **k):
            return {"can_proceed": True, "tokens": {"remaining": 999}, "unlimited": True}

    gqs.get_geo_quota_service = lambda: _FakeQuotaService()

    # A-S3：拦截 db_manager.execute_query，按 SQL 关键字返回对应表数据
    class _FakeDB:
        def execute_query(self, query, params=None):
            q = query.lower()
            if "from ai_providers" in q and "ai_provider_models" not in q:
                return providers_rows
            if "from ai_provider_models" in q:
                return models_rows
            if "from ai_model_configs" in q:
                return []
            return []

    import backend.core.database_config as dbc
    original = dbc.db_manager.execute_query
    dbc.db_manager.execute_query = _FakeDB().execute_query

    # B-S1：注入**真实** AIModelManager 实例（只控制 adapters），使变异真实类
    # 的 has_available_model 方法能被用例鉴别（若注入自定义 fake 会假绿）。
    original_gmm = amm_module.get_model_manager

    class _FakeManager(amm_module.AIModelManager):
        """仅替换 _load_from_database（避免真连库），has_available_model 沿用真实实现。"""
        def _load_from_database(self):
            self.default_model = next(iter(self.adapters), None) if self.adapters else None

    def _factory():
        m = _FakeManager()
        m.adapters = dict(adapters)
        m._load_from_database()
        return m

    amm_module.get_model_manager = _factory

    client = TestClient(app)

    def _teardown():
        dbc.db_manager.execute_query = original
        amm_module.get_model_manager = original_gmm
        gqs.get_geo_quota_service = original_gqs
        app.dependency_overrides.clear()

    return client, _teardown


# ──────────────────────────── A-S3：AI 模型统计同源 ────────────────────────────

def test_ai_models_stats_counts_configured_providers():
    """配了 key 的供应商模型计入 total+enabled（0/0 根因：旧端点只读旧表）。"""
    providers = [
        {"id": 1, "provider_key": "deepseek", "display_name": "DeepSeek",
         "base_url": "https://api.deepseek.com", "is_enabled": True, "has_api_key": True},
    ]
    models = [
        {"id": 10, "provider_id": 1, "model_id": "deepseek-chat",
         "display_name": "deepseek-chat", "is_enabled": True, "is_default": True,
         "default_temperature": 0.7, "created_at": None, "updated_at": None},
    ]
    client, teardown = _make_client(providers_rows=providers, models_rows=models, adapters={})
    try:
        r = client.get("/api/v1/configs/ai/models")
        assert r.status_code == 200, r.text
        data = r.json()["data"]
        # 至少 1 个已配置模型，不再是恒 0
        assert data["total"] >= 1, f"已配置供应商应计入 total，实际 {data}"
        assert any(m["is_configured"] for m in data["models"])
        assert data["default_model"] == "deepseek-chat"
    finally:
        teardown()


def test_ai_models_catalog_without_key_not_enabled():
    """仅有目录条目、未配 key 的供应商不计入 enabled（统计不虚高）。"""
    providers = [
        {"id": 1, "provider_key": "openai", "display_name": "OpenAI",
         "base_url": None, "is_enabled": True, "has_api_key": False},
    ]
    client, teardown = _make_client(providers_rows=providers, models_rows=[], adapters={})
    try:
        r = client.get("/api/v1/configs/ai/models")
        assert r.status_code == 200, r.text
        data = r.json()["data"]
        # 未配 key ⇒ total(已配置)=0；目录条目 is_enabled=False 不虚增 enabled
        assert data["total"] == 0, f"未配 key 供应商不应计入 total，实际 {data}"
        catalog = [m for m in data["models"] if not m["is_configured"]]
        assert catalog, "目录条目应作为可配置项暴露（is_configured=False）"
        assert all(m["is_enabled"] is False for m in catalog), (
            "未配 key 目录条目 is_enabled 必须为 False，否则前端 enabled 统计虚高"
        )
    finally:
        teardown()


# ──────────────────────────── B-S1：GEO 503 守卫端到端 ────────────────────────────

def test_geo_optimize_ai_returns_503_when_no_model():
    """无可用 AI 模型 ⇒ 503 + 文案含可操作入口（变异：删守卫 → 打红）。"""
    client, teardown = _make_client(providers_rows=[], models_rows=[], adapters={})
    try:
        r = client.post(
            "/api/v1/geo/optimize/ai",
            json={"content": "测试内容，用于触发 GEO AI 优化守卫。"},
        )
        assert r.status_code == 503, f"无模型应 503，实际 {r.status_code}: {r.text}"
        detail = r.json().get("detail", "")
        # 文案必须可操作：含入口路径，不能只回「未配置」
        assert "设置" in detail and "AI 模型" in detail, f"文案缺可操作入口: {detail}"
        assert "供应商" in detail
    finally:
        teardown()


def test_geo_optimize_ai_not_503_when_model_available():
    """有可用模型 ⇒ 不因守卫返回 503（证明守卫只在真无模型时触发）。"""
    client, teardown = _make_client(
        providers_rows=[], models_rows=[], adapters={"deepseek/deepseek-chat": object()},
    )
    try:
        r = client.post(
            "/api/v1/geo/optimize/ai",
            json={"content": "测试内容。"},
        )
        # 守卫通过；后续走真实优化（可能因 SDK/网络失败返回 500，但绝不能是
        # 「无可用模型」的 503 守卫）
        assert r.status_code != 503, f"有模型时不应触发 503 守卫: {r.text}"
    finally:
        teardown()


# ──────────────────────────── B-S2：关键词三端点接通真实引擎 ────────────────────────────

@pytest.mark.parametrize("path,params,data_key", [
    ("/api/v1/seo/keywords/research", {"keyword": "人工智能"}, "suggestions"),
    ("/api/v1/seo/keywords/suggestions", {"content": "人工智能写作助手"}, "suggestions"),
])
def test_keyword_endpoints_not_stub_unconfigured(path, params, data_key):
    """research/suggestions 两端点接通内置引擎 ⇒ provider=builtin 且不再恒「provider 未配置」。

    变异：把端点还原成 stub（恒返回「provider 未配置」）→ 本用例打红。
    """
    client, teardown = _make_client(providers_rows=[], models_rows=[], adapters={})
    try:
        r = client.get(path, params=params)
        assert r.status_code == 200, r.text
        body = r.json()
        # 不再是「provider 未配置」失败占位
        assert "provider 未配置" not in body.get("message", ""), (
            f"{path} 仍是占位桩: {body.get('message')}"
        )
        assert body.get("data", {}).get("provider") == "builtin", body
        # 内置规则引擎对常见种子词应产出至少 1 个关键词
        assert len(body["data"].get(data_key, [])) >= 1, (
            f"{path} 内置引擎未产出关键词: {body['data']}"
        )
    finally:
        teardown()


def test_keyword_discover_engine_wired_but_metrics_source_required(monkeypatch):
    """/discover 契约（BE-R1-2 升级）：引擎已接通，指标字段需真实数据源。

    原意图保留 —— 不是「provider 未配置」占位桩，provider 恒为 builtin。
    新契约（修复 B-S2 空壳）：搜索量/竞争度/CPC 未配置数据源时**不返回空壳行**，
    而是可读错误 + 结构化缺失项（⛔ 空串、「/月」、「¥」凑字段一律不允许）。

    变异：把 discover 还原成直接透传字符串数组 → 本用例打红
    （data.keywords 会变成非空字符串数组）。
    """
    monkeypatch.delenv("DATAFORSEO_API_KEY", raising=False)
    client, teardown = _make_client(providers_rows=[], models_rows=[], adapters={})
    try:
        r = client.get("/api/v1/seo/keywords/discover", params={"seed_keyword": "人工智能"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert "provider 未配置" not in body.get("message", ""), body.get("message")
        data = body["data"]
        # 不是占位桩：关键词来源标注为内置引擎
        assert data.get("provider") == "builtin", data
        # 不返回空壳：未配置指标数据源 ⇒ 0 行 + 可读原因 + 结构化缺失项
        assert data.get("keywords") == [], data
        assert data.get("metrics_provider") == "not_configured", data
        assert data.get("missing_config") == ["DATAFORSEO_API_KEY"], data
        assert body.get("success") is False, body
        assert "未配置" in body.get("message", ""), body.get("message")
    finally:
        teardown()


# ─────────────────────────────────────────────────────────────────────────────
# 变异证明说明（回归用例鉴别力）：
#
# 变异 1 — B-S1：删除 AIModelManager.has_available_model 方法
#   → test_geo_optimize_ai_returns_503_when_no_model 打红（守卫 AttributeError
#     被吞，返回非 503）；还原后转绿。
# 变异 2 — B-S1：geo.py 守卫恒不触发（把 has_available_model 改恒 return True）
#   → test_geo_optimize_ai_returns_503_when_no_model 打红；还原转绿。
# 变异 3 — A-S3：把 /configs/ai/models 改回只读旧表 ai_model_configs
#   → test_ai_models_stats_counts_configured_providers 打红（total 回落 0）；
#     还原转绿。
# 变异 4 — A-S3：目录条目 is_enabled 改回 bool(prov.is_enabled)
#   → test_ai_models_catalog_without_key_not_enabled 打红（enabled 虚高）；
#     还原转绿。
# 变异 5 — B-S2：把三端点还原成 stub（return BaseResponse(message="...provider
#   未配置")) → test_keyword_endpoints_not_stub_unconfigured 全参数打红；还原转绿。
# ─────────────────────────────────────────────────────────────────────────────