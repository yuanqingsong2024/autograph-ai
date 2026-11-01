# CI-28-03 · NextActions 证据条 + 审计路由纠正（frontend 交接）

- **卡片**：t_895dbb0a
- **分支**：feat/competitor-ideas-2026-10-28（commit `4255d216`，未 push/merge）
- **日期**：2026-11-01（Asia/Shanghai）

## 做了什么

1. `NextAction` 接口新增可选字段 `evidence?: string`（一行证据摘要，空态不设）。
2. `generateActions` 为有信号行动填充 evidence（只来自已有信号，诚实口径）：
   - Citability 低分：`最近跑分偏低：综合可引用性、经验`（用实际 `citabilityLowScoreDimensions`）
   - 审计：`最近审计 critical=N`，成功 `websiteAudit.getReport(id)` 取到 `top_issues[0]` 时追加 ` · Top：<description|type>`（截断 24 字符 + …）；**取不到只写计数，禁止假造标题**
   - Brief：取到最新草稿 title 写 `最新草稿：《标题》`；取不到写 `草稿 N 份`
   - 首次 Citability / 引用 Playbook：不设 evidence（无追踪数据可引，不编造）
3. **审计路由纠正**（三处 `/geo/site-audit` → `/seo/website-audit`）：
   - `loadAuditSignals` 的 `auditTopPriority.route`
   - `generateActions` 规则 3 fallback
   - `emptyStateActions` 第三条（empty_audit）
   - 单测路由 mock 与断言同步更新
4. **额外修复（按真实后端契约）**：`loadAuditSignals` 原读 `data.items`，但后端 `/website-audit/history` 真实返回 `data.reports`（见 `backend/routers/website_audit.py` L510-521）——原代码导致审计信号**永远为空**。已改为读 `data.reports`，审计行动与 evidence 才能在真实数据下出现。同时记录 `auditCriticalCount` 与 `auditTopIssue` 两个新信号字段。
5. `NextActionsPanel.vue`：有 `evidence` 时在 `reason` 下方渲染一行（`.action-evidence`，12px / `--text-muted`，样式弱于 title，一行 ellipsis）；无 evidence 不渲染（v-if，无空白占位坑）。
6. 保留 CI-05 诚实空态逻辑（无信号仍走 `emptyStateActions`），未回退。

## 产出物路径

- `frontend/src/composables/useNextActions.ts`
- `frontend/src/components/NextActionsPanel.vue`
- `frontend/src/composables/__tests__/useNextActions.spec.ts`
- commit：`4255d216`（`CI-28-03: NextActions 证据条 + 审计路由纠正 competitor-ideas-1028`）

## 如何验证

```bash
cd frontend && export PATH="/Users/yuanqingsong/.local/bin:$PATH"   # Node v22.23.1
npx vitest run composables/__tests__/useNextActions.spec.ts          # 10 passed / 10
npx vue-tsc --noEmit                                                 # 19 errors，与基线持平（基线 19，无新增）
rg -n "geo/site-audit" ../frontend/src                                # 仅剩 2 处非本任务命中
```

- 全量 vitest：151 passed / **1 failed（既有基线）** / 3 skipped。失败项 `src/stores/geo.spec.ts`「should generate PDF report」报 `URL.createObjectURL is not a function`——jsdom 环境缺失，与本次改动零依赖（geo store/spec 均未引用 useNextActions，且文件未被我改动）。
- `frontend/components.d.ts` 全程未被 vitest 改写（git status 无该文件），本次提交不含它。

## evidence 示例文案（实测生成）

- Citability 低分：`最近跑分偏低：综合可引用性、经验`
- 审计（含 Top）：`最近审计 critical=3 · Top：多个页面缺少 meta description，会影响搜索结果…`
- 审计（Top 拉取失败，诚实降级）：`最近审计 critical=2`
- Brief：`最新草稿：《AI 写作内容指南》` / `草稿 2 份`

## 审计路由证据

- 路由事实：`frontend/src/router/index.ts` L196 = `seo/website-audit`（WebsiteAudit 页，审计信号来源 websiteAudit API 对应页）；L236 = `geo/site-audit`（GEO 站点审计页，为另一独立页面）。
- 三处纠正均已提交；`rg -n "geo/site-audit" frontend/src` 剩余 2 处：
  - `router/index.ts:236` — GEOSiteAudit 路由定义本身（合法页面，必须保留）
  - `layout/components/Sidebar.vue:175` — 侧边栏「GEO 网站审计」菜单链接（独立入口，指向 GEO 审计页，非 NextActions 深链，不在本任务改动范围）

## 给下游指引

- QA 冒烟（CI-28-02，t_00e56861）：本卡为上游，冒烟 tip 以 `4255d216` 为准。
- 冒烟时可验证：有审计历史（critical>0）的账号，NextActions 面板出现「处理网站审计问题」且深链跳转 `/seo/website-audit`、evidence 显示 `最近审计 critical=N`；有草稿时显示最新草稿标题。
- 已知基线失败 `geo.spec.ts`（jsdom createObjectURL）与本卡无关，QA 复跑时请勿误判为回归。