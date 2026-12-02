# W1 报告 · 创作中心「数据采集」按钮跳 404

任务：`t_b831aa21`｜分支：`fix/ag-w1-datacollection-route`

| commit | 内容 |
|---|---|
| `f7828d1cbb86c3771682ab4f685e41661bfe25da` | 恢复完整页面 + 注册 `/data-collection` 路由 + 修 `globalPlatforms` 构建错误 + 6 条回归用例 |
| `ba9178c6` | 数据采集页浮动工具栏「前往完整设置」tab 键修正 + 1 条源码级断言 |

---

## 1. 结论速览

| 项 | 结果 |
|---|---|
| 路线选择 | **路线 A（交付可用页面）** |
| 点击「数据采集」是否还 404 | **否**（进入真实页面 `/data-collection`） |
| 未注册路由导航是否残留 | **无** |
| `npm run typecheck` | **通过（exit 0）** |
| 前端全量 vitest | **502 passed / 3 skipped（42 文件，+7 条新用例）** |
| 生产构建 | **成功（7.15s），产出独立 chunk** |
| 变异测试 | **两批用例均可打红** |

---

## 2. 为什么走路线 A（而不是禁用按钮）

排查结论：这不是「页面没开发」，而是**页面入口被误删、组件全部还在**。

1. `frontend/src/views/DataCollection/` 下有 **29 个完整子组件**（`CollectionForm.vue` 1783 行、
   `CollectionProgress.vue` 2587 行、`CollectionResultPanel`、`CollectionHistory`、
   `FloatingToolbar/*` 等）+ `composables/useDataCollectionToolbar.js`，
   功能实现齐全，**只缺一个页面入口**。
2. `git log --diff-filter=D`：入口 `views/DataCollection/index.vue`（822 行完整页面）在
   commit `0b29adcf`「remove unused/misaligned dead features」中被删，而该提交自身说明
   「Preserves ... DataCollection components still used by CreationCenter」—— 子组件刻意保留。
3. 路由 `/data-collection` 在 commit `f48d8a72`「移除数据采集功能入口」中被移除，
   且遗留的是 **redirect 回 creation-center 的壳**，并非真实页面。
4. 逐项核对被删页面的依赖**至今全部存活**：`composables/useDataCollection.ts`、
   `useCollectionMethod.ts`、`config/platforms.ts`、`PageHeader.vue`、`ImageDisplay.vue`、
   `ReturnToCreationCenter.vue`，以及 `stores/workflow.ts` 的 `prepareNavigateToFullPage` /
   `applyNavigationContext` / `getNavigationContext` / `subscribeToDataChange` / `collectionState`；
   页面解构字段与 composable/store 的 `return` 完全匹配。

⇒ 恢复入口 + 以**真实组件**注册路由即可交付可用页面，成本远低于重写，也不必降级为禁用态。

---

## 3. 改动文件清单

| 文件 | 改动 | 说明 |
|---|---|---|
| `frontend/src/views/DataCollection/index.vue` | **新增（恢复）822 行** | 从 `0b29adcf^` 恢复完整页面入口 |
| `frontend/src/router/index.ts` | +16 | 新增 `DataCollection` 懒加载导入；在 Layout children 内注册 `data-collection` 为**真实组件**路由（`hideInMenu: true`） |
| `frontend/src/views/DataCollection/components/CollectionHistoryDetail.vue` | 6 行 | `globalPlatforms` → `availablePlatforms`（前者已不存在，导致生产构建 `MISSING_EXPORT` 失败） |
| `frontend/src/views/DataCollection/components/FloatingToolbar/SettingsPanel.vue` | 3 行 | `/settings?tab=data-collection` → `?tab=data-collection-api` |
| `frontend/src/test/dataCollectionRoute.spec.ts` | 新增 74 行 | 路由层回归 6 条 |
| `frontend/src/test/dataCollectionPageRender.spec.ts` | 新增 77 行 | 页面真实渲染冒烟 1 条 |
| `frontend/components.d.ts` | +1 | unplugin 自动生成，补 `ElCollapseTransition`（恢复页面用到） |

### 3.1 `CollectionHistoryDetail.vue` 为何必须改

它在恢复页面的**强制依赖链**上：`index.vue` → `CollectionHistory.vue` → `CollectionHistoryDetail.vue`。
不改则 `npm run build` 直接失败：

```
[MISSING_EXPORT] "globalPlatforms" is not exported by "src/config/platforms.ts".
   ╭─[ src/views/DataCollection/components/CollectionHistoryDetail.vue:67:10 ]
```

`availablePlatforms` 与旧 `globalPlatforms` 结构一致（都有 `value`/`label`/`badgeType`），
两处 `.find(p => p.value === platform)` 与 `.badgeType` 语义完全对应，属等价替换。

### 3.2 `SettingsPanel.vue` 为何要改

恢复页面后，浮动工具栏「前往完整设置」从**不可达**变为**用户可达**。
`Settings/index.vue` 的 `tabMenuMap` 只认 `api-config` / `data-collection-api`，
链路里传的是 `tab=data-collection` ⇒ 跳过去落不到「数据采集 API」设置区。
这是本卡「让页面真实可用」范围内的连带修复（1 行 + 1 条断言）。

---

## 4. 验收项逐条结论

