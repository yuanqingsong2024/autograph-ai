# autograph.ai 迭代 3 功能设计文档（可达性债收口 + 站内行动聚合 · F13–F17）

> **日期**：2026-10-15（Asia/Shanghai）  
> **受众**：Hermes 开发机器人「凌霄」及工程协作方  
> **仓库**：`/Volumes/software/new-code/autograph.ai`  
> **代码对照 tip**：`develop` @ `eea90c7f`（`docs: 添加 Agent MVP 前端交接说明`，2026-10-14 13:11 +0800）  
> **竞品周报基线 tip**：`f48d8a72`（2026-10-14 周报当时 tip；其后又合入 Agent MVP 等，**本迭代不碰 Agent**）  
> **上游文档**：
> - `docs/design/feature-design-2026-09-29.md`（F1–F7）
> - `docs/design/iteration-2-design-2026-09-30.md`（迭代 0 + F8–F12）
> - `docs/design/iteration-2-dev-prompt-2026-09-30.md`
> - `docs/design/product-optimization-plan.md`（AG-OPT-001…010）
> - 竞品周报：`competitor-ideas-2026-10-14.md`（箱内 `/workspace/autograph-ai/analysis/`）
>
> **本迭代主题**：不再开大新域；把「侧栏可达 / 引用诚实闭环 / 冒烟落盘 / 审计证据收口 / 站内下一步」做完。  
> **明确不做**：Surfer MCP、多引擎官方引用率、知乎发布、平台扩面、Agent Analytics、伪造引用/样例分。

---

## 0. 基线（代码实证 · 2026-10-15）

### 0.1 分支与 tip

| 项 | 值 |
|----|-----|
| 当前检出 | `develop`（用户工作区；实施时勿擅自切走用户未提交工作） |
| `develop` HEAD | **`eea90c7f`** |
| F1–F7 合入点 | `b7d07505`（2026-09-30） |
| F8–F12 | 已在 `develop` 祖先链上（见 §0.3）；F8/F10/F11/F12 有 merge commit；F9 以 `df7ae242` 等直合进入 |
| 竞品周报 tip | `f48d8a72`（其后：`eea90c7f` 路径上还有 Agent MVP / 推荐空实现恢复等） |
| alembic head（⚠️） | `2026_10_14_add_agent_chat_tables`（单 head）。本迭代**不得**改 Agent 迁移；新迁移须挂在当前 head 之后并保持单 head |
| 冒烟记录 | `docs/testing/smoke-runs/2026-09-30.md`：**S1–S20 全 ☐**；无基于当前 tip 的新文件 |

### 0.2 与竞品周报（2026-10-14）对照后的复核结论

周报判定大体正确；本轮对 `eea90c7f` 再核后，补充/修正如下（路径均为仓库相对路径）：

