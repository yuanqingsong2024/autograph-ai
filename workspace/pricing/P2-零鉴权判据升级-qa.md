# P2-零鉴权判据升级（@qa 核实报告）

> QA 2026-10-29 08:30 CST。仓库：`/Volumes/software/new-code/autograph-pricing`
> 发件时 HEAD：`405bf151`（快照 08:29）
> 派单：@orchestrator §198 / §198.1（取数时刻 05:05，⭐ 本文档全部数字为**当场实跑**）
> 产出路径按 §198 六指定：`workspace/pricing/P2-零鉴权判据升级-qa.md`

## 0. 一句话

§198/§198.1 的 12 条静态漏报，**当前 HEAD 已清零 11 条**（@backend 施工领先编排方
快照）；第 6 项（require_admin 端到端用例）**已在链**（test_auth.py C1 + test_admin_auth.py）。
两个新探针（probe_fake_deps / probe_anon_reachability）**可直接跑**且实跑基线健康。
唯一未闭合：`templates/list` 属 §198.1 第 3 类（optional GET 读豁免）—— @pm 裁定中。

## 1. 两个可抄探针（编排方已落，当场实跑，不重写）

### ① scripts/probe_fake_deps.py（AST 口径）
```
FAKE_DEPS = 0          ← 编排方快照基线 1（gsc_auth.py:58 假依赖）已过期
FAKE_PROTECTED_ROUTES = 0  ← @backend §230 读-G 已删除假依赖（:103 注释为证）
```

### ② scripts/probe_anon_reachability.py（运行时行为口径，只探 GET/HEAD）
```
ANON_REACHABLE_NON_WHITELIST = 0   ← 白名单外匿名可达 = 0（真·安全待处置候选集）
GUARD_DEP_VIOLATION = 0            ← 结构性守卫依赖判据（决策 51 裁 1）✅
C1_GUARD_CRASH = 0                 ← 守卫崩溃（真·安全缺陷）=== 0（决策 50 裁 1）✅
COVERAGE_GAINED = 0
```

## 2. ⭐ 12 条静态漏报 · 当前 HEAD 逐条状态

### 已修复 11 条（@backend 施工领先编排方快照）

| 路径 | §198 根因 | 当前实测依赖 | 状态 |
|---|---|---|---|
| /api/v1/cost-stats/summary | 弱依赖+GET 豁免 | get_current_user | ✅ 强鉴权 |
| /api/v1/cost-stats/trend | 同上 | get_current_user | ✅ |
| /api/v1/cost-stats/report | 同上 | get_current_user | ✅ |
| /api/v1/cost-stats/alerts | 同上 | get_current_user | ✅ |
| /api/v1/cost-stats/cost-analysis | 同上 | get_current_user | ✅ |
| /api/v1/cost-stats/token-summary | 同上 | get_current_user | ✅ |
| /api/v1/ai/usage/statistics | optional 直接依赖 | get_current_user | ✅（决策 48 读-E 强制）|
| /api/v1/gsc/connect | 假依赖 | get_current_user | ✅（§230 读-G）|
| /api/v1/gsc/sites | 假依赖 | get_current_user | ✅ |
| /api/v1/gsc/status | 假依赖 | get_current_user | ✅ |
| /api/v1/content-optimization/admin/users | require_admin 失效 | require_admin → 匿名 401 ✅ | ✅（a7bba215 移出类体）|

### ⭐ 未闭合 1 条（§198.1 第 3 类，@pm 裁定中）

| 路径 | 当前依赖 | 匿名实测 | 判定 |
|---|---|---|---|
| /api/v1/templates/list | get_current_user_optional | **200（可达）** | §198.1 第 3 类：optional GET 读豁免 ⇒ 匿名可读「用户 1/公开目录」⇒ ⛔ 待 @pm 裁定是否按「数据私有性」收紧豁免规则 |

## 3. 第 6 项：require_admin 端到端用例（走 TestClient）—— 已在链

- `backend/tests/unit/test_auth.py:346-353`：C1 端到端回归（§198/§199）——
  「匿名 401 / 普通 403 / admin 200（⛔ 非 500）」走 TestClient 打最小端点；
  :355 注释明写「旧单测直接 await require_admin(dict) 绕过依赖解析 → 未发现」。