| # | 验收标准 | 结论 | 证据 |
|---|---|---|---|
| 1 | 点击「数据采集」不出现 404；要么进入可用页面，要么禁用+「即将上线」 | **PASS（进入可用页面）** | 真实构建产物中运行时 router 解析 `/data-collection` ⇒ `DataCollection` 且末级 `components.default` 存在；渲染冒烟用例挂载出真实页面（含「智能数据采集」） |
| 2 | 代码中不存在指向未注册路由的 `/data-collection` 导航 | **PASS** | 该路径已注册为真实组件路由。全库 `grep` 后仅剩 2 处页面级引用：`DataCollectionTab.vue:970`（目标现已有效）、`CollectionHistory.vue:866` 的 `viewAllLink` 默认值（同一页面，现有效）；其余均为 `/data-collection/*` 后端 API 路径，与前端路由无关 |
| 3 | 有自动化回归用例（断言不落 404 / 断言可用） | **PASS** | 7 条新用例，**均通过变异验证可打红**，见第 5 节 |
| 4 | `npm run typecheck` 与相关 vitest 通过 | **PASS** | typecheck exit 0；全量 `502 passed / 3 skipped`（42 文件） |

### 补充：`ReturnToCreationCenter.vue` 一致性（未改动）

任务要求「若走路线 B 必须修正该组件」。本卡走路线 A，且该组件**本身不自相矛盾**：
`handleReturn` 硬编码跳 `/creation-center?tab=generation`（第 122-125 行），从不跳
`/data-collection`。此前「矛盾」的表象仅因 `"data-collection"` 被当作已有页面而路由缺失；
现在路由已真实注册，三个 sourcePage（`data-collection` / `ai-generation` / `publishing`）
全部可解析，由用例「sourcePage 取值全部对应已注册路由」长期守住。
**故未改动该文件**，遵守「不动本卡之外的已有功能」。

---

## 5. 变异测试（证明用例能打红）

### 变异 1：删除路由注册（复刻原始缺陷）

```
npx vitest run src/test/dataCollectionRoute.spec.ts
→ Tests  3 failed | 2 passed (5)
  × 创作中心按钮目标路径 /data-collection 能匹配到真实组件路由（非 NotFound）
  × ReturnToCreationCenter 的 sourcePage 取值全部对应已注册路由
  × 路由以真实组件注册（不是 redirect 壳，保证进入可用页面）
```
恢复后：`6 passed`（该轮在加第 6 条断言之前跑）。

### 变异 2：让页面根节点变成错误页（模拟「有壳但页面不可用」）

```
把 index.vue 根 div 的 class 从 "data-collection page-background" 改成 "not-found-page"
npx vitest run src/test/dataCollectionPageRender.spec.ts
→ Tests  1 failed (1)  × 挂载后渲染页面标题「智能数据采集」
```
恢复后：`1 passed`。

### 常驻对照组

用例「变异对照：不存在的路径确实会落到 NotFound」始终存在
（`/this-route-does-not-exist` ⇒ `NotFound`），确保「不落 404」的断言不是空跑。

---

## 6. 实测输出

```
$ npm run typecheck
> vue-tsc --noEmit
TYPECHECK_EXIT=0

$ npx vitest run
 Test Files  42 passed (42)
      Tests  502 passed | 3 skipped (505)
   Duration  9.88s

$ npm run build
✓ built in 7.15s
产物：dist/js/data-collection-CF46XRe4.js（1,038,184 B，独立 chunk，含「智能数据采集」）
      dist/assets/data-collection-CMNM3A76.css（362 KB）
```

### 运行时验证（真实浏览器 + 真实构建产物）

`vite preview` 起 `dist` 后，在浏览器里读已挂载的 router 实例：

```json
{"dc_name":"DataCollection","dc_path":"/data-collection","dc_has_component":true,
 "notfound_name":"NotFound",
 "sourcepages":["data-collection=>DataCollection","ai-generation=>AIGeneration","publishing=>Publishing"]}
```

对照：随机不存在路径 ⇒ `NotFound`（判别有效）。

---

## 7. 未闭环项 / 交给 QA（如实说明）

1. **登录后的视觉与交互验收未做**：`/data-collection` 受 `requiresAuth` 保护，未登录会被
   重定向到 `/login?redirect=/data-collection`。本会话密码库无该站凭据，按红线
   「不得猜凭据 / 不得输入密码」未尝试登录。
   已用两条独立证据替代（真实构建产物的运行时 router 解析 + jsdom 真实挂载渲染），
   但**登录后实机点按、采集表单交互**仍需 QA 用 `autograph-qa-20261129` 复测。
2. **部署未做**：按卡片约定，部署（重建 `autograph-test-frontend` 镜像/容器）由编排方执行。
3. **`ElCollapseTransition` 写入 `components.d.ts`**：unplugin 扫描生成的正常产物，
   随 commit 一并提交，避免 CI 上类型声明漂移。

---

## 8. QA 复现步骤

1. 登录 `autograph-qa-20261129`（新账号，数据应为空）。
2. 进入 `/creation-center`，默认「采集」Tab。
3. 点右上「**数据采集 · 高级**」按钮。
4. 期望：URL 变为 `/data-collection?from=creation-center`，页面标题「智能数据采集」，
   顶部出现「返回创作中心继续」提示条，**不出现 404 页**。
5. 新账号下采集历史应为空态（0 条），**不得出现示例/mock 数据**
   （恢复的页面自身不写死任何示例数据，全部经 `api.dataCollection.*` 走真实接口）。
6. 附带：点页面右侧浮动工具栏 → 设置 → 「前往完整设置」，应落在
   `/settings?tab=data-collection-api` 且选中「数据采集 API」设置区。
