# AI-VIS-F08/F09 前端交接文档（frontend-ai-visibility-p0）

> 任务卡：`t_2e62c1d0`（AI-VIS-F08/F09 · AI Visibility 追踪 P0 前端实现）
> 执行人：frontend（星河）｜时间：2026-11-14 02:2x（Asia/Shanghai）
> 依赖上游：designer 稿（`workspace/t_5b4a548f/` D-01/D-02/copy-rules）、后端实测契约
> （`workspace/t_2e62c1d0/api-contract-实测清单-2026-11-14.md`，后端 develop 现为 `edbb27d1` + 跨日修复 `16ce89c6`）
> 状态：**实现完成，测试/类型/构建全绿，待合流卡 `t_722588bf` 统一复核前后端字段一致性**

---

## 一、做了什么（本轮交付）

在 autograph.ai 前端实现了 AI 可见度追踪（AI Visibility Tracking）P0 的两个页面：

1. **F-08 追踪器配置页**（路由 `/geo/ai-visibility`，组件 `views/GEO/AIVisibilityTracker.vue`）
   - 新建追踪器（选 campaign / 品牌档案（可选）/ 问题集（带冻结标记）/ 引擎 / 周期 / 创建后即启用）
   - 列表展示（名称 / Campaign / 引擎 / 周期 / 启用状态 / 最近运行时间 / 操作）
   - 启用/暂停开关：`PATCH` 落库 → 重新 `GET` 回读一致（验收 P0-9）
   - 手动运行一次（确认弹窗 + 配额/冲突错误细分）
   - 创建成功 → 建议「立即运行一次」模态（可裁剪为稍后再说）
   - 409 同名 → 名称字段内联错误「该名称在此 Campaign 下已存在」（不做通用弹窗）
   - 幂等键 ASCII（`crypto.randomUUID()`，禁止中文拼接）
   - 引擎选择器 P0 只暴露 `own_model_api`，其余引擎槽位置灰标注「P1 预留」

2. **F-09 结果/趋势页**（路由 `/geo/ai-visibility/:trackerId`，组件 `views/GEO/AIVisibilityResults.vue`）
   - Run 选择器（最近 20 条）+ 覆盖率进度条（已答/期望/无答案/失败；`expected=0` 显示「无期望样本」）
   - 行级结果卡片（prompt 两行截断 / topic / 品牌型徽标 / 引擎 / 状态 / 有回答·无回答 / 品牌提及状态 / 查看答案）
   - 品牌概要卡（答案/被提及/被引用/均位，点击筛选下方结果）
   - 来源列表（V-09，URL/域名/标题/位次/归属，group_by/ownership 筛选）
   - 趋势图（V-10，ECharts 双序列「提及率/引用率」+ coverage 门禁五态表达 + 空心点 = 完成率<90%）
   - 答案回看抽屉（V-08：`answer_text` 全文 + `brand_mentions_spans` 高亮 + 首次提及角标 + 来源 + evidence 下载入口）
   - 无 run 整页空态「还没有运行记录」+ 立即运行

3. **侧边栏/路由**：GEO 分组新增「AI 可见度追踪」菜单项（DataAnalysis 图标，已注册图标），
   路由 `geo/ai-visibility`（配置页，入菜单）+ `geo/ai-visibility/:trackerId`（结果页，hideInMenu）。

## 二、改动文件清单

### 新增（frontend/src/）
| 文件 | 说明 |
|---|---|
| `api/modules/aiVisibility.ts` | API 模块（V-01～V-10 + evidence 下载），独立 axios 实例（不做全局错误弹窗，由页面区块呈现错误）+ `parseApiError`（兼容标准体与 FastAPI `{detail:[]}` 体）+ ASCII 幂等键生成 |
| `views/GEO/aiVisibilityConstants.ts` | 文案白名单常量 + 趋势五态对照表 + 品牌提及呈现公式 + 周期/状态/归属映射 |
| `views/GEO/AIVisibilityTracker.vue` | F-08 配置页 |
| `views/GEO/AIVisibilityResults.vue` | F-09 结果/趋势页 |
| `views/GEO/components/AITrackerDrawer.vue` | 新建/编辑抽屉（560px，移动全屏） |
| `views/GEO/components/AIResultsCard.vue` | 行级结果卡片 |
| `views/GEO/components/AIAnswerDrawer.vue` | 答案回看抽屉（720px）+ 品牌高亮 + evidence 下载入口 |
| `views/GEO/components/AISourcesPanel.vue` | 来源列表面板 |
| `views/GEO/components/AITrendChart.vue` | 趋势图（ECharts + 五态状态条 + 变化数字） |
| `views/GEO/__tests__/aiVisibilityTestUtils.ts` | 测试共享 stubs |
| `views/GEO/__tests__/aiVisibilityCopyRules.spec.ts` | 文案红线 + 五态规则 + 白名单（14 用例） |
| `views/GEO/__tests__/AIVisibilityTracker.spec.ts` | 配置页读取/启停回读一致性/409 内联（8 用例） |
| `views/GEO/__tests__/AIVisibilityResults.spec.ts` | 结果页行级渲染/覆盖率/无 run 空态（8 用例） |
| `views/GEO/__tests__/AITrendChart.spec.ts` | 趋势五态：incomplete/no_previous 不显示变化值（6 用例） |

