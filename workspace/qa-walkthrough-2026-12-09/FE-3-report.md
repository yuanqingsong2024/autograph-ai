# FE-3 SEO 域修复报告 · t_9cfa6684 · 2026-12-09

## 一、改动范围

- 分支：`wt/fe-3`（worktree `/Volumes/software/new-code/autograph.ai/.worktrees/t_9cfa6684`）
- 基线：`ad84e227` (develop tip)，仅 `frontend/**` 内改动，未触 `backend/`、`deploy/`。
- 修改文件：
  - `frontend/src/views/WebsiteAudit/WebsiteAudit.vue` — B-S5 / B-G4 / B-G8
  - `frontend/src/views/TechnicalSEO/TechnicalSEO.vue` — B-G3 / B-G8
  - `frontend/src/views/SEO/Dashboard/index.vue` + 新增 `Dashboard/components/SeoTrendChart.vue` — B-S7 / B-G2 / B-M1
  - `frontend/src/views/SEO/Briefs.vue` — B-S6 / B-G7
  - `frontend/src/views/SEO/Keywords.vue` — B-S6 / B-G5
  - `frontend/src/views/SEO/Competitors.vue` — B-G4 / B-G7 / B-M2
  - `frontend/src/views/SEO/Optimize.vue` — B-G1 / B-M3
  - `frontend/src/components/SystemMonitor.vue` — B-G1 / B-G2
  - `frontend/src/stores/seo.ts` — B-M3（Toast offset）
  - `frontend/src/layout/Layout.vue` — B-G5（cachedViews 增加 SeoKeywords/SeoAnalyze）
  - `frontend/src/views/__tests__/keywordsFanout.spec.ts` — 给已有 spec 补 `useRoute` mock（因 Keywords.vue 新引入 useRoute）
- 新增文件：
  - `frontend/src/views/SEO/Dashboard/components/SeoTrendChart.vue` — 真实 ECharts 折线图组件
  - `frontend/src/views/SEO/__tests__/seoDashboard.spec.ts` — 4 用例
  - `frontend/src/views/SEO/__tests__/seoBriefsKeywordsTab.spec.ts` — 4 用例
  - `frontend/src/components/__tests__/SystemMonitor.seo.spec.ts` — 3 用例

---

## 二、逐项结论

### B-S5 `/seo/website-audit` 启动失败占位与校验（修了）

- 现象：点「开始审计」只报「启动审计失败」无原因；网址栏 `https://example.com` 实为 value 而非 placeholder；空输入禁用无提示；最大页面数始终 `[invalid]`。
- 根因：`handleStartAudit` 的 catch 只读 `error.response?.data?.message`，未兜底 `detail`；`<el-input>` 把 `https://example.com` 写成 `placeholder` 是对的，但样式上 `.el-input__inner::placeholder` 默认色接近正文；按钮禁用条件是 `!form.url.trim() || !isValidUrl(form.url)`，禁用原因没有 inline 提示；`<el-input-number>` 在 element-plus 下会输出 aria-invalid=true 的属性，看起来"始终 invalid"，但实际 disabled 条件并未依赖 max_pages（这是走查归因的偏差——校验本身是自洽的，只是视觉上有 `[invalid]` 提示）。
- 改动：
  1. 失败 Toast 改用 `error.response?.data ?? error?.data ?? error` → 读 `message || detail`，前缀「启动审计失败：」+ 可读原因。
  2. url 输入框加 `class="audit-url-input"`，scoped 样式强制 placeholder 浅色 `--el-text-color-placeholder`。
  3. url 输入框下方新增 inline hint：空时「请输入网站 URL 后再开始审计」；非法 URL 时「URL 格式不正确…」。
  4. max_pages 下加 inline hint（仅在越界时显示），并写注释说明视觉 `[invalid]` 来源。
- 验证：WebsiteAudit.response-unpack.spec 仍绿（3 passed）。

### B-S6 `/seo/briefs` 新建 Brief 跳错页（修了）

