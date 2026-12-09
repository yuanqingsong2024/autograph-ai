# P1-10 · 发布弹窗复用 PostGenerateChecklist（只提示、不拦截）

> 分支 `wt/t_p1_10_publish_checklist` ｜ 基线 `c264fbb8` ｜ Node v22.23.1（`/Users/yuanqingsong/.local/bin`）

## 1. 「发布弹窗」定位（结论 + 排除理由）

**选定：`frontend/src/views/CreationCenter/components/PublishingTab.vue`**（创作中心的发布步骤）。

为什么是它（实测证据，非目录名猜测）：

| 候选 | 判定 | 依据 |
|---|---|---|
| `views/CreationCenter/components/PublishingTab.vue` | ✅ **选定** | 由 `CreationCenter/index.vue` 挂载，**唯一在用的发布 UI**；内含发布所需的完整数据链 `form.contentId` / `availableContents` / `canPublish` / `handlePublish` / `api.publishing.publish`（行 19/41/71-72）。任务卡描述的落点（平台状态块 url、addToHistory、useHistoryList）全部在此文件，行号吻合 |
| `views/Publishing/components/PublishPreview.vue` | ❌ 排除 | 该目录**无 `index.vue`、无路由引用**（孤儿目录）；是发布流程的预览/动作子组件，非独立「发布弹窗」，且拿不到 `form.contentId` 数据链 |
| `views/Publishing/components/PublishingActions.vue` | ❌ 排除 | 同上，孤儿目录里的动作子组件 |
| `BatchPublishDialog.vue` 之类弹窗 | ❌ 排除 | 无人 `import`（死代码） |

> 说明：仓库中并无字面名为「弹窗/Dialog」的发布组件在用。**PublishingTab 即事实上的发布界面**（创作中心内嵌步骤面板）。这与任务卡「执行者必须先定位并写明、不要凭目录名猜」一致。

## 2. 只提示、不拦截（核心证据）

改动**只在模板**新增清单渲染（`PublishingTab.vue` 第 88–105 行新增区），**不触碰发布判定与发布流程**：

- **发布按钮 `:disabled` 未被清单绑定**：
  - `PublishingTab.vue:71` `:disabled="!canPublish"`（原样未改）
  - `PublishingTab.vue:295-299` `canPublish = computed(() => form.value.contentId && form.value.platforms.length > 0)`（原样未改）
  - ⇒ 清单状态（pass/fail/manual/na/warn）**完全不进入 `canPublish`**，按钮可点性与改动前逐字节一致。
- **发布请求不因清单未过而拦截**：`handlePublish`（未改动）不看清单；清单无任何事件回传到发布逻辑。
- **不因 fail 抛错**：清单是纯展示子组件，无 fail 分支回调。

**变异验证**：把按钮临时改成 `:disabled="!canPublish || !!selectedContentForChecklist"`（模拟拦截），「按钮仍可点」用例立即变红（见 §5 变异 2）。

## 3. 检测失败降级 + 正文为空

- **降级复用组件自带逻辑**（`PostGenerateChecklist.vue:435-444`，本卡**未另写一套**）：`detectSignals` 抛异常 → `console.warn(...降级为全部需人工确认)` → 全部项置 `'manual'`，`detectStatus='done'`。渲染层 `computedItems`（:372）缺键回落 `'manual'` ⇒ 15 项全渲染「需人工确认」，**绝不显示「全部通过」**。
- **复现步骤**：单测第二层用 `detectSignalsMock.mockImplementation(() => { throw new Error("检测崩溃") })`，`mount` 真实组件 + `vi.stubGlobal("requestAnimationFrame", cb => cb(0))`（组件用 rAF 做下一帧检测，jsdom 下同步化以便断言）→ 断言 `需人工确认` 出现 **15 次**、`not.toContain("自动通过")`、`not.toContain("所有检查项已完成")`。
- **正文为空**：`PublishingTab.vue:91/98` —— `selectedContentForChecklist.content` 为空时 `v-if` 不挂清单，改渲染 `data-testid="publish-checklist-content-not-ready"` 的 `el-alert`「正文未就绪，暂不检测」。组件侧 `runDetection`（:422-426）对空 content 置 `'idle'` 且清空检测结果 ⇒ 不会显示「全部通过」。

## 4. 交互一致性 / 不新增评分

