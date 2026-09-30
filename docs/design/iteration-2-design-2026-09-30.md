# autograph.ai 迭代 2 功能设计文档（迭代 0 收尾门槛 + F8–F12）

> **文档类型**：功能设计（Feature Design / Tech Spec），**不含应用代码改动**  
> **仓库**：`/Volumes/software/new-code/autograph.ai`  
> **设计基线（based-on）**：`feat/f7-smoke-e2e` @ **`ad0d4540`**（F1–F7 堆叠链顶端；`develop` 仍为 `69d1567c`，F1–F7 **未合入**）  
> **日期**：2026-09-30（Asia/Shanghai）  
> **上游文档**：`docs/design/feature-design-2026-09-29.md`（F1–F7）、`docs/design/product-optimization-plan.md`（AG-OPT-001～010）、竞品周报 `competitor-ideas-2026-09-30.md`（box：`/workspace/autograph-ai/analysis/`）  
> **读者**：开发团队。读完本文件 + 上游两份 + 代码即可开工。

---

## 0. 基线

### 0.1 代码基线与返工状态（2026-09-30 10:15 前后读取）

| 项 | 实测 |
|----|------|
| `develop` | `69d1567c`（Login 修复；无 F1–F7） |
| F1–F7 链 | `0e577731`/`07c13c2c`/`fabc4243`（F1）→ `038c7626`（F2）→ `8e68871c`（F3）→ `c03f6067`（F4）→ `ccc49d73`（F5）→ `3a382f10`（F6）→ `ad0d4540`（F7） |
| `feat/f8-prod-acceptance` | 与 `feat/f7-smoke-e2e` 同指 `ad0d4540`，无独立提交（游离分支） |
| 用户工作区 | 实际检出 **`feat/f7-smoke-e2e`**（不是 f8）；有**未提交**返工：`M backend/routers/ai_generation.py`（`request: Dict = Body(...)`）、`M backend/services/quota_engine.py`（free 增 `keyword_analysis` 别名）、`M backend/tests/integration/test_ai_generation_routes.py`（尝试 override `require_quota(...)` + debug print）、`?? backend/tests/unit/test_quota_gate.py` |
| 返工是否已落地 | **否**：无新提交；未提交改动下 `test_keyword_analysis_free_limit_five` 已转绿，但 `test_generate_content_success` / `test_generate_content_no_models_available` **仍 422**（根因见 §1.2 G0-1，返工方向未命中根因） |

> 本文设计以已提交的 `ad0d4540` 为准；工作区返工落地后，如与 §1 结论冲突，以届时代码为准。

### 0.2 验证过的测试状态

| 范围 | 结果 | 来源 |
|------|------|------|
| `develop` 全量 pytest | 7 个历史失败：`tests/test_seo_keywords.py` ×2、`tests/unit/test_seo_quota.py` ×4、`tests/api/test_workspace_import.py` ×1 | 用户今晨实测 |
| `ad0d4540` 全量 pytest | 10 failed / 662 passed（= 7 历史 + 3 个 F6 新引入） | 用户今晨实测 |
| `ad0d4540` 3 个 F6 回归 | 复现：`tests/unit/test_quota_engine_gap010.py::test_keyword_analysis_free_limit_five`、`tests/integration/test_ai_generation_routes.py::…::test_generate_content_success`（422≠200）、`…::test_generate_content_no_models_available`（422≠503） | 本次在临时 worktree 用 `backend/venv/bin/python -m pytest` 复现 |
| `pytest -m smoke` | 21 passed | 用户实测 + 本次复现 |
| 测试文件增量 | F1：`tests/api/test_geo_eeat.py`；F3：前端 `usePostGenerateSignals.spec.ts`；F7：`tests/smoke/*`、`frontend/e2e/smoke.spec.ts`；**F2 / F4 / F5 / F6 后端 0 个测试文件** | `git diff --stat develop...ad0d4540` |
| 验收勾选 | F1–F7 设计文档中的验收框**全部未勾**；`docs/testing/smoke-runs/2026-09-30.md` 全部「待首次运行 / ☐」 | 读文件 |

### 0.3 F1–F7 按代码实际交付了什么

| Feature | 已交付（代码实证） | 缺口 / 偏差（代码实证） |
|---------|-------------------|------------------------|
| F1 E-E-A-T | `routers/geo_eeat.py`（analyze / checklists CRUD / reanalyze / summary）、`services/eeat_checklist_service.py`、表 `geo_eeat_checklists`、`views/GEO/EEATChecklist.vue`、路由 `geo/eeat`；`geo_dashboard.py` 去假 | **侧栏无 `/geo/eeat` 入口**（`layout/components/Sidebar.vue` 仅新增 `/geo/schema`）；analyze/reanalyze **未挂** `eeat_analyze` 配额 |
| F2 Brief | `routers/geo_brief.py`（`/api/v1/geo/briefs` CRUD/export/generation-seed）、`geo_brief_service.py`、表 `geo_briefs`（模型 `GeoBrief`）、`views/SEO/Briefs.vue`、`BriefEditorDrawer.vue`；`seo.ts` 增 `expand`；Keywords 读 `categories.question`、「规则扩展候选」标注 | **侧栏无 `/seo/briefs`**；后端无测试 |
| F3 清单 | `usePostGenerateSignals.ts`（10 项）、`PostGenerateChecklist.vue` 改造并嵌入 `AIGenerationTab.vue`、`utils/handoff.ts` | 设计中的 `citability-score` / `eeat` 两项**未实现**；无 AI 结构类项 |
| F4 Schema | `geo_schema.py` 修复 + validate/extract、`SchemaGeneratorForm/Drawer.vue`、`views/GEO/SchemaGenerator.vue`、侧栏入口 | 后端无测试；网站审计 `fix_categories` 的 schema/eeat 卡仍深链 `/geo/optimize`（`website_audit_service.py:431-523` `category_map`） |
| F5 复测 | `citability_history_service.py`、表 `geo_citability_runs`（模型 `GeoCitabilityRun`）；`/analyze` 与 `/analyze/text` 写 run 并返回 previous；前端 `seoGrowth.ts` 历史/对比 API 与 UI | **后端缺 history/compare/delete 三个路由（N11）**；服务层 `list_runs` 已支持 content_hash，但无路由暴露；`/batch` 未计费（N12）；后端无测试 |
| F6 配额 | `quota_middleware.require_quota` 依赖工厂、`org_context.resolve_quota_subject`、`routers/quota.py`、PLAN_LIMITS 自检；挂闸：ai_generation(`/generate*`)、website_audit、seo_chat、technical_seo×2、citation `/check`、geo_score×2、keyword `/expand`、geo `/optimize/ai` | **P0 缺陷**（§1.2 G0-1）；未挂：geo_eeat、`/geo-audit/website`、citation `/track` 与 `/tracks/{id}/rescan`、ai_generation 其余生成端点 |
| F7 冒烟 | `docs/testing/smoke-checklist.md`、`tests/smoke/`（21 用例）、`frontend/e2e/smoke.spec.ts`、`scripts/smoke.sh` | S2b 断言允许 422（`test_smoke_core.py:~120-135`），**掩盖了 G0-1**；smoke-run 记录未实测 |

### 0.4 本次新发现（关键代码事实）

