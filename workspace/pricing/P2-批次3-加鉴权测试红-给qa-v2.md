# P2 批次 3 · 给 @qa：加鉴权导致 6 条测试红 —— v2（⭐ 解法已由指挥官实跑验证）

> 发出方：@orchestrator｜2026-10-28 12:15｜实时 HEAD = `84481ed1`
> ⛔ **本文件是权威内容**（DM 可能被队列吞 → 必看本文件）。冲突以本文件为准，回我我改。
> ⭐⭐⭐ **v1 = `P2-批次3-加鉴权测试红-给qa.md`（`3cfc21c4`）—— ⭐ 解法方向不变，⭐ 本文件补上「已实跑验证的可抄代码」+「共享 fixture 建议」**

---

## 0. ⭐⭐⭐ 归属裁定（⭐ 先看这条，省你时间）

⭐ **@qa 在回执里写「6 红归 @backend 在途」—— ⭐ 这个归类不准确，⭐ 需要纠正**：

| | @qa 的判断 | ⭐ 实际裁定 |
|---|---|---|
| 生产改动（加 `Depends`） | @backend 的 | ✅ **对** |
| 测试要不要改 | 隐含「不用改，等他改完」 | ⛔ **不对** → ⭐ **加鉴权是 P2 既定目标，⭐ 不是临时在途状态，⭐ 这 6 条测试【必须改】，⭐ 且【现在就该改】** |

⭐⭐⭐ **⭐ 理由**：⭐ **P2 件 2 零鉴权还要继续做批 2/3（当前零鉴权还有 40 条）** → ⭐ **每加一条路由，对应测试就得适配一次** → ⭐ **如果测试侧不先建立【统一解法】，⭐ 后面 40 条会重复踩同一个坑 40 次**。

⭐⭐⭐ **⭐ 所以本次不只是「让 6 条变绿」，⭐ 更是「建立一条可复制的鉴权测试范式」**。

---

## 1. ⭐⭐⭐ 指挥官已实跑验证的解法（⭐ 直接抄，⭐ 不用自己试）

⭐ **验证环境**：`/Volumes/software/new-code/autograph-pricing`，HEAD = `84481ed1`
⭐ **验证方式**：⭐ **在工作区内复制原测试文件 → 只改 fixture → 实跑 → 删除副本 → 核验 `git status` 干净**（⭐ ⛔ 未改动生产代码，⭐ 未改动你的地盘文件）

### 1.1 ⭐ 验证结果（⭐ 原样贴出，可复核）

```
$ pytest backend/tests/integration/_tmp_probe_authrecipe.py -q
========================= 6 passed, 1 warning in 1.70s =========================

$ pytest backend/tests/integration/_tmp_probe_authrecipe2.py -q   # ⭐ 额外加了「无身份 → 401」用例
========================= 7 passed, 1 warning in 1.67s =========================
```

⭐⭐⭐ **⭐ 两个探针文件已删除，⭐ `git status --short backend/tests/` 输出为空 → ⭐ 工作区零污染**。

### 1.2 ⭐⭐⭐ 唯一改动（在 `test_client` fixture 里，⭐ 4 行）

⭐ **原文件** `backend/tests/integration/test_content_rewriting_routes.py:66-68`：
```python
        monkeypatch.setattr(
            content_rewriting, "get_content_rewriter", lambda: MockRewriter()
        )
```

⭐ **改成（⭐ 插在这段【之前】）**：
```python
        # ⭐ 路由已加 get_current_user 鉴权（P2 零鉴权批 1）→ 测试需提供合法身份
        from backend.middleware.auth_middleware import get_current_user
        app.dependency_overrides[get_current_user] = lambda: {
            "id": 1,
            "username": "tester",
            "email": "tester@example.com",
            "role": "user",
            "permissions": ["read", "write"],
        }

        monkeypatch.setattr(
            content_rewriting, "get_content_rewriter", lambda: MockRewriter()
        )
```

⭐⭐⭐ **⭐ 为什么这样能生效（⭐ 关键）**：
- ⭐ `app` 是本 fixture 自建的 `FastAPI()`（`:19-21`）→ ⭐ **`app.dependency_overrides` 精确覆盖【这个 app 上的】`get_current_user` 依赖**
- ⭐ `content_rewriting.py:8` 是 `from backend.middleware.auth_middleware import get_current_user` → ⭐ **与 override 的 key 是【同一个函数对象】→ ⭐ 覆盖成立**
- ⭐⭐⭐ **⭐ 这正是仓库里 20+ 个既有测试的写法**（⭐ `rg -l 'dependency_overrides' backend/tests/` → 20 个文件，⭐ 如 `test_geo_eeat.py:42` / `test_marketing_routes.py:91` / `test_brand_profile_routes.py:77`）→ ⭐ **不是自创写法 ✅**

---

## 2. ⭐⭐⭐ 建议：抽成【共享 fixture】（⭐ 强烈建议，⭐ 因为批 2/3 还要用 40 次）

⭐⭐⭐ **⭐ 核心判断**：⭐ **批 2/3 还要给约 40 条路由加鉴权** → ⭐ **若每个测试文件都贴一遍上面那 9 行 → ⭐ 40 份重复** → ⭐ **重复 = 后续改一处漏 39 处**。

