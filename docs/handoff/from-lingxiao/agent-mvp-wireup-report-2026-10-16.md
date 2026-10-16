# autograph.ai · Agent MVP 后端接线终态报告

> 日期：2026-10-16（上海时间 / CST）  
> 指挥卡：`t_bc14c5be`（done，仅拆单）  
> 子卡：`t_a474096e`（done，导出+路由）；`t_df64d003`（archived，Hermes backend crash×2）；`t_371cc11e`（Desk 接手测试+报告）  
> 执行：Desk 在仓库 dir 完成入库门禁、写工具注册补齐、pytest、报告与功能分支 commit  
> 分支：`feat/agent-mvp-backend-wireup`  
> 状态：**接线完成（功能分支已 commit；未 push、未合 develop）**

---

## 1. 基线

| 项 | 值 |
|----|-----|
| develop / 分支起点 | `1537c487` |
| 开工前 tip | `1537c487`（与 develop 对齐） |
| 看板 | autograph-ai |
| 工作区 | `/Volumes/software/new-code/autograph.ai`（dir，非空 worktree） |

---

## 2. 看板处理

| 卡 | 结果 |
|----|------|
| `t_bc14c5be` | 保持 done（拆单） |
| `t_a474096e` | 保持 done（`main.py` include agent；`AgentRequest`/`AgentResponse` 导出） |
| `t_df64d003` | **archived**。backend worker crash×2 gave_up：`update_paused` / `API_SERVER_KEY` + Feishu gateway 冲突；**非业务验收失败** |
| `t_371cc11e` | Desk reclaim → reassign orchestrator → block；测试+报告由 Desk 完成后再 archive |

---

## 3. 接线结果

### 3.1 路由

- `backend/main.py`：`_safe_include_router(agent.router, "Agent 智能助手")`
- `agent.router.prefix = /api/v1/agent`（未叠错前缀）
- 路由数：9（sessions CRUD、messages、capabilities、confirmations）

### 3.2 导出

- `from backend.services.agent import AgentRequest, AgentResponse`：**OK**

### 3.3 Alembic

```
2026_10_15_extend_agent_confirmations (head)
```

单头。链：`f8_citation_verification_v1` → `2026_10_14_add_agent_chat_tables` → `…_confirmations` → `…_extend_agent_confirmations`。

### 3.4 写工具注册（本轮 Desk 补齐）

`tool_registry.initialize_mvp_tools` 原先只注册只读 MVP；`tools/write/*` 已有实现但未注册，导致 P1 两测失败。已注册：

- `content.save_draft@v1`（medium / on_write）
- `citation.start_tracking@v1`（high / on_write）
- `content.publish@v1`（critical / always，handler=fail-closed `publish_disabled`）

注册后工具共 9 个。

---

## 4. 测试

命令（venv）：

```bash
./backend/venv/bin/python -m pytest backend/tests/test_agent.py backend/tests/test_agent_p1.py -q
```

| 轮次 | 结果 |
|------|------|
| 补写工具前 | **62 passed, 2 failed**（`TestWriteToolRegistry`：`content.save_draft@v1` / metadata 为 None） |
| 补写工具后 | **64 passed, 0 failed**（约 2.0s） |

---

## 5. 已知缺口（诚实）

1. **幂等**：`idempotency.py` 仍为进程内 `_cache`（单进程/开发）。  
2. **日限**：`action_limiter.py` Redis 不可用时进程内 `_memory`；生产路径设计为 Redis fail-closed，但默认未强制连上 Redis。  
3. **`database/migrate_extend_*.py`**：未纳入本 commit（与 alembic 重复风险）；生产以 alembic 为准。  
4. **硬编码 sqlite 路径**：写工具里仍有绝对路径指向本机 `database/autograph_ai.db` —— 可 follow-up。  
5. **未** push、**未** merge develop；迭代 3 docs / `workspace/` **未**进本 commit。

---

## 6. Commit（本分支）

- 范围：Agent 后端接线相关（router/services/alembic confirmations/tests/verify 脚本/本轮 design+本报告）  
- 排除：`workspace/`、`docs/design/iteration-3-*`、旧 iteration-3 handoff、`database/migrate_extend_*.py`  
- SHA：`e091a402109c50a969fc23fee37ecdd3a38ebaff`
- 相对 develop：超前 2 个提交（wireup e091a402 + docs SHA；未 push）

---

## 7. 结论

Agent MVP **后端接线可验收**：路由挂上、导出可用、Alembic 单头、venv 下 agent 相关 pytest **64/64 通过**。剩余为 Redis 化幂等/日限与写工具 DB 路径等 follow-up，**不阻塞本分支入库**。合 develop / 与迭代 3 文档一并提交由用户/Desk 下一步决定。
