# autograph.ai · Agent MVP 后端接线（wireup）

> 日期：2026-10-16（上海时间）  
> 触发：用户确认 Agent 后端半成品要先做完，再与迭代 3 设计/交接文档一并提交  
> 基线：`develop` @ `1537c487`（已 push origin）；本轮分支：`feat/agent-mvp-backend-wireup`  
> 前端 Agent UI / `frontend/src/api/modules/agent.ts` **已在 develop**，本轮只补后端接线与入库

---

## 0. 现状（Desk 已核）

| 项 | 事实 |
|----|------|
| 分支 | 已从 develop 建 `feat/agent-mvp-backend-wireup`，未跟踪 Agent 后端文件在此工作区 |
| `main.py` | **未** `include_router` Agent |
| `services/agent/__init__.py` | **未**导出 `AgentRequest` / `AgentResponse`（QA 曾报 `AGENT_UNAVAILABLE` / cannot import） |
| 未跟踪代码 | `backend/routers/agent.py`、`backend/services/agent/*`（除已跟踪的 `__init__.py` / `tool_registry.py`）、两份 confirmation alembic、`backend/tests/test_agent*.py`、check/verify 脚本 |
| Alembic | `2026_10_14_add_agent_chat_tables` 已在 develop；未跟踪链 `…_confirmations` → `…_extend_agent_confirmations`；当前工作区 `alembic heads` 单头 `2026_10_15_extend_agent_confirmations` |
| 幂等 / 日限 | `idempotency.py` / `action_limiter.py` 仍为**进程内内存** —— 本轮报告中诚实标注；Redis fail-closed **可 follow-up**，除非改动很小 |
| 前端 | Agent 面板已在 develop，期望前缀 `/api/v1/agent` |
| `workspace/` | **本轮不动**（草稿保留） |

---

## 1. 本轮目标（仅接线 + 可验收）

1. 在 `backend/main.py` **注册** Agent 路由（建议 `_safe_include_router` 或等价 try/except，失败不拖垮整站）。  
2. 修复 `backend/services/agent/__init__.py`：导出 `AgentRequest`、`AgentResponse`（及路由实际 import 所需符号）。  
3. 将 Agent 后端相关未跟踪文件纳入本分支（routers / services / alembic confirmations / tests；`database/migrate_extend_*.py` 若与 alembic 重复则说明去留，勿双写生产路径）。  
4. **Alembic 单头**：`alembic heads` 只有一个 head；必要时修 `down_revision`，禁止多头。  
5. 用 **`backend/venv`** 跑 `backend/tests/test_agent.py`、`backend/tests/test_agent_p1.py`：通过则记数字；失败则诚实基线（失败列表 + 是否阻塞接线），**禁止**改用系统 python。  
6. 终态报告：`docs/handoff/from-lingxiao/agent-mvp-wireup-report-2026-10-16.md`（真实 SHA、heads、测试输出）。  
7. **停止**：不 push、不 merge 进 develop、不改 `.env`、不删 `workspace/` 草稿；本轮**不要**把迭代 3 的 `docs/design/iteration-3-*` / `docs/handoff` 旧文档塞进「与 Agent 一并提交」——那由 Desk 在 Agent 完成后统一提交。

---

## 2. 推荐执行

### 2.1 工作区

- 仓库：`/Volumes/software/new-code/autograph.ai`  
- **已在分支** `feat/agent-mvp-backend-wireup`（基于 `1537c487`）。  
- 用看板 `dir:` 工作区即可；**不要**另开空 worktree（否则看不到未跟踪 Agent 文件）。  
- 开工前：`git branch --show-current` 必须是本分支；`git rev-parse develop` 仍应为 `1537c487`（漂移则写报告）。

### 2.2 接线要点

```python
# main.py — 示例（按仓库现有 _safe_include_router 风格）
try:
    from backend.routers import agent
    _safe_include_router(agent.router, "Agent 智能助手")
except ImportError as e:
    logger.warning(f"⚠️ agent 路由导入失败: {e}")
```

注意：`agent.router` 已自带 `prefix="/api/v1/agent"`，**不要**再叠一层错误前缀。

```python
# services/agent/__init__.py — 必须可被 routers/agent.py 使用
from .runtime import AgentRuntime, AgentRequest, AgentResponse
# 更新 __all__
```

### 2.3 测试命令（必须 venv）

```bash
cd /Volumes/software/new-code/autograph.ai
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests/test_agent.py backend/tests/test_agent_p1.py -q
# 或在 backend 目录下用同 venv，路径以能 import backend 为准
cd backend && ./venv/bin/alembic heads
```

### 2.4 提交范围（本分支内允许）

- 允许：Agent 接线相关代码 + alembic + 本轮设计/报告；commit 仅在 `feat/agent-mvp-backend-wireup`。  
- 禁止：push、merge develop、提交 `.env`、把无关 `workspace/` 清掉或带进 commit。  
- 迭代 3 旧 docs 未跟踪文件：**本轮可不 commit**（留给 Desk 与 Agent 一并提交）；也不要 delete。

---

## 3. 验收清单

- [ ] `rg -n 'agent' backend/main.py` 可见注册  
- [ ] `from backend.services.agent import AgentRequest, AgentResponse` 成功  
- [ ] `alembic heads` 单头  
- [ ] agent 相关 pytest：通过数字 **或** 诚实失败基线写进报告  
- [ ] 报告含分支 tip SHA；**未**声称已合 develop / 已 push  
- [ ] 幂等/日限仍为进程内存（或已做小改）——报告注明  

---

## 4. Out of scope

- 前端改动（已在 develop）  
- Redis 化幂等/限流（除非极小 follow-up）  
- 合并 develop / push origin  
- 清理或提交 `workspace/` 草稿  
- 改 Hermes / judge / 看板配置  
