# autograph.ai 迭代 3 · 二次返工设计（F14 前端补齐 + F17 审计真接）

> 日期：2026-10-15  
> 触发：SEO-AEO-Desk 对返工终态 `docs/handoff/from-lingxiao/iteration-3-rework-report-2026-10-15.md` 的再核验 —— **有条件通过，不建议合 develop**  
> 上游：`docs/design/iteration-3-rework-2026-10-15.md`、`docs/design/iteration-3-design-2026-10-15.md`  
> 基线 tip（派单时）：`develop` @ `9d8a9dbe`（`9d8a9dbe123f6fcca68300be5991276b9bac1b92`）—— **仍未合入、勿 merge/push**

---

## 0. 再核验结论（不得软化）

| Feature | 结论 | 事实 |
|---------|------|------|
| F13 | 通过 | `2d336f69` 侧栏入口齐全 |
| **F14** | **有条件通过** | 后端 `8a5ea5f6` / `b55ac40a` 已在堆叠上；前端 Playbook + `submitVerify→verifyCitation` **仅在** `76f63c69`（分支 `feat/f14-citation-playbook-verify`）。**最终 tip `0a89314d` 的祖先链不含 `76f63c69`**；tip 上 `CitationTracker.vue` 仍是「临时模拟验证成功」假成功。 |
| F15 | 通过 | `52205074` 冒烟已入库 |
| F16 | 通过 | `2b722fdc` 去空填充 + fix_list |
| **F17** | **有条件通过** | `0a89314d` 实现了 `loadAuditSignals()`，但请求 **不存在的** `GET /geo-audit/recent`；失败被 catch 静默清零 —— 审计「下一步」实际永远空，且看起来像「没问题」。 |

当前堆叠（相对 develop）：

```
9d8a9dbe (develop)
  └─ 2d336f69 F13
       └─ 8a5ea5f6 F14 后端
            └─ b55ac40a F14 测试补丁
                 ├─ 76f63c69 F14 前端 Playbook+真 verify  ← 侧枝，未进 tip
                 └─ 52205074 F15
                      └─ 2b722fdc F16
                           └─ 0a89314d F17  ← 当前 tip（仍假成功 + 假 recent）
```

用户工作区仍可能含 **Agent MVP** 脏文件 —— **本轮 Out of scope，禁止带进 commit**。

---

## 1. 本轮目标（仅两处修补）

1. **Fix1 · F14 前端进 tip**：把 `76f63c69` cherry-pick（或等价 rebase）接到当前堆叠 tip，使**最终 tip** 含 Playbook 折叠 + `submitVerify` 调真 `verifyCitation`（禁止假成功）；保留 F14 测试；用 `backend/venv` 跑相关 pytest。  
2. **Fix2 · F17 审计真接**：改 `loadAuditSignals()`，接到**代码里真实存在**的 history/report（或等价可拿 `fix_list`/问题计数的接口），使「审计下一步」能拿到真实数据，或诚实空态；**禁止**继续打不存在的 `/geo-audit/recent`，禁止静默假成功。  
3. 写诚实终态报告：`docs/handoff/from-lingxiao/iteration-3-rework2-report-2026-10-15.md`（真实 SHA + 测试数字；**不得**声称已合 develop）。  
4. **停止**：不 push、不 merge、不删分支、不碰 Agent MVP。

---

## 2. 推荐执行路径

### 2.1 工作区隔离（必做）

```bash
cd /Volumes/software/new-code/autograph.ai
git rev-parse develop   # 期望仍为 9d8a9dbe；若漂移，以当时 tip 为准并写进报告
git status -sb          # 记录用户脏 WT，但不要在其上干活
# 从当前 F17 tip 开干净 worktree（推荐）：
git worktree add /tmp/ag-i3-rework2 0a89314d
# 或：重建堆叠时仍从 develop 起，但最终必须含 76f63c69 的前端改动
```

- **禁止**在用户当前脏树上 `git add -A` / stash-drop Agent 文件。  
- 用完清理本返工 worktree：`git worktree remove --force` + `prune`。

### 2.2 Fix1（P0）— cherry-pick `76f63c69`

