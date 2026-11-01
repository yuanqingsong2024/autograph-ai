# 竞品周报残留开发 · 终态报告（2026-10-28）

> 报告人：凌霄（orchestrator）｜看板卡：`t_d60b426f`｜日期：2026-11-01（Asia/Shanghai）
> 本报告是本轮「竞品周报残留开发 2026-10-28」的**唯一交付结论**。所有数字均来自本次实跑命令输出，命令与输出片段一并附在对应章节。

---

## 0. 交付元信息

| 项 | 值 | 来源命令 |
|---|---|---|
| 分支名 | `feat/competitor-ideas-2026-10-28` | `git rev-parse --abbrev-ref HEAD` |
| 起点 develop SHA | `e567629228a2524b216c17f65f00bb5c7e8f7bb1`（`e5676292`） | `git rev-parse develop` |
| 终点 tip SHA | 见 §0.1 下方「本报告提交后 tip」说明（自引 SHA 不可预写，规则见该处） | `git rev-parse HEAD` |
| develop 是否为祖先 | 是（`git merge-base --is-ancestor develop HEAD` → 0） | 同左 |
| 本分支相对 develop 改动面（**报告提交前，3 个 commit**） | 5 files changed, 580 insertions(+), 18 deletions(-) | `git diff develop...HEAD --stat` |
| 本分支相对 develop 改动面（**含本报告**） | 6 files changed（+`competitor-ideas-dev-report-2026-10-28.md`），行数随报告修订变动 | 同左；终态请以提交后 `git diff develop...HEAD --stat` 实测输出为准 |
| backend 目录改动 | **0 行**（`git diff develop...HEAD --stat -- backend/` 输出空） | 同左 |
| 合并提交 | 0（`git log develop..HEAD --merges --oneline` → 空） | 同左 |

### 0.1 Commit 列表（`git log --oneline develop..HEAD`）

| SHA | 一句话说明 |
|---|---|
| `4255d216` | CI-28-03：NextActions 新增 `evidence?: string` 证据条、审计深链三处 `/geo/site-audit` → `/seo/website-audit`，并修正 websiteAudit history 读取契约 `data.items` → `data.reports`。 |
| `119c5ea8` | docs：CI-28-03 交接报告 `docs/handoff/from-lingxiao/CI-28-03-nextactions-evidence-t_895dbb0a.md`。 |
| `cda4d893` | docs：CI-28-02 冒烟落盘（`docs/testing/smoke-runs/2026-11-01.md`）+ CI-28-04 双分不混 S3 结论 + CI-28-01 配额占位表。 |

> 本报告自身作为第 4 个 commit 落在同一分支：`docs: 竞品周报残留开发 2026-10-28 终态报告 competitor-ideas-1028`。
> **终点 tip SHA**：见下方 §0.1 后的「本报告提交后 tip」一行（自引 SHA 无法预写，以 `git log --oneline develop..HEAD` 实测输出为准）。

### 0.1 本报告提交后 tip

本报告落盘并提交后，分支 tip 即为**本报告的提交 SHA**。由于报告正文无法预写自身的 commit SHA（自指悖论），此处采用**可复现规则**：

```bash
git log --oneline develop..HEAD        # 分支全部 commit，末条即本报告提交
git rev-parse HEAD                     # 当前 tip SHA
```

- 报告提交信息：`docs: 竞品周报残留开发 2026-10-28 终态报告 competitor-ideas-1028`
- 报告落盘前的分支 tip（= 上游 QA 冒烟提交）：`cda4d8937f845b56d61963666eab7bfac637c64a`
- 下游/Desk 核验时，请以上述两条命令的实测输出为准，**不要**以本文件内的任何 SHA 作为终点 tip。

---

## 1. CI-28-01 ～ CI-28-04 逐条结论

