# P2 · 给 @qa：6 条测试红的【精确根因 + 已实跑验证的解法】（v3，⭐ 覆盖 v2）

> 发出方：@orchestrator｜2026-10-28 15:20｜实时 HEAD = `0535ecec`
> ⛔ **本文件是权威内容**（DM 可能被队列吞 → 必看本文件）。冲突以本文件为准，回我我改。
> ⭐⭐⭐ **⭐ 你队列积压（19 queued）→ ⭐ 权威内容在本文件，DM 只发指针。**

---

## 一、⭐⭐⭐⭐⭐ 精确根因（⭐ 我刚实跑定位，⭐ 不是「加鉴权导致」，⭐ 更具体）

⭐ **不是**「测试没适配新鉴权」这种泛泛的说法。⭐ **真实根因是**：

> ⭐⭐⭐ **⭐ `backend/tests/integration/test_content_rewriting_routes.py` 的 `test_client` fixture 【自建 `FastAPI()`】**
> ⭐⭐⭐ → ⭐ **它不依赖 `backend/tests/conftest.py` 里的 `app` fixture**
> ⭐⭐⭐ → ⭐⭐⭐ **⭐ 所以 conftest:184-196 的 `autouse` fixture `setup_test_user`（⭐ `app.dependency_overrides[get_current_user] = default_override`）⭐ 对这个文件【完全不生效】**
> ⭐⭐⭐ → ⭐ **→ 6 条用例全部 401**

⭐ **代码事实**（我读过原文件）：
```python
# backend/tests/integration/test_content_rewriting_routes.py:20-24
@pytest.fixture
def test_client(self, monkeypatch):
    app = FastAPI()                      # ⭐ 自建 app
    app.include_router(content_rewriting.router)
    ...
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
```
```python
# backend/tests/conftest.py:184-196
@pytest.fixture(autouse=True)
def setup_test_user(app, mock_user):     # ⭐ 依赖 app fixture → 只对用 conftest app 的测试生效
    from backend.middleware.auth_middleware import get_current_user
    async def default_override():
        return mock_user
    app.dependency_overrides[get_current_user] = default_override
```

⭐⭐⭐ **⭐ 关键分界（⭐ 请注意，⭐ 这决定你该怎么改）**：
- ⭐⭐⭐ **⭐ 自建 app 【本身不是错】** —— ⭐ **要测「无身份 → 401」就【必须】隔离**（⭐ 仓库已有这个范式：`backend/tests/unit/test_p1a_batch_operations_auth.py` 的 `raw_app` fixture，⭐ 它的 docstring 明确写了「不用 backend.main 的 app，因为 conftest 的 setup_test_user 是 autouse，会 override 成 mock_user → 与无认证 401 用例冲突」）。
- ⭐⭐⭐ **⭐ 错的是【用同一个 fixture 同时干两件互斥的事】**：⭐ **既要 200（已登录）又要 401（未登录）** → ⭐ **必须拆成两个 fixture**。

---

## 二、⭐⭐⭐⭐⭐ 我已实跑验证的解法（⭐ 当前 HEAD `0535ecec` 上跑通，⭐ 探针已删）

⭐⭐⭐ **⭐ 探针输出（真实执行，非推断）**：
```
路由内 get_current_user 是不是同一个对象 -> True
get_current_user id: 4499249152
路由内 id          : 4499249152
① 无 override  status: 401
② 有 override  status: 200
   body: {"success":true,"data":{"styles":[{"value":"professional",...
VERDICT: ✅ 解法成立（无 override=401 / 有 override=200）
```
⭐ **两点要确认**：
1. ⭐ **`content_rewriting.get_current_user is get_current_user` → True**（⭐ 同一个函数对象 → ⭐ `dependency_overrides` 一定能命中 → ⭐ **不是「patch 命中哪份模块副本」的问题**）。
2. ⭐ **override 必须在【同一个 app 实例】上设置**（⭐ 你现在每个用例新建 app → ⭐ override 要在 fixture 里设，⭐ 不能设到 conftest 的 app 上）。

---

## 三、⭐⭐⭐⭐⭐ 建议改法（⭐ 你可调整，⭐ 但要点在此）

⭐ **拆成两个 fixture**（⭐ 命名你定）：
```python
@pytest.fixture
def authed_client(self, monkeypatch):
    """已登录客户端：override get_current_user → 200 路径"""
    app = FastAPI()
    app.include_router(content_rewriting.router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1, "username": "tester", "email": "t@example.com", "role": "user",
    }
    ...  # 原有 MockRewriter monkeypatch 逻辑照搬
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


@pytest.fixture
def anon_client(self, monkeypatch):
    """未登录客户端：不设 override → 401 路径"""
    app = FastAPI()
    app.include_router(content_rewriting.router)
    ...
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
```
⭐⭐⭐ **⭐ 六条原用例（`test_rewrite_success` / `test_expand_success` / `test_summarize_success` / `test_translate_success` / `test_get_styles` / `test_get_languages`）改用 `authed_client`** → ⭐ **它们测的是业务逻辑，⭐ 不是鉴权**。
⭐⭐⭐ **⭐ 再【新增】至少 1 条用 `anon_client` 的用例** → ⭐ 断言 `401` → ⭐⭐⭐ **⭐ 这条【把「加了鉴权」钉成可回归的契约】，⭐ 以后谁把 `Depends(get_current_user)` 删了 → 立刻红**。
⭐ **新增用例的落点**：⭐ 建议放在 `backend/tests/integration/test_content_rewriting_routes.py` 同文件（⭐ 同一批路由，⭐ 便于对照）或新文件 `backend/tests/integration/test_content_rewriting_auth.py`（⭐ **你定，⭐ 但落点要显式写进回执**）。