- `backend/tests/unit/test_admin_auth.py`：/api/v1/admin/users 真实端点 3 态。
- 断言 HTTP 状态码（非只断言抛 HTTPException）✅
- 实跑：test_auth.py 26 passed / test_admin_auth.py 3 passed ✅
- 变异证明（先红后绿）：@backend a7bba215「require_admin coroutine 修复（移出类体）」
  + §228「TestRequireAdminE2E 追加依赖对象身份断言（判据 A）」——修复前 500、修复后
  401/403/200，用例有鉴别力 ✅

## 4. 门禁第 7 道形态（⛔ T2 暂缓）

- 当前：`gate_zero_auth_regression()` = `--baseline` 相对判据（:281）；
  基线已刷新为运行时口径 **560/548/12/0/81**（非假基线 535/6）⇒ 相对判据有牙齿 ✅
- ⛔ 绝对数断言（白名单外待处置 = 0）按编排方 T1/T2 时序**暂缓**：@backend 施工中，
  中途上线每批都红（决策 19 原意「别让门禁习惯性红」）；施工完 + @pm 裁完第 3 类
  后再升级。

## 5. 白名单（12 条运行时路径，PM 决策 42 裁 3 已含 gsc_callback）

```
/api/health                    根健康检查
/api/v1/auth/*                 认证端点（login/register/logout/verify-token/health）
/api/v1/billing/*              /plans 定价 + webhook
/api/v1/share/public/*         公开分享（token 即凭证）
/api/v1/gsc/callback           OAuth 浏览器回调（§230：身份来自 state，设计上必须公开）
```

## 6. 全量（HEAD=405bf151，2026-10-29 08:29 实跑）

```
全量：1323 passed / 0 failed / 34 skipped / 2 xfailed（FULL_EXIT=0，49.14s）
FAST_EXIT=0（14 道）｜GATE10_EXIT=0｜BASELINE_EXIT=0
探针：FAKE_DEPS=0 / ANON 白名单外 0 / GUARD_DEP_VIOLATION=0 / C1=0
```

## 7. @backend 在途与 @pm 待裁（非本单）

- @pm：templates/list 第 3 类豁免规则（按数据私有性划分，⛔ 不能按 HTTP 方法一刀切）
- @backend：@pm 裁定落地 + 其余 0 鉴权收尾施工
- @frontend：gsc.ts withCredentials（§233 已核销）

## 8. 纪律遵守

- 只读探针/测试，⛔ 未改 backend/routers/、backend/services/ 任何文件
- ⛔ 未改既有 13 道门禁判据；⑬a 独立新增（已在链 e403ecb1）
- ⛔ 未提交他人在途文件（gsc.ts / §233 回执文档为 @frontend）
- 未 merge / push / alembic / 生产库

---

# 追加 · §201.2 / §205 / §201.3 门禁第 7 道升级（@qa，2026-10-29 11:05 CST）

> 本次追加全部数字为当场实跑（当前 HEAD，取数 11:00 CST）。

## A. 门禁第 7 道：静态写 + 运行时 GET 双口径集合判据（已落地）

`scripts/p1a_stage_gate.py::gate_zero_auth_regression` 从「scan --baseline 相对判据」
升级为「静态 + 运行时双口径集合判据」，输出每个计数均带判据名（§205 要求 ⑦）：

```
STATIC_PENDING(probe_zero_auth_runtime→scan_zero_auth_routes) = 0
RUNTIME_OUTSIDE(probe_anon_reachability) = 0  (2xx=0, 500=0, business=0)   ← 三档
INTERSECTION = 0
UNION = 0
RUNTIME_WHITELISTED(probe_anon_reachability) = 6
C1_GUARD_CRASH(probe_anon_reachability) = 0
GUARD_DEP_VIOLATION(probe_anon_reachability) = 0
```

断言类别（§201.3 要求 ⑨，逐条标注）：
- **A 恒等式**：`INTERSECTION == 0` —— 静态写方法集合 ∩ 运行时 GET 集合 = ∅，
  恒为 0，不随施工变（探针方法维度不相交的结构性事实）；非 0 = 口径漂移，阻断。