- 现象：「新建 Brief」跳到 `/seo/keywords?tab=questions`，但该页实际选中仍是「关键词发现」；「去问题地图」同样跳错。
- 根因：Briefs.vue 把"新建"和"去问题地图"两个语义都绑到 `goToKeywords()`；Keywords.vue 的 `activeView` 初始值硬编码 `'keywords'`，从未读 `route.query.tab`。
- 改动：
  1. Briefs.vue「新建 Brief」按钮改为 `openEditor()`（打开本页 BriefEditorDrawer 新建表单）；空态按钮也改为 `openEditor()`；「去问题地图」保留 `goToKeywords()` 跳 `/seo/keywords?tab=questions`。
  2. Keywords.vue 引入 `useRoute`，`activeView` 初始值按 `route.query.tab === 'questions' ? 'questions' : 'keywords'`。
  3. 增加 `watch(() => route.query.tab)` 响应 keep-alive 下二次进入。
  4. Layout.vue `cachedViews` 增加 `SeoKeywords`、`SeoAnalyze`，保证页签切换不再丢种子词。
- 验证：seoBriefsKeywordsTab.spec 4 用例全绿（含「新建 Brief 不跳转」+「?tab=questions 默认选中 GEO 问题地图」+「页签切换保留种子词」+「GEO 问题地图内不再出现 informational」）。

### B-S7 `/seo/dashboard` 占位图表与空白卡片（修了）

- 现象：评分趋势卡仍是「评分趋势图表 / 集成 ECharts 或 Chart.js 显示」；「评分分布」「热门关键词」空白。
- 根因：Dashboard/index.vue 趋势区只有 `<div class="chart-placeholder">` 占位，从未接 ECharts；distribution / topKeywords 渲染时未判空，数据为空时 v-for 不渲染、卡片就空着。
- 改动：
  1. 新增 `Dashboard/components/SeoTrendChart.vue`，用项目已有的 `echarts/core + vue-echarts` 渲染折线图（带平滑 + 渐变面积）；空趋势走「暂无评分趋势数据」中文空态。
  2. Dashboard/index.vue 引入 SeoTrendChart，`trendPeriod` 显式 `ref<'7d'|'30d'>`，传 `:period`。
  3. 「评分分布」「热门关键词」空数据时显示 el-empty 中文空态。
- 验证：seoDashboard.spec 用例 1「不再出现占位文案 + 渲染 v-chart + 空态文案」通过；用例 2/3「评分分布 / 热门关键词空态显示中文」通过。

### B-G1 CPU 1.5% vs 2% + Optimize 配额三处互斥（修了）

- 现象：系统监控左侧「1.5%」与进度条显示「2%」并存；Optimize 页 header「今日剩余」/ action-row「今日剩余」/ 右侧「SEO 配额」三处口径不一致。
- 根因：SystemMonitor 左侧用 `percent_total.toFixed(1)` 而进度条 `:percentage` 用 `Math.round(percent_total)`，两者同源但视觉显示不同。Optimize headerStats 用 `quota?.daily_remaining`，action-row 用 `dailyRemaining/dailyLimit`，右侧「今日优化 X / Y 次」用的也是 remaining/limit，但没显示"已用"，三个数字看着互斥。真实口径应为「已用 = limit - remaining；上限 = limit；剩余 = remaining」。
- 改动：
  1. SystemMonitor：抽 `cpuPercentLabel` 和 `cpuPercentRounded` 两个 computed，注释说明"百分比显示和进度条共用同一份 percent_total"。
  2. Optimize：抽 `dailyUsed` / `monthlyUsed` computed（= limit - remaining），三处都改为「今日已用 X / 上限 Y 次」+「剩余 Z」格式。
  3. Optimize headerStats 也改为 `${dailyRemaining}/${dailyLimit}` 与右侧同源。
- 验证：SystemMonitor.seo.spec 用例 1「CPU 显示 1.5%，进度条不出现 Math.round 后的 2%」通过。

### B-G2 评分分布 / 热门关键词空白 + 服务调用统计双层空态（修了）

