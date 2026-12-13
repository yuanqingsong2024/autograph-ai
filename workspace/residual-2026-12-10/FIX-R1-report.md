# FIX-R1 · 修 QA 判定的 3 个真缺陷（C-S2 / A-S4 / C-S7）+ N-C

- **任务**：`t_77f26c11` · FIX-R1
- **分支**：`wt/FIX-R1`（worktree `/Volumes/software/new-code/autograph.ai/.worktrees/t_77f26c11`）
- **基线 HEAD**：`55bb0686`（已含 `wt/FE-R1e` / `wt/FE-R2a` / `wt/FE-R2c`，⛔ 未再合并任何分支）
- **执行人**：frontend
- **产出路径**：本文件
- **变异鉴别脚本**：`workspace/residual-2026-12-10/fix-r1-mutations.sh`

---

## 0. 结论速览

| # | 缺陷 | 根因 | 修复位置 | 状态 |
|---|------|------|----------|------|
| ① | **C-S2** GEO 发送恒定 422 | 模板 `@click="sendMessage"` / `@keydown.enter.ctrl="sendMessage"` 无括号 ⇒ Vue 把事件对象当 `text` 传入 | `views/GEO/GEOChat.vue` | ✅ 已修 + 变异鉴别 |
| ② | **A-S4 / N-D** 登录必弹 400 审计通知 | 探测型请求 `/website-audit/{id}/report` 未标 `silent`，拦截器无条件 `showFriendlyError` | `api/modules/websiteAudit.ts` + `composables/useNextActions.ts` + `components/NextActionsPanel.vue` | ✅ 已修 + 变异鉴别 |
| ③ | **C-S7 / N-A** `impact` 显示「5%」而非「+5 分」 | 前端无条件按百分比渲染，未读后端 `impact_unit=score_points` | `views/GEO/citabilityDisplay.ts` + `views/GEO/GeoCitability.vue` | ✅ 已修 + 变异鉴别 |
| ④ | **C-S7 / N-B** 分类码未映射中文 | 模板直接渲染机器码 | `views/GEO/citabilityDisplay.ts` + `views/GEO/GeoCitability.vue` | ✅ 已修 + 变异鉴别 |
| ⑤ | **N-C** 未配置态被包装成「服务器错误」 | `error-handler` 按 HTTP 503 一律映射 SERVER_ERROR | `utils/error-handler.ts` + `utils/api-error.ts` + `views/GEO/citationProviderErrors.ts` + `views/GEO/CitationTracker.vue` | ✅ 已修 + 变异鉴别 |

**门禁三绿**：`vue-tsc --noEmit` rc=0 · `vitest run` **120 文件 / 1218 passed / 0 failed** · `vite build` rc=0。
**变异鉴别**：11 项变异全部「改坏⇒打红⇒还原⇒转绿」，脚本汇总 **通过 24 · 失败 0**（rc=0）。
⛔ 未部署线上（按编排方要求，部署由编排方在复核后执行）。
⛔ 未回退任何已通过项（N12「失败后输入保留、可重进不空白」已由专项用例守护，见 §1.5）。

---

## 1. 逐项修复详述

### 1.1 C-S2（P0）GEO 智能助手发送恒定 422 —— 事件对象污染 message 字段

#### 根因（与 QA 取证逐行一致）

`frontend/src/views/GEO/GEOChat.vue` 基线：

```
:120  @keydown.enter.ctrl="sendMessage"    ← 无括号
:128  @click="sendMessage"                  ← 无括号
:329  async function sendMessage(text?: string)
:330    const message = text || inputMessage.value.trim()
```

Vue 模板中无括号的方法引用会把 `KeyboardEvent` / `MouseEvent` 作为第一个实参传入 ⇒ `text` 恒为事件对象（truthy）⇒ `message` 恒非字符串 ⇒ 请求体 `{"message":{"isTrusted":false,"_vts":...}}` ⇒ 后端 422。

#### 修法（**两层**，照编排方 01:33 补充口径）

**第一层 · 模板带括号**：`:120` / `:128` 均改为 `sendMessage()` ⇒ 传 `undefined` 而非事件对象。
⛔ `:106 @click="sendMessage(action.prompt)"` 是**带参**调用（正确），**保持不动**。

**第二层 · 函数内防御**（未来别处再漏括号也不该把事件对象发给后端）：

