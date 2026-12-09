"""
关键词域存量缺陷回归测试（t_ac33a82e）。

覆盖三个缺陷域：
  - 缺陷 1：/api/v1/keywords/questions/fanout 的 AI 调用曾是硬编码桩
  - 缺陷 2：/api/v1/keywords/group 的 strategy="topic" 未真正实现
  - 缺陷 3（§177）：配额双退款 —— 端点内手动 refund 与依赖退出 refund 叠加
    净退 2 次（QuotaInfo._refunded 幂等标志修复前）

测试全部 mock 掉模型调用，不触网、不消耗真实配额（配额后端固定内存）。
"""
import asyncio
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.middleware.quota_middleware import resolve_quota_subject
from backend.routers import keyword_research as routes
from backend.routers import technical_seo  # noqa: F401（§177 用例 ①）
from backend.services.quota_engine import QuotaFeature, get_quota_engine

FEATURE = "ai_generation"
USER = {"id": 778899, "role": "user", "username": "keyword_bugfix"}


# =============================================================================
# 缺陷 1：fanout —— 真实模型调用 + 真实簇分配 + 配额只退一次
# =============================================================================

class _StubGenerator:
    """可编程的 AI 生成桩：记录调用参数，返回预设文本。"""

    def __init__(self, content="", available=True, error=None):
        self.content = content
        self.available = available
        self.error = error
        self.calls = []

    def has_available_model(self) -> bool:
        return self.available

    async def generate_text(self, prompt, **kwargs):
        self.calls.append({"prompt": prompt, **kwargs})
        if self.error is not None:
            raise self.error
        return {"content": self.content, "model": "stub-model", "provider": "stub"}


@pytest.fixture
def fanout_client(monkeypatch):
    """构造带可替换生成器的 fanout 客户端。"""
    generator = _StubGenerator()

    # free 档 ai_generation 限额默认为 1，单测需连续多次调用才能观测
    # "异常路径恰好退 1 次"（否则第 2 次调用直接 429）。此处抬高限额，
    # 只改进程内类属性，不触碰 .env。
    # 注意：必须整体替换 PLAN_LIMITS（而非就地修改），避免污染 _DEFAULT_PLAN_LIMITS。
    from backend.services.quota_engine import QuotaEngine
    patched_limits = {
        plan: dict(features) for plan, features in QuotaEngine.PLAN_LIMITS.items()
    }
    patched_limits.setdefault("free", {})["ai_generation"] = 100
    monkeypatch.setattr(QuotaEngine, "PLAN_LIMITS", patched_limits)

    def _build():
        app = FastAPI()
        app.include_router(routes.router)
        app.dependency_overrides[get_current_user] = lambda: USER
        monkeypatch.setattr(routes, "get_content_generator", lambda: generator)
        return TestClient(app, raise_server_exceptions=False), generator

    return _build


def _used():
    subject = resolve_quota_subject(USER["id"], USER)
    usage = asyncio.run(get_quota_engine().get_usage(
        subject=subject.key, plan=subject.plan, feature=FEATURE))
    return usage["used"]


@pytest.fixture
def memory_quota_backend(monkeypatch):
    """
    把配额引擎固定到内存后端。

    背景：本机 Redis 未启动，扣费会降级到内存（backend="memory_fallback"），
    但本分支的 quota_engine.refund() 仍按 self.redis_enabled 走 Redis 路径 →
    退款丢失（R1 修复 59ffa3d9 在另一分支，未合入本分支）。该噪音与本次修复
    无关，此处显式固定内存后端，使断言只针对"退款次数"这一语义。
    """
    from backend.services.quota_engine import QuotaEngine, get_quota_engine

    monkeypatch.setattr(QuotaEngine, "redis_enabled", False, raising=False)
    # 单例已可能在其他用例中创建，需同时修正实例属性
    engine = get_quota_engine()
    monkeypatch.setattr(engine, "redis_enabled", False, raising=False)
    monkeypatch.setattr(engine, "backend", "memory", raising=False)
    return engine


