# 致凌霄 · QA-1016 返工提示词（2026-10-17）

把下方 `=== PROMPT START ===` 至 `=== PROMPT END ===` 整段作为指挥官任务说明执行。

=== PROMPT START ===

## 致凌霄（Hermes 指挥官 · orchestrator）

请指挥 **backend**、**frontend**（按需 **qa**）完成 **autograph.ai · QA-1016 返工**。你是指挥官：**不要亲自写业务代码**；拆可验收子任务，汇总后写终态报告。

**一切以代码实证为准**：不臆测、不做无关重构。

## 为何本轮

QA 在 develop `c586edc4` 上测出 BUG-001～014（4 个 P1）。但 develop 之后已经有 82 个提交，`fix(qa-1016)` 系列已逐条修过这 14 个 bug，后续还有多轮修复。Desk 在 `dcc9a34e` 上实测：pytest 只剩 4 条失败（配额退款），vitest 13 个文件失败（`ref is not a function`）。所以本轮是 **“先回归、再返工”**：BUG-001～014 只复测，复测失败才修；真正要开发的是 R1、R2。

## 唯一需求来源
1. `docs/design/qa-rework-2026-10-17.md`（逐条状态表、R1/R2 设计、验收标准）
2. `docs/qa/qa-report-2026-10-16.md`（QA 原始复现步骤与用例 ID）
3. 本提示词的硬约束与防死锁规则

## 仓库与基线
- 路径：`/Volumes/software/new-code/autograph.ai`，看板工作区 `dir:` 就是该目录；**不要**另开空 worktree。
- 派单时 develop tip：`dcc9a34e`。开工先 `git rev-parse develop`，有漂移写进报告。
- 开工建分支：`git switch -c fix/qa-rework-2026-10-17 develop`（已存在就 `git switch` 过去并确认基于当前 develop）。所有提交只落在这个分支。
- 工作区里未跟踪的 `docs/qa/`、`docs/design/qa-rework-*.md` 是 Desk 的文档，**不要提交、不要删除**。

## 硬约束（必须遵守）
1. **不改任何 `.env*` 文件**。`backend/.env.production` 不要打开、不要修改、不要 `git rm`；报告里列为“待用户确认”。
2. **不编造指标**：拿不到数据就返回 null /“数据不可用”，不能用 0 或默认值冒充真实结果；报告里的数字必须来自实际命令输出。
3. **知乎只采集，不发布**；本轮不做任何真实发布，发布相关只测 preview。
4. **评分互不混用**：GEO 可引用性、E-E-A-T、GEO 站点审计、站点审计 SEO/GEO 平均分各自独立，不得互相复用或合并。
5. **测试只用 `backend/venv`**：`backend/venv/bin/python -m pytest ...`、`backend/venv/bin/alembic ...`；禁止系统 python。前端在 `frontend/` 用项目依赖跑 `npx vitest run` / `vue-tsc` / `vite build`。
6. **只在 `fix/qa-rework-2026-10-17` 上 commit；不 push、不 merge、不删分支、不 rebase 已有提交。**
7. 迁移：**不对任何生产 / Railway / 真实开发库执行 stamp、upgrade、downgrade**；只在临时 SQLite 文件或 Mac 开发库的**拷贝**上操作。需要 stamp 的写方案交人工评审。
8. 不要把 vitest 自动改写的 `frontend/components.d.ts` 等无关生成文件混进提交。

## 防死锁（开子卡前必读）
1. **开子卡前先查看板 `autograph-ai` + git log**：已 done 的卡、tip 已含的修复（见设计文档第 1 节“已有修复提交”）**不要重开、不要重做**。
2. **子卡只能依赖兄弟卡**；**永远不要**把本指挥官卡设成任何子卡的 parent/upstream（禁止依赖环）。
3. 指挥官可以等子卡；**子卡不得等指挥官**。汇总/报告卡也不要 parent-depend 回本指挥卡。
4. **本指挥卡未使用 `--goal`**；`complete` 时不要依赖 goal-judge。子卡同样不要加 `--goal`。
5. 不要开“验证卡”；Desk 会在你完成后单独核验。

