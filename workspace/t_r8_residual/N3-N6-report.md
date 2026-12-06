# N3+N6 · 设置页「加载供应商失败」与仪表盘「加载成本数据失败」误报闪现 — 修复报告

> 任务：t_887b3627　分支：`wt/t_887b3627`　日期：2026-12-06
> 结论：**已修复并验证**。两处误报消除，401 与真故障可区分，卸载竞态不误报，全量回归与 typecheck 全绿。

---

## 一、闪现的完整触发链

### N3 · 设置页
```
Settings/index.vue onMounted
  → loadOverviewData()
  → useAIProviders().fetchProviders()            // useAIProviders.ts:107
  → request('/api/v1/ai/providers')              // useAIProviders.ts:82
  → fetch(...)；后端判 401「请先登录」
  → request 在 !resp.ok 时 throw new Error(message)   // ⛔ 丢失 HTTP 状态码
  → catch(e) { ElMessage.error(`加载供应商失败: ${e.message}`) }  // ⛔ 无条件弹
```
**根因（两层）**：
1. **状态码丢失**：`request` 只把 `json.message` 包进 `Error`，401（认证未就绪）与 500（真故障）在前端不可区分。
2. **无条件弹窗**：catch 里不分类直接 `ElMessage.error`，把「路由进入首帘认证态尚未就绪」的 401 当成加载失败弹出 → 闪现后 token 就绪、重试成功，toast 消失。

### N6 · 仪表盘成本数据
```
CostMonitor onMounted → loadCostData()           // CostMonitor.vue:344
  → api.cost.getSummary()/getTrend()/getAlerts()
  → 三种误报源任一命中：
     a) 认证态未就绪 ⇒ 401
     b) 组件已卸载（用户快速切页）后请求才返回 ⇒ 竞态
     c) 真 500/网络断
  → catch(error) { log.error(...); ElMessage.error("加载成本数据失败") }  // ⛔ 无条件弹
```
**根因**：a/b/c 三类一律弹同一句「加载成本数据失败」，没有「静默降级 vs 真错误」的区分。

---

## 二、修复方案（401 与真故障的区分）

复用项目已有的认证过期工具 `@/utils/auth-expiry`（commit `b4ccafbd` 引入，A4 口径），它提供：
- `isUnauthenticatedError(e)` / `isSessionExpiredError(e)`：按 `error.__authNotAuthenticated` / `error.__authSessionExpired` 标记识别。
- `decideUnauthorized401({ requestHadToken })`：**区分「本来就没登录」vs「token 失效」**——无 token 的 401 = 认证未就绪（静默），带 token 的 401 = 会话过期（给横幅）。
- `markSessionExpired()`：写登录页常驻横幅（非 5 秒 toast，A4 要求）。

### N3 改动（`useAIProviders.ts`）
1. **补回状态码**：`request` 在 `!resp.ok` 时把 `resp.status` 挂到 `err.status`，下游可判定 401/500。
2. **分类 catch**：
   - `status === 401` ⇒ `decideUnauthorized401({ requestHadToken: Boolean(localStorage.getItem('token')) })`；
     - `session_expired` ⇒ `markSessionExpired()`（常驻横幅，**不重复弹 toast**）；
     - `not_authenticated` ⇒ 仅 `log.error`（首帘认证未就绪，静默）。
   - 非 401 且未卸载 ⇒ `ElMessage.error`（真故障，**不静默吞**）。
   - 已卸载 ⇒ 仅 `log.error`（竞态误报静默）。
3. **卸载守卫**：`setup` 同步阶段 `getCurrentScope()` + `onScopeDispose(() => isDisposed = true)`。

### N6 改动（`CostMonitor.vue`）
1. **补 import**：`onScopeDispose` + `isUnauthenticatedError`/`isSessionExpiredError`/`markSessionExpired`（前次尝试漏补，已在本次修复）。
2. **卸载守卫**：`onScopeDispose(() => isDisposed = true)`。
3. **分类 catch**：401（认证未就绪/会话过期）⇒ 仅 `log.error`（会话过期再 `markSessionExpired` 幂等兜底）；非 401 且未卸载 ⇒ `ElMessage.error` + `log.error`；已卸载 ⇒ 仅 `log.error`。

> 说明： CostMonitor 走 axios 封装（client.ts 拦截器已 `markUnauthenticatedError/markSessionExpiredError`），故直接用 `isUnauthenticatedError/isSessionExpiredError` 判定；useAIProviders 走原生 `fetch`（无拦截器），故用 `err.status` 判定。两条路径殊途同归，都收敛到 `auth-expiry` 的统一决策。

---

## 三、卸载竞态处理