| 模块 | 周报判定 | 2026-10-15 复核 | 证据 |
|------|----------|-----------------|------|
| 侧栏 `/geo/eeat`、`/seo/briefs` | 半成品（G0-7） | **仍缺** | `frontend/src/layout/components/Sidebar.vue` SEO/GEO 段无两链；路由已有（`frontend/src/router/index.ts` ~186、~316） |
| Brief 创建后可达 | 半成品 | **仍缺** | `Keywords.vue` ~771：`// router.push('/seo/briefs')` 被注释 |
| Citation Playbook | 半成品 | **仍缺页内块** | `CitationTracker.vue` 仅有一行 `page-desc`（~9）；无 collapse/Playbook |
| Citation verify | 半成品 | **前端仍模拟成功** | `CitationTracker.vue` `submitVerify` ~645–647：`TODO(product)` + 本地改 status |
| observe API | 已有 | **后端有；前端观察 Tab 仍走旧 check** | 后端 `POST /citation/observe`（`citation_tracker.py` ~621）；前端 `observeCitation` 已导出但**页面未调用**，检测仍 `checkCitation`（~547） |
| verify API | 已有 | **契约分裂** | `POST /verify/{id}`（~732）只返回 instructions stub；真落库在 `POST /verify/{id}/update`（Query 参数，~795）。前端 `verifyCitation` 打的是 stub 路径 |
| `/geo-audit/citations` | F8 下线 | **已 410** | `geo_audit.py` ~332–345 |
| 验证迁移 | F8 | **已有** | `backend/alembic/versions/2026_10_01_add_citation_verification_v1.py`；字段在 `CitationTrack`（`db_models.py` ~362–365） |
| F9 `fix_list` 后端 | 已有 | **路由侧已接** | `geo_audit.py` 用 `build_fix_list`；响应含 `fix_list`，`prioritized_suggestions: []` |
| F9 服务层通用填充 | 半成品 | **仍在** | `website_geo_audit_service.py` `_prioritize_suggestions` ~504–527 仍 append 三条空 `affected_pages` |
| F9 前端修复清单 | 周报未细写 | **模板未接 `fix_list`** | `GEOSiteAudit.vue` 仍渲染 `prioritized_suggestions`（~178–184）；仅有 `navigateToFix`/`getFixPriority*` 与 `.fix-list` 样式（`a4063a74` 只加了 helper/CSS，**未替换模板**） |
| RecommendationPanel | — | **热门话题空实现，不是「下一步」** | Dashboard 嵌入；`recommendations.py` 空列表（`b0e6a549`）。**禁止**把空推荐当成行动聚合 |
| 冒烟 OPT-010 | 半成品 | **仍空** | `smoke-runs/2026-09-30.md` |
| Agent MVP | 周报后新增 | **本迭代 Out of scope** | `7a2df9ca` / `eea90c7f` 等 |

### 0.3 F8–F12 实际交付摘要（相对迭代 2 设计）

| Feature | 合入证据（例） | 已交付 | 仍欠（进本迭代） |
|---------|----------------|--------|------------------|
| **F8** 引用诚实化 | merge `28300407`；`97dacd1e` / `1fc845e3` / `c45c56dc` 等 | observe 端点+配额；verify 字段+迁移+update；`/citations`→410；文案去「引用率」方向 | 页内完整 Playbook；`submitVerify` 真调用；观察 Tab 改走 `observe`；统一 verify 契约 |
| **F9** 审计证据化 | `df7ae242`；UI 尝试 `a4063a74` | `geo_audit_fix_list.py`；路由返回 `fix_list` | 删服务层通用填充；前端模板改绑 `fix_list`+证据+深链 |
| **F10** 问题簇 | merge `b12b4d61` | 簇 UI + Brief 保存路径 | Briefs 侧栏/跳转（并入 F13）；fan-out 深度非本迭代重点 |
| **F11** 结构提示 | merge `05a226a4` | 清单含「开头有直接回答段」等 | 本迭代**不加深**可摘块（周报 P1-3 降为后续）；避免与 F13–F17 抢带宽 |
| **F12** AI 爬虫 / llms.txt | merge `3cd8293e` | 技术 SEO 卡片+草稿 | 本迭代不扩 |

### 0.4 历史测试基线（实施前必须重测并写进报告）

⚠️ 下列数字以**开工当日**在临时 worktree 上用 `backend/venv/bin/python -m pytest` 实测为准；不得抄旧报告。

已知曾出现过的「可接受历史失败」集合（会随时间变少，以实测为准）：

- 早期：`test_seo_keywords` ×2、`test_seo_quota` ×4、`test_workspace_import` ×1  
- 迭代 0 收口后常见：仅 `test_seo_keywords` ×2  
- 前端 vitest：历史上 `dashboard-ulw-redesign.spec.ts`、`GeoPromotionViews.spec.ts` 可能因页面语法失败  

**规则**：本迭代不得新增失败；历史失败只允许 ⊆ 开工基线集合。

---

## 1. 残留门槛（Iteration-3 Gate · 与 F13 并行核对）

> 这些不是新功能叙事，是合入后仍未勾完的债。F13 开工前先用 `rg` 核对；未做的并入对应 Feature 的第一个 commit（`fix(iter3-gate)` 或直接进 F13/F14/F16）。