- 在 worktree 内：`git cherry-pick 76f63c69`（父已是 `b55ac40a`，与 tip 祖先一致，冲突应少）。  
- 冲突时以「真 `verifyCitation` + Playbook」为准，**禁止**保留 tip 上的假成功分支。  
- 验收：`CitationTracker.vue` 无「临时：模拟验证成功」；有 Playbook；`submitVerify` 调 `verifyCitation`；失败不改本地状态。  
- 跑：`backend/venv/bin/python -m pytest backend/tests/api/test_citation_verify_api.py -q`（及既有 F14 相关）。  
- 新 tip commit message 示例：`fix(f14): 将 Playbook+真 verify 并入堆叠 tip [AG-OPT-007]`（若 cherry-pick 原 message 可保留，报告写清新旧 SHA）。

### 2.3 Fix2（P0）— 真接口，不是 `/geo-audit/recent`

代码事实（派单时）：

- **不存在** `GET /api/v1/geo-audit/recent`。  
- 已有：`GET /api/v1/website-audit/history`、`GET /api/v1/website-audit/{id}/report`（前端 `websiteAudit.ts`）。  
- GEO 审计：`POST /api/v1/geo-audit/website` 等返回 `fix_list`（前端 `geoAudit.ts`）；无「最近一次」列表端点时，勿臆造。

要求：

1. 在仓库内 `rg` 确认真实路由与 client，再改 `frontend/src/composables/useNextActions.ts` 的 `loadAuditSignals()`。  
2. 优先用已有 client（`websiteAudit` history→report 的 issues 计数，和/或能拿到 `fix_list` 的 GEO 审计路径）。  
3. 无历史 → `auditFixCount=0`、`auditTopPriority=null`，UI 诚实空态；网络/404 可 warn，**不得**用假数据填充。  
4. 更新/补 `useNextActions` 相关单测（若有）。  
5. 勿为「凑合」新增无设计依据的后端路由；若现有 API 确实无法供给「最近 fix_list」，在报告写明限制并选诚实空态（或仅用 issues_summary 计数），**不要**静默假装已接好。

### 2.4 报告与停止

终态报告须含：基线 develop sha；worktree 路径；Fix1/Fix2 前后 tip SHA；cherry-pick 是否干净；pytest/typecheck/vitest 数字；明确「未合入 develop」。然后 **stop**。

---

## 3. Out of scope

- 合入 / push develop；删分支；改写已推送他人历史。  
- Agent MVP（agent 迁移、routers/agent、workspace/autograph-agent 等）。  
- 重做 F13/F15/F16（已通过，除非 Fix1 cherry-pick 被迫触及且须保持行为）。  
- 新增依赖、改 `.env`、真实库迁移（非本轮必需）。  
- 官方引用率大盘、假热度、「预计提升 x%」。

---

## 4. 硬约束（违反即再返工）

1. 不读、不印、不提交 `.env` 与密钥。  
2. 不造假数据 / 假指标 / 假成功。  
3. 不碰 Agent MVP；离开用户脏 WT。  
4. 测试用 `backend/venv/bin/python -m pytest`；禁止系统 python。  
5. 前端只用 `frontend/src/api/client.ts` 的 service / 现有 modules。  
6. **不 push、不 merge、不删分支。**  
7. 报告不得把侧枝 commit 或未入库改动写成「已在 tip / 已合 develop」。

---

## 5. 防死锁（看板拆卡铁律 · 必须遵守）

1. **开子卡前**：先查看板 + `git log` / 分支；**已经 done 或 tip 已含的工作不要重开**。  
2. **子卡只能依赖兄弟卡**；**禁止**把指挥官卡设成子卡的 parent/upstream（禁止「父等子、子等父」环）。  
3. 指挥官可以等子卡；**子卡不得等指挥官**。  
4. 汇总/报告卡不要 parent-depend 回指挥卡。

---

## 6. 完成定义

- [ ] 最终 tip 含 Playbook + 真 `verifyCitation`（无假成功文案）  
- [ ] `loadAuditSignals` 不再请求 `/geo-audit/recent`；接真实 history/report（或诚实空）  
- [ ] F14 相关 pytest 通过；全量失败 ⊆ 既有基线  
- [ ] 报告路径存在且含真实 SHA  
- [ ] develop 仍为 `9d8a9dbe`（或报告写明漂移）；未 push/merge  
