# 致凌霄 · 竞品周报残留开发提示词（2026-10-21）

把下方 `=== PROMPT START ===` 至 `=== PROMPT END ===` 整段作为指挥官任务说明执行。

=== PROMPT START ===

## 致凌霄（Hermes 指挥官 · orchestrator）

请指挥 **frontend**（按需 **backend** / **qa**）完成 **autograph.ai · 竞品周报 2026-10-21 残留开发**。你是指挥官：**不要亲自写业务代码**；拆可验收子任务，汇总后写终态报告。

**一切以代码实证为准**：不臆测、不做无关重构。用户说「凌云」即指你（凌霄 / orchestrator）。

## 为何本轮

竞品周报 `analysis/competitor-ideas-2026-10-21.md`：F13–F17 已进 develop，公开竞品本周几乎无新 changelog。下一执行序是收口残留，不是再开大域。

Desk 核对 develop tip=`dcc9a34e`：观察 Tab 仍走 `checkCitation`；F11 可摘块检测器在 composable 里已有但清单 UI 未挂；冒烟缺相对当前 tip 的 S1–S20 人工矩阵；配额数字仍 `TODO(product)`（已有 `QUOTA_LIMITS_JSON`，本轮不编造数字）。

## 唯一需求来源
1. `docs/design/competitor-ideas-dev-2026-10-21.md`（逐项设计与验收）
2. `analysis/competitor-ideas-2026-10-21.md`（周报原文；「明确不适合」表禁止做）
3. 本提示词的硬约束与防死锁规则

## 仓库与基线
- 路径：`/Volumes/software/new-code/autograph.ai`；看板工作区 `dir:` 就是该目录；**不要**另开空 worktree。
- 派单时 develop tip：`dcc9a34e`。开工先 `git fetch`（若可）+ `git rev-parse develop`，有漂移写进报告。
- 开工建分支：`git switch -c feat/competitor-ideas-2026-10-21 develop`（已存在就 `git switch` 过去并确认基于当前 develop）。所有提交只落这个分支。
- **不要**在 `fix/qa-rework-2026-10-17` 上堆本轮产品面（该旁支未合 develop，且已 done）。
- 工作区未跟踪的 Desk 文档（本设计/提示词、旧 qa 文档等）**不要删除**；是否提交设计文档不强制，终态报告必须写到指定路径。

## 硬约束（必须遵守）
1. **不改任何 `.env*` 文件**（含 `backend/.env.production`：不打开、不修改、不 `git rm`）。
2. **不编造指标**：拿不到数据就 null /「数据不可用」/ 冒烟标「阻塞」；报告数字必须来自实际命令输出。Jina 观察是启发式，**禁止**营销为官方 AI 引用监控；禁止发明 Appearance Rate / 引用率提升百分比。
3. **知乎只采集，不发布**；本轮不做任何真实发布。
4. **评分互不混用**：Citability / GEO 内容分析 / E-E-A-T / GEO 站点审计 / 网站审计分数各自独立，文案与实现不得合并冒充。
5. **测试只用 `backend/venv`**：`backend/venv/bin/python -m pytest ...`；禁止系统 python。前端在 `frontend/`：`npx vitest run` / `vue-tsc` / `vite build`。
6. **只在 `feat/competitor-ideas-2026-10-21` 上 commit；不 push、不 merge、不删分支、不 rebase 已推送历史（本分支本来就不应 push）。**
7. 不要把 vitest/unplugin 自动改写的 `frontend/components.d.ts` 等无关生成文件混进提交。
8. **不要重做**已 done 的 F13–F17、Playbook+verify、GEO 空证据去除、QA-1016。

