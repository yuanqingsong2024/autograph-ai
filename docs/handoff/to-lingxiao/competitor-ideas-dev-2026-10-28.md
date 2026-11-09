# autograph.ai · 竞品周报残留开发设计（2026-10-28）

> 作者：SEO & AEO Desk（Grok Bot）｜执行：凌霄（orchestrator）｜需求来源：`analysis/competitor-ideas-2026-10-28.md`
> 派单时 develop tip：`e5676292`（`fix: restore frontend/package-lock.json…`，2026-10-21 14:22 +0800）
> 用户口述「交给凌云」= **凌霄 / orchestrator profile**（看板 assignee=`orchestrator`）

## 0. 先读：本轮是「配额门禁 + 冒烟换 tip + NextActions 证据条」，不是再开大域

上周（10-21）残留卡 `t_993e8202` 已 `done`：CI-01 observe 主路径、CI-03 可摘块、CI-05 NextActions 空态、CI-02 冒烟矩阵（tip 当时记为 `ea63b584` / 父 `dcc9a34e`）均已合入 develop。本周 develop tip 已到 **`e5676292`**（相对上周 tip `dcc9a34e` 约 +4 commits）。

本轮只做周报「建议采纳」里仍开着的项；**明确不跟**清单（Frase AI Visibility 大盘 / Surfer MCP·Agent Analytics 产品化 / 买外链 / 10+ 平台 / 知乎发布 / Clearscope AI Term 无数据源 / 伪造引用率 / OpenSEO Phase 2）一律不做。OpenSEO Phase 1 调研另有卡 `t_b690ae0a`，**本轮不碰**。

Desk 派单前代码核对（Mac `/Volumes/software/new-code/autograph.ai`，未改文件；以 `git show develop:` 为准）：

| 检查 | 结果 |
|---|---|
| `git rev-parse develop` | `e5676292` |
| Citation 观察主路径 | 上周 CI-01 已切 `observeCitation` → **不要重做** |
| PostGenerateChecklist | quotable / TL;DR / 首句等已挂；CI-03 已合入 → **不要重做** |
| NextActions 空态 | CI-05 已打磨诚实空态 → **保留**；本轮加深的是「有数据时的证据摘要行」 |
| NextActions 面板 UI | `NextActionsPanel.vue` 仅渲染 `title` + `reason`；`NextAction` 类型**无** `evidence` 字段 |
| NextActions 信号 | 已有：`citabilityRunCount`、`citabilityLowScoreDimensions`、`auditFixCount`、`auditTopPriority`、`briefDraftCount`、`citationTrackerViewed` |
| 审计深链诚实性 | `loadAuditSignals` 调的是 **`websiteAudit.getHistory`**（`/website-audit/*`），但 `auditTopPriority.route` / 生成行动 / 空态第三条当前写 **`/geo/site-audit`**（GEO 站点审计页）。诚实路由应为 **`/seo/website-audit`**（WebsiteAudit 页）。本轮一并纠正 |
| 审计证据原料 | `AuditReport.top_issues[]`（`type` / `severity` / `description`）可经 `websiteAudit.getReport(id)` 取；历史列表项已有 `issues_critical` 等计数 |
| Brief 证据原料 | `geoBriefs.list` 已能拿到草稿；本轮可取最新草稿 `title`（有则写入 evidence） |
| 配额 | `quota_engine._DEFAULT_PLAN_LIMITS` 多处 `TODO(product)`；已有 `QUOTA_LIMITS_JSON` 环境覆盖；**数值未拍板——本轮不改数字** |
| 冒烟 | `docs/testing/smoke-checklist.md` + `scripts/smoke.sh` 已有；`smoke-runs/2026-10-21.md` tip 非当前 develop；**需新建**相对 `e5676292` 的运行记录 |
| 双分不混 | `/geo/citability`、`/geo/analyze`、`/geo/eeat` 三页并存；S3 仍欠人工核对落盘 |
| 工作区旁支 | 检出可能在 `research/openseo-mcp-2026-10-25` 等旁支；本轮**从 develop 新开** `feat/competitor-ideas-2026-10-28`，不要在 research/OpenSEO 旁支上堆产品面 |

**原则：复用已有 signals / API / 路由；禁止重建监测大盘；禁止发明 Appearance Rate / SoV / 官方引用率；配额数字不拍脑袋。**

## 1. 范围与优先级

