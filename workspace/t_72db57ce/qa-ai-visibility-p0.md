# QA 独立验收报告 · AI Visibility 追踪 P0（Q-01 §6 12 条逐条 + Q-02 回归）

> 任务卡：`t_72db57ce`（AI-VIS-Q01/Q02）｜执行人：qa（瑾瑜）｜日期：2026-11-14
> 验收对象：**develop 分支合入结果**＝`0171aa458bfd6876e1321ea9d65a247a540791f1`（三端实测一致，2026-11-14 02:42 取数）
> 复审时刻：2026-11-14 05:34 实测三端 develop = `1cb382c877e8c1cece1796efb2633b61d71e46d5`（含 BUG-AIVIS-01 修复 `70bbf8c8`、BUG-AIVIS-02 修复 `3eddf12c`、Lighthouse CI 无关改动 ×2）；修复回归见「复核后最终结论」
> 取数时刻：2026-11-14 02:42–05:35（+0800），各条实测时刻见原文
> 依据：需求 `docs/design/ai-visibility-feature-requirements-2026-11-13.md` §6（12 条逐条对照）、§3.1–3.4、§4；林辰交接卡 `handoff/from-linchen/ai-visibility-p0-20261113.md`；后端交接 `workspace/t_15dd06e4/backend-ai-visibility-p0.md`；前端交接 `workspace/t_2e62c1d0/frontend-ai-visibility-p0.md`

---

## 0. 前置确认：develop tip 三端对齐（任务前置判据）

| 项 | 实测 sha | 取数时刻 | 途径 |
|---|---|---|---|
| 本地 develop | `0171aa458bfd6876e1321ea9d65a247a540791f1` | 02:42:38 +0800 | `git rev-parse develop` |
| Gitee develop | `0171aa458bfd6876e1321ea9d65a247a540791f1` | 02:42:38 +0800 | `git ls-remote origin refs/heads/develop` |
| GitHub develop | `0171aa458bfd6876e1321ea9d65a247a540791f1` | 02:42:38 +0800 | `git ls-remote githubssh refs/heads/develop` |

```
$ git log --oneline -3 develop
0171aa45 docs: AI-VIS-P0 合流实测数据（三端 sha/测试总数/迁移/release 状态，供 QA 与回执卡引用）
187ed526 docs: AI-VIS-P0 合流批次落档 —— 前端交接/API 实测契约/设计稿/派单拆单记录
95cf8d0f feat: AI 可见度追踪 P0 前端（F-08 配置页 + F-09 结果/趋势页）
```

**结论：本轮改动已合入 develop，三端一致；验收对象＝ develop @ 0171aa45。** 测试执行于独立 worktree `/tmp/qa-ai-vis-wt-72db57ce`（detached @ 0171aa45，git 树与 develop 完全一致），后端解释器用主仓 venv（`env -u PYTHONPATH -u VIRTUAL_ENV`，避免 Hermes 注入 site-packages 污染；conftest 守卫要求 worktree，主仓直跑会 fail-fast）。

---

## Q-01 · §6 P0 12 条逐条验收

> 每条给出：结论 / 实测命令 / 真实输出片段 / 证据来源。核心探针：`workspace/t_72db57ce/probe_aivis_p0.py`（23 项断言，自建夹具，不 import 后端测试代码）。

### 第 1 条 — 创建后 GET 返回 configured/prompts/engines ✅ 通过

**实测命令**（探针，2026-11-14 02:50）：
```
env -u PYTHONPATH -u VIRTUAL_ENV <venv>/bin/python workspace/t_72db57ce/probe_aivis_p0.py
```
**真实输出片段**：
```
[PASS] 第1条 POST 创建成功 + configured=true — configured=True
[PASS] 第1条 engines 默认 [own_model_api] — engines=['own_model_api']
[PASS] 第1条 prompts[] 含 topic/branded — prompts=[('General', False), ('General', False)]
[PASS] 第1条 brands[] 回读品牌身份 — brands=[{'name': '探针品牌', 'domain': 'brand.com', ...}]
```
**证据**：探针 4 断言 + 后端用例 `test_f01_create_and_get_tracker`（13 passed 内）+ 浏览器 `GET /geo/ai-visibility` 详情（见第 9 条）。configured=true（有 active prompt 且 engines 非空）、prompts 默认 topic=General 且含 branded 布尔、engines 默认 `["own_model_api"]` 均成立。