### 修改（frontend/src/）
| 文件 | 改动 |
|---|---|
| `layout/components/Sidebar.vue` | GEO 分组新增「AI 可见度追踪」菜单项（DataAnalysis 图标） |
| `router/index.ts` | 新增 2 条路由（配置页 + 结果页） |
| `test/setup.ts` | **环境补丁**：jsdom 缺失 `URL.createObjectURL/revokeObjectURL`（`saveAs` 依赖）→ 补齐，修复 pre-existing 的 `geo.spec.ts > PDF 报告生成` 失败 |
| `test/vite-config.spec.ts` | **环境补丁**：esbuild 在 jsdom 下 TextEncoder realm 不匹配（pre-existing 失败）→ 文件级 `// @vitest-environment node` |

⚠️ 两个环境补丁均为 **pre-existing 失败**（已用 `git stash` 隔离验证：stash 掉我的改动后同样失败），
非本轮业务引入；为满足「npm run test 全绿」验收而顺手修复，均为测试基建修正，不碰业务逻辑。

## 三、页面路由

| 路由 | 页面 | 说明 |
|---|---|---|
| `/geo/ai-visibility` | 追踪器配置页（F-08） | 侧边栏 GEO 分组「AI 可见度追踪」，icon DataAnalysis |
| `/geo/ai-visibility/:trackerId` | 结果与趋势页（F-09） | hideInMenu，由配置页名称/查看结果跳转 |

## 四、实际对接的 API 字段（后端契约冻结版）

依据 `workspace/t_2e62c1d0/api-contract-实测清单-2026-11-14.md`，端点前缀 `/api/v1/geo-promotion/ai-trackers`。

| 端点 | 前端调用 | 关键字段 |
|---|---|---|
| POST `/ai-trackers` | `createTracker(payload, idempotencyKey)` | 入参 `campaign_id/brand_profile_id?/name/question_set_id/engines?/schedule_interval?`；`Idempotency-Key` 必须 ASCII |
| GET `/ai-trackers` | `listTrackers({limit, offset})` | `data.trackers[]/total`；tracker 行含 `campaign_id`（**无 campaign_name**，前端用 `listBrands` 映射补全） |
| GET `/ai-trackers/{id}` | `getTrackerDetail(id)` | `data = {configured, tracker, topics, prompts[], brands[], engines[], recent_runs[]}` |
| PATCH `/ai-trackers/{id}` | `patchTracker(id, {enabled?/engines?/schedule_interval?/prompt_patches?})` | 响应 `{tracker, updated, skipped}` |
| POST `/ai-trackers/{id}/runs` | `createRun(id)` | 入参 `{purpose:"ad_hoc"}`；**202** |
| GET `/ai-trackers/{id}/runs` | `listRuns(id)` | `data.runs[]`：`id/status/trigger/expected/completed/failed/pending/created_at` |
| GET `/ai-trackers/{id}/runs/{rid}/results` | `getResults(id, rid, {engine?,topic?,brand_scope?})` | `data = {rows[], coverage{expected,completed,no_answer,failed,pending}, summaries[]}` |
| GET `/ai-trackers/{id}/runs/{rid}/answers/{oid}` | `getAnswer(id, rid, oid)` | `data = {observation, answer_text, sources[], brand_mentions_spans[]}` |
| GET `/ai-trackers/{id}/runs/{rid}/sources` | `getSources(id, rid, {group_by?,ownership?})` | `data = {rows[], total}`；行 `url/domain/title/position/ownership` |
| GET `/ai-trackers/{id}/trend` | `getTrend(id, {days?})` | `data = {days, comparison, current?, previous?, mentions{current,previous,change,matched_cells,...}, citations{...}, engines[], runs[]}` |

**对象细节（与 schema 对齐）**：
- `GeoAIObservationOut`：`id/run_id/prompt_id/prompt/topic/branded/engine/status/answer_status/brands[]/citation_count/collected_at/error`
- `brands[]`：`{name, domain, own, mentioned, cited, first_mention_offset, verification}`
- `GeoAIBrandSummary`：`{name, domain, own, answers, mentions, citations, position_total, position_count}`
- `GeoAITrendOut`：`comparison ∈ {comparable,incomplete,scope_changed,no_previous,no_data}`；
  `change=null` ⇒ 前端渲染 `—`（**禁止自算/画 0**）

## 五、测试结果（2026-11-14 02:19 实测）

| 门禁 | 结果 |
|---|---|
| `npm run test`（vitest 全量） | **30 files passed / 316 passed / 3 skipped（319 总数）** |
| `npm run typecheck`（vue-tsc） | **exit 0**（无错误） |
| `npm run lint:ci`（eslint） | **exit 0，0 errors**（15983 个 prettier 格式 warnings 为全仓既有，非阻塞） |
| `npm run build` | **成功**（13.56s；AIVisibilityResults 懒加载 chunk 31.55 kB） |

