# R1-1b 报告 · 爬虫测试结果 UI 展示数据来源与抓取时间

## 一、做了什么

后端契约字段（顶层 `data_source` / `fetched_at`，每条 item 的 `source` / `fetched_at`）已齐全但前端完全未展示。本卡补齐 UI 层展示，纯前端改动，未动 `backend/`。

改动文件（`git diff --stat`）：

| 文件 | 改动 |
|---|---|
| `frontend/src/components/APIConfigNew/components/TestResultDialog.vue` | +135 行：汇总区新增「数据来源」「抓取时间」两个 stat；每条 item 新增「来源：/ 抓取时间：」行；新增 `formatFetchedAt()`；新增 `dataSource` / `fetchedAt` props；新增「降级数据（非平台实时榜单）」徽标；配套亮/暗主题样式 |
| `frontend/src/components/APIConfigNew/composables/useCrawlerConfig.js` | `testResultDialog` 增 `dataSource` / `fetchedAt` 状态；`testCrawler` 透传 `response.data.data_source` / `fetched_at`；重置时清空 |
| `frontend/src/components/APIConfigNew/index.vue` | 向 `<TestResultDialog>` 绑定 `:data-source` / `:fetched-at` |
| `frontend/src/components/APIConfigNew/components/GuidePanel.vue` | 「实时数据」描述文案与缓存语义对齐（见第四节裁决） |
| `frontend/src/components/APIConfigNew/components/__tests__/TestResultDialog.source-time.spec.ts` | 新增 5 条用例（来源/时间渲染、缺失占位、时间格式带时区、降级徽标） |

## 二、实现要点与根因规避

### 1. 时区安全格式化（验收：时间格式可读且正确，不得时区偏移错误）

后端 `fetched_at` 是绝对时刻（ISO，带 `Z` 或 `+08:00` 偏移）。`formatFetchedAt()` 用 `new Date(iso)` 解析后按浏览器本地时区展示，并用 `Intl.DateTimeFormat` 显式带上时区名（`CST` / `GMT+8`），时区名取不到时兜底用 UTC 偏移量。这样「平台时刻」不会和「本地时刻」混淆——展示值始终是同一个绝对时刻的本地呈现，且时区自解释。

例：`2026-12-06T08:48:00Z` → `2026-12-06 16:48 GMT+8`（CST 环境）。

### 2. 缺失占位（验收：不得出现 undefined / Invalid Date / NaN）

`formatFetchedAt()` 对 falsy、非 string、解析失败三种情况统一返回 `—`；来源同理 `dataSource || "—"`、`item.source || "—"`。测试用例 `fetched_at 缺失时显示「—」占位` 断言 `not.toContain("Invalid Date"/"undefined"/"NaN")`。

### 3. 降级显式区分（验收：不得让降级占位数据看起来像真实榜单）

在保留既有 `fallback-alert` 告警（R1/R2 逻辑，未回退）基础上，`is_fallback=true` 时汇总区额外渲染醒目徽标 **「降级数据（非平台实时榜单）」**。即使用户只扫一眼顶部 stat（现在也带了来源 `weibo/fallback` 和抓取时间），徽标也明确告知这是降级数据。测试用例 `is_fallback=true 时显式标注` 锁死该文案且同时断言既有告警 `结果为占位数据` 仍在。

### 4. 未回退既有行为

- `is_fallback` 消费逻辑（R1/R2 口径）：`useCrawlerConfig.js` 的 `fallbackOnly` 推断、`fallback-alert` 告警原样保留；新增字段是**增量**透传，不改判定。
- N4「弹窗打开期间统计即时刷新」：未触碰 `loadCrawlerStats(true)` 调用。
- R1-2 后端榜单行为：未改 `backend/`。

## 三、验证结果（DOM 断言 + 变异验证）

测试环境：Node v22.22.1（`$HOME/.nvm/versions/node/v22.22.1/bin`），vitest 1.6.1，jsdom。
说明：worktree 缺 `frontend/node_modules`（gitignore，正常），已软链到主仓同 lock 的 `node_modules`（`package-lock.json` 比对一致），只读复用、未删改他人数据。