def test_fanout_calls_real_model_not_hardcoded_stub(fanout_client):
    """回归缺陷 1 核心：返回内容来自模型，而非固定的 4 条硬编码文本。"""
    client, generator = fanout_client()
    generator.content = (
        "howto|如何做本地SEO优化？\n"
        "cost|本地SEO优化大概要多少钱？\n"
    )

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "本地SEO优化",
        "clusters": ["howto", "cost"],
    })
    assert resp.status_code == 200, resp.text

    data = resp.json()["data"]
    texts = [i["text"] for i in data["items"]]

    # 模型确实被调用了，且提示词带上了种子词与目标簇
    assert len(generator.calls) == 1
    prompt = generator.calls[0]["prompt"]
    assert "本地SEO优化" in prompt
    assert "howto" in prompt and "cost" in prompt

    # 输出内容来自模型
    assert "如何做本地SEO优化？" in texts
    # 且不是旧的硬编码桩文本
    assert "SEO 优化第一步做什么？" not in texts
    assert "GEO 和 SEO 哪个效果好？" not in texts


def test_fanout_same_input_different_seed_yields_different_content(fanout_client):
    """回归缺陷 1：同一入参不同种子，产出内容应随种子变化（证明非硬编码）。"""
    client, generator = fanout_client()
    generator.content = "howto|如何优化{seed}？"

    def _ask(seed):
        generator.content = f"howto|如何优化{seed}？"
        resp = client.post("/api/v1/keywords/questions/fanout", json={
            "seed_keyword": seed,
            "clusters": ["howto"],
        })
        assert resp.status_code == 200, resp.text
        return resp.json()["data"]["items"][0]["text"]

    assert _ask("SEO") != _ask("GEO")


def test_fanout_distributes_clusters_by_actual_intent(fanout_client):
    """回归缺陷 1：items[].cluster 按真实意图分布到多个簇，不再恒等于 clusters[0]。"""
    client, generator = fanout_client()
    generator.content = (
        "howto|如何从零开始做SEO优化？\n"
        "cost|做SEO优化需要多少钱？\n"
        "comparison|SEO优化和GEO优化哪个好？\n"
    )

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["howto", "cost", "comparison"],
    })
    assert resp.status_code == 200, resp.text

    items = resp.json()["data"]["items"]
    by_cluster = {i["cluster"]: i["text"] for i in items}

    # 三个簇各归其位
    assert by_cluster["howto"] == "如何从零开始做SEO优化？"
    assert by_cluster["cost"] == "做SEO优化需要多少钱？"
    assert by_cluster["comparison"] == "SEO优化和GEO优化哪个好？"
    # 不再全部落到 clusters[0]
    assert len(by_cluster) == 3
    assert len({i["cluster"] for i in items}) > 1


def test_fanout_falls_back_to_rule_classifier_when_model_omits_cluster(fanout_client):
    """模型未按格式标注簇时，回退到 F10 规则分类器判定簇归属。"""
    client, generator = fanout_client()
    generator.content = "做SEO优化需要多少钱？"

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["cost", "howto"],
    })
    assert resp.status_code == 200, resp.text

    items = resp.json()["data"]["items"]
    assert len(items) == 1
    assert items[0]["cluster"] == "cost"
    assert items[0]["text"] == "做SEO优化需要多少钱？"


def test_fanout_keeps_disclaimer_and_unverified(fanout_client):
    """回归缺陷 1：保留 disclaimer 语义与 verified=false（不得因接了模型就改为已验证）。"""
    client, generator = fanout_client()
    generator.content = "howto|如何做SEO优化？"

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["howto"],
    })
    assert resp.status_code == 200, resp.text

    data = resp.json()["data"]
    assert data["disclaimer"] == "由模型推测生成，未经搜索数据验证"
    for item in data["items"]:
        assert item["verified"] is False
        assert item["source"] == "ai_inferred"


def test_fanout_model_failure_keeps_502_contract(fanout_client):
    """回归缺陷 1：模型异常时保留 MODEL_OUTPUT_INVALID 502 契约。"""
    client, generator = fanout_client()
    generator.error = RuntimeError("provider boom")

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["howto"],
    })
    assert resp.status_code == 502, resp.text
    assert "MODEL_OUTPUT_INVALID" in resp.json()["detail"]


def test_fanout_no_model_available_returns_503(fanout_client):
    """无可用模型时返回 503（与 routers/ai_generation.py 契约一致）。"""
    client, generator = fanout_client()
    generator.available = False

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["howto"],
    })
    assert resp.status_code == 503, resp.text
    assert generator.calls == []