| ID | 优先级 | 项 | 动作类型 | 本轮要做 |
|---|---|---|---|---|
| CI-28-01 | P0 | 配额 PLAN_LIMITS 产品门禁 | **产品门禁 · 报告专节** | **不编造数字**；见 §3 |
| CI-28-02 | P0 | 人工冒烟相对 tip `e5676292` 重跑落盘 | 复用清单 + 新建 smoke-run | **要做** |
| CI-28-03 | P1 | NextActions「问题+证据+开工」证据条 | 复用 composable + 增补 evidence + 纠正审计路由 | **要做** |
| CI-28-04 | P1 | 双分不混文案人工核对（冒烟 S3） | 人工三页 + 小改文案（若混淆）+ 写入 smoke | **要做**（可与 CI-28-02 同文件落盘） |

### 已勾销（禁止重开）
- F13 侧栏 EEAT + Briefs
- F14 Playbook 折叠 + verify 真接
- F16 GEO audit 去空证据
- F17 NextActions 组件首版
- CI-01 observe 主路径
- CI-03 PostGenerateChecklist 可摘块 / TL;DR
- CI-05 NextActions 空态打磨
- QA-1016 BUG-001～014 及 R1/R2
- OpenSEO Phase 1 调研卡 `t_b690ae0a`（独立轨道）

## 2. 逐项设计

### CI-28-01 · 配额数值（产品门禁）

**现状（develop @ `e5676292` · `backend/services/quota_engine.py`）**

`_DEFAULT_PLAN_LIMITS` 摘录（Desk 核对）：

| plan | feature | 当前值 | 备注 |
|---|---|---|---|
| free | keyword_expand | 5 | TODO(product) |
| free | ai_generation | 1 | 已有值（无 TODO） |
| free | content_optimize | 10 | TODO(product) |
| free | geo_score | 10 | TODO(product) |
| free | website_audit | 3 | TODO(product) |
| free | citation_check | 20 | TODO(product) |
| free | geo_chat | 30 | TODO(product) |
| free | technical_seo | 10 | TODO(product) |
| free | eeat_analyze | 10 | TODO(product) |
| free | agent_chat | 20 | 无 TODO 注释 |
| pro | keyword_expand | -1 | 注释「不限」 |
| pro | ai_generation | 100 | 已有值 |
| pro | content_optimize | -1 | 注释「不限」 |
| pro | geo_score | -1 | TODO(product) |
| pro | website_audit | -1 | TODO(product) |
| pro | citation_check | -1 | TODO(product) |
| pro | geo_chat | -1 | TODO(product) |
| pro | technical_seo | -1 | TODO(product) |
| pro | eeat_analyze | -1 | TODO(product) |
| pro | agent_chat | -1 | 无 TODO 注释 |
| agency / enterprise | 各 feature | -1 | 无 TODO |

已有 `QUOTA_LIMITS_JSON` 深度合并覆盖，**无需再造配置旋钮**。

**本轮动作（开发）**
1. **不要**擅自改 free/pro/agency 数字，**不要**删 `TODO(product)` 冒充已拍板。
2. 在终态报告设专节「待产品拍板」：完整列出当前 free/pro 各 feature 占位值表 + 说明可用 `QUOTA_LIMITS_JSON` 覆盖而无需改代码。
3. 若 Desk/用户后续给出数值表，**另开卡**再改默认值并去掉对应 TODO。

**验收**
- 本分支 diff **不含**拍脑袋的限额数字变更（除非用户书面给定——本轮**未给定**）。
- 报告明确阻塞项，不假装完成产品拍板。

### CI-28-02 · 人工冒烟矩阵相对 `e5676292` 落盘

**文件**
- 复用 `docs/testing/smoke-checklist.md`（S1–S20 及 S2b/S7b）与 `./scripts/smoke.sh`
- **新建** `docs/testing/smoke-runs/2026-11-01.md`（若执行日不同，文件名用实际执行日；报告内写清 Asia/Shanghai 日期）

**动作**
1. 文件头写明：执行日（Asia/Shanghai）、`git rev-parse HEAD`（本分支 tip）、基线 develop=`e5676292`、分支名 `feat/competitor-ideas-2026-10-28`。
2. 对 S1–S20（及清单内 S2b/S7b）逐行：`通过` / `失败` / `阻塞（原因）` / `跳过（原因）`。
3. 自动化能跑的（pytest smoke、防假 rg 等）附命令与数字；人工/需登录/需外网的写明阻塞原因，**禁止编造通过**。
4. **优先覆盖**：Citability、Brief、Schema、GEOChat、引用观察（observe）、配额 S16、双分不混 S3（与 CI-28-04 同一节落盘即可）。
5. 可参考但不复制冒充：`smoke-runs/2026-10-21.md`（旧 tip）。

**验收**
- 新文件存在且含 tip sha + 勾选表；关键路径非空勾选。
- **禁止**再写一套冒烟脚手架。

