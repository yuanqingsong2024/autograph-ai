# P0-2-FE · GEOSiteAudit.vue 适配后端 `/geo-audit/website` 契约（报告）

任务：`t_fe75e08e`　上游后端卡：`t_cf8f44d8`（commit `a808df19`）
分支：`autograph-ai/t_fe75e08e-p0-2-fe-geositeaudit.vue-geo-audit-websi`
Worktree：`/Volumes/software/new-code/autograph.ai/.worktrees/t_fe75e08e`

---

## 1. 契约核对结论（实测请求到的响应键集合）

> 说明：后端 commit `a808df19` **不在本 worktree 分支上**（本分支基于 develop `c264fbb8`，后端改动在其兄弟分支 `wt/t_cf8f44d8-p0-2-geo-audit-contract`）。因此我**直接读取后端源码 `git show a808df19:...` 逐字段核对**，并以其契约测试 `test_geo_audit_website_contract.py` 的断言为交叉验证。以下键集合来自后端 `routers/geo_audit.py` 的 `/website` 返回体 + 契约测试 `assert set(summary.keys()) == {...}`。

### `/geo-audit/website` 响应（`{success, data}`，拦截器 `client.ts:71-80` 已 `return response.data`）

`data` 顶层键：`summary` / `fix_list` / `ranking_rule` / `prioritized_suggestions`(空数组占位) / `common_issues`(空数组占位) / `pages`

`data.summary` 键集合（契约测试固定，且断言**禁止**出现 `analyzed_pages`/`overall_geo_score`/`overall_grade`/`dimension_scores`）：

| 后端键 | 实测来源 |
|---|---|
| `pages_analyzed` | `report.analyzed_pages` |
| `total_pages` | `report.total_pages` |
| `pages_failed` | `total_pages - analyzed_pages` |
| `avg_geo_score` | `round(report.overall_geo_score, 1)` |
| `dimension_avgs` | `{structure, answerability, eeat, readability}`（契约测试断言恰好 4 键） |
| `issues_summary` | `{critical}`，= fix_list 中 `priority=="high"` 条目数 |

`data.fix_list[]` 键：`issue_key` / `type` / `priority` / `message` / `action` / `dimension` / `dimension_label` / `dimension_avg` / `affected_pages`(int) / `pages_analyzed`(int) / **`evidence_pages`(URL 字符串数组)** / `fix_target{route,query}` / `rank_reason`(string[])

`data.pages[]`（= `page_results`）键：`url` / `status` / `geo_score` / `structure_score` / `citation_score` / `entity_score` / `readability_score` / `suggestions`（**无 `title`**）

### 与本卡裁定的一致性
- ✅ 后端字段为准、前端适配，前端未自行改口径。
- ✅ summary 不含 `overall_grade`（裁定表也未列）→ 前端等级标签改由 `avg_geo_score` 分档派生（见 §2-D）。
- ✅ 后端**不返回** `top_issues`（`auditWebsiteGeo` 类型里原声明过）→ 前端「问题页面」卡改读 `pages`（见 §2-E）。
- ⚠️ 差异点（非冲突，已按后端实际实现修正）：后端 `/report` PDF 导出端点是 **`POST /geo-audit/report`（接收 `WebsiteAuditRequest` 请求体）**，而非前端原调用的 `GET /geo/audit/{id}/export`；且 `/website` 响应**无 `id` 键**。→ 已一并修正（见 §2-F）。

---

## 2. 改动文件清单

| 文件 | 改动 |
|---|---|
| `frontend/src/api/modules/geoAudit.ts` | `AuditSummary`→后端键集（`pages_analyzed/total_pages/pages_failed/avg_geo_score/dimension_avgs{structure,answerability,eeat,readability}/issues_summary{critical}`）；`EvidencePage`→`string`；`FixItem` 补 `rank_reason?: string[]`；`auditWebsiteGeo` data 去掉后端不返回的 `url/domain/audit_time/top_issues/platform_recommendations`；`exportAuditReport` 改为 `POST /geo-audit/report` 接收 `WebsiteAuditRequest` |
| `frontend/src/views/GEOSiteAudit/GEOSiteAudit.vue` | 概览读 `avg_geo_score`/`pages_analyzed`/`issues_summary.critical`；四维度条读 `dimension_avgs.{eeat,answerability,structure,readability}`；证据页 `v-for="(pageUrl,…)" :href="pageUrl"` + `getUrlPath(pageUrl)`；等级标签按 `avg_geo_score` 分档；失败态 `auditError`+`el-result`；导出判据改 `summary+lastAuditRequest`；`problemPages` computed 读 `pages` |
| `frontend/src/test/geoSiteAuditContract.spec.ts`（新增） | 5 用例：概览四块取值 / 四维度条 / 证据页字符串渲染 / 失败态 / 导出判据 |

注：类型对齐（`AuditSummary`/`EvidencePage`/`FixItem`/`auditWebsiteGeo` data、概览三块+四维度条+证据页改读）与上游后端卡 `a808df19` 已完成部分一致——我以 `git checkout a808df19 -- <两文件>` 为基线，再补齐该卡**未覆盖的前端独有缺口**（等级标签、问题页面卡、失败态、导出判据与端点、单测）。