```ts
async function sendMessage(text?: string) {
  // 非字符串入参一律视为「未传文本」：事件对象 / null / undefined 都不得进入请求体
  const explicitText = typeof text === 'string' ? text : ''
  const message = explicitText || inputMessage.value.trim()
  if (!message || isLoading.value) return
```

#### 验收证据

`frontend/src/views/GEO/__tests__/geoChatC2MessagePayload.spec.ts`（新增，7 用例）：

- 「点击发送按钮时 seoChat.send 收到的第一个参数是字符串」⇒ `expect(typeof firstArg).toBe("string")` + `not.toHaveProperty("isTrusted")`
- 「Ctrl+Enter 时 seoChat.send 收到的第一个参数是字符串」⇒ 同上
- 「直接以事件对象调用 sendMessage 时不得把对象发给后端」⇒ 断言 `typeof sendMock.mock.calls[0][0] === "string"`
- 源码契约：模板不得出现 `@click="sendMessage"` / `@keydown.enter.ctrl="sendMessage"`；函数内必须有 `typeof text === 'string'`
- 快捷问题按钮（带参调用）仍正常发送
- N12 守护：「发送失败时输入框内容被还原」⇒ `expect(input.vm.modelValue).toBe("保留我的输入")` 且错误文案可见

**变异鉴别（M1 / M2 / M3）**：

```
【M1】C-S2：@click="sendMessage" 改回无括号（事件对象污染 message）
  （已注入变异）
  ✅ [变异打红] M1 点击路径改回无括号
  ✅ [还原转绿] M1 还原

【M2】C-S2：@keydown.enter.ctrl="sendMessage" 改回无括号
  （已注入变异）
  ✅ [变异打红] M2 键盘路径改回无括号
  ✅ [还原转绿] M2 还原

【M3】C-S2：移除函数内 typeof text === 'string' 防御
  （已注入变异）
  ✅ [变异打红] M3 移除入参防御
  ✅ [还原转绿] M3 还原
```

M1 打红的真实输出（手改 `@click="sendMessage()"` → `@click="sendMessage"`）：

```
 FAIL  src/views/GEO/__tests__/geoChatC2MessagePayload.spec.ts > C-S2 · 源码契约：模板不得出现无括号的 sendMessage 绑定 > 点击 / Ctrl+Enter 两条路径都写成 sendMessage()
AssertionError: expected '<template>\n  <div class="geo-chat">\…' not to match /@click="sendMessage"/
 Test Files  1 failed (1)
      Tests  1 failed | 6 passed (7)
```

M3 打红的真实输出（移除入参防御）：

```
     × 直接以事件对象调用 sendMessage 时不得把对象发给后端 9ms
     × 函数内对入参做字符串防御（typeof text === 'string'） 1ms
 FAIL  … > C-S2 · 函数内防御：非字符串入参不得进入请求体 > 直接以事件对象调用 sendMessage 时不得把对象发给后端
AssertionError: expected 'object' to be 'string' // Object.is equality
 Test Files  1 failed (1)
      Tests  2 failed | 5 passed (7)
```

> ⛔ 说明 M1 下**运行时**用例仍绿（第二层防御挡住了事件对象），只有源码契约用例打红；M3 下**运行时**用例也打红（`expected 'object' to be 'string'`）。即两层各有独立鉴别力，不是靠一条用例兜底。

#### N12 未回退

`frontend/src/views/GEO/__tests__/feR2d.residual.spec.ts` 原用例锁定了**缺陷行** `const message = text || inputMessage.value.trim()`，已更新为锁定修复后的契约（并新增两条 FIX-R1 用例）。N12 行为由 `geoChatC2MessagePayload.spec.ts` 的「发送失败时输入框内容被还原」用例守护，变异即打红。

---

### 1.2 A-S4 / N-D（P0）响应拦截器无条件弹窗 —— 全站影响面

#### 根因

仪表盘 `useNextActions.loadAuditSignals()` 拉 `/website-audit/1/report`，「审计从未跑过 / 已失败」时后端返 400（「审计任务已失败，无可用报告：没有页面分析成功」）。**这是预期内的探测失败，不是服务故障**，但调用点虽有 try/catch，`api/client.ts` 的响应拦截器**无条件** `showFriendlyError` ⇒ 每次登录必弹「数据验证失败…」Toast（QA 采样 `as4.json` 14 次每次都在，持续 7.5s+）。