- **共用 contentId 共享已确认状态**：`selectedContentForChecklist`（:302-308）取 `availableContents.find(c => c.id === form.contentId)`，传给清单的 `:content-id="selectedContentForChecklist.id"` ⇒ 与生成页 `AIGenerationTab.vue:202` 传的 `currentResult.id` 同源。`localStorage` key 由 `getStorageKey(contentId)`（`pgc:v2:<id>`）生成 ⇒ 同一 id 共享已确认状态。用例断言 `checklist.props("contentId") === 42`。
- **不新增评分**：`git diff` 中 `usePostGenerateSignals.ts` 的 `CHECKLIST_ITEMS` / `detectSignals` **无改动**；`PostGenerateChecklist.vue` **无改动**（只复用不改组件）；无新分数字段。发布弹窗只**展示**组件已有状态。

## 5. 变异测试（防「假绿」）

| # | 变异 | 结果 |
|---|---|---|
| 1 | `PostGenerateChecklist.vue` 降级分支 `result[item.id] = 'manual'` → `'pass'`（模拟静默通过） | ❌ **打红**：`降级时全部项为需人工确认: expected 0 to be 15`（1 failed / 5 passed）。已还原 |
| 2 | `PublishingTab.vue` 按钮改 `:disabled="!canPublish \|\| !!selectedContentForChecklist"`（模拟拦截） | ❌ **打红**：3 failed（含「按钮未被清单绑定 disable」用例）。已还原 |

两次变异均确认测试有真实判红能力，非恒真断言。

## 6. 测试结果

- 新增 `publish-checklist.spec.ts`：**6 例全绿**
  - 第一层（PublishingTab 集成，mock 掉 async 动态 import，仓库先例 `creation-center-history-tab.spec.ts:51` 同款 + `__esModule:true`）：① 清单渲染 + contentId=42 传递 ② 清单存在时「立即发布」仍可点（按钮未 disable） ③ 正文未就绪显示明确说明、不显示「全部通过」
  - 第二层（真实组件降级，`vi.importActual` 绕开 mock + 只 mock 检测缝 `detectSignals`）：④ 异常降级 15 项全「需人工确认」 ⑤ 全 pass 对照组（15 处「已手动确认」） ⑥ 空正文不检测、无完成结论
- `creation-center-history-tab.spec.ts`（受影响的同页回归）：**11 例全绿**（合计 17 passed）
- `npm run typecheck`（vue-tsc --noEmit）：**通过**

> 关键实测发现（与本卡/编排者提示的偏差，以实测为准）：
> **组件对 pass 项渲染的标签是「已手动确认」（`PostGenerateChecklist.vue:57-63`，`state==='done' && autoDetected` 分支），并非「自动通过」（:70）**。pass ⇒ `isDone=true` ⇒ 落到「已手动确认」分支 ⇒ `:70` 的「自动通过」在 pass 路径下实际不可达。故对照组断言「已手动确认 ×15」而非「自动通过」；降级断言仍用「需人工确认 ×15」（该路径下 `autoDetections` 全 `'manual'` ⇒ 渲染「需人工确认」）。这是组件既有行为，本卡不改组件。
> 另：编排者提示的失败 1 根因（setupState ref 解包）正确已修；失败 2 根因实为「对照组只给 2 个 pass 键 ⇒ 其余 13 项回落 manual」+「断言词『自动通过』在 pass 路径不可达」双重问题，已按实测改为 15 键全 pass + 断言「已手动确认」。

## 7. 改动文件清单

| 文件 | 改动 |
|---|---|
| `frontend/src/views/CreationCenter/components/PublishingTab.vue` | +36 行：新增 `defineAsyncComponent` 懒加载复用 `PostGenerateChecklist` + `selectedContentForChecklist` computed + 正文未就绪 `el-alert`。**不触碰 canPublish/handlePublish** |
| `frontend/src/views/CreationCenter/components/publish-checklist.spec.ts` | 新增，6 用例（两层） |
| `docs/testing/smoke-checklist.md` | S10 口径扩展为「发布弹窗（创作中心发布步骤 PublishingTab.vue）选定带正文内容后同样复用该清单可见，只提示不拦截」 |
| `workspace/t_p1_10_publish_checklist/report-P1-10.md` | 本报告 |

**未改动（验收要求保持原样）**：`usePostGenerateSignals.ts`、`PostGenerateChecklist.vue`。

## 8. 给下游（QA）指引

- 用例：`export PATH="/Users/yuanqingsong/.local/bin:$PATH" && npx vitest run src/views/CreationCenter/components/publish-checklist.spec.ts`（6 绿）
- 人工冒烟 S10：创作中心发布步骤选一条带正文内容 → 清单出现在表单下方；有 fail 项时「立即发布」仍可点、发布正常发出。
- 已知边界：`loadAvailableContents` 失败走 mock 兜底数据（:398-403）无 `content` 字段 ⇒ 清单不挂载、显示「正文未就绪」alert（正确降级，非静默通过）。