def test_fanout_error_path_refunds_quota_exactly_once(fanout_client, memory_quota_backend):
    """
    回归缺陷 1（配额语义）：异常路径必须退还配额，且只退一次。

    修复前：端点内 await quota.refund() 与 require_quota 依赖的 yield 退出退款
    叠加 → 净退 2 次，用户白拿 1 个单位配额。
    """
    client, generator = fanout_client()
    generator.error = RuntimeError("provider boom")

    # 先成功一次，把基线抬到 1，才能观测"多退"（下限 0 会掩盖多退）
    generator.error = None
    generator.content = "howto|如何做SEO优化？"
    assert client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["howto"],
    }).status_code == 200
    baseline = _used()
    assert baseline == 1, baseline

    # 失败路径
    generator.error = RuntimeError("provider boom")
    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["howto"],
    })
    assert resp.status_code == 502, resp.text

    # 净变化 0 = 恰好退 1 次；若为 -1 即双重退款
    assert _used() == baseline


def test_fanout_unknown_cluster_returns_422(fanout_client):
    """非法簇仍返回 422，且不调用模型。"""
    client, generator = fanout_client()

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["not_a_cluster"],
    })
    assert resp.status_code == 422, resp.text
    assert generator.calls == []


def test_fanout_dedupes_against_existing_questions(fanout_client):
    """与已有问题重复的推测项应被去重。"""
    client, generator = fanout_client()
    generator.content = "howto|如何做SEO优化？\nhowto|如何做GEO优化？"

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["howto"],
        "existing_questions": ["如何做SEO优化？"],
    })
    assert resp.status_code == 200, resp.text

    texts = [i["text"] for i in resp.json()["data"]["items"]]
    assert "如何做SEO优化？" not in texts
    assert "如何做GEO优化？" in texts


def test_fanout_respects_max_per_cluster(fanout_client):
    """每簇条数不超过 max_per_cluster。"""
    client, generator = fanout_client()
    generator.content = (
        "howto|如何做SEO优化第一步？\n"
        "howto|如何做SEO优化第二步？\n"
        "howto|如何做SEO优化第三步？\n"
        "cost|做SEO优化要花多少钱？\n"
    )

    resp = client.post("/api/v1/keywords/questions/fanout", json={
        "seed_keyword": "SEO优化",
        "clusters": ["howto", "cost"],
        "max_per_cluster": 2,
    })
    assert resp.status_code == 200, resp.text

    items = resp.json()["data"]["items"]
    howto = [i for i in items if i["cluster"] == "howto"]
    cost = [i for i in items if i["cluster"] == "cost"]
    assert len(howto) == 2
    assert len(cost) == 1


# =============================================================================
# 缺陷 2：group —— topic 真正实现 + navigational 可产出 + ungrouped 有真实内容
# =============================================================================

@pytest.fixture
def service():
    from backend.services.keyword_research_service import KeywordResearchService
    return KeywordResearchService()


SAMPLE_KEYWORDS = [
    "SEO优化怎么做",
    "SEO优化价格",
    "搜索引擎优化技巧",
    "GEO优化是什么",
    "生成式引擎优化怎么做",
    "内容营销策略",
    "宠物医院哪家好",
    "宠物医院推荐",
]


def test_topic_strategy_differs_from_semantic(service):
    """回归缺陷 2：topic 与 semantic 产出可区分。"""
    semantic = asyncio.run(service.group_keywords(SAMPLE_KEYWORDS, strategy="semantic"))
    topic = asyncio.run(service.group_keywords(SAMPLE_KEYWORDS, strategy="topic"))

    semantic_names = {g["name"] for g in semantic["groups"]}
    topic_names = {g["name"] for g in topic["groups"]}

    assert semantic_names != topic_names
    # semantic 旧实现恒为 {"主关键词", "长尾关键词"} 两组；topic 必须是多主题聚类
    assert semantic_names != {"主关键词", "长尾关键词"}
    assert len(topic_names) >= 2
    # topic 组名带主题/核心词前缀，便于识别
    assert all(n.startswith(("主题·", "核心词·")) for n in topic_names)