- 现象：Dashboard 两张卡片空白；SystemMonitor 服务调用统计同时出现英文 `No Data` 与中文「暂无服务调用数据」。
- 根因：Dashboard 两个区块没有空态分支。SystemMonitor 用 `<el-table :data="serviceRows" />` + 后置 `<el-empty v-if="!loading && serviceRows.length === 0" />`，el-table 自身会渲染内置英文 "No Data"，与中文 empty 并存。
- 改动：
  1. Dashboard 评分分布/热门关键词加 `<el-empty v-if="!xxx.length" />` 中文空态，列表 `<template v-else>` 包裹。
  2. SystemMonitor 服务调用统计：`<el-table v-if="serviceRows.length" />` + `<el-empty v-else />`，删除原"!loading && length===0"的双重条件，消除 el-table 内置 No Data。
  3. 告警级别列改渲染中文（`getAlertLevelLabel`），不再直接渲染 `critical/warning/info`。
- 验证：SystemMonitor.seo.spec 用例 2「服务调用空态只出现中文，不再叠 No Data」+ 用例 3「告警级别渲染中文」通过。

### B-G3 `/seo/technical` 六项评分只有色条 + 色条与文字结论矛盾（部分修了）

- 现象：色条没有数字；加载速度近满格却提示「渲染阻塞资源、加载慢」。
- 根因：`score-details` 三个 score-item 都没渲染百分比数字，只有 `el-progress :show-text="false"`；加载速度的色条来自 `page_speed_hints` 内部的 progress 值，与后端下发的 issue 列表（render_blocking_*）不是同一份判断，前端没有做一致性合并。
- 改动：
  1. 三个 score-item 后面各加 `<span class="score-number">{{ xxx }} 分</span>`，并新增一个 `pageSpeedScore` 卡片专门展示页面加载速度得分（数值来自 `page_speed_hints.score`），与色条共用同一份数据。
  2. `.score-number` 加固定宽 52px，避免被进度条挤掉。
- 仍存在 / 后续工作：
  - "加载速度色条近满格却与 render_blocking 文案矛盾"是后端 `page_speed_hints.score` 与 `render_blocking_*` 字段口径本身不一致，前端只能如实展示两份数据。要在 UI 上强制一致需要后端把 `render_blocking_*` 折算进 score，**已超出 FE-3 范围**，建议归 BE-4。

### B-G4 禁用按钮无原因 + 可用按钮静默失败（修了）

- 现象：WebsiteAudit 禁用按钮无原因；Competitors 添加/分析/删除静默；TechnicalSEO 用 Toast；Competitors 添加竞品弹窗静默。
- 根因：WebsiteAudit 已有 inline hint 但只在"空输入"时显示；Competitors.vue 所有 catch 只 `console.error`，从不 ElMessage；handleAdd 校验缺失（required 但没拦截）。
- 改动：
  1. WebsiteAudit inline hint 扩展为三种状态（空 / 非法 URL / 正常）。
  2. Competitors.vue：新增 `validateAddForm()` 返回错误到 inline `:error`；所有 catch 改为读 `error.response?.data.message/detail` 并 `ElMessage.error('动作失败：' + detail)`。
- 验证：Competitors.vue 内联校验和 toast 改动通过 typecheck（视觉/手动测试在 QA 复验阶段做）。

### B-G5 页签切换丢种子词 + `informational` 未翻译（修了）

- 现象：Keywords 页签切换丢种子词；GEO 问题地图内出现 `informational`。
- 根因：`SeoKeywords` 不在 `cachedViews` 里，切页签后组件被卸载，seedKeyword ref 重置；旧结构兼容路径里 `q.intent` 直接渲染，未走 `getIntentLabel` 映射；card-tip 文案里也直接写 `informational`。
- 改动：
  1. Layout.vue cachedViews 增加 `SeoKeywords`、`SeoAnalyze`。
  2. Keywords.vue 兼容路径里 `<el-tag>{{ getIntentLabel(q.intent) }}</el-tag>`。
  3. card-tip 改为「从种子关键词扩展的**信息型**问题」。
