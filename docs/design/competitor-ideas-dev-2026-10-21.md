# autograph.ai · 竞品周报残留开发设计（2026-10-21）

> 作者：SEO & AEO Desk（Grok Bot）｜执行：凌霄（orchestrator）｜需求来源：`analysis/competitor-ideas-2026-10-21.md`
> 派单时 develop tip：`dcc9a34e`（`docs: clarify PgBouncer timezone note`，2026-10-17 02:57 +0800）
> 用户口述「交给凌云」= **凌霄 / orchestrator profile**（看板 assignee=`orchestrator`）

## 0. 先读：本轮是「收口残留」，不是再开 F13–F17

上周竞品周报点名的侧栏 EEAT/Briefs、Citation Playbook+verify、GEO 空证据、Dashboard「建议下一步」**已在 develop @ `dcc9a34e` 落地**（F13–F17）。看板 `autograph-ai` 上对应卡全部 `done`（含 `t_ba72f87a` QA-1016 返工）。

本轮只做周报「建议采纳」里仍开着的项；**明确不跟**清单（Surfer 监测大盘 / Frase Appearance Rate / AEOlens Index / BotRank / 知乎发布 / 扩平台 / MCP 产品化 / 协作 SSE / Clearscope AI Term 无数据源）一律不做。

Desk 派单前代码核对（Mac `/Volumes/software/new-code/autograph.ai`，未改文件）：

| 检查 | 结果 |
|---|---|
| `git rev-parse develop` | `dcc9a34e` |
| Citation 页观察主路径 | `CitationTracker.vue` 仍 `import checkCitation` + `handleCheck` → `checkCitation`（约 L471/L587）；`observeCitation` 已在 `frontend/src/api/modules/citationTracker.ts` 导出并打 `POST /citation/observe`，**页内未用** |
| Playbook / verify | F14 已完成；`submitVerify` → `verifyCitation` 真 API；**不要重做** |
| PostGenerateChecklist UI | `ITEM_CONFIGS` 仅原 10 项（含「开头有直接回答段」）；**无** TL;DR；**未挂** F11 四项 |
| `usePostGenerateSignals` | F11 四项检测函数 + `CHECKLIST_ITEMS` / `CHECKLIST_GROUPS` **已有**（`first-sentence-direct` / `fact-blocks` / `self-contained-paras` / `quotable-sentences`），vitest 已覆盖；`detectSelfContainedParas` 会返回 `'warn'`（不在 `SignalStatus` 联合类型内）——接线时一并修 |
| 配额 | `quota_engine._DEFAULT_PLAN_LIMITS` 多处 `TODO(product)`；已有 `QUOTA_LIMITS_JSON` 环境覆盖；**数值未拍板** |
| 冒烟 | `docs/testing/smoke-checklist.md` 有 S1–S20 表；`smoke-runs/2026-10-15.md` tip=`b55ac40a`，**无**相对 `dcc9a34e` 的人工全勾矩阵 |
| NextActions | F17 组件 + `emptyStateActions` 已导出；空态文案可打磨（可选） |
| 工作区旁支 | `fix/qa-rework-2026-10-17` @ `b3725103` 相对 develop 超前 2 个 commit（配额退款 + vitest），**未合 develop**；本轮**不要**在该分支上继续堆产品面，从 **develop** 新开分支 |

**原则：复用已有 API/检测器；禁止重建监测大盘；禁止发明引用率指标。**

## 1. 范围与优先级

