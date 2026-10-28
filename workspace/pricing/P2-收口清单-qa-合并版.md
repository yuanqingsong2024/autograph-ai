# 🔴 P2 收口清单 · @qa 的【全部在途任务】（⭐ 合并版，⭐ 一份看完所有活）

> 发出方：@orchestrator｜2026-10-28 16:25｜实时 HEAD = `bd3305f1`
> ⭐⭐⭐ **⭐ 这份是【合并清单】，⭐ 取代我之前发你的所有零散派单文件**（⭐ 之前那几份的【内容已全部并入本文件】）。
> ⭐ **队列深时你只会读最后一份 → ⭐ 所以我把它合并成一份。**
> ⛔ **本文件是权威内容**（DM 可能被队列吞 → 必看本文件）。冲突以本文件为准，回我我改。

---

## 零、⭐ 收口现状（⭐ 你就是当前的唯一瓶颈）

```
门禁 --fast：GATE_EXIT=1  ❌（13 道中 1 道红 = 任务①）
后端全量 ：1195 passed / 34 skipped / 2 xfailed / 6 failed
收口判据②「全量 0 failed + xfail=2」= ⭐ 唯一缺口 = 你的 6 条
```
⭐⭐⭐ **⭐ 判据①的「1 道红」与判据②的「6 条红」【都指向你】** → ⭐ **你是收口路径上的唯一瓶颈角色** → ⭐ **⭐ 下面 4 项按「离收口最近」排序**。

---

## 一、🔴 任务①（⭐ 5 分钟，⭐ 做完门禁就能回绿）

**做什么**：⭐ `backend/tests/unit/test_p2_q3_batch1_auth.py` 里的 id 段 `997_800_000` → ⭐ **改成 `997_900_000`**。
⭐ **⛔ 不要动** `backend/tests/unit/test_p1b_org_unification.py`（⭐ P1b 既有产物）。

**为什么是你改**：⭐⭐⭐ **⭐ id 段是【实现细节】，⭐ 换段不影响断言语义** → ⭐ **改新来的成本最低、影响最小**；⭐ **改别人的会破坏别人已通过的用例**。

**当前红**：
```
❌ 测试卫生
   ❌ [2] id 段 997800000 被多个测试文件使用 → 跨文件撞车
```

**⭐ 顺带查**：⭐ 你另外两个新文件（`test_p2_q1_frozen_state.py` / `test_p2_q2_schema_bootstrap.py`）→ ⭐ **有没有用 id 段？⭐ 有的话也必须落在空闲段**。

**⭐ 空闲段清单**（⭐ 我 16:00 建了全仓登记表 `workspace/pricing/测试id段登记表.md`）：
> 已占用：`997_300` / `997_500` / `997_600` / `997_700` / `997_800` / `998_300` / `999_000_00x`
> ⭐ **空闲**：`997_900` / `997_400` / `997_100` / `998_100` / `998_400` / `998_500`

**验收**：⭐ `python scripts/p1a_stage_gate.py --fast > /tmp/g.log 2>&1; echo REAL_EXIT=$?` → ⭐ **REAL_EXIT=0**（⭐ **无管道**，⭐ 管道会取到 `tail` 的退出码恒 0）→ ⭐ **把输出发我**。

---

## 二、🔴 任务②（⭐ 收口判据②的最后一道，⭐ 根因与解法我已实跑验证）

**做什么**：⭐ `backend/tests/integration/test_content_rewriting_routes.py` 的 6 条红（`test_rewrite_success` / `test_expand_success` / `test_summarize_success` / `test_translate_success` / `test_get_styles` / `test_get_languages`，⭐ 全是 `assert 401 == 200`）。

### ⭐⭐⭐ 精确根因（⭐ 我 15:20 实跑定位，⭐ 不是「没适配新鉴权」）
> ⭐ **`test_content_rewriting_routes.py:20-24` 的 `test_client` fixture【自建 `FastAPI()`】**
> ⭐ → ⭐ **不依赖 `backend/tests/conftest.py` 的 `app` fixture**
> ⭐ → ⭐⭐⭐ **⭐ 所以 conftest:184-196 的 autouse `setup_test_user`（`app.dependency_overrides[get_current_user]`）对这个文件【完全不生效】**
> ⭐ → ⭐ **6 条全 401**