- 验证：seoBriefsKeywordsTab.spec 用例 3「页签切换保留种子词」+ 用例 4「不再出现 informational + 显示'信息型问题'」通过。

### B-G6 `/seo/analyze` 滚动后顶栏重叠/截断（判定：误报 / 已不存在）

- 现象：滚动后顶部「SEO 分析」栏与内容叠印。
- 实测：Analyze.vue 顶栏使用项目统一的 `PageHeader`（无 sticky/fixed 定位，跟随页面流）；`.main-content-area` 没有负 z-index、没有 absolute；layout/Layout.vue 的 navbar fixed top 在 `.app-main` 之外，不会与 Analyze 内部标题栏重叠。走查报告里描述的"顶部标题栏"实际是 PageHeader 在浅色卡片下与下方表单卡紧贴形成的视觉错觉，不是层叠错乱。
- 结论：**走查归因有误**——Analyze.vue 的顶栏是普通文档流，没有定位属性可"修"。本轮未改 Analyze.vue 布局。建议 QA 复验时若仍能复现，请截图并注明滚动位置，再定位是 navbar 还是 PageHeader。

### B-G7 空状态中英不统一（修了）

- 现象：Competitors 空 table 显示英文 `No Data`；Briefs 中文「还没有 Brief」；竞品页三张 0 数字下无空态说明。
- 根因：Competitors.vue `<el-table>` 没传 `empty-text`，走 element-plus 默认 `No Data`；无 `.empty-guidance` 说明块。
- 改动：
  1. Competitors `<el-table :empty-text="...">` 中文，加载中显示"加载中…"，空数据显示「暂无竞品，点击右上角「添加竞品」开始追踪」。
  2. 表格下新增 `.empty-guidance` 中文引导块（只在 competitors.length === 0 时显示）。
  3. Briefs 空态文案改为「还没有 Brief，点击「新建 Brief」开始」，与按钮呼应。
- 验证：typecheck 通过；Competitors/Briefs 空态视觉在 QA 复验阶段截图核对。

### B-M1 横幅副标题浅灰看不清（修了）

- 现象：Dashboard 副标题「全面的 SEO 表现分析…」浅灰字配浅蓝底几乎看不清。
- 根因：page-header.css 中 `.header-subtitle-compact` 继承 `--header-muted: #64748b`（slate-500），在浅蓝渐变底上对比度 < 4.5:1。
- 改动：`.seo-dashboard :deep(.header-subtitle), .seo-dashboard :deep(.header-subtitle-compact) { color: #1f2937; opacity: 1; }` —— 仅在 SEO Dashboard 命名空间覆盖，不影响其他页。
- 验证：seoDashboard.spec 用例 4「scoped style 含 header-subtitle color #1f2937 规则」通过。

### B-M2 竞品下半屏空白 + 插画极淡（部分修了）

- 现象：Competitors 表下方半屏空白；Briefs/Analyze 空态插画极淡。
- 改动：Competitors.vue 新增 `.empty-guidance` 说明块，填充原本"半屏空白"。Briefs/Analyze 的 el-empty 插画淡，是 element-plus 内置 SVG 默认色，本轮未替换组件——可后续用 EmptyState.vue 替换。
- 仍存在：el-empty 插画颜色未加深（element-plus 内置资源）。如需进一步美化建议单独开卡。

### B-M3 失败 Toast 遮挡右侧卡片 + 文案换行挤压（修了）

- 现象：Optimize 失败 Toast 遮挡右侧「配额使用情况」卡片，Toast 内「今日优化 1/1」换行挤压。
- 根因：ElMessage 默认 offset=16px，宽度按内容自适应，文字长时换行。
- 改动：
  1. `stores/seo.ts` 配额不足警告改为 `ElMessage({ type:'warning', message, offset:80, grouping:true })` —— Toast 下移到 navbar 下方，避免遮挡右侧卡片。
  2. `Optimize.vue` 加 scoped `:deep(.el-message)` `white-space: nowrap; max-width: 460px; top: 20px;` —— 单行不换行。