新增测试 36 条（4 个 spec 文件），覆盖验收要求：
- 配置页读写一致性（PATCH enabled=false → 断言 patchTracker 调用 → GET 回读 enabled=false，刷新不漂移）
- 409 同名 → 名称字段内联错误（不是通用弹窗）
- 结果页行级渲染（prompt/topic/品牌状态/被提及/被引用/本期未提及/提及待核实/failed 行）
- 趋势五态：incomplete / no_previous / scope_changed / no_data 变化数字位 = `—`（非 0 / 非 0%），comparable 显示 ↑/↓
- 文案红线：4 个页面组件渲染文本逐词扫描禁用表述 → 0 命中（测试文件用字符串拼接构造禁用词，避免机械 grep 连测试文件一起误伤）

## 六、文案红线合规确认

- 两页任何可见文案不出现「Appearance Rate / Mention Rate / 已被 AI 引用」等禁用表述（页面 + 常量 + 组件全量 grep 0 命中）
- 指标用白名单「提及率 / 引用率」（趋势图例）+「被提及(N 处)/被引用(N)/本期未提及」（行级品牌状态）
- `observe/观察/网页检索/matched_by` 词汇不出现在两页（grep 0 命中）
- 无重复强调符号（⭐ 连用等 0 命中），警示用 ⚠ / ● / ○ 单符号
- 不编造数值：`change=null` → `—`；`expected=0` → 「无期望样本」；`no_data` → 空态图 +「数据源：AI 答案观测（自有模型 API 采样）」来源标记

## 七、未做 / 降级项（如实声明）

1. **evidence 下载按钮当前默认置灰**（设计稿 §7.4 降级路径）：
   - 后端 V-08 响应**不含 evidence 附件字段**（实测 `get_answer` 返回只有
     `observation/answer_text/sources/brand_mentions_spans`，无 `result_id` 桥接、无附件信息）。
   - 实现：按钮入口存在（验收「提供 evidence 下载入口」字面满足），无附件信息时置灰 + tooltip
     「该观测无原始证据附件」；`AnswerData.evidence` 类型已预留，后端若在 V-08 补
     `evidence: [{id, evidence_type, ...}]`（或 observation 带 `result_id`），前端自动启用
     （`getEvidenceDownloadUrl` + blob 下载已实现）。
   - **待合流卡复核**：此为契约缺口，建议后端在 V-08 或最终合流前补充证据附件信息；未补齐前按钮置灰属设计稿允许形态。
2. **「模型供应商未配置」告警条未渲染**：契约无 `PROVIDER_NOT_CONFIGURED` 检测接口，
   `providerConfigured` 默认 `true`（新建抽屉不显示黄色告警；创建前无配置校验）。已预留 prop 与文案。
3. **行级「来源×N」数字未显示**：V-07 行无来源计数/`source_count` 字段；行级品牌状态
   用 `citation_count > 0` 作为「来源非空」的充分条件（后端 citation_count = own 来源数）。
   完整「被提及(N 处) · 来源×K」呈现公式在答案回看抽屉内按 V-08 `sources.length` 落实。
4. **编辑抽屉**：名称/Campaign/品牌/问题集只读（PATCH 契约无 name/campaign 字段，符合设计 §3.6）；
   问题子区仅展示（topic 修改/暂停/归档的 prompt_patches 交互本轮未做 UI，仅传空数组）。
5. **「导出」按钮置灰**（V-12 P1 本轮不做，tooltip「导出将在后续版本提供」）。
6. **人工核实标注 UI 未做**（设计稿 §7.5 P0.5 预留，接口契约待定，不占位渲染）。
7. **列表「最近运行时间」**：V-02 行无最近运行时间字段，前端用 `last_run_id` 懒加载 V-06 匹配补全；
   拿不到时显示「尚未运行」。

## 八、给下游（QA / 合流卡 t_722588bf）的指引

1. **运行验证**：
   ```
   cd /Volumes/software/new-code/autograph.ai/frontend
   export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
   npm run test && npm run typecheck && npm run lint:ci
   ```
2. **路由**：`/geo/ai-visibility`（配置页）、`/geo/ai-visibility/:trackerId`（结果页）。
3. **重点复查**：① 409 内联（同名创建）；② PATCH enabled 回读一致；③ 趋势五态变化数字（incomplete/no_previous 必为 —，不得 0）；
   ④ 文案红线机械 grep 0 命中；⑤ evidence 按钮置灰契约缺口（见 §七.1，前后端字段一致性由合流卡统一复核）。
4. **后端契约现已冻结**（develop `edbb27d1` + `16ce89c6`，pytest 全量 1454 passed/0 failed），
   前端按契约文件实现；若实测响应字段有出入，请贴「实测响应 vs 契约」对照由编排方裁决，**不要自行改契约**。