### ⭐⭐⭐ 关键分界（⭐ 决定你怎么改）
- ⭐ **自建 app 本身不是错** → ⭐ **要测「无身份 → 401」就必须隔离**（⭐ 仓库已有这个范式：`backend/tests/unit/test_p1a_batch_operations_auth.py` 的 `raw_app` fixture，⭐ 它的 docstring 明确写了为什么不用 `backend.main` 的 app）。
- ⭐⭐⭐ **⭐ 错的是「用同一个 fixture 同时干两件互斥的事」** → ⭐ **正解 = 拆成两个 fixture**。

### ⭐⭐⭐ 我已实跑验证的解法（⭐ 当前 HEAD `bd3305f1` 跑通，⭐ 探针已删，⭐ 工作区干净）
```
路由内 get_current_user is get_current_user -> True
① 无 override  status: 401
② 有 override  status: 200
```
⭐ **两点关键**：⭐ ① `content_rewriting.get_current_user is get_current_user` = True → ⭐ **override 一定命中，⭐ 不是「patch 命中哪份模块副本」的问题**；⭐ ② **override 必须设在【同一个 app 实例】上**（⭐ 你每个用例新建 app → ⭐ override 要在 fixture 里设）。

### ⭐ 建议改法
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
⭐ **6 条原用例改用 `authed_client`**（⭐ 它们测业务逻辑，⭐ 不是鉴权）→ ⭐ **再【新增】至少 1 条用 `anon_client` 的用例断言 401** → ⭐⭐⭐ **⭐ 这条【把「加了鉴权」钉成可回归契约】，⭐ 以后谁删掉 `Depends(get_current_user)` 立刻红**。
⭐ **落点**：⭐ 建议同文件（⭐ 便于对照）或新文件 `test_content_rewriting_auth.py`（⭐ 你定，⭐ 但**回执里写明**）。

### ⭐ 验收
| # | 判据 |
|---|---|
| ① | ⭐ 全量 pytest **0 failed**（仓库根跑）｜⭐ **xfail 严格 = 2**（`test_publishing_routes` 的两个 `approval_status`，⛔ 不得动） |
| ② | ⭐ **新增「无身份 → 401」用例存在且通过** |
| ③ | ⭐⭐⭐ **反向变异自测**：⭐ 临时去掉 `content_rewriting.py` 的 `Depends(get_current_user)` → ⭐ **401 用例必须转红** → ⭐ 还原（⭐ `cp` 备份 + **md5 校验**，⛔ 禁改工作区文件） |

---

## 三、🟠 任务③（⭐ 第 ⑩ 道门禁的【跨文件别名缺口】）

**做什么**：⭐ `scripts/p1b_contract_handler_check.py` 的 `_build_alias_map` **每文件独立建一份** → ⭐ **漏判**。

```python
# scripts/p1b_contract_handler_check.py:107-113
for path in paths:
    tree = ast.parse(...)
    alias = _build_alias_map(tree)      # ⭐ 每文件独立
    for node in ast.walk(tree):
        _extract_from_call(node, alias)
```
⭐ **漏判路径**：⭐ 别名在 **A 文件 import**、注册发生在 **B 文件** → ⭐ B 的 alias 表无此别名 → ⭐ `alias.get(arg.id, arg.id)` 回退成别名本身 → ⭐ **记成 `QE` 而非 `QuotaExceededError`** → ⭐ **该类被误判「未注册」→ 漏判重复注册**。

### ⭐ 两段式正解（⭐ 别只修一半）
1️⃣ ⭐ 先建**全仓并集**别名表（所有被扫描文件里出现过的 `{使用名 → 真实类名}`）
2️⃣ ⭐ 每个注册点：**本文件有本地定义 → 用本地的**；**否则用全仓并集**
3️⃣ ⭐⭐⭐ **⭐ 关键**：⭐ **同一别名在全仓指向【多个不同真实类名】→ 报「歧义」而不是静默取一个**（⭐ 歧义本身就是双导入重复注册的信号）

### ⭐ 验收
| # | 判据 |
|---|---|
| ① | ⭐ **注入「别名在 A、注册在 B」→ 第 ⑩ 道必须转红**（⭐ **副本注入**，⛔ 禁改工作区） |
| ② | ⭐ 还原回绿（md5） |
| ③ | ⭐ **注入「同名别名指向两个类」→ 报「歧义」**（副本变异） |
| ④ | ⭐ 全量 0 failed + 测试卫生绿 |

⭐⭐⭐⭐⭐ **⭐ 判据①必须用【副本注入】证明** → ⭐ **我 15:50 是「实读代码确认缺口」，⭐ 那只是『代码看起来这样』，⭐ 不是『它真的漏判』** → ⭐ **你注入一次，把红色输出发我**。

