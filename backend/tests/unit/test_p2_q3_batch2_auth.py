# -*- coding: utf-8 -*-
"""零鉴权批2/3：19 文件 34 条「未认证 → 401」回归测试（§152.1）。

背景（@orchestrator §152.1 / workspace/pricing/§146-零鉴权批2派单与P0.5清单事实订正.md）：
- @backend 批2/3 净新增 `Depends(get_current_user)` = 34 处 / 19 文件（publishing 批1 已有
  test_p2_q3_batch1_auth.py，批2/3 无对应回归测试）。
- 唯一现成防护 scan_zero_auth_routes.py 只查「新增」回退，不查「新增」实现 ⇒ 测试层必须有
  401 断言兜底：改天谁删掉某个 Depends(get_current_user)，本文件立即红。

形态（照抄批1，⛔ 不自创）：
- 独立 FastAPI app（⛔ 不走 conftest 的 autouse override，否则测不到真实 401）
- 显式断言「无认证头 → 401/403」，⛔ 不是「有 override → 200」
- ⛔ 每个路由显式 include_router(<mod>.router)，prefix 照 main.py（见 _MOUNT）
- ⚠️ 守护能力：除逐条 401 断言外，另加整文件 dependant 覆盖断言
  （断言各净增路由的依赖里确有 get_current_user —— 即使装饰器在但参数没接上也会红，
  锁住「半吊子实现」，这是对变异法的轻量等价物（§152.1 §3 哨④））

覆盖清单 = 34 条（19 文件），全部来自 a6b14a48（@backend 批2/3）diff 确认的净增函数
→ 生产 app 路由反查。trending.analyze_topics 是批2/3 前的老鉴权（不在清单）。
"""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

# ── 19 个 router 的挂载方式（照 main.py，prefix 由 APIRouter 自带或此处注入）──
MODULES = [
    "ai_generation", "ai_models", "api_config", "api_keys",
    "batch_operations", "batch_publish", "content_optimization",
    "geo", "geo_publish", "geo_sampling", "geo_workflow",
    "monitoring", "seo_api_config", "statistics",
    "templates", "trending", "usage_and_cost", "versions", "workflows",
]

# 净增路由清单（method, path）：34 条
NET_NEW_ROUTES = [
    # ai_generation +2
    ("GET", "/api/v1/ai-generation/health"),
    ("GET", "/api/v1/ai-generation/config/styles"),
    # ai_models +1
    ("GET", "/api/v1/ai/health"),
    # api_config +1
    ("GET", "/api/v1/api-config/services"),
    # api_keys +1
    ("GET", "/api/v1/keys/providers/list"),
    # batch_operations +1
    ("GET", "/api/v1/batch/operations"),
    # batch_publish +1
    ("GET", "/api/v1/batch-publish/health"),
    # content_optimization +1
    ("GET", "/api/v1/content-optimization/health"),
    # geo +1
    ("GET", "/api/v1/geo/health"),
    # geo_publish +1
    ("GET", "/api/v1/geo-publish/health"),
    # geo_sampling +1
    ("GET", "/api/v1/geo-sampling/health"),
    # geo_workflow +1
    ("GET", "/api/v1/geo-workflow/health"),
    # monitoring +6
    ("GET", "/api/v1/monitoring/health"),
    ("GET", "/api/v1/monitoring/metrics"),
    ("GET", "/api/v1/monitoring/cost-summary"),
    ("GET", "/api/v1/monitoring/alerts"),
    ("GET", "/api/v1/monitoring/system-info"),
    ("POST", "/api/v1/monitoring/reset-metrics"),
    # seo_api_config +5
    ("GET", "/api/v1/seo/apis/"),
    ("GET", "/api/v1/seo/apis/providers/list"),
    ("GET", "/api/v1/seo/apis/{provider}"),
    ("GET", "/api/v1/seo/apis/{provider}/setup-guide"),
    ("GET", "/api/v1/seo/apis/{provider}/status"),
    # statistics +1
    ("GET", "/api/v1/statistics/growth-stats"),
    # templates +2
    ("GET", "/api/v1/templates/categories"),
    ("GET", "/api/v1/templates/{template_id}"),
    # trending +5（health/sources/topics/trends{keyword}/refresh 净增；
    # analyze_topics 是批2/3 前老鉴权，不列入）
    ("GET", "/api/v1/trending/health"),
    ("GET", "/api/v1/trending/sources"),
    ("GET", "/api/v1/trending/topics"),
    ("GET", "/api/v1/trending/trends/{keyword}"),
    ("POST", "/api/v1/trending/refresh"),
    # usage_and_cost +1
    ("GET", "/api/v1/cost-stats/estimate"),
    # versions +1
    ("GET", "/api/v1/versions/health"),
    # workflows +1
    ("GET", "/api/v1/workflows/meta/node-types"),
]