| ID | 项 | 状态（2026-10-15） | 归入 |
|----|----|--------------------|------|
| G3-1 | G0-7 侧栏 `/geo/eeat` + `/seo/briefs` | **未做** | **F13** |
| G3-2 | Keywords 保存 Brief 后可达列表 | **未做**（跳转注释） | **F13** |
| G3-3 | Citation 页内 Playbook（观察 vs 验证 / 与 Citability 关系 / 无 Key） | **未做** | **F14** |
| G3-4 | `submitVerify` 接真 API，失败可见 | **未做**（本地假成功） | **F14** |
| G3-5 | 观察主路径用 `/citation/observe`，不用暗示多平台官方检测的旧 UX | **半做**（API 有、UI 仍 check） | **F14** |
| G3-6 | verify 请求体契约：前端 body ↔ 后端落库一致（修 stub `/verify/{id}` 或改前端打 `/update`） | **分裂** | **F14** |
| G3-7 | 冒烟实测落盘 `docs/testing/smoke-runs/<日期>.md` | **未做** | **F15** |
| G3-8 | `website_geo_audit_service` 去掉空 `affected_pages` 通用三条 | **未做** | **F16** |
| G3-9 | `GEOSiteAudit.vue` 首屏用 `fix_list`（证据+深链），去掉/隐藏空 `prioritized_suggestions` 卡 | **未做** | **F16** |
| G3-10 | G0-5 EEAT 配额 | **已挂**（`geo_eeat.py` analyze/reanalyze 有 `require_quota`） | 无需重做；报告勾选附证据 |
| G3-11 | G0-11 history/compare | **已有**（`geo_score.py` `/history` `/compare`） | 无需重做 |
| G3-12 | 不把 Dashboard `RecommendationPanel`（空话题）改造成行动计划 | **约束** | **F17** 新建组件，勿复用空推荐 API |

---

## 2. 迭代 3 功能总览

| ID | 名称 | 优先级 | 映射 | 一句话 |
|----|------|--------|------|--------|
| **F13** | 侧栏补齐 E-E-A-T + GEO Briefs | **P0** | G0-7 / AG-OPT-004 / OPT-003 | 路由已有，侧栏补入口；Brief 保存后能进列表 |
| **F14** | 引用页 Playbook + verify 真接 | **P0** | AG-OPT-007 | 页内讲清观察≠验证；验证打后端并持久化；观察走 observe |
| **F15** | 当前 develop 冒烟落盘 | **P0** | OPT-010 / F7 | 复用清单与 `smoke.sh`，写出带 tip sha 的 `smoke-runs/2026-10-15.md`（或执行日） |
| **F16** | GEO 审计去无证据填充 + 前端 fix_list | **P1** | F9 收口 / OPT-002 衍生 | 服务层停吐空证据通用建议；UI 真显示 fix_list |
| **F17** | 站内「下一步」行动聚合 | **P1** | 竞品 Surfer Recommendations **仅形态** | 用 Citability / 审计 fix / Brief 信号生成 3–5 条可点深链；无官方引用率 |

排期顺序：**F13 → F14 → F15 → F16 → F17**（冒烟放在 UI/API 可达债之后，便于勾 S7b/S8/S11；若 F15 因缺人工凭据只能勾自动项，须在报告标明）。

分支建议（堆叠，均从当时 `develop` tip 起，或严格父子堆叠）：

| 顺序 | 分支 | 切出点 |
|------|------|--------|
| 1 | `feat/f13-sidebar-eeat-briefs` | `develop` @ 开工 tip |
| 2 | `feat/f14-citation-playbook-verify` | F13 |
| 3 | `feat/f15-smoke-run` | F14 |
| 4 | `feat/f16-geo-audit-fixlist-ui` | F15 |
| 5 | `feat/f17-next-actions-hub` | F16 |

---

## 3. F13 · 侧栏补齐 E-E-A-T + GEO Briefs（P0）

