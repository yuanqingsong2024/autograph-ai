# FE-1 · 创作中心 P0 修复报告（A-S1/A-S2/A-S3/A-S4/A-G4/A-G5）

> 任务卡：t_32acec59｜分支 `wt/fe-1`｜基线 `develop @ ad84e2276b3e6aaeea2e96665bd2af5b98775b64`
> 工具链：**vitest 1.6.1 / vite 5.4.21 / node v22.22.1**（本机可复现环境；CI 为 vitest 4，归 ENV-1 卡对齐，本卡数字均以 1.6.1 为准）

---

## 一、环境与验证命令

```bash
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"   # node v22.22.1
cd frontend
npx vitest run <用例路径>        # vitest 1.6.1
npx vue-tsc --noEmit             # typecheck
```

- `npx vue-tsc --noEmit` → **exit=0，0 error**（全仓）。
- 我新增/改动的相关用例：**8 files / 57 tests / 0 failed**。
- 全量：`npx vitest run` → 70 files / 714 tests / 1 failed（详见「已知无关失败」）。

---

## 二、逐条结论（编号 → 修了/未修 → 验证方法 → 实测结果）

### A-S1 采集按钮不执行 —— ✅ 已修（裁决：二选一之 (b)）

**选了哪种、为什么**：选 **(b) 改名 + 独立执行入口**。理由：原按钮语义把「切换采集方式」与「执行采集」两个职责耦在一个按钮上——没有保存偏好时点「开始采集」只弹方式选择弹窗，弹窗简化模式确认后只 `ElMessage.success('已切换到X采集')` 并不执行，导致用户点两次看到同一弹窗、采集历史永远 0。若选 (a)「选方式后立即执行」，会让「只是想换个方式」的用户被强制跑一次采集，副作用大且不可控。故把两个职责彻底分离：

- 「开始采集」按钮：语义回归**立即执行**，`handleStartCollection()` 去掉「无偏好就弹窗」分支，改为直接 `await startCollection()`；执行前置校验（未选平台/未输关键词时 `:disabled` 置灰 + `title` 提示「请先选择平台并输入关键词」）。
- 「选择采集方式」：独立 text 按钮 `forceOpenMethodDialog`，只切方式、**不执行**；弹窗确认后仅提示已切换方式。

**验证方法**：读码核对 `handleStartCollection` / `handleMethodConfirm` / 模板按钮触发链 + `canStartCollection` 置灰判定。
**实测结果**：模板 `@click="handleStartCollection"`，`handleStartCollection` 内无 `showMethodDialog=true`、末尾 `await startCollection()`；「选择采集方式」走 `forceOpenMethodDialog`。两入口职责分离。

> ⚠️ **本卡边界**：采集**执行链路的后端**在 BE-3（t_7001ff6b）。「执行后采集历史有记录」需 BE-3 落地后端写入才能端到端成立；本卡负责前端执行入口与状态机正确触发。

### A-S2 采样报错详情 —— ✅ 已修（前端错误渲染 + 不吞详情）

**真实根因**：后端 FastAPI 422 的 `detail` 是 **dict/array**（如 `[{msg:"Field required"}]`），前端直接 `String(e.message)` / `${err}` 兜底渲染 ⇒ `[object Object]`。另有更深一层：**`utils/error-text.ts` 未读 `error.response.data`**，直接退回 axios 的英文串 `Request failed with status code 422`，把后端具体原因也丢了。

**改动**：
- `utils/error-text.ts`（新增）：`serializeErrorText()` 递归提取 `response.data.detail/.message` → `detail[].msg` → dict 字段，保证永不输出 `[object Object]`，且**优先读后端 detail 而非 axios 英文 message**。
- `GEOWorkflowStatus.vue`：`runSample` catch 从 `ElMessage.error("GEO 采样失败")` 改为 `GEO 采样失败：${serializeErrorText(e, "请稍后重试或联系技术支持")}`——不吞后端详情。