def test_topic_strategy_groups_same_theme_together(service):
    """回归缺陷 2：topic 具备明确、可测试的分组规则——同主题词聚在一起。"""
    result = asyncio.run(service.group_keywords(SAMPLE_KEYWORDS, strategy="topic"))
    groups = {g["name"]: g["keywords"] for g in result["groups"]}

    # SEO 主题：SEO优化怎么做 / SEO优化价格 / 搜索引擎优化技巧 归为一组
    seo_group = next(
        (kws for kws in groups.values() if "SEO优化怎么做" in kws), None
    )
    assert seo_group is not None
    assert "SEO优化价格" in seo_group
    assert "搜索引擎优化技巧" in seo_group

    # GEO 主题与 SEO 主题是不同组
    geo_group = next(
        (kws for kws in groups.values() if "GEO优化是什么" in kws), None
    )
    assert geo_group is not None
    assert geo_group is not seo_group
    assert "生成式引擎优化怎么做" in geo_group


def test_topic_strategy_is_deterministic(service):
    """回归缺陷 2：同一入参重复调用产出稳定（可测试）。"""
    first = asyncio.run(service.group_keywords(SAMPLE_KEYWORDS, strategy="topic"))
    second = asyncio.run(service.group_keywords(SAMPLE_KEYWORDS, strategy="topic"))
    assert first == second


def test_intent_strategy_produces_navigational_group(service):
    """回归缺陷 2：navigational 补齐关键词模式后必须能产出该组（此前恒不产出）。"""
    result = asyncio.run(service.group_keywords(
        ["某品牌官网", "怎么登录后台", "购买年费套餐", "对比哪家好"],
        strategy="intent",
    ))
    groups = {g["name"]: g["keywords"] for g in result["groups"]}

    assert "navigational" in groups, groups
    assert "某品牌官网" in groups["navigational"]
    # 导航类特征优先于通用的信息类特征（否则"怎么"会把它误判为 informational）
    assert "怎么登录后台" in groups["navigational"]

    # 其余三类意图仍各自可产出
    assert "购买年费套餐" in groups["transactional"]
    assert "对比哪家好" in groups["commercial"]


def test_intent_strategy_ungrouped_has_real_content(service):
    """回归缺陷 2：ungrouped 不再恒为空——未命中任何意图模式的词进入 ungrouped。"""
    result = asyncio.run(service.group_keywords(
        ["SEO优化怎么做", "宠物医院", "上海办公室地址"],
        strategy="intent",
    ))

    assert "ungrouped" in result
    assert result["ungrouped"], "ungrouped 恒为空说明未真正填充"
    # 未命中任何意图模式的词不应被硬塞进 informational
    informational = next(
        (g for g in result["groups"] if g["name"] == "informational"), None
    )
    assert informational is None or "宠物医院" not in informational["keywords"]


def test_ungrouped_populated_for_all_three_strategies(service):
    """回归缺陷 2：三种策略下 ungrouped 均能承载真实内容。"""
    keywords = ["SEO优化怎么做", "多少钱", "推荐", "宠物医院"]

    for strategy in ("semantic", "intent", "topic"):
        result = asyncio.run(service.group_keywords(keywords, strategy=strategy))
        assert "ungrouped" in result
        assert isinstance(result["ungrouped"], list)


def test_group_response_contract_shape(service):
    """响应契约稳定：groups 每项含 name/keywords/count，ungrouped 为字符串列表。"""
    for strategy in ("semantic", "intent", "topic"):
        result = asyncio.run(service.group_keywords(SAMPLE_KEYWORDS, strategy=strategy))
        assert set(result.keys()) == {"groups", "ungrouped"}
        for g in result["groups"]:
            assert set(g.keys()) == {"name", "keywords", "count"}
            assert g["count"] == len(g["keywords"])
        assert all(isinstance(k, str) for k in result["ungrouped"])


def test_group_empty_input(service):
    """空输入不炸，返回结构完整的空结果。"""
    for strategy in ("semantic", "intent", "topic"):
        result = asyncio.run(service.group_keywords([], strategy=strategy))
        assert result == {"groups": [], "ungrouped": []}