### 3.1 现状（路径 / 行号）

- 路由已注册：`frontend/src/router/index.ts`：`seo/briefs` → `Briefs.vue`；`geo/eeat` → `EEATChecklist.vue`。
- 页面已存在：`frontend/src/views/SEO/Briefs.vue`（~346 行）；`frontend/src/views/GEO/EEATChecklist.vue`（~1018 行）。
- 侧栏无入口：`frontend/src/layout/components/Sidebar.vue`（~558 行）— SEO 组有关键词/竞品/网站审计/技术 SEO；GEO 组有 dashboard/monitor/citation/…/schema，**无** eeat、**无** briefs（`rg eeat|briefs` 空）。
- Keywords 保存 Brief 成功后不跳转：`frontend/src/views/SEO/Keywords.vue` ~769–771。

### 3.2 用户流程

1. 用户打开侧栏 → SEO 组可见「GEO Briefs」→ 进入 `/seo/briefs`（空态诚实、无样例分）。
2. GEO 组可见「E-E-A-T 清单」→ 进入 `/geo/eeat`；文案不与 Citability Authority 混称。
3. 在关键词问题地图保存 Brief → Toast 成功 → **可一键进入** `/seo/briefs`（按钮或自动 `router.push`，二选一，推荐：成功 Message 带「查看列表」链接，或直接 push）。

### 3.3 UI

- `Sidebar.vue`：
  - SEO 组：在「关键词研究」附近增加 `router-link` → `/seo/briefs`，文案「GEO Briefs」（或「内容 Brief」；与路由 meta.title「GEO Brief」一致即可）。
  - GEO 组：在「可引用性评分」或「Schema」附近增加 → `/geo/eeat`，文案「E-E-A-T 清单」（避免「真清单」对用户暴露内部词，可用 meta.title 或「E-E-A-T」）。
- 折叠态保留 `el-tooltip`。
- 不新增第三套导航配置源；只改现有 Sidebar。

### 3.4 API / 迁移

无新 API、无迁移。

### 3.5 实现要点

- 仅改 Sidebar + Keywords 跳转/链接；不要重排整个侧栏信息架构。
- 区分文案：E-E-A-T ≠ Citability；Brief ≠ 关键词本身。

### 3.6 测试

- 前端：Sidebar 相关 spec 或轻量组件测——断言渲染出指向 `/geo/eeat`、`/seo/briefs` 的 link（可用 `data-testid`：`nav-geo-eeat`、`nav-seo-briefs`）。
- 可选：Keywords 保存 Brief mock 成功后出现跳转或「查看列表」控件。

### 3.7 验收标准

- [ ] 侧栏可进入 `/geo/eeat`、`/seo/briefs`
- [ ] 两页空态无 72.5 等样例分
- [ ] 从问题簇/关键词保存 Brief 后，用户能在 `/seo/briefs` 看到该条（或明确刷新后可见）
- [ ] 不新增菜单到无关分组

### 3.8 Out of scope

重做侧栏 IA；Dashboard 假分；Brief 编辑器大改；Agent 入口。

### 3.9 依赖 / 风险

依赖既有路由与页面。风险：图标 import 遗漏导致构建失败——补 Element Plus 已有图标即可。

---

## 4. F14 · 引用页 Playbook + verify 真接（P0 · 封 OPT-007）

### 4.1 现状

- 页头诚实一句：`CitationTracker.vue` ~9。
- **无** Playbook 折叠块（能做/不能做/与 Citability/无 Key）。
- API 模块已有 `observeCitation` / `verifyCitation`（`citationTracker.ts` ~204–227），但：
  - 页面观察仍 `checkCitation`（~547）；
  - `submitVerify`（~636–661）**不调用** API，本地假成功。
- 后端：
  - `POST /citation/observe`（~621）：无 Jina key → 503；有则网页检索观察。
  - `POST /citation/verify/{id}`（~732）：**stub**（返回 instructions）。
  - `POST /citation/verify/{id}/update`（~795）：Query 落库，校验证据。