| ID | 优先级 | 项 | 动作类型 | 本轮要做 |
|---|---|---|---|---|
| CI-01 | P0 | Citation 观察主路径改 `observeCitation`（G3-5 / OPT-007） | 复用 API + 改前端接线 | **要做** |
| CI-02 | P0 | 人工冒烟 S1–S20 相对当前 tip 落盘（OPT-010） | 复用清单 + 新建 smoke-run | **要做**（以文档/勾选为主；无凭据项标阻塞原因） |
| CI-03 | P1 | PostGenerateChecklist「可摘块」加深（F11 / OPT-006 衍生） | 接线已有检测器 + 增补 TL;DR | **要做** |
| CI-04 | P1 | 配额 free/pro 数值拍板（QuotaEngine） | **产品门禁** | **不编造数字**；见 §3 |
| CI-05 | P1 可选 | NextActions 空态/优先级打磨（F17） | 小改文案/优先级 | **可选子卡**，不阻塞指挥卡 complete |

### 已勾销（禁止重开）
- F13 侧栏 EEAT + Briefs
- F14 Playbook 折叠 + verify 真接
- F16 GEO audit 去空证据三条填充
- F17 NextActions 组件首版
- QA-1016 BUG-001～014 及 R1/R2（已在 `t_ba72f87a` 完成；旁支未合不影响本轮产品面）

## 2. 逐项设计

### CI-01 · Citation 观察改走 `/observe`

**文件（预期）**
- `frontend/src/views/GEO/CitationTracker.vue`（路径大小写以仓库为准）
- `frontend/src/api/modules/citationTracker.ts`（只读复用，一般不用改后端）

**差距**
- 观察 Tab /「检测」按钮仍走旧 `checkCitation` → `/citation/check`
- `observeCitation` 已导出；后端 `POST /api/v1/citation/observe` 已存在

**动作**
1. 观察主路径改为 `observeCitation`；请求体对齐 `CitationObserveRequest`（`content_title`、`content_url?`、`tracking_keywords` ≤5）。
2. 结果区展示 `observation.status`（`observed` / `not_observed` / `error`）、`method`/`provider`、`disclaimer`；失败（含无 Jina Key → 503）**可见**，禁止 toast「成功」假象。
3. Playbook 文案与行为一致：观察 ≠ 官方 AI 引用监测；UI **无**「官方引用监控 / Appearance Rate」类措辞。
4. **保留** `submitVerify` → `verifyCitation`；不要拆掉 F14。
5. 旧 `checkCitation`：若页内无其它入口可停止 import；若后端测试/其它页仍依赖则不动后端路由。

**验收**
- 网络面板或前端封装：观察请求打到 `/citation/observe`（不是 `/citation/check`）。
- 无 Key / 服务错误时用户能看到错误态；不假成功。
- Playbook 与观察结果口径一致。
- 相关 vitest / 既有 citation 单测不回退；缺测则补最小前端单测或手工步骤写进报告。

### CI-02 · 人工冒烟矩阵落盘

**文件**
- 复用 `docs/testing/smoke-checklist.md`（S1–S20）与 `./scripts/smoke.sh`
- **新建** `docs/testing/smoke-runs/2026-10-21.md`（或执行日；文件名日期与报告一致即可）

**动作**
1. 文件头写明：执行日（Asia/Shanghai）、`git rev-parse HEAD`（或 develop tip）、分支名。
2. 对 S1–S20（及清单内 S2b/S7b）逐行：`通过` / `失败` / `阻塞（原因）` / `跳过（原因）`。
3. 自动化能跑的（pytest smoke、防假 rg 等）附命令与数字；人工/需登录/需外网的写明阻塞原因，**禁止编造通过**。
4. 特别覆盖：Citability、网站审计、GEO Site Audit、Briefs、EEAT、Schema、生成清单、引用观察（改 observe 后）、配额闸、四平台边界、AI crawler / llms.txt、双分不混。

**验收**
- 新文件存在且含 tip sha + 勾选表；关键路径非空勾选。
- **禁止**再写一套冒烟脚手架。

### CI-03 · 清单可摘块加深

**文件**
- `frontend/src/composables/usePostGenerateSignals.ts`（增补 TL;DR 检测；修 `'warn'`）
- `frontend/src/components/PostGenerateChecklist.vue`（`ITEM_CONFIGS` 挂上 F11 项 + TL;DR；可用 `CHECKLIST_GROUPS` 分组展示）
- `frontend/src/composables/__tests__/usePostGenerateSignals.spec.ts`（补 TL;DR；`'warn'` 不得再出现）