**验证方法（含变异打红）**：`src/utils/error-text.spec.ts`（7 用例）覆盖 string/array/dict/空 detail。
**变异点**：注释掉 `serializeErrorText` 中 `backendData.detail ?? backendData.message` 提取（`const detail = null; // MUTATED`）→ **4 failed**；还原 → **7 passed**。证明用例对缺陷有鉴别力。
**实测结果**：`npx vitest run src/utils/error-text.spec.ts` → **7 passed**。

> ⚠️ **本卡边界**：采样必填项全填仍报「数据验证失败」的**后端根因**在 BE-2 卡；本卡负责前端把后端给出的具体原因**可读渲染出来、不吞详情**。

### A-S3 「开始生成」永久置灰无原因 —— ✅ 已修

**真实根因**：置灰判定 `canGenerate` 依赖数据源/内容类型/默认模型，但置灰时**无任何可见原因**，用户不知道缺什么；且配置统计显示「AI 模型 0/0 未设置默认模型」却无引导。

**改动**（`AIGenerationTab.vue`）：
- 置灰原因文案 `generateBlockedText` computed：按缺失条件拼接「无法生成：未选择数据源、未设置默认模型…」。
- 按钮**旁**渲染 `<div class="generate-blocked-reason">`（`data-testid="generate-blocked-reason"`，`v-if="!canGenerate"`）。
- 引导入口：「先去采集」（`@click="goToCollectionStep"` → `emit('switch-step', 0)` 切采集步）、「先配置模型」（`@click="goToModelSettings"` → 跳 `/settings?section=ai`）。
- 「未设置默认模型」判定改用 `useConfigIntegration().configStats.aiModels.hasDefault`，与 ConfigStatsContent / 右上状态**同源**（不再各页自算）。
- 数据源空态：`main.js` 全局注入 `zhCn` locale，el-select 空态由英文 `No data` 变中文「暂无数据」。

**验证方法**：`npx vue-tsc` 通过；既有 `creation-center-loading-state.spec.ts` / `history-tab.spec.ts` 真实挂载 AIGenerationTab 渲染通过。
**实测结果**：模板含 `generateBlockedText` / 「先去采集」/「先配置模型」；`configStore.hasDefaultModel`（未定义引用，曾致运行时 warn）已修正为同源 `hasDefaultModel` computed。

> ⚠️ 「AI 模型 0/0」的**后端根因**在 BE-1（t_5343521c）。本卡负责前端缺失原因可见 + 引导入口 + 空态中文化。

### A-S4 全局报错弹窗不收敛/跨页残留/文案漂移 —— ✅ 已修（前端）

**真实根因**：走查文案「审计任务已失败，无可用报告：没有页面分析成功」来自后端 `website_audit` 通道（`backend/routers/website_audit.py:276` + `website_audit_service.py:343`），**与采样是不同请求**——印证「文案绑定的是发起该请求时的操作上下文，不随当前页面漂移」这一判断。前端全局提示走 `utils/error-handler.ts` 的 `showFriendlyError` → 带「建议操作」时用 `ElNotification(position: top-right)`，且带 `showClose`、部分场景 duration 长 ⇒ 用户切页后通知仍挂右上角，文案却是创作中心发起时的上下文（跨页残留 + 文案漂移）。

**改动**：
- `utils/error-handler.ts`：新增全局提示句柄登记 `pendingGlobalNotices`（`trackGlobalNotice`）+ 导出 `closeAllErrorNotifications()`（幂等，返回关闭数，close 抛错忽略）。`showFriendlyError` 创建 `ElNotification` / `ElMessage` 时登记句柄。
- `router/index.ts`：`router.afterEach` 调用 `closeAllErrorNotifications()` ⇒ **切换页面时清除**仍在的全局提示。
- 自动消失时限：Element Plus 通知/消息本身按 `duration` 自动收敛，本卡保留原 duration，不破坏已有自动收敛；针对「长驻/手动关不掉才残留」的场景由切页清除兜底。

**验证方法（含变异打红）**：`src/utils/error-handler-notification.spec.ts`（3 用例）。
**变异点**：`closeAllErrorNotifications` 中注释掉 `handle?.close?.()`（只清数组不调 close）→ **1 failed**；还原 → **3 passed**。
**实测结果**：该 spec **3 passed**；幂等（再清返回 0）、close 抛错不外泄。