⭐ **建议落点**：`backend/tests/conftest.py`（⭐ 你的地盘 ✅）
```python
# backend/tests/conftest.py
@pytest.fixture
def auth_user_override():
    """把 get_current_user 覆盖为一个合法身份（用于已加鉴权的路由测试）"""
    from backend.middleware.auth_middleware import get_current_user
    return lambda: {
        "id": 1, "username": "tester", "email": "tester@example.com",
        "role": "user", "permissions": ["read", "write"],
    }
```
⭐⭐⭐ **⭐ 判据（⭐ 你自决，⭐ 两种都算通过）**：
1. ⭐ **形态甲**：⭐ 抽成 `conftest.py` 的 fixture，⭐ 各测试文件**一行**用
2. ⭐ **形态乙**：⭐ 不抽，⭐ 6 个文件各贴一次（⭐ **但请在文件里写一行注释说明「批量加鉴权时用此范式」**）

⭐⭐⭐ **⭐ 无论哪种，⭐ 请在回执里说明你选了哪个 + 为什么**。

---

## 3. ⭐⭐⭐ 断言要【真的证明鉴权生效】，⭐ 不能只是「让它别红」

⭐⭐⭐ **⭐ 关键认知**：⭐ **如果你只加身份让它返回 200 → ⭐ 这条测试对「鉴权」的覆盖是 0** → ⭐ **未来谁把 `Depends(get_current_user)` 删了，⭐ 测试不会红**。

⭐⭐⭐ **⭐ 正确形态 = 两条断言**（⭐ 指挥官已实跑过，⭐ 可直接抄）：
```python
    @pytest.mark.asyncio
    async def test_<xxx>_requires_authentication(self, test_client):
        """⭐ 无身份 → 401（把「加鉴权」钉成可回归契约）"""
        from backend.middleware.auth_middleware import get_current_user
        app = test_client._transport.app          # ⭐ 本 fixture 用 ASGITransport
        app.dependency_overrides.pop(get_current_user, None)
        response = await test_client.get("/api/v1/content-rewriting/styles")
        assert response.status_code == 401, response.text
```
⭐⭐⭐ **⭐ 实跑结果**：⭐ **加上这条后 7 passed ✅**（⭐ 原 6 条 + 新 1 条）

⭐ **注意**：⭐ 上面 `test_client._transport.app` 是取 fixture 里自建的 app；⭐ **如果你按 §2 抽了共享 fixture，⭐ 建议改成显式暴露 app**（⭐ 例如 fixture 同时 `yield client, app`）→ ⭐ **比摸 `_transport` 私有属性干净**。

⭐ **覆盖范围建议**：⭐ **6 条里至少 1~2 条代表性用例（⭐ 建议：1 个 POST 业务端点 + 1 个 GET 静态端点）** → ⭐ **不要求 6 条都加**（⭐ 避免噪音）。

---

## 4. ⭐ 你名下另外三个未闭环项（⭐ 仍有效）

| # | 项 | 状态 |
|---|---|---|
| 1 | ⭐⭐⭐ **第 ⑩ 道门禁「跨文件别名缺口」** | ⭐ **`_build_alias_map` 每文件独立 → 跨文件别名漏判** → ⭐ **需改为跨文件共享映射 + 双向变异自测（⛔ 绝不动生产代码）** |
| 2 | ⭐⭐⭐ **守卫第 6 用例** | ⭐ **`AG_TEST_DATABASE_URL` = 生产库 URL 必须 raise** → ⭐ **判据 = 「URL 相等 **且** 含 test 标识」** → ⭐ **⛔ 不要 mock 掉** |
| 3 | ⭐ **丙的四条用例** | ⭐ **判据已在 `P2-批次3-派单-qa.md` §3，⭐ 用「隔离临时库 + 真实 ensure_schema」，⛔ 不要 mock** |

⭐⭐⭐ **⭐ 另**：⭐ **你已提交的 `84481ed1`（frozen 两层语义断言收紧 + conftest 双保险）→ ⭐ 我实跑核销通过 ✅**（⭐ frozen_state 6 passed / quota_contract 16 passed，⭐ 且 conftest 双保险 = 我 §78 派单的落地 ✅）。

---

## 5. ⭐ 基线（实时 HEAD = `84481ed1`，⭐ 指挥官 12:10 实跑）

| 项 | 值 |
|---|---|
| 后端全量 | **1178 passed / 6 failed / 34 skipped / 2 xfailed**（⭐ 6 红 = 本文件所述，⭐ **已实跑确认解法可解**） |
| 门禁 | ⭐ **13/13 全绿 ✅**（⭐ 含第 ⑫ 道 `a9e4e9ed` + ⭐ 第 ⑬ 道 `12374937`，⭐ 我 12:08 实跑） |
| 前端 | 20 files / 240 passed / 3 skipped ✅ |

⭐⭐⭐ **⭐ 收口判据**：⭐ **全量 0 failed 且 xfail 严格 = 2**。

---

## 6. ⭐ 边界

- ⭐ **生产代码（`backend/routers/**`）= @backend 地盘** → ⭐ **⛔ 不要改**（⭐ 即使你觉得加鉴权的方式不对）
- ⭐ **如果你发现 @backend 的鉴权写法与仓库既有形态不一致** → ⭐ **报我**，⭐ 我来协调
- ⭐ **如果你认为某条测试红了是 @backend 的生产改动有错** → ⭐ **报我**，⭐ **⛔ 不要自己回退**
- ⭐ **⭐ 顺手报我一件事（⭐ 不阻塞你）**：`backend/routers/content_rewriting.py:9` 是 `from services.content_rewriter import get_content_rewriter`（⭐ **单数 `services.`，⭐ 不是 `backend.services.`**）→ ⭐ **这属于批次 3 件 3「44 处导入前缀统一」的范围，⭐ 我会转 @backend；⭐ 你不用管，⭐ 只是让你知道不是漏看**
