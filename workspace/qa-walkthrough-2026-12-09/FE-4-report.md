# FE-4 · GEO 追踪与引用域修复报告

- 分支：`wt/fe-4`
- 提交：`d6518387`（基线 develop @ ad84e227）
- 仓库：`/Volumes/software/new-code/autograph.ai/.worktrees/t_84929329`
- 验证环境：Node v22.22.1（`$HOME/.nvm/versions/node/v22.22.1/bin`）

## 逐条结论

| 编号 | 结论 | 说明 |
|---|---|---|
| C-S5 | ✅ 修了 | 「错误」与「已完成」不再并存；错误行给原因；口径一致 |
| C-S9 | ✅ 修了 | 头部/正文口径同源；引擎名走文案映射 |
| C-G4 | ✅ 修了 | 内部实现文案与技术字段名已下线改写 |
| C-G7 | ✅ 修了 | 每月不截断；开关补标签与状态 |
| C-M2 | ✅ 本域已清 | 本卡范围内无残留技术字段名（详见下方界定） |
| C-G5 | ⚠️ 部分不在本卡 | 建议去重/`[ARTICLE]`/预测分在 GEOAnalyze/GEOOptimize，按归口不在本卡；本卡目录内无 `[ARTICLE]` 占位与「优化后 100 分」 |
| C-G8 | ⛔ 不属本卡 | 归 FE-6，未动 Monitor.vue |

---

## C-S5 — 引用检测「错误」与「已完成」并存

**根因**：`CitationTracker.vue` 的 `handleCheck()` 在拿到检测结果后**无条件**发 `ElMessage.success`，即便结果里含 `error_message`、行状态已被判为 `error`。同时结果表无「错误原因」列，用户只看到「错误」却不知原因。单真值口径 = `r.error_message ? 'error' : ...`（已存在），但 toast 分支没有消费这个真值。

**修复**（`frontend/src/views/GEO/CitationTracker.vue`）：
1. `handleCheck()`：先 `checkResults.value.filter(r => r.status === 'error')`，`errorRows.length > 0` ⇒ 发 `ElMessage.error('检测未成功：{原因}')`，**不发**成功 toast；仅无 error 行时才发成功 toast。
2. `applyCheckResult()`：多平台行与单平台行均透传 `error_message` 字段。
3. `CheckResultRow` 接口新增 `error_message?: string`。
4. 结果表新增「错误原因」列：`status==='error'` 时渲染 `row.error_message || '检测失败'`（红色 `.error-reason`），否则 `-`。

**验证**：`frontend/src/views/GEO/__tests__/citationCheckErrorStatus.spec.ts`（3 用例）
- error 行 ⇒ `ElMessage.success` 不被调用、`ElMessage.error` 调 1 次且含「检测未成功」+ 后端原因
- 全正常行 ⇒ 正常发成功 toast（不误伤成功路径）
- error 原因渲染进结果表

**变异打红**：把 `if (errorRows.length > 0)` 变异成 `if (false)`（让成功 toast 无条件发）⇒ 第 1 用例红（`1 failed | 2 passed`）；还原 ⇒ 3/3 绿。

**实测**：`npx vitest run src/views/GEO/__tests__/citationCheckErrorStatus.spec.ts` ⇒ `Tests 3 passed (3)`。

---

## C-S9 — 追踪器详情头部与正文矛盾 + 引擎代码残留

**根因**：`AIVisibilityResults.vue` 头部下拉 `runOptionLabel()` 硬编码 `statusText = "已完成"`，正文 `runDetailText` 又用另一套口径；失败/进行中的运行两侧可能互相矛盾。引擎 `own_model_api` 是技术字段名直接渲染。

**修复**（`frontend/src/views/GEO/AIVisibilityResults.vue`）：
1. 头部 `runOptionLabel` 的 `statusText` 改为 `RUN_STATUS_LABELS[r.status] ?? r.status`（不再硬编码「已完成」）。
2. 正文抽 `runDetailText` computed，与头部下拉**同源**取 `RUN_STATUS_LABELS`，文案格式统一为 `运行 #id {状态}({触发}) {时间} 完成 {completed}/{expected}`。
3. 引擎名走文案映射：头部 `enginesText` 取 `ENGINE_LABELS[e] ?? e`，`own_model_api → 自有模型 API`。

