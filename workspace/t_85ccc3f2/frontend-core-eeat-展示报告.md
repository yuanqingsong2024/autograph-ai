# 前端 · CORE-EEAT 审核页展示报告

> 任务：`t_85ccc3f2`（CORE-EEAT-04 · 前端：审核页展示 CORE-EEAT 结论与修复项）
> 执行：@frontend（星河）2026-11-12
> 基线：本地 develop tip `d59b43d9`（后端 t_6fee22e1 已合入，含 core_eeat 字段）
> 契约来源：林辰交接卡 + `workspace/t_99b14441/architecture-core-eeat-接入方案.md` §6.1/§7/§12 + `workspace/t_6fee22e1/backend-core-eeat-实现报告.md` §B

## 一、变更摘要

在 GEO 审核界面（`AssetWorkspace.vue`）新增 CORE-EEAT 门禁结论展示：版本行徽标列 + 审核对话框结论面板，并挂接送审 BLOCK 拒绝错误码展示。不改写原四门展示、不新增评分体系、不新增写回正文的路径。

| 路径 | 改动 |
|------|------|
| `frontend/src/api/modules/geo_trusted.ts` | `QualityReport` 增 `core_eeat?: CoreEeatReport | null`；新增 `CoreEeatReport` 及配套类型（verdict/status/score_state/raw_score?/final_score?/cap_applied?/veto_items_failed(限定 C01·R10·T04)/veto_count/fix_items/coverage?/score_confidence/…/upstream_version/license/catalog_version/schema_version） |
| `frontend/src/views/GEO/components/CoreEeatBadge.vue` | **新增**：版本行 CORE-EEAT 徽标（BLOCK 红/FIX 橙/UNDECIDED·NOT_SCORED 灰/SHIP 绿·仍需人审/runtime 不可用「审计暂不可用」/无审计「未审计」），不替代原 overall_passed 徽标 |
| `frontend/src/views/GEO/components/CoreEeatReviewPanel.vue` | **新增**：审核对话框结论面板（fix_items 清单、veto 否决项、gaps 证据缺口、NOT_SCORED 提示、高风险内容「仅审证据与表述」、诚实文案、SHIP 人审提示） |
| `frontend/src/views/GEO/components/AssetWorkspace.vue` | 版本表新增「CORE-EEAT」列；审核对话框内嵌结论面板；提交审核错误处理抽取 `extractApiErrorMessage`（展示后端 message+error_code，不吞错误） |
| `frontend/src/utils/api-error.ts` | **新增**：错误消息提取纯函数（后端统一错误响应形状 `{message, error_code}`） |
| `frontend/src/views/GEO/__tests__/CoreEeatDisplay.spec.ts` | **新增**：16 用例（徽标/面板展示契约） |
| `frontend/src/views/GEO/__tests__/apiErrorExtract.spec.ts` | **新增**：4 用例（409 GEO_CORE_EEAT_BLOCKED 错误码展示） |
| `frontend/src/views/GEO/__tests__/CoreEeatRenderEvidence.spec.ts` | **新增**：真实 Vue 渲染证据落盘（10 场景 → render-evidence/） |

## 二、验收对照

### A. 类型 ✅

- [x] `QualityReport.core_eeat?: CoreEeatReport | null`，`CoreEeatReport` 含全部契约字段；raw_score/final_score 可选（缺省即缺省，不得显示 0）
- [x] `gates` 四门类型原样保留（未删未改）
- [x] 字段与后端实现**逐字对齐**：核对方式与 29 字段逐项表见 `字段核对表.md`（脚本比对后端组装键集 ∩ TS 字段 = 29/29，差集为空）

### B. 展示 ✅