### 第 2 条 — 同 campaign 同名 tracker → 409 ✅ 通过

**实测命令/输出**：
```
[PASS] 第2条 同 campaign 同名 → 409 — status=409 error_code=GEO_AI_TRACKER_CONFLICT
```
**证据**：探针 + `test_f01_duplicate_name_conflict`。唯一约束 `(user_id, campaign_id, name)` 生效，错误码 `GEO_AI_TRACKER_CONFLICT`。

### 第 3 条 — PATCH enabled=false 后不被 worker 领取 ✅ 通过

**实测命令/输出**：
```
[PASS] 第3条 PATCH enabled=false 落库 — enabled=False
[PASS] 第3条 enabled=false 到期不被 claim_due_tracker 领取 — claimed=None
[PASS] 第3条【对照】enabled=true + 到期可领取（判别力） — claimed_id=1
```
**证据**：探针用 `GeoAIVisibilityRepository.claim_due_tracker`（真实 repo 代码）实测：`enabled=false AND next_run_at<=now` 不被领取；反向对照 enabled=true 可领取（证明领取机制活着、判据非恒真）。worker 代码确认：`geo_ai_visibility_worker.py claim_due_tracker` 过滤 `enabled==True AND next_run_at<=now`（后端交接 §0 声明）。用例 `test_f07_enabled_false_not_claimed` 亦绿。

### 第 4 条 — ad_hoc run 被执行 + brands 布尔非 null ✅ 通过

**实测命令/输出**（探针走真实服务代码路径：`GEOSamplingService.claim_run` + `GeoAIVisibilityService.process_ai_visibility_run`，adapter 仅替身模型调用）：
```
[PASS] 第4条 ad_hoc run 被 worker 分支执行(claim+process 真实路径) — run status queued → succeeded
[PASS] 第4条 每行 brands[].mentioned/cited 为布尔非 null — rows=2 null_mentioned_or_cited=0 booleans=True
[PASS] 第4条【判据有效性】False 响应输出 False 而非 null/True — 存在 mentioned=False 的输出行
```
**worker 真实分支确认**（`geo_sampling_worker.py` L79-88）：
```python
# AI 可见度追踪分支（架构方案 §4.3）：config_snapshot.ai_visibility 标记的 run
snapshot = run.config_snapshot or {}
if snapshot.get("ai_visibility"):
    from backend.services.geo_ai_visibility_service import GeoAIVisibilityService
    ai_service.process_ai_visibility_run(service, run)
```
**证据**：worker 分支真实存在；F-02 解析接通（`GEOAISearchAdapter` 提示词模式）回填 `brand_mentioned/has_parseable_citation`（parser_version=ai-visibility-v1）。探针注入 True/False 两态响应均输出布尔。`test_f02_f03_manual_run_and_boolean_brands` 绿。
**判据有效性**：非恒真——若解析未接通（L171-175 旧行为恒 None），探针第一段 `null_mentioned_or_cited=0` 必红；且显式断言存在 False 输出（区分 True/False）。

### 第 5 条 — answer_status ∈ {answered,no_answer}；无答案不计未提及 ✅ 通过

**实测命令/输出**：
```
[PASS] 第5条 answer_status ∈ {answered, no_answer} — statuses={'answered'}
[PASS] 第5条 no_answer 只计 coverage（不缺席计数） — coverage={'expected':2,'completed':2,'no_answer':0,'failed':0,'pending':0}
[PASS] 第5条 summaries 只按 answered 计数 — summaries=[{... 'answers': 2, 'mentions': 1, ...}]
```
**证据**：探针 + `test_f04_results_filters`（构造 1 answered + 1 no_answer，statuses={answered,no_answer}，`no_answer` 计入 coverage 的 no_answer 字段而非「未提及」）。趋势侧证实同一纪律：`_trend_period`（service L1048-1062）只把 answered 计入 cell tally，no_answer/failed 只累加 coverage（§3.4 失败纪律落地）。

### 第 6 条 — sources 非空 + ownership 归类 ✅ 通过