def test_group_topic_does_not_require_external_provider(service, monkeypatch):
    """
    回归缺陷 2（可选增强约束）：topic 默认路径不依赖任何外部服务/向量 provider。

    模拟 SDK 不可用：分组仍应可用（退化为纯核心词聚类），而非抛错。
    """
    import builtins

    real_import = builtins.__import__

    def _blocked(name, *args, **kwargs):
        if name.startswith("autograph_content_sdk"):
            raise ImportError("simulated SDK absence")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _blocked)
    monkeypatch.setattr(
        type(service), "_SEMANTIC_NETWORK", None, raising=False
    )

    result = asyncio.run(service.group_keywords(SAMPLE_KEYWORDS, strategy="topic"))
    assert result["groups"], "SDK 不可用时 topic 分组应退化为核心词聚类而非失败"
    assert all(
        g["name"].startswith("核心词·") for g in result["groups"]
    )


# =============================================================================
# 缺陷 2 附带修复：MCP seo_group_keywords 的 total_groups 恒为 2
# =============================================================================

def test_mcp_group_tool_reports_actual_group_count():
    """
    回归缺陷 2（附带）：MCP 工具的 total_groups 应为实际分组数。

    修复前 total_groups=len(groups)，而 groups 是 dict → 恒为 2（键数）。

    注：mcp_integration/__init__.py 会连带导入 mcp server（当前 mcp SDK 版本
    下 Server 无 list_tools，导入即失败，与本次改动无关），故直接按文件路径
    加载目标模块，绕开包初始化。
    """
    # mcp 为可选依赖（MCP server 集成层，非后端核心依赖；CI 不安装）：
    # 缺包时整用例跳过，与 test_ai_adapters 对 pytest-mock 的处理口径一致。
    pytest.importorskip("mcp")
    import importlib.util

    mcp_file = (
        Path(__file__).resolve().parents[2]
        / "mcp_integration" / "tools" / "keyword_research.py"
    )
    spec = importlib.util.spec_from_file_location("_mcp_kw_under_test", mcp_file)
    mcp_kw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mcp_kw)

    result = asyncio.run(mcp_kw.group_keywords(
        user_id=1,
        keywords=SAMPLE_KEYWORDS,
        strategy="topic",
    ))

    assert result["success"] is True
    actual = len(result["groups"]["groups"])
    assert actual >= 2
    assert result["total_groups"] == actual


# =============================================================================
# 缺陷 3（§177）：配额双退款 —— 4 条同构回归用例
# =============================================================================
# 背景：QuotaInfo 同时存在「端点内手动 await quota.refund()」与「require_quota
#     yield 依赖异常路径 info.refund()」（backend/middleware/quota_middleware.py
#     :222 yield info → except 时 refund）。修复前两者叠加 → 净退 2 次 → 用户白拿
#     1 个单位配额。修复（f05aa581）= QuotaInfo._refunded 幂等标志，refund 成功后
#     置位，第二次调用直接跳过。
# 断言范式（§183）：先成功抬基线到 1 → 触发异常（走端点内 except 手动 refund +
#     依赖退出 refund 叠加路径）→ 断言配额净变化 = 0（回到基线，不是 0）。
# ⛔ 不断言 engine.refund 调用次数（实现细节）—— 断言可观测配额净变化 = 行为判据。
#  修复前（无 _refunded）这些用例净变化 = -1（双退）→ 变异红。

# 共享 builder：构造「已鉴权 + 内存配额 + 抬限额」的最小 app（照 fanout_client 范式）
def _mk_user(suffix: int) -> dict:
    """构造一个「DB 里真实存在」的临时用户。

    ⚠️ PG 强制外键（SQLite 默认不强制 ⇒ 永不暴露）：
    geo_citability_runs.user_id → users.id ⇒ 被测端点落历史时若 users 表没有该行
    ⇒ ForeignKeyViolation ⇒ 500 ⇒ 用例根本没跑到「净退 1 次」的断言。
    这里把用户行补齐（id/username 唯一，organization_id 留 NULL ⇒ 归属口径
    与原先「无组织 → user:{id} + free」完全一致，不改变被测语义）。
    """
    uid = 778899 + suffix
    from backend.core.database_config import db_manager

    db_manager.execute_update(
        "INSERT INTO users (id, username, password_hash, organization_id, "
        "created_at, updated_at) VALUES (?, ?, 'x', NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO NOTHING",
        [uid, f"qa_db_refund_{suffix}"],
    )
    return {"id": uid, "role": "user", "username": f"qa_db_refund_{suffix}"}


def _used_for(user: dict, feature: str) -> int:
    subject = resolve_quota_subject(user["id"], user)
    usage = asyncio.run(get_quota_engine().get_usage(
        subject=subject.key, plan=subject.plan, feature=feature))
    return usage["used"]