- [x] 版本行有 `core_eeat` 时展示 verdict 徽标（BLOCK 红·显著告警含否决项 tooltip、FIX 橙·提示修复项数、UNDECIDED 灰·提示补证据、SHIP 绿·标注「仍需人审」），**不替换**原 `overall_passed` 徽标（质量门列保持不变，新增独立「CORE-EEAT」列）
- [x] 审核对话框展示**修复项清单**（FIX：id+state+reason+source，含封顶提示「一票否决已封顶 final ≤ 59」）与**证据缺口**（UNDECIDED：gaps 列表 + 「证据不充分无法出分」提示）
- [x] `score_state=NOT_SCORED` 显示「未评分 / 无门禁结论」，**不显示任何数字分数**（测试断言无数字/无 raw/final 字样）
- [x] 文案明确：「分数仅为质检摘要，不保证排名或 AI 引用；本审计不构成对搜索结果、引用或流量的任何承诺。」
- [x] 文案无「提升排名」「保证被 AI 引用」「权重提升」等承诺（测试断言逐词排除；另 grep 自证 0 命中，见 §五）

### C. 行为 ✅

- [x] 送审被 409 `GEO_CORE_EEAT_BLOCKED` 拒绝：`extractApiErrorMessage` 提取后端 message+error_code，ElMessage.error 展示「CORE-EEAT 存在 2 个及以上否决项，禁止提交审核（GEO_CORE_EEAT_BLOCKED）」，不吞错误（单测 4 条）
- [x] 前端**无**任何把审计结论写入已发布正文的路径（未新增写内容 API/字段；`publish_asset` 只认人工 approved）
- [x] 高风险内容（content_type 命中 medical/health/legal/finance/insurance/investment 等）展示「本审计仅核对证据与表述，不构成医学/法律/财务等专业意见；本结论不代表任何专业审阅背书」——**无任何「专家」字样**（含否定句也规避，防 grep 误伤）
- [x] 人工审核不可省：SHIP 徽标「仍需人审」+ 面板「仍须人工审核确认后方可批准发布；本审计结论不会自动批准或自动发布」；未新增任何自动提交审核/自动批准按钮或逻辑

### D. 边界 ✅

- [x] ❌ 未改写原四门展示（质量门列原样）、未新增第二套评分体系、未按平台另出分数
- [x] ❌ 未做 `geo-content-optimizer` / `serp-markup-builder` 界面（未触碰 GEOOptimize.vue 等）
- [x] ❌ 未合 main、未建/推 release（变更仅落本地 develop，由本卡 commit）

### E. 自测与落档 ✅

- [x] 前端用例/类型检查/构建全绿：见 §四（新增 21 用例全过；全量仅 2 个既存基线环境失败，已 stash 自证与本卡无关）
- [x] Node 22+：v22.23.1（`/Users/yuanqingsong/.local/bin`）
- [x] 产出报告：本文件 + 字段核对表 + 渲染证据 + 测试/构建输出（workspace/t_85ccc3f2/）

## 三、文案清单（新增/改动的全部 CORE-EEAT 对外文案）

| 用途 | 文案 | 位置 |
|------|------|------|
| 徽标 SHIP | `SHIP · 可送审（仍需人审）` | CoreEeatBadge |
| 徽标 FIX | `FIX · 有修复项` | CoreEeatBadge |
| 徽标 BLOCK | `BLOCK · 禁止送审` | CoreEeatBadge |
| 徽标 UNDECIDED/NOT_SCORED | `未评分 / 无门禁结论` | CoreEeatBadge |
| 徽标 runtime 不可用 | `审计暂不可用` | CoreEeatBadge |
| 徽标无审计 | `未审计` | CoreEeatBadge |
| tooltip 诚实口径 | `分数仅为质检摘要，不保证排名或 AI 引用` | CoreEeatBadge.tooltip |
| 面板 NOT_SCORED | `未评分 / 无门禁结论` + `适用项证据覆盖不完整，未产生任何评分结论` | CoreEeatReviewPanel |
| 面板 FIX | `修复项（N）` + `一票否决已封顶 final ≤ 59` | CoreEeatReviewPanel |
| 面板 BLOCK | `否决项（禁止送审）` | CoreEeatReviewPanel |
| 面板 UNDECIDED | `证据缺口（需补齐证据或人工检视）` + `证据不充分，无法出分；本结论不视为 SHIP` | CoreEeatReviewPanel |
| 面板 SHIP | `SHIP · 可送审` + `仍须人工审核确认后方可批准发布；本审计结论不会自动批准或自动发布。` | CoreEeatReviewPanel |
| 面板高风险 | `高风险领域内容：本审计仅核对证据与表述，不构成医学/法律/财务等专业意见；本结论不代表任何专业审阅背书。` | CoreEeatReviewPanel |
| 面板 footer | `分数仅为质检摘要，不保证排名或 AI 引用；本审计不构成对搜索结果、引用或流量的任何承诺。` | CoreEeatReviewPanel |
| 送审错误 | 后端 message + `（GEO_CORE_EEAT_BLOCKED）` | AssetWorkspace via api-error.ts |