| ID | 结论 | 证据摘要 |
|---|---|---|
| **CI-28-01** 配额产品门禁 | **跳过（产品门禁 · 数值未拍板）** | `git diff develop...HEAD -- backend/services/quota_engine.py` → **空（0 行）**，数字一个未改；`TODO(product)` 仍 **15 处**（`rg -c "TODO\(product\)" backend/services/quota_engine.py` → 15）。占位表见 §4。 |
| **CI-28-02** 冒烟落盘 | **PASS（⚠️ 含一处数字勘误，见 §3.6）** | `docs/testing/smoke-runs/2026-11-01.md` 已提交（`cda4d893`）；S1–S20 + S2b/S7b 逐行有结论：通过 14 / 阻塞 8 / 失败 0。抽验数字本人复跑一致（§3.3）。**但报告 §1.5 的「rg 全文 0 命中」不可复现（命令 exit=2 报错被误读为 0），已更正；S20 实质判定不变。** |
| **CI-28-03** NextActions 证据条 + 路由纠正 | **PASS** | 代码提交 `4255d216`；focused vitest `useNextActions.spec.ts` → **10 passed / 0 failed**（本人实跑）；审计路由残留仅 2 处非本任务命中（§3.2）；禁措辞扫描 0 命中（§3.4）。 |
| **CI-28-04** 双分不混（冒烟 S3） | **PASS** | 三页本分支 diff = 空（`git diff develop...HEAD -- GeoCitability.vue GEOAnalyze.vue EEATChecklist.vue` → 0 行）；混淆句扫描 0 命中；EEAT 页免责句在 develop 基线已存在（§3.5）。 |

---

## 2. NextActions evidence 示例与审计路由证据

### 2.1 evidence 示例文案（来自 `4255d216` 实际代码路径，非虚构）

| 场景 | evidence 文案 | 来源信号 |
|---|---|---|
| Citability 低分维度 | `最近跑分偏低：综合可引用性、经验` | `citabilityLowScoreDimensions`（真实维度名拼接） |
| 审计（含 Top issue） | `最近审计 critical=3 · Top：多个页面缺少 meta description，会影响搜索结果…` | `issues_critical` + `websiteAudit.getReport(id).top_issues[0].description`（>24 字符截断加 `…`） |
| 审计（Top 拉取失败 → 诚实降级） | `最近审计 critical=2` | 仅 `issues_critical` 计数；**不编造 issue 标题** |
| Brief 草稿 | `最新草稿：《AI 写作内容指南》` / `草稿 2 份` | `briefLatestTitle`（按 `updated_at` 取最新）；取不到标题退回份数 |

> 前两类文案示例与上游 CI-28-03 交接文档一致；`evidence` 字段为**可选**（`evidence?: string`），首次 Citability / 引用 Playbook 场景**不设 evidence**（无可引追踪数据，不编造）。

### 2.2 审计路由证据（改前 → 改后）

- **路由事实**（`frontend/src/router/index.ts`）：
  - L196 `path: "seo/website-audit"` → WebsiteAudit 页（审计信号来源 websiteAudit API 对应页，**深链应指此处**）
  - L236 `path: "geo/site-audit"` → GEO 站点审计页（**另一个独立页面**，非本轮信号来源）
- **改前**（develop `e5676292`）：`useNextActions.ts` 三处写 `/geo/site-audit` —— `auditTopPriority.route`、`generateActions` 规则 3 fallback、`emptyStateActions` 第三条（`empty_audit`）。
- **改后**（`4255d216`）：三处统一为 **`/seo/website-audit`**。

  ```bash
  git diff develop...HEAD -- frontend/src/composables/useNextActions.ts | grep -E "^[-+].*site-audit"
  # -            route: '/geo/site-audit',
  # +            route: '/seo/website-audit',
  # -      const route = signals.value.auditTopPriority?.route || '/geo/site-audit'
  # +      const route = signals.value.auditTopPriority?.route || '/seo/website-audit'
  # -      route: '/geo/site-audit',
  # +      route: '/seo/website-audit',
  ```

