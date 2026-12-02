# W2 · 仪表盘渲染出 `[object Promise]` 原文 —— 修复报告

- **任务**：t_9ff808f8
- **分支**：`fix/ag-w2-object-promise`
- **工作区**：`/Volumes/software/new-code/autograph.ai/.worktrees/t_9ff808f8`
- **结论**：**已修复，根因为运行时实证定位，非猜测；回归用例含变异测试验证可打红**

---

## 一、根因（已运行时实证，非推断）

### 1.1 精确渲染点

| 项 | 内容 |
|---|---|
| 文件 | `frontend/src/views/Dashboard/components/OverviewTab.vue` |
| 行号 | `:65`（原 `const CostMonitor = defineLazyView(...)`）、模板 `:35-44` |
| 模板插值 | `<CostMonitor :auto-refresh="true" :refresh-interval="60000" />`（在 `<Suspense>` 的 default 槽内） |
| 页面位置 | 概览 tab 第 5 个区块（`--stagger-index: 5`），**紧接 RecentActivity「系统状态」卡片之后** —— 与任务描述的「概览底部、系统状态卡片下方」完全吻合 |

### 1.2 成因链

```
defineLazyView() 的返回类型是  () => Promise<{ default: Component }>
        ↓（该形态是给 vue-router 的 component 字段用的「异步 loader」）
被直接当作组件写进模板：<CostMonitor />
        ↓
Vue 见到函数类型 → 按「函数组件」调用它
        ↓
函数组件返回 Promise（resolve 前的 pending 对象）
        ↓
Vue 归一化渲染结果时对该 Promise 做 toDisplayString → String(promise)
        ↓
DOM 里出现文本 "[object Promise]"
```

关键佐证：`frontend/src/utils/lazy-view.ts:13-17` 的原注释已明确写着
「返回值是**异步 loader 函数**（与路由表既有形态一致，**不是组件对象**）」。

### 1.3 实测证据（修复前）

用 `mount()` + `<Suspense>` 包裹旧写法，渲染结果：

```
=== PROBE HTML START ===
[object Promise]
=== PROBE HTML END ===
TEXT: "[object Promise]"
HAS_OBJECT_PROMISE: true
```

挂载**真实 OverviewTab** 时的完整文本尾部（变异测试实测）：

```
… 系统状态 系统正常 API服务 正常 响应时间: 45ms 数据库 正常 连接数: 12
AI服务 正常 队列任务: 3 存储空间21.0% 已用: 2.1 GB / 10 GB[object Promise]
                                                                  ↑ 就在这里
```

即：成本监控卡片所在位置没有渲染任何内容，只在文末多出一个 `[object Promise]` 文本节点。

### 1.4 为什么其他嫌疑点都不是原因（已逐一排除）

| 候选 | 核查结论 |
|---|---|
| `useDashboardData.js:58` `systemStatus` | `reactive({...})`，纯字面量对象，无 Promise |
| `StatsCards.vue:103` 「系统状态」卡片 | 插值 `formatPercentage(animatedStats.successRate / 100)`，纯数值 |
| `RecentActivity.vue:62` 「系统状态」卡片 | 插值 `systemStatus.apiResponseTime` / `storageUsed` 等，纯数值 |
| `AnalyticsTab.vue:110` 「系统状态」 | 插值硬编码 `98.5` 与 `stats.activePlatforms`，无 Promise |
| `CostMonitor.vue` 自身模板 | 全部数值/数组插值，`costTrend`/`apiStats` 均为 `ref([])` |
| `ChartsSection.vue` / `NextActionsPanel.vue` | 无 async 函数进入模板插值 |

全仓扫描确认：`defineLazyView` 被当组件放模板的**仅 OverviewTab.vue 一处**（其余 40+ 处全在 `src/router/index.ts` 的 `component:` 字段，形态正确）。

---

## 二、修复方案

### 2.1 改动文件（2 个源码 + 1 个新增测试）

#### ① `frontend/src/utils/lazy-view.ts`（+88 / −27）

1. 抽出共享私有函数 `resolveLazyComponent(loader, options): Promise<Component>`
   —— 收敛「重试 + chunk 失败降级组件 + 非 chunk 异常原样抛出」的既有语义，
   两个对外 API 共用，保证日志口径与重试次数完全一致。