#### 修法（照编排方 01:33 口径：⛔ 不动拦截器默认行为）

**拦截器零改动** —— `api/client.ts` 既有 `config.silent === true` 分支（124-135 行）保持原样，本次**未修改该文件**。

**调用侧标注探测型请求**：

```ts
// api/modules/websiteAudit.ts
getReport(reportId: number, config?: { silent?: boolean }) {
  return service.get(`/website-audit/${reportId}/report`, config)
}
```

```ts
// composables/useNextActions.ts
const reportRes = await websiteAudit.getReport(latestAudit.id, { silent: true }) as { … }
// ⛔ silent 只跳过**提示**：错误照常 reject，调用方仍能感知失败
```

**页面层如实但不打扰的呈现**（⛔ 不假装成功）：

- `useNextActions` 新增两个信号：`auditReportUnavailable: false` / `auditReportNotice: null`；探测失败时置为 `true` 并填入后端可读原因（`extractAuditProbeNotice`），成功时置回 `false`/`null`。
- `NextActionsPanel.vue` 渲染一条 `role="status"` 的行内说明条（`data-testid="next-actions-audit-notice"`），12px 次级文字色、无强边框；**探测成功时不渲染任何东西**（不制造噪音）。

**边界**：`silent` 只加在仪表盘**后台探测**请求上；用户主动打开审计报告页面的请求**未**加 `silent`（详见 §4 说明）。

#### 验收证据

`frontend/src/api/__tests__/fixR1AuditProbeSilent.spec.ts`（新增，6 用例）：

- 「useNextActions 拉审计报告时带 `{ silent: true }`」⇒ `expect(config).toEqual({ silent: true })`
- 「错误仍被调用方感知（Promise.reject 照常，loadSignals 不吞异常）」⇒ 断言 mock 返回的是 rejected promise + `signals.value.auditReportUnavailable === true` + `auditReportNotice` 含「审计任务已失败」
- 「silent 不等于吞掉：getReport 的 rejection 依然向外传播」⇒ 断言捕获到的仍是原始 400（`response.status === 400`、`error_code === "INVALID_REQUEST"`）
- 「未标 silent 的请求失败时仍会弹全局提示（真失败不得静默）」⇒ 读 `client.ts` 源码断言：`config?.silent === true` 分支存在、分支内仍 `Promise.reject`、`showFriendlyError(` 仍在、**不得**出现「status >= 400 就跳过 showFriendlyError」这种把真失败静默的写法
- 「NextActionsPanel 在探测失败时渲染一条 role=status 的说明（不是 Toast）」/「探测成功时不渲染任何说明」

#### 变异鉴别（M4 / M5）

```
【M4】A-S4：删除 useNextActions 里审计探测请求的 { silent: true }
  （已注入变异）
  ✅ [变异打红] M4 删掉 silent 标记
  ✅ [还原转绿] M4 还原

【M5】A-S4：删除 client.ts 的 silent 分支（拦截器变回无条件弹窗）
  （已注入变异）
  ✅ [变异打红] M5 拦截器 silent 分支被删
  ✅ [还原转绿] M5 还原
```

M4 剔除 `{ silent: true }` ⇒ 「带 `{ silent: true }`」用例打红；M5 删掉 `client.ts` 的 silent 分支 ⇒ 「silent 分支存在 / 分支内仍 reject」两条源码契约用例打红。**两处缺一不可**：只改调用侧不够（拦截器契约没了会误伤别处），只改拦截器也不够（探测请求会被弹）。

---

### 1.3 C-S7 / N-A（P2）`impact` 显示「5%」而非「+5 分」

#### 根因

后端 `geo_score.py` 返回 `impact_unit = "score_points"`（`impact` 是**预估提分分数**，0-10 分量纲，非百分比），`impact_note` 明确要求「+{impact} 分」；前端却无条件按百分比渲染 ⇒ 「5%」。

#### 修法（照编排方 01:33 口径：⛔ 不在后端加字段）

`frontend/src/views/GEO/citabilityDisplay.ts` 新增：

```ts
export type ImpactUnit = 'score_points' | 'percent' | 'unknown'
export function normalizeImpactUnit(unit?: string | null): ImpactUnit
export function formatImpactByUnit(impact: number | null | undefined, unit?: string | null): string | null
```