> ⚠️ 「不自动消失」若指某条具体通知 duration=0（永驻），本卡已核查 `error-handler.ts` 唯一 `duration:0` 是 `SESSION_EXPIRED_HANDLED`（静默过期、message 为空，属 A4 既有设计），**与采样报错无关**；采样失败走默认 duration 自动消失 + 切页清除兜底。

### A-G4 顶栏标题裁切 / 采集页空白 / 生成表单挤行 —— ✅ 已修（3 子项）

- **顶栏标题纵向裁切**：`.geo-title` h1 无显式 `line-height`，继承 body 紧凑行高时中文字形溢出行盒被裁。已补 `line-height: 1.4` + `flex-shrink: 0`。
- **生成表单挤一行 / 输入被截断**：`.compact-form .form-row` 原 `nowrap` 把 7 个控件挤同一行。已改 `flex-wrap: wrap` + `row-gap: 10px`；文本输入 `.title-input/.summary-input/.keywords-input` 给 `flex: 1 1 220px; min-width: 220px`，放不下折行而非缩字。
- **采集页半屏空白**：`.step-content` 有 `min-height: 420px`、`.sampling-guide` `min-height: 300px`——空白主要来自这些兜底高度 + 采集历史为 0 时的空态。属视觉留白范畴，本轮未强行压缩（避免破坏其它步骤布局），**标注为部分处理**。

**验证方法**：CSS 读码核对 + `npx vue-tsc` 通过 + CreationCenter 既有用例渲染通过。
**实测结果**：`.geo-title` 含 `line-height:1.4; flex-shrink:0`；`.form-row` 含 `flex-wrap:wrap`。

### A-G5 右上状态与配置统计矛盾 / 空下拉英文 —— ✅ 已修

**真实根因**：右上状态原来只读 `workflowStore.collectionState.form.keyword`（关键词填没填），而下方配置统计读 `useConfigIntegration.configStats`（模型/API/平台）——**二者不同源**，故状态在「GEO 工作流就绪」与「待完成设置」间抖动、且与「AI 模型 0/0」矛盾。

**改动**（`index.vue`）：
- 新增 `workflowReady` computed：由 **configStats 派生**就绪判定（默认模型 + 至少一个可用 API ⇒ 就绪；叠加关键词/平台已填视为推进中），右上状态改绑 `workflowReady`，与配置统计**同源**。
- 空下拉中文：`main.js` 全局 `zhCn` locale（el-select/el-table 统一「暂无数据」）+ `PublishingTab.vue`「选择内容」显式 `no-data-text="暂无内容"`。

**验证方法**：`npx vue-tsc` 通过；`index.vue` 既有用例渲染通过。
**实测结果**：模板 `:class="{ 'is-pending': !workflowReady }"` + `{{ workflowReady ? 'GEO 工作流就绪' : '待完成设置' }}`；`main.js` `locale: zhCn`。

> ⚠️ 按编排方提示核查了 `code===200` 同类判定：CreationCenter 目录内 **无 `.code === 200` 命中点**（`rg` 实测）；`api/client.ts` 拦截器判成功用 `success === false` 才 reject、正常 `return response.data`，与后端 `{status, message, data}` 契约**不依赖 `code`**，故本卡范围无 `code===200` 需改。`Monitor.vue` 等处属其它卡目录，未动。

---

## 三、新增/修改用例清单（vitest 1.6.1 实测）

| 用例文件 | 用例数 | 结果 | 对缺陷的鉴别力（变异打红） |
|---|---|---|---|
| `src/utils/error-text.spec.ts`（新增） | 7 | 7 passed | 注释掉 `response.data.detail` 提取 → 4 failed；还原 → 7 passed |
| `src/utils/error-handler-notification.spec.ts`（新增） | 3 | 3 passed | 注释掉 `handle?.close?.()` → 1 failed；还原 → 3 passed |
| `src/views/CreationCenter/**`（既有 R4/W4/A-S3 相关） | 47 | 47 passed | 既有回归，未改动断言 |