| # | 发现 | 证据 | 归属 |
|---|------|------|------|
| N1 | `require_quota` 内部依赖签名 `async def _quota_dependency(current_user: dict)` **未用 `Depends(get_current_user)`** → FastAPI 把 `current_user` 当作**请求体字段**；所有挂闸 POST 路由的 body 被改为嵌入式 `{"request": {...}, "current_user": {...}}`，前端正常调用一律 **422**。并且调用方可在 body 里**伪造 `current_user.id`**，把配额记到任意用户（配额主体伪造）。 | `quota_middleware.py:147-148`；本次用 TestClient 探测：`POST /api/v1/keywords/expand` 正常 body → 422 `loc: ['body','current_user']`、`['body','request']`；包裹后 → 200。FastAPI 0.136.3 | 迭代 0 |
| N2 | `app.dependency_overrides[require_quota(X)]` 无效：`require_quota` 每次调用返回新闭包，override 的 key 永远对不上（工作区返工正用此法，故仍 422） | `quota_middleware.py:111-197` | 迭代 0 |
| N3 | `main.py:759-772` 可选路由块为**一个 try**：任一模块导入失败即整体跳过。当前 `backend/venv` 缺 `google.auth` → `organizations`、`geo_score`、`geo_schema`、**`geo_eeat`（F1）**、**`geo_brief`（F2）**、`keyword_quick_wins`、`traffic_alerts`、`seo_chat`、`mcp_compatible`、**`quota`（F6）** **全部未注册（404）**——即本地环境下 F1/F2/F4/F5/F6 的后端接口整体不可达；`requirements.txt` 中无 google-auth。smoke 测试自建 `FastAPI()` 单独 include router，因此未暴露此问题。 | 本次 TestClient：`/api/v1/geo-score/analyze/text`、`/api/v1/geo/schema/generate` → 404；日志「新增 SEO/GEO 功能路由导入失败: No module named 'google.auth'」 | 迭代 0 |
| N11 | F5 前端 `seoGrowth.ts` 调用 `GET /geo-score/history`、`GET /geo-score/compare`、`DELETE /geo-score/history/{id}`，但 `geo_score.py` **没有这三个路由**（`CitabilityHistoryService.list_runs/get_run/delete_run/compare` 已写好但未暴露）→ 历史抽屉/对比卡 404 | `rg "@router" backend/routers/geo_score.py` 仅 analyze、analyze/text、answer-blocks×2、batch；`citability_history_service.py:247-343` | 迭代 0 |
| N12 | `GET /api/v1/geo-score/batch` 一次最多 50 个 URL 抓取+评分，注释「不计配额」，缓存仍按 URL 全局共享（未按 F5 改为用户隔离） | `geo_score.py:491-520` | 迭代 0 |
| N13 | 两套 `content_hash` 算法不一致：F5 `citability_history_service.py:73-80` 为 `sha256(' '.join(content.split()))`（空白归一）；F1 `eeat_checklist_service.py:124-126` 为 `sha256(content)`（不归一）。同一正文在两模块得到不同 hash → F3/F11「已评分 / 已做 E-E-A-T」按 hash 关联会漏判。另：`CitabilityHistoryService.list_runs` 已支持 `content_hash` 过滤（`:251-272`），只是缺路由；`geo_eeat.py:149` 列表接口无 content_hash 参数 | 见左 | F11 |
| N4 | GEO 站点审计的建议 **100% 为通用填充**：`GEOAnalyzer.analyze` 返回值**没有顶层 `issues` 键**（只有各维度内的字符串 issues + 顶层 `suggestions`），`PageGEOAnalysis.issues` 恒为 `[]` → `common_issues` 为空 → `prioritized_suggestions` 只剩写死的 3 条通用建议（实体密度/数据引用/结构化，`affected_pages: []`）；`critical/warning` 计数恒 0 | `website_geo_audit_service.py:236-257, 313-331, 474-531`；`geo_analyzer.py:141-154` | F9 |
| N5 | `POST /api/v1/geo-audit/citations` → `ai_citation_detector.py` 的 Perplexity/You/Phind/Kimi/Metaso 检测是**注释写明的模拟实现**（循环体 `pass`），恒返回「未检测到引用」，前端 `GEOSiteAudit.vue:300-313` 以「AI 引用检测 / 检测平台数 / 总引用次数」展示——**伪造的否定结果** | `ai_citation_detector.py:155-300`；`geo_audit.py:185-216` | F8 |
| N6 | 引用追踪 `check_citation` **忽略 platform 参数**：每个「平台」都是同一个 `s.jina.ai/{keyword}` 检索；`scan_all_platforms` 对 14 个平台标签发出同一请求并各自贴上「豆包/文心…」名字；相关性用 `content.split()`（中文几乎不分词）；`CitationTracker()` 构造时未传 `JINA_READER_API_KEY` | `citation_tracker_service.py:201-350`；`citation_tracker.py:88,128` | F8 |
| N7 | 引用追踪 UI/接口措辞仍暗示「被引用」：KPI「引用率」、各平台 rate、「累计引用次数」「首次引用时间」、消息「全平台扫描完成，发现 N 处引用」；未命中时 `verification_status: "unsupported"`（语义错误） | `CitationTracker.vue:42-43,125-133,282-353`；`citation_tracker.py:105,160-166,503-566` | F8 |
| N8 | `/geo-audit/website`（最多 500 页抓取）、`/citation/track`、`/citation/tracks/{id}/rescan`、`/geo/eeat/analyze` **未挂配额** | `rg "require_quota\(" backend/routers` | F8/F9/迭代 0 |
| N9 | 技术 SEO 只检查 `<meta name="robots">`；全仓无 `robots.txt` 按 UA 判定、无 `llms.txt` 检查（`website_audit_service.py:66-80` 仅用 robots.txt 找 sitemap） | `technical_seo_service.py:438-468` | F12 |
| N10 | 关键词扩展问题仅按「含 ?/以 如何/怎么/什么/为什么/哪个 开头」一刀切归类，无簇/无子问题结构；Brief `BriefQuestion` 无 cluster 字段 | `keyword_research_service.py:77-105`；`geo_brief.py:27-33` | F10 |

---

## 1. 迭代 0 · F1–F7 收尾门槛（Entry Gate）

> **规则**：迭代 0 全部验收项勾选前，**不开始 F8+**。迭代 0 在现有 F1–F7 分支链上修（每个修复落在它所属 Feature 的分支，或统一落在 `feat/f7-smoke-e2e` 之后的 `fix/iter0-gate` 分支——二选一，推荐后者，避免改写已有提交历史）。

### 1.1 目标

让 F1–F7 达到「可合入 develop」：无新增回归、F6 不破坏任何现有调用、缺失测试补齐、验收有证据、合入顺序明确。

### 1.2 门槛条目

**G0-1（P0 阻断）修复 `require_quota` 依赖签名**
- 现状：`backend/middleware/quota_middleware.py:147-148` `async def _quota_dependency(current_user: dict)`。
- 要求：改为 `current_user: dict = Depends(get_current_user)`（导入 `backend.middleware.auth_middleware.get_current_user`）；主体只从鉴权结果取 `id`，**绝不**从请求体读取。
- 回滚工作区中对症不对因的改动：`ai_generation.py` 的 `Body(...)` 可保留也可回退（修好 G0-1 后二者均可工作，但须有测试证明）；删除测试里的 `print("DEBUG…")`。
- 验收：
  - [ ] `POST /api/v1/keywords/expand` 以 `{"seed_keyword": "x"}` 调用（override `get_current_user`）返回非 422
  - [ ] 新增参数化测试：对**每个**挂闸 POST 路由断言 `route.dependant` 的 body 参数中**不存在** `current_user`（防回归，遍历 `app.routes` 找依赖 `require_quota` 的路由）
  - [ ] 伪造测试：body 中带 `current_user: {"id": 其他人}` 时，扣费主体仍为鉴权用户
  - [ ] `test_generate_content_success` / `test_generate_content_no_models_available` 转绿

**G0-2 让配额依赖可在测试中覆盖（N2）**
- 方案：`require_quota` 用 `functools.lru_cache` 按 `(feature, amount, mode)` 缓存返回同一依赖对象；或测试统一通过 `QUOTA_LIMITS_JSON` / `reset_quota_engine_for_tests()` 放宽，而不是 override 闭包。二选一并在 `tests/conftest.py` 提供 fixture `quota_unlimited`。
- 验收：[ ] 存在可复用 fixture；[ ] 无测试依赖 `dependency_overrides[require_quota(...)]` 的新闭包写法

**G0-3 `keyword_analysis` / `keyword_expand` 命名统一**
- 现状：`QuotaFeature.KEYWORD_EXPAND="keyword_expand"`；旧测试断言 `keyword_analysis` free=5；工作区返工加了别名。
- 要求：保留别名但在 `QuotaEngine` 内**归一**（`keyword_analysis` → `keyword_expand` 同一计数 key），避免两个桶；自检覆盖别名。
- 验收：[ ] `test_keyword_analysis_free_limit_five` 绿；[ ] 别名与正名共用计数的单测

**G0-4 可选路由块拆分（N3）**
- 要求：`main.py:759-772` 改为**每个 router 独立 try/except + 明确日志**；`geo_score` / `geo_schema` / `seo_chat` 不得因无关模块（`google.auth`）缺失而 404。另确认 `google-auth` 是否应进 `requirements.txt`（⚠️ 实施前 `rg -n "google.auth|from google" backend/services backend/routers` 定位导入方）。
- 验收：[ ] 在当前 `backend/venv`（无 google.auth）下 `/api/v1/geo-score/analyze/text`、`/api/v1/geo/schema/generate`、`/api/v1/geo/eeat/summary`、`/api/v1/geo/briefs`、`/api/v1/quota/usage` 均非 404；[ ] 新增测试用**真实 `backend.main.app`**（不是自建 FastAPI）断言上述路由已注册；[ ] 新增测试：模拟某可选模块 ImportError 时其他可选路由仍注册

**G0-5 配额覆盖补齐（N8 中属于 F1–F6 范围的部分）**
- `geo_eeat.py` `POST /analyze`、`POST /checklists/{id}/reanalyze` 挂 `eeat_analyze`；`ai_generation.py` 其余调用模型的生成端点（⚠️ 实施前 `rg -n "@router.post" backend/routers/ai_generation.py` 列全，至少 `/generate-title`、`/optimize-content`、`/generate-image*`）挂 `ai_generation`。
- （`/geo-audit/website`、`/citation/track|rescan` 分别在 F9、F8 处理。）
- 验收：[ ] 上述端点有「超额→429 `QUOTA_EXCEEDED`」测试

**G0-6 补齐缺失测试（按上游设计文档各 §测试 列表）**

| Feature | 必补测试文件（建议名） | 最少覆盖 |
|---------|----------------------|----------|
| F2 | `backend/tests/api/test_geo_brief_routes.py`、`backend/tests/unit/test_geo_brief_service.py` | `render_markdown` 快照；CRUD 用户隔离/他人 404；zhihu 平台 422；export 头；seed 字段 camelCase；409 乐观锁 |
| F4 | `backend/tests/api/test_geo_schema_routes.py` | FAQPage `json.loads(jsonld_string)` 与 script 内 JSON 可解析；无作者无 `author`；HowTo 缺 steps 422；空 answer 422；validate 非法 JSON；extract-faq 两例 |
| F5 | `backend/tests/unit/test_citability_history_service.py`、`backend/tests/api/test_geo_score_history_routes.py` | `normalize_url`；`compare` Δ；写 run 失败不影响评分；缓存按用户隔离；`force_refresh`；他人 run 404；保留 50 条；**URL 模式 JSON body 不 422（替换 S2b 的宽松断言）** |
| F6 | `backend/tests/unit/test_quota_gate.py`（工作区已有未跟踪草稿，需审阅后纳入） | 自检；user/org 主体；超额 429 体；refund；缓存不扣费；生产 Redis 不可达 503；挂闸清单参数化；G0-1 伪造用例 |
| F7 | 修改 `tests/smoke/test_smoke_core.py` S2b | 断言 `status_code != 422`，网络依赖 monkeypatch `_fetch_content` |
| 前端 | `frontend/src/views/SEO/__tests__/Keywords.spec.ts`、`.../Briefs.spec.ts`、`frontend/src/components/__tests__/SchemaGeneratorForm.spec.ts`、`GeoCitability` 对比卡 spec | 上游文档对应前端用例 |