**实测命令/输出**：
```
[PASS] 第6条 sources 行 url/domain/position/ownership 非空 — rows=[('brand.com','own',1),('example.com','other',2)]
[PASS] 第6条 ownership 归类 own/competitor/other — by_domain={'brand.com':'own','example.com':'other'}
```
**证据**：探针（own=brand.com、competitor=competitor.com、other=example.com 三态归类）+ `test_f05_sources_and_answer`（断言 by_domain["competitor.com"]["ownership"]=="competitor" 与 title/position 值）。非 URL 字符串（"维基百科"）被丢弃（探针 rows=2 含丢弃验证）。title 模型自报对象时非空（"品牌官方文档"）；纯字符串 URL 的 title 允许 null（后端交接 §7 降级项，列 nullable）。

### 第 7 条 — 单期趋势 no_previous + change=null ✅ 通过

**实测命令/输出**（探针）：
```
[PASS] 第7条 单期 → comparison=no_previous 且 change=null — comparison=no_previous mentions.change=None
```
**前端侧实测**（浏览器 /geo/ai-visibility/1，2026-11-14 03:5x）：趋势区显示「**暂无上一期数据，趋势对比尚未形成**」+「提及率变化 —」「引用率变化 —」（change=null 前端渲染为 —，不编造数字）。`test_f06_trend_no_previous` 绿。

### 第 8 条 — 夹具 10/8（80%<90%）→ incomplete + change=null ✅ 通过（含变异鉴别力）

**实测命令/输出**（探针自建 10 题 frozen 集 + DB 构造两期 run：上期 10/10、本期 10/8）：
```
[PASS] 第8条 夹具 10/8（80%<90%）→ comparison=incomplete
[PASS] 第8条 incomplete 时 change=null（不编造变化）
[PASS] 第8条 coverage 实值 expected=10 answered=8 — coverage={'expected': 10, 'answered': 8, ...}
```
**变异鉴别力（0.9 → 0.5）**：
| 状态 | MIN_COVERAGE | 10/8 夹具结果 | 结论 |
|---|---|---|---|
| original | 0.9 | `comparison=incomplete, change=null`（绿） | 门禁生效 |
| mutated（仅改阈值） | 0.5 | trend 500 `KeyError: 'matched_cells'`（红） | 变异让判据转红（走进死代码 comparable 分支） |
| mutated + 临时修补 L962 | 0.5 | `comparison=comparable`（80%≥50% 过门禁，红） | 纯门禁失效即转红，与缺陷无关 |

**变异是否落地：mutated != original = true（取值 0.9 → 0.5，行为 incomplete → comparable/500）。** 门禁 0.9 是第 8 条判据的真实拦截点。变异在 worktree 副本实施，已 `git checkout` 还原，`git diff` 确认干净（见缺陷节联动发现 BUG-AIVIS-01）。

### 第 9 条 — 前端配置页：新建/选问题集/启用暂停 + PATCH 回读一致 ✅ 通过（BUG-AIVIS-02 修复后回归通过）

**浏览器实测（开发环境：后端 8488 + 前端 dev 8455，demo2026 / Demo123456）**：
- 配置页 `/geo/ai-visibility` 加载 ✅，空态文案正确，新建抽屉表单完整（名称/Campaign/品牌档案/问题集/引擎 自有模型 API P0 唯一/周期 三选/创建后立即启用）
- 列表渲染 ✅：
```
名称: QA端到端追踪器2363e5 | Campaign: QA端到端活动17787f | 引擎: 自有模型 API | 周期: 每周
状态: 启用中 | 最近运行: 11-13 19:58 | 操作: 查看结果/运行一次/编辑 | 共 1 个追踪器
```
- **启停开关实测**：点击 →「启用中」→「已暂停」→ 再点 →「启用中」，每次 PATCH 落库 + 列表回读一致 + 操作提示「已暂停/已启用」
- **API 独立回读确认**（`GET /api/v1/geo-promotion/ai-trackers/1`）：`enabled=True`（与 UI 最终状态一致）、`engines=['own_model_api']`、`recent_runs=[{id:1, status:'succeeded', trigger:'manual', expected:2, completed:2}]`

