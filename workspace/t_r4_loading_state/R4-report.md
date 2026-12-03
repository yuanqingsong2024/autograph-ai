# R4 · 创作中心生成阶段空状态文案空白期 — 修复报告

## 一、任务与结论

- **任务**：消除创作中心生成阶段列表区在「异步加载完成前」的短暂空白期（表单下方已有「最近生成」标题，但会短暂只显示标题、无任何文案）。
- **结论**：已修复并验证。根因为 `useHistoryList` 的 `loading` 初始值为 `false`，导致**首次渲染帧**（`onMounted` 调 `load()` 之前）列表组件走了空态分支，先闪一帧「暂无生成记录」再跳骨架/列表。将 `loading` 初始值改为 `true` 即首帧即加载态，加载结束才回落，彻底消除空白期与状态闪变。生成、发布两阶段一并修复。

## 二、根因分析

### 现象与复现
通过挂载真实 `AIGenerationTab` + 手动挂起 `load()` 的探针测试，在**不 flush** 的首渲染帧捕获到：

```
[探针1] 加载中 skeleton 数= 0  空态存在= true  区块存在= true
[探针1] 加载完成 空态存在= true  文案= 暂无生成记录
```

即「加载中」本应显示骨架，实际却**已渲染出空态文案**、骨架数为 0。

### 调用链与根因定位
1. `AIGenerationTab.vue` / `PublishingTab.vue` 在 `onMounted` 里调用 `loadHistory()` → `historyList.load()`。
2. Vue 的 `setup` 运行后立即**首次渲染**，`onMounted` 才在渲染后同步执行。因此 `load()` 置 `loading=true` 的动作发生在**首渲染帧之后**。
3. `useHistoryList` 中 `const loading = ref(false)` —— 首渲染帧 `loading` 仍是初始 `false`、`items` 为空。
4. 列表组件 `AIGenerationHistoryList.vue` / `PublishingHistoryList.vue` 的三态分支 `v-if="loading && !items.length" → 骨架`、`v-else-if="items.length" → 列表`、`v-else → 空态文案`。首帧 `loading=false` + `items=[]` 命中 `v-else` → **空态文案提前出现**。
5. 紧接着 `load()` 把 `loading` 置 `true` → 跳到骨架 → 返回后到列表/空态。表现为「空态文案一闪 → 骨架 → 最终态」的状态闪变，正是 R4 的空白期。

### 为什么不是组件缺陷
列表组件的三态逻辑本身正确（单独传 `loading=true` 探针验证：骨架数 > 0、无空态文案）。缺陷在**初始态取值**——`loading` 初始 `false` 与「组件挂载即开始异步加载」的事实不符。

## 三、修改文件

| 文件 | 改动 | 说明 |
|---|---|---|
| `frontend/src/views/CreationCenter/composables/useHistoryList.js` | `const loading = ref(false)` → `ref(true)` + 注释 | **核心修复**：首渲染帧即加载态，消除空白期。生成、发布两阶段共用此 composable，一并修复 |
| `frontend/src/views/CreationCenter/components/creation-center-history-tab.spec.ts` | 新增 2 个 describe（共 3 条用例） | R4 回归测试：断言挂载瞬间（load pending）渲染骨架、不渲染空态文案，resolve 后才有空态；并断言加载中不出现「共 N 条」计数闪现 |

- **发布阶段一并检查并对齐**：`PublishingTab` 同样在 `onMounted` 调 `load()`，经同一修复一并消除；`PublishingHistoryList.vue` 三态逻辑已与生成阶段对齐，无需改动。
- **不回退 W4 已验收项**：空态文案存在、计数同源、无「共 N 条」闪现的用例全部保留并通过。
- 未改动密码/登录/支付逻辑，未改动其他页面，`package-lock.json` 未夹带。

## 四、测试与验证

### 新增回归测试（对目标缺陷有鉴别力）
`creation-center-history-tab.spec.ts`：
- **R4 生成阶段**：挂载瞬间断言列表区块存在 + 骨架数 > 0 + 空态文案**不存在**；`resolveList({items:[],total:0})` 后空态文案存在且为「暂无生成记录」。
- **R4 计数**：挂载瞬间不出现「共 12 条」。
- **R4 发布阶段**：同生成阶段逻辑，文案为「暂无发布记录」。

### 变异验证（证明测试对缺陷有鉴别力）
临时将 `loading` 初始值回退为 `false`，R4 两条「加载中」新用例立即打红：

```
× 挂载瞬间（load pending）渲染骨架，不渲染空态文案
AssertionError: 加载中必须渲染骨架占位: expected 0 to be greater than 0
Test Files  1 failed (1)
Tests  2 failed | 9 passed (11)
```

恢复 `loading=true` 后全部转绿，确认测试确实锁定 R4 缺陷。

### 最终测试输出
- **全量 vitest**：`Test Files 50 passed (50)` / `Tests 568 passed | 3 skipped (571)`
- **目标用例**：`creation-center-history-tab.spec.ts` + `creation-center-history-list.spec.ts` → `23 passed`
- **typecheck**（`npm run typecheck` = `vue-tsc --noEmit`）：通过（退出码 0）

> 注：全量 vitest 输出顶部有 `Error: Not implemented: navigation` —— jsdom 对 `<a>` 跳转的既有误报，不影响测试结果（50 文件全绿）。

## 五、验收标准逐条核对

- [x] **加载中有明确加载态、加载完成无数据有空态文案、任何时刻不空白**：`loading` 首帧即 `true` → 骨架；结束回落；无数据 → 空态文案。任何帧均三态之一。
- [x] **加载态与空态切换不闪烁/跳变**：同一列表组件内单一数据源驱动，只切换分支，不重复挂载两套 DOM。
- [x] **「最近生成」计数与顶部「已生成」同源、无「共 N 条」闪现**：计数仍取自接口 `total`，R4 新增断言加载中不出现「共 12 条」。
- [x] **发布阶段一并检查对齐**：`PublishingTab`/`PublishingHistoryList` 同经修复与测试覆盖。
- [x] **新增自动化测试、两态都非空、对缺陷有鉴别力**：加载中→骨架、完成后→空态文案；变异回退打红已验证。
- [x] **不回退 W4 已验收项**：W4 用例全部保留并通过。
- [x] **不改密码/登录/支付、不动其他页面、无 package-lock 夹带**：`git status` 仅两个目标文件。
- [x] **typecheck 与相关 vitest 通过**：见第四节。

## 六、给下游（QA）的指引

- 分支：`fix/ag-r4-loading-state`
- 复测入口：创作中心 → AI 生成标签页 / 内容发布标签页，首次进入观察表单下方列表区：
  - 修复后：**首帧即骨架**，接口返回后切换为列表或「暂无生成记录/暂无发布记录」，不应先闪一帧空态文案。
  - 建议在网络节流（慢速 3G）下复测，放大加载中间态观察。
- 自动化验证：`npm run typecheck`；`npx vitest run src/views/CreationCenter/components/creation-center-history-tab.spec.ts src/views/CreationCenter/components/creation-center-history-list.spec.ts`
- 变异验证方法（确认测试鉴别力）：把 `useHistoryList.js` 的 `loading` 初始值临时改回 `false`，R4「加载中」用例应打红。

## 七、未闭环 / 备注

- 任务描述中的测试路径写作 `components/__tests__/*.spec.ts`，实际文件位于 `components/*.spec.ts`（无 `__tests__` 子目录），已按真实路径处理，不影响验收。
- 工作区 `frontend/node_modules` 此前未安装，本次执行 `npm ci` 安装依赖以运行测试（未改动 `package-lock.json`）。
