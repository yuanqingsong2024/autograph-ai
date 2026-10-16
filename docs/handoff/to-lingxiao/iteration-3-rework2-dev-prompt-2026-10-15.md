# 致凌霄 · 迭代 3 二次返工提示词（F14 前端进 tip + F17 审计真接）

把下方 `=== PROMPT START ===` 至 `=== PROMPT END ===` 整段作为指挥官任务说明执行。

=== PROMPT START ===

## 致凌霄（Hermes 指挥官 · orchestrator）

请指挥 **frontend / backend / qa**（按需）完成 **autograph.ai 迭代 3 · 二次返工**。你是指挥官：**不要亲自写业务代码**；拆可验收子任务，汇总后写终态报告。

技术栈：FastAPI + SQLAlchemy + Alembic / Vue 3 + TypeScript + Element Plus + Pinia。

**一切以代码实证为准**：不臆测、不把侧枝当成 tip、不做无关重构。

## 为何二次返工（有条件通过 · 不得软化）

SEO-AEO-Desk 再核验结论：**不建议合 develop**。

| 项 | 事实 |
|----|------|
| Fix1 | 前端 Playbook + `submitVerify→verifyCitation` **只在** `76f63c69`（`feat/f14-citation-playbook-verify`）。堆叠 tip `0a89314d` **不是**其祖先；tip 上 `frontend/src/views/GEO/CitationTracker.vue` 仍是「临时：模拟验证成功」。 |
| Fix2 | `0a89314d` 的 `loadAuditSignals()` 请求 **不存在的** `GET /geo-audit/recent`，catch 后静默清零 —— 审计下一步永远空且像「正常」。 |

当前堆叠：`2d336f69` → `8a5ea5f6` → `b55ac40a` → `52205074` → `2b722fdc` → `0a89314d`；侧枝 `b55ac40a` → `76f63c69`。  
develop 仍为 `9d8a9dbe`。**不要** merge/push。

## 唯一需求来源

1. `docs/design/iteration-3-rework2-2026-10-15.md`（本轮范围）  
2. `docs/design/iteration-3-rework-2026-10-15.md` / `docs/design/iteration-3-design-2026-10-15.md`（上下文）  
3. 本提示词硬约束与防死锁规则  

## 仓库与基线

- 路径：`/Volumes/software/new-code/autograph.ai`
- develop tip（派单时）：`9d8a9dbe`（完整 `9d8a9dbe123f6fcca68300be5991276b9bac1b92`）  
  开工再 `git rev-parse develop`，漂移则写进报告。
- **推荐 worktree**：从当前 F17 tip 开工  
  `git worktree add /tmp/ag-i3-rework2 0a89314d`  
  （若重建堆叠须小心保留 F13–F17 已有 commit；最终 tip **必须**含 `76f63c69` 的前端改动。）
- **离开用户脏 WT**；**禁止**把 Agent MVP 带进 commit；禁止 stash-drop / clean 清用户 Agent 文件。
- **不要** push、merge、删分支。
- Agent MVP：**Out of scope**。

## 防死锁（开子卡前必读 · 违反会再次卡死）

1. **开子卡前先查看板 + git**：已 done / tip 已含的工作 **不要重开**（上次 F14 重复开卡已卡死两次）。  
2. **子卡只能依赖兄弟卡**；**永远不要**把指挥官卡设成子卡的 parent/upstream（禁止依赖环）。  
3. 指挥官可以等子卡完成；**子卡不得等指挥官**。  
4. 汇总/报告卡不要 parent-depend 回本指挥卡。

## 测试命令（必须用项目 venv）

```bash
cd /Volumes/software/new-code/autograph.ai/backend
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests/api/test_citation_verify_api.py -q
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q

cd /Volumes/software/new-code/autograph.ai/frontend
npm run typecheck
npm run test
npm run lint:ci
```

禁止系统 python / pytest。

## 第 0 步：基线快照（worktree 内）

1. `git rev-parse develop` + `git log -1 --oneline develop`  
2. 确认 `git merge-base --is-ancestor 76f63c69 0a89314d` → **失败**（exit 1）——证明前端未进 tip  
3. `rg -n '模拟验证成功|verifyCitation|Playbook' frontend/src/views/GEO/CitationTracker.vue` 在 tip checkout 上  
4. `rg -n 'geo-audit/recent|loadAuditSignals' frontend/src/composables/useNextActions.ts`  
5. `rg` 真实路由：`backend/routers/website_audit.py`（`/history`、`/{id}/report`）、`backend/routers/geo_audit.py`、`frontend/src/api/modules/websiteAudit.ts` / `geoAudit.ts`  
6. 记录用户 WT `git status -sb`（证明未在脏树上干活）