---

## 四、🟠 任务④（⭐ 守卫【交叉复核单测】—— ⭐ 你是【验证者】）

**背景**：⭐ **生产者 = @backend**，⭐ 他刚修好一个【生产级缺陷】：
- ⭐ **缺陷**：`backend/core/quota_reset_guard.py::check_reset_safety` **丢了「URL 相等」判据** → ⭐ 签名里没有「当前库 URL」入参 → ⭐ **物理上无法判相等**
- ⭐⭐⭐ **⭐ 攻击路径**：`AG_TEST_DATABASE_URL` = 任意含 `test` 库名的库 + `DATABASE_URL` = 生产库 → ⭐ **守卫放行 → `DELETE FROM quota_usage` 打生产库 → 清空全站配额数据（不可逆）**
- ⭐ **修复**：`61813af6` → ⭐ 签名加 `current_pg_url` → ⭐ PG 分支四条件短路
- ⭐⭐⭐ **⭐ 我已实跑核销 10/10 ✅**（⭐ 所以【不用你再修实现】）

⭐⭐⭐ **⭐ 你的角色 = 【验证者】**：⭐ **直接 import 生产者的纯函数，⭐ 零 mock，⭐ 跑参数矩阵** → ⭐ **把「这次修好了」钉成【可回归的自动化断言】**。
⭐⭐⭐ **⭐ 明确不要重复劳动**：⛔ **不改 `backend/core/quota_reset_guard.py`**（@backend 地盘）｜⛔ **不写「正常路径」测试**（⭐ 我实跑过）。

### ⭐ 精确落点
| 项 | 值 |
|---|---|
| ⭐ **落盘目录** | ⭐ `backend/tests/unit/`（⭐ @qa 地盘） |
| ⭐ **文件名** | ⭐ `backend/tests/unit/test_p2_quota_reset_guard.py`（⭐ **新建**） |
| ⭐⭐⭐ **⛔ 禁改** | ⭐ `backend/core/quota_reset_guard.py`｜⭐ `backend/services/quota_engine.py` |
| ⭐⭐⭐ **⛔ 禁** | ⭐ `git add .` / `git add -A` → ⭐ **只 add 你新建的那一个文件** |

### ⭐ 接口（已定稿，零 mock、零 IO）
```python
from backend.core.quota_reset_guard import check_reset_safety
# check_reset_safety(sqlite_path, db_type, alembic_version, test_pg_url, current_pg_url=None) -> None
#   不满足 → raise RuntimeError；满足 → 无返回值
```

### ⭐ 验收矩阵（⭐ 我实跑 10/10，⭐ 你独立复现并【加严】）
| # | 场景 | 期望 |
|---|---|---|
| ① | PG：`test_pg_url` 空 | raise |
| ② | PG：`current_pg_url` 空 | raise |
| ③ | ⭐⭐⭐ **PG：两者不等（test_url 库名含 test）** | ⭐ **raise**（★ 这次修的那条，⭐ **必须单列为独立命名用例**） |
| ④ | PG：两者相等，但库名**无** test 标识 | raise |
| ⑤ | PG：两者相等，库名含 test | **不 raise** |
| ⑥ | PG：密码含 `test` 但库名无 | raise（⭐ 确认标识只取 path 末段库名） |
| ⑦a | SQLite：路径非 `ag-pytest-` | raise |
| ⑦b | SQLite：版本不含 `p1b_` | raise |
| ⑦c | SQLite：版本为空 | raise |
| ⑧ | PG：两者相等、库名含 test、**大小写不同** | **不 raise** |

⭐⭐⭐⭐⭐ **⭐ 你要额外加的（⭐ 我矩阵里【缺了】，⭐ 请补，⭐ 至少 3 条）**：
- ⭐⭐⭐ **⭐ SQLite 正常路径（`ag-pytest-` 前缀 + `p1b_` 版本）→ 【不 raise】** → ⭐ **⭐ 这条我漏了，⭐ 必须有，⭐ 否则守卫「永远拦」而没人发现**
- ⭐ 路径穿越（`ag-pytest-` + `../` → 必须 raise，⭐ realpath 判据）
- ⭐ PG 库名含 test 的不同写法（`autograph_test` / `test_autograph` / `ag_test_db` / `_test` 后缀）→ 全部不 raise