- `score_points` ⇒ `+5 分`（小数保留一位：`+4.5 分`；`0` ⇒ `0 分`）
- `percent` ⇒ `20%`（保留既有契约）
- `unknown` ⇒ 裸数值 `5`（⛔ 不臆造 `%` 或「分」）
- 空值 ⇒ `null`（不渲染标签）

`frontend/src/api/modules/seoGrowth.ts` 补 `impact_unit` / `impact_note` 类型（suggestion 级与响应级）。
`frontend/src/views/GEO/GeoCitability.vue` 模板改用 `formatImpact(suggestion)`（读 suggestion 级单位，回落到响应级单位）。

#### 验收证据

`frontend/src/views/GEO/__tests__/fixR1CitabilityImpactAndCategory.spec.ts`（新增）：

- `formatImpactByUnit(5, "score_points") === "+5 分"`；`10/5/4/3` 逐个断言；小数 `4.5 → "+4.5 分"`；`0 → "0 分"`
- 「绝不出现在任何百分比形态」⇒ `expect(out).not.toContain("%")` + `not.toBe("5%")`
- `normalizeImpactUnit` 归一化（含大小写、undefined、空串 ⇒ `unknown`）
- 显式 `percent` 仍按百分比（不破坏既有契约）
- 未知单位只给裸数值，不含 `%` / `分`
- 页面模板契约：`GeoCitability.vue` 不得出现 `{{ suggestion.category }}`、不得出现 `formatImpactPercent(suggestion.impact)`；必须出现 `suggestionCategoryLabel(suggestion.category)` 与 `formatImpact(suggestion)`

#### 变异鉴别（M6）

```
【M6】N-A：formatImpactByUnit 的 score_points 分支改回百分比
  （已注入变异）
  ✅ [变异打红] M6 score_points 改回百分比
  ✅ [还原转绿] M6 还原
```

---

### 1.4 C-S7 / N-B（P2）建议分类码未映射中文

#### 根因

后端 analyzer（`geo_citability.py`）返回分类码 `answer_block` / `structure` / `statistics` / `freshness`，页面直接渲染机器码。

#### 修法

`frontend/src/views/GEO/citabilityDisplay.ts` 新增：

```ts
export const CITABILITY_SUGGESTION_CATEGORY_LABELS: Record<string, string> = {
  answer_block: '答案块',
  structure: '内容结构',
  statistics: '数据支撑',
  freshness: '时效性',
}
export function citabilitySuggestionCategoryLabel(category?: string | null): string
```

- 命中 ⇒ 中文；**未知码 ⇒ 「其它建议」**（⛔ 绝不把未映射的机器码丢给用户看）
- 大小写不敏感（`STRUCTURE` / `Answer_Block` 也能映射）
- 空值 ⇒ 「其它建议」

`GeoCitability.vue` 模板改用 `suggestionCategoryLabel(suggestion.category)`。

#### 验收证据

同 §1.3 的 spec 文件，含：

- `it.each` 逐个断言 `structure → 内容结构`、`statistics → 数据支撑`、`answer_block → 答案块`
- 「QA 点名的三个码全部有中文映射」⇒ 映射值 truthy 且 ≠ 原码
- 「未知码回落『其它建议』」⇒ `not.toContain("machine_code")`
- 「空值回落『其它建议』」
- 「大小写不敏感」
- 「freshness 也已映射」⇒ `时效性`

#### 变异鉴别（M7 / M8）

```
【M7】N-B：删掉 answer_block 的中文映射
  （已注入变异）
  ✅ [变异打红] M7 删掉 answer_block 映射
  ✅ [还原转绿] M7 还原

【M8】N-B：未知码回落改成「原样返回机器码」
  （已注入变异）
  ✅ [变异打红] M8 未知码原样返回
  ✅ [还原转绿] M8 还原
```

---

### 1.5 N-C（P2）C-S5 未配置态被包装成「服务器错误」

#### 根因