## 第 0 步：基线快照（先输出再拆卡）
1. `git branch --show-current`、`git rev-parse HEAD develop`、`git status -sb`
2. `hermes kanban --board autograph-ai list`
3. `backend/venv/bin/python -m pytest -m "not external" -o addopts="" -q` → 记 passed/failed/skipped
4. `cd frontend && npx vitest run` → 记文件失败数 / 用例失败数（跑完 `git checkout -- frontend/components.d.ts` 还原自动生成的改动）
5. `cd backend && ./venv/bin/alembic heads`

## 第 1 步：P1 复测（只复测，失败才修）
按设计文档第 1 节复测 BUG-001～004，用例 AG-04、AG-05、AG-06、AG-09、AUD-01、MIX-02、MIG-01、MIG-04。重点：
- BUG-001：`rg -n "/Volumes" backend/services backend/routers backend/core` 无命中；Agent 走统一 DB 配置（`compat_db` / 应用引擎），有 PG 就用 `AG_TEST_DATABASE_URL` 跑 `test_agent.py`、`test_agent_p1.py`，没有就写“未测 PG”。
- BUG-002：错误用正确 HTTP 状态（404/422/503），不是 200 + success:false。
- BUG-003：审计任务一定进入终态，失败时先 rollback 再标 failed。
- BUG-004：在开发库**拷贝**上 current / upgrade / downgrade -1 / upgrade 全部 rc=0；单头。

## 第 2 步：R1 配额退款（backend，P2）
`quota_engine.refund()` 在 `memory_fallback` 下仍去打 Redis、失败不退内存，导致开发环境失败请求被扣量。修成与扣减同一后端（开发环境对称降级，生产保持 fail-closed），并查清 `test_5xx_refunds_and_success_consumes` 里 503 变 500 的原因。验收：无 Redis 时 `backend/tests/unit/test_qa1016_quota_refund.py` 全过 + 新增“Redis 不可达时失败请求不扣量”用例；WR-02 配额用尽返回 429（或项目既定的 402），不是 500。

## 第 3 步：R2 前端 vitest（frontend，P2）
定位 `ref is not a function` / `defineComponent is not a function`：对比 `33863cbb` 前后的 `frontend/vitest.config.mts`，并确认 node_modules 与 lockfile 一致。修配置，不删测试、不 skip。验收：文件加载失败 0；`useNextActions.spec.ts` 全过（F17-02）；剩余失败逐条说明；`vue-tsc` 错误数 ≤20；`vite build` 成功。

## 第 4 步：P2/P3 与观察项复测
复测 MIG-03（全新临时 SQLite 从零 upgrade head）、GEO-02、KW-01、KW-02、WR-02、PUB-02（只 preview）、F13-02（Briefs 保持当前 SEO 分组位置，不再改动）、F14-02/03、AUTO-01；`import google.auth` 与三个 GSC 路由加载；启动日志无 `save_topic` 报错、默认不主动请求外部热点站点。失败的才修，每个修复单独 commit，提交信息带 `qa-rework-1017` 和 BUG/R 编号。

## 第 5 步：终态报告
写 `docs/handoff/from-lingxiao/qa-rework-report-2026-10-17.md`（这份报告可以提交到本分支），必须包含：
- 分支名、起点 develop SHA、终点 tip SHA、每个 commit 的 SHA + 一句话
- QA 用例 ID 逐条结果表（AG-04/05/06/09、AUD-01、MIX-02、MIG-01/03/04、GEO-02、KW-01/02、WR-02、PUB-02、F13-02、F14-02/03、F17-02、AUTO-01）：PASS / FAIL / 未测 + 证据命令
- 修复前后的 pytest 数字（passed/failed/skipped/xfailed）与 vitest 数字（文件失败 / 用例失败 / 通过），vue-tsc 错误数，vite build 结果
- `alembic heads` 输出；PG 是否测过
- 待用户确认：`backend/.env.production`；生产库 alembic_version 是否需人工处理
- 明确写出：未 push、未 merge、未改 .env、未发布任何内容

完成后指挥卡 `complete`（无 `--goal`）。

=== PROMPT END ===