输出「基线快照」后再开工。

## 第 1 步：Fix1 — 把 `76f63c69` 并进堆叠 tip（P0）

```bash
cd /tmp/ag-i3-rework2   # 或你的 worktree
git cherry-pick 76f63c69
# 冲突：保留 Playbook + verifyCitation 真接；删除「临时：模拟验证成功」
```

验收：

- [ ] 最终 tip **是** `76f63c69` 的后代（或含等价 diff）  
- [ ] `submitVerify` 调用 `verifyCitation`；失败不改本地 tracks  
- [ ] 有 Playbook（观察≠验证 / 非官方 / 无 Key→503 等）  
- [ ] 无「临时：模拟验证成功」  
- [ ] `backend/venv` 下 `test_citation_verify_api.py` 通过；F14 既有测试保留  

可派 **frontend**（主）+ **qa**（跑测）。不要再开「整页重做 F14」；不要重开已 done 的 F14 后端卡。

## 第 2 步：Fix2 — `loadAuditSignals` 接真实接口（P0）

现状（错误）：

```ts
await service.get('/geo-audit/recent', { params: { limit: 1 } })
```

该路由 **不存在**。

要求：

1. 在代码里找到真实可用来源（优先已有 modules）：  
   - `websiteAudit`：`GET /website-audit/history` → 取最近 completed → `GET /website-audit/{id}/report`（`issues_summary` 等）  
   - 和/或 `geoAudit` 中能返回 `fix_list` 的路径（注意多为 POST 审计，勿臆造 `GET /geo-audit/recent`）  
2. 用真实数据填充 `auditFixCount` / `auditTopPriority`；无数据 → 诚实 0 / null。  
3. 失败可 `console.warn`，**禁止**用假 fix_list 或假成功。  
4. 更新 `useNextActions` 单测（若有）。  
5. 深链仍指向 `/geo/site-audit`（或设计已有路由），勿造假热度。

可派 **frontend**；若确认必须新后端列表端点才能拿 `fix_list` —— **先停下在报告写明**，本轮优先诚实空态或 issues 计数，不要擅自扩大范围。

## 第 3 步：终态报告

路径：`docs/handoff/from-lingxiao/iteration-3-rework2-report-2026-10-15.md`

须含：

- 基线 develop sha；worktree 路径；用户脏 WT 未改说明  
- Fix1：cherry-pick 结果、新旧 tip SHA、`merge-base --is-ancestor 76f63c69 <new-tip>` = 成功  
- Fix2：实际使用的 API 路径、空态策略、是否仍静默  
- pytest / typecheck / vitest / lint 数字  
- **明确未合入 develop、未 push**  
- 偏差与未完成项  

然后 **停止**，等待用户决定是否合 develop。

## 硬约束（违反即再返工）

1. 不读、不印、不提交 `.env` 与密钥。  
2. 不造假数据、假指标、假成功；无「预计提升 x%」。  
3. **不碰 Agent MVP**。  
4. 知乎只采集；发布仅 wechat/weibo/xiaohongshu/toutiao。  
5. 不做无关重构；不升级依赖。  
6. 后端：Depends(get_current_user)；非本人 404。  
7. 前端：只用 `frontend/src/api/client.ts` 的 service / 现有 modules；`script setup lang="ts"`。  
8. **不 push、不 merge、不删分支**。  
9. 报告不得把 `76f63c69` 侧枝或脏 WT 写成「已在最终 tip / 已合 develop」（除非 tip 实证已含）。

## 停下并报告（不要自作主张）

- 需要改 `.env`、真实库、生产配置。  
- 需要新增/升级依赖或新后端路由才能完成 Fix2。  
- cherry-pick 冲突无法在不丢 F15–F17 的前提下解决。  
- 用户 WT Agent 文件被误动。  
- 任何 push / merge / 删分支。

## 完成定义

- 最终 tip 含真 Playbook + `verifyCitation`；无假成功。  
- `loadAuditSignals` 不打 `/geo-audit/recent`；真数据或诚实空。  
- 报告已写且含真实 SHA + 测试数字。  
- develop 未合入；指挥官卡可 request-review 或 complete 后 **stop**。

=== PROMPT END ===