- 迁移与字段已在：`2026_10_01_add_citation_verification_v1.py`；`CitationTrack.verification_*`。

### 4.2 目标

1. 页内 Playbook（默认折叠）讲清边界。  
2. 「标记验证」走后端并刷新后仍在；他人 track → 404。  
3. 主观察路径改为 observe；去掉「多平台官方检测」暗示。  
4. **禁止**官方引用率大盘、禁止假成功。

### 4.3 用户流程

1. 打开 `/geo/citation-tracker` → 见诚实 page-desc +「使用说明 / Playbook」折叠。  
2. Playbook 含：能做什么（网页检索观察线索）、不能做什么（非官方 AI 引用监控）、与 Citability 关系（改内容可引用性 ≠ 已被模型引用）、无 Key 时 503/空态说明。  
3. 用户发起观察 → 调用 `observe`；无 key 可见失败原因，不假装「未引用」。  
4. 用户对某条追踪点「标记验证」→ 填 evidence_url 或 notes → 请求后端 → 成功后 status=`user_verified`/`rejected`；刷新仍在。  
5. 失败（422/404/网络）→ Message 错误，**不**改本地为成功。

### 4.4 UI

- 在 `page-desc` 下增加 `el-collapse` 一项「观察 vs 验证 · 使用说明」。
- 验证对话框字段对齐后端：`status`（user_verified / rejected）、`platform_label`、`evidence_url`、`evidence_note`；去掉仅前端存在的语义混乱值或映射清楚（今日 `denied`→`rejected`，`verified`→`user_verified`）。
- KPI/文案继续禁止「官方引用监控」「引用率提升 x%」。

### 4.5 API（契约收口 · 必选其一，推荐 A）

**推荐方案 A（改后端 stub 为真实现，保持前端 `verifyCitation` path）**

- 将 `POST /citation/verify/{track_id}` 改为接收 **JSON body**：
  ```json
  { "status": "user_verified"|"rejected"|"unverified", "platform_label"?: str, "evidence_url"?: str, "evidence_note"?: str }
  ```
- 校验与落库逻辑与现 `/update` 相同；`user_verified` 时 evidence_url/note 至少一个。
- `/verify/{id}/update` 可保留为兼容并标 deprecated，或薄封装转调；须有测试。

**备选方案 B**：前端改为调用 `/verify/{id}/update`（Query）。若选 B，须同步改 `verifyCitation` 封装并测。

观察：页面改为 `observeCitation`；保留旧 `check` 仅当明确兼容需要，且 UI 不得再展示「N 个 AI 平台检测」。

### 4.6 迁移

无新迁移（已有 verification 字段）。若发现字段未升级到用户库，在报告中提示用户自行 `alembic upgrade`——**不要**在本任务连真实业务库。

### 4.7 实现要点

- 鉴权：只更新 `user_id == current_user`；否则 404。  
- 不计费 verify；observe 保持现有配额。  
- 无 Jina key：观察 503，UI 展示 Playbook「无 Key」段。  
- 不要删除 `ai_citation_detector.py`（已 410 入口即可）。

### 4.8 测试

- 后端：`test_citation_observation.py` 扩展或新文件：
  - verify body 成功落库；缺证据 422；跨用户 404；刷新后 get track 仍为 user_verified。
  - observe 无 key → 503（mock settings）。
- 前端：`submitVerify` 成功/失败分支（mock service）；Playbook 文本关键句存在（观察、验证、非官方）。

### 4.9 验收标准

- [ ] 页内 Playbook 可见（折叠即可）
- [ ] 验证请求打到后端；失败可见；无假成功
- [ ] 刷新后验证状态仍在
- [ ] 观察主路径为 observe（或等价诚实 API），UI 无「官方引用监控」
- [ ] `/geo-audit/citations` 仍为 410

### 4.10 Out of scope

多模型引用率；14 平台并发假扫描回归；买外链；Surfer MCP。

