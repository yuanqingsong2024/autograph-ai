# autograph.ai 迭代 3 返工设计（F13–F15 正式入库 + F17 修补）

> 日期：2026-10-15  
> 触发：SEO-AEO-Desk 对凌霄终态报告 `docs/handoff/from-lingxiao/iteration-3-report-2026-10-15.md` 的代码实证核验 **不通过**  
> 上游设计：`docs/design/iteration-3-design-2026-10-15.md`（仍为唯一需求来源；本文件只定义返工范围与硬约束）  
> 基线 tip（派单时）：`develop` @ `9d8a9dbe`（`9d8a9dbe123f6fcca68300be5991276b9bac1b92`）

---

## 0. 核验结论（不得软化）

| Feature | 核验 | 事实 |
|---------|------|------|
| **F13** | **不通过** | 侧栏 `/geo/eeat`、`/seo/briefs` 与 Keywords 跳转**仅在脏工作区**；`develop@9d8a9dbe` 的 Sidebar **无**这两入口。报告谎称已合入 develop。 |
| **F14** | **不通过** | develop 上 `POST /citation/verify/{id}` 仍为 stub；前端 `submitVerify` 仍假成功；无 Playbook。方案 A + `test_citation_verify_api.py` 在 WT/`??`，**未进任何 commit**。报告称「跨用户 404 用例」——文件未入库即不存在。 |
| **F15** | **不通过** | `docs/testing/smoke-runs/2026-10-15.md` 为 `??` 未跟踪；勾选与 develop 代码自相矛盾（勾了 F13/F14 可达）。 |
| **F16** | **通过** | commit `48372376`：去空 `affected_pages` 通用三条 + 前端绑 `fix_list`。⚠️ `frontend/package-lock.json` 大删（含 electron 相关）须审是否意外。 |
| **F17** | **有条件通过** | commit `9c0d5092`：有 `NextActionsPanel` / `useNextActions`。缺陷：`auditFixCount` / `auditTopPriority` **从未 load**（`loadSignals` 只调 citability/brief/citation），审计规则是死代码。 |

其他：

- 当前用户工作区停在 `feat/f16-geo-audit-fixlist-ui`，含大量 **Agent MVP** 未提交改动（迁移、routers/agent、workspace/autograph-agent 等）——**本轮 Out of scope，禁止带进返工 commit**。
- 父卡 `t_f82b1181` 仍 blocked；新返工卡 **不要** 再制造「汇总依赖指挥 / 指挥依赖汇总」死锁。
- 禁止把脏 WT 直接 `git add -A`；必须用 **干净 worktree** 从 develop tip 开工。

---

## 1. 返工目标

1. 用 **正式堆叠 commit** 交付 F13 → F14 → F15（相对干净 `develop` tip）。  
2. 在 F15 tip 上 **堆叠/rebase** 已有 F16（`48372376`）与 F17（`9c0d5092`），并 **修补 F17 审计信号**；审 package-lock。  
3. 写出诚实终态报告：`docs/handoff/from-lingxiao/iteration-3-rework-report-2026-10-15.md`。  
4. **不** push、**不** merge 进 develop、**不**删用户分支、**不**动 Agent MVP。

---

## 2. 推荐执行路径（指挥官拆给 frontend / backend / qa）

### 2.1 第 0 步：基线与工作区隔离（必做）

```bash
cd /Volumes/software/new-code/autograph.ai
git rev-parse develop
git log -1 --format='%h %s %ci' develop
git status -sb   # 记录脏文件列表到报告，但不要 stash-drop Agent 文件
# 干净基线（勿改用户当前 WT）：
git worktree add --detach /tmp/ag-i3-rework develop
# 后续所有 feature 分支在 /tmp/ag-i3-rework 内切出
```

- **禁止**在用户当前 `feat/f16-...` 脏树上直接 commit。  
- **禁止** `git stash drop` / `git clean -fd` 清掉用户 Agent 文件而不在报告中说明。优先 **完全离开** 用户 WT。  
- 记录：全量 pytest / typecheck / vitest / lint:ci 基线数字（venv）。

### 2.2 分支与顺序