**验收时的阻断与修复（BUG-AIVIS-02）**：
- 初测（0171aa45）：单 campaign（campaigns.length===1）自动选中不加载问题集，显示「当前 Campaign 下暂无已冻结的问题集」→ UI 新建路径被阻断 → 判定「部分通过」并开 bug 卡 t_257a574f
- 修复（`3eddf12c`，2026-11-14 04:1x 合入 develop）后**浏览器回归通过**：
  1. 新建抽屉问题集区域不再显示「暂无已冻结的问题集」（missing=False）
  2. 问题集下拉出现「**QA端到端问题集17787f（已冻结）**」选项
  3. 全流程创建成功：选择问题集 → 填名称「QA修复复测追踪器」→ 创建 → 列表新增该 tracker（状态启用中）+ 弹窗「追踪器已创建」
  4. API 落库确认：`total=2`，新 tracker `{id:2, name:"QA修复复测追踪器", enabled:True, engines:["own_model_api"], interval:"weekly", campaign:2}`
- 修复卡还修正了本报告初判的一个误判：**「多 campaign 手动选择路径正常」不成立**——修复前 `onCampaignChange` 同样不 emit `campaign-change`，多 campaign 用户手动切换后问题集同样不加载；本次修复将自动选中与手动重选两条路径一并打通（前者为本 bug 主诉，后者为隐性断点，属改善非回归）
- 前端专项测试：`AIVisibilityTracker/Results/CopyRules/TrendChart` 4 个 spec＝**40 passed**（36 基线 + 修复新增 4 条），全量 `npm run test` 复跑＝**320 passed | 3 skipped**（基线 316 → +4）

### 第 10 条 — 前端结果/趋势页 + 答案回看 ✅ 通过

**浏览器实测**（/geo/ai-visibility/1）：
- Run 选择器：`运行 #1 │ 已完成(手动) │ 11-13 19:58 │ 完成 2/2` + 横幅「运行 #1 已于 11-13 19:58 完成」
- 覆盖进度：`100% · 已答 2 / 期望 2 · 无答案 0 · 失败 0`
- 品牌概要：`QA端到端品牌17787f 自有 · 答案 2 · 被提及 1 · 被引用 1 · 均位 暂无`
- 行级结果 × 2：`什么品牌最适合内容营销？ General 自有模型 API completed 有回答 → QA端到端品牌17787f · 被提及 · 被引用(1) [查看答案]`；`…如何提升品牌在线可见度？ … 本期未提及`
- 来源面板：`brand.com/docs 品牌官方文档 brand.com 位次1 自有` / `example.com/report 行业报告 example.com 位次2 其他`
- 趋势图：`暂无上一期数据` + `提及率变化 —/引用率变化 —` + `空心点 = 完成率低于 90% 门禁` + 底部口径说明（cell 均权、品牌型不计、失败/无答案计覆盖率）
- **答案回看抽屉**：answer_text 全文 + **「首次提及」高亮角标**（mark 包裹品牌名，spans=[{start:0,end:13}]）+ 来源（2）+ 下载原始证据入口
- **first_mention_offset 实值**：`GET .../answers/1` → `brand_mentions_spans:[{"start":0,"end":13}]`；`GET .../results` 行 1 → `first_mention_offset=0`（命中），行 2（未提及）→ `null`（合理）
- ⚠️ 注：首测时 answers 显示「已判定品牌被提及，但未定位到命中位置（spans 缺失）」——经排查为**测试数据本身 answer_text 未含完整品牌名**（canonical_name=「QA端到端品牌17787f」vs 文本仅「QA端到端品牌」）导致匹配失败；修正数据后 spans=0..13 正常定位。**非产品缺陷**，属前端诚实降级展示（缺位时明确提示而非伪造 offset）。

### 第 11 条 — 无红线文案；observe 仅存在于 Citation 观察区 ✅ 通过