2. `defineLazyView` 改为薄封装，行为**完全不变**（路由表 40+ 处零影响）：
   ```ts
   export function defineLazyView<T>(...): () => Promise<{ default: Component }> {
     return async () => ({ default: await resolveLazyComponent(loader, options) });
   }
   ```
   并在注释里补上红字警告：**不要放进模板 `<Xxx />`**，否则会出现 `[object Promise]`。
3. **新增** `defineLazyComponent(loader, options): Component`
   —— 返回 `defineAsyncComponent({ loader, errorComponent, delay: 200 })`，
   即**真正的异步组件**，Vue 能正确挂起/切换，永不把 Promise 渲染成文本。
   失败路径依旧落到 `LazyLoadFallback`（可原地「重新加载」，不整页刷新、不丢 SPA 状态）。

#### ② `frontend/src/views/Dashboard/components/OverviewTab.vue`（+4 / −2）

```diff
-import { defineLazyView } from "@/utils/lazy-view";
+import { defineLazyComponent } from "@/utils/lazy-view";

-const CostMonitor = defineLazyView(
+// ⚠️ 模板内联必须用 defineLazyComponent（返回真正的异步组件）；
+// 若误用 defineLazyView（返回异步 loader 函数），会把 Promise 渲染成 `[object Promise]`。
+const CostMonitor = defineLazyComponent(
   () => import("@/components/CostMonitor.vue"),
   { variant: "inline", failureTitle: "成本监控模块加载失败" },
 );
```

#### ③ 新增 `frontend/src/views/Dashboard/__tests__/overviewTabNoPromiseText.spec.ts`

挂载**真实 `OverviewTab`**（不是 mock 组件），断言：

- **用例 1**：整页 `wrapper.text()` 不含 `[object Promise]` **也不含 `[object Object]`**（顺带覆盖验收要求的同类对象原文）。
- **用例 2**：概览底部确实渲染出 `成本监控` 真实标题，且不含 `[object Promise]`
  —— 这条确保「不是把区块藏起来让文案消失」，而是**真的渲染出真实内容**。

只 mock 不可避免的缝：`vue-router`、`@/api`（cost 三个方法）、`@/composables/useNextActions`、`@/services/dashboard-stats-service`；`v-chart` 用 stub。

### 2.2 严格遵守任务禁令

⛔ **未使用** `String(x)` / `JSON.stringify` / `Object.prototype.toString` 之类把对象糊成字符串的「消症状」手法。
修复方式是**改变数据的传递形态**：把「返回 Promise 的 loader 函数」换成「Vue 认识的异步组件」，让渲染拿到真实组件与真实值。

数据未就绪时：`defineAsyncComponent` 的 `delay: 200` 期间由外层 `<Suspense>` 的 `#fallback`（`el-skeleton` 骨架屏）承接，属**明确加载态**，不会回落到对象原文。

---

## 三、验证证据（全部实跑）

### 3.1 根因复现（修复前，RED）

```
OLD TEXT: "[object Promise]"
NEW TEXT: "成本监控真实内容"
```

### 3.2 变异测试（把 OverviewTab 退回 `defineLazyView`，验证用例能打红）

```
FAIL  W2 · 概览底部不得渲染 [object Promise] > 全文不出现 Promise / Object 对象原文
AssertionError: 页面不应出现对象原文 [object Promise]:
  expected '… 已用: 2.1 GB / 10 GB[object Promise]' not to contain '[object Promise]'

FAIL  W2 · 概览底部成本监控区块渲染出真实标题
AssertionError: expected '…已用: 2.1 GB / 10 GB[object Promise]' to contain '成本监控'

Test Files  1 failed (1)
     Tests  2 failed (2)      ← 变异成功打红
```

恢复正确代码后：

```
Test Files  1 passed (1)
     Tests  2 passed (2)      ← 修复后转绿
```

### 3.3 相关测试集（5 文件 63 用例）