**G0-11 暴露 F5 历史/对比路由（N11）**
- 在 `geo_score.py` 增加 `GET /history`（`url` | `label` | `content_hash` 三选一，`limit≤100`）、`GET /compare`（`base_run_id?`、`target_run_id`）、`DELETE /history/{run_id}`，直接调用已有 `CitabilityHistoryService`；响应结构按上游设计 §6.5.3–6.5.5。`content_hash` 参数一并提供（F11 依赖）。
- 验收：[ ] 前端历史抽屉与对比卡在真实 app 下可用；[ ] 他人 run 404；[ ] url/label 不一致 compare → 422 `RUN_NOT_COMPARABLE`

**G0-12 `/geo-score/batch` 计费与缓存（N12）**
- 挂 `require_quota(QuotaFeature.GEO_SCORE, amount=len(url_list))`（缓存命中部分可退还或按 manual 模式只扣未命中数）；缓存 key 改为 `(user_id, url_normalized)` 与 F5 一致。
- 验收：[ ] free 档批量超额 429；[ ] 缓存用户隔离测试

**G0-7 侧栏入口（F1/F2 验收缺口）**
- `Sidebar.vue` GEO 组增加「E-E-A-T 清单」→ `/geo/eeat`；SEO 组增加「GEO Brief」→ `/seo/briefs`（紧随「关键词」）。文案：E-E-A-T 条目 tooltip「规则检测，≠ 可引用性评分的 Authority 维度」。
- 验收：[ ] 两入口可见、`isActive` 高亮正确

**G0-8 验收勾选与冒烟实测**
- 在 `docs/design/feature-design-2026-09-29.md` 的**副本**或 PR 描述中逐条勾选 F1–F7 验收（附证据：测试名 / 截图路径 / 命令输出）；无法勾的写原因。**不得**直接把原设计文档全部改成 ✅。
- 按 `docs/testing/smoke-checklist.md` 实测，写入 `docs/testing/smoke-runs/<日期>.md`：真实 commit sha、每项 ✅/❌/跳过+原因、pytest/vitest/typecheck 真实数字。
- 验收：[ ] smoke-run 记录无「待首次运行」；[ ] 数字来自实际运行

**G0-9 合入顺序（需用户批准后由用户或经授权执行）**
1. 迭代 0 修复合入链尾后，全量 pytest：失败集合 ⊆ develop 的 7 个历史失败。
2. 按 F1→F7（含 `fix/iter0-gate`）顺序合入 `develop`（堆叠链可一次 fast-forward / 或逐个 `--no-ff` 合并，保留 Feature 边界，由用户决定）。
3. 合入后 `alembic heads` 单 head：`add_geo_eeat_checklists_v1 → add_geo_briefs_v1 → add_geo_citability_runs_v1`；`alembic upgrade head && downgrade -3 && upgrade head` 在临时库通过。
4. 开发团队**不得自行 push / merge**。

**G0-10 游离分支**
- `feat/f8-prod-acceptance`（= `ad0d4540`，无独立提交）：**仅在用户明确同意后**删除（`git branch -d`）；未同意前保持原样，迭代 2 分支**不要**复用这个名字。

### 1.3 迭代 0 总验收

- [ ] G0-1 ～ G0-8、G0-11、G0-12 全部勾选；G0-9/G0-10 已得到用户决定
- [ ] 全量 pytest 失败集合 = develop 基线 7 个历史失败（或其子集），无新增
- [ ] `pytest -m smoke`、`npm run typecheck`、`npm run test` 全绿（或与基线相同的既有问题，已记录）
- [ ] 真实 smoke-run 记录已提交到分支

---

## 2. 迭代 2 功能总览

| ID | 名称 | 优先级 | 映射 | 一句话 |
|----|------|--------|------|--------|
| F8 | 引用观察诚实化 + 页内 Playbook | **P0** | AG-OPT-007；竞品 P0-1 | 页内「观察 ≠ 验证」Playbook；去掉 14 个假平台并发与「引用率」措辞；下线模拟检测 `/geo-audit/citations`；新增用户人工验证流；追踪/重扫挂配额 |
| F9 | GEO 站点审计证据化 + 影响排序修复清单 | **P1** | AG-OPT-002 衍生（GEO site audit）；竞品 P1-1 | 修 N4（issues 恒空）：从页面级真实建议聚合、带证据页面与维度分；删除通用填充；按公开规则排序；深链 Citability/Schema/E-E-A-T；挂配额 |
| F10 | 问题地图 Fan-out 问题簇 | **P1** | AG-OPT-003 / F2；竞品 P1-2 | 在现有 Keywords 问题地图 Tab 内把候选问题按「意图簇」分组（规则），选簇→Brief；可选「AI 推测追问」（标注未验证、计 ai_generation） |
| F11 | 生成流 AI 可读结构提示 | **P1** | AG-OPT-006 / F3、OPT-001 衍生；竞品 P1-3 | 发布前清单新增「首句直接回答 / 事实块 / 段落自包含 / 可摘句」规则项 + 补齐 F3 缺失的「已评分 / 已做 E-E-A-T」；清单内一键 Citability 评估 |
| F12 | AI 爬虫可达性 + `llms.txt` 提示 | **P2** | 技术 SEO / 网站审计；竞品 P2-1 | 单站检查 robots.txt 对常见 AI 爬虫 UA 的允许/禁止与 `llms.txt` 是否存在；给出可复制草稿；不做抓取次数统计 |

> 竞品 P2-2「侧栏补 E-E-A-T」已并入迭代 0 G0-7。P0-2「F1–F7 合入 + 冒烟」即迭代 0。

---

## 3. F8 · 引用观察诚实化 + 页内 Playbook（P0）

> 映射：AG-OPT-007（引用追踪诚实化）；竞品周报 P0-1「citation-tracker 页内 playbook（observed vs verified）」。  
> 硬约束：**不做**「官方多模型引用仪表盘」；`supports_citation_check` 保持 `false`；不新增任何「被 AI 引用」的断言。

### 3.1 现状（代码实证，基线 `ad0d4540`）

| 位置 | 事实 |
|------|------|
| `backend/services/citation_tracker_service.py:201-350` | `check_citation(keyword, platform, …)` **不使用 `platform`**：所有平台都走 `https://s.jina.ai/{keyword}` 网页检索；`scan_all_platforms` 对 14 个平台标签并发同一检索，结果分别挂上「豆包 / 文心 / Kimi…」名字（N6） |
| 同上 | 相关性匹配基于 `content.split()`，中文文本几乎无法切词 → 命中判断对中文基本失效 |
| `backend/routers/citation_tracker.py:88,128` | `CitationTracker()` 无参构造，未读取 Jina key（`.env.example` 中键名为 `JINA_READER_API_KEY` / `JINA_READER_ENABLED`；⚠️ 实施前在 `backend/config*.py` 确认是否已有 settings 字段，**不得读取 `.env`**） |
| `citation_tracker.py:105,160-166` | 消息「全平台扫描完成，发现 N 处引用」；未命中时 `verification_status: "unsupported"` |
| `citation_tracker.py:503-566` `/stats` | 返回 `citation_rate`、按平台 rate |
| `citation_tracker.py:75` | 只有 `/check` 挂了 `citation_check` 配额；`/track`(196)、`/tracks/{id}/rescan`(401) 未挂（N8） |
| `backend/models/db_models.py:336-373` | `CitationTrack`：`platform`、`citation_status`（pending/scanned/cited/not_cited/error）、`citation_count`、`first_cited_at`、`last_cited_at`…；`CitationHistory`：`was_cited`… **无任何「验证」字段** |
| `frontend/src/views/GEO/CitationTracker.vue:42-43,125-133,282-353` | KPI「引用率」、各平台命中率、「累计引用次数」「首次引用时间」 |
| `backend/routers/geo_audit.py:185-216` → `services/ai_citation_detector.py:155-300` | `/geo-audit/citations` 为**模拟实现**（循环体 `pass`），恒返回「未检测到引用」（N5） |
| `frontend/src/views/GEOSiteAudit/GEOSiteAudit.vue:300-313` | 以「AI 引用检测 / 检测平台数 / 总引用次数」展示上面的模拟结果 |

### 3.2 目标

1. 用户在引用追踪页**第一眼**就明白：系统做的是「网页检索观察」（观察到你的 URL/标题出现在检索结果里），**不是**「某 AI 平台引用了你」。
2. 删除所有伪造 / 误导的平台维度与比率。
3. 提供「用户人工验证」闭环：用户在真实 AI 产品里看到引用后，自己贴证据标记为 `user_verified`；系统只记录，不替用户断言。
4. 下线模拟检测接口与 UI。
5. 追踪与重扫计费。

### 3.3 用户流程