**实测**：
1. 后端接口响应扫描：`test_redline_no_forbidden_phrases_in_responses`（5 个端点响应逐词扫描，13 passed 内）绿
2. 前端页面渲染文案：`aiVisibilityCopyRules.spec.ts`（14 用例，逐词扫描 4 页面组件渲染文本，用字符串拼接构造禁词避免误伤测试文件）绿
3. **全仓代码级 grep**（develop @ 0171aa45）：
```
前端 8 个 AI Visibility 页面/组件/API 文件 grep "appearance rate|mention rate|已被 AI 引用|已被ai引用" → 0 命中
后端 geo_ai_visibility 相关 6 文件 → 仅 2 处 docstring 说明文字（脚本内「不出现 … 等效表述」），非接口输出
前端 AI Visibility 页面 grep "observe|观察|网页检索|matched_by" → 0 命中
CitationTracker.vue（对照）→ 含「网页检索（Jina Reader）观察你的内容是否被 AI 引用」等 observe 区文案 ✅（红线允许位置）
```
4. 浏览器实测页面文案：使用「被提及 / 被引用 / 本期未提及 / 自有 / 其他 / 提及率 / 引用率」白名单表述，无「已被 AI 引用」类绿灯文案。
**判据有效性**：copy-rules 测试用拼接构造禁词（非机械 grep 误伤），页面若真出现禁词必红；后端 test_redline 对 `'"observed"'` 也有断言（observe 数据不进入新端点）。

### 第 12 条 — 未登录 401；跨用户 404 ✅ 通过

**实测命令/输出**（探针走真实鉴权路径）：
```
[PASS] 第12条 未登录访问 → 401（真实鉴权路径） — status=401
[PASS] 第12条 跨用户 GET/POST/trend → 404 — GET=404 POST=404 trend=404
```
**判据有效性**：401 用例显式清除 `get_current_user` override，走 `backend.main` 真实 HTTPBearer 路径（无 token → 401）；若路由未挂鉴权则返回 200，判据必红。跨用户 404 覆盖 GET 详情/POST runs/GET trend 三端点。`test_auth_401_without_token` / `test_cross_user_404` 绿。真实服务验证：`curl http://127.0.0.1:8488/api/v1/geo-promotion/ai-trackers`（无 token）→ **401**。

---

## Q-02 · 回归

### 测试文件与总数（worktree @ 0171aa45 + 主仓 venv，`env -u PYTHONPATH -u VIRTUAL_ENV`）

| 范围 | 实测命令 | 结果 | 与交接比对 |
|---|---|---|---|
| AI Visibility 新端点 | `pytest -q tests/api/test_ai_visibility_api.py` | **13 passed**（4.06s，与 citation 文件同跑） | 后端交接 §5「13 passed」✅ |
| citation observe（实际文件名 `test_citation_observation.py`） | 同上批 | **9 passed** | — |
| citation verify | 同上批 | **8 passed** | — |
| geo 采样相关（workers/sampling_persistence/metrics/manual_import/monitoring + ai_visibility_api） | `pytest -q tests/services/test_geo_workers.py tests/services/test_geo_sampling_persistence.py tests/services/test_geo_metrics.py tests/api/test_geo_manual_import.py tests/services/test_geo_monitoring_service.py tests/api/test_ai_visibility_api.py` | **43 passed**（4.87s） | — |
| **后端全量** | `pytest -q`（backend/tests，独立 worktree @ 0171aa45） | **1454 passed, 6 skipped, 2 xfailed, 0 failed（64.55s, 4 warnings）** | 交接「1454 passed, 6 skipped, 2 xfailed, 0 failed」**完全一致** ✅；父任务 t_722588bf 实测 1454 passed 一致 ✅ |
| **后端全量（修复后）** | `pytest -q`（worktree @ 3eddf12c = 含 BUG-AIVIS-01/02 修复） | **1456 passed, 6 skipped, 2 xfailed, 0 failed（63.64s, 4 warnings）** | 比基线 +2（70bbf8c8 新增 comparable/scope_changed 用例），0 failed 无回归 ✅ |
| 前端 vitest 全量 | `npm run test -- --run` | **30 files passed / 316 passed / 3 skipped（319）**（5.29s） | 前端交接「30 files / 316 passed / 3 skipped」✅ |
| 前端 vitest 全量（修复后） | `npm run test -- --run`（前端卡 t_257a574f 实测） | **30 files / 320 passed / 3 skipped** | 基线 316 → +4（BUG-AIVIS-02 新增用例）✅ |
| 前端 AI Visibility 专项 | `npx vitest run aiVisibilityCopyRules.spec.ts AIVisibilityTracker.spec.ts AIVisibilityResults.spec.ts AITrendChart.spec.ts` | **36 passed**（14+8+8+6） | 前端交接「新增测试 36 条」✅ |
| 前端 typecheck | `npm run typecheck` | **vue-tsc --noEmit exit 0** | 交接「exit 0」✅ |
| Alembic | `DATABASE_TYPE=sqlite SQLITE_DATABASE_PATH=/tmp/... alembic heads` + `upgrade head` | **单头 `geo_ai_visibility_p0_v1`；空库 upgrade EXIT 0；current=（head）** | 父任务「单头 geo_ai_visibility_p0_v1 + EXIT 0」✅ |