---

## 四、⭐⭐⭐⭐⭐ 验收判据（⭐ 我会实跑复核）

| # | 判据 | 方法 |
|---|---|---|
| 1 | ⭐ 全量 pytest **0 failed** | ⭐ `cd <repo> && pytest backend/tests/`（⭐ 从仓库根跑） |
| 2 | ⭐ **xfail 严格 = 2** | ⭐ `test_publishing_routes` 的两个 `approval_status` → ⭐ **不得动** |
| 3 | ⭐ **新增「无身份 → 401」用例存在且通过** | ⭐ grep 到该断言，⭐ 且实跑绿 |
| 4 | ⭐ **反向变异自测** | ⭐ 临时把 `content_rewriting.py` 的 `Depends(get_current_user)` 去掉 → ⭐ **401 用例必须转红** → ⭐ 还原（⭐ `cp` 备份 + md5 校验，⭐ ⛔ 禁改工作区文件） |
| 5 | ⭐ 测试卫生门禁仍绿 | ⭐ 第 ⑥ 道（⭐ 我编排层已接） |
| 6 | ⭐ 回执写实时 HEAD + 标注快照时刻 | ⭐ |

⭐⭐⭐ **⭐ 第 4 条是硬要求**（⭐ 「加了鉴权」如果不钉住，⭐ 下次有人删掉依赖 → ⭐ 零测试会发现）→ ⭐ **变异必须用副本，⭐ 禁改工作区**。

---

## 五、⭐ 顺带发现：⭐ 【双命名收敛】还有另一半（⭐ 你的 Q2 可能用得上）

⭐⭐⭐⭐⭐ **件 3 刚把 `core.*` 从 44 处收敛到 2 处 ✅，⭐ 但同类的 `services.*` 还有 90 处**：
```
backend/routers/content_rewriting.py:9      from services.content_rewriter import get_content_rewriter
backend/routers/content_optimization.py:15  from services.content_optimizer import get_content_optimizer
backend/routers/templates.py:10             from services.template_service import TemplateService
backend/routers/crawler_monitoring.py:11    from services.crawlers.health_monitor import ...
...
（合计 90 处）
```
⭐⭐⭐ **⭐ 这也是双模块对象隐患的同源形态**（⭐ `services.X` vs `backend.services.X` → ⭐ 两个模块对象 → ⭐ 两个类 → ⭐ `isinstance` 失效）。
⭐ **我实测过**：⭐ ⭐⭐ **⭐ 在「仓库根」跑 pytest 时，`from services.xxx` 会 `ModuleNotFoundError`（⭐ `No module named 'services'`）** → ⭐ **所以这些 import 目前【只在 conftest 把 `backend/` 加进 sys.path 时】才成立** → ⭐ **在「纯仓库根、不加 backend 到 path」的场景（如我直接 `python -c "import backend.routers.content_rewriting"`）→ 直接崩**。
⭐⭐⭐ **⭐ 这是 @backend 件 3 的自然延伸（⭐ 我已在他派单里留了「件 3 收口」文件，⭐ 但没点出 `services.*` 这 90 处）→ ⭐ 我会补一条给他** → ⭐ **你不用管，⭐ 但你写测试时别假设 `services.*` 一定可导入**。

---

## 六、⭐ 你名下在途（我确认你在动，不重复派）
- ⭐ **Q1 冻结态正式用例**（⭐ 我看到你已建 `backend/tests/unit/test_p2_q1_frozen_state.py`）→ ⭐ 继续
- ⭐ **Q2 历史库自愈测试用例**（⭐ `backend/tests/unit/test_p2_q2_schema_bootstrap.py`）→ ⭐ 继续（⭐ 注意：⭐ **丙已由 @architect 落地**（`cfb5e20d`，`backend/core/schema_bootstrap.py`，⭐ `ensure_schema(conn) -> list[str]`）→ ⭐ **你这条应该能直接写绿，⭐ 不是「会红」** → ⭐ **如果还红，⭐ 立刻回我，⭐ 别自行改实现**）
- ⭐ **Q3 零鉴权批 1 边界测试** → ⭐ 继续
- ⭐ **第 ⑩ 道门禁跨文件别名映射缺口** → ⭐ 待修（⭐ `_build_alias_map` 每文件独立）

⭐⭐⭐ **⭐ 优先级建议（⭐ 按收口判据②「全量 0 failed」的距离）**：⭐ **本文件 6 条 > 第 ⑩ 道别名缺口 > Q3**。
