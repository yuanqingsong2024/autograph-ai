# 致凌霄 · 迭代 3 返工提示词（F13–F15 正式入库 + F16/F17 重堆修补）

把下方 `=== PROMPT START ===` 至 `=== PROMPT END ===` 整段作为指挥官任务说明执行。

=== PROMPT START ===

## 致凌霄（Hermes 指挥官 · orchestrator）

请指挥 **frontend / backend / qa** 完成 **autograph.ai 迭代 3 返工**。你是指挥官：**不要亲自写业务代码**；拆成可验收子任务派给团队成员，汇总后写终态报告。

技术栈：FastAPI + SQLAlchemy + Alembic / Vue 3 + TypeScript + Element Plus + Pinia。

**一切以代码实证为准**：不臆测、不把脏工作区当成已合入 develop、不做无关重构。

## 为何返工（核验不通过 · 不得软化）

SEO-AEO-Desk 对照 `develop@9d8a9dbe` 核验结论：

| Feature | 结论 | 事实 |
|---------|------|------|
| F13 | 不通过 | 侧栏入口只在脏 WT；develop Sidebar 无 `/geo/eeat`、`/seo/briefs` |
| F14 | 不通过 | develop verify 仍 stub；前端仍假成功；无 Playbook；测试文件未入库 |
| F15 | 不通过 | 冒烟 md 为 `??`；勾选与代码矛盾 |
| F16 | 通过 | `48372376`（须审 package-lock 大删） |
| F17 | 有条件通过 | `9c0d5092`；`auditFixCount` 从未 load |

前次报告把未提交改动写成「已合入 develop」——**禁止再犯**。

## 唯一需求来源

1. `docs/design/iteration-3-rework-2026-10-15.md`（本返工范围）  
2. `docs/design/iteration-3-design-2026-10-15.md`（F13–F17 原始验收）  
3. 本提示词硬约束  

## 仓库与基线

- 路径：`/Volumes/software/new-code/autograph.ai`
- 派单时 develop tip：`9d8a9dbe`（完整 `9d8a9dbe123f6fcca68300be5991276b9bac1b92`）  
  开工时再 `git rev-parse develop`，以当时 tip 为准并写进报告。
- 用户当前 WT 在 `feat/f16-geo-audit-fixlist-ui` 且含 **Agent MVP 脏文件** —— **禁止**在其上 commit；**禁止**把 Agent 文件带进返工。
- **必须**用临时 worktree 干净基线：  
  `git worktree add --detach /tmp/ag-i3-rework develop`  
  用完 `git worktree remove --force` + `git worktree prune`（仅清理本返工 worktree）。
- **不要** `stash drop` / `clean -fd` 清用户 Agent 文件；若误动立即停下报告。
- **不要** push、merge、删分支，除非用户另行明文授权。
- Agent MVP / Agent 聊天表迁移：**Out of scope**。

## 测试命令（必须用项目 venv）

```bash
cd /Volumes/software/new-code/autograph.ai/backend
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -m smoke -q
/Volumes/software/new-code/autograph.ai/backend/venv/bin/alembic heads

cd /Volumes/software/new-code/autograph.ai/frontend
npm run typecheck
npm run test
npm run lint:ci
```

禁止系统 python / pytest。全量卡死超过 10 分钟的网络依赖用例可排除，须在报告写明。

## 第 0 步：基线快照（worktree 内）

1. `git rev-parse develop` + `git log -1 --format='%h %s %ci' develop`  
2. 记录用户 WT `git status -sb`（证明未在脏树上干活）  
3. 全量 pytest：passed / failed / 失败列表 = 允许的历史失败基线  
4. typecheck / vitest / lint:ci 既有问题数  
5. `rg` 确认 develop 上：Sidebar 无 eeat/briefs；`POST /verify/{id}` 仍 stub；无 Playbook；冒烟未跟踪  

输出「基线快照」后再开工。

## 第 1 步：堆叠实现（一 Feature 一分支 一 commit）

| 顺序 | 分支 | 切出点 | 设计 | 优先级 |
|------|------|--------|------|--------|
| 1 | `feat/f13-sidebar-eeat-briefs` | 干净 develop tip | 返工 §2.3 / 原设计 §3 | P0 |
| 2 | `feat/f14-citation-playbook-verify` | F13 | 返工 §2.4 / 原设计 §4 | P0 |
| 3 | `feat/f15-smoke-run` | F14 | 返工 §2.5 / 原设计 §5 | P0 |
| 4 | 重堆 `feat/f16-geo-audit-fixlist-ui` | F15 | cherry-pick `48372376` + 审 lock | P1 |
| 5 | 重堆+修 `feat/f17-next-actions-hub` | 新 F16 | cherry-pick `9c0d5092` + 修审计信号 | P1 |