- **复核（本人实跑）**：

  ```bash
  rg -n "geo/site-audit" frontend/src
  # frontend/src/router/index.ts:236:        path: "geo/site-audit",
  # frontend/src/layout/components/Sidebar.vue:175:            <router-link to="/geo/site-audit" ...>
  ```

  剩余 2 处**均为独立 GEO 站点审计页的路由定义 / 侧边栏菜单入口**，与 NextActions 深链无关，**合法保留**：
  1. `router/index.ts:236` —— GEOSiteAudit 路由定义本身；
  2. `layout/components/Sidebar.vue:175` —— 侧栏「GEO 网站审计」菜单入口，指向 GEO 审计页，非 NextActions 深链。

  → `useNextActions.ts` 内 **0 处** `/geo/site-audit` 残留。

---

## 3. 测试数字（本人本次实跑；未跑的一律标注「未跑」）

### 3.1 后端 pytest（权威解释器 `backend/venv/bin/python`，⛔未用系统 python）

```bash
cd backend && ./venv/bin/python -m pytest -m smoke -q --tb=short
# 19 passed, 987 deselected, 1 warning in 3.39s
```

| 命令 | 实际输出 |
|---|---|
| `pytest -m smoke -q --tb=short` | **19 passed**, 987 deselected |
| `pytest -q --tb=line -k "quota"` | **4 failed, 41 passed, 1 skipped**, 960 deselected（4 failed 全在 `tests/unit/test_qa1016_quota_refund.py`） |
| `pytest -q -k "cite or observ" --tb=no` | **9 passed**, 997 deselected |
| `pytest -q tests/api/test_geo_brief_routes.py tests/unit/test_content_generate_no_fake.py tests/unit/test_router_registration.py tests/unit/test_qa_r5_citability_grade.py tests/unit/test_geo_audit_fix_list.py` | **52 passed** |
| `pytest -q tests/test_publishing.py tests/unit/test_admin_auth.py tests/unit/test_team_collaboration_disabled.py` | **14 passed**（7 + 3 + 4） |

**4 个 quota refund 失败清单**（`test_qa1016_quota_refund.py`）：
`test_5xx_refunds_and_success_consumes`、`test_4xx_business_error_refunds`、`test_request_validation_422_refunds`、`test_agent_chat_three_404_leave_usage_zero`。
→ **非本分支引入**：本分支 backend 目录 diff 为 0 行（§0），该文件 develop 基线即存在且已失败（对照 F15 基线记录）。

### 3.2 前端 vitest

```bash
cd frontend && export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"   # node v22.22.1
npx vitest run composables/__tests__/useNextActions.spec.ts
# Test Files  1 passed (1)
#      Tests  10 passed (10)

npx vitest run
# Test Files  2 failed | 16 passed (18)
#      Tests  1 failed | 151 passed | 3 skipped (155)
```

| 命令 | 实际输出 |
|---|---|
| `npx vitest run composables/__tests__/useNextActions.spec.ts` | **10 passed / 0 failed**（1 file） |
| `npx vitest run`（全量） | **151 passed / 1 failed / 3 skipped**（Test Files 2 failed / 16 passed / 18） |
| `npx vitest run src/test/vite-config.spec.ts` | **0 test，suite 直接失败**（环境问题，见下） |
| `npx vitest run src/stores/geo.spec.ts` | 17 tests，**1 failed**（`should generate PDF report`） |

