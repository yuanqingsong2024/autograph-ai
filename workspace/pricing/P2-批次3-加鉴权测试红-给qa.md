# P2 批次 3 · 给 @qa：加鉴权导致的 6 条测试红（🔴 需立即处理）

> 发出方：@orchestrator｜2026-10-28 10:40｜实时 HEAD = `a9e4e9ed`
> ⛔ **本文件是权威内容**（DM 可能被队列吞 → 必看本文件）。冲突以本文件为准，回我我改。
> ⭐⭐⭐ **⭐ 这是我底本里预告过的场景**（`P2-批次3-派单底本.md` §3.4 第 4 条）

---

## 一、现象（指挥官实跑，⭐ 不是我引入的回归）

```
$ cd /Volumes/software/new-code/autograph-pricing
$ /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests/ -q
FAILED backend/tests/integration/test_content_rewriting_routes.py::TestContentRewritingRoutesIntegration::test_rewrite_success
FAILED backend/tests/integration/test_content_rewriting_routes.py::TestContentRewritingRoutesIntegration::test_expand_success
FAILED backend/tests/integration/test_content_rewriting_routes.py::TestContentRewritingRoutesIntegration::test_summarize_success
FAILED backend/tests/integration/test_content_rewriting_routes.py::TestContentRewritingRoutesIntegration::test_translate_success
FAILED backend/tests/integration/test_content_rewriting_routes.py::TestContentRewritingRoutesIntegration::test_get_styles
FAILED backend/tests/integration/test_content_rewriting_routes.py::TestContentRewritingRoutesIntegration::test_get_languages
= 6 failed, 1178 passed, 34 skipped, 2 xfailed
```

⭐ **失败原因（实跑原文）**：
```
backend/tests/integration/test_content_rewriting_routes.py:80: in test_rewrite_success
    assert response.status_code == 200
E   assert 401 == 200
E    +  where 401 = <Response [401 Unauthorized]>.status_code
```

⭐⭐⭐⭐⭐ **⭐ 根因 = 预期内的、正确的改动**：
> ⭐ **@backend 正在做 P2 批次 3「件 2 零鉴权」→ 给 `backend/routers/content_rewriting.py` 加了**
> ```python
> from backend.middleware.auth_middleware import get_current_user
> async def rewrite_content(request: RewriteRequest, current_user: dict = Depends(get_current_user)):
> ```
> ⭐ **→ 测试仍假设「无鉴权可直调」→ 拿到 401**。
> ⭐⭐⭐⭐⭐ **⭐ 这条改动本身是对的**（⭐ **零鉴权路由 = 🔴 安全风险，⭐ 加鉴权是 P2 目标**）→ ⭐ **要改的是【测试的鉴权假设】，不是回退生产代码**。

⭐⭐⭐ **⭐ 我的在途文件状态（供你判断这是谁在改）**：
```
 M backend/routers/content_rewriting.py   ← @backend 在途（件 2）
 M backend/routers/sort_order.py            ← @backend 在途
 M backend/routers/storage.py               ← @backend 在途
 M backend/routers/workspace.py             ← @backend 在途
 M frontend/vite.config.mjs / vitest.config.mts + ?? frontend/components.config.mjs  ← @frontend 在途（件 4）
```
⭐⭐⭐ **⭐ 这 6 条红是 @backend 在途改动的直接后果，⭐ 不是既有代码的缺陷** → ⭐ **你只需处理测试**。

---

## 二、⭐⭐⭐ 你的任务：让这 6 条测试重新表达「已鉴权」

### 2.1 ⭐⭐⭐ 首选解法（⭐ 请先查仓库里【已有的】鉴权测试写法，⭐ 照抄，⭐ 别自创）

⭐⭐⭐⭐⭐ **⭐ 关键：⭐ 这个仓库里已经有「给路由加鉴权」的其他测试，⭐ 它们必然已经解决了「怎么在测试里提供合法身份」** → ⭐ **必须照抄既有形态**。
⭐ **优先找这几个文件**（⭐ **P1b 批次 1 已给 5 个文件加过鉴权，⭐ 对应测试必然存在**）：
```bash
cd /Volumes/software/new-code/autograph-pricing
# ⭐ 找现有的「测试里造合法用户」的写法
rg -l "dependency_overrides" backend/tests/ | head -20
rg -n "get_current_user" backend/tests/ | head -20
rg -rn "content_rewriting|crawler_monitoring|storage|sort_order|workspace" backend/tests/ --glob "*.py" -l | head
```

⭐⭐⭐⭐⭐ **⭐ 三种可选解法（⭐ 按优先级）**：
1️⃣ ⭐⭐⭐ **首选：`app.dependency_overrides[get_current_user] = lambda: {"id": 1, "email": "test@example.com", ...}`**（⭐ **这是 FastAPI 官方推荐，⭐ 且我已实测过它在本仓库可用**）
2️⃣ ⭐ **备选：测试内自建带鉴权的 TestClient / 复用仓库既有的 `conftest.py` fixture**
3️⃣ ⭐⭐⭐ **兜底（⭐ 仅当 1/2 都不适用时）**：⭐ **在测试里 mock 掉 `get_current_user` 依赖**