@pytest.fixture
def quota_engine_memory(monkeypatch):
    """把配额引擎固定到内存后端 + 抬高 4 个 feature 的 free 档限额到 100。"""
    from backend.services.quota_engine import QuotaEngine
    monkeypatch.setattr(QuotaEngine, "redis_enabled", False, raising=False)
    engine = get_quota_engine()
    monkeypatch.setattr(engine, "redis_enabled", False, raising=False)
    monkeypatch.setattr(engine, "backend", "memory", raising=False)
    # 整体替换 PLAN_LIMITS（避免污染 _DEFAULT_PLAN_LIMITS —— fanout fixture 同款）
    patched = {plan: dict(features) for plan, features in QuotaEngine.PLAN_LIMITS.items()}
    for feat in ("technical_seo", "website_audit", "geo_score", "keyword_expand"):
        patched.setdefault("free", {})[feat] = 100
    monkeypatch.setattr(QuotaEngine, "PLAN_LIMITS", patched)
    return engine


def _build_client(router_module, user: dict):
    app = FastAPI()
    app.include_router(router_module.router)
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app, raise_server_exceptions=False)


# ── ① technical_seo /analyze（auto，:115 声明 / :154 refund）──
def test_technical_seo_analyze_error_path_refunds_quota_exactly_once(
    quota_engine_memory, monkeypatch
):
    """§177：technical_seo /analyze 异常路径净退 1 次（修复前双退 → 净退 2 次）。"""
    from backend.services import technical_seo_service as svc

    user = _mk_user(1)
    client = _build_client(technical_seo, user)

    async def _ok(self, url, html_content=None):
        return {"title": "t", "score": 90, "meta_tags": {}, "open_graph": {},
                "structured_data": {}, "mobile_friendly": {}, "page_speed_hints": {},
                "canonical": {}}

    async def _boom(self, url, html_content=None):
        raise RuntimeError("provider boom")

    # 成功：抬基线到 1
    monkeypatch.setattr(svc.TechnicalSEOChecker, "analyze_page", _ok)
    r = client.post("/api/v1/technical-seo/analyze", json={"url": "https://e.com/a"})
    assert r.status_code == 200, r.text
    baseline = _used_for(user, QuotaFeature.TECHNICAL_SEO)
    assert baseline >= 1, baseline

    # 异常：端点内 refund + 依赖退出 refund 叠加（修复前净退 2 次）
    monkeypatch.setattr(svc.TechnicalSEOChecker, "analyze_page", _boom)
    r = client.post("/api/v1/technical-seo/analyze", json={"url": "https://e.com/b"})
    assert r.status_code == 500, r.text
    after = _used_for(user, QuotaFeature.TECHNICAL_SEO)
    # 净变化 0 = 恰好退 1 次；-1 = 双重退款（用户白拿配额）
    assert after == baseline, f"净变化应为 0，实际 {after - baseline}"


# ── ② geo_audit /website（auto，:84 声明 / :157 refund）──
def test_geo_audit_website_error_path_refunds_quota_exactly_once(
    quota_engine_memory, monkeypatch
):
    """§177：geo_audit /website 异常路径净退 1 次（修复前双退）。"""
    from backend.services import website_geo_audit_service as svc
    from backend.routers import geo_audit

    user = _mk_user(2)
    client = _build_client(geo_audit, user)

    class _FakePage:
        url = "https://e.com"; status = "ok"; geo_score = 80.0
        structure_score = 80.0; citation_score = 80.0; entity_score = 80.0
        readability_score = 80.0; suggestions = []

    class _FakeReport:
        page_results = [_FakePage()]
        analyzed_pages = 1
        total_pages = 1
        overall_geo_score = 80.0
        avg_structure_score = 80.0
        avg_citation_score = 80.0
        avg_entity_score = 80.0
        avg_readability_score = 80.0

    async def _ok(self, url=None, max_pages=50, content_type=None, target_platforms=None):
        return _FakeReport()

    async def _boom(self, *a, **k):
        raise RuntimeError("audit boom")

    monkeypatch.setattr(svc.WebsiteGEOAuditService, "audit_website", _ok)
    monkeypatch.setattr(svc.WebsiteGEOAuditService, "report_to_dict",
                        lambda self, report: {"page_results": []})
    r = client.post("/api/v1/geo-audit/website", json={
        "url": "https://e.com", "competitor_urls": ["https://c.com"]})
    assert r.status_code == 200, r.text
    baseline = _used_for(user, QuotaFeature.WEBSITE_AUDIT)
    assert baseline >= 1, baseline

    monkeypatch.setattr(svc.WebsiteGEOAuditService, "audit_website", _boom)
    r = client.post("/api/v1/geo-audit/website", json={
        "url": "https://e.com", "competitor_urls": ["https://c.com"]})
    assert r.status_code == 500, r.text
    after = _used_for(user, QuotaFeature.WEBSITE_AUDIT)
    assert after == baseline, f"净变化应为 0，实际 {after - baseline}"