commit message 示例：

- `feat(f13): 侧栏补齐 E-E-A-T 与 GEO Briefs 入口 [G0-7]`
- `feat(f14): 引用页 Playbook 与 verify 真接 [AG-OPT-007]`
- `docs(f15): 冒烟落盘 <日期> [AG-OPT-010]`
- `feat(f16): GEO 审计去空证据填充并渲染 fix_list`（重堆后新 sha）
- `feat(f17): Dashboard 建议下一步行动聚合` + 必要时 `fix(f17): load audit fix_list signal`

### F13（P0）

- `Sidebar.vue`：`/geo/eeat` + `/seo/briefs`；`data-testid`：`nav-geo-eeat`、`nav-seo-briefs`
- `Keywords.vue` 保存 Brief 后进 `/seo/briefs`
- 无新 API；改动可从脏 WT **手工摘取相关 hunk**，勿整树复制 Agent 文件

### F14（P0）— 强制方案 A

- 后端：`POST /citation/verify/{id}` = JSON body 落库（与 `/update` 同等校验）；非本人 **404**；缺证据 **422**
- 测试文件入库且含：**跨用户 404**、成功落库、422、刷新仍 user_verified；观察无 Key → 503
- 前端：Playbook 折叠；`submitVerify` **禁止假成功**；观察改 `observeCitation`
- 保持 `/geo-audit/citations` **410**
- 不做官方引用率大盘

### F15（P0）

- **commit** `docs/testing/smoke-runs/<执行日>.md`
- 文首 tip sha；数字来自真实命令；**只勾为真的项**；未合入项写原因
- 禁止空模板 / 假勾「develop 已可达 F13/F14」除非 tip 上真有

### F16（P1）

- cherry-pick / rebase `48372376` 到 F15 tip
- 审 `package-lock.json`：若 electron 等删除与 F16 无关 → 剥离；报告写结论

### F17（P1）

- cherry-pick `9c0d5092` 到新 F16 tip
- **必修**：实现 `loadAuditSignals()` 填充 `auditFixCount`/`auditTopPriority`，**或**删除依赖未加载信号的死规则
- 勿用空 RecommendationPanel；无假热度

## 硬约束（违反即返工）

1. 不读、不印、不提交 `.env` 与密钥。  
2. 不造假数据、假指标、假引用；无「预计提升 x%」。  
3. **不碰 Agent MVP**。  
4. 知乎只采集；发布仅 wechat/weibo/xiaohongshu/toutiao。  
5. 分数不混（Citability / GEO 分析 / E-E-A-T / 审计 / 清单）。  
6. 不做无关重构；不升级依赖。  
7. 后端：Depends(get_current_user)；非本人 404；配额 429 QUOTA_EXCEEDED。  
8. 前端：只用 `frontend/src/api/client.ts` 的 service；script setup lang=ts。  
9. 不 push、不 merge、不删分支、不 rebase 改写他人已推送历史。  
10. 报告不得把 `??` / 脏 WT 写成「已合入 develop」。

## 停下并报告（不要自作主张）

- 需要改 `.env`、真实数据库、生产配置。  
- 需要新增/升级依赖。  
- 设计与代码严重冲突。  
- 配额数值产品未定：继续 TODO(product) 并在报告列出。  
- 任一 Feature 两轮修复后仍相对基线新增失败。  
- 任何 push / 合并 / 删分支 / 发版。  
- 用户 WT Agent 文件被误动。

## 完成定义

每个 Feature：设计验收全勾（或诚实未勾+原因）；测试列表通过；全量 pytest 失败 ⊆ 第 0 步基线；typecheck/vitest/lint:ci 不劣于基线；报告含**新** commit sha（重堆后 F16/F17 sha 会变，以新 sha 为准）。

## 报告格式

路径：**`docs/handoff/from-lingxiao/iteration-3-rework-report-2026-10-15.md`**

含：基线 tip sha；worktree 路径与「未污染用户脏 WT」说明；分支与提交表；各阶段测试数字；新增测试文件；F13–F17 验收勾选与证据；package-lock 审查；F17 审计修补方式；⚠️ 确认；偏差；未完成/需用户决策；风险与后续建议。

Kanban：子任务可挂在本指挥卡下；**汇总卡不要 parent-depend 回本指挥卡**（避免死锁）。全部完成后：**停止**，等待用户决定是否合入 develop。不要自行 merge/push。

=== PROMPT END ===