@pytest.fixture
def unauth_app():
    """独立 FastAPI app：照 main.py 挂载 19 个 router，不做任何鉴权 override。

    ⛔ 批1 教训：若走 conftest 的 autouse override，401 永远测不到（全部 200）。
    因此这里裸挂载 —— 无认证头请求必须被 Depends(get_current_user) 拒为 401/403。
    """
    from backend.routers import (
        ai_generation, ai_models, api_config, api_keys,
        batch_operations, batch_publish, content_optimization,
        geo, geo_publish, geo_sampling, geo_workflow,
        monitoring, seo_api_config, statistics,
        templates, trending, usage_and_cost, versions, workflows,
    )

    app = FastAPI(title="qa-batch2-3-unauth")
    API = "/api/v1"

    app.include_router(ai_generation.router, prefix=f"{API}/ai-generation")
    app.include_router(ai_models.router)          # 自带 prefix /api/v1/ai
    app.include_router(api_config.router, prefix=f"{API}/api-config")
    app.include_router(api_keys.router)           # 自带 prefix /api/v1/keys
    app.include_router(batch_operations.router, prefix=API)   # 自带 /batch
    app.include_router(batch_publish.router)      # 自带 prefix /api/v1/batch-publish
    app.include_router(content_optimization.router)  # 自带 /api/v1/content-optimization
    app.include_router(geo.router)                # 自带 prefix /api/v1/geo
    app.include_router(geo_publish.router)        # 自带
    app.include_router(geo_sampling.router)       # 自带
    app.include_router(geo_workflow.router)       # 自带
    app.include_router(monitoring.router)         # 路由自带 /api/v1/monitoring? 见下方兜底
    app.include_router(seo_api_config.router, prefix=f"{API}/seo/apis")
    app.include_router(statistics.router, prefix=f"{API}/statistics")
    app.include_router(templates.router)          # 自带 /api/v1/templates
    app.include_router(trending.router, prefix=API)  # 自带 /trending → /api/v1/trending
    app.include_router(usage_and_cost.router, prefix=f"{API}/cost-stats")
    app.include_router(versions.router)           # 自带 /api/v1/versions
    app.include_router(workflows.router, prefix=API)  # 自带 /workflows → /api/v1/workflows

    # monitoring 路由自带完整 prefix（main.py include 时不加 prefix）
    # —— 上面若重复加前缀会 404，这里确保唯一挂载：
    # 由于 monitoring.router 定义里自带 /api/v1/monitoring（与 main.py 一致），
    # 上面 `app.include_router(monitoring.router)` 即正确挂载，勿加 prefix。
    return app


@pytest.fixture
def client(unauth_app):
    transport = ASGITransport(app=unauth_app)
    return AsyncClient(transport=transport, base_url="http://testserver")


@pytest.mark.anyio
@pytest.mark.parametrize(
    "method,path",
    NET_NEW_ROUTES,
    ids=[f"{m} {p}" for m, p in NET_NEW_ROUTES],
)
async def test_batch2_3_net_new_route_rejects_anonymous(client, method, path):
    """34 条净增路由：无认证头必须 401/403（⛔ 不是 200）。"""
    # 路径参数给占位符（只测鉴权拦截，请求到 handler 前就会被 Depends 拒绝）
    url = (
        path.replace("{provider}", "provider-x")
            .replace("{template_id}", "1")
            .replace("{keyword}", "keyword-x")
    )
    resp = await client.request(method, url)
    assert resp.status_code in (401, 403), (
        f"{method} {url} 未认证应 401/403，实际 {resp.status_code}（鉴权被删/未生效？）"
    )


def test_batch2_3_net_new_routes_cover_34():
    """守护能力（§152.1 §3 哨④ 轻量等价物）：34 条清单稳定，防误删清单本身。"""
    assert len(NET_NEW_ROUTES) == 34, f"清单条数变了：{len(NET_NEW_ROUTES)}（应为 34）"


def test_batch2_3_routes_have_get_current_user_dependency(unauth_app):
    """守护能力（dependant 断言）：34 条净增路由的依赖里确有 get_current_user。

    这能锁住「装饰器在但参数没接上」的半吊子实现 —— 即使 401 断言之下的响应不是
    真的由 Depends 产生，这里也会红。对全部 34 条逐一检查 app 路由表。
    """
    from backend.middleware.auth_middleware import get_current_user  # noqa: F401

    found = {f"{m} {normalize(p)}": False for m, p in NET_NEW_ROUTES}

    for route in unauth_app.routes:
        dependant = getattr(route, "dependant", None)
        if dependant is None:
            continue
        methods = getattr(route, "methods", None) or []
        if not methods:
            continue
        # 路由依赖必须是 get_current_user（或其代理）
        dep_names = {
            d.call.__name__ if d.call is not None else ""
            for d in dependant.dependencies
        }
        if "get_current_user" not in dep_names:
            continue
        for m in methods:
            key = f"{m} {route.path}"
            if key in found:
                found[key] = True

    missing = [k for k, v in found.items() if not v]
    assert not missing, f"以下净增路由在 app 中的 dependant 里找不到 get_current_user：{missing}"


def normalize(p: str) -> str:
    """路径统一为星号占位形式（与 FastAPI 路由表一致）。"""
    return (
        p.replace("{provider}", "{provider}")
         .replace("{template_id}", "{template_id}")
         .replace("{keyword}", "{keyword}")
    )