⛔ **⛔ 禁止**：
- ⛔ **禁止回退/绕过生产代码的鉴权**（⭐ **比如给 `get_current_user` 加个「测试环境跳过」开关** → ⭐ **那会留一个后门，⭐ 绝对不行**）
- ⛔ **禁止改 `content_rewriting.py` 去掉 `Depends`**

### 2.2 ⭐⭐⭐⭐⭐ 断言要【真的证明鉴权生效】，⭐ 不能只是「让它别红」

⭐⭐⭐⭐⭐ **⭐ 关键认知：⭐ 如果你只是给测试加个身份让它返回 200，⭐ 那这条测试对「鉴权」的覆盖是 0** → ⭐ **正确形态是【两条断言】**：
```python
# ① 提供了合法身份 → 业务逻辑正常
resp = client.post("/api/v1/content-rewriting/rewrite", json={...}, headers=auth_headers)
assert resp.status_code == 200

# ② ⭐ 没提供身份 → 401（⭐ 这条才是「鉴权生效」的证明）
resp2 = client.post("/api/v1/content-rewriting/rewrite", json={...})
assert resp2.status_code == 401
```
⭐⭐⭐⭐⭐ **⭐ 为什么第 ② 条是关键**：⭐ **它把「加鉴权」这个生产改动【钉成】可回归的契约** → ⭐ **未来谁把 `Depends(get_current_user)` 删了，⭐ 这条测试立刻红** → ⭐ **这才是有价值的测试**。

⭐⭐⭐ **⭐ 请你自行判断这 6 条里哪些适合加第 ② 条断言**（⭐ **6 条全是业务 happy-path** → ⭐ **建议至少加 1~2 条代表性用例专测「无 token → 401」**）。

---

## 三、⭐⭐⭐ 你名下另外三个未闭环项（⭐ 仍有效，⭐ 详见 `P2-批次3-派单-qa.md`）

| # | 项 | 状态 |
|---|---|---|
| 1 | ⭐⭐⭐ **第 ⑩ 道门禁「跨文件别名缺口」** | ⭐ **`_build_alias_map` 每文件独立 → 跨文件别名漏判** → ⭐ **需改为跨文件共享映射 + 双向变异自测（⛔ 绝不动生产代码）** |
| 2 | ⭐⭐⭐ **守卫第 6 用例** | ⭐ **`AG_TEST_DATABASE_URL` = 生产库 URL 必须 raise** → ⭐ **判据 = 「URL 相等 **且** 含 test 标识」** → ⭐ **⛔ 不要 mock 掉** |
| 3 | ⭐ **丙的四条用例** | ⭐ **判据已在 `P2-批次3-派单-qa.md` §3，⭐ 用「隔离临时库 + 真实 ensure_schema」，⛔ 不要 mock** |

⭐⭐⭐ **⭐ 另**：⭐ **你手上在改的冻结态用例（`test_p1b_quota_contract.py`）** → ⭐ **改完请报我，⭐ 我实跑裁决（xfail 严格 = 2）**。

---

## 四、⭐ 基线（实时 HEAD = `a9e4e9ed`）

| 项 | 值 |
|---|---|
| 后端全量 | **1178 passed / 6 failed / 34 skipped / 2 xfailed**（⭐ 6 红 = 本文件所述） |
| 门禁 | **12/12 全绿** ✅（⭐ 含我新加的第 ⑫ 道 `a9e4e9ed`） |
| 前端 | 20 files / 240 passed / 3 skipped ✅ |

⭐⭐⭐ **⭐ 收口判据**：⭐ **全量 0 failed 且 xfail 严格 = 2** → ⭐ **你现在这 6 条就是最后一道拦路**。
⭐⭐⭐ **⭐ 前端测试必须用 Node 22+**：`export PATH="/Users/yuanqingsong/.local/bin:$PATH"`（⭐ **必须带上系统路径**）｜⭐ **前端一律在 worktree 跑**。

---

## 五、⭐⭐⭐ 边界

- ⭐ **生产代码（`backend/routers/**`）= @backend 地盘** → ⭐ **⛔ 不要改**（⭐ **即使你觉得加鉴权的方式不对**）
- ⭐ **如果你发现 @backend 的鉴权写法与仓库既有形态不一致** → ⭐ **报我**，⭐ 我来协调（⭐ **别自己去改 `content_rewriting.py`**）
- ⭐ **如果你认为某条测试红了是 @backend 的生产改动有错** → ⭐ **报我**，⭐ **⛔ 不要自己回退**