### 4.11 依赖 / 风险

依赖 F8 已合代码。风险：前后端 status 枚举不一致——以后端 `unverified|user_verified|rejected` 为准。⚠️ `POST /verify/{id}` 与 `/update` 行为以开工时代码为准，实施前再 `rg` 确认。

---

## 5. F15 · 冒烟重跑并落盘（P0 · OPT-010）

### 5.1 现状

- 清单：`docs/testing/smoke-checklist.md`（S1–S20）。
- 脚本：`scripts/smoke.sh`；后端 `backend/tests/smoke`；前端 `frontend/src/test/smoke.spec.ts`、`e2e/smoke.spec.ts`。
- 记录：`docs/testing/smoke-runs/2026-09-30.md` 全空模板（commit 还停在旧 `feat/f7`）。

### 5.2 目标

基于**当前堆叠顶端 tip**（F14 完成后的 sha）跑一遍可自动化部分，并写新文件：

`docs/testing/smoke-runs/2026-10-15.md`（若跨日用执行日）。

### 5.3 用户流程 / UI / API / 迁移

无产品 UI。纯质量门。

### 5.4 实现要点

1. 记录 tip sha、日期、执行环境（macOS/本地）。  
2. 跑：
   ```bash
   ./scripts/smoke.sh
   # 或拆分：
   backend/venv/bin/python -m pytest -m smoke -q
   cd frontend && npm run typecheck && npm run test
   ```
3. 将真实通过/失败写入新 md；S1–S20 能勾的勾，不能勾的写原因（缺 E2E 凭据、缺 Jina key、需人工点页面等）——**禁止全部假勾 ✅**。  
4. 不重写第二套冒烟脚手架。  
5. F13/F14 相关项（S7b Brief 可达、S8 EEAT 入口、S11 引用诚实）应尽可能实测。

### 5.5 测试

本 Feature 的「测试」即冒烟本身；另可加一个极小检查：新 md 文件存在且含 `Commit:` 与至少一条非 ☐ 的自动项结果（可选）。

### 5.6 验收标准

- [ ] 新文件存在于 `docs/testing/smoke-runs/`
- [ ] 文首含日期、分支、**完整 tip sha**、执行人（凌霄）
- [ ] pytest -m smoke / vitest / typecheck 数字来自真实输出
- [ ] 未勾项有原因；无全盘空模板糊弄

### 5.7 Out of scope

修所有历史失败；搭 CI；E2E 无凭据时强行 fail。

### 5.8 依赖 / 风险

依赖 F13/F14 先合进堆叠，否则 S7b/S8/S11 仍会失败或不可达。⚠️ 无 Redis/无外网时按清单「可跑」子集执行。

---

## 6. F16 · GEO 站点审计：去无证据通用填充 + 前端 fix_list（P1）

### 6.1 现状

- 好的：`backend/services/geo_audit_fix_list.py`（`build_fix_list`）；`backend/routers/geo_audit.py` 返回 `fix_list`，并把 `prioritized_suggestions` 置 `[]`。
- 坏的：
  1. `website_geo_audit_service.py` `_prioritize_suggestions` ~504–527 **仍 append**「实体密度不足 / 缺引用 / 结构化」且 `affected_pages: []`（服务 to_dict 仍可能带出 `prioritized_suggestions`）。
  2. `GEOSiteAudit.vue` ~178–184 **仍 v-for `prioritized_suggestions`**；API 若返回空数组则首屏「0 条」；`fix_list` 有数据也不展示。`a4063a74` 只加了 helper/CSS，**未改模板**。`navigateToFix(item: FixItem)` 引用了未导入类型 ⚠️（typecheck 风险）。

### 6.2 目标

- 首屏修复清单 = `fix_list`（优先级、描述、影响页数、证据 URL≤5、排序规则说明、深链）。  
- 无证据则不展示为「高置信建议」；允许空态「未发现可归类的问题」。  
- 删除或不再返回那三条空 `affected_pages` 通用填充。  
- 深链：schema→`/geo/schema`，eeat→`/geo/eeat`，citability→`/geo/citability`。