```
✓ src/utils/__tests__/dynamicImportRetry.spec.ts        (16 tests)
✓ src/test/authDashboardConsistency.spec.ts             (29 tests)
✓ src/utils/__tests__/lazyView.spec.ts                  ( 9 tests)   ← 路由形态兼容性未回归
✓ src/views/Dashboard/__tests__/overviewTabNoPromiseText.spec.ts (2 tests)  ← 新增
✓ src/test/dashboard-ulw-redesign.spec.ts               ( 7 tests)
Test Files  5 passed (5)
     Tests  63 passed (63)
```

### 3.4 全量 vitest

```
Test Files  41 passed (41)
     Tests  497 passed | 3 skipped (500)
```

> 注：日志中的 `Fetch failed` / `业务处理失败` 是降级路径测试**刻意制造**的失败场景日志（组件内部 catch 后正常渲染空态），非测试失败。

### 3.5 类型检查

```
> vue-tsc --noEmit
typecheck exit: 0
```

### 3.6 环境回执

- 仓库：`/Volumes/software/new-code/autograph.ai/.worktrees/t_9ff808f8/frontend`
- Node：`v22.23.1`（`export PATH="/Users/yuanqingsong/.local/bin:$PATH"`，满足 engines `>=22.12 <23`）
- Vitest：1.6.1
- worktree 内 `node_modules` 为指向主仓的软链（lockfile 经 `diff` 校验与主仓完全一致）

---

## 四、验收标准对照

| 验收项 | 状态 | 证据 |
|---|---|---|
| 概览底部不再出现 `[object Promise]`，且页面任何位置不出现同类对象原文（含 `[object Object]`） | ✅ | 用例 1 同时断言两种原文；变异测试实测旧代码确会渲染该文本 |
| 该位置渲染的是解析后的真实值，或加载态/空状态文案 | ✅ | 用例 2 断言渲染出真实标题「成本监控」；加载期由 Suspense `#fallback` 骨架屏承接 |
| 有自动化回归用例，变异测试能打红 | ✅ | 2 个用例；退回 `defineLazyView` 后 2/2 FAIL，恢复后 2/2 PASS |
| `npm run typecheck` 与相关 vitest 通过 | ✅ | typecheck exit 0；相关 63 passed / 全量 497 passed |

---

## 五、给下游（QA）的指引

### 5.1 要复测什么

1. 打开 `/dashboard` → 「概览」tab → 滚到底部。
2. 断言：**页面任何位置都搜不到** `[object Promise]`（浏览器 `Cmd+F` 直接搜这段字面量，应为 0 命中）。
3. 成本监控卡片正常出现标题「成本监控」/「总成本」/「成本趋势」等真实内容。
4. 弱网/断网复测（DevTools → Network → Offline 后强刷）：成本监控区块应显示**内联降级卡**（标题「成本监控模块加载失败」+「重新加载」按钮），点击按钮应原地重载且不整页刷新 —— 这是 `defineLazyComponent` 保留原有自愈语义的验证点。
5. 切换到「深入分析」tab 再切回「概览」，确认异步组件重复挂载无异常。

### 5.2 浏览器直接验证对象原文（推荐一次性扫全站）

在 DevTools Console 执行：

```js
document.body.innerText.includes('[object Promise]')   // 期望 false
document.body.innerText.includes('[object Object]')    // 期望 false
```

### 5.3 已知未覆盖项（如实同步）

- 本次为 **jsdom 挂载级**验证 + 全量单测/类型检查，**未做真实浏览器 E2E 复测**（任务产出为前端修复 + 回归用例；线上 DOM 复核请 QA 按 5.1/5.2 执行）。
- `defineLazyComponent` 的 `delay: 200` 意味着极快加载时可能不显示 fallback（按 Vue 默认行为），属预期，非缺陷。

---

## 六、改动清单

```
frontend/src/utils/lazy-view.ts                                    M  (+88 / −27)
frontend/src/views/Dashboard/components/OverviewTab.vue            M  (+4  / −2)
frontend/src/views/Dashboard/__tests__/overviewTabNoPromiseText.spec.ts  A (新增)
```

**未提交**（按多角色并行 worktree 规范，仅工作区交付；如需提交请由编排方统一处理，避免与其他角色文件相互卷入）。

> `frontend/node_modules` 为本次为跑测试创建的软链（指向主仓），**不属于代码改动**，且已被 `.gitignore` 忽略，不入库。