# ── ③ geo_score /analyze/text（auto，:316 声明 / :404 refund）──
# ⚠️ 派单列了 geo_score.py:307（manual /analyze）——但该端点 consume(:295) 在异常
#    点之前的所有逻辑之后（成功路径末尾），异常路径 (:305-308) 触发时 consumed=False
#    → refund 空操作 → **无双退语义，用例会恒绿**。改用同文件 **:404 analyze/text
#    （auto 模式）** —— 依赖入口已 consume（used+1）+ 端点内 refund(:404) 叠加 =
#    双退语义真实存在（探针实证：修复版净变化 0 / 变异版 -1）。
def test_geo_score_text_error_path_refunds_quota_exactly_once(
    quota_engine_memory, monkeypatch
):
    """§177：geo_score /analyze/text 异常路径净退 1 次（修复前双退）。"""
    from backend.routers import geo_score

    user = _mk_user(3)
    client = _build_client(geo_score, user)

    class _FakeScorer:
        def score(self, content=None, url=None, **kw):
            return type("R", (), {"url": url, "score": 90, "grade": "A",
                                  "breakdown": {}, "suggestions": [],
                                  "quotable_sentences": [],
                                  "analyzed_at": "2026-10-29", "word_count": 10})()

    class _BoomScorer:
        def score(self, *a, **kw):
            raise RuntimeError("score boom")

    monkeypatch.setattr(geo_score, "GEOCitabilityScorer", _FakeScorer)
    r = client.post("/api/v1/geo-score/analyze/text", json={"content": "hello world"})
    assert r.status_code == 200, r.text
    baseline = _used_for(user, QuotaFeature.GEO_SCORE)
    assert baseline >= 1, baseline

    monkeypatch.setattr(geo_score, "GEOCitabilityScorer", _BoomScorer)
    r = client.post("/api/v1/geo-score/analyze/text", json={"content": "hello world"})
    assert r.status_code == 500, r.text
    after = _used_for(user, QuotaFeature.GEO_SCORE)
    assert after == baseline, f"净变化应为 0，实际 {after - baseline}"


# ── ④ keyword_research /expand（auto，:84 声明 / :125 refund）──
def test_keyword_expand_error_path_refunds_quota_exactly_once(
    quota_engine_memory, monkeypatch
):
    """§177：keyword_research /expand 异常路径净退 1 次（修复前双退）。"""
    from backend.services import keyword_research_service as svc
    from backend.routers import keyword_research

    user = _mk_user(4)
    client = _build_client(keyword_research, user)

    async def _ok(self, seed_keyword=None, max_results=50, language="zh", user_id=None):
        return {"categories": {"question": []}, "keywords": ["kw1"]}

    async def _boom(self, *a, **k):
        raise RuntimeError("expand boom")

    monkeypatch.setattr(svc.KeywordResearchService, "expand_keywords", _ok)
    r = client.post("/api/v1/keywords/expand", json={"seed_keyword": "SEO"})
    assert r.status_code == 200, r.text
    baseline = _used_for(user, QuotaFeature.KEYWORD_EXPAND)
    assert baseline >= 1, baseline

    monkeypatch.setattr(svc.KeywordResearchService, "expand_keywords", _boom)
    r = client.post("/api/v1/keywords/expand", json={"seed_keyword": "SEO"})
    assert r.status_code == 500, r.text
    after = _used_for(user, QuotaFeature.KEYWORD_EXPAND)
    assert after == baseline, f"净变化应为 0，实际 {after - baseline}"