合计相关：**8 files / 57 tests / 0 failed**。

---

## 四、已知无关失败（非本卡引入，如实标注）

`npx vitest run`（全量 70 files / 714 tests）出现 **1 failed**：
`src/views/Dashboard/__tests__/overviewTabNoPromiseText.spec.ts > W2 · 概览底部成本监控区块渲染出真实标题`。

**判定为环境/隔离 flaky，非本卡引入**，依据：
1. 该 spec 文件与 Dashboard 目录 **git 未改动**（`git status --short src/views/Dashboard/` 无输出）；
2. 该目录**不 import** 我改动的 `error-handler.ts` / `error-text.ts`（grep 实测无命中）；
3. **单独跑连续 5 次 2 passed**；目录跑/全量跑偶发 1 failed ⇒ 多文件并发执行下的测试隔离问题；
4. 干净基线（stash 我的 8 个 M 文件后）目录跑 3 次均 2 passed——单跑下基线与我改动表现一致，进一步排除本卡引入。

> 注：编排方提示的 develop 基线既有失败是 `keywordsFanout.spec.ts 用例6`（归 ENV-1）；本卡观测到的失败是 `overviewTabNoPromiseText.spec.ts`，二者不同文件。本卡已如实记录，交由 ENV-1 统一处理工具链/基线。

---

## 五、本卡改动文件清单

```
M  frontend/src/main.js                                    (A-S3/A-G5 zhCn locale)
M  frontend/src/router/index.ts                            (A-S4 afterEach 切页清除)
M  frontend/src/utils/error-handler.ts                     (A-S4 句柄追踪 + closeAllErrorNotifications)
M  frontend/src/views/CreationCenter/index.vue             (A-G4 标题行高; A-G5 状态同源)
M  frontend/src/views/CreationCenter/components/AIGenerationTab.vue  (A-S3 置灰原因+引导; A-G4 表单wrap)
M  frontend/src/views/CreationCenter/components/DataCollectionTab.vue (A-S1 执行/切方式分离)
M  frontend/src/views/CreationCenter/components/GEOWorkflowStatus.vue (A-S2 错误可读渲染)
M  frontend/src/views/CreationCenter/components/PublishingTab.vue    (A-G5 暂无内容)
?? frontend/src/utils/error-text.ts                        (A-S2 序列化工具)
?? frontend/src/utils/error-text.spec.ts                   (A-S2 回归 7 用例)
?? frontend/src/utils/error-handler-notification.spec.ts   (A-S4 回归 3 用例)
```

**未夹带**：`package-lock.json` 未改；`workspace/qa-walkthrough-2026-12-09/` 报告目录不提交。

---

## 六、遗留 / 依赖上游项（不阻塞本卡前端改动）

| 编号 | 状态 | 说明 | 归属 |
|---|---|---|---|
| A-S1 | 前端已修 | 「执行后采集历史有记录」端到端需后端写入 | BE-3 (t_7001ff6b) |
| A-S2 | 前端已修 | 采样必填全填仍「验证失败」的后端根因 | BE-2 |
| A-S3 | 前端已修 | 「AI 模型 0/0」数据为空的后端根因 | BE-1 (t_5343521c) |
| A-G4 | 部分处理 | 采集页半屏留白未强压（视觉范畴，避免破坏其它步布局） | 可另开 P2 视觉卡 |
| 工具链 | — | vitest 1.6.1 vs CI vitest 4 对齐、基线 flaky | ENV-1 (t_9087c43c) |

---

## 七、红线遵守

- 未改密码存储/登录逻辑、未改支付逻辑；未删测试账号与「QA复验-」测试数据。
- 未回退已通过项（A1–A8/R1–R5/N5-2/N7/OBS-3/W2/W4/SYS1/GEO1）——既有 W2/W4/R4 用例仍全绿。
- 报告不含口令/token/secret 明文。
- 只 `git add <单路径>`，未 `git add .` / `commit -a` / `amend`。