---

## 3. 逐条验收项实测证据

| 验收项 | 结论 | 证据 |
|---|---|---|
| 不再出现 `analyzed_pages`/`overall_geo_score`/`dimension_scores`（Vue） | ✅ | `grep -c "analyzed_pages\|overall_geo_score"` on Vue = **0**；Vue 内 `dimension_scores.` 命中 **0** |
| 同上（`geoAudit.ts`） | ✅ | 仅剩 2 处 `dimension_scores`，均属 `/optimize` 端点(line 219)与**页面级** `PageAnalysis`(line 48)，**不属于** `/website summary`；与上游契约对齐版逐字一致 |
| 概览四块全部有值 | ✅ | 单测用 `avg_geo_score=72.5 / pages_analyzed=8, total_pages=10 / issues_summary.critical=3` fixture，断言渲染含 `72.5`、`8/10`、`3`，且不含 `undefined`/`NaN` —— 通过 |
| 四条维度条（dimension_avgs 四键） | ✅ | 断言 `.el-progress-bar__inner` 的 `width` 含 `49.7%`/`58.2%`/`65%`/`81.3%`（对应 eeat/answerability/structure/readability）—— 通过 |
| 证据页可点击且显示 URL | ✅ | 断言 `a.evidence-link` 的 `href` = URL 字符串本身、文本 = `/a`·`/b`（`getUrlPath`）—— 通过 |
| 维度标签可见 | ✅ | 断言渲染含后端 `dimension_label='结构'` —— 通过 |
| 失败态明确不留空白 | ✅ | 新增 `auditError` + `el-result` 失败卡；失败用例断言含 `审计失败`+detail 文案、无 `undefined/NaN`、`.overview-grid` 不渲染 —— 通过 |
| 导出按钮判据不依赖 id | ✅ | 判据改 `summary && lastAuditRequest`；用例断言按钮未禁用、`exportAuditReport` 收到 `{url}` 而非 id —— 通过 |
| 类型与后端响应一致 | ✅ | `AuditSummary` 键集与契约测试 `set(summary.keys())` 完全对应；`auditWebsiteGeo` data 已剔除后端不返回的必填字段 |
| 前端单测覆盖（四块/证据页/失败态） | ✅ | 新增 5 用例全绿 |
| 变异后打红 | ✅ | 见 §4 |
| `npm run typecheck` 通过 | ✅ | `vue-tsc --noEmit` exit 0（Node v22.23.1） |
| 不改后端任何文件 | ✅ | `git status` 仅 2 个前端文件改动 + 1 新增测试；未触碰 `backend/**` |

全量回归：**`npm test` → 655 passed / 3 skipped / 61 files**（改动未破坏任何既有用例）。

---

## 4. 变异测试结果（打红验证）

### 变异 1：`avg_geo_score` → `overall_geo_score`
```
改前：Tests  5 passed (5)
改后：Tests  1 failed | 4 passed (5)
      FAIL > 概览四块全部有值：GEO 总分=avg_geo_score…
```
✅ 精确变红（概览取值用例）。已恢复。

### 变异 2：证据页 `pageUrl` → `page.url` / `page.title`
```
改前：Tests  5 passed (5)
改后：Tests  1 failed | 4 passed (5)
      FAIL > 修复清单证据页按 URL 字符串渲染…
```
✅ 精确变红（证据页用例）。已恢复。

---

## 5. typecheck / lint 输出

```
$ npm run typecheck   # vue-tsc --noEmit，Node v22.23.1
typecheck_exit=0

$ npm run lint:ci     # eslint src --ext ...
✖ 16829 problems (0 errors, 16829 warnings)   # 全仓既有 prettier 风格告警，无 error
lintci_exit=0

改动文件单独 eslint：0 errors
```

---

## 6. 给下游（QA / review）的指引

- **验证入口**：`frontend/src/test/geoSiteAuditContract.spec.ts`（5 用例）+ `npm run typecheck`。
- **运行时复测建议**：因 `/website` 概览四块、四维度条、证据页、失败态、导出判据均改动，建议 QA 起前后端联调跑一次真实审计，确认：①概览四块有值；②证据页可点且显示 URL 路径；③审计失败弹出失败卡；④导出按钮可用并触发 `POST /geo-audit/report` 下载 PDF。
- **留待 P1-6**：`answerability` 是 `citation_score` 代理、`eeat` 是 `entity_score` 代理的**标注文案**本卡未做（按裁定归 P1-6），当前仅正确渲染数值。
- **未做项**：未新增 `overall_grade`（后端不返回，改由 `avg_geo_score` 分档派生为「优秀/良好/待改进/较差」）；`problemPages` 取 `pages` 按 geo_score 升序前 10 条（后端无 `top_issues`）。
- Node 环境：本机默认 node 为 volta v20，跑 vitest 会因 rolldown 报错；统一 `export PATH="$HOME/.local/bin:$PATH"`（node v22.23.1）。