**现状**
- 检测层已有 4 项 AI 结构规则，**UI 未展示** → 用户生成后看不见「可摘块」加深。
- 缺 TL;DR / SUMMARY 段规则。

**动作**
1. 把 `first-sentence-direct`、`fact-blocks`、`self-contained-paras`、`quotable-sentences` 写入 `ITEM_CONFIGS`（文案可用 CHECKLIST_ITEMS.name；深链优先 `/geo/citability` 复测，禁止「提升 x% 引用率」）。
2. 新增 `tldr-summary`（或等价 id）：启发式检测文首/文末是否存在 TL;DR / 摘要 / SUMMARY 段（中英关键词即可）；kind=auto。
3. `detectSelfContainedParas`：`'warn'` 改为 `'fail'` 或 `'pass'`（按阈值语义选一，并更新单测）；类型与实现一致。
4. 生成成功后清单可见 **≥2 条** 新增 AI 结构检查（相对原「开头有直接回答段」之外的新增项）。
5. 文案只称「规则检测 / 启发式结构检查」，**禁止**宣称官方引用率或挪用竞品营销数字。

**验收**
- 生成流可见新项；`npx vitest run` 覆盖 `usePostGenerateSignals` 相关用例通过。
- UI/文案无引用率承诺。

### CI-04 · 配额数值（产品门禁）

**现状**
- `_DEFAULT_PLAN_LIMITS` 多处 `TODO(product)`。
- 已有 `QUOTA_LIMITS_JSON` 深度合并覆盖，**无需再造配置旋钮**。

**本轮动作（开发）**
1. **不要**擅自改 free/pro 数字，**不要**删 `TODO(product)` 冒充已拍板。
2. 在终态报告设专节「待产品拍板」：列出当前 free/pro 各 feature 占位值表 + 说明可用 `QUOTA_LIMITS_JSON` 覆盖而无需改代码。
3. 若 Desk/用户后续给出数值表，另开卡再改默认值并去掉对应 TODO。

**验收**
- 本分支 diff **不含**拍脑袋的限额数字变更（除非用户书面给定）。
- 报告明确阻塞项，不假装完成 P1-2 产品拍板。

### CI-05 · NextActions 空态打磨（可选）

**文件**
- `frontend/src/composables/useNextActions.ts`
- `frontend/src/components/NextActionsPanel.vue`（若需）

**动作（小单）**
- 空态三条与 Dashboard onboarding 不重复啰嗦；标题/reason 诚实（无数据时引导首胜）。
- 有数据时 3–5 条可点，route 映射现有路由（citability / briefs / audit / citation 等）。
- **禁止**接入官方多模型引用率或外链市场。

**验收**
- 空态诚实；深链可点；既有 `useNextActions.spec.ts` 不回退。

## 3. 不在范围
- 周报「明确不适合」全表
- P2 Clearscope AI Term Presence（无诚实数据源）
- 改 `.env*`、真实发布、知乎发布、push/merge、生产库迁移
- 重做 F13–F17 / QA-1016
- 开验证卡 / 使用 `--goal`

## 4. 分支与提交
- 从 **当前 develop** 建：`feat/competitor-ideas-2026-10-21`（已存在则 switch 过去并确认基于最新 develop）。
- 所有代码/冒烟报告提交只落该分支；**不 push、不 merge**。
- 建议提交粒度：`CI-01` / `CI-03` /（可选）`CI-05` 分 commit；`CI-02` 冒烟 md 可单独 commit；信息含 `competitor-ideas-1021` 与 CI 编号。
- Desk 的设计/提示词文档若不在分支需求内，**不要强行提交**；终态报告路径见提示词。

## 5. 终态报告路径
`docs/handoff/from-lingxiao/competitor-ideas-dev-report-2026-10-21.md`