**2 个失败文件，均与本轮改动零依赖**：
1. `src/stores/geo.spec.ts > should generate PDF report` —— jsdom 缺 `URL.createObjectURL`（环境问题）；geo store/spec 均未被本轮改动触及。与上游 CI-28-03 实测基线（151 passed / 1 failed / 3 skipped）**数字完全一致**。
2. `src/test/vite-config.spec.ts` —— suite 收集阶段失败，报 `Invariant violation: "new TextEncoder().encode("") instanceof Uint8Array" is incorrectly false`（esbuild 环境依赖），**0 个测试被执行**。此文件本轮未被改动；上游 CI-28-03 与 QA 冒烟均只记录「1 failed」（只计测试用例失败，未计 suite 级失败），故属**基线既有**的环境差异，非回归。

### 3.3 前端 vue-tsc

```bash
cd frontend && npx vue-tsc --noEmit
# error TS 计数 = 19
```

→ **19 errors**，与上游 CI-28-03 记录的基线（before 19 / after 19 / new 0）一致，**无新增**。分布：`SchemaGeneratorDrawer` / `EEATChecklist` / `GeoCitability` / `BriefEditorDrawer` / `Keywords` / `AIProviderConfig` / `useAIProviders` / `WebsiteAudit`，全部为既有问题，与本分支改动无关。

### 3.4 禁措辞扫描

```bash
rg -n "官方引用率|Appearance Rate|Share of Voice|SoV" frontend/src
# 无输出（0 命中）
```
→ 0 命中。**注意**：`Share of Voice` / `SoV` 属周报「明确不跟」清单，本轮前端代码未引入。

### 3.5 CI-28-04 · 双分不混（S3）人工核对

| 路由 | 组件 | 分数标签 / 关键文案 | 混淆句 |
|---|---|---|---|
| `/geo/citability` | `GeoCitability.vue` | 副标题「评估内容被 AI 搜索引擎引用的可能性（Citability Score）」；结果标签 `Citability Score` | 无 |
| `/geo/analyze` | `GEOAnalyze.vue` | 空态说明「输入内容后点击「开始分析」查看 GEO 评分」；结果为 GEO 评分 + 分项 + 平台适配 | 无 |
| `/geo/eeat` | `EEATChecklist.vue` | 结果标签 `E-E-A-T 综合评分`；免责句「规则检测结果，≠ Google 评分，≠ 可引用性评分中的 Authority 维度」 | 无 |

补充：`/geo/optimize`（`GEOOptimize.vue:110`）另有「营销转化分 = 人读了会行动；与 GEO 分（被 AI 引用）并列展示，**互不混淆**」。

**复核命令与输出**：

```bash
# 三页在本分支 = develop，零改动
git diff develop...HEAD -- frontend/src/views/GEO/GeoCitability.vue \
  frontend/src/views/GEO/GEOAnalyze.vue frontend/src/views/GEO/EEATChecklist.vue
# 输出：空（0 行）

# 混淆句扫描（等同/视为同一/即 GEO 评分/同一指标/即 Citability 等）
rg -n "等同|视为同一|即 GEO 评分|同一指标|就是 GEO|等同 Citability|即 Citability" \
  frontend/src/views/GEO/GeoCitability.vue frontend/src/views/GEO/GEOAnalyze.vue frontend/src/views/GEO/EEATChecklist.vue
# 无输出（0 命中）

# 免责句在 develop 基线已存在（先于本分支）
git show develop:frontend/src/views/GEO/EEATChecklist.vue | grep -n "规则检测结果"
# 15:          <span>规则检测结果，≠ Google 评分，≠ 可引用性评分中的 Authority 维度</span>
```

→ **S3 = 通过**，**无需文案改动**（无「原句 → 改法」对）。

### 3.6 ⚠️ 对上游冒烟报告 S20 数字的复核更正（指挥官独立复核发现）

上游 QA 冒烟报告 `docs/testing/smoke-runs/2026-11-01.md` §1.5 记 S20「样例分 0 / `"Anonymous"` 0 / `提及数` 0」，并据此判 S20 ✅ 通过。**本人复核实测该数字不成立**，原因如下：