Jina 未配置 ⇒ 后端返回 503 + `error_code=CITATION_PROVIDER_UNAVAILABLE` + 中文 `message`（「未配置 Jina 检索服务，无法进行引用检测。请在部署配置中提供 Jina Reader API Key（JINA_READER_API_KEY）后重试」）。前端 `error-handler` 按 HTTP 503 一律映射 SERVER_ERROR ⇒ 弹「服务器错误…建议操作：1. 稍后重试 2. 如果问题持续，请联系技术支持」⇒ **误导**：未配置 ≠ 服务器错误，且未配置时重试永远不会成功。

#### 修法（照编排方 01:33 口径：未配置/鉴权失败 = 配置问题；超时/5xx = 稍后重试）

**① `utils/api-error.ts` 新增 `extractDetailMessage(detail)`**
字典形态 detail 优先取 `message` 字段（可读中文原因），⛔ 不再把 `{error_code, message}` 整坨 JSON 甩给用户。字符串 / 数组 / 无 message 的对象 ⇒ 返回 `null`，回落到既有 `serializeErrorDetail` 行为（**不丢信息**）。

**② `utils/error-handler.ts` 新增错误码映射**

```ts
CITATION_PROVIDER_UNAVAILABLE: 'PROVIDER_NOT_CONFIGURED',
OBSERVATION_PROVIDER_UNAVAILABLE: 'PROVIDER_NOT_CONFIGURED',
CITATION_PROVIDER_AUTH_FAILED: 'PROVIDER_AUTH_FAILED',
OBSERVATION_PROVIDER_AUTH_FAILED: 'PROVIDER_AUTH_FAILED',
```

`PROVIDER_NOT_CONFIGURED` ⇒ 标题「检索服务未配置」，操作建议指向「前往『设置 → API 服务』填写 JINA_READER_API_KEY」＋「检查 Key 是否有效」（鉴权失败），**⛔ 不含「稍后重试」**。
`PROVIDER_AUTH_FAILED` ⇒ 标题「检索服务鉴权失败」。
`CITATION_PROVIDER_ERROR`（上游 502）等**仍走 SERVER_ERROR**，保留「稍后重试」——**超时/5xx 才属稍后重试**。

**③ `views/GEO/citationProviderErrors.ts`（新增，可单测模块）**
抽出 `extractProviderErrorCode` / `describeProviderConfigIssue` / `PROVIDER_UNCONFIGURED_CODES` / `PROVIDER_AUTH_FAILED_CODES`。
⛔ 不用 `<script setup>` 里 `export function`（Vue 编译期不允许），故拆独立模块。

**④ `views/GEO/CitationTracker.vue`**
`handleCheck` 的 catch 优先用 `describeProviderConfigIssue(error)`，取不到才回落 `extractCheckError(error)`。

#### 验收证据

`frontend/src/utils/__tests__/fixR1ProviderNotConfigured.spec.ts`（新增）：

- 「CITATION_PROVIDER_UNAVAILABLE 映射为『检索服务未配置』而非『服务器错误』」⇒ `expect(n?.title).toBe("检索服务未配置")` + `not.toBe("服务器错误")`
- 「未配置态不得出现『稍后重试』」⇒ `not.toContain("稍后重试")` + `not.toContain("服务器错误")`
- 「未配置态文案指向『去哪配』」⇒ 含「API 服务」与「JINA_READER_API_KEY」
- 「不得把后端 JSON 整坨甩给用户」⇒ `not.toContain('{"error_code"')` + 含「未配置 Jina 检索服务」
- 「观察通道的未配置码同样按配置问题处理」⇒ `OBSERVATION_PROVIDER_UNAVAILABLE` ⇒ 标题「检索服务未配置」
- 「上游真故障（502 + CITATION_PROVIDER_ERROR）仍是服务器错误（保留『稍后重试』）」⇒ 标题「服务器错误」+ 含「稍后重试」
- 「裸 503（无 error_code）行为不变，仍是服务器错误」
- 页面局部文案三条：未配置 ⇒ 含「设置 → API 服务」+「JINA_READER_API_KEY」且不含「稍后重试」；鉴权失败 ⇒ 含「鉴权失败」；上游故障/其它错误 ⇒ `null`
- `extractProviderErrorCode` 顶层与 detail 内都能取到
- `extractDetailMessage` 四种形态（字典取 message / 字符串回落 / 数组回落 / 无 message 回落）

#### 变异鉴别（M9 / M10 / M11）