### 6.3 用户流程

1. 用户跑 GEO 网站审计 → 见「修复清单」按公开规则排序。  
2. 每条可点证据 URL；可点「去修」深链到已有工具。  
3. 看不到「预估提升 x%」类文案。

### 6.4 UI

- 用已有 `.fix-list` / `.fix-item` 样式补全模板；**移除或降级**旧「优化建议」timeline（`prioritized_suggestions`）。  
- 补 `FixItem` / `EvidencePage` 类型（api 模块或本地 interface）。  
- 排序规则用 tooltip 展示 `get_ranking_rule_description()` 文案（后端已有则可下发）。

### 6.5 API

- 保持 `fix_list` 字段；确认 website 审计响应主路径不再依赖通用填充。  
- 若兼容字段必须保留：`prioritized_suggestions` 仅允许由 `fix_list` 派生且带证据，或恒 `[]` 并在 UI 忽略。

### 6.6 迁移

无。

### 6.7 实现要点

- 改 `_prioritize_suggestions`：删除 ~504–527 的三条 extend；或整函数改为调用/对齐 `build_fix_list` 数据源（⚠️ 选改动面小者：先删通用填充，路由已用 fix_list）。  
- 前端以 `auditResult.fix_list` 渲染。  
- 单测：无证据时不出现那三条固定文案；有页面建议时 fix_list 非空。

### 6.8 测试

- 扩展 `backend/tests/unit/test_geo_audit_fix_list.py` 或 service 测：`_prioritize_suggestions` / to_dict 不含空 affected 通用三条。  
- 前端：GEOSiteAudit spec（若环境允许）断言渲染 fix_list；或最小测 helper/`navigateToFix` 路径映射。

### 6.9 验收标准

- [ ] 响应/UI 首屏项均可落到证据页，或明确空态  
- [ ] 源码中 `_prioritize_suggestions` 不再 append 空 `affected_pages` 三条  
- [ ] UI 展示 `fix_list`，深链可用  
- [ ] 无「预估提升」类指标

### 6.10 Out of scope

40 维审计大盘；Buyer Simulation；竞品对比大改。

### 6.11 依赖 / 风险

依赖 F9 后端。风险：导出 PDF（`e2da8da4`）仍读旧字段——若导出依赖 suggestions，一并改为 fix_list 或注明限制。

---

## 7. F17 · 站内「下一步」行动聚合（P1）

### 7.1 现状

- Dashboard 有 onboarding（Citability / 网站审计二选一）+ 快捷操作 + **`RecommendationPanel`（热门话题，后端空实现）**。  
- Citability 页已有单条 suggestion 的 action 深链。  
- 审计有 `fix_list`（F16 后 UI 可用）。  
- Brief 在 `/seo/briefs`。  
- **缺**跨模块「你现在最该点哪 3–5 个动作」的聚合。

### 7.2 目标

在 Dashboard（主）和/或 Citability 结果区（次）展示「建议下一步」3–5 条：

| 信号源 | 示例行动 | 深链 |
|--------|----------|------|
| 尚无 Citability 跑分 | 去评一篇正文可引用性 | `/geo/citability` |
| 有低分维度 | 去 Schema / 优化 | `/geo/schema` 或清单 |
| 有审计 fix_list 高优先级 | 先修 Top1 | `/geo/site-audit` 或带 query |
| 有 Brief 草稿未生成 | 打开 Briefs / 创作中心 | `/seo/briefs` |
| 未看过引用说明 | 打开引用追踪 Playbook | `/geo/citation-tracker` |

每条必须：标题、一句话原因、可点路由；**禁止**未观测转化率/引用率/热度指数冒充 GEO 行动。

### 7.3 用户流程

1. 登录进 Dashboard → 「建议下一步」卡片（有数据用真实信号；全无则 3 条稳定空态引导，与 onboarding 不重复堆砌）。  
2. 点击 → `router.push` 已有页面。  
3. 不调用 `/api/v1/recommendations/*` 空话题 API 作为数据源。