```bash
# QA 报告里写的原始命令
rg -n "72\.5|78\.3|65\.2|80\.1" --type py --type ts --type vue
# unrecognized file type: vue
# exit=2                       ← 命令报错退出，未执行搜索

rg -n '"Anonymous"' --type py --type ts --type vue
# unrecognized file type: vue
# exit=2

rg -n "提及数" --type py --type ts --type vue
# unrecognized file type: vue
# exit=2
```

本机 ripgrep 为 **12.1.1**，`--type vue` 不是内置类型（内置类型只有 `ts`/`py`/`js` 等），故三条命令**全部以 exit=2 报错终止**，**并未真正搜索**。QA 把「报错退出」误读为「0 命中」。

**改用正确口径复测（本人实跑）**：

```bash
rg -n "72\.5|78\.3|65\.2|80\.1" -g '*.py' -g '*.ts' -g '*.vue' -g '!node_modules' .
# 19 命中 → 其中 2 命中为 "365.25"（timeliness_checker.py 的 365.25 天/年，非样例分）
# 17 命中为 4 个样例分字面量本身
```

逐条归类（**无一是生产代码写死的假分**）：

| 命中位置 | 性质 |
|---|---|
| `backend/tests/smoke/test_smoke_core.py`（L163-173、L463-466） | **防假断言本身**（`assert "72.5" not in text` / 正则白名单），是守卫代码 |
| `backend/tests/api/test_geo_eeat.py`（L181、L211-214） | 同上，防假断言 |
| `backend/routers/geo_dashboard.py:144` | **注释**「不再返回写死的 72.5/78.3/65.2/80.1 等样例数据」——记录「已移除」的说明文字 |
| `backend/tests/smoke/test_smoke_core.py` L513 / `frontend/src/components/RichTextEditor/RichTextEditorAdvanced.vue:177` | `"Anonymous"`：前者是防假断言；后者是协作编辑器 `userName` 默认值（**协作功能已 503 下线**，非 Schema 默认作者） |
| `backend/routers/geo_dashboard.py:56` | **注释** `// brand_mentions_this_week: 品牌提及数` |

**结论更正**：
- S20 的**实质判定（无写死假分 / 无 Anonymous 默认作者 / geo_dashboard 无字面量提及数）仍然成立**——由 smoke 自动化用例独立保证，实测均在 19 passed 内：
  `test_geo_dashboard_no_fake_scores`、`test_no_fake_scores_in_routers`、`test_no_anonymous_default_author`、`test_no_literal_numbers_in_dashboard`（`pytest -m smoke --collect-only` 确认 4 条均被收集）。
- 但**「rg 全文 0 命中」这个数字是错的**，正确表述应为「命中 17 处样例分字面量 + 2 处 `365.25` 数字巧合，全部位于防假断言 / 注释 / 已下线协作默认值，**生产代码无写死假分**」。
- 该更正**不改变** S1–S20 矩阵的任何一行结论（14 通过 / 8 阻塞 / 0 失败），但**纠正了报告中的一个不可复现的数字**，故在此显式记录并留痕。

---

## 4. CI-28-01 · 配额「待拍板」表（**本轮未改任何数字**）

### 4.1 当前实际值（来源：`backend/services/quota_engine.py` `_DEFAULT_PLAN_LIMITS`，本次实读；与 develop `e5676292` 完全一致）

**free**（10 features；其中 **8** 个 `TODO(product)`）：

| feature | 当前占位值 | TODO(product) 状态 |
|---|---|---|
| keyword_expand | 5 | `TODO(product): 确认 free 档限制（原 keyword_analysis）` |
| ai_generation | 1 | 已有值（**无 TODO**） |
| content_optimize | 10 | `TODO(product): 确认 free 档限制` |
| geo_score | 10 | `TODO(product): 确认 free 档限制` |
| website_audit | 3 | `TODO(product): 确认 free 档限制` |
| citation_check | 20 | `TODO(product): 确认 free 档限制` |
| geo_chat | 30 | `TODO(product): 确认 free 档限制` |
| technical_seo | 10 | `TODO(product): 确认 free 档限制` |
| eeat_analyze | 10 | `TODO(product): 确认 free 档限制` |
| agent_chat | 20 | 无 TODO 注释 |