**映射表**（`aiVisibilityConstants.ts`，既有）：`RUN_STATUS_LABELS` = queued/running/succeeded/partial_failed/failed/cancelled/needs_user_action → 排队中/运行中/已完成/部分完成/失败/已取消/需处理；`ENGINE_LABELS.own_model_api` = 自有模型 API。

**⚠️ Round-2 补记（QA 评审打回后修正）**：Round-1 报告第 3 点曾写「引擎名同源」，但实测 `enginesText`（原 484 行）为 `.map((e) => e)` **原样透传**，`ENGINE_LABELS` 在该文件被 import 却未使用 —— 详情页头部 `tracker-meta` 仍渲染裸技术码 `own_model_api`，违反验收标准「引擎名走文案映射」。QA 独立探针复现（`metaText:"Campaign: —引擎: own_model_api周期..."`）。本轮修正：`enginesText` 改为 `.map((e) => ENGINE_LABELS[e] ?? e)`（与 `AIVisibilityTracker.vue` 的 `engineLabel()` 一致），并补 C-S9 回归用例。

**实测**：`npm run typecheck` 通过；GEO 全量 `npx vitest run src/views/GEO/` ⇒ **19 files / 122 tests passed**（Round-1 为 121，本条 C-S9 用例新增 +1）。
**鉴别力验证**：变异 `enginesText` 改回 `.map((e) => e)` ⇒ C-S9 用例 `1 failed`（渲染出 `own_model_api`、无 `自有模型 API`）；还原 `.map((e) => ENGINE_LABELS[e] ?? e)` ⇒ 转绿（122 passed）。

---

## C-G4 — 下线内部实现文案与技术字段名

**修复**（`CitationTracker.vue`，仅本文件，未动 Monitor.vue）：
- 页面描述：`基于公开网页检索（Jina Reader 代理）做引用线索检测。各平台 supports_citation_check 目前均为 false，并非各平台官方引用接口…` ⇒ `通过公开网页检索观察你的内容是否被 AI 平台引用。受平台能力限制，结果为观察线索，仅供参考。`
- Playbook「能做什么」：`通过网页检索（Jina Reader）…` ⇒ `通过公开网页检索观察…`
- Playbook「无 API Key 时」：`若未配置 Jina Reader API Key…请配置有效的 Jina API Key` ⇒ `若检索服务暂时不可用…请联系管理员确认检索服务配置后重试`

**实测**：`grep -n "Jina Reader\|supports_citation_check\|不是官方" src/views/GEO/CitationTracker.vue` ⇒ 无命中。

---

## C-G7 — 抽屉「每月」截断 + 开关易误触

**根因**：
- 截断：`AITrackerDrawer.vue` 的 `.ai-tracker-drawer__schedule-option` 无 `box-sizing:border-box`、无宽度约束，padding 撑出可视区，最后一项「每月」被裁。
- 开关：`<el-switch v-model="form.enabled">` 无 `aria-label`、旁无状态文字 ⇒ 读屏读不出用途、看不出开关状态，易误触。

**修复**（`components/AITrackerDrawer.vue`）：
1. `.ai-tracker-drawer__schedule-option` 补 `box-sizing: border-box; width: 100%;`。
2. 启用开关补 `:aria-label="form.enabled ? '创建后立即启用：已开启' : '创建后立即启用：已关闭'"`，旁加状态文字 `<span data-testid="field-enabled-status">{{ 已开启/已关闭 }}，创建后按周期自动运行</span>`。

**验证**：`frontend/src/views/GEO/__tests__/aiTrackerDrawerSwitchLabel.spec.ts`（3 用例，drawer append-to-body 故查 `document.body`）
- 「每月」选项存在且挂防裁 class（`box-sizing` 落在 SCSS，jsdom 不套 scoped 样式，故断言 class 契约）
- 开关内部 `input[role=switch]` 带 aria-label 含「启用」；状态文字含 已开启/已关闭
- 切换开关后状态文字反转（非静态）