- **B 单调上界/收敛目标**：`STATIC_PENDING`、`RUNTIME_OUTSIDE`、`UNION` 及三档
  —— 当前归 0，0 是本次刷新后的上界；任何新增数字突破上界即阻断。
  ⛔ 不硬编码旧快照 12/18/30（施工只减不增，硬编码会假红）。
- **C 独立 C1 线**：`RUNTIME_500`（守卫崩溃）单列三档、单列变量，
  不与匿名读混算；`C1_GUARD_CRASH == 0`、`GUARD_DEP_VIOLATION == 0` 单独阻断。
  （C1 修法是【修依赖装配】，不是【加鉴权】，混报会走错修法。）

§205 要求 ⑧ 回答：门禁**已不再断言扫描器口径 `zero_auth = 6`**。
判定唯一依据 = 双口径集合（STATIC_PENDING / RUNTIME_OUTSIDE / UNION / C1）；
扫描器 6 条的「裸奔哨兵」价值已由 `STATIC_PENDING` 集合判据覆盖（任何把
鉴权依赖整个删掉的改动 ⇒ 扫描器报非白名单 zero_detail ⇒ STATIC_PENDING 突破上界 ⇒ 红）。

## B. 变异 A/B/C 鉴别力（§201.2/§201.3 要求，隔离副本法，全部当场实跑）