## 防死锁（开子卡前必读）
1. **开子卡前先查看板 `autograph-ai` + git log/status**：已 done 的卡、tip 已含的能力**不要重开、不要重做**。
2. **子卡只能依赖兄弟卡**；**永远不要**把本指挥官卡设成任何子卡的 parent/upstream（禁止依赖环）。
3. 指挥官可以等子卡；**子卡不得等指挥官**。汇总/报告卡也不要 parent-depend 回本指挥卡。
4. **本指挥卡未使用 `--goal`**；`complete` 时不要依赖 goal-judge。子卡同样不要加 `--goal`。
5. **不要开验证卡**；Desk 会在你完成后单独核验。

## 第 0 步：基线快照（先输出再拆卡）
1. `git branch --show-current`、`git rev-parse HEAD develop`、`git status -sb`
2. `hermes kanban --board autograph-ai list`
3. 确认观察路径仍为 `checkCitation`：`rg -n "checkCitation|observeCitation" frontend/src/views/GEO/CitationTracker.vue frontend/src/api/modules/citationTracker.ts`
4. 确认清单 UI 与检测器差距：`rg -n "ITEM_CONFIGS|first-sentence|tldr|CHECKLIST_GROUPS" frontend/src/components/PostGenerateChecklist.vue frontend/src/composables/usePostGenerateSignals.ts`
5. （可选）`cd frontend && npx vitest run composables/__tests__/usePostGenerateSignals.spec.ts` 记基线；跑完还原自动生成文件改动

## 本轮交付（按序）

### CI-01（P0，frontend）· 观察改 `observeCitation`
- 页内观察主路径改为 `observeCitation` → `POST /citation/observe`；对齐 `CitationObserveRequest`。
- 错误态可见（含 503）；成功/失败文案与 Playbook 一致；无「官方引用监控」。
- 保留 F14 `submitVerify` / `verifyCitation`。
- 验收：请求打到 `/observe`；失败不假成功。

### CI-02（P0，可派 qa 或指挥官汇总）· 冒烟落盘
- 新建 `docs/testing/smoke-runs/2026-10-21.md`：tip sha + S1–S20（及 S2b/S7b）人工/自动勾选；复用既有 checklist 与 `smoke.sh`；禁止新脚手架。
- 无凭据/无外网标阻塞原因，不编造通过。
- 引用观察项须在 CI-01 合并进本分支后勾选（子卡依赖兄弟 CI-01，不依赖指挥卡）。

### CI-03（P1，frontend）· 可摘块加深
- 将已有 F11 四项挂进 `PostGenerateChecklist` 的 `ITEM_CONFIGS`（可用分组）；新增 TL;DR/摘要启发式项；修 `detectSelfContainedParas` 的 `'warn'` 非法状态。
- 深链 Citability 复测；文案只称规则检测。
- 验收：生成后可见 ≥2 条新增 AI 结构检查；相关 vitest 通过。

### CI-04（产品门禁，不开发改数）
- **不要**改 `PLAN_LIMITS` 数字、不要删 `TODO(product)`。
- 终态报告专节列出当前占位表 + `QUOTA_LIMITS_JSON` 已可覆盖；待用户/PM 拍板后再开卡。

### CI-05（可选，frontend）· NextActions 空态打磨
- 不阻塞指挥卡；可开兄弟子卡。诚实空态、深链可点；禁止监测大盘。

## 终态报告
写 `docs/handoff/from-lingxiao/competitor-ideas-dev-report-2026-10-21.md`（可提交到本分支），必须包含：
- 分支名、起点 develop SHA、终点 tip SHA、每个 commit 的 SHA + 一句话
- CI-01～05 逐条：PASS / FAIL / 跳过（产品门禁）/ 未做（可选）+ 证据
- 观察请求路径证据；清单新增项列表；冒烟文件路径与 tip；配额「待拍板」表
- vitest/pytest 相关数字（跑过的才写）
- 明确写出：未 push、未 merge、未改 .env、未发布、未做「明确不跟」清单、未使用 `--goal`

完成后指挥卡 `complete`（无 `--goal`）。

=== PROMPT END ===
