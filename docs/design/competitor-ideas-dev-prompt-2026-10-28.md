# 致凌霄 · 竞品周报残留开发提示词（2026-10-28）

把下方 `=== PROMPT START ===` 至 `=== PROMPT END ===` 整段作为指挥官任务说明执行。

=== PROMPT START ===

## 致凌霄（Hermes 指挥官 · orchestrator）

请指挥 **frontend**（按需 **qa** / **backend**）完成 **autograph.ai · 竞品周报 2026-10-28 残留开发**。你是指挥官：**不要亲自写业务代码**；拆可验收子任务，汇总后写终态报告。

**一切以代码实证为准**：不臆测、不做无关重构。用户说「凌云」即指你（凌霄 / orchestrator）。

## 为何本轮

竞品周报 `analysis/competitor-ideas-2026-10-28.md`：上周 CI-01/03/05 已进 develop（tip 现为 `e5676292`）。公开竞品本窗口偏稀疏（Frase Recommendations 形态可借鉴证据条，监测大盘不跟）。下一执行序是：配额门禁报告 + 相对新 tip 冒烟 + NextActions 证据条 + 双分文案核对——**不是再开大域**。

Desk 核对 develop tip=`e5676292`：配额仍多处 `TODO(product)`（有 `QUOTA_LIMITS_JSON`，本轮不编造数字）；冒烟缺相对 `e5676292` 的新 smoke-run；NextActions 仅 title+reason，审计深链误指 `/geo/site-audit`（信号却来自 website-audit）；双分 S3 仍欠人工落盘。

## 唯一需求来源
1. `docs/design/competitor-ideas-dev-2026-10-28.md`（逐项设计与验收）
2. `analysis/competitor-ideas-2026-10-28.md`（周报原文；「明确不适合」表禁止做）
3. 本提示词的硬约束与防死锁规则

## 仓库与基线
- 路径：`/Volumes/software/new-code/autograph.ai`；看板工作区 `dir:` 就是该目录；**不要**另开空 worktree。
- 派单时 develop tip：`e5676292`。开工先 `git fetch`（若可）+ `git rev-parse develop`，有漂移写进报告。
- 开工建分支：`git switch -c feat/competitor-ideas-2026-10-28 develop`（已存在就 `git switch` 过去并确认基于当前 develop）。所有提交只落这个分支。
- **不要**在 `research/openseo-mcp-2026-10-25` 或其它 research/OpenSEO 旁支上堆本轮产品面。
- 工作区未跟踪的 Desk 文档（本设计/提示词、周报 md、旧 qa/openseo 文档等）**不要删除**；是否提交设计文档不强制，终态报告必须写到指定路径。

## 硬约束（必须遵守）
1. **不改任何 `.env*` 文件**（含 `backend/.env.production`：不打开、不修改、不 `git rm`）。
2. **不编造指标**：拿不到数据就 null /「数据不可用」/ 冒烟标「阻塞」；报告数字必须来自实际命令输出。禁止 Appearance Rate / SoV / 官方 AI 引用率 / 引用率提升百分比。
3. **知乎只采集，不发布**；本轮不做任何真实发布。
4. **评分互不混用**：Citability / GEO 内容分析 / E-E-A-T / GEO 站点审计 / 网站审计分数各自独立，文案与实现不得合并冒充。
5. **测试只用 `backend/venv`**：`backend/venv/bin/python -m pytest ...`；禁止系统 python。前端在 `frontend/`：`npx vitest run` / `vue-tsc` / `vite build`。
6. **只在 `feat/competitor-ideas-2026-10-28` 上 commit；不 push、不 merge、不删分支、不 rebase 已推送历史（本分支本来就不应 push）。**
7. 不要把 vitest/unplugin 自动改写的 `frontend/components.d.ts` 等无关生成文件混进提交。
8. **不要重做**已 done 的 F13–F17、CI-01 observe、CI-03 可摘块、CI-05 空态、Playbook+verify、QA-1016。
9. **不要改配额数字、不要删 `TODO(product)`**（用户尚未书面给定 free/pro 表）。