### CI-28-03 · NextActions 证据摘要条（MAIN 代码）

**文件（预期）**
- `frontend/src/composables/useNextActions.ts`
- `frontend/src/components/NextActionsPanel.vue`
- `frontend/src/composables/__tests__/useNextActions.spec.ts`

**差距**
- 有数据时行动只有 `title` + 泛化 `reason`；缺少「1 行可点证据摘要」（低分维度名、审计 critical 数 / top issue 标题、Brief 草稿标题）。
- 审计信号来自 website-audit API，深链却指向 `/geo/site-audit`——用户点进去看不到对应 fix_list / issues。

**动作**
1. 扩展 `NextAction`：`evidence?: string`（一行短文案；空态可不设）。
2. `generateActions` 为每条有数据的行动填充 `evidence` 示例口径（实现可微调，须诚实、来自已有信号）：
   - 低分维度：`最近跑分偏低：综合可引用性、经验`（用实际 `citabilityLowScoreDimensions`）
   - 审计：`最近审计 critical=N`；若成功拉取 `top_issues[0].description`（或 type）则追加 `· Top：…`（取不到就只写计数，**禁止假 issue 标题**）
   - Brief：`最新草稿：《标题》`（无 title 则 `有 N 个草稿待完善` 可留在 reason，evidence 可省略或写 `草稿 N 份`）
   - 引用 Playbook / 首次 Citability：evidence 可选短引导，不编造追踪数据
3. **纠正审计路由**（含 `auditTopPriority.route`、生成行动 fallback、`emptyStateActions` 第三条）：`/geo/site-audit` → **`/seo/website-audit`**。单测里的路由断言同步更新。
4. `NextActionsPanel.vue`：有 `action.evidence` 时在 `reason` 下方（或同块次行）展示证据行；样式弱于 title、可读即可；无 evidence 不留空白占位坑。
5. **保留** CI-05 诚实空态：无信号时仍用 `emptyStateActions`，与 Dashboard onboarding 区分。
6. **禁止**：官方 AI 引用率 / Appearance Rate / Share of Voice / 买外链 / 情绪大盘措辞；禁止新造监测 API。

**验收**
- 有数据时 3–5 条可点，且至少 Citability 低分 / 审计 / Brief 三类在信号存在时带 evidence。
- 审计行动深链为 `/seo/website-audit`。
- `npx vitest run` 覆盖 `useNextActions.spec.ts` 通过（补：evidence 可选字段；审计路由；有信号时 evidence 非空的最小用例）。
- UI/文案无「官方引用率」类措辞。

### CI-28-04 · 双分不混文案核对（S3）

**页面**
- `/geo/citability`（可引用性 Score）
- `/geo/analyze`（GEO 内容分析）
- `/geo/eeat`（E-E-A-T 清单）

**动作**
1. 人工打开三页，核对标题 / 空态 / 说明文案是否把两套（或多套）分数说成同一指标。
2. 若发现混淆句：仅做**小**澄清文案（例如副标题注明「本页为 Citability，与 GEO 内容分析分相互独立」）；**禁止**合并 Score API / 改后端计分。
3. 结果写入 CI-28-02 的 smoke-run 文件 **S3** 行：`通过` 或 `失败` + 列出原句与改法。

**验收**
- smoke 表 S3 有明确结论；若改了文案，diff 仅限前端文案字符串量级。

## 3. 不在范围
- 周报「明确不适合」全表
- P2 Clearscope AI Term / Query Discovery（无诚实数据源）
- 改 `.env*`、真实发布、知乎发布、push/merge、生产库迁移
- 重做 F13–F17 / CI-01 / CI-03 / CI-05 / QA-1016
- OpenSEO Phase 2 开发或重开 Phase 1 调研
- 开验证卡 / 使用 `--goal`
- 编造 free/pro 配额数字

## 4. 分支与提交
- 从 **当前 develop** 建：`feat/competitor-ideas-2026-10-28`（已存在则 switch 过去并确认基于最新 develop=`e5676292` 或更新 tip）。
- 所有代码/冒烟报告提交只落该分支；**不 push、不 merge**。
- 建议提交粒度：`CI-28-03` 代码；`CI-28-04` 文案（若有）；`CI-28-02` 冒烟 md；信息含 `competitor-ideas-1028` 与 CI-28 编号。
- Desk 的设计/提示词/周报文档若不在分支需求内，**不要强行提交**；终态报告路径见提示词。

## 5. 终态报告路径
`docs/handoff/from-lingxiao/competitor-ideas-dev-report-2026-10-28.md`