### 全量回归（基线 622 passed / 3 skipped）

```
Test Files  57 passed (57)
     Tests  627 passed | 3 skipped (630)
```

627 = 基线 622 + 本卡新增 5 条。全绿。

### `npm run typecheck`（vue-tsc --noEmit）

exit 0，无输出（无类型错误）。

### 新增用例（`TestResultDialog.source-time.spec.ts`）

1. 汇总区展示整体 `data_source` / `fetched_at`，时间可读、带时区、无 `Invalid Date`/`undefined`/`NaN` — ✅
2. 每条 item 显示「来源：/ 抓取时间：」，来源标识出现次数 ≥ 3（含汇总区）— ✅
3. `fetched_at`/`dataSource` 缺失时显示 `—`，无 `Invalid Date`/`undefined`/`NaN` — ✅
4. 时间格式带时区后缀（匹配 `CST|GMT+8|UTC+08:00` 等），UTC 时刻正确换算 — ✅
5. `is_fallback=true` 时渲染「降级数据（非平台实时榜单）」且保留既有占位告警 — ✅

### 变异验证（验收：有鉴别力）

临时注释掉每条 item 的「来源/抓取时间」渲染行，重跑新增用例：

```
FAIL ... > 每条结果都显示其来源与抓取时间
AssertionError: expected ... to contain '来源：'
Tests  1 failed | 4 passed (5)
```

用例如预期变红（仅该用例受影响，证明渲染确实由该模板驱动），随后恢复代码。变异验证通过。

## 四、缓存语义与 GuidePanel 文案对齐（裁决理由）

**实际行为**：爬虫结果有 5 分钟缓存；缓存命中时后端返回的 `fetched_at` = 缓存写入时刻 = 真实抓取时刻（`weibo_adapter.py` 缓存分支注释明确此为设计）。因此弹窗展示的抓取时间始终是**真实抓取时刻**，用户能看到「这是哪个时刻的数据」，满足验收「让用户能看出该时刻的数据」。

**原文案张力**：`GuidePanel.vue` 原描述「直接从平台网站采集最新数据」中的「最新」与「5 分钟内可能复用缓存」有张力（GuidePanel 自己的 features 也列了「5分钟缓存机制」）。

**裁决**：验收标准明确授权——若因 5 分钟缓存导致展示的是缓存数据，文案须相应调整，并**直接举例**了候选「直接采集平台数据 · 5 分钟内复用缓存」。我据此采用该候选，因为它：
- 保留「直接采集平台数据」（真实：确实是直采，非第三方 API）；
- 显式披露「5 分钟内复用缓存」（真实：与缓存机制、与展示的抓取时刻自洽）；
- 与同卡片「自动缓存 · 5分钟缓存机制」不再矛盾；
- 是任务 body 授权的既有候选，非自造措辞。

标题「实时数据」保留（验收允许保留，且抓取时间已让用户看出是「该时刻」的数据）。

> 供 orchestrator 参考的其他候选（若认为产品措辞需再斟酌，可替换 description，无需改代码结构）：
> - 「采集平台实时榜单 · 结果缓存 5 分钟」
> - 「直连平台采集 · 抓取时间见测试结果」
> 本卡按验收授权采用 body 举例的候选，未自造最终文案；如需换用上述候选请裁决。

## 五、给下游的指引

- 后端无需改动，契约字段已按原语义消费（`data_source` / `fetched_at` / item `source` / `fetched_at`）。
- 交付为代码 + 测试 + 本报告，**未部署**（由 orchestrator 统一合并部署）。
- 提交时按明确路径 `git add`，仅提交本卡 5 个文件；worktree 的 `node_modules` 软链（untracked）不提交。
- 复验建议：打开「API 配置 → 免费爬虫 → 测试连通性」弹窗，确认汇总区有「数据来源/抓取时间」、每条结果下方有「来源：/ 抓取时间：」、降级时有橙色「降级数据（非平台实时榜单）」徽标、时间带时区。