## 防死锁（开子卡前必读）
1. **开子卡前先查看板 `autograph-ai` + git log/status**：已 done 的卡、tip 已含的能力**不要重开、不要重做**。OpenSEO 卡 `t_b690ae0a` 不在本轮范围。
2. **子卡只能依赖兄弟卡**；**永远不要**把本指挥官卡设成任何子卡的 parent/upstream（禁止依赖环）。
3. 指挥官可以等子卡；**子卡不得等指挥官**。汇总/报告卡也不要 parent-depend 回本指挥卡。
4. **本指挥卡未使用 `--goal`**；`complete` 时不要依赖 goal-judge。子卡同样不要加 `--goal`。
5. **不要开验证卡**；Desk 会在你完成后单独核验。

## 第 0 步：基线快照（先输出再拆卡）
1. `git branch --show-current`、`git rev-parse HEAD develop`、`git status -sb`
2. `hermes kanban --board autograph-ai list`
3. 确认 NextActions 现状：`rg -n "evidence|auditTopPriority|/geo/site-audit|/seo/website-audit" frontend/src/composables/useNextActions.ts frontend/src/components/NextActionsPanel.vue`
4. 确认配额 TODO：`rg -n "TODO\\(product\\)|_DEFAULT_PLAN_LIMITS|QUOTA_LIMITS_JSON" backend/services/quota_engine.py`
5. （可选）`cd frontend && npx vitest run composables/__tests__/useNextActions.spec.ts` 记基线；跑完还原自动生成文件改动

## 本轮交付（按序）

### CI-28-01（P0，产品门禁，不开发改数）
- **不要**改 `PLAN_LIMITS` 数字、不要删 `TODO(product)`。
- 终态报告专节列出当前 free/pro（及 agency 概要）占位表 + `QUOTA_LIMITS_JSON` 已可覆盖；待用户/PM 拍板后再开卡。

### CI-28-02（P0，可派 qa 或指挥官汇总）· 冒烟落盘
- 新建 `docs/testing/smoke-runs/2026-11-01.md`（或实际执行日）：tip sha + S1–S20（及 S2b/S7b）人工/自动勾选；复用既有 checklist 与 `smoke.sh`；禁止新脚手架。
- 优先：Citability / Brief / Schema / GEOChat / 引用观察 / 配额 S16 / 双分 S3。
- 无凭据/无外网标阻塞原因，不编造通过。

### CI-28-03（P1，frontend）· NextActions 证据条
- 扩展 `NextAction.evidence?: string`；有信号时填充一行证据；面板展示 evidence。
- 审计深链（含空态第三条）改为 `/seo/website-audit`（信号来自 websiteAudit）。
- 可选：对最新审计 `getReport` 取 `top_issues[0]` 作证据；失败则只写 critical 计数。
- Brief 证据尽量带草稿标题。
- 保留诚实空态；禁止官方引用率措辞。
- 验收：相关 vitest 通过。

### CI-28-04（P1，frontend 文案 + qa 勾选）· 双分不混
- 人工打开 `/geo/citability`、`/geo/analyze`、`/geo/eeat`；混淆则小改文案；**禁止**合并 Score API。
- 结论写入 smoke-run 的 S3。

## 终态报告
写 `docs/handoff/from-lingxiao/competitor-ideas-dev-report-2026-10-28.md`（可提交到本分支），必须包含：
- 分支名、起点 develop SHA、终点 tip SHA、每个 commit 的 SHA + 一句话
- CI-28-01～04 逐条：PASS / FAIL / 跳过（产品门禁）+ 证据
- NextActions evidence 示例与审计路由证据；冒烟文件路径与 tip；配额「待拍板」表
- vitest/pytest 相关数字（跑过的才写）
- 明确写出：未 push、未 merge、未改 .env、未发布、未做「明确不跟」清单、未使用 `--goal`、未改配额数字

完成后指挥卡 `complete`（无 `--goal`）。

=== PROMPT END ===
