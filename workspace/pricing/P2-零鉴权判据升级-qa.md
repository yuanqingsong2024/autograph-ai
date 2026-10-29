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