**pro**（10 features；其中 **6** 个 `TODO(product)`）：

| feature | 当前占位值 | TODO(product) 状态 |
|---|---|---|
| keyword_expand | -1（不限） | 注释「不限」，**无 TODO** |
| ai_generation | 100 | 已有值（**无 TODO**） |
| content_optimize | -1（不限） | 注释「不限」，**无 TODO** |
| geo_score | -1 | `TODO(product): 确认 pro 档限制` |
| website_audit | -1 | `TODO(product): 确认 pro 档限制` |
| citation_check | -1 | `TODO(product): 确认 pro 档限制` |
| geo_chat | -1 | `TODO(product): 确认 pro 档限制` |
| technical_seo | -1 | `TODO(product): 确认 pro 档限制` |
| eeat_analyze | -1 | `TODO(product): 确认 pro 档限制` |
| agent_chat | -1 | Agent 智能助手不限（**无 TODO**） |

**agency**（10 features）与 **enterprise**（10 features）：全部 `-1`（不限），**无任何 TODO**。

`TODO(product)` 全文件总数 = **15 处**（文件头 docstring 1 + free 8 + pro 6），**一处未删、一处未改**。

### 4.2 `QUOTA_LIMITS_JSON` 可覆盖说明（无需改代码）

`quota_engine.py` 的 `_load_plan_limits()`：启动时读取环境变量 `QUOTA_LIMITS_JSON`（JSON，形如 `{"free":{"geo_score":50}}`），按 **plan → feature 深度合并**覆盖默认值；JSON 解析失败则自动回退默认限额；`QuotaEngine.PLAN_LIMITS = _load_plan_limits()` 在模块加载时生效。
→ **产品拍板前即可通过部署环境变量调整限额，无需改代码、无需删 TODO**。

### 4.3 实证：本分支未改配额数字

```bash
git diff develop...HEAD -- backend/services/quota_engine.py
# 输出：空（0 行）

git diff develop...HEAD --stat -- backend/
# 输出：0 行（本分支 backend 全目录零改动）

rg -c "TODO\(product\)" backend/services/quota_engine.py
# 15
```

### 4.4 阻塞项与后续开卡方式

- **阻塞项**：free / pro 各档限额数值**尚未由用户或 PM 书面拍板**。本轮**不假装完成产品拍板**，保持占位值与 `TODO(product)` 原样。
- **后续开卡方式**：用户/PM 给出 free/pro 数值表后，**另开一张 backend 卡**（不重开本卡），在 `backend/services/quota_engine.py` 的 `_DEFAULT_PLAN_LIMITS` 写入新值并删除对应 `TODO(product)` 注释；或先以 `QUOTA_LIMITS_JSON` 环境变量热验证，确认后再回写默认值。

---

## 5. 冒烟落盘文件

- **路径**：`docs/testing/smoke-runs/2026-11-01.md`（提交 `cda4d893`）
- **其记录的 tip SHA**：`119c5ea8b298e348cd56979096a67ed04fbc7e07`（`119c5ea8`）—— 即冒烟执行时的分支 HEAD（CI-28-03 代码提交 `4255d216` + 交接文档提交 `119c5ea8`）；冒烟报告自身的提交 `cda4d893` 在其之后，故当前 tip 为 `cda4d893`。
- **develop 基线**：`e5676292`；**分支**：`feat/competitor-ideas-2026-10-28`。
- **S1–S20 + S2b/S7b 统计**：✅ 通过 **14**（S1/S3/S4/S8/S9/S10/S11/S12/S13/S15/S16/S17/S19/S20）；⚠️ 阻塞 **8**（S2/S2b/S5/S6/S7/S7b/S14/S18，原因均已写明：需服务/登录/外网/AI Key/真实支付环境；S18 为代码库已无 `snapshot_polling` 断言、无测试可执行）；❌ 失败 **0**。
- **命令实跑结果**：后端 smoke 19 passed；前端 vitest 151 passed/1 failed/3 skipped；typecheck 19 errors；`scripts/smoke.sh` 后端 ✓ / typecheck ✓ / vitest ✗（因上述 1 个环境失败）/ E2E 未启用跳过；脚本总 RC=1（仅因 vitest 环境失败）。