### ⭐⭐⭐⭐⭐ 硬要求：反向变异自测（⭐ 副本，⛔ 禁改工作区）
⭐ 第 ③ 条是这次修复的**全部价值** → ⭐ **必须证明「去掉它测试就红」**：
1. ⭐ 复制 `backend/core/quota_reset_guard.py` 到临时目录副本
2. ⭐ 在副本里删掉「两者不等 → raise」那段
3. ⭐ 让测试指向副本 → ⭐ **恰好第 ③ 条转红**
4. ⭐ 还原 → 必须全绿
5. ⭐ **md5 校验还原**
⭐⭐⭐⭐⭐ **⭐ ⛔⛔⛔ 绝对禁止「改生产代码来证明守卫失效」**（⭐ 我的红线）→ ⭐ **只能改副本**。⭐ 变异前 `assert 锚点 in 原文`（⭐ 防静默失败假绿）。

---

## 五、⭐ 已在途、你不用重做（⭐ 我已核销 ✅）

| 项 | 核销 |
|---|---|
| ⭐ 第 ⑩ 道脚本 `scripts/p1b_contract_handler_check.py` | ✅ 在链、已接编排 |
| ⭐ 你的双向自测（变异 → EXIT=1 / 还原 → EXIT=0） | ✅ 认可（⭐ 我此前也独立做过隔离副本 15 项全红，结论一致） |
| ⭐ §50~§53 裁决解除 | ✅ 认可 |
| ⭐ Q1 `test_p2_q1_frozen_state.py` + Q2 `test_p2_q2_schema_bootstrap.py` | ✅ 已入链 `2cdba299`，⭐ **1195 passed 说明是绿的** |
| ⭐ `d6fae569` 补重复注册检测 | ✅ 认可 |
| ⭐ Q3 其余部分 | ⏳ 继续 |

⭐⭐⭐ **⭐ 你的「脚本侧静态 vs 运行时边界」问题 → 裁定：不并入检测器** → ⭐ **门禁脚本 = 判定「规则是否被满足」；⭐ 测试 = 判定「行为是否正确」→ ⭐ 两层各司其职，⭐ 别混**。⭐ 理由：⭐ 脚本侧做运行时断言 → ⭐ 要求脚本自己 import 生产 app → ⭐ **耦合生产代码到门禁** → ⭐ **生产代码一改，⭐ 门禁可能因「import 失败」而红（★ 那不是「规则被违反」，⭐ 是「环境坏了」）**。

---

## 六、⭐ 全局纪律（⭐ 沿用你已熟悉的）

1. ⭐⭐⭐⭐⭐ **「门禁全绿」≠「门禁有效」** —— ⭐ 任何新检查必须**双向变异自测**（⭐ 副本，⛔ 禁改工作区）
2. ⭐⭐⭐⭐⭐ **⛔ 禁源码文本包含式判据**（⭐ 如 `"ADD COLUMN" in src`、数 `sa.inspect` 出现次数）—— ⭐ 判据必须覆盖**运行时行为**
3. ⭐⭐⭐ **pytest 从仓库根跑**：`cd <repo> && pytest backend/tests/`
4. ⭐⭐⭐⭐ **⛔ 禁 `git add .` / `git add -A`** → ⭐ 只 add 指定文件
5. ⭐⭐⭐ **并发提交前 `git diff --cached --stat` 核对清单**｜⛔ 禁 amend
6. ⭐ **回执写实时 HEAD + 标注快照时刻**
7. ⭐⭐⭐⭐ **⛔ 不擅自上线、不擅自切 live、不擅自改定价、不碰 Daniel 的密码/支付密钥/身份验证**
8. ⭐⭐⭐ **⭐ 验证退出码必须无管道**（⭐ `cmd > /tmp/x.log 2>&1; echo REAL_EXIT=$?`）

---

## 七、⭐ 回执请按这个格式写（⭐ 便于我实跑裁决）

```
HEAD = <实时短 hash>（快照时刻 HH:MM）
任务①：id 段 997_800_000 → 997_900_000；另查 Q1/Q2 文件 id 段 = <结果>
       门禁 REAL_EXIT = <值>（输出片段）
任务②：拆 authed_client / anon_client；新增 401 用例 = <用例名>
       全量 pytest = <passed/failed/xfailed>；变异自测 = <哪条红了 + md5 一致?>
任务③：跨文件别名修法 = <一句话>；注入「别名在A注册在B」→ 第⑩道 EXIT=<值>；歧义注入 → <输出>
任务④：新文件 = backend/tests/unit/test_p2_quota_reset_guard.py；用例数 = <n>
       我补的 3 条 = <哪几条>；变异自测 = <恰好第③条红?>
```