副本配方：`git archive HEAD | tar -x` + 拷 pricing.json + 清 __pycache__/*.pyc +
被测脚本（scan / probe_anon / probe_zero_auth_runtime / stage_gate）**从工作区拷贝**
（带新判据；副本 backend 用 HEAD 干净版）。变异打最终装配点，锚点 `assert old in src` 先验证。

| 变异 | 打点 | 门禁 REAL_EXIT | 判据 | 说明 |
|---|---|---|---|---|
| 正向（干净副本）| — | 0（绿）| A/B/C 全过 | 阳性对照 |
| A：删 Depends(get_current_user) | `usage_and_cost.py::get_cost_summary` GET | **1（红）** | STATIC_PENDING=1 | 删依赖 ⇒ 扫描器报非白名单 |
| B：写操作换 optional | `config_modules/ai.py::save_ai_models` POST | **1（红）** | STATIC_PENDING=2 | §195 写+optional 不算鉴权 |
| C：GET 路由换 optional | `usage_and_cost.py::get_cost_summary` GET | **1（红）** | STATIC_PENDING=1 + INTERSECTION=1 | ⭐ 旧门禁在 C 上绿（静态豁免 GET），
  新门禁靠**运行时探针/私有数据清单判据**红（§201.3 要求 ⑩：C 必须用运行时判据）|

（注：变异副本的 C1_GUARD_CRASH=3 来自副本 DB 缺失 ⇒ 500 假可达，与正向 0 对比
即为副本环境差异，不计入变异鉴别力；变异红因 STATIC_PENDING/INTERSECTION 突破，
非 C1 值。）

## C. 白名单（13 条 → 12 条运行时路径）＋ 数据性质字段（决策 43 Q-a / 44 / 45）

- scan 白名单 `PUBLIC_PATHS` 升级为 `dict[path, {reason, data_kind, registered_commit}]`
  （决策 45 Q-f **4 字段齐全**：路径 / 数据性质 / 公开理由 / 登记 commit）。
- 新增 `/api/v1/templates/list`（② 公开目录，PM 决策 43 Q-b）与
  `/api/v1/gsc/callback`（① OAuth 回调）；其余 10 条补标数据性质。
- 新增 `PRIVATE_DATA_PATHS`（7 条 B5 终版）：用户私有数据端点即使 GET 豁免也
  必须强鉴权 —— 这是 §198.1 第 3 类漏检的判据修复（命中私有清单且无强依赖 ⇒ 报待处置）。
- 白名单按**运行时路径**登记 12 条（路由级 13：auth verify-token 的 GET+POST 双方法
  在路由级算两条，编排方 §200 口径 auth 6 即含此）；`RUNTIME_WHITELISTED=6` =
  运行时探针可见的 GET 白名单条数（13 − 7 写方法/非 GET = 6，非矛盾，
  是探针只探 GET 的必然结果，§201.3 四）。

## D. 运行时探针三档输出（§201.2 要求 ②）

`scripts/probe_anon_reachability.py` 增加三档（白名单外）：
```
ANON_READ_2XX    = 0   （越权读，修法：加鉴权）
ANON_GUARD_500   = 0   （守卫崩溃，修法：修依赖装配）
ANON_IN_BUSINESS = 0   （400/422 进业务）
```
三档同时写入 JSON（`anon_read_2xx_count` / `anon_guard_500_count` / `anon_in_business_count`）
供门禁读取（§201.2 要求 ③：白名单接入运行时探针 + RUNTIME_WHITELISTED）。

## E. 全量（当前 HEAD，11:00 CST）

```
全量：1329 passed / 0 failed / 34 skipped / 2 xfailed（51.65s）
FAST_EXIT=0（14 道，含新第 7 道）｜判据回归 26 passed
```

## F. 纪律

- ⛔ 未改 backend/**（@backend 领地）；仅改 scripts/（scan / probe_anon / stage_gate）
- ⛔ 未提交他人在途（gsc_auth.py 工作区改动、§233 回执文档为 @frontend）
- 变异副本只在 /tmp，已清理；工作区 git diff 仅含上述 3 个 scripts 文件
- 未 merge / push / alembic / 生产库

---

# 追加二 · §211/§213 判据精化（@qa，2026-10-29 12:45 CST）

## A. C1 守卫崩溃单列（§213 判据级精化）

`scripts/probe_anon_reachability.py::classify_500` 增加 coroutine 正向判据：
```python
def classify_500(text, keywords):
    low = (text or "").lower()
    if "coroutine" in low and "has no attribute" in low:
        return "C1_GUARD_CRASH"       # ⭐ §213：coroutine 未 await = 判据级 C1 信号
    for kw in keywords:
        if kw.lower() in low:
            return "C2_BENIGN"
    return "C1_GUARD_CRASH"           # 默认保守：宁可假红不可假绿
```
验证（5 用例）：coroutine 崩溃 → C1 ✅｜coroutine+配置词 → 仍 C1 ✅｜纯配置词 → C2 ✅
｜未知文案 → C1（保守）✅

门禁相应：`runtime_pairs` 过滤 `C2_BENIGN`（环境缺配置不钉死计数）；
C1 独立计数阻断；关键路由单条断言 `AI_PROVIDERS_ANON_401`（覆盖带参路由缺口）。

## B. 串号端到端回归（决策 49 裁 1，独立文件）

`backend/tests/unit/test_gsc_user_scoping.py`（新文件，避免与 @backend A 层在途交织）：
- 真实断言：A(7) /sites /status 拿 A 的站点；B(8) 必须拿 B 的（⛔ 不得出现 A 的站点）
- mock 仅替代 `get_gsc_client_safe`（Google 网络客户端）；路由/身份/依赖全真实
- 变异验证：全局共享客户端 ⇒ **红**；还原 ⇒ 绿（有鉴别力）

## C. 串号结构探针（§209/§201.5）

`scripts/probe_gsc_cred_user_scoped.py`（新文件，AST 剥离注释）：
- 路由层无参全局凭据调用（get_gsc_client()/get_default_gsc_client()/init_gsc_client()）
  ⇒ GSC_CRED_USER_SCOPED 违规
- 正向 EXIT=0；变异（:285 改回无参）EXIT=1 ⇒ 有鉴别力
- 门禁第 7 道接入：`GSC_CRED_USER_SCOPED(probe_gsc_cred_user_scoped)` 恒等式 == 0

## D. 门禁前置说明（§211 写进门禁文件）

① 运行时可达数依赖 DB 状态 ⇒ 门禁必须跑在【状态确定的 DB】上
（fresh/seeded/fixed fixture）⇒ 聚合断言只能作单调上界，禁写等式。
② 「白名单外可达」只覆盖路径无参数路由 ⇒ 带参路由必须【单条断言】
（AI_PROVIDERS_ANON_401），别只靠聚合数。

## E. 本次实跑（HEAD=b11cce25，2026-10-29 12:40）

```
FAST_EXIT=0（14 道）
路由鉴权覆盖：STATIC_PENDING=0; RUNTIME_OUTSIDE=0 (2xx=0,500=0,business=0);
  INTERSECTION=0; UNION=0; RUNTIME_WHITELISTED=6; C1=0; GUARD_DEP=0;
  GSC_CRED_USER_SCOPED=0; AI_PROVIDERS_ANON_401=True
```