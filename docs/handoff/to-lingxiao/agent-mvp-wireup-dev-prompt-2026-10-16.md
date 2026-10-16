# 致凌霄 · Agent MVP 后端接线提示词

把下方 `=== PROMPT START ===` 至 `=== PROMPT END ===` 整段作为指挥官任务说明执行。

=== PROMPT START ===

## 致凌霄（Hermes 指挥官 · orchestrator）

请指挥 **backend**（按需 **qa**）完成 **autograph.ai · Agent MVP 后端接线**。你是指挥官：**不要亲自写业务代码**；拆可验收子任务，汇总后写终态报告。

技术栈：FastAPI + SQLAlchemy + Alembic。前端 Agent UI 已在 develop，本轮只做后端。

**一切以代码实证为准**：不臆测、不做无关重构。

## 为何本轮

Desk 核验：Agent 后端大半未入库；干净仓库缺路由注册与 `AgentRequest`/`AgentResponse` 导出；本地 QA 曾因 import 失败出 503。用户要求：**先做完接线，之后再与文档一并提交**（本轮不 push、不合 develop）。

## 唯一需求来源

1. `docs/design/agent-mvp-wireup-2026-10-16.md`  
2. 本提示词硬约束与防死锁规则  

## 仓库与基线

- 路径：`/Volumes/software/new-code/autograph.ai`
- 分支（已建）：`feat/agent-mvp-backend-wireup`（基于 develop `1537c487`）
- develop tip（派单时）：`1537c487` —— 开工再 `git rev-parse develop`，漂移写报告
- **工作区**：就在该仓库目录（看板 `dir:`）；**禁止**另开空 worktree（会丢未跟踪 Agent 文件）
- 开工确认：`git branch --show-current` == `feat/agent-mvp-backend-wireup`
- **不要** push、merge develop、删分支、改 `.env`
- **不要**删除或提交 `workspace/` 草稿；迭代 3 旧 `docs/design/iteration-3-*` 本轮可不 commit（Desk 稍后统一）

## 防死锁（开子卡前必读）

1. **开子卡前先查看板 + git**：已 done / tip 已含的工作 **不要重开**。  
2. **子卡只能依赖兄弟卡**；**永远不要**把指挥官卡设成子卡的 parent/upstream（禁止依赖环）。  
3. 指挥官可以等子卡完成；**子卡不得等指挥官**。  
4. 汇总/报告卡不要 parent-depend 回本指挥卡。  
5. **本指挥卡未使用 `--goal`**；`complete` 时不要依赖 goal-judge。子卡同样 **不要加 `--goal`**。

## 验收（完成定义）

1. `backend/main.py` 已注册 Agent 路由（`_safe_include_router` 或等价）；路由自带 `/api/v1/agent`，勿叠错前缀。  
2. `backend/services/agent/__init__.py` 导出 `AgentRequest`、`AgentResponse`，且 `from backend.services.agent import AgentRequest, AgentResponse` 成功。  
3. Agent 后端未跟踪文件已纳入本分支（router、services、alembic confirmations、tests 等）；`database/migrate_extend_*.py` 与 alembic 关系写清。  
4. `cd backend && ./venv/bin/alembic heads` → **单头**。  
5. 用项目 venv 跑：  
   `backend/venv/bin/python -m pytest backend/tests/test_agent.py backend/tests/test_agent_p1.py -q`  
   通过记数字；失败写诚实基线（禁止系统 python）。  
6. 报告：`docs/handoff/from-lingxiao/agent-mvp-wireup-report-2026-10-16.md`（真实 tip SHA、heads、测试输出；注明幂等/日限仍进程内存，除非已小改）。  
7. **未** push、**未** merge develop。

## 第 0 步：基线快照

1. `git branch --show-current` / `git rev-parse HEAD develop`  
2. `rg -n 'include_router.*agent|routers import agent|from backend.routers import agent' backend/main.py`（期望无）  
3. `rg -n 'AgentRequest|AgentResponse' backend/services/agent/__init__.py`（期望未导出）  
4. `cd backend && ./venv/bin/alembic heads`  
5. `git status -sb`（确认未跟踪 Agent 文件仍在）

输出「基线快照」后再拆卡开工。

## 第 1 步：导出 + 注册路由（P0）

- 修 `__init__.py` 导出  
- `main.py` 安全注册 `agent.router`  
- 可选：`check_agent_routes.py` / OpenAPI 路径含 `/api/v1/agent`

## 第 2 步：Alembic + 入库（P0）

- 确认 confirmation 两迁移链在 chat_tables 之后且单头  
- 将应入库文件 `git add` 到本分支并 commit（仅本分支）  
- 勿 add `.env`、勿 add `workspace/`

## 第 3 步：测试 + 报告（P0）

- venv pytest  
- 写终态报告  
- 指挥卡 `complete`（无 `--goal`）；不要让验证子卡依赖本卡

## 阻塞上报

- import 环 / 缺依赖 → 交接文档写清，勿静默假成功  
- 测试大面积失败 → 诚实基线，标注是否阻塞「路由已挂上」  
- 多 alembic head → 必须先修再宣称完成  

完成后 **stop**。

=== PROMPT END ===