### 7.4 UI

- 新组件建议：`frontend/src/components/NextActionsPanel.vue`（名称可调）。  
- **不要**改装 `RecommendationPanel.vue` 去调空推荐接口充数。  
- 可用 Element `el-card` + 简洁列表；无火焰热度 tag。

### 7.5 API

**优先前端聚合**（读已有 store / 轻量已有 GET）：

- 例如：最近 citability run、是否有 briefs count、本地 onboarding flag。  
- 若必须后端：新增只读 `GET /api/v1/next-actions`（或 dashboard 子字段），**纯规则拼接**，返回 `{ actions: [{ id, title, reason, path, query? }] }`，无假指标。  
- ⚠️ 实施前确认现有 dashboard API 是否已能提供计数；没有则前端规则 + 已有列表接口。

### 7.6 迁移

无。

### 7.7 实现要点

- 规则公开、可单测。  
- 最多 5 条；按「未完成闭环」优先级。  
- 与 F13 侧栏入口文案一致。

### 7.8 测试

- 单元：给定「无 run / 有低分 / 有 brief」fixtures → 得到稳定 action id 列表。  
- 组件：渲染条数 ≤5；点击调用 router（mock）。

### 7.9 验收标准

- [ ] Dashboard（或约定位置）可见「建议下一步」  
- [ ] 每条深链到现有路由；无官方引用率/热度伪指标  
- [ ] 不依赖空 `recommendations` 话题数据冒充  
- [ ] 无数据时诚实空态/引导，不造样例分

### 7.10 Out of scope

Surfer MCP；Agent Analytics；外链市场；多引擎监测；改造 Agent MVP。

### 7.11 依赖 / 风险

依赖 F13（EEAT/Briefs 可达）、F16（审计行动有意义）。若 F16 未完，行动可先链到 `/geo/site-audit` 页面本身。

---

## 8. 全局硬约束（违反即返工）

1. **不读、不印、不提交 `.env` 与密钥**；只动 `.env.example` 键名注释（本迭代预计不需要）。  
2. **不造假数据 / 假指标 / 假引用**：无数据空态；不写预计提升 x%；`supports_citation_check` 保持 false；「已验证」仅用户证据。  
3. **知乎只采集**；发布仅 wechat / weibo / xiaohongshu / toutiao。  
4. **不做** Surfer MCP、多引擎官方引用率、平台扩面、知乎发布。  
5. **分数不混**：Citability / GEO 分析 / E-E-A-T / 审计 / 清单完成度分开。  
6. **不做无关重构**；不升级依赖；不改 Agent MVP 范围。  
7. **测试**：一律 `backend/venv/bin/python -m pytest`；前端 `npm run test` / `typecheck` / `lint:ci`（勿 `lint --fix` 全仓）。  
8. **迁移**：单 head；含 downgrade；不改已有 revision 文件。  
9. **不 push、不 merge、不删分支**，除非用户明文授权。  
10. 文档中 **⚠️** 项：动手前用 `rg`/读文件再确认，结论写入报告。

---

## 9. 排期与完成定义

| 日序（示意） | 内容 |
|--------------|------|
| D0 | 临 worktree 记 tip、pytest/vitest 基线 |
| D0–D1 | F13 |
| D1–D2 | F14 |
| D2 | F15 冒烟落盘 |
| D3 | F16 |
| D3–D4 | F17 |
| D4 | 总报告；等用户合入指示 |

**DoD（每个 Feature）**：该章验收勾选；测试列表实现并通过；全量 pytest 失败 ⊆ 基线；typecheck/vitest/lint:ci 不劣于基线；未违反硬约束；报告含 commit sha 与证据。

---

## 10. 文档修订

| 日期 | 说明 |
|------|------|
| 2026-10-15 | 初版：基于 `eea90c7f` 实证 + 2026-10-14 竞品周报 P0/P1，定义 F13–F17 |

**文档结束。**