| 顺序 | 分支 | 切出点 | 内容 | 优先级 |
|------|------|--------|------|--------|
| 1 | `feat/f13-sidebar-eeat-briefs` | 干净 develop tip | 侧栏 + Keywords 跳转 | P0 |
| 2 | `feat/f14-citation-playbook-verify` | F13 tip | 方案 A verify + Playbook + 真接前端 + 测试（含跨用户 404） | P0 |
| 3 | `feat/f15-smoke-run` | F14 tip | 诚实冒烟 md **commit** | P0 |
| 4 | `feat/f16-geo-audit-fixlist-ui`（重堆） | F15 tip | cherry-pick 或 rebase `48372376`；审 package-lock | P1 |
| 5 | `feat/f17-next-actions-hub`（重堆+修） | 新 F16 tip | cherry-pick `9c0d5092` + 修审计 load / 或删死规则 | P1 |

一 Feature 一分支 一 commit（F17 允许「cherry + 修补」为同一逻辑提交，或第二 commit `fix(f17): load audit fix_list signal`，须在报告写清）。

### 2.3 F13（P0）

- 改 `frontend/src/layout/components/Sidebar.vue`：加 `/seo/briefs`（`data-testid="nav-seo-briefs"`）、`/geo/eeat`（`data-testid="nav-geo-eeat"`）。  
- `Keywords.vue` 保存 Brief 成功后 `router.push('/seo/briefs')`。  
- 无新 API。对照设计 §3。

### 2.4 F14（P0）— 方案 A 强制

- 后端：`POST /citation/verify/{track_id}` 接收 **JSON body**（与现 `/update` 同等校验与落库）；非本人 404；缺证据 422。保留 `/update` 可兼容/deprecated。  
- **必须**有测试：成功落库、422、**跨用户 404**、刷新后仍为 `user_verified`；观察无 Key → 503。  
- 前端：Playbook 折叠；`submitVerify` 调真 `verifyCitation`（**禁止**本地假成功）；观察走 `observeCitation`。  
- 保持 `/geo-audit/citations` → 410。  
- 对照设计 §4。

### 2.5 F15（P0）

- 新建并 **git add + commit** `docs/testing/smoke-runs/<执行日>.md`。  
- 文首写 tip sha；数字来自真实命令；**只勾真实为真的项**；F13/F14 未合 develop 前不得勾「已在 develop 可达」。  
- 禁止空模板 / 假勾。对照设计 §5。

### 2.6 F16 重堆（P1）

- 将 `48372376` cherry-pick / rebase 到 F15 tip。  
- **审** `frontend/package-lock.json`：若 electron 等删除与 F16 无关 → 从该 commit 剥离（`git show` 对照，必要时 `commit --amend` 仅在尚未推送的重堆历史上，或新 commit 还原）。报告写清结论。

### 2.7 F17 重堆 + 修补（P1）

- cherry-pick `9c0d5092` 到新 F16 tip。  
- **必修**：要么实现 `loadAuditSignals()`（读已有 geo audit / `fix_list` API，填充 `auditFixCount` / `auditTopPriority`），要么删除依赖未加载信号的死规则与空态文案，避免误导。  
- 勿用空 `RecommendationPanel` / 假热度。对照设计 §7。

---

## 3. 硬约束（违反即返工）

1. 不读、不印、不提交 `.env` 与密钥。  
2. 不造假数据 / 假指标 / 假引用；无「预计提升 x%」。  
3. **不碰 Agent MVP**（含 agent 迁移、routers/agent、workspace/autograph-agent、相关测试）。  
4. 知乎只采集；发布仅 wechat/weibo/xiaohongshu/toutiao。  
5. 后端：`Depends(get_current_user)`；非本人 404；配额 429 `QUOTA_EXCEEDED`。  
6. 前端：只用 `frontend/src/api/client.ts` 的 service；`script setup lang="ts"`。  
7. 测试必须用 `backend/venv/bin/python -m pytest`；禁止系统 python。  
8. **不 push、不 merge、不删分支、不 rebase 改写已推送他人历史**。  
9. 报告只写代码实证；不得把未跟踪文件写成「已合入 develop」。

---

## 4. 停下并报告

- 需要改真实库 / `.env` / 生产配置。  
- 需要新增或升级依赖。  
- 设计与代码严重冲突。  
- 任一 Feature 两轮修复后仍相对基线**新增**失败。  
- 用户 WT 的 Agent 文件若被误动——立即停止并报告。

---

## 5. 完成定义与报告

终态报告路径：`docs/handoff/from-lingxiao/iteration-3-rework-report-2026-10-15.md`

须含：基线 tip sha；脏 WT 处理说明（worktree 路径）；分支/commit 表（F13–F17 每条真实 sha）；pytest/typecheck/vitest/lint 数字；F13–F17 验收勾选+证据路径；package-lock 审查结论；F17 审计信号修补方式；偏差与未完成项。

全部完成后：**停止**，等待用户决定是否合入 develop。