---

## 6. 明确声明（逐条）

| 项 | 状态 | 证据 |
|---|---|---|
| 未 push | ✅ | `git ls-remote --heads origin feat/competitor-ideas-2026-10-28` → 无输出（远端无此分支） |
| 未 merge | ✅ | `git log develop..HEAD --merges --oneline` → 0 条；develop 仍为 `e5676292`，未被本分支合入 |
| 未改 `.env*` | ✅ | `git diff develop...HEAD -- '*.env*'` → **0 行**；本轮未打开/修改/删除任何 `.env*`（含 `backend/.env.production`） |
| 未做真实发布（含知乎=仅采集不发布） | ✅ | 本轮无任何发布动作；发布面改动仅在既有测试 `tests/test_publishing.py` 内读取验证，未触达发布路径；`test_publish_platforms_no_zhihu` / `test_publish_allowed_platforms` 在 smoke 19 passed 内 |
| 未做周报「明确不跟」清单 | ✅ | 未做 Frase AI Visibility 大盘 / Surfer MCP·Agent Analytics 产品化 / 买外链 / 10+ 平台 / 知乎发布 / Clearscope AI Term / 伪造引用率 / OpenSEO Phase 2；禁措辞扫描 0 命中（§3.4）；未开 OpenSEO Phase 1 调研卡 `t_b690ae0a` |
| 未使用 `--goal` | ✅ | 指挥卡与全部子卡（`t_895dbb0a` / `t_00e56861` / `t_d60b426f`）均未启用 goal_mode；本卡 `kanban_complete` 不依赖 goal-judge |
| 未改配额数字 | ✅ | `git diff develop...HEAD -- backend/services/quota_engine.py` → 空；backend 目录 diff → 0 行（§4.3） |
| 未提交无关生成文件 | ✅ | 本分支 commit 涉及文件仅 5 个（3 个上游 commit）+ 本报告 1 个，**无 `frontend/components.d.ts`**（`git log develop..HEAD --name-only --pretty=format: | grep -c "components.d.ts"` → 0）；`git status --porcelain` 仅剩未跟踪的 Desk 产物（未提交） |
| 未开验证卡 | ✅ | 本轮仅 3 张执行卡 + 本汇总卡，无验证卡 |

---

## 7. 遗留与后续

1. **配额数值待拍板**（CI-28-01，见 §4.4）——需用户/PM 书面给出 free/pro 数值表后另开 backend 卡。
2. **冒烟 8 项阻塞**（S2/S2b/S5/S6/S7/S7b/S14/S18）——需起服务 + 登录凭据 + 外网 + AI Key + 支付环境方可解除；非本轮代码缺陷。
3. **基线既有失败**——`test_qa1016_quota_refund.py` 4 条 + `geo.spec.ts` 1 条（jsdom）+ `vite-config.spec.ts` suite 级（esbuild 环境）；与本轮改动零依赖，建议另开 QA 维护卡治理。
4. **上游冒烟报告数字更正**——见 §3.6，S20 的「rg 0 命中」不可复现，实质结论不变但数字需更正（建议 QA 卡补一条勘误说明）。

---

*本报告由 orchestrator 基于本次实跑命令输出撰写；未编造任何数字。所有「未跑 / 未取得」的项均已显式标注。*