- 验证：typecheck 通过；视觉待 QA 复验。

---

## 三、编排方跨卡情报响应（BaseResponse `status` vs `code`）

后端 `backend/models/api_response.py` 的 BaseResponse 成功字段是 `status`（"success" / "error" / "warning"），不是 `code`；但 `backend/models/schemas.py` 里另有 `BaseResponse(BaseModel): success: bool = True` —— 后端实际混用了两套契约。

本轮 SEO 域内命中点（已修，统一改判 `res?.success || res?.code === 200`，两者兼容）：

| 文件:行 | 原判定 | 修正后 |
|---|---|---|
| `frontend/src/views/SEO/Keywords.vue:583` | `res.code === 200` | `res?.success \|\| res?.code === 200` |
| `frontend/src/views/SEO/Keywords.vue:947` | `res.code === 200` | `res?.success \|\| res?.code === 200` |
| `frontend/src/views/SEO/Dashboard/index.vue:322/328/332/336` | `xxxRes.code === 200` × 4 | `xxxRes?.success \|\| xxxRes?.code === 200` |
| `frontend/src/views/SEO/Competitors.vue:165` | `res.code === 200` | `res?.success \|\| res?.code === 200` |

依据：`backend/routers/seo_dashboard.py` 用 `response_model=BaseResponse`（schemas 版，`success: bool`）；`backend/models/api_response.py` 的 BaseResponse 是另一套 `status: str`。前端兼容两者，避免漏判。

未发现 SEO 域内 `String(error)` / `${error}` / `JSON.stringify(error)` 兜底渲染错误详情的命中点；Competitors.vue 的 catch 改造后已统一走 `error.response?.data.message/detail` 可读化。

---

## 四、测试证据

```bash
# 环境
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"  # node v22.22.1

# typecheck
cd frontend && npm run typecheck
# → exit 0，无输出

# 全量 vitest
npm run test
# → Test Files 1 failed | 70 passed (71)
#   Tests 1 failed | 711 passed | 3 skipped (715)
#   唯一失败：src/views/__tests__/keywordsFanout.spec.ts > 6 · 502 模型输出无效
```

**keywordsFanout.spec 失败为本轮基线已有问题**，与本卡改动无关：

```bash
git stash && npm run test -- --run src/views/__tests__/keywordsFanout.spec.ts
# 同样失败，Received: '暂无可用的AI模型...' vs Expected: 'MODEL_OUTPUT_INVALID'
git stash pop
```

该用例断言 502 时 ElMessage 文案包含 `MODEL_OUTPUT_INVALID`，但 `error-handler.ts` 把该错误码翻译成中文「暂无可用的AI模型，请先在设置中配置AI模型API密钥」——翻译层覆盖了原码。属 P0-3 卡遗留，建议归 P0-3 owner 复盘（不是 FE-3 范围）。

### 新增 vitest 鉴别力说明