1. 进入 `/geo/citation-tracker`（`frontend/src/router/index.ts:296`）→ 顶部显示 **Playbook 卡片**（可折叠，首访展开，`localStorage` 记忆折叠状态）。
2. 新建追踪：输入标题 / URL / 1–5 个关键词 → 提交（扣 `citation_check` 1 次/关键词 ⚠️ 金额待定，见 3.7）。
3. 系统用网页检索做**一次**观察（不再按 14 个平台循环）→ 结果为 `observed`（检索结果中出现目标 URL 或高相似标题）/ `not_observed` / `error`。
4. 用户点「我在 AI 产品中看到了」→ 弹窗：选择平台（自由选择列表，仅作用户标注）、粘贴证据链接或截图说明（必填其一）、备注 → 状态变为 `user_verified`；也可标 `rejected`（观察命中但确认非引用）。
5. 列表与 KPI 只展示：追踪数、最近观察命中数、用户已验证数；每个数字旁 tooltip 说明口径。

### 3.4 UI

**Playbook 卡片（`frontend/src/views/GEO/components/CitationPlaybook.vue`，新建）**

```
┌ 引用观察说明 ────────────────────────────────────── [收起] ┐
│ ① 观察 ≠ 验证                                              │
│   「观察命中」= 你的页面出现在网页检索结果中（Jina 检索）。 │
│   它不代表豆包 / Kimi / 文心等任何 AI 产品引用了你。        │
│ ② 如何验证                                                  │
│   在目标 AI 产品中手动提问 → 看到引用 → 点「标记为已验证」   │
│   并粘贴证据链接。只有这一步产生「已验证」。                 │
│ ③ 与可引用性评分的关系                                      │
│   可引用性评分（/geo/citability）评估内容「是否容易被引用」， │
│   是事前诊断；观察/验证是事后结果。两者分开计分，不合并。    │
│ ④ 当前限制                                                  │
│   [未配置检索服务时] 检索服务未配置，观察功能不可用。        │
│   中文匹配采用字符片段相似度，置信度标为「低」。              │
│ 下一步：[去做可引用性评估]  [去生成 Schema]  [E-E-A-T 清单]  │
└────────────────────────────────────────────────────────────┘
```

**KPI 区改名**

| 旧 | 新 | 口径 |
|----|----|------|
| 引用率 | 观察命中（最近一次） | `observed` 的追踪数 / 已扫描追踪数，tooltip「网页检索观察，非 AI 引用」 |
| 累计引用次数 | **删除** | — |
| 首次引用时间 | 首次观察命中时间 | `first_observed_at` |
| 各平台命中率 | **删除**（改为单一「网页检索观察」行） | — |
| — | 已人工验证 | `user_verified` 数量 |

**列表行**：状态徽章 `观察命中`（蓝）/ `未观察到`（灰）/ `已验证`（绿，带平台标签与证据链接）/ `已否定`（灰删除线）/ `错误`（红）；操作：重扫、标记验证、删除。

**GEOSiteAudit.vue**：删除 300-313 的「AI 引用检测」面板；替换为一行链接「想了解引用情况？→ 引用观察（说明为何不提供自动检测）」。

### 3.5 API

**3.5.1 `POST /api/v1/citation/track`（改）** — 挂 `require_quota(QuotaFeature.CITATION_CHECK, amount=len(keywords))`（枚举见 `quota_engine.py:58-65`）

请求：
```json
{ "content_title": "什么是 GEO", "content_url": "https://example.com/geo", "tracking_keywords": ["GEO 优化", "生成式引擎优化"] }
```
响应 200：
```json
{
  "success": true,
  "data": {
    "track_id": 42,
    "observation": {
      "method": "web_search_observation",
      "provider": "jina_search",
      "status": "observed",
      "matched_by": "url",
      "confidence": "high",
      "matched_url": "https://example.com/geo",
      "snippet": "……",
      "observed_at": "2026-10-08T10:00:00+08:00"
    },
    "verification": { "status": "unverified" },
    "disclaimer": "网页检索观察结果，不代表任何 AI 产品已引用该内容"
  }
}
```
- `platform` 字段：请求中若传入则忽略（兼容旧前端），响应不再返回平台维度。
- `matched_by`: `url`（规范化 URL 精确匹配）→ `confidence: high`；`title_ngram`（中文字符 bigram Jaccard ≥ 阈值，⚠️ 阈值实施前用 5 组样本定，写入常量与测试）→ `confidence: low`。

错误码：

| HTTP | code | 场景 |
|------|------|------|
| 422 | `VALIDATION_ERROR` | 关键词 0 个或 >5 个、URL 非 http(s) |
| 429 | `QUOTA_EXCEEDED` | F6 统一体 |
| 503 | `OBSERVATION_PROVIDER_UNAVAILABLE` | 未配置检索 key 或 `JINA_READER_ENABLED` 为 false；**不扣费**（refund）；**不得**返回 `not_observed` |
| 502 | `OBSERVATION_PROVIDER_ERROR` | 上游超时/5xx；refund；track 记 `error` |

**3.5.2 `POST /api/v1/citation/tracks/{id}/rescan`（改）** — 同样计费与错误码；他人 track → 404。

**3.5.3 `POST /api/v1/citation/tracks/{id}/verification`（新）** — 不计费
```json
{ "status": "user_verified", "platform_label": "kimi", "evidence_url": "https://kimi.moonshot.cn/share/xxx", "evidence_note": "问『GEO 是什么』时第 2 条引用" }
```
- `status` ∈ `user_verified | rejected | unverified`（撤销）。
- `user_verified` 时 `evidence_url` 与 `evidence_note` 至少一个非空，否则 422 `EVIDENCE_REQUIRED`。
- `platform_label` 为用户自选标签（前端下拉 + 其他），仅展示，不参与任何评分。
- 响应：更新后的 track（含 `verification` 对象：`status`、`platform_label`、`evidence_url`、`evidence_note`、`verified_at`）。

**3.5.4 `GET /api/v1/citation/stats`（改）** 响应：
```json
{ "success": true, "data": { "tracks_total": 12, "scanned": 10, "observed_latest": 3, "user_verified": 1, "rejected": 0, "method": "web_search_observation" } }
```
- **删除** `citation_rate`、按平台统计、`total_citations`。

**3.5.5 `GET /api/v1/citation/platforms`（改）** 返回 `{ "observation_method": "web_search_observation", "provider_configured": true|false, "verification_platform_labels": ["doubao","kimi","wenxin","deepseek","tongyi","yuanbao","perplexity","chatgpt","other"] }`（标签仅供人工验证下拉；⚠️ 与前端现有常量对齐）。

**3.5.6 `POST /api/v1/geo-audit/citations`（下线）** → **410** `{ "code": "ENDPOINT_RETIRED", "detail": "自动 AI 引用检测不可用：本系统不提供官方平台引用数据。请使用 /geo/citation-tracker 的网页检索观察 + 人工验证。" }`。`ai_citation_detector.py` 标注 deprecated，**不删文件**（避免无关重构），但不再被任何路由调用。

**3.5.7 `POST /api/v1/citation/check`（保留）** — 已计费；响应同 3.5.1 的 `observation` 结构，去掉平台循环。

### 3.6 数据模型 / 迁移

新迁移 `add_citation_verification_v1`（down_revision = 迭代 0 合入后的 head，预期 `add_geo_citability_runs_v1`；⚠️ 实施前 `alembic heads` 确认）：

| 表 | 列 | 类型 | 说明 |
|----|----|------|------|
| `citation_tracks` | `observation_method` | String(32), default `web_search_observation` | |
| | `observation_confidence` | String(8), nullable | high / low |
| | `first_observed_at` | DateTime, nullable | 迁移时 `= first_cited_at` |
| | `verification_status` | String(16), not null, default `unverified`, index | unverified / user_verified / rejected |
| | `verification_platform_label` | String(32), nullable | |
| | `verification_evidence_url` | String(1000), nullable | |
| | `verification_note` | Text, nullable | |
| | `verified_at` | DateTime, nullable | |
| `citation_history` | `match_method` | String(16), nullable | url / title_ngram |

数据迁移：
- `citation_status`：`cited` → `observed`、`not_cited` → `not_observed`（保留 `pending/scanned/error`）。downgrade 反向映射。
- 旧的「按平台一行」追踪：同一 `(user_id, content_hash)` 下多行只保留最新一行作为主记录，其余 `is_active=false`（**不删除**）。⚠️ 实施前在临时库统计是否存在此类数据；若无数据可跳过合并逻辑但需保留测试。
- `citation_count`、`first_cited_at`、`last_cited_at`：保留列（兼容），代码不再写入 / 展示。

### 3.7 实现要点

1. `CitationTracker.__init__(api_key=None)`：router 注入 `settings` 中的 key（⚠️ 实施前确认 settings 字段；若无则在 `backend/config` 新增读取 `JINA_READER_API_KEY` 的字段，**仅读环境变量，不读 .env 文件内容到日志**）。
2. `check_citation` 去掉 `platform` 参数语义；`scan_all_platforms` 标 deprecated → 内部调用一次 `observe()`。
3. 匹配：先 `normalize_url`（复用 `citability_history_service.normalize_url`）精确匹配；再标题中文字符 bigram Jaccard（纯函数 `title_similarity(a, b) -> float`，放 `backend/services/citation_matching.py`）。
4. 未配置 key → 503 且 refund，**不**写 `not_observed`。
5. 配额金额：按关键词数计（⚠️ 实施前与用户确认，备选：每次追踪固定 1）。
6. 前端：`CitationTracker.vue` 改文案与 KPI；新建 `CitationPlaybook.vue`、`CitationVerifyDialog.vue`；`GEOSiteAudit.vue` 删面板；`api/modules/citation*.ts` 增 `verify()`。
7. 全仓搜索「引用率」「累计引用」「发现 .* 处引用」措辞并替换（仅限引用追踪 / 站点审计相关视图，**不改**无关页面）。

### 3.8 测试

后端（`backend/tests/api/test_citation_observation.py`、`backend/tests/unit/test_citation_matching.py`、`backend/tests/migrations/test_add_citation_verification_v1.py`）：
- [ ] `title_similarity` 中文样例（相同 / 近似 / 无关）数值断言
- [ ] URL 规范化匹配 → `confidence=high`
- [ ] monkeypatch Jina 响应：命中 / 未命中 / 超时 → observed / not_observed / 502+refund
- [ ] 无 key → 503 `OBSERVATION_PROVIDER_UNAVAILABLE`，配额未扣
- [ ] `/track` 超额 429；`/rescan` 超额 429
- [ ] `/track` 对 1 个关键词只发 **1 次**上游请求（断言 mock 调用次数，防 14 平台回归）
- [ ] verification：无证据 422；他人 track 404；撤销回 `unverified`
- [ ] `/stats` 响应**不含** `citation_rate` 键
- [ ] `/geo-audit/citations` → 410
- [ ] 迁移 upgrade/downgrade 在临时 SQLite 往返，状态映射正确
- [ ] `supports_citation_check` 仍为 `false`（定义于 `citation_tracker_service.py:25-49` 平台表；加断言遍历全部平台）

前端（vitest）：
- [ ] `CitationPlaybook` 渲染四段与未配置提示
- [ ] `CitationTracker` 不渲染「引用率」「累计引用次数」文本
- [ ] `CitationVerifyDialog` 无证据禁用提交
- [ ] `GEOSiteAudit` 不渲染「AI 引用检测」

### 3.9 验收标准

- [ ] 页面、接口、消息中不再出现把「网页检索观察」称为「AI 引用」的文案（附 `rg` 输出）
- [ ] 1 次追踪 = 1 次上游检索请求
- [ ] 未配置 key 时明确不可用，不产生假「未引用」
- [ ] 人工验证闭环可用，已验证数量只来自用户操作
- [ ] `/geo-audit/citations` 410，站点审计页无模拟面板
- [ ] `/track`、`/rescan` 已计费并有 429 测试
- [ ] 迁移可往返；`alembic heads` 单 head
- [ ] 全量 pytest 失败集合 ⊆ 基线

### 3.10 Out of scope

官方多模型引用仪表盘；调用各 AI 平台 API / 模拟浏览器抓取 AI 回答；自动截图取证；定时自动重扫（可后续）；引用数据进入 Citability / GEO 分数。

### 3.11 依赖

迭代 0（G0-1 配额签名、G0-4 路由注册）；F5 `normalize_url`。

### 3.12 风险

| 风险 | 缓解 |
|------|------|
| 旧数据状态迁移错位 | 迁移测试 + downgrade；合并逻辑只置 `is_active=false` |
| 中文相似度误判 | 标 `confidence=low`，UI 明示；阈值写测试 |
| 用户感知「功能变少」 | Playbook 解释原因 + 人工验证作为替代 |
| 前端其他页面引用 `/stats.citation_rate` | ⚠️ 实施前 `rg -n "citation_rate" frontend/src` 全部改掉 |

---

## 4. F9 · GEO 站点审计证据化 + 影响排序修复清单（P1）

> 映射：GEO 站点审计模块（`/geo-audit/website`，AG-OPT-002 衍生）；竞品周报 P1-1（AEOlens 风格：去通用建议 + 影响排序，复用现有审计框架）。

### 4.1 现状（代码实证）

| 位置 | 事实 |
|------|------|
| `backend/services/geo_analyzer.py:141-154` | `GEOAnalyzer.analyze` 返回 `overall_score`、各维度 `{score, issues: [str]}`、顶层 `suggestions: [{type, priority, message, action}]`；**没有顶层 `issues` 键** |
| `backend/services/website_geo_audit_service.py:236-257` | 读取 `analysis.get("issues", [])` → 恒 `[]`；`suggestions` 被保存到每页 |
| 同上 `313-331` | `common_issues` 从空 issues 聚合 → 空；critical/warning 计数恒 0 |
| 同上 `474-531` | `prioritized_suggestions` 在 common_issues 为空时追加 3 条写死通用建议（`affected_pages: []`） |
| `backend/routers/geo_audit.py:70-107` | `/website` 同步执行，`max_pages ≤ 500`，**未计费**、**不持久化** |
| `backend/services/website_audit_service.py:431-523` | 另一个「网站审计」的 `category_map` 把 schema / eeat 类修复卡深链到 `/geo/optimize`（F1/F4 已有专门页） |
| `frontend/src/views/GEOSiteAudit/GEOSiteAudit.vue` | 展示 summary / common_issues / prioritized_suggestions / pages |

### 4.2 目标

修复清单的**每一条**都来自真实页面分析结果，带「影响了哪些页面」「属于哪个维度」证据；排序规则公开、可复现；无证据的通用建议不再出现；每条给出站内修复入口。

### 4.3 用户流程

1. `/geo/site-audit`（⚠️ 核对实际 path）输入站点 URL + 页数（默认 20，上限见 4.7）→ 开始审计（扣费）。
2. 结果页顶部：摘要（已分析页数 / 失败页数 / 平均分，仅真实值）。
3. 「修复清单」：按排序规则列出 issue 组，每组显示 优先级、影响页面数/已分析页数、所属维度与该维度平均分、证据页面（前 5 个，展开看全部）、修复入口按钮。
4. 点「去修复」→ 深链（带 `handoff` 参数预填 URL）：可引用性 → `/geo/citability?url=`；Schema → `/geo/schema?url=`；E-E-A-T → `/geo/eeat?url=`；其他 → `/geo/optimize`。
5. 若所有页面都没有建议：显示「未发现可归类的问题」空态，**不**补通用建议。

### 4.4 UI

```
修复清单（排序：优先级 → 影响页面数 → 维度差距）  [排序说明 ⓘ]
┌──────────────────────────────────────────────────────────────┐
│ 高  缺少结构化数据标记          影响 14/20 页  维度：结构 52 │
│     证据：/a  /b  /c  /d  /e  [+9]              [去生成 Schema] │
├──────────────────────────────────────────────────────────────┤
│ 中  首段未直接回答问题          影响 9/20 页   维度：可答性 61 │
│     证据：…                                    [去做可引用性评估] │
└──────────────────────────────────────────────────────────────┘
```
- 排序说明 tooltip 写出完整规则；**不显示**「预计提升 x 分 / 流量」之类数值。
- 页面明细表增加「该页建议数」列。

### 4.5 API

**`POST /api/v1/geo-audit/website`（改）** — 挂 `require_quota(QuotaFeature.WEBSITE_AUDIT, …)`（⚠️ 金额：固定 1 次 vs 按 `ceil(max_pages/10)`，实施前与用户确认；默认按固定 1 次实现并把 `max_pages` 上限降到 50）

请求不变：`{ "url": "https://example.com", "max_pages": 20, "content_type": "article" }`

响应（新增 / 替换字段）：
```json
{
  "success": true,
  "data": {
    "summary": { "pages_analyzed": 20, "pages_failed": 1, "avg_geo_score": 63.4, "dimension_avgs": { "structure": 52.0, "answerability": 61.2 } },
    "fix_list": [
      {
        "issue_key": "structured_data:missing",
        "type": "structured_data",
        "priority": "high",
        "message": "缺少结构化数据标记",
        "action": "为页面添加 FAQPage/Article JSON-LD",
        "dimension": "structure",
        "dimension_avg": 52.0,
        "affected_pages": 14,
        "pages_analyzed": 20,
        "evidence_pages": ["https://example.com/a", "https://example.com/b"],
        "fix_target": { "route": "/geo/schema", "query": { "url": "https://example.com/a" } },
        "rank_reason": ["priority=high", "affected=14/20", "dimension_gap=48.0"]
      }
    ],
    "ranking_rule": "priority(high>medium>low) → affected_pages desc → (100 - dimension_avg) desc → issue_key asc",
    "prioritized_suggestions": [],
    "common_issues": [],
    "pages": [ { "url": "…", "geo_score": 58, "suggestions": [ { "type": "…", "priority": "…", "message": "…", "action": "…" } ] } ]
  }
}
```
- `prioritized_suggestions` / `common_issues`：保留键以兼容，**由 `fix_list` 派生**（不再有写死条目）；前端改读 `fix_list`。
- `issue_key` = `f"{type}:{normalize(message)}"`（normalize：去数字、去空白；⚠️ 实施前用 3 个真实页面结果确认 message 是否含页面特定数字，决定归一规则）。
- `dimension`：由 `type` → 维度映射表（常量，写测试）得出；映射不到则 `null`，排序时 gap 视为 0。

错误码：422（URL 非法 / max_pages 超限）、429 `QUOTA_EXCEEDED`、502 `SITE_FETCH_FAILED`（首页与 sitemap 均取不到；refund）、504 `AUDIT_TIMEOUT`（⚠️ 超时阈值实施前确认；refund）。

### 4.6 数据模型 / 迁移

无（本迭代不持久化审计结果；持久化 + 复测对比列入后续，见 Out of scope）。

### 4.7 实现要点

1. `website_geo_audit_service.py`：删除对 `analysis["issues"]` 的依赖；新增纯函数 `build_fix_list(pages: list[PageGEOAnalysis]) -> list[dict]`（放同文件或 `geo_audit_fix_list.py`），实现聚合与排序。
2. 删除 474-531 的写死通用建议分支。critical/warning 计数改为按 `fix_list` 的 priority 统计。
3. `type → dimension`、`type → fix_target.route` 两个常量表；Schema / E-E-A-T / 可引用性类型必须指向 F4 / F1 / F5 页面。
4. 同步修正 `website_audit_service.py:431-523` `category_map` 中 schema → `/geo/schema`、eeat → `/geo/eeat`（小改，属 F1/F4 深链缺口）。
5. `max_pages` 上限 500 → 50（⚠️ 确认）；超限 422。
6. 前端 `GEOSiteAudit.vue` 用 `fix_list` 渲染；深链通过 `utils/handoff.ts`。

### 4.8 测试

- [ ] `build_fix_list`：多页相同 message 聚合为一组，`affected_pages` 正确
- [ ] 排序：high 优先；同优先级按影响页数；再按维度差距；平局按 issue_key（确定性）
- [ ] 全部页面无 suggestions → `fix_list == []` 且 `prioritized_suggestions == []`（**防通用填充回归**）
- [ ] fix_target 映射：schema / eeat / citability 三类路由断言
- [ ] `/geo-audit/website` 超额 429；抓取失败 502 + refund（monkeypatch fetch）
- [ ] `category_map` schema/eeat 深链断言
- [ ] 前端：渲染 fix_list、排序说明 tooltip、空态文案、无「预计提升」文本

### 4.9 验收标准

- [ ] 同一站点结果中不再出现 `affected_pages: []` 的建议
- [ ] 每条修复项有证据页面与规则说明
- [ ] 深链到 F1/F4/F5 页面可用
- [ ] 审计计费，max_pages 上限生效
- [ ] 无任何编造数值（提升百分比、流量预估）

### 4.10 Out of scope

审计结果持久化与历史对比；异步任务化 / 进度推送（SSE 未就绪）；竞品站点对比改造（`/competitor-compare` 不动）；新的评分维度。

### 4.11 依赖

迭代 0；F1/F4/F5 页面及 `handoff.ts`。F8 已下线 `/citations` 面板（二者同改 `GEOSiteAudit.vue`，F9 在 F8 之后做以避免冲突）。

### 4.12 风险

| 风险 | 缓解 |
|------|------|
| message 含页面特定文本导致无法聚合 | 实施前取样确认归一规则；聚合键写测试 |
| 修复清单变短，用户以为「变差」 | 空态文案说明「只显示有证据的问题」 |
| 50 页同步请求超时 | 保留现有超时；504 + refund |

---

## 5. F10 · 问题地图 Fan-out 问题簇（P1）

> 映射：AG-OPT-003 / F2 Brief；竞品周报 P1-2（Surfer 风格 fan-out 子问题簇），**在现有 Keywords.vue 问题地图 Tab 与 Brief 内完成，不新建第二个关键词 SPA**。

### 5.1 现状（代码实证）

| 位置 | 事实 |
|------|------|
| `backend/services/keyword_research_service.py:69-105` | 扩展来源：`_expand_from_related_search`、`_expand_from_semantic`、`_expand_long_tail`（模板式）；问题判定只看「含 ? 或以 如何/怎么/什么/为什么/哪个 开头」（N10） |
| `frontend/src/views/SEO/Keywords.vue:248-340, 402-405, ~537` | Tab「GEO 问题地图」：种子 → `discoverQuestions()` 调 `seoKeywords.expand` 读 `categories.question` → 平铺复选列表（「规则扩展候选」标注）→ 选中后建 Brief；支持手动加问题 |
| `backend/routers/geo_brief.py:27-33` | `BriefQuestion {id, text, source, notes, order}`，无簇字段；`questions_json` 存 JSON |
| `backend/routers/keyword_research.py:74` | `/expand` 已计费 `keyword_expand` |

### 5.2 目标

问题候选按「意图簇」分组展示，用户可整簇加入 Brief；可选「AI 推测追问」补充子问题，并**明确标注为模型推测、未经搜索数据验证**。不提供搜索量 / CPC 等编造数据。

### 5.3 用户流程

1. 问题地图 Tab 输入种子 → 「发现问题」（同现有，扣 `keyword_expand`）。
2. 结果按簇分组展示（可折叠）：每簇显示簇名、问题数、「全选本簇」。
3. 可选开关「AI 推测追问」（默认关）→ 点「生成推测追问」→ 扣 `ai_generation` 1 次 → 每簇追加最多 N 个问题，徽章「AI 推测·未验证」。
4. 勾选问题（可跨簇）→ 「创建 Brief」→ 进入 Brief 编辑抽屉，问题按簇分节。
5. Brief 导出 Markdown 时按簇输出二级标题。

### 5.4 UI

```
GEO 问题地图   种子：[ 生成式引擎优化 ]  [发现问题]   ☐ AI 推测追问 [生成]
共 23 个问题（规则扩展候选 19 · AI 推测 4）
▼ 是什么 / 定义（5）                                   [全选本簇]
   ☐ 生成式引擎优化是什么           规则扩展候选
   ☐ GEO 和 SEO 有什么区别          规则扩展候选
▼ 怎么做 / 步骤（7）
   ☐ 如何做 GEO 优化                规则扩展候选
   ☐ GEO 优化第一步做什么           AI 推测·未验证
▶ 对比 / 选型（3）   ▶ 成本 / 价格（2）   ▶ 原因 / 为什么（4）   ▶ 其他（2）
[创建 Brief（已选 6）]
```

### 5.5 API

**5.5.1 `POST /api/v1/keywords/expand`（改，向后兼容）** 响应 `data` 新增：
```json
{
  "question_clusters": [
    { "cluster": "definition", "label": "是什么 / 定义", "questions": [ { "text": "生成式引擎优化是什么", "source": "rule_expansion" } ] },
    { "cluster": "other", "label": "其他", "questions": [] }
  ],
  "cluster_rule_version": "v1"
}
```
- `categories.question` 保持不变。

簇规则 v1（纯函数 `classify_question(text) -> cluster`，放 `backend/services/question_clusters.py`；关键词表为常量并写测试）：

| cluster | label | 匹配（示例，⚠️ 实施前用 30 条真实扩展结果校准） |
|---------|-------|-----|
| `definition` | 是什么 / 定义 | 是什么、什么是、定义、含义、意思、区别（与…区别归 comparison 优先） |
| `howto` | 怎么做 / 步骤 | 如何、怎么、怎样、步骤、教程、方法 |
| `reason` | 原因 / 为什么 | 为什么、为何、原因 |
| `comparison` | 对比 / 选型 | 哪个好、哪家、对比、vs、区别、推荐 |
| `cost` | 成本 / 价格 | 多少钱、价格、费用、收费、成本 |
| `level` | 入门 / 进阶 | 入门、新手、进阶、高级 |
| `other` | 其他 | 未命中 |

**5.5.2 `POST /api/v1/keywords/questions/fanout`（新）** — `require_quota(QuotaFeature.AI_GENERATION, amount=1)`
```json
{ "seed_keyword": "生成式引擎优化", "clusters": ["definition","howto"], "existing_questions": ["生成式引擎优化是什么"], "max_per_cluster": 3 }
```
响应：
```json
{ "success": true, "data": { "items": [ { "cluster": "howto", "text": "GEO 优化第一步做什么", "source": "ai_inferred", "verified": false } ], "disclaimer": "由模型推测生成，未经搜索数据验证" } }
```
- 实现复用 `ai_generation` 现有模型调用封装（⚠️ 实施前确认可复用的 service 函数，**不**新建模型客户端）；输出做去重（与 existing 精确/规范化后去重）、长度 4–60 字、必须以问句形式（含？或疑问词）否则丢弃。
- 错误码：422（clusters 为空 / 未知 cluster / max_per_cluster>5）、429、503 `NO_MODELS_AVAILABLE`（refund）、502 `MODEL_OUTPUT_INVALID`（解析失败；refund）。

**5.5.3 Brief（改，无迁移）** `BriefQuestion` 增可选字段 `cluster: Optional[str]`、`source` 允许值增 `ai_inferred`；`render_markdown` 若任一问题有 cluster → 按簇分节；否则保持原输出（快照测试保证向后兼容）。

### 5.6 数据模型 / 迁移

无迁移（`questions_json` 为 JSON 列）。⚠️ 实施前确认 `geo_briefs.questions_json` 列类型为 JSON/Text 且服务层无严格 schema 校验会丢字段。

### 5.7 实现要点

1. 后端分簇在 `/expand` 返回前做，不改变扩展来源逻辑。
2. 前端 Keywords.vue 问题 Tab 内改为分组渲染（可抽 `components/QuestionClusterList.vue`），**不**新增路由 / 页面。
3. `source` 徽章：`rule_expansion`→「规则扩展候选」、`manual`→「手动」、`ai_inferred`→「AI 推测·未验证」。
4. 不显示搜索量、难度、CPC 或「热度」。

### 5.8 测试

- [ ] `classify_question` 每簇 ≥3 正例、优先级冲突例（「A 和 B 区别」→ comparison）
- [ ] `/expand` 响应含 `question_clusters` 且 `categories.question` 未变
- [ ] fanout：mock 模型输出 → 去重、非问句丢弃、`verified=false`；超额 429；无模型 503 + refund；乱码 502 + refund
- [ ] Brief：带 cluster 的 questions 往返保存；`render_markdown` 分节快照；无 cluster 快照与旧版一致
- [ ] 前端：分组渲染、全选本簇、AI 徽章、开关默认关

### 5.9 验收标准

- [ ] 问题地图按簇展示，整簇选择可用
- [ ] AI 推测问题明确标注且默认不生成
- [ ] 仍只有一个关键词页面；Brief 按簇导出
- [ ] 无编造的搜索量 / CPC

### 5.10 Out of scope

真实搜索量 / PAA 抓取；Surfer MCP 全链路；新关键词 SPA；簇级内容自动批量生成。

### 5.11 依赖

迭代 0；F2 Brief。

### 5.12 风险

| 风险 | 缓解 |
|------|------|
| 规则簇误分类 | 「其他」兜底 + 用户可手动移动（⚠️ 移动交互可延后，先不做） |
| AI 推测被当作真实需求 | 徽章 + disclaimer + 默认关闭 |

---

## 6. F11 · 生成流 AI 可读结构提示（P1）

> 映射：AG-OPT-006 / F3 发布前清单、AG-OPT-001（Citability）衍生；竞品周报 P1-3（生成流内首段 / 事实块结构提示）。

### 6.1 现状（代码实证）

| 位置 | 事实 |
|------|------|
| `frontend/src/composables/usePostGenerateSignals.ts:23-32` | 10 项：title-h1、answer-block、stats-data、sources、faq-section、schema(manual)、author-date(manual)、images-alt、internal-links(manual)、word-count |
| 同上 `118-133` `detectAnswerBlock` | 首段长度 40–300 且含「是/指/可以…」任一即 pass——过宽 |
| 同上 `139-173` | 数据与来源**分别**全文检测，不要求在同一段 |
| F3 设计 | `citability-score`、`eeat` 两项未实现（依赖按 `content_hash` 查 F5/F1 历史，而 F5 路由缺失，见 N11/G0-11） |
| `autograph-content-sdk/.../answer_block.py:38-40,106-253` | `AnswerBlockAnalyzer`：`has_definition`、`first_sentence_complete` 等 |
| `backend/routers/geo_score.py:303` | `/geo-score/analyze/text` 已计费、写 run（F5） |

### 6.2 目标

在生成后清单中给出**可操作、可解释**的 AI 可读结构提示，并补齐 F3 缺失的两项；清单内可一键做 Citability 评估。所有项只是规则检测，**不承诺**任何引用概率或提升百分比，也不与 Citability 分数合并。

### 6.3 新增 / 修改清单项

| id | 名称 | 规则（前端纯函数，`usePostGenerateSignals.ts`） | 状态 |
|----|------|-----|------|
| `first-sentence-direct` | 首句直接回答 | 正文首句（按 。！？ 切）长度 10–120，**不以**「这/它/此/该/其/上述/如上」开头，且含定义/判断动词之一 | pass/fail |
| `fact-blocks` | 事实块（数据+来源同段） | 至少 1 个段落同时满足数字单位正则与来源正则（复用 139/153 的正则） | pass/fail，显示命中段数 |
| `self-contained-paras` | 段落自包含 | 以指代词开头的段落占比 ≤ 20%（⚠️ 阈值实施前用 10 篇生成样本确认） | pass/warn |
| `quotable-sentences` | 可摘句 | 存在 ≥2 个长度 15–80 且含数字或定义动词的句子 | pass/fail |
| `citability-score` | 已做可引用性评估 | 按 `content_hash` 查 `GET /geo-score/history?content_hash=` 是否有 run（G0-11 提供） | done/todo |
| `eeat` | 已做 E-E-A-T 检查 | 按 `content_hash` 查 E-E-A-T 清单（`geo_eeat_checklists.content_hash` 列已存在，`db_models.py:920`；需给 `GET /geo/eeat/checklists` 加 `content_hash` 过滤参数） | done/todo |
| `answer-block`（改） | 开头有直接回答段 | 保持，但说明文案指向 `first-sentence-direct` 更严格 | — |

`content_hash`（N13）：统一为 F5 算法 `sha256(' '.join(content.split()))`——把 `eeat_checklist_service.compute_content_hash` 改为调用 F5 的同一函数（或抽到 `backend/utils/content_hash.py` 两处共用）；已有 E-E-A-T 行的旧 hash 由迁移或读时兼容处理（⚠️ 实施前统计现有行数，择一：数据迁移重算 / 查询时同时匹配新旧两种 hash）。前端用 Web Crypto 实现同一规则，写跨端固定样例测试。

### 6.4 UI

- 清单新增分组标题「AI 可读结构（规则提示）」，包含 4 个新规则项；每项可展开「为什么 / 怎么改」固定文案（不调用模型）。
- 「可引用性评估」项右侧按钮 **[立即评估]**（显示「消耗 1 次评分额度」）→ 调 `/geo-score/analyze/text`（`label` = 标题）→ 在清单内显示迷你结果：总分 + 5 维度分 + 「查看详情」深链 `/geo/citability?run_id=`。分数只在该卡显示，**不**汇入清单完成度。
- 不出现「预计提升」「被引用概率」字样。

### 6.5 API

无新后端接口。依赖：
- `GET /api/v1/geo-score/history?content_hash=…&limit=1`（迭代 0 G0-11 新增）
- `POST /api/v1/geo-score/analyze/text`（已有；429 / 503 处理按 F6 统一错误体在前端 toast）
- `GET /api/v1/geo/eeat/checklists?content_hash=…&limit=1`：在 F11 分支给 `geo_eeat.py:149` 列表接口加可选过滤参数（服务层 `list_checklists` 同步加参数），用户隔离不变

### 6.6 数据模型 / 迁移

无表结构迁移。hash 统一若选择「数据迁移重算」→ 新增仅数据迁移 `recompute_eeat_content_hash_v1`（downgrade 为 no-op 并在说明中注明）；若选择「读时兼容」则无迁移。

### 6.7 实现要点

1. 新检测函数全部为纯函数并导出，便于 vitest。
2. 分段：按 `\n\n` 与 `<p>` 切；首句取正文首段首句（跳过 H1）。
3. 事实块只做「同段共现」判断，不验证来源真伪（文案注明）。
4. 评估按钮点击才调用，**不**自动调用（避免静默扣费）。

### 6.8 测试

- [ ] 每个新规则 ≥2 正例 + ≥2 反例（中文）
- [ ] `content_hash` 前后端一致性（固定样例 → 固定 hash）
- [ ] `citability-score` 项：history 有 run → done；无 → todo；接口 404/错误 → todo 且不报错
- [ ] 立即评估：成功渲染迷你卡；429 toast；不自动触发（挂载时 0 次调用）
- [ ] 快照中无「提升」「概率」字样
- [ ] `geo_eeat` 列表 content_hash 过滤 + 用户隔离后端测试
- [ ] 同一正文（含多余空白）在 F5 与 F1 计算出的 hash 相同（N13 回归测试）

### 6.9 验收标准

- [ ] 清单总项 = 原 10 + 新 4 + citability-score + eeat = 16，显示正确
- [ ] F1/F5 hash 算法统一
- [ ] 一键评估可用且显式提示消耗额度
- [ ] 分数不混入清单完成度 / 其他分数
- [ ] 无虚假承诺文案

### 6.10 Out of scope

生成提示词自动改写（按清单自动重写正文）；在生成前强制结构模板；新的评分维度。

### 6.11 依赖

迭代 0 G0-11（history 路由 + content_hash）；F3、F5、F1。

### 6.12 风险

| 风险 | 缓解 |
|------|------|
| 中文句切分误差 | 规则保守 + 测试样例 |
| 清单项过多 | 新项折叠在「AI 可读结构」分组 |
| hash 不一致导致 done 永远不亮 | 跨端一致性测试 |

---

## 7. F12 · AI 爬虫可达性 + `llms.txt` 提示（P2）

> 映射：技术 SEO 模块（`/api/v1/technical-seo/*`）；竞品周报 P2 项。只做「单站配置检查 + 草稿」，**不做**爬虫访问日志 / 抓取次数统计。

### 7.1 现状（代码实证）

| 位置 | 事实 |
|------|------|
| `backend/services/technical_seo_service.py:438-468` | 仅解析 `<meta name="robots">` |
| `backend/services/website_audit_service.py:66-80` | 读取 robots.txt 仅为找 sitemap |
| `backend/routers/technical_seo.py:110,158,206` | `/analyze`（计费）、`/analyze-batch`（计费）、`/check-url` |
| `frontend/src/views/TechnicalSEO/TechnicalSEO.vue`、`api/modules/technicalSeo.ts` | 技术 SEO 页 |
| 全仓 | 无 `llms.txt`、无 AI UA 判定（N9） |

### 7.2 目标

告诉用户：站点 robots.txt 对常见 AI 爬虫 UA 是允许 / 禁止 / 未提及；站点是否提供 `/llms.txt`；若没有，给出基于 sitemap 的可复制草稿。结论只陈述配置事实，**不**推断「因此会/不会被引用」。

### 7.3 用户流程

技术 SEO 页 → 新卡片「AI 爬虫可达性」→ 输入域名（或沿用当前分析 URL）→ 检查（计 `QuotaFeature.TECHNICAL_SEO` 1 次）→ 表格结果 + `llms.txt` 状态 → 若无则「生成草稿」→ 复制。

### 7.4 UI

```
AI 爬虫可达性   robots.txt：已找到（200）   llms.txt：未找到（404）
| 爬虫 UA          | 所属（公开文档）     | 根路径 / | 结论   |
| GPTBot           | OpenAI              | 禁止     | Disallow: / |
| ClaudeBot        | Anthropic           | 允许     | 未提及，按 * 规则 |
| PerplexityBot    | Perplexity          | 允许     | …      |
| Google-Extended  | Google（训练控制）  | …        | …      |
| CCBot            | Common Crawl        | …        | …      |
| Bytespider       | 字节跳动            | …        | …      |
说明：这里只反映 robots.txt 配置；爬虫是否遵守、是否引用内容，本工具无法得知。
[生成 llms.txt 草稿]
```

### 7.5 API

**`POST /api/v1/technical-seo/ai-crawler-access`（新）** — `require_quota(QuotaFeature.TECHNICAL_SEO, amount=1)`
```json
{ "url": "https://example.com" }
```
响应：
```json
{
  "success": true,
  "data": {
    "origin": "https://example.com",
    "robots_txt": { "status": 200, "found": true, "fetched_url": "https://example.com/robots.txt" },
    "agents": [
      { "token": "GPTBot", "vendor": "OpenAI", "allowed_root": false, "matched_rule": "Disallow: /", "matched_group": "GPTBot" },
      { "token": "ClaudeBot", "vendor": "Anthropic", "allowed_root": true, "matched_rule": null, "matched_group": "*" }
    ],
    "llms_txt": { "status": 404, "found": false, "fetched_url": "https://example.com/llms.txt" },
    "ua_list_version": "2026-10",
    "disclaimer": "仅反映 robots.txt 配置，不代表爬虫实际行为或 AI 引用情况"
  }
}
```
**`POST /api/v1/technical-seo/llms-txt/draft`（新，不计费，不抓全文）**
```json
{ "url": "https://example.com", "site_name": "Example", "summary": "一句话介绍", "max_links": 30 }
```
响应 `{ "draft": "# Example\n\n> 一句话介绍\n\n## Pages\n- [标题](https://example.com/a)\n…", "source": "sitemap", "links_used": 18 }`；sitemap 取不到 → `source: "none"`，只输出标题与摘要骨架。标题取自 sitemap 中的 URL 路径（不抓取页面，避免成本）；⚠️ 实施前确认 llms.txt 格式约定（llmstxt.org 提案）并在文案中称为「社区提案格式」。

错误码：422（URL 非法 / 非 http(s)）、429、502 `ROBOTS_FETCH_FAILED`（网络错误；refund；robots 404 **不是**错误——按标准视为全允许，并在结果中 `found:false`）。

### 7.6 数据模型 / 迁移

无。

### 7.7 实现要点

1. 新文件 `backend/services/ai_crawler_access.py`：UA 常量表（token + vendor + 文档来源 URL 注释；⚠️ 实施前逐个核对各厂商官方文档的 token 拼写，写入 `ua_list_version`）；用标准库 `urllib.robotparser.RobotFileParser.parse(lines)` 判定 `can_fetch(token, origin + "/")`；另写小函数找出命中的 group / 规则用于展示。
2. 抓取复用现有 httpx 客户端风格与超时；只抓 robots.txt、llms.txt、sitemap 三个 URL。
3. SSRF 防护：拒绝内网 / 本地地址（⚠️ 实施前 `rg -n "private|is_private|ssrf" backend` 看是否已有工具函数，有则复用）。
4. 前端在 `TechnicalSEO.vue` 加卡片组件 `AiCrawlerAccessCard.vue`，不改其他卡片。

### 7.8 测试

- [ ] robots 样例：全禁止、只禁 GPTBot、`*` 禁止但 ClaudeBot 显式允许、空文件、404 → 各 token 结论断言
- [ ] llms.txt 200 / 404
- [ ] 草稿：sitemap 有 / 无；`max_links` 截断；输出 Markdown 快照
- [ ] 超额 429；网络错误 502 + refund
- [ ] SSRF：`http://127.0.0.1`、`http://10.0.0.1` → 422
- [ ] 前端卡片渲染与免责声明

### 7.9 验收标准

- [ ] 6 个及以上 UA 结论正确（测试覆盖）
- [ ] llms.txt 状态与草稿可用
- [ ] 无抓取次数、访问量等编造指标；免责声明可见

### 7.10 Out of scope

服务器日志分析 / 爬虫访问统计；自动修改用户站点 robots.txt；llms-full.txt 全文生成。

### 7.11 依赖

迭代 0（配额、路由注册）。与 F8–F11 无代码依赖，可并行，但按堆叠分支规则放最后。

### 7.12 风险

| 风险 | 缓解 |
|------|------|
| UA token 过时 / 拼写错 | 常量表带版本与来源；实施前核对 |
| robotparser 与各爬虫实际解析差异 | 文案声明「按标准解析」 |
| SSRF | 地址校验 + 测试 |

---

## 8. 全局约束（所有 Feature 与迭代 0 均适用）

1. **不读取、不修改、不提交 `.env`**；配置只读环境变量 / 已有 settings；需要新键时只改 `.env.example`（仅键名 + 注释）。
2. **不造数据 / 不造指标**：不写死示例数字冒充结果；不显示「预计提升 x%」、流量预估、搜索量 / CPC（无真实来源时）。空结果就显示空态。
3. **不伪造引用监测**：「网页检索观察」不得称为「AI 引用」；不做官方多模型引用仪表盘；`supports_citation_check` 保持 `false`；人工验证只记录用户提供的证据。
4. **知乎只采集**：不做知乎发布；发布渠道仅 wechat / weibo / xiaohongshu / toutiao；不做 40+ 平台分发。
5. **分数不混合**：Citability 分、E-E-A-T 清单、GEO 站点审计分、清单完成度各自展示，不相加、不加权合成新分数。
6. **不做无关重构**：只改本文件列出的文件与必要的注册 / 导出；不改格式化风格、不批量重命名、不升级依赖（G0-4 若需加 `google-auth` 到 requirements 须先经用户同意）。
7. **测试必须用 `backend/venv`**：`/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest`；前端 `npm run typecheck`、`npm run test`（vitest）。
8. **所有新计费端点**：F6 统一 429 错误体；上游失败 refund；配额主体只来自鉴权（G0-1）。
9. **新迁移**：单 head；upgrade/downgrade 往返测试；不改已存在迁移文件。
10. **标注 ⚠️ 的项**：实施前在代码里确认，确认结果写进该 Feature 的提交说明；确认结果与本文冲突时停下来报告，而不是自行改设计。
11. **不 push、不 merge、不删分支**（除非用户明确授权）。

## 9. 排期 / 顺序

| 顺序 | 项 | 优先级 | 分支（堆叠） | 预估 | 前置 |
|------|----|--------|--------------|------|------|
| 0 | 迭代 0 收尾门槛（G0-1…G0-12） | P0 阻断 | `fix/iter0-gate`（基于 `feat/f7-smoke-e2e`） | 1.5–2 人日 | — |
| 0.5 | 用户决定合入 develop（G0-9） | — | — | 用户操作 | 迭代 0 验收 |
| 1 | F8 引用观察诚实化 + Playbook | P0 | `feat/f8-citation-playbook` | 2–3 人日 | 迭代 0 |
| 2 | F9 GEO 审计证据化 | P1 | `feat/f9-geo-audit-evidence` | 1.5–2 人日 | F8（同改 GEOSiteAudit.vue） |
| 3 | F10 问题簇 Fan-out | P1 | `feat/f10-question-fanout` | 2 人日 | 迭代 0、F2 |
| 4 | F11 AI 可读结构提示 | P1 | `feat/f11-ai-structure-hints` | 1.5–2 人日 | G0-11 |
| 5 | F12 AI 爬虫 + llms.txt | P2 | `feat/f12-ai-crawler-llms-txt` | 1–1.5 人日 | 迭代 0 |

- 堆叠基点：若用户已把 F1–F7 + 迭代 0 合入 `develop`，则 F8 基于 `develop`；否则基于 `fix/iter0-gate`。
- **不要**复用 `feat/f8-prod-acceptance` 这个名字。
- 预估为粗略量级，仅供排期参考，不是承诺。

## 10. 迭代 2 明确不做

官方多模型引用仪表盘；Surfer MCP 全链路；知乎一键发布；40+ 平台分发；协作持久化（当前 503）；真实 SSE（当前 snapshot_polling）；线上部署；审计结果持久化；搜索量 / CPC 数据。

## 附录 A · 关键文件索引（基线 `ad0d4540`）

| 用途 | 路径 |
|------|------|
| 配额依赖 | `backend/middleware/quota_middleware.py`（147-148 G0-1） |
| 配额引擎 | `backend/services/quota_engine.py` |
| 可选路由注册 | `backend/main.py:755-775` |
| Citability 路由 / 历史 | `backend/routers/geo_score.py`、`backend/services/citability_history_service.py` |
| 引用追踪 | `backend/routers/citation_tracker.py`、`backend/services/citation_tracker_service.py`、`frontend/src/views/GEO/CitationTracker.vue` |
| 模拟引用检测（下线） | `backend/routers/geo_audit.py:185-216`、`backend/services/ai_citation_detector.py` |
| GEO 站点审计 | `backend/routers/geo_audit.py:70-107`、`backend/services/website_geo_audit_service.py`、`backend/services/geo_analyzer.py`、`frontend/src/views/GEOSiteAudit/GEOSiteAudit.vue` |
| 网站审计深链 | `backend/services/website_audit_service.py:431-523` |
| 关键词 / 问题 | `backend/services/keyword_research_service.py`、`backend/routers/keyword_research.py`、`frontend/src/views/SEO/Keywords.vue` |
| Brief | `backend/routers/geo_brief.py`、`backend/services/geo_brief_service.py`、`frontend/src/views/SEO/Briefs.vue` |
| 发布前清单 | `frontend/src/composables/usePostGenerateSignals.ts`、`frontend/src/components/PostGenerateChecklist.vue`、`frontend/src/views/CreationCenter/components/AIGenerationTab.vue` |
| 技术 SEO | `backend/routers/technical_seo.py`、`backend/services/technical_seo_service.py`、`frontend/src/views/TechnicalSEO/TechnicalSEO.vue` |
| 模型 | `backend/models/db_models.py:336-373`（CitationTrack / CitationHistory） |
| 冒烟 | `backend/tests/smoke/test_smoke_core.py`、`docs/testing/smoke-checklist.md` |