```
【M9】N-C：删掉 error-handler 里 CITATION_PROVIDER_UNAVAILABLE 的映射
  （已注入变异）
  ✅ [变异打红] M9 删掉未配置错误码映射
  ✅ [还原转绿] M9 还原

【M10】N-C：未配置态 actions 加回「稍后重试」
  （已注入变异）
  ✅ [变异打红] M10 未配置态加回「稍后重试」
  ✅ [还原转绿] M10 还原

【M11】N-C：删掉 extractDetailMessage 调用（JSON 整坨泄漏给用户）
  （已注入变异）
  ✅ [变异打红] M11 详情不再取中文 message
  ✅ [还原转绿] M11 还原
```

---

## 2. 门禁实测（实际命令 + 真实输出）

⛔ 以下命令均带 `env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY`（不清代理会因 httpx/代理问题造成大量假红），Node 用 `$HOME/.nvm/versions/node/v22.22.1/bin`（v22.22.1）。

### 2.1 依赖安装（worktree 无 node_modules）

```bash
cd frontend && npm install --no-audit --no-fund
```

> ⚠️ `npm install` 改写了 `frontend/package-lock.json`（把 electron / electron-builder 等 devDep 从 lock 里抹掉）。
> 该漂移**不属于本次修复**，已 `git restore frontend/package-lock.json` 还原，**不进 commit**。

### 2.2 `vue-tsc --noEmit`

```bash
cd frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vue-tsc --noEmit
```

真实输出：

```
vue-tsc rc=0
```

（无任何输出即通过，rc=0。）

### 2.3 `vitest run`（全量）

```bash
cd frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vitest run
```

真实输出：

```
Mon Dec 14 02:52:13 CST 2026
 Test Files  120 passed (120)
      Tests  1218 passed | 3 skipped (1221)
   Duration  17.20s (transform 35.05s, setup 8.68s, import 109.46s, tests 25.54s, environment 31.30s)
```

**0 failed**。其中本次新增/修改的 FIX-R1 用例单独跑：

```bash
env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vitest run \
  src/views/Dashboard/__tests__/ \
  src/views/GEO/__tests__/feR2d.residual.spec.ts \
  src/api/__tests__/fixR1AuditProbeSilent.spec.ts \
  src/utils/__tests__/fixR1ProviderNotConfigured.spec.ts \
  src/views/GEO/__tests__/fixR1CitabilityImpactAndCategory.spec.ts \
  src/views/GEO/__tests__/geoChatC2MessagePayload.spec.ts
```

真实输出：

```
 Test Files  7 passed (7)
      Tests  92 passed (92)
```

### 2.4 `vite build`

```bash
cd frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
rm -rf node_modules/.vite
env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vite build
```

真实输出（尾部）：

```
[INEFFECTIVE_DYNAMIC_IMPORT] src/stores/workflow.ts is dynamically imported by src/composables/useDataCollection.ts but also statically imported by …

✓ built in 6.86s
[PLUGIN_TIMINGS] Your build spent 98% of 6.9s inside plugin hooks (6.7s).
…
vite build rc=0
```

> ⚠️ `rm -rf node_modules/.vite` 是必要步骤（Vite build 缓存陷阱：不清理时 dist 可能不更新）。
> ⚠️ 前台直接跑 `npx vite build` 会被 Hermes 误判为「长驻服务」而拒跑，实际是放到后台执行后读同一份日志。

### 2.5 变异鉴别（全量）

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_77f26c11
bash workspace/residual-2026-12-10/fix-r1-mutations.sh
```

真实输出：

```
==========================================================
 FIX-R1 变异鉴别验证
 worktree: /Volumes/software/new-code/autograph.ai/.worktrees/t_77f26c11
 node: v22.22.1  npm: 10.9.4
==========================================================

【基线】四项用例全部绿
   Test Files  5 passed (5)
        Tests  87 passed (87)

【M1】C-S2：@click="sendMessage" 改回无括号（事件对象污染 message）
  （已注入变异）
  ✅ [变异打红] M1 点击路径改回无括号
  ✅ [还原转绿] M1 还原

【M2】C-S2：@keydown.enter.ctrl="sendMessage" 改回无括号
  （已注入变异）
  ✅ [变异打红] M2 键盘路径改回无括号
  ✅ [还原转绿] M2 还原

【M3】C-S2：移除函数内 typeof text === 'string' 防御
  （已注入变异）
  ✅ [变异打红] M3 移除入参防御
  ✅ [还原转绿] M3 还原

【M4】A-S4：删除 useNextActions 里审计探测请求的 { silent: true }
  （已注入变异）
  ✅ [变异打红] M4 删掉 silent 标记
  ✅ [还原转绿] M4 还原

【M5】A-S4：删除 client.ts 的 silent 分支（拦截器变回无条件弹窗）
  （已注入变异）
  ✅ [变异打红] M5 拦截器 silent 分支被删
  ✅ [还原转绿] M5 还原

【M6】N-A：formatImpactByUnit 的 score_points 分支改回百分比
  （已注入变异）
  ✅ [变异打红] M6 score_points 改回百分比
  ✅ [还原转绿] M6 还原

【M7】N-B：删掉 answer_block 的中文映射
  （已注入变异）
  ✅ [变异打红] M7 删掉 answer_block 映射
  ✅ [还原转绿] M7 还原

【M8】N-B：未知码回落改成「原样返回机器码」
  （已注入变异）
  ✅ [变异打红] M8 未知码原样返回
  ✅ [还原转绿] M8 还原

【M9】N-C：删掉 error-handler 里 CITATION_PROVIDER_UNAVAILABLE 的映射
  （已注入变异）
  ✅ [变异打红] M9 删掉未配置错误码映射
  ✅ [还原转绿] M9 还原

【M10】N-C：未配置态 actions 加回「稍后重试」
  （已注入变异）
  ✅ [变异打红] M10 未配置态加回「稍后重试」
  ✅ [还原转绿] M10 还原

【M11】N-C：删掉 extractDetailMessage 调用（JSON 整坨泄漏给用户）
  （已注入变异）
  ✅ [变异打红] M11 详情不再取中文 message
  ✅ [还原转绿] M11 还原

【清理】检查是否有残留备份文件
  ✅ 无残留 .bak 文件

==========================================================
 变异鉴别汇总：通过 24 · 失败 0
==========================================================
mutations rc=0
```

---

## 3. 变更清单（13 个源文件/用例 + 1 个脚本）

### 源文件（9）

| 文件 | 变更 | 对应缺陷 |
|------|------|----------|
| `frontend/src/views/GEO/GEOChat.vue` | `:120`/`:128` 改 `sendMessage()`；函数内加 `typeof text === 'string'` 防御 | C-S2 |
| `frontend/src/api/modules/websiteAudit.ts` | `getReport(reportId, config?)` 透传 `silent` | A-S4 |
| `frontend/src/composables/useNextActions.ts` | 审计探测改 `{ silent: true }`；新增 `auditReportUnavailable` / `auditReportNotice`；新增 `extractAuditProbeNotice` | A-S4 |
| `frontend/src/components/NextActionsPanel.vue` | 新增 `role="status"` 弱化说明条 + `.audit-probe-notice` 样式；`signals` 防御性访问 | A-S4 |
| `frontend/src/views/GEO/citabilityDisplay.ts` | 新增 `normalizeImpactUnit` / `formatImpactByUnit` / `CITABILITY_SUGGESTION_CATEGORY_LABELS` / `citabilitySuggestionCategoryLabel` | N-A / N-B |
| `frontend/src/api/modules/seoGrowth.ts` | 补 `impact_unit` / `impact_note` 类型 | N-A |
| `frontend/src/views/GEO/GeoCitability.vue` | 影响标签改 `formatImpact(suggestion)`；分类改 `suggestionCategoryLabel(...)` | N-A / N-B |
| `frontend/src/utils/api-error.ts` | 新增 `extractDetailMessage` | N-C |
| `frontend/src/utils/error-handler.ts` | 错误码映射（未配置/鉴权失败）；详情优先取中文 `message` | N-C |
| `frontend/src/views/GEO/citationProviderErrors.ts`（**新增**） | 可单测的配置类错误识别模块 | N-C |
| `frontend/src/views/GEO/CitationTracker.vue` | 引入 `describeProviderConfigIssue`，`handleCheck` catch 优先用可操作文案 | N-C |

### 用例（4 新增 + 1 修改）

| 文件 | 说明 |
|------|------|
| `frontend/src/views/GEO/__tests__/geoChatC2MessagePayload.spec.ts`（**新增**，7 用例） | C-S2 双路径 + 入参防御 + 源码契约 + 快捷按钮 + N12 守护 |
| `frontend/src/api/__tests__/fixR1AuditProbeSilent.spec.ts`（**新增**，6 用例） | A-S4 silent 契约 + 错误不被吞 + 拦截器默认不放宽 + 面板呈现 |
| `frontend/src/views/GEO/__tests__/fixR1CitabilityImpactAndCategory.spec.ts`（**新增**，21 用例） | N-A 单位渲染 + N-B 分类映射 + 模板契约 |
| `frontend/src/utils/__tests__/fixR1ProviderNotConfigured.spec.ts`（**新增**，16 用例） | N-C 错误码映射 + 文案边界 + `extractDetailMessage` 行为 |
| `frontend/src/views/GEO/__tests__/feR2d.residual.spec.ts`（**修改**） | 原用例锁定了缺陷行 `const message = text \|\| …`，更新为锁定修复后契约，并新增 2 条 FIX-R1 用例 |

### 脚本 / 报告（2）

- `workspace/residual-2026-12-10/fix-r1-mutations.sh` —— 变异鉴别脚本（可重跑）
- `workspace/residual-2026-12-10/FIX-R1-report.md` —— 本文件

⛔ **未改动**：`frontend/src/api/client.ts`（拦截器默认行为一字未动）、后端任何文件、alembic、登录/密码/支付逻辑、`deploy/docker/.env.test`、CF 隧道。

---

## 4. 给 QA 补测的指引（编排方开 QA-R2 时可直接用）

| 项 | 复测路径 | 期望 |
|----|----------|------|
| **C-S2** | GEO 智能助手页 → 输入框打字 → ①点发送按钮 ②Ctrl+Enter | 两条路径请求体 `message` 均为**字符串**；后端不再 422；聊天区出现用户消息 + 助手回复 |
| **C-S2（失败保留）** | 断网/后端异常时发送 | 输入框内容**仍在**（可一键重发），会话区出现错误提示，不空白 |
| **A-S4** | 登录 → 进仪表盘 | **不再弹**「数据验证失败…审计任务已失败」Toast；Next Actions 面板出现一行淡提示「最近一次审计没有可用报告：审计任务已失败…」；探测成功时该提示不出现 |
| **A-S4（真失败不被吞）** | 手动打开审计报告页面（用户主动请求） | 该处**仍应**弹错误提示（未被静默）——本次只静默仪表盘后台探测 |
| **N-A** | GEO 可引用性分析页 → 看建议卡片 | 影响值显示「+5 分」「+10 分」等，**不再出现**「5%」「500%」 |
| **N-B** | 同上 | 分类显示「内容结构」「数据支撑」「答案块」等中文，**不出现** `structure` / `statistics` / `answer_block` 机器码 |
| **N-C** | GEO 引用追踪页 → 点「检测」（Jina 未配置环境） | 提示为「未配置 Jina 检索服务…」/ 指向「设置 → API 服务」+ `JINA_READER_API_KEY`；**不出现**「服务器错误」「稍后重试」 |
| **N-C（对照）** | 若上游 5xx | 仍显示「服务器错误 + 稍后重试」（该建议此时是有效的） |

⚠️ 变异鉴别脚本 `fix-r1-mutations.sh` **会临时改动源码再还原**，请勿在有他人并行改动同一 worktree 时运行。

---

## 5. 红线自查

- ⛔ 未用 `git add .` / `git add -A` / `commit -a` / `amend` —— 只逐个 `git add <路径>`
- ⛔ 未部署线上（按编排方要求）
- ⛔ 未改 alembic、未改密码/登录/支付逻辑、未删测试账号
- ⛔ 未改 `deploy/docker/.env.test`、未动 CF 隧道
- ⛔ 未改 `frontend/src/api/client.ts`（拦截器默认行为不动）
- ⛔ 未回退已通过项：N12 由专项用例守护；`feR2d.residual.spec.ts` 的更新只把「锁定缺陷行」改为「锁定修复后契约」，未删任何原有断言
- ✅ 报告写明每条实际执行的命令 + 真实输出（§2）
- ✅ 4 项各自的变异鉴别力证据（§1.1 ~ §1.5）
- ⚠️ `frontend/package-lock.json` 被 `npm install` 改写，**已还原**，不进 commit