两处均在 **setup 同步阶段** 注册 `onScopeDispose`（N3 用 `getCurrentScope()` 守卫，因 composable 可能在无 scope 下调用）。组件卸载 ⇒ `isDisposed = true` ⇒ `finally` 里不再把 `loading` 置 false（避免对已销毁组件写入），catch 里不再弹 toast，只留 `log.error`。N3 额外在 `finally` 保持 `loading.value = false`（未卸载时）以正确复位。

---

## 四、变异验证（用例鉴别力）

每个用例都设计为能杀死对应假修法：

| 假修法 | 应被杀死的用例 | 结果 |
|---|---|---|
| 把 catch 改成**无条件静默**（删掉所有 `ElMessage.error`） | N3「500 真故障 ⇒ 弹 toast」、N6「500 真故障 ⇒ 弹 toast」 | ✅ 这两条会**转红**（断言 `toHaveBeenCalledWith` 落空） |
| 删掉 `status === 401` 分支（401 也当真故障弹） | N3「401 认证未就绪 ⇒ 不弹」、N6「401 ⇒ 不弹」 | ✅ 转红（`not.toHaveBeenCalled` 落空） |
| 去掉 `isDisposed` 卸载守卫 | N3「卸载后返回 ⇒ 不弹」、N6「卸载后返回 ⇒ 不弹」 | ✅ 转红 |
| 把 `decideUnauthorized401` 改回恒返回 `session_expired` | N3「401 认证未就绪 ⇒ 不误标会话过期」 | ✅ 转红（`peekSessionExpired()` 应为 null） |
| 「401 带了 token」完全静默（不 `markSessionExpired`） | N3「401 token 失效 ⇒ 标记横幅」 | ✅ 转红（验收要求：token 失效应给明确重新登录提示，不得完全静默） |

---

## 五、验证结果

### 新增测试
- `frontend/src/views/Settings/composables/__tests__/useAIProviders.n3.spec.ts`（4 用例）
- `frontend/src/components/__tests__/CostMonitor.n6.spec.ts`（5 用例）

覆盖：401 认证未就绪⇒不弹、401 token 失效⇒不弹但标横幅、500⇒弹、卸载后返回⇒不弹、加载中 loading=true。

### 运行证据
| 项 | 结果 |
|---|---|
| N3+N6 专项（Node v22.22.1） | **9 passed**（4+5） |
| `npm run typecheck`（vue-tsc） | **exit 0** |
| 全量回归 `npx vitest run --reporter=dot` | **631 passed / 3 skipped**（基线 622 passed / 3 skipped，新增 9 条 N3/N6 全绿，无回归） |

> 环境说明：worktree 缺 `node_modules`，已软链父仓 `autograph.ai/frontend/node_modules` 复用依赖（未改动任何依赖清单）。测试统一用 Node v22.22.1。

---

## 六、验收标准逐条对账

- [x] 正常进入设置页不弹「加载供应商失败」，供应商列表正常加载（成功路径不弹任何错误 toast）
- [x] 正常进入仪表盘不弹「加载成本数据失败」
- [x] 真实失败（500/网络断）仍提示，保留 `log.error`，不静默吞
- [x] 401（首帘认证未就绪）不弹 toast；已登录态 token 失效⇒ `markSessionExpired()` 给常驻重新登录横幅，**不完全静默**
- [x] 组件卸载后返回不弹 toast（竞态误报）
- [x] 加载中 `loading=true`，未提前置 false（N6 有专门用例断言 loading 时序）
- [x] 新增测试覆盖 401/500/卸载三类，且每条有鉴别力（变异验证见第四节）
- [x] 回归全绿 631/3 + typecheck exit 0
- [x] 未回退既有行为：未动 `is_fallback` 消费、N4 统计刷新、R5-1 问题集提示、R4-1 加载骨架
- [x] 未改后端、未部署到线上

---

## 七、给下游的指引

- **改动文件**：`frontend/src/components/CostMonitor.vue`、`frontend/src/views/Settings/composables/useAIProviders.ts`；新增测试见上文路径。
- **验证命令**：`cd frontend && export PATH=$HOME/.nvm/versions/node/v22.22.1/bin:$PATH && npx vitest run src/components/__tests__/CostMonitor.n6.spec.ts src/views/Settings/composables/__tests__/useAIProviders.n3.spec.ts`；全量 `npx vitest run --reporter=dot`；类型 `npm run typecheck`。
- **QA 复测建议**：正常登录后进设置页/仪表盘，确认无「加载供应商失败」「加载成本数据失败」误报；断网或后端 500 时确认仍弹对应错误；快速切页不弹错误 toast；token 过期场景确认出现常驻重新登录横幅。
- **无遗留阻塞**：「401 静默 vs token 失效提示」边界由 `decideUnauthorized401`（前端可读 `localStorage.token`）可靠区分，未触发本卡的上报条件。