**总数比对结论：后端 1454 / 前端 316 与两端交接文档及父任务合流实测数据完全一致，无新增未收集用例。**

### 回归子集明细
```
tests/api/test_ai_visibility_api.py .............   [13] PASS
tests/api/test_citation_observation.py .........    [9] PASS
tests/api/test_citation_verify_api.py ........      [8] PASS
→ 30 passed（2026-11-14 02:47，4.06s）
```

---

## 变异鉴别力专项（第 8 条 coverage 门禁）

- **变异对象**：`backend/services/geo_ai_visibility_service.py:44` `MIN_COVERAGE = 0.9` → `0.5`（worktree 副本，不碰主仓）
- **变异前后取值**：
  - original（0.9）：10 requested / 8 answered → `comparison=incomplete` + `change=null`（探针 PASS，绿）
  - mutated（0.5）：同一夹具 → 80% ≥ 50% 过门禁 → 走到 comparable 分支 → ① 未修补时 `KeyError: 'matched_cells'` → trend 500（红）；② 临时修补 L962 后 `comparison=comparable`（红，判据期望 incomplete）
- **变异是否落地：mutated != original = true**
- **结论**：0.9 门禁是第 8 条判据的真实拦截点；去掉后该条必转红。变异已还原，`git diff` 确认 worktree 干净（`MIN_COVERAGE=0.9`、L962 原始代码）。
- 联动发现：变异暴露 comparable 分支死代码缺陷 → **BUG-AIVIS-01**（见缺陷节）。

## 自查判据有效性专项（第 4/8/11/12 条）

| 判据 | 恒真风险 | 规避/验证 |
|---|---|---|
| 第 4 条「brands mentioned/cited 布尔非 null」 | 若夹具恒 True 或解析恒 None 则判据失真 | 探针注入 True **和 False** 两态，显式断言存在 `mentioned=False` 输出行（区分度）；且若走旧恒 None 路径 `null_mentioned_or_cited>0` 必红 |
| 第 8 条「incomplete + change=null」 | 若门禁未生效则判据不敏感 | 变异 0.9→0.5 判据转红（comparable / 500），证明门禁真实拦截 |
| 第 11 条「无禁词」 | 若扫描覆盖不到真实输出则恒真 | copy-rules 用例逐词扫描**渲染文本**并用拼接构造禁词（测试文件本身含拼接字符也不误伤）；双端代码 grep + 接口响应扫描 + 浏览器实测三角验证 |
| 第 12 条「401/404」 | 若路由未挂鉴权则判据失真 | 401 用例走真实 HTTPBearer 路径（显式清除 override）；无鉴权会返 200 而非 401 → 必红。跨用户 404 覆盖 3 端点 |

## 缺陷清单（另开 bug 卡，未修被测代码）