## 四、自测计数（2026-11-12，Node v22.23.1）

| 项目 | 命令 | 结果 |
|------|------|------|
| 新增用例 | `npx vitest run CoreEeatDisplay.spec.ts apiErrorExtract.spec.ts CoreEeatRenderEvidence.spec.ts` | **21 passed / 0 failed** |
| 类型检查 | `npm run typecheck`（vue-tsc --noEmit） | RC=0，无错误 |
| 构建 | `npm run build`（vite build） | ✓ built in 13.51s，无错误 |
| 全量单测 | `npm run test` | **276 passed / 3 skipped / 1 failed**（1 failed 为既存基线问题，见下） |

全量 2 个失败文件（`src/test/vite-config.spec.ts` esbuild TextEncoder 环境不变量、`src/stores/geo.spec.ts` Fetch failed）经 `git stash` 排除本卡改动后在基线上复跑**同样失败**——确认与环境相关、非本卡引入。落盘 `frontend-vitest-full.txt`。

## 五、承诺性文案 grep 自证

```
rg -n "提升排名|保证被 AI 引用|权重提升" frontend/src/views/GEO/components/CoreEeat*.vue frontend/src/views/GEO/components/AssetWorkspace.vue
→ 0 命中
rg -n "专家" frontend/src/views/GEO/components/CoreEeat*.vue
→ 0 命中（高风险提示用「专业审阅背书」表述，彻底规避）
```

## 六、渲染证据

真实 Vue 渲染产物（@vue/test-utils mount）落盘 `render-evidence/`（10 场景）：
`badge-block.html` / `badge-fix.html` / `badge-undecided-not-scored.html` / `badge-ship.html` / `badge-runtime-unavailable.html` / `badge-none.html` / `panel-fix.html` / `panel-block.html` / `panel-undecided-gaps.html` / `panel-ship-highrisk-medical.html`，汇总索引 `index.md`（含 HTML 源码与关键文本摘录）。

## 七、commit

```
feat: 审核页展示 CORE-EEAT 结论与修复项（徽标列 + 结论面板 + 送审 BLOCK 错误码）
```
仅显式 add 本卡路径（frontend/src/api/modules/geo_trusted.ts、frontend/src/utils/api-error.ts、frontend/src/views/GEO/components/CoreEeatBadge.vue、CoreEeatReviewPanel.vue、AssetWorkspace.vue、frontend/src/views/GEO/__tests__/*.spec.ts 新增 3 个）。

## 八、遗留与提示

1. 全量前端测试的 2 个失败文件为环境基线问题（esbuild/TextEncoder、store fetch），未顺手修（本卡边界）。
2. 后端 `core_eeat_audit` 数值（free=2/pro=-1/agency=-1/enterprise=-1）待定价方定稿（后端报告遗留项，前端无依赖）。
3. 渲染证据基于组件级真实 Vue 渲染（stub Element Plus 外围组件）；完整浏览器级截图依赖全栈环境，不在本卡范围。
4. 本次 commit 仅本地 develop，未推远端（与本卡约定一致；远端对齐由编排方处理）。