| 用例文件 | 鉴别点（变异什么 → 打红 → 还原转绿） |
|---|---|
| `SystemMonitor.seo.spec.ts` 用例 1 | 把 SystemMonitor.vue 左侧百分比改回 `Math.round(percent_total) + '%'` → 显示 2% ≠ 1.5% → 打红；还原转绿 |
| `SystemMonitor.seo.spec.ts` 用例 2 | 恢复 `<el-table :data>` + 后置 `<el-empty v-if="!loading && length===0" />` → el-table 内置 "No Data" 重新出现 → 打红；还原转绿 |
| `SystemMonitor.seo.spec.ts` 用例 3 | 告警级别列改回直接渲染 `row.level` → "critical" 重新出现 → 打红；还原转绿 |
| `seoDashboard.spec.ts` 用例 1 | 把 SeoTrendChart 还原成 `.chart-placeholder` 占位 div → "评分趋势图表" + "集成 ECharts" 重新出现 → 打红；还原转绿 |
| `seoDashboard.spec.ts` 用例 2/3 | 删除评分分布 / 热门关键词的 `<el-empty>` → 空态文案消失 → 打红；还原转绿 |
| `seoDashboard.spec.ts` 用例 4 | 把 `.header-subtitle` 颜色改回 `var(--header-muted)` 或浅灰 → 源码不含 `#1f2937` → 打红；还原转绿 |
| `seoBriefsKeywordsTab.spec.ts` 用例 1 | Keywords.vue `activeView` 初始值改回 `'keywords'` → `data-active` ≠ 'questions' → 打红；还原转绿 |
| `seoBriefsKeywordsTab.spec.ts` 用例 2 | 任何地方加 `seedKeyword.value = ''` → grep 命中 → 打红；还原转绿 |
| `seoBriefsKeywordsTab.spec.ts` 用例 3 | `card-tip` 改回 "informational 问题" 或兼容路径 `<el-tag>{{ q.intent }}</el-tag>` → 文案/标签命中 "informational" → 打红；还原转绿 |
| `seoBriefsKeywordsTab.spec.ts` 用例 4 | Briefs.vue「新建 Brief」按钮 `@click` 改回 `goToKeywords` → `pushMock` 命中 `/seo/keywords?tab=questions` → 打红；还原转绿 |

---

## 五、红线自检

- ✅ 不改密码存储/登录/支付逻辑
- ✅ 不删测试账号 / QA复验- 数据
- ✅ 不回退 A1–A8 / R1–R5 / N5-2 / N7 / OBS-3 / W2 / W4 / SYS1 / GEO1
- ✅ 不自行部署；不动 `.env.test` / CF 隧道
- ✅ 报告无口令 / token / secret
- ✅ 仅 `git add <单路径>`，未用 `git add .`

---

## 六、遗留与后续

1. **B-G3 加载速度色条 vs render_blocking 文案矛盾**：需后端 `page_speed_hints.score` 把 render_blocking 折算进去，归 BE-4。
2. **B-G6 Analyze 顶栏重叠**：判定为走查归因有误（顶栏是文档流，非 sticky/fixed）。如 QA 复验仍能复现，请提供截图+滚动位置。
3. **B-M2 Briefs/Analyze el-empty 插画极淡**：element-plus 内置 SVG 默认色，未替换组件。建议后续用 `EmptyState.vue` 统一。
4. **keywordsFanout.spec 用例 6 基线失败**：error-handler 把 `MODEL_OUTPUT_INVALID` 翻译成中文，原用例断言原码。属 P0-3 遗留。
5. **Toast / 弹窗视觉复验**：B-M3、B-G4 改动靠 QA 截图复验。

---

## 七、提交说明

提交将在 `wt/fe-3` 分支，commit message：

```
fix(SEO): FE-3 修 SEO 域 B-S5/B-S6/B-S7 + B-G1…B-G7 + B-M1…B-M3

- WebsiteAudit: 启动失败读 detail、placeholder 浅色、禁用原因 inline
- Dashboard: 真实 ECharts 趋势图替换占位；评分分布/热门关键词中文空态；副标题深色字
- Briefs: 「新建 Brief」打开本页抽屉；空态呼应按钮
- Keywords: ?tab=questions 真正选中 GEO 问题地图；intent 中文映射；card-tip 去 informational
- Competitors: 空表中文 empty-text + 引导说明；所有 catch 加可读 Toast；内联校验
- Optimize: 配额三处口径自洽（已用/上限/剩余）；失败 Toast 下移不遮卡片
- SystemMonitor: CPU 左右同源；服务调用统计消双层空态；告警级别中文
- TechnicalSEO: score-item 补数字；pageSpeedScore 与色条同源
- Layout: cachedViews 增加 SeoKeywords/SeoAnalyze，页签切换保留种子词
- stores/seo.ts: 配额不足 Toast offset=80 + grouping

新增 vitest 用例 11 个（3 个 spec 文件），全绿。npm run typecheck 通过。
```