| Bug 卡 | 严重程度 | 摘要 | 证据 | 修复状态（2026-11-14 05:35 复核） |
|---|---|---|---|---|
| **t_94a29099（BUG-AIVIS-01）** | P1 | `GET .../trend` 在**两期 coverage 均 ≥ 90%**（正常场景）必然 500：`compute_trend` L962 引用不存在的 `current_period["matched_cells"]`（`_trend_period` 返回值无此 key）→ comparable 分支不可达（死代码），全量 1454 无用例覆盖 | 复现探针 `probe_comparable_repro.py`：`trend status=500 / Internal Server Error / KeyError: 'matched_cells'`；建议修复见卡内（`len(set(cell_rates)&set(...))==0`，已实测可行） | ✅ 已修复（`70bbf8c8` 合入 develop）：复现探针转 200，`comparison=comparable`、`change=0.0`、`matched_cells=10`；新增 comparable/scope_changed 用例（后端全量 1454→1456 全绿）；编排方另做双向变异验证有鉴别力（已还原） |
| **t_257a574f（BUG-AIVIS-02）** | P1 | 前端新建追踪器：`campaigns.length===1` 自动选中不 emit `campaign-change` → `loadQuestionSets` 不执行 → 问题集恒空「暂无已冻结的问题集」→ **单 campaign 用户无法通过 UI 创建 tracker（F-08 主流程阻断）**；（修复卡复核：多 campaign 手动重选同样不 emit，一并修复） | 浏览器复现 + 代码定位（`AITrackerDrawer.vue` L404-423 watch 分支缺失 emit；`AIVisibilityTracker.vue` L242 唯一触发点；onMounted 不加载问题集）；后端 API 同参数 curl 返回 frozen qset（非后端问题） | ✅ 已修复（`3eddf12c` 合入 develop）：浏览器回归通过（见第 9 条）——问题集下拉出现「（已冻结）」选项、UI 全流程创建成功、API 落库一致；新增 4 条 vitest（前端全量 316→320 全绿） |

## 环境与数据（可审计）

- 后端测试环境：`cd /tmp/qa-ai-vis-wt-72db57ce/backend && env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q`（conftest 守卫禁主仓直跑，worktree 等价验证）
- 前端测试环境：`cd /Volumes/software/new-code/autograph.ai/frontend && export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH" && npm run test -- --run && npm run typecheck`
- 浏览器端到端：后端 `uvicorn backend.main:app --port 8488`（dev 库 `database/autograph_ai.db`，alembic 已在 head）+ 前端 vite dev 8455，demo2026 / Demo123456
- 演示数据（写在 dev 库 demo2026 名下，非生产）：campaign=2、brand=2、qset=1（frozen，2 题）、tracker=1、run=1（succeeded，2/2）、results/sources 齐备；供 BUG 卡修复回归与回执卡复用
- 探针/证据文件：`workspace/t_72db57ce/probe_aivis_p0.py`（23 断言）、`probe_comparable_repro.py`（缺陷 A 复现）、`workspace/t_72db57ce/qa-ai-visibility-p0.md`（本报告）

## 复核后最终结论（2026-11-14 05:35，编排方收口）

> 依据：本报告第 1–12 条初验（0171aa45）+ BUG-AIVIS-01/02 修复回归（develop 已前进至 **`1cb382c8`**，本地/Gitee/GitHub 三端实测一致）+ 编排方独立复核（探针修复后复跑 23/23 PASS、双向变异有鉴别力）。

- **Q-01：§6 P0 全部 12 条最终全通过**（含第 9 条——初验因 BUG-AIVIS-02 阻断判「部分通过」，修复 `3eddf12c` 合入后浏览器回归通过：单 campaign 场景问题集加载、UI 全流程创建成功、API 落库一致，判定转为**通过**）。
- **Q-02：全部通过**（后端基线 1454 → 修复后 1456 passed / 0 failed；前端 316 → 修复后 320 passed / 3 skipped；typecheck 0；alembic 单头 geo_ai_visibility_p0_v1 + upgrade EXIT 0；与两端交接数字比对一致）。
- **缺陷闭环**：验收发现的 2 个 P1 缺陷均已修复并合入 develop——
  - BUG-AIVIS-01（t_94a29099，趋势 comparable 分支 500）：修复 `70bbf8c8`，复现探针转 200（comparable/change=0.0）；
  - BUG-AIVIS-02（t_257a574f，单 campaign 无法建 tracker）：修复 `3eddf12c`，浏览器回归通过。
  - 另修正初判误判一处：多 campaign 手动重选路径修复前同样不加载问题集（一并修复，属改善非回归）。
- **本报告全部判据均有实测证据**（探针真实输出 + 变异鉴别力 + 判据有效性分析 + 浏览器端到端），无假通过；未验项：无。
- **验收基准说明**：初验收对象为派单时的 develop `0171aa45`；截至本结论时刻 develop 已前进至 `1cb382c8`（含两个 bug 修复与 Lighthouse CI 无关改动），两条验收关键路径（第 8 条 coverage 门禁、第 9 条 UI 新建）已在修复后代码上复验通过。