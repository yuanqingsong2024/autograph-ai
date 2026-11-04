# CI-03 · Frontend：修 TS 编译错误 + Playwright webServer 超时

- 任务卡：`t_e4e6c3ef`（CI-03 · Frontend）
- 工作目录：`/Volumes/software/new-code/autograph-ci-fix-frontend`
- 分支：`fix/ci-frontend-20261104`，基点 `52de98d6`（develop 当前 tip 的祖先）
- 日期：2026-11-05
- 状态：**两个 job 的本地等价验证全部通过**；已推分支 + 开 PR（未合 develop）

---

## 0. 一句话结论

- **Frontend · quality and build**：CI 真实日志是 **24 处 TS 错误（10 个文件）**，不是卡面写的 5 处；
  全部按「补真实类型 / 收窄过宽类型」修复，**0 处 `any` / `@ts-ignore` / `@ts-expect-error` 掩盖**。
  本地 `vue-tsc --noEmit` exit 0。
- **Frontend · Playwright E2E**：webServer 超时的直接根因是 **url 8455 vs command 端口 6655 不一致**；
  修好后暴露两个**基线已有**的 E2E 失败（CreationCenter 的 Google Fonts `@import` 与 CSP 冲突、
  `?tab=generation` 深链不切 `activeStep`），一并修复。本地 `CI=1 npx playwright test` 21 passed / 1 skipped / 0 failed，
  **不再出现 `Timed out waiting ... from config.webServer`**。

---

## 1. TS 错误：真实清单与根因（24 处 / 10 文件）

> 说明：任务卡只列了 5 处（`useAIProviders.ts` 3 处 + `WebsiteAudit.vue` 2 处）。
> 实际 CI 日志（`gh run view 41815863085 --job 126526327098 --log-failed`）共 24 处。
> 只修卡面 5 处 job 仍会红，因此本 PR 把 24 处全部修掉。

| # | 文件:行 | 错误码 | 根因 | 修法 |
|---|---------|--------|------|------|
| 1 | `src/components/SchemaGeneratorDrawer.vue:23` | TS2769 | 模板向父组件转发 `update:generating`，但 `defineEmits` 未声明该事件 | emits 补 `'update:generating': [value: boolean]`；并 `defineExpose({ setResult, setError })` 供父组件回填结果 |
| 2-5 | `src/views/Billing/Pricing.vue:74/75/106/112` | TS2345 | `isCustomPricing/isFreePlan(plan)` 形参要求 `RawPlan`（含 `[key: string]: unknown` index signature），而模板传入的 `PlanView` 是 interface、没有 index signature | 见 #7 |
| 6 | `src/views/Billing/Pricing.vue:251` | TS2322 | `contactRules` 字面量被推断为 `type: string`，不满足 `FormItemRule.type: RuleType` | `const contactRules: FormRules` + `import type { FormRules }`（仅类型标注，规则内容一字未改） |
| 7 | `src/views/Billing/Pricing.vue:726` | TS2345 | 同 #2-5 | `pricingPlans.ts` 新增 `PricingPlanLike`（仅 id/price/price_display/contact_sales），`isCustomPricing/isFreePlan` 形参改为它。**运行时判定逻辑零改动** |
| 8-9 | `src/views/GEO/EEATChecklist.vue:392` | TS7053 | `priorityOrder` 被推断为 `{high,medium,low}` 字面量对象，用 `string` 索引报错 | 标注 `Record<string, number>` |
| 10 | `src/views/GEO/GeoCitability.vue:311` | TS2365 | `result` 是 `ref<any>`，`v-for` 的 `index` 被推断为 `string | number`，`index + 1` 报错 | `result` 类型化为 `UiScoreResult`（见下），`quotable_sentences: string[]` ⇒ index 为 number |
| 11 | `src/views/GEO/GeoCitability.vue:376` | TS2339 | 模板 `@generate="handleSchemaGenerate"`，但脚本里**从未定义该函数**（功能残缺：点「生成」无反应） | 补实现：`geoSchema.generate(payload)` → `schemaDrawerRef.setResult/setError`，与 `GEO/SchemaGenerator.vue` 同款；`SchemaGeneratorDrawer` 增加 `defineExpose` |
| 12 | `src/views/GEO/GeoCitability.vue:882` | TS2353 | 前端 `analyzeText` payload 类型漏写 `label`，但**后端已支持**（`backend/routers/geo_score.py:57 label: Optional[str]`） | `seoGrowth.ts` payload 补 `label?: string` |
| 13-14 | `src/views/SEO/components/BriefEditorDrawer.vue:448/451` | TS2345 | 表单 `questions[].source` 是 `string`，提交类型要求 `'keyword_expand' | 'manual' | 'question_set'` | `BriefForm.questions[].source` 改为 `BriefQuestion['source']`，提交处 `(q.source || 'manual') as BriefQuestion['source']` |
| 15 | `src/views/SEO/Keywords.vue:762` | TS2322 | `source: 'keyword_expand'` 在 map 返回值中被拓宽为 `string` | 加 `as const`（字面量收窄，非 any） |
| 16 | `src/views/Settings/components/AIProviderConfig.vue:153` | TS1117 | `getLabel` map 里 **`claude` 键重复两次**（第一次误写成 `claude: '通义千问'`） | 第一条改回 `qwen: '通义千问'`（后端 migration `provider_key: "qwen"` 为真实键），`claude: 'Claude'` 保留 |
| 17-18 | `src/views/Settings/components/AIProviderConfig.vue:179/185` | TS2345 | `editingId`/`handleToggle` 声明 `number | string`，而 composable 全部 API 形参是 `number` | 随 `Provider.id` 收窄：`editingId: number | null`、`handleToggle(id: number)`，并去掉 `as number` 断言 |
| 19 | `src/views/Settings/components/AIProviderConfig.vue:198` | TS2345 | `updateProviderKey` 的 `api_key: string` 必填，而提交时 `form.api_key || undefined`；后端 `update_provider` 本就是「有值才更新」 | `updateProviderKey` 的 `api_key?: string`（与后端语义对齐） |
| 20-22 | `src/views/Settings/composables/useAIProviders.ts:137/202/214` | TS2322 | `Provider.id: number | string` 赋给 `selectedProviderId: number | null` | `Provider.id` 收窄为 `number`（后端 `_provider_to_dict` 的 `id` 恒为 DB int；路由 `provider_id: int`）。`can_delete` 的 `typeof p.id === 'number'` 保留 |
| 23-24 | `src/views/WebsiteAudit/WebsiteAudit.vue:238/247` | TS2339 | `AuditReport` 缺 `fix_categories` | 见 §2 |

### 1.1 关键类型来源（禁止 any 的落实）

- `GEOScoreResult.suggestions[].example`：前端类型漏写，**后端真实返回**
  （`autograph-content-sdk/.../geo_citability.py:86 example: Optional[Dict[str, str]]`，键 `before/after`）。
  补为 `example?: { before?: string; after?: string } | null`。
- `GeoCitability` 的 `result` 由 `ref<any>` 改为
  `type UiSuggestion = GEOScoreResult['suggestions'][number] & { checked?: boolean }` /
  `type UiScoreResult = Omit<GEOScoreResult, 'suggestions'> & { suggestions: UiSuggestion[] }`：
  `checked` 是前端本地勾选态（原来用 `(s: any)` map 回写），现在用显式类型表达，没有引入 any。
- `dimensionConfig` 键收窄为 `keyof GEOBreakdown`，`breakdown[key]` 索引合法。
- 全仓新增 **0 个 `any`**、**0 个 `@ts-ignore`/`@ts-expect-error`**（diff 中已删除 2 处 `(s: any)`）。

---

## 2. `fix_categories`：字段是真实的，但**后端读接口没返回**

**真实性依据（后端代码事实）**：

- 生成端：`backend/services/website_audit_service.py:371` 在 `report_data` 中写入
  `"fix_categories": self._generate_fix_categories(all_issues)`；
  `_generate_fix_categories`（同文件 446-548 行）返回结构明确：
  `category / label / icon / path / issue_count / severity_max / affected_pages_count / deep_link`（最多 5 项）。
- 前端使用处：`WebsiteAudit.vue:238`（`report.fix_categories?.length`）与 `:247`（`v-for`）。

**因此**：前端类型按后端真实结构补齐（`frontend/src/api/modules/websiteAudit.ts` 新增
`AuditFixCategory`，`AuditReport.fix_categories?: AuditFixCategory[]`），`navigateToFix(cat: any)` 同步收窄为
`navigateToFix(cat: AuditFixCategory)`。**这不是编造字段，也不是 any 掩盖**。

**⚠️ 需后端跟进的真实缺陷（本 PR 未改后端，遵守边界）**：

`backend/routers/website_audit.py::get_audit_report`（252-311 行）组装响应时只读了
`summary / issues_by_type / top_issues`，**漏了 `report_data["fix_categories"]`**。
=> 前端该卡片目前运行时恒为 `undefined`（`v-if` 保护，不会报错，但「先修哪类」区块不会出现）。

- 影响：功能缺失，不影响本卡两个 CI job。
- 建议：后端在 `get_audit_report` 的 `data` 中补 `"fix_categories": report_data.get("fix_categories", [])`。
- 已在前端类型注释中标注来源，未擅改后端。

---

## 3. Playwright E2E：根因与修法

### 3.1 根因（原配置）

```ts
use:      { baseURL: "http://127.0.0.1:8455" }
webServer:{ command: "... npm run preview -- --host 127.0.0.1 --port 6655",
            url:     "http://127.0.0.1:8455" }   // ← 与 command 端口不一致
```

Playwright 一直轮询 **8455**，而 preview 实际监听 **6655** ⇒ 必然 `Timed out waiting 120000ms from config.webServer`。

### 3.2 修法（选「统一为 6655」，最小改动）

理由：`command` 里的 `--port 6655` 是既有约定，改它要动构建命令；改 `url`/`baseURL` 两个字符串即可闭环，
且 localStorage/cookie 与 route mock 均与端口无关。

```ts
use:      { baseURL: "http://127.0.0.1:6655" }
webServer:{ command: "... npm run preview -- --host 127.0.0.1 --port 6655 --strictPort",
            url:     "http://127.0.0.1:6655",
            reuseExistingServer: !process.env.CI,   // CI 下恒为 false，未绕过
            timeout: 300_000 }                     // build 在 command 内，120s 预算不够
```

- **`--strictPort`**：vite preview 端口被占用时默认自动 +1 漂移，正是「url 等不到」的第二重隐患；
  显式 strictPort 让冲突直接失败，而不是静默漂移成超时。
- **`timeout: 300_000`**：`command` 内含 `npm run build`（本地约 6-15s，CI 冷机更久），120s 预算过紧。
- **`reuseExistingServer: !process.env.CI`** 保持不变 ⇒ CI 下为 `false`，E2E 仍真正起 preview + 打产物。
- route mock 前提未破坏：产物仍以 `VITE_API_BASE_URL=/api/v1` 构建，E2E 的 `page.route('**/api/v1/**')`
  前缀匹配与端口无关；config 注释已写明该前提。

### 3.3 端口修好后暴露的两个「基线已有」失败（已修）

用 `git stash` 去掉全部改动后单跑 `hot-topics-generation.spec.ts`，**同样失败**，证明与 TS 修复无关：

1. **CreationCenter 应用加载失败**
   `Unable to preload CSS for .../CreationCenter-*.css`。
   根因：`src/views/CreationCenter/index.vue` 的 scoped style 首行
   `@import url("https://fonts.googleapis.com/...")`；而 `index.html` 的 CSP `style-src` 不含
   `fonts.googleapis.com` ⇒ 浏览器拦截 `@import` ⇒ 整个懒加载样式表 `error` ⇒ 路由 chunk 渲染失败（页面显示「应用加载失败」）。
   修法：删除该 `@import`。**依据**：`index.html:40-43` 已明确「已移除 Google Fonts 依赖……改用系统字体栈」，
   且该字体在当前 CSP 下本来就从未加载成功（无视觉回退差异）；`--geo-font-display/body` 自带系统字体回退栈。
2. **`?tab=generation` 深链不切页**
   页面上「使用此热点创作」`router.push({query:{tab:'generation'}})`，但 `CreationCenter/index.vue` 的
   `watch(route.query.tab)` 只调 `workflowStore.switchTab`，而页面内容由 `activeStep`（0-3）渲染 ⇒
   仍停在采集步，`AIGenerationTab` 不挂载、draft seed 不被消费。
   修法：watch 内同步 `activeStep`（`tabToStep`：collection=0 / generation=1 / publishing=3），修复深链。

### 3.4 E2E 用例自身的两处修正（`e2e/smoke.spec.ts`）

- 登录「空输入校验提示」：`getByText(/请输入|required|必填/i)` 同时命中 placeholder 文案 →
  `strict mode violation`；改为断言真实错误节点 `.el-form-item__error`。
- Citability / 问题地图两个用例原本**未注入登录 token**，被路由守卫重定向到 `/login`：
  新增 `installAuth(page)`（写入 `localStorage.auth_token` + cookie `token`，与 `src/stores/user.ts` 一致）。
  **未 skip 任何用例**；断言仍是「页面可访问 + 关键内容可见 + 无 console error」。

---

## 4. 实跑输出（Node v22.23.1，`frontend/`）

### 4.1 `vue-tsc --noEmit`

```
$ ./node_modules/.bin/vue-tsc --noEmit
TSC_EXIT=0        # 无任何输出
```

（修复前：24 处 `error TS...`，exit 2）

### 4.2 `npm test`（vitest）

```
 Test Files  21 passed (21)
      Tests  249 passed | 3 skipped (252)
VITEST_EXIT=0
```

### 4.3 `eslint src --ext .vue,.ts,.js`

```
✖ 15926 problems (0 errors, 15926 warnings)
ESLINT_EXIT=0
```

> 15926 条全部是既有 `prettier/prettier` warning，errors = 0；CI 的 lint 步骤只以 error 判定失败。

### 4.4 `npm run build`

```
$ npx vite build
✓ built in 6.14s
BUILD_EXIT=0
dist/index.html 已产出（63 个 asset）
```

### 4.5 `CI=1 npx playwright test`

```
Running 22 tests using 6 workers
················°·····
  1 skipped
  21 passed (22.3s)
E2E_EXIT=0
# grep "Timed out waiting" → 0 次
```

### 4.6 PR 上的真实 CI（GitHub Actions）

run：https://github.com/yuanqingsong2024/autograph-ai/actions/runs/41890704353

| Job | 结果 | 耗时 |
|---|---|---|
| **Frontend · quality and build** | ✅ pass | 3m5s（build `✓ built in 29.59s`） |
| **Frontend · Playwright E2E** | ✅ pass | 2m22s（`21 passed`、`1 skipped`、无 `Timed out waiting`） |

> 同 run 的 Backend / Content SDK / PostgreSQL 三个 job 为其他卡的基线问题（不在本卡范围）。

---

## 5. 改动文件清单（15 个，全部前端）

```
frontend/playwright.config.ts                                # 端口统一 6655 + strictPort + timeout 300s
frontend/e2e/smoke.spec.ts                                   # installAuth + 错误提示定位
frontend/src/api/modules/seoGrowth.ts                        # suggestions[].example + analyzeText.label
frontend/src/api/modules/websiteAudit.ts                     # AuditFixCategory + AuditReport.fix_categories
frontend/src/components/SchemaGeneratorDrawer.vue            # emits update:generating + defineExpose
frontend/src/utils/pricingPlans.ts                           # limits 索引类型 + PricingPlanLike（纯类型）
frontend/src/views/Billing/Pricing.vue                       # contactRules: FormRules（纯类型）
frontend/src/views/CreationCenter/index.vue                  # 移除 Google Fonts @import + ?tab 同步 activeStep
frontend/src/views/GEO/EEATChecklist.vue                     # priorityOrder: Record<string, number>
frontend/src/views/GEO/GeoCitability.vue                     # result 类型化 + handleSchemaGenerate + 空守卫
frontend/src/views/SEO/Keywords.vue                          # source as const
frontend/src/views/SEO/components/BriefEditorDrawer.vue      # questions[].source 联合类型
frontend/src/views/Settings/components/AIProviderConfig.vue  # qwen key 修正 + id 收窄
frontend/src/views/Settings/composables/useAIProviders.ts    # Provider.id: number + api_key 可选
frontend/src/views/WebsiteAudit/WebsiteAudit.vue             # fix_categories 类型 + navigateToFix 收窄
```

**未触碰**：`pricing.json`、`.env*`、`main/master`、后端代码、任何计费展示数值逻辑。

---

## 6. 提交与 PR

- 功能提交 SHA：`0910b37b`（15 个前端文件，158 insertions / 46 deletions）
- PR：https://github.com/yuanqingsong2024/autograph-ai/pull/7 （base=`develop`，head=`fix/ci-frontend-20261104`，**不合并**）
- 最终 tip：本报告所在 docs 提交（其后无功能改动；以 PR head 为准）
- 前置基点：`52de98d6`（develop tip 的祖先；PR diff 仅含上述前端改动）

---

## 7. 给下游 / 后续卡

1. **后端**：补 `GET /website-audit/{id}/report` 的 `fix_categories` 返回（见 §2），否则前端「先修哪类」卡片不会出现。
2. **QA**：可用本分支 tip 跑 mutation 复测；E2E 覆盖的实际内容见 §3.4：
   登录表单校验、Citability 正文模式页面可访问、问题地图 Tab、E-E-A-T/Schema 页面、热点→一键创作预填、鉴权跳转、GEO 推广工作台、SEO/GEO 发布流程。
3. **CI**：PR 上 `Frontend · quality and build` 与 `Frontend · Playwright E2E` 应为 green；若 E2E 仍慢，
   `timeout: 300_000` 已覆盖 build 时长，可再按 CI 实测调。