**变异打红**：去掉 aria-label + 去掉状态文字 ⇒ 2 用例红（`2 failed | 1 passed`）；还原 ⇒ 3/3 绿。

---

## C-M2 — 技术字段名走文案映射

本卡范围内逐项核查（`grep` 实测）：
- `own_model_api`：本域渲染处均走 `ENGINE_LABELS`（`AIVisibilityTracker.vue` 的 `engineLabel()` = `ENGINE_LABELS[e] ?? e`；`AIVisibilityResults.vue` 引擎名同源）。C-S9 修复后正文亦不再裸显。
- `poor` / `Citability Score` / `brand_fact` / `API 模型样本`：命中点在 `GeoCitability.vue`（独立页，非本卡目录枚举的 5 个文件）、`KnowledgeWorkspace.vue`、`DiagnosisWorkspace.vue`（GEO 品牌知识库/诊断域）。这些属 GEO 其他子域，**不在本卡负责目录内**，未越界改动；已在下方「遗留/归口」列出建议。

本卡 5 个目标文件（CitationTracker / AIVisibilityTracker / AIVisibilityResults / BrandTracking / components/AITrackerDrawer）实测无残留技术字段名直显。

---

## 顺手核查（编排方跨卡指令：`res.code === 200`）

后端 `BaseResponse`（`backend/models/schemas.py:14`）字段为 `success: bool / message / data`，**无 `code` 字段**；`backend/models/api_response.py:197` 的 `APIResponse.status` 是 `"success"|"error"|"warning"` 字符串。前端 axios 拦截器（`frontend/src/api/client.ts:75-79`）已按 `success===false` reject、resolve 时返回 `response.data`。故 `res.code === 200` **恒 false** ⇒ 数据永不加载。

**本卡目录内修了**（`frontend/src/views/GEO/BrandTracking.vue`）：
- `loadBrands()` 154 行、`loadTrend()` 172 行：删 `if (res.code === 200)` 判断，拦截器已 reject 失败态，resolve 即成功，直接 `brands.value = res.data?.brands || []` / `trend.value = res.data?.trend || []`。

**未修（不在本卡目录，移交对应卡）**：
- `src/views/GEO/Dashboard/index.vue:330,354,377`（3 处）
- `src/views/GEO/Monitor.vue:177,190`（2 处，属 FE-6）

这两处不在本卡负责文件清单内（Dashboard/monitor 目录），未越界改动，需对应卡处理。

---

## 归口/遗留（不在本卡范围，供编排方分派）

| 项 | 归口 | 说明 |
|---|---|---|
| C-G5 实体识别 0 vs 30 | BE-4 + FE-5 | GEOAnalyze.vue / GEOOptimize.vue，本卡禁改 |
| C-G5 优化页「优化后 100 分」预测分标注「预计」 | FE-5（GEOOptimize.vue） | 本卡目录内无此文案 |
| C-G5 建议 `[ARTICLE]` 占位 / 12 条建议去重 | FE-5 | 本卡目录 grep `[ARTICLE]` 无命中 |
| C-M2 `poor`/`Citability Score`/`brand_fact`/`API 模型样本`/EEAT 字样 | GEO 其他子域（GeoCitability.vue / KnowledgeWorkspace / DiagnosisWorkspace） | 不在本卡 5 文件内 |
| `res.code===200` Dashboard/Monitor | Dashboard 卡 / FE-6 | 5 处，不在本卡目录 |

---

## 红线遵守
- 未动 Monitor.vue（C-G8 归 FE-6）
- 未动 GEOAnalyze.vue / GEOOptimize.vue（C-G5 归 BE-4+FE-5）
- 未动密码/登录/支付逻辑；未删改 QA复验- 测试数据
- 仅 `git add <单路径>` 显式添加本人路径文件，无 `git add .` / `commit -a` / amend

## 交付物
- 代码：`d6518387`（7 files changed）
- 新增测试：`citationCheckErrorStatus.spec.ts`(3) / `aiTrackerDrawerSwitchLabel.spec.ts`(3)
- 门禁：commit 时 `[门禁] 通过 29 项，不通过 0 项`
