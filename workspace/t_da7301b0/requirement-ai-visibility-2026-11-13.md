# 需求文档 · Autograph 自有 AI Visibility / Prompt Research（参照 OpenSEO 功能设计）

> 任务卡：`t_da7301b0`（AI-VIS-REQ-01）｜执行人：PM（诗韵）｜日期：2026-11-13
> 类型：**功能借鉴（产品形态与交互设计参照）**，非数据源对接。本卡不接 OpenSEO 服务端、不需要 `OPENSEO_API_KEY`、不产生第三方费用。
> 参照蓝本：`every-app/open-seo`（MIT），tag `v0.1.27`，commit `4fa42c8`，本地镜像 `workspace/openseo-reference/`
> 历史上下文：`docs/design/openseo-mcp-integration-2026-10-25.md`（原路线 = 接数据源，与本品鉴路线不同）；`docs/handoff/from-lingxiao/` 下 OS-01~04（2026-10-25 快照，仅引用结构性内容，**现状一律自行读码核实**）

---

## 0. 执行摘要（给架构师 / 编排方的十句话）

1. **OpenSEO 的 AI Visibility 是一套「追踪闭环」+「研究工具」+「计费护栏」的组合**：14 个 AI Visibility MCP 工具（`ai-visibility-tools.ts`）+ `explore_prompt`，底层 100% 依赖 DataForSEO（付费）采集 AI 答案，自身仅做存储、匹配、趋势与成本防护。
2. **Autograph 不是「从零没有」**：已有一套**自己的、可工作的「可信 GEO 采样闭环」**（`geo_trusted_models.py` + `geo_sampling_service.py` + `geo_monitoring_service.py` + 4 个 worker + 4 类采样适配器 + `geo_metrics_service.py` 五指标），覆盖「问题集冻结 → 采样运行 → 结果落库（品牌提及/排名/引用）→ 指标计算 → 监测复测」。**但这套闭环从未被命名/包装成「AI Visibility 追踪」产品能力**，且采样执行路径（`ModelAPIAdapter` 真实路径）目前**不产出 brand_mentioned/citation 字段**（置 None，见 §3.1.1 实测）。
3. **最大的真实缺口不是「没有采集」，而是「三个没接通」**：① 采样结果 → 品牌提及/引用的**自动解析**未接通（`ModelAPIAdapter` 真实路径字段恒 None）；② **来源（sources）结构化落库**缺失（`ai_sources` 在 OpenSEO 有独立表，Autograph 只有 `raw_metadata`/`evidence` 附件）；③ **面向用户/AI 的「追踪器视图」**（配置、进度、结果、趋势、导出的产品面）缺失——现有能力藏在 `geo_promotion_business` 的监测/指标接口里，且无「prompt × engine × market」的追踪器概念。
4. **关键词研究侧**：`difficulty_score` 是自研启发式（`keyword_research_service.py` L333–337），`search_volume/cpc/competition` 是 `SavedKeyword` 表的**空列**（`db_models.py` L336–339），**无真实数据源**；`DATAFORSEO_API_KEY` 在本机环境与仓库 `.env*` 均**不存在**（已实测，见 §2.5）。→ **任何「真实 volume/CPC/KD」能力都依赖付费数据源，本卡不解决（non-goal），但可以设计「数据槽位 + 来源标记」契约。**
5. **「不依赖付费第三方」的可行路径已找到**：复用 Autograph 自有采样链路（`ModelManagerAIAdapter` 调用已配置的模型供应商 + `browser_automation` 适配器 + `manual_import` 人工导入），做「**自有模型 API 采样 + 人工核实标注**」的轻量版 AI Visibility。代价是：无 DataForSEO 的 LLM Scraper 批量覆盖、无 PAA 问题集、无 7 天答案缓存、采集成本/时延自己扛——这些**必须付费才能达到同等效果**的能力在 §4.4 明确标注。
6. **语义红线（沿用 OS-03，已复核不动摇）**：OpenSEO `mentioned/cited`（外部 AI 答案事实）≠ Autograph Citability `score/grade`（本地启发式内容质量分）≠ Autograph `citation/observe` 的 `status=observed`（网页检索命中，`disclaimer` 明写「不代表任何 AI 产品已引用」）≠ Autograph 自有采样五指标（`mention_rate` 等，分母不同）。**四套口径各自独立，不可混用/换算/冒充。**
7. **OpenSEO 的 Prompt Research / Explorer 是「数据集/模型直答」**：Research 只有 US English、问题来自 DataForSEO PAA 数据集；Explorer 是模型 API 试问。Autograph 现有 `questions/fanout`（模型推测问题）+ `geo-sampling/search`（模型直答 + 品牌解析）**在形态上可对照**，但没有「问题库 + 答案 + 被引来源」一体化视图。
8. **自有 MCP 面**：Autograph `backend/mcp_integration/tools/` 现有 **21 个工具**（`seo_*` + `gsc_*`，§2.6 实测清单），**无任何 AI Visibility / Prompt 研究工具**——与 OpenSEO 的对照点不是「缺工具名」，而是「缺 AI Visibility 这条产品线」。
9. **产品决策已由本卡给出**（不再等编排方）：**AI Visibility 追踪 = 做，做给已有 GEO 客户**（复用 campaign/brand/question-set 资产），**分两档**：P0 =「自有采样 + 人工标注」轻量版闭环；P1 =「引擎/市场维度扩展 + 来源落表」；P2 =「成本估算与导出增强」。不引入付费数据源前提下的完整闭环是本卡主推路线。
10. **后续派单**：architect 拆 4 条（数据模型扩展 / 采样解析接通 / 追踪器 API / 来源落表），backend 实现，designer 出 3 个交互稿（追踪器配置页 / 结果与趋势页 / 关键词指标槽位），qa 验收 8 条。**本卡不拆子卡。**

---

## 1. OpenSEO 功能清单 ↔ Autograph 现状（逐项对照表）

> 对照依据：OpenSEO 侧 = `workspace/openseo-reference/` **真实文件路径 + 函数/字段名**（2026-11-13 读码核对）；
> Autograph 侧 = `backend/` **真实文件:行**（2026-11-13 读码核对）或「缺失」。
> ⚠️ **不引用 2026-10-25 报告的行号当现状**；2026-10-25 报告的「当时未实现」类描述一律不作数。

### 1.1 AI Visibility 追踪族（Prompt Tracking）

| # | OpenSEO 侧（文件:函数/字段） | 功能 | Autograph 现状（文件:行） | 差距判定 |
|---|---|---|---|---|
| T-01 | `src/server/mcp/tools/ai-visibility-tools.ts` `saveAiVisibilityTrackerTool`（`name:"save_ai_visibility_tracker"`，L235–258） | Prompt 集（topic + 精确 prompt 文本）批量保存/编辑；**改文本=归档旧 prompt + 新建**（`aiVisibilityConfiguration.ts` `applyPrompts` L158–235） | **部分**：`GEOQuestionSet` + `GEOQuestion`（`geo_trusted_models.py` L342–404）有「问题集 + 问题」，`freeze` 后 `question_hash` 防改（`geo_promotion_question_state.py` L35）；**但无「改文本开新问题」语义**（freeze 后完全不可改，不归档），**无 topic 维度**（问属一个 set，无 topic 分组） | 有同质物（问题集/冻结），**缺 topic 维度与「编辑即新建」收敛语义** |
| T-02 | `ai-visibility-tools.ts` `getAiVisibilityTrackerTool`（L201–214） | 读追踪器配置：topics/prompts/brands/engines/capabilities/最近 runs；未配置返回 `configured=false` | **部分**：`geo_promotion_business.py` `GET /api/v1/geo-promotion/monitoring/schedules`（L513）+ `/campaigns/{id}/metrics`（L590）能读监测计划与指标；**但没有「引擎 × 国家 × 语言 × prompt」的追踪器配置视图接口** | 缺「追踪器配置读接口」的产品化包装 |
| T-03 | `aiVisibilitySetup.ts` `saveTracker`（L7–16）+ `aiVisibilityConfiguration.ts` `projectAiConfiguration`（L104–151） | 新建追踪器默认 `enabled=true, weekly`，首个 check 一周后；限 100 prompts / 30 topics | **部分**：`GEOMonitoringSchedule`（`geo_trusted_models.py` L726–753）有 `interval_rule`（hourly/daily/weekly/monthly）与 `status`，但**新建时无「未来一周首次跑」默认**，由 worker 按 next_run_at 触发（`geo_monitoring_worker.py` L43–48） | 语义可映射，字段/行为需对齐 |
| T-04 | `aiVisibilityRuns.ts` `startRun`（L76–195，`trigger: baseline/scheduled/manual`）、`runCheck`（L197–215，`maxCostUsd` 成本上限） | 单次运行（manual）与基线（baseline）；同时只允许 1 个 active run（`aiRuns` 部分唯一索引 `ai-visibility.schema.ts` L92–94） | **部分**：`GEOSamplingRun`（`geo_trusted_models.py` L407–463）有 `purpose: baseline/retest/ad_hoc`、`status`、lease 机制；`geo_sampling_worker.py` L65–70 领取运行。**无「manual trigger + 成本上限」字段**（`max_cost` 不在表内） | 可映射；补 `trigger` 语义 + 成本上限字段 |
| T-05 | `scheduledAiVisibility.ts` `runScheduledAiVisibility`（L17–83，cron 领到期 tracker） | 定时调度：到期 tracker 领取并推进（`claimDueTracker`，`AiVisibilityRepository.ts` L235–252） | **有**：`geo_monitoring_worker.py` L88–106 `claim_due_schedule`（`geo_monitoring_repository.py` L258–287）按 `next_run_at <= now` 领取，5s 轮询 | ✅ 已有等价物（worker + lease），**差距小** |
| T-06 | `getAiVisibilityRunTool`（L300–311）→ `getRun`（`aiVisibilityRuns.ts` L217–228）；run 状态 `queued/running/completed/partial/failed` | 运行进度查询（completed/failed/pending + pollAfterSeconds） | **部分**：`GET /api/v1/geo-promotion/sampling/runs/{run_id}`（`geo_promotion_sampling.py` L169）返回 run 状态；`total/succeeded/failed_count` 在 `GEOSamplingRun` 有列。**无 `pollAfterSeconds`** | 可映射；补进度提示字段 |
| T-07 | `getAiVisibilityResultsTool`（L320–331）→ `loadAiResults`（`aiVisibilityResults.ts` L186–189）+ `AiObservationRow`（`shared/ai-visibility.ts` L170–184，含 brands/answerStatus/citationCount） | 结果查询：prompt × engine 观察行，含品牌提及/引用布尔、按 `competitorGap` 过滤 | **部分**：`GEOSamplingResult`（`geo_trusted_models.py` L472–511）有 `brand_mentioned/brand_rank/has_parseable_citation`；`GET /api/v1/geo-promotion/sampling/runs/{run_id}/results`（`geo_promotion_sampling.py` L203）。**但 `ModelAPIAdapter` 真实路径这些字段为 `None`（`sampling/adapters/model_api.py` L171–175）**；无 `branded`（neutral/branded prompt 区分）与 `competitorGap` 过滤 | **字段在、解析未接**（见 §3.1.1）|
| T-08 | `getAiVisibilityAnswerTool`（L332–343）→ `loadAiAnswer`（`aiVisibilityResults.ts` L208–227）：observation id → 完整答案文本 + mentions spans + sources | 答案回看（全文/截断 + 品牌命中位置） | **部分**：`GEOSamplingResult.answer_text`（L485）+ `add_evidence` 原始响应（`geo_sampling_service.py` L173–204）；`GET /api/v1/geo-promotion/sampling/results/{result_id}`（`geo_promotion_sampling.py` L232）。**无命中 spans（mention 位置）**；无 markdown 双格式 | 可映射；补 spans 计算 |
| T-09 | `getAiVisibilitySourcesTool`（L344–356）→ `loadAiSources`（`aiVisibilityResults.ts` L291–369）：cited pages/domains 聚合，ownership 判定 | 来源（被引页面/域名）查询：按 url/domain group、own/competitor/other 归属 | **缺失**：`aiSources` 等价表不存在；`GEOEvidenceAttachment` 只存原始响应附件（`geo_trusted_models.py` L520–551），`GEOSamplingResult` 无 `sources` 结构化列；`AISearchResult.sources`（`geo_search_adapter.py` L24）**只有内存字段，不落库** | ❌ **结构化来源落表缺失**（真实缺口） |
| T-10 | `getAiVisibilityTrendTool`（L379–390）→ `loadAiTrend`（`aiVisibilityTrend.ts` L171–256）：cell = prompt×engine×market×brand-identity，MIN_COVERAGE=0.9，comparison 状态机 `comparable/incomplete/scope_changed/no_previous/no_data` | 趋势：本期 vs 上期 mention/citation rate（百分点变化，仅 comparable 才报 change；failed/no-answer 只算 coverage 不算缺席） | **部分**：`GEOComparisonIncompatible` 校验基线/复测问题集一致（`geo_metrics_service.py` L215–236）+ `delta` 字段（L156–164）。**分母=有效样本，不是「prompt×engine×market」cell**；`denominator==0 → value=None, measured=False`（L85–94，不编造 0%）。**无 cell 概念、无 coverage 比率门禁（0.9）** | 有双期比较；**cell 均权 + coverage 门禁缺失** |
| T-11 | `exportAiVisibilityDataTool`（L391–402）→ `exportAiData`（`aiVisibilityExport.ts` L17–91）：CSV/JSON 导出，R2 临时下载链接（1h 过期） | 导出：全量答案 CSV/JSON | **部分**：`GEOReportJob`（`geo_trusted_models.py` L818–843）有 `format/download_token/expires_at` + `GET /api/v1/geo-promotion/reports/{id}/download`（`geo_promotion_business.py` L673）。**无 AI 答案视角的 CSV 行格式**（run/observation/prompt/engine/mentions/citations） | 有报表基建；导出契约需扩展 |
| T-12 | `estimateAiVisibilityCostTool`（L259–270）→ `estimateCost`（`aiVisibilityCost.ts` L58–106）：promptCount×engineCount 成本估算、monthly/runNow、warnings（DataForSEO 未配置告警） | 成本与配额估算（托管 credits / 自托管 provider USD） | **部分**：`geo_quota_service.py`/`quota_engine.py` 有配额体系（`require_quota` 装饰器，如 `geo_score.py` L175）；`GEOWorkflowService._get_quota_service`（`geo_workflow_service.py` L107）有 `estimate_cost`。**无「每答案单价 × prompt×engine」的可见成本预估**，前端无成本面板 | 有配额护栏；**缺「可预见的单次/月度成本估算」** |
| T-13 | `aiVisibilityErrors.ts` `AiVisibilityError`（reason + runId + recovery） | 错误语义：`COST_LIMIT_EXCEEDED` / `TRACKER_REQUIRED` / `RUN_IN_PROGRESS` / `PROVIDER_NOT_CONFIGURED` | **部分**：`GEOErrorCode`（`geo_trusted` schema）有 `GEO_CREDENTIAL_NOT_CONFIGURED` 等（`sampling/adapters/model_api.py` L90）；`GEOStateError`/`InvalidRunTransitionError`。**无 runId 关联的 recovery 指引** | 可映射；补 runId 关联错误 |
| T-14 | `shared/ai-visibility.ts` `AiBrand`（name/domain/own）、`aiBrandNames`（`aiVisibilityMatching.ts` L78–84）、`aiMentionSpans`（L16–67，排除 URL/email） | 品牌实体与提及匹配（品牌名/域名/词干；排除 URL/email；Unicode NFD 归一） | **部分**：`GEOBrandProfile`（`geo_trusted_models.py` L123–141）有 `canonical_name/aliases/website_url`；`aiMentionSpans` 等价物**缺失**（Autograph 无「答案正文品牌提及 span」实现；`brand_profile_service.py` 只有档案管理，无匹配）。`GEOAISearchAdapter` 靠**模型自报** `brand_mentioned`（`geo_search_adapter.py` L159–206），无独立文本匹配 | 品牌档案有；**文本提及匹配（spans）缺失** |
| T-15 | `aiVisibilityMarket.ts` `applyMarket`（L18–41）：locationCode/languageCode 校验 + 引擎国家能力（`AI_UNSUPPORTED_LOCATIONS`，`shared/ai-visibility.ts` L322–328） | 市场（国家×语言）与引擎能力约束 | **缺失**：Autograph 无「locationCode/languageCode」市场维度（采样按 `GEOBrandProfile.locale`，`geo_trusted_models.py` L131，单 locale）；`geo.py` 平台列表（L218+）有 region 字段但无采样国家约束 | 无市场维度概念，需新增 |
| T-16 | `aiPromptIsBranded`（`aiVisibilityMatching.ts` L106–125）：prompt 是否含自有品牌名 → `branded` 标记 | neutral/branded prompt 区分（趋势排除 branded，防自嗨） | **缺失**：Autograph 无 branded prompt 区分；`GEOQuestion` 无此标记 | 缺失 |

### 1.2 Prompt Research / Prompt Explorer 族

| # | OpenSEO 侧（文件:函数/字段） | 功能 | Autograph 现状（文件:行） | 差距判定 |
|---|---|---|---|---|
| R-01 | `aiPromptResearch.ts` `researchAiPrompts`（L84–148）：DataForSEO `mentionsSearch`（`CHATGPT_LOCATION_CODE=2840`、`CHATGPT_LANGUAGE_CODE="en"`，`shared.ts` L6–7）+ OpenRouter 相关性过滤（L219–291） | Prompt Research：按 keyword 找「人们问的问题」+ ChatGPT 数据集答案 + 被引来源；**仅 US English**；问题来自 PAA 数据集非真实日志；不估算 AI 提问频率 | **部分**：`POST /api/v1/keywords/questions/fanout`（`keyword_research.py` L364）模型推测问题 + 问题簇（`disclaimer: "由模型推测生成，未经搜索数据验证"`，L424–426）；**无「答案 + 被引来源」**；无 US-only 限制（中文可用但为模型推测） | 形态可对照；**数据口径完全不同**（详见语义红线 §4） |
| R-02 | `aiPromptSuggestions.ts` `generateAiPrompts`（L28–146）：基于项目上下文（business_overview/competitors）生成 1 topic + 5 prompts | 从项目上下文生成追踪 prompt 草稿 | **缺失**：无「基于品牌档案/知识库生成追踪问题」的工具；`geo_question_service.py` `add_question`（L80）靠人工添加 | 缺失（可与知识库/品牌档案打通） |
| R-03 | `complete_ai_research_setup`（`ai-visibility-tools.ts` L159–184）→ `startAiResearchSetup`（`aiResearchKeywords.ts` L116–158）：研究网站 → 产出 suggested topics/keywords + 竞品 → 创建 tracker（3 topics × 5 prompts，周频） | 站点研究一键初始化追踪 | **部分**：品牌档案 `auto_draft_profile`（`brand_profile_service.py` L259，爬站+生成）；GEO 生成链路（`geo_generation_*`）。**无「研究→建追踪器」的一站式 setup** | 有零件，无装配线 |
| E-01 | `explore-prompt.ts`（L44–93）+ `types/schemas/ai-search.ts` `promptExplorerInputSchema`（L182–198：prompt≤500 / models∈chat_gpt,claude,gemini,perplexity / highlightBrand / webSearch / webSearchCountryCode）+ `promptExplorerModelResultSchema`（L213–232：success/error，citations[]/fanOutQueries/brandMentioned） | Prompt Explorer：单 prompt 多模型试问，返回答案、citations、搜索 query、品牌提及、per-model errors；缓存 7 天免费 | **部分**：`POST /api/v1/geo-sampling/search`（`geo_sampling.py` L37，`GEOAISearchAdapter.search` `geo_search_adapter.py` L54–114）返回 answer/brand_mentioned/brand_rank/has_citation/sources/model；`/search/batch`（L76 批量）。**无 multi-model 维度（单模型）、无 highlightBrand、无 webSearch 开关、无 per-model error 数组、无缓存语义** | 形态可对照；**维度少、无多模型结果集** |
| R-04 | `aiPromptResearch.ts` 输出 `AiResearchedPrompt`（`shared/ai-visibility.ts` L126–139：text/variants/sources/ownDomainCited/brandMentioned/tracked） | Research 结果带「自己域是否被引/品牌是否被提」标记 | **缺失**：Autograph 无等价输出标记 | 缺失 |

### 1.3 关键词研究真实指标族（volume / KD / CPC / intent）

| # | OpenSEO 侧 | 功能 | Autograph 现状 | 差距判定 |
|---|---|---|---|---|
| K-01 | `research-keywords.ts`（L120–232）`KeywordResearchRow`（`types/keywords.ts` L14–20：keyword/searchVolume/trend/keywordDifficulty/cpc/competition/intent） | 种子扩词 + **真实指标**（volume/KD/CPC/competition/逐词 intent） | `POST /api/v1/keywords/expand`（`keyword_research.py` L79）：只回 keywords/categories/intent_distribution（**比例**，`keyword_research_service.py` L122–127）；**无 volume/CPC/KD/逐词 intent** | ❌ **真实指标缺失**（依赖付费数据源）|
| K-02 | `dataforseo-research-tools.ts` `getKeywordMetricsTool`（L1160–1222，`fetchKeywordMetricsForList` ≤700 词） | 已知词批量补指标 + 月度趋势 | **缺失**：无 `get_keyword_metrics` 等价物 | 缺失（依赖付费数据源）|
| K-03 | `research-keywords.ts` `seedSchema`（L36–52：locationCode/languageCode/locationName 地域化 volume） | 市场/地域维度关键词指标 | **缺失**：Autograph `SavedKeyword.location_code/location_name/language_code` 列存在（`db_models.py` L340–342）但**从不写入**；`/keywords/expand` 只有 `language: zh/en` | 列在、无数据源 |
| K-04 | `dataforseo-research-tools.ts` `findSerpCompetitorsTool`（L1099–1158）、`getRankedKeywordsTool`（L876–956，rank/volume/KD/intent/CPC/traffic） | 竞品 SERP 域 / 域名排名关键词（真实指标） | **部分**：`CompetitorGEOMonitor`（`competitor_geo_monitor.py` L40–132）按 `WebsiteGEOAuditService` 打分对比；`GET /api/v1/geo-audit/competitor-compare`（`geo_audit.py` L354）。**无排名关键词/真实指标** | 竞品存在但指标性质不同 |
| K-05 | `get-serp-results.ts`（`get_serp_results` L99）、`get-suggested-keywords.ts`（`get_suggested_keywords` L31） | 实时 SERP / 建议词 | **部分**：`KeywordResearchService._get_search_results`（`keyword_research_service.py` L358–388）抓 Google HTML（**脆弱**）；`GET /api/v1/keywords/suggest`（L216） | 有脆弱等价物 |
| K-06 | `dataforseo-research-tools.ts` `getDomainOverviewTool`（L46）/`getDomainKeywordSuggestionsTool`（L61）/`getBacklinksOverviewTool`（L81）/`getBacklinksProfileTool`（L124） | 域名概览/域名关键词/反链 | **部分**：自有 MCP `seo_analyze_backlinks` / `seo_compare_sites`（`mcp_integration/tools/competitor.py` L240/L221）；`seo_audit_site`（`site_audit.py`） | 有工具但数据源为自研/未验证 |
| K-07 | `list-saved-keywords.ts`（`list_saved_keywords` L63）/`save-keywords.ts`（`save_keywords` L51） | 保存关键词管理（零 credits） | **部分**：`SavedKeyword` 表 + `to_dict`（`db_models.py` L327–362）；`/api/v1/seo/keywords/*` 路由 | 有 CRUD，**指标列恒空** |

### 1.4 竞品对比族

| # | OpenSEO 侧 | 功能 | Autograph 现状 | 差距判定 |
|---|---|---|---|---|
| C-01 | `findSerpCompetitorsTool`（`dataforseo-research-tools.ts` L1099） | 按关键词集找 SERP 竞品（visibility/etv/avg_position 排序） | `backend/services/competitor_geo_monitor.py`（L40–132）`compare_with_competitors`：按 GEO 评分对比 + 内容差距/机会；暴露 `POST /api/v1/geo-audit/competitor-compare`（`geo_audit.py` L354） | ✅ 有竞品对比（口径不同：GEO 启发式 vs SERP 真实数据） |
| C-02 | `aiVisibilityResults.ts` competitorGap 过滤（L137–147）：竞品出现而自有品牌缺席 → gap | AI 答案竞品 gap | **缺失**：`GEOSamplingResult` 无竞品维度字段（仅 `brand_mentioned` 自有品牌）；`GEOAISearchAdapter` 的 `context.competitors`（`geo_search_adapter.py` L146–150）传入竞品但**不落库** | 缺失（竞品答案对比） |

### 1.5 成本与配额估算族

| # | OpenSEO 侧 | 功能 | Autograph 现状 | 差距判定 |
|---|---|---|---|---|
| Q-01 | `aiVisibilityCost.ts`（L58–106）+ `shared/ai-visibility.ts` `AI_RECORD_COST_USD=0.0012` / `AI_LIVE_RECORD_COST_USD=0.004`（L35/L40） | 每次检查/每月的成本预估（USD + credits） | `geo_quota_service.py` / `backend/middleware/quota_middleware.py` `require_quota`（如 `geo_score.py` L175）**有配额扣减，无成本预估**；`collector_cost.py`（数据采集成本记录） | 有配额、无预估视图 |
| Q-02 | `set_ai_visibility_schedule` 时 `INSUFFICIENT_CREDITS` 跳过 + `lastSkipReason`（`aiVisibilityRuns.ts` L119–128；`aiTrackers.lastSkipReason` 表列） | 配额不足跳过 + 原因记录 | **部分**：`GEOMonitoringSchedule.status`（active/paused/completed）；worker 无配额跳过语义（`geo_monitoring_worker.py` 无 credits 检查） | 差距小；补 lastSkipReason |

### 1.6 项目/站点上下文族

| # | OpenSEO 侧 | 功能 | Autograph 现状 | 差距判定 |
|---|---|---|---|---|
| P-01 | `project-context.ts` `getProjectContextTool`（L38–70）/`updateProjectContextTool`（L86–128）+ `types/schemas/projectContext.ts`（sections/competitors/keyPages/researchLog/customSections） | 项目共享上下文（business_overview/current_goal/定位/偏好/竞品/关键页/研究日志） | **部分**：`GEOBrandProfile`（`geo_trusted_models.py` L123–141）含品牌档案（canonical_name/aliases/industry/description）；`GEOKnowledgeBase/Entry`（L154–256）知识库；`brand_profile_service.get_active_context`（L343）生成上下文文本。**无 researchLog（防重复购买研究）、无 keyPages** | 有品牌/知识库；无 researchLog/keyPages |
| P-02 | `project-website.ts` `researchProjectWebsiteTool`（L15–60）/`saveProjectWebsiteSetupTool`（L61–98） | 站点研究（爬站→brand/overview/竞品/建议 topics）→ 保存即开追踪 | **部分**：`brand_profile_service.auto_draft_profile`（L259）爬站+生成；`WebsiteGEOAuditService.audit_website`（`geo_audit.py` L107 调用）。**无「保存即开监测」联动** | 有零件无联动 |
| P-03 | `create-project.ts` `create_project`、`list-projects.ts` `list_projects`、`whoami.ts` | 项目/账号上下文（MCP 层身份） | **部分**：FastAPI auth（`backend/middleware/auth_middleware.py` `get_current_user`）+ `SystemSettings`/`PlatformSettings`（`db_models.py` L208–240）。**无「项目」实体**（Autograph 是 user/organization 粒度，`SavedKeyword.organization_id` 列在，`db_models.py` L331） | 无项目实体（架构差异） |

### 1.7 自有 MCP 工具面（基准差异）

| # | OpenSEO 侧 | 功能 | Autograph 现状 | 差距判定 |
|---|---|---|---|---|
| M-01 | `src/server/mcp/tools/` 全目录（40+ tool） | MCP server 工具面 | `backend/mcp_integration/tools/`（21 个，§2.6 实测清单）：keyword/rank/site_audit/competitor/GSC | **无 AI Visibility / Prompt Research 工具**；21 vs 40+（数量差来自无 AI Visibility 产品线） |

---

## 2. Autograph 现状核对记录（全部来自 2026-11-13 读码，含行号出处）

> 本节省略了「编排方基线」的转述，**以下每一条都是本卡实际读码确认**。

### 2.1 AI 引用检测：类存在，但 5 平台实现为模拟桩（Stub）

- `backend/services/ai_citation_detector.py`：
  - `AICitationDetector.platforms`（L36–67）：配置 5 平台 perplexity/youcom/phind/kimi/metaso。
  - `_check_perplexity`（L155–189）、`_check_youcom`（L194–221）、`_check_phind`（L223–250）、`_check_kimi`（L252–279）、`_check_metaso`（L281–308）：**函数体均为空循环，恒返回 `is_cited=False, citation_count=0, snippets=[], source_urls=[]`**，`details` 硬编码 `api_available: False` 与文案「需要配置 … API 密钥才能启用实时检测」「这是一个模拟实现」（L161 注释）。
  - `check_citation_by_keyword`（L331–356）：恒 `is_cited: False`，注释「简化：总是返回 False」。
  - `detect_content_citations`（L432–440）：便捷函数，包装上述桩。
- 唯一引用它的路由 `POST /api/v1/geo-audit/citations`（`geo_audit.py` L332–351）**已下线返回 410**：`"自动 AI 引用检测不可用：本系统不提供官方平台引用数据。请使用 /geo/citation-tracker 的网页检索观察 + 人工验证。"`
- **结论**：编排方基线「已有 AI 引用探测覆盖 5 平台」在**类名与平台配置**层面成立，但在**功能**层面不成立——该能力是**桩 + 已下线端点**。真正可用的是下述 observe/verify 链路。

### 2.2 Citation 观察/验证链路（可用，语义有 disclaimer）

- `backend/routers/citation_tracker.py`：
  - `POST /api/v1/citation/observe`（L836–945）：Jina `s.jina.ai/{keyword}` 单次检索（L868），URL 归一化子串匹配 + 标题 bigram（`citation_matching.py` L108–158），返回 `observation.status: observed/not_observed`（L908）+ `matched_by: url/title_ngram` + `confidence: high/low` + 固定 `disclaimer: "网页检索观察结果，不代表任何 AI 产品已引用该内容"`（L926）。
  - 未配置 `JINA_READER_API_KEY` → 503 `OBSERVATION_PROVIDER_UNAVAILABLE` 不扣费（L855–861）；上游超时/非 2xx → 502（L930–940）。
  - `POST /api/v1/citation/verify/{track_id}`（L948+）与 `/verify/{track_id}/update`（L1014+）：人工核实 `unverified/user_verified/rejected`。
  - `GET /stats`（L766）、`GET /tracks`（L539）、`POST /track`（L432）、`/tracks/{id}/rescan`（L649）。
  - `settings`（`backend/core/settings.py` L152）显式声明 `JINA_READER_API_KEY: Optional[str]`（extra="ignore" 下必须显式声明）。
- **结论**：observe 链路是「网页检索观察」，不是「AI 答案引用探测」——语义红线见 §4。

### 2.3 可信 GEO 闭环（Autograph 的「自己的 AI Visibility 基座」）

- 数据模型 `backend/models/geo_trusted_models.py`：
  - `GEOCampaign`（L91–121，聚合根）、`GEOBrandProfile`（L123–141，品牌身份 + aliases）、`GEOKnowledgeBase`（L154–179）、`GEOKnowledgeEntry`（L184–212，不可变内容靠 `GEOKnowledgeRevision` L214–256）、`GEOQuestionSet`（L342–374，frozen + set_hash）、`GEOQuestion`（L378–404，question_hash + intent + target_entity）。
  - `GEOSamplingRun`（L407–463：source_type ∈ model_api/manual_import/browser_automation/generic_web_search，purpose ∈ baseline/retest/ad_hoc，status 状态机，request_hash 幂等）、`GEOSamplingResult`（L472–511：answer_text/answer_hash/brand_mentioned/brand_rank/has_parseable_citation/verified_fact_correct/total/parser_version/raw_metadata，**不可变**）、`GEOEvidenceAttachment`（L520–551：原始响应/截图等证据，retention_until）、`GEOMonitoringSchedule`（L726–753：interval_rule/timezone/next_run_at/status）、`GEOReportJob`（L818–843：format/download_token/expires_at）。
- 服务与工作流：
  - `geo_sampling_service.py`（L31–234：create_run/claim_run(租约)/add_result/add_evidence）。
  - `geo_metrics_service.py`（L32–236）：五指标 `mention_rate / first_recommend_rate / average_rank / citation_rate / fact_accuracy`（L111–117），`denominator==0 → value=None, measured=False`（L85–94）；跨期 delta（L156–164）+ `GEOComparisonIncompatible` 校验（L215–236）。
  - `geo_monitoring_service.py`（L35–265：create_schedule 绑定已发布资产+基线+冻结问题集；trigger_retest 幂等复测）。
  - worker：`backend/workers/geo_monitoring_worker.py`（L88–106 领取到期计划触发复测）、`geo_sampling_worker.py`（L50–210 领取 run → 适配器采样 → 落结果/证据）、`geo_generation_worker.py`、`geo_report_worker.py`。
  - 采样适配器 `backend/services/sampling/adapters/`：`base.py`（协议）、`model_api.py`、`browser_automation.py`、`manual_import.py`。
- **关键实测**：`sampling/adapters/model_api.py` 真实路径（L148–192）通过 `ModelManagerAIAdapter.generate_text` 调模型（`prompt = 请以用户视角直接回答…不要引用任何外部来源`），但**产出 `brand_mentioned=None, brand_rank=None, has_parseable_citation=None`**（L171–175）——**真实路径不自动解析品牌提及/引用**，这些字段留给下游 parser（`parser_version`），而下游解析未实现。桩路径（provider_stub）反而返回 True/1（L118–122）。
- `GEOAISearchAdapter`（`geo_search_adapter.py` L30–226）：另一条**可解析**路径——提示模型返回 JSON `{answer, brand_mentioned, brand_rank, has_citation, sources}`（L116–131），`_parse_response` 解析（L159–206），失败降级为文本启发式（brand_name in content + URL 正则）。暴露于 `POST /api/v1/geo-sampling/search` 与 `/search/batch`（`geo_sampling.py` L37/L76），并用于 `GEOWorkflowService._run_sampling`（`geo_workflow_service.py` L222–266）。
- **结论**：Autograph 已有「问题集→采样→结果→指标→复测」的**闭环骨架与数据模型**，但：① 采样真实路径无品牌/引用解析；② 无 sources 结构化落表；③ 无追踪器（prompt×engine×market）产品概念；④ 无趋势 cell 均权与 coverage 门禁。

### 2.4 品牌档案 / 竞品 / 监测

- `brand_profile_service.py`：`create_profile`（L85）、`auto_draft_profile`（L259，爬站+生成）、`get_active_context`（L343）。
- `competitor_geo_monitor.py`：`CompetitorGEOMonitor.compare_with_competitors`（L46–129，基于 `WebsiteGEOAuditService` 评分）、`quick_geo_comparison`（L338–361）；暴露 `POST /api/v1/geo-audit/competitor-compare`（`geo_audit.py` L354）、`/quick-compare`（L410）。
- `geo_question_service.py`：`create_question_set`（L32）/`add_question`（L80）/`freeze_question_set`（L111）/`_question_hash`（L147）。
- 前端：`frontend/src/views/GEO/CitationTracker.vue`、`Monitor.vue`、`GEOAnalyze.vue`、`GeoPromotion.vue`、`Dashboard/`、`frontend/src/api/modules/citationTracker.ts`、`geo_trusted.ts`、`geoDashboard.ts`（已实测存在）。

### 2.5 关键词指标空列与环境实测

- `backend/models/db_models.py` `SavedKeyword`（L327–362）：`search_volume`（L336，Integer nullable）、`difficulty`（L337，Float nullable）、`cpc`（L338，Float nullable）、`competition`（L339，Float nullable）、`intent`（L340）、`location_code/location_name/language_code`（L341–342）——**列存在但 keyword_research_service 从不写入**（读 L37–421 全文确认无任何赋值语句）。
- `keyword_research_service.py`：`difficulty_score = min(100, result_count*0.5 + top_domain_authority*0.3 + top_page_seo_score*0.2)`（L333–337）；`_estimate_domain_authority`（L390–407）按域名关键词猜分；`_get_search_results` 抓 Google HTML（L358–388）。
- 环境实测（2026-11-13，本机）：
  - 进程环境：`DATAFORSEO_API_KEY` missing、`OPENSEO_API_KEY` missing、`JINA_READER_API_KEY` missing。
  - 仓库 `.env*`：仅 `.env.example`/`backend/.env.example`/`backend/.env.production.example` 存在，**无真实 `.env`**；举例文件含 `JINA_READER_API_KEY=`（后端 `.env.example` L114 等）但**不包含** `DATAFORSEO_API_KEY`/`OPENSEO_API_KEY`。
  - `backend/core/settings.py`：仅显式声明 `JINA_READER_API_KEY`（L152）；无 `DATAFORSEO_API_KEY`/`OPENSEO_API_KEY` 字段。
  - 代码引用 `DATAFORSEO_API_KEY` 的位置：`rank_tracking_service.py` L694/L732、`seo_api_config.py` L62/L256、`serp_api_client.py` L86/L644——**均通过 `os.getenv("DATAFORSEO_API_KEY") or os.getenv("SERPAPI_API_KEY")` 读取，配置缺失时这些能力整体不可用**（返回「provider 未配置」）。

### 2.6 自有 MCP 工具面（21 个，实测清单）

`backend/mcp_integration/tools/`：
- `keyword_research.py`：`seo_expand_keywords` / `seo_analyze_keyword_difficulty` / `seo_group_keywords` / `seo_get_keyword_suggestions`（L202/226/244/265）
- `competitor.py`：`seo_discover_competitors` / `seo_compare_sites` / `seo_analyze_backlinks` / `seo_find_content_gaps`（L197/221/240/254）
- `site_audit.py`：`seo_audit_site` / `seo_check_technical_seo` / `seo_analyze_page_speed`（含）
- `rank_tracking.py`：`seo_track_keyword_rank` / `seo_get_keyword_rankings` / `seo_get_ranking_trends` / `seo_get_rank_tracking_configs`
- `google_search_console.py`：`gsc_list_sites` / `gsc_get_search_analytics` / `gsc_analyze_url` / `gsc_get_search_trends` / `gsc_get_top_queries` / `gsc_analyze_page_performance`
- **共 21 个，无任何 AI Visibility / Prompt 工具**（与编排方基线「27 个」有出入——以本清单为准）。

---

## 3. Autograph 自有功能设计：AI Visibility 追踪（参考 OpenSEO 产品形态）

### 3.0 设计总则

- **复用优先**：不另起炉灶建「追踪表」生态，而是在现有可信 GEO 闭环（campaign/brand/question-set/sampling/monitoring）之上**新增一个「追踪器」视图层 + 补齐缺失字段**，把已有能力包装成对用户可理解的 AI Visibility。
- **命名与口径**：产品名「AI 可见度追踪（AI Visibility Tracking）」；指标沿用自己的五指标命名，**不叫** Appearance Rate / Mention Rate（避免与 OpenSEO 口径混淆，见 §4）。
- **数据来源分层**（硬性）：`data_source ∈ {own_model_api, browser_automation, manual_import, generic_web_search}`——`own_model_api` 是主路径（复用场景已有供应商模型 Key），`manual_import` 是人工核实兜底，`browser_automation` 是增强。**不引入 DataForSEO/OpenSEO**（付费才会用，见 §4.4）。

### 3.1 数据模型（表/字段，SQLAlchemy）

> 设计目标：**新增 3 张表 + 扩展 2 张表**，全部挂在现有 `geo_trusted_models.py` 体系下（继承 `Base`）。

#### 表 A：`geo_ai_trackers`（新增，追踪器）
| 字段 | 类型 | 说明 | 对应 OpenSEO |
|---|---|---|---|
| `id` | Integer PK | | `ai_trackers.id` |
| `user_id` | Integer FK | 用户隔离 | `projectId` |
| `campaign_id` | Integer FK | 绑定 GEOCampaign 聚合根 | — |
| `brand_profile_id` | Integer FK | 绑定品牌档案（自有品牌身份） | `aiBrands.own` |
| `name` | String(200) | 追踪器名称 | — |
| `engines` | JSON | 引擎列表（枚举待定：`model_api` 供应商可用模型即引擎；预留 `chatgpt/gemini/claude/perplexity/google_ai_overview` 槽位但**默认仅 own_model_api**） | `aiTrackers.{chatgpt,gemini,claude,perplexity,googleAiOverview}` |
| `location_code` | Integer nullable | 市场国家（预留；当前默认 null = 品牌 locale） | `aiTrackers.location_code` |
| `language_code` | String(16) nullable | 市场语言 | `aiTrackers.language_code` |
| `schedule_interval` | String(16) | `daily/weekly/monthly` | `aiTrackers.schedule_interval` |
| `enabled` | Boolean | 开关 | `aiTrackers.enabled` |
| `next_run_at` | DateTime nullable | 下次运行 | `aiTrackers.next_check_at` |
| `last_run_id` | Integer FK nullable | 上次 GEOSamplingRun | `recentRuns` |
| `last_skip_reason` | String nullable | 跳过原因（如 `INSUFFICIENT_CREDITS`） | `aiTrackers.last_skip_reason` |
| `created_at` / `updated_at` | DateTime | | |

唯一约束：`(user_id, campaign_id, name)`；索引 `(user_id, enabled, next_run_at)`。

#### 表 B：`geo_ai_tracker_prompts`（新增，追踪器 × prompt 桥接）
| 字段 | 类型 | 说明 | 对应 OpenSEO |
|---|---|---|---|
| `id` | Integer PK | | `ai_prompts.id` |
| `tracker_id` | Integer FK | | `ai_prompts.tracker_id` |
| `question_id` | Integer FK | 复用现有 GEOQuestion（**不复制问题文本**，frozen set 的 question_hash 保证同一措辞） | `ai_prompts.text`（同一措辞语义） |
| `topic` | String(100) | 主题分组（默认 `General`，次默认问题集名） | `ai_prompts.topic` |
| `branded` | Boolean | prompt 是否含自有品牌名（`aiPromptIsBranded` 语义） | `ai_prompts.branded` |
| `paused` / `archived` | Boolean | | `ai_prompts.paused/archived` |
| `created_at` | DateTime | | |

> ⚠️ **prompt 文本不可变语义**：`GEOQuestion.question_hash` 与 freeze 已经保证「改文本=新问题」，与 OpenSEO「编辑即开新问题」等价（Autograph 侧更强：freeze 后不可改）。设计上**不新增**「归档+新建」逻辑，直接沿用 question_set 的版本化能力。

#### 表 C：`geo_ai_observations`（新增，观测行 = 一次 prompt×引擎×运行）
| 字段 | 类型 | 说明 | 对应 OpenSEO |
|---|---|---|---|
| `id` | Integer PK | | `ai_observations.id` |
| `run_id` | Integer FK | 复用到 GEOSamplingRun（**不新建 run 表**） | `ai_observations.run_id` |
| `prompt_id` | Integer FK | → geo_ai_tracker_prompts | `ai_observations.prompt_id` |
| `engine` | String(64) | 实际使用的模型/引擎 | `ai_observations.engine` |
| `status` | String(24) | `pending/completed/failed`（沿用采样结果状态机） | `ai_observations.status` |
| `answer_status` | String(16) nullable | `answered/no_answer` | `ai_observations.answer_status` |
| `collected_at` | DateTime nullable | | `ai_observations.collected_at` |
| `error` | String nullable | 稳定错误码 | `ai_observations.error` |

> ⚠️ 与 `GEOSamplingResult` 的关系：观测行**是**采样结果的产品视图（1 run → N observation）；为避免双写，设计上让 `geo_ai_observations` 作为**只读视图/关联表**（run_id + prompt_id + engine 唯一），答案与证据仍在 `GEOSamplingResult`/`GEOEvidenceAttachment`。**架构落地时由 architect 决定物理表 or 视图**（派单建议 §6 A-01）。

#### 扩展表 D：`GEOSamplingResult` 增加结构化来源子表 `geo_ai_sources`（新增）
| 字段 | 类型 | 说明 | 对应 OpenSEO |
|---|---|---|---|
| `id` | Integer PK | | `ai_sources.id` |
| `observation_id` | Integer FK | | `ai_sources.observation_id` |
| `url` | String(1000) | 被引页面 URL（归一化） | `ai_sources.url` |
| `domain` | String(253) | 域名 | `ai_sources.domain` |
| `title` | String(500) nullable | | `ai_sources.title` |
| `position` | Integer | 引擎给你推荐的顺序位 | `ai_sources.position` |
| `ownership` | String(16) | `own/competitor/other`（按 domain 归属品牌档案 + 竞品表） | `aiSourcesRow.ownership` |

#### 扩展表 E：`GEOQuestion` / `GEOQuestionSet` 增加字段（可选，P1）
- `GEOQuestion.target_entity` 已有（L390）——可承载 `branded` 判定输入；不新增。
- `GEOQuestionSet` 增加 `intent` 文本（可选）或直接复用 `GEOQuestion.intent`（L389）。

### 3.2 API 契约（REST，挂 `/api/v1/geo-promotion` 下，与现有 geo_promotion 风格一致）

> 所有端点沿用现有鉴权（`get_current_user`）+ 用户隔离；配额按现有 `require_quota` 机制（`QuotaFeature` 扩展需 architect 确认枚举值）。

| # | 方法 & 路径 | 请求 | 响应（data） | 对应 OpenSEO tool |
|---|---|---|---|---|
| V-01 | `POST /api/v1/geo-promotion/ai-trackers` | `{campaign_id, brand_profile_id?, name, question_set_id, engines?: ["own_model_api"], schedule_interval?: "weekly"}` | `{tracker: {...}, created: N}` | `save_ai_visibility_tracker` |
| V-02 | `GET /api/v1/geo-promotion/ai-trackers` | 分页 | `{trackers: [GeoAITrackerOut], total}` | `get_ai_visibility_tracker`（列表版） |
| V-03 | `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}` | — | `{configured: bool, tracker, topics, prompts[], brands[], engines[], recent_runs[]}` | `get_ai_visibility_tracker` |
| V-04 | `PATCH /api/v1/geo-promotion/ai-trackers/{tracker_id}` | `{enabled?, engines?, schedule_interval?, prompt_patches?[{question_id, topic, paused, archived}]}` | `{tracker, updated, skipped}` | `save_ai_visibility_tracker` |
| V-05 | `POST /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs` | `{purpose?: "ad_hoc"("manual"), max_cost?: USD}` | `{run: {id, status, purpose, total_count, created_at}}` | `run_ai_visibility_check` |
| V-06 | `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs` | 分页 | `{runs: [{id, status, trigger, expected, completed, failed, pending}], total}` | `get_ai_visibility_run`（列表） |
| V-07 | `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results` | `{engine?, topic?, brand_scope?: neutral/branded/all}` | `{rows: [GeoAIObservationOut], coverage: {expected, completed, no_answer, failed, pending}, summaries: [GeoAIBrandSummary]}` | `get_ai_visibility_results` |
| V-08 | `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/answers/{observation_id}` | — | `{observation, answer_text, sources[], brand_mentions_spans[]}` | `get_ai_visibility_answer` |
| V-09 | `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/sources` | `{group_by?: url/domain, ownership?: all/own/competitor/other}` | `{rows: [GeoAISourceOut], total}` | `get_ai_visibility_sources` |
| V-10 | `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/trend` | `{days?: 7/28/90}` | `{comparison: comparable/incomplete/scope_changed/no_previous/no_data, current, previous, mentions_metric, citations_metric, engines[]}` | `get_ai_visibility_trend` |
| V-11 | `POST /api/v1/geo-promotion/ai-trackers/{tracker_id}/estimate-cost` | `{schedule_interval?}` | `{observations, cost_usd, monthly_cost_usd, currency: "USD", warnings[]}` | `estimate_ai_visibility_cost` |
| V-12 | `POST /api/v1/geo-promotion/ai-trackers/{tracker_id}/export` | `{format?: csv/json, run_id?}` | `{url, expires_at, format}` | `export_ai_visibility_data` |

**关键响应对象字段**（对齐现有 schema 风格）：

```
GeoAIObservationOut:
  id, run_id, prompt_id, prompt, topic, branded: bool,
  engine, status(pending/completed/failed), answer_status(answered/no_answer|null),
  brands: [{name, domain, own, mentioned, cited, first_mention_offset|null}],
  citation_count, collected_at, error

GeoAIBrandSummary:
  name, domain, own, answers, mentions, citations,
  position_total, position_count

GeoAITrendOut:
  days, comparison, current/previous: {start, end, coverage{runs, expected, answered, no_answer, failed}},
  mentions/citations: {current, previous, change, matched_cells, current_cells, previous_cells},
  engines: [{engine, mentions, citations}], runs: [{run_id, created_at, mention_rate, citation_rate, coverage}]
```

### 3.3 执行引擎：数据来源解决方案（本卡核心交付之一）

**问题重述**：OpenSEO 的 AI Visibility 采集依赖 DataForSEO 的 LLM Scraper / LLM Responses API（`aiVisibilityCollection.ts` L148–315）；Autograph 无 `DATAFORSEO_API_KEY`（§2.5 实测）。**必须给出不依赖付费第三方的可行路径。**

**方案：三层执行引擎（Tiered Execution Engine）**

| 层 | 来源 | 采集方式 | 品牌/引用判定 | 成本 | 状态 |
|---|---|---|---|---|---|
| **L1 自有模型 API 采样**（主路径，P0） | `backend/services/ai_model_manager.py`（AIModelManager）+ `sampling/adapters/model_api.py` | 对每个 prompt 调已配置供应商模型生成回答（`L152 generate_text` 或 `geo_search_adapter.search` 提示词模式） | **二选一**：① `GEOAISearchAdapter` 提示词模式（模型自报 brand_mentioned/rank/sources，`geo_search_adapter.py` L116–206，**已实现可解析**）；② 独立文本匹配器 `geoSamplingTextMatcher`（P0 新增：参照 `aiVisibilityMatching.aiMentionSpans`，对 `answer_text` 匹配品牌名/域名/别名，排除 URL/email） | 自有模型供应商的 token 成本（已有配额体系） | L1 优先用 ①（现成），② 作为 P1 精确化 |
| **L2 人工核实 + 标注**（兜底/校准，P0） | 用户或 QA 在 `answer_text` 上标注 mentioned/cited/source（仿 `citation/verify` 的 `user_verified/rejected` 三态，`citation_tracker.py` L948+） | 覆盖 L1 无法解析的模糊案例；**标注结果回流 `GEOSamplingResult` 字段** | — | 人工成本 | 已有 verify 语义可复用 |
| **L3 浏览器自动化**（增强，P1） | `sampling/adapters/browser_automation.py`（source_type=browser_automation） | 对公开 AI 站点做真实浏览器采样（需合规/凭据策略：`sampling/browser_policy.py`） | 解析同 L1 ② | 浏览器资源成本 | 已有适配器桩，P1 完善 |
| **L4 通用网页检索观察**（辅助，P1） | `citation/observe`（Jina，`citation_tracker.py` L836） | 作为独立「网页观察」信号，**绝不与 AI 答案观测混算** | `matched_by: url/title_ngram` | Jina key（当前配置缺失则 503） | 已有实现；语义红线隔离 |

**必须接入的「解析接通」改造**（当前 `ModelAPIAdapter` 真实路径不产出字段，§2.3 实测）：
- **P0-A**：`geo_sampling_worker.py` 采样完成后调用 `GEOAISearchAdapter` 式提示词或新文本匹配器，回填 `GEOSamplingResult.brand_mentioned / brand_rank / has_parseable_citation`（当前 `L171–175` 恒 None）。
- **P0-B**：从回答抽取 `sources` 并写入新表 `geo_ai_sources`（当前 `AISearchResult.sources` 不落库，§1.1 T-09）。

**「必须付费才能达到同等效果」清单（诚实标注）**：
| 能力 | OpenSEO 实现 | Autograph 替代 | 同等效果需付费？ |
|---|---|---|---|
| ChatGPT/Gemini 消费端站点答案批量采集 | DataForSEO LLM Scraper | L1 自有模型 API（答案口径不同：API 答案 ≠ 消费端站点答案） | ✅ 要（模型 API 有 token 成本；欲「消费端真实答案」需爬虫/第三方） |
| Google AI Overviews 采集 | DataForSEO SERP（含 AI Overview） | 无（L3 浏览器自动化可用但合规成本高） | ✅ 要 |
| PAA 问题库（Prompt Research 数据） | DataForSEO PAA 数据集（US only） | `questions/fanout` 模型推测（口径不同） | ✅ 要（真实 PAA 数据集需付费） |
| 关键词真实 volume/CPC/KD/intent | DataForSEO Labs | 无（仅自研难度启发式） | ✅ 要 |
| 7 天答案缓存免调用费 | 自研 R2 缓存 | 可做自有缓存，但供应商模型 API 调用费发生在前 | ⚠️ 部分（自有缓存能省重复调用） |
| AI 提问频率/ai_search_volume 估算 | DataForSEO | 无 | ✅ 要 |

### 3.4 趋势算法（参照 OpenSEO `aiVisibilityTrend.ts`，落地为 Autograph 口径）

- **cell 定义**：`prompt_id × engine × market(location_code/language_code 或品牌 locale) × brand_identity`（参照 `cellKey`，`aiVisibilityTrend.ts` L73–85）。**P0 内 market 恒为品牌 locale，cell = prompt × engine**。
- **覆盖率门禁**：任一期间 `answered/expected < 0.9`（`MIN_COVERAGE`，L19）→ `comparison=incomplete`，**change 不报告**（L140–152 状态机）。
- **失败/无答案纪律**：failed/no-answer **计入 coverage，永不计入缺席**（`addAnswer` 只加 answered，L53–58）。
- **均权**：`rate = mean(cell rates)`（L102–106），非「全体样本合并」——与 Autograph 现有 `GEOMetricsService` 的五指标（样本合并法，§2.3）**并存不混**：现有五指标管「campaign 效果」，新趋势管「追踪器可见度」。
- **自带品牌 prompt 排除**：`branded` prompt 不进趋势（`aiVisibilityTrend.ts` L188），Autograph 用 `geo_ai_tracker_prompts.branded` 标记（表 B）。

---

## 4. 语义红线（不得混淆，硬规则）

> 与 OS-03（`openseo-mcp-ai-visibility-2026-10-25.md` §3）既有结论一致并沿用；**以下四条独立口径，互不可混用、不可换算、不可互相冒充**。任何 API/UI/文案违反即验收不过。

| 口径 | 测量对象 | 采集主体 | 分母 | 失败语义 | Autograph 位置 |
|---|---|---|---|---|---|
| ① OpenSEO `mentioned/cited` | AI 答案正文里品牌名/域名出现 + 答案链接到自有域名 | DataForSEO 采集的 AI 答案 | 成功采集的 prompt×engine×market×brand cell；**失败不缺席** | 失败/无答案=coverage | —（本卡不接） |
| ② Autograph Citability `score/grade` | 内容本身的本地启发式可引用性 | `GEOCitabilityScorer` 规则计算 | 一次内容评分 | 与外部出现无关 | `geo_score.py` L170/L311 |
| ③ Autograph Citation `observe` `status=observed` | **网页检索结果**里是否出现你的 URL/标题 | Jina 网页检索 | 一次检索 | `error`=链路失败 ≠ 缺席；`disclaimer` 明写「不代表任何 AI 产品已引用」 | `citation_tracker.py` L836–945 |
| ④ Autograph 自有采样五指标 `mention_rate/citation_rate/...` | 采样回答里品牌被提/被引（**L1 自有模型 API 采样**） | `ModelAPIAdapter`/`GEOAISearchAdapter` | 有效样本（`GEOMetricsService` L111–117） | `denominator==0 → value=None, measured=False` | `geo_metrics_service.py` L97–117 |

**禁则**：
1. ❌ 不得把 OpenSEO 的 appearance rate / brand mention **写成** Autograph `geo_score` 的 `score/grade`。
2. ❌ 不得把 `citation/observe` 的 `status=observed` 表述为「已被某 AI 产品引用」。
3. ❌ 不得把 ④ 的自有 `mention_rate` 与 ① 的 OpenSEO mention rate **合并统计**或声称同源（分母/采集主体不同）。
4. ❌ 不得新增任何「score ↔ 引用率」换算字段。
5. ❌ 任何 UI 出现「已被 AI 引用」绿灯，除非证据来自 AI 答案观测且带来源。

---

## 5. 功能清单表（按 P0 优先排序）

> 优先级语义：P0 = 本轮必做（形成可用闭环）；P1 = 下一轮增强；P2 = 远期。实现难度：L=低（复用现有骨架+字段），M=中（新表+新逻辑），H=高（新执行通道/新算法）。

| # | 功能名 | 用户价值 | 依赖的数据能力 | 实现难度 | 优先级 | 所属族 |
|---|---|---|---|---|---|---|
| F-01 | 追踪器 CRUD（geo_ai_trackers + prompts 桥接） | 用户可配置「追踪哪些问题、多久跑一次」 | 现有 GEOQuestionSet/GEOQuestion + 品牌档案 | M | **P0** | AI Visibility 追踪 |
| F-02 | 采样执行接通品牌/引用解析（worker 回填 brand_mentioned/citation） | 结果能出「是否被提及/被引」而非 None | `geo_sampling_worker` + `GEOAISearchAdapter` 提示词或新匹配器 | M | **P0** | AI Visibility 追踪（执行引擎） |
| F-03 | 单次手动运行（ad_hoc）+ 运行状态查询 | 随时跑一次看结果 | `GEOSamplingRun` 现有状态机 + 新 V-05/V-06 | L | **P0** | AI Visibility 追踪 |
| F-04 | 结果查询 API（基于 tracker/engine/topic 过滤） | 看本次每个问题的答案与品牌判定 | 观测行视图 + 五指标 summaries | M | **P0** | AI Visibility 追踪 |
| F-05 | 答案回看 + 来源落表 `geo_ai_sources` + 来源查询 | 看原始答案与被引页面，核对真实 | `GEOSamplingResult.answer_text` + 证据附件 + 新来源表 | M | **P0** | AI Visibility 追踪 |
| F-06 | 趋势（cell 均权 + coverage 门禁 + 失败纪律） | 判断「可见度在升还是降」且不误报 | 现有双期比较 + 新 cell 算法 | M | **P0** | AI Visibility 追踪 |
| F-07 | 定时调度（沿用 monitoring worker，tracker 版） | 自动周期跟踪 | `geo_monitoring_worker` + 新 tracker 领取 | L | **P0** | AI Visibility 追踪 |
| F-08 | 追踪器前端配置页（designer 出稿后实现） | 用户可操作而非纯 API | F-01 后端就绪 | M | **P0** | AI Visibility 追踪（UI） |
| F-09 | 结果/趋势前端面板（含 evidence 下载） | 可视化查看 | F-04/F-05/F-06 就绪 | M | **P0** | AI Visibility 追踪（UI） |
| F-10 | 成本估算 API（复用配额引擎，出单次/月度预估） | 跑之前知道要花多少 | 配额引擎 + 模型单价配置 | L | **P1** | 成本与配额估算 |
| F-11 | export CSV/JSON（对齐 `aiVisibilityExport` 行格式） | 导出留档/进报表 | `GEOReportJob` + 新导出行格式 | L | **P1** | AI Visibility 追踪 |
| F-12 | Prompt 生成建议（基于品牌档案/知识库生成追踪 prompt 草稿） | 免手写问题 | `GEOKnowledgeBase` + `AIModelManager` | M | **P1** | Prompt 研究 |
| F-13 | 竞品答案 gap（采样结果按竞品归属判定） | 知道「竞品被提而你没被提」的答案 | 竞品表 + `geo_ai_sources.ownership` | M | **P1** | 竞品对比 |
| F-14 | 关键词真实指标槽位化（API 契约 + 来源标记，不填假值） | 用户知道「这指标是哪来的/是否可信」 | 无（只为未来付费源留槽） | L | **P1** | 关键词研究 |
| F-15 | 浏览器自动化采样完善（L3） | 覆盖公开 AI 站点 | `browser_automation` 适配器 + 合规策略 | H | **P2** | AI Visibility 追踪（执行引擎） |
| F-16 | 多引擎/多市场维度（engines/location/language 生效 + 能力检测） | 国际化 & 引擎对比 | 新字段 + 引擎能力表 | H | **P2** | AI Visibility 追踪 |
| F-17 | 项目上下文 researchLog（防重复购买研究） | 审计与省钱 | 新表/新字段 | L | **P2** | 项目/站点上下文 |
| F-18 | Prompt Explorer 多模型试问面板（对照 OpenSEO `explore_prompt`） | 单 prompt 多模型对比答案 | `GEOAISearchAdapter` 多模型遍历 | M | **P2** | Prompt 研究 |

---

## 6. 逐条验收标准（可测试/可检查）

> 每条对应到具体接口/字段。**P0 条目验收后即形成最小可用闭环**。

### P0 验收
- [ ] `POST /api/v1/geo-promotion/ai-trackers` 创建成功后，`GET /api/v1/geo-promotion/ai-trackers/{id}` 返回 `configured=true`、`prompts[]`（含 `topic/branded`）、`engines[]`（默认 `["own_model_api"]`）。
- [ ] 同一 campaign 下重复创建同名 tracker 返回 409（唯一约束 `(user_id, campaign_id, name)`）。
- [ ] `PATCH /api/v1/geo-promotion/ai-trackers/{id}` 修改 `enabled=false` 后，`next_run_at` 不再被 worker 领取（`geo_monitoring_worker` 轮询不命中 disabled）。
- [ ] `POST .../ai-trackers/{id}/runs`（`purpose=ad_hoc`）创建 `GEOSamplingRun`，`geo_sampling_worker` 领取执行；**完成后 `GET .../runs/{run_id}/results` 的每行 `brands[].mentioned/cited` 为布尔值而非 null**（F-02 接通认定：真实路径不再恒 None）。
- [ ] 结果行的 `answer_status ∈ {answered, no_answer}`；无答案回答不计数为「未提及」（coverage 语义）。
- [ ] `GET .../runs/{run_id}/sources` 对至少一个 answered 行返回 `geo_ai_sources` 行（url/domain/title/position/ownership 非空），`ownership` 按品牌档案+竞品表正确归类 own/competitor/other（F-05）。
- [ ] `GET .../trend?days=7` 在只有一期数据时返回 `comparison=no_previous` 且 `change=null`（不编造变化）。
- [ ] 构造「本期 requested 10 / answered 8（80% < 90%）」的夹具运行：`trend.comparison=incomplete` 且 `change=null`（coverage 门禁生效）。
- [ ] 前端 `追踪器配置页` 可完成：新建 tracker、选问题集、启用/暂停；配置变更 `PATCH` 落库并在 `GET` 回读一致（F-08）。
- [ ] 前端 `结果/趋势页` 展示最近一次 run 的行级结果与趋势图；`answer` 回看展示 `answer_text` + `brands[].first_mention_offset`（F-09）。
- [ ] 全链路任意页面/接口输出中**不出现**「Appearance Rate / Mention Rate / 已被 AI 引用」等效文案；`observe` 数据仅出现在 Citation 观察区（§4 红线）。
- [ ] 所有新端点带鉴权：未登录 401；跨用户访问他人 tracker 404（用户隔离）。

### P1 验收
- [ ] `POST .../estimate-cost` 返回 `{observations, cost_usd>0, monthly_cost_usd>0, currency:"USD", warnings[]}`；每月次数 = 单次成本 × checksPerMonth（weekly=4, daily=30, monthly=1）。
- [ ] `POST .../export?format=csv` 返回 `{url, expires_at, format:"csv"}`；下载后 CSV 头为 `run_id,observation_id,prompt,engine,status,collected_at,brand_mentions,citation_urls,answer`（对齐 OpenSEO `aiVisibilityExport.ts` L43–53）。
- [ ] F-12 Prompt 生成：基于品牌档案调用模型产出 ≥3 条建议 prompt，不含品牌名（neutral）且不重复已有 prompt。
- [ ] F-13 竞品 gap：存在「竞品被提、自有品牌未提」的 answered 行时，`results` 支持按 `gap=true` 过滤返回这些行。
- [ ] F-14：`GET /api/v1/keywords/expand` 响应新增 `metrics_sources: {search_volume: null|"dataforseo"|"gsc", cpc: null|..., difficulty: "self_estimate"|...}` 字段；**不填假值**，无数据源时一律 null + 来源标记。

### P2 验收
- [ ] F-15 浏览器自动化：对配置的公开站点完成 ≥1 次真实采样，回写 `answer_text` + 解析字段，且采样受 `browser_policy` 约束（装有合规检查）。
- [ ] F-16 多引擎：`tracker.engines` 支持 ≥2 引擎，`results` 按 engine 过滤；能力检查返回 unsupported 列表。
- [ ] F-17 researchLog：记录已执行的研究（项目上下文写入），重复研究被拦截并提示「已有记录」。
- [ ] F-18 Explorer 面板：单 prompt 多模型（≥2）返回各自 answer + citations，per-model error 单独列出不阻塞他模型。

---

## 7. 本次不做（non-goals，硬约束）

- ❌ **不接 OpenSEO 服务端**（托管 MCP 或自托管均不接；不需要 `OPENSEO_API_KEY`/`DATAFORSEO_API_KEY`）。
- ❌ **不整仓合并 / fork OpenSEO**（栈错配：React19+TanStack+Cloudflare vs Vue3+FastAPI；只借鉴产品形态）。
- ❌ **不编造数值**：search volume / keyword difficulty / CPC / AI 出现率 / 引用率提升 % —— 无真实数据源一律 `null` + `data_unavailable` + 来源标记；**禁止为填表编造指标**。
- ❌ **不改任何 `.env*`**（含 `.env.example`/`backend/.env.example` 内容调整也需单独派单；本卡只读）。
- ❌ **不引入付费数据源**：本卡所有设计在无 `DATAFORSEO_API_KEY` 前提下成立；依赖付费项只标注不实现。
- ❌ **不混用四套口径**（§4）；不新增 score↔引用率换算。
- ❌ **不拆子卡**（本卡只产出需求文档；派单建议见 §8，交由编排方决定）。
- ❌ 不动现有 `geo_score`/`citation_tracker`/`keyword_research` 的既有行为（只读核对 + 增量扩展）。
- ❌ 不实现「中文 GEO 的 OpenSEO 级验证」——那是接数据源路线的事（OS 系）；本卡设计对中文采样天然可用（自有模型 API）。

---

## 8. 后续派单建议（本卡不拆，供编排方参考）

### 8.1 给 architect（拆架构，4 条）
- **A-01**：AI Visibility 数据模型设计落地——`geo_ai_trackers` / `geo_ai_tracker_prompts` / `geo_ai_observations`（或视图）/ `geo_ai_sources` 的物理实现方式、迁移脚本（Alembic）、索引与约束；决策「观测行 = 独立表 or `GEOSamplingResult` 视图」。
- **A-02**：采样解析接通方案——`geo_sampling_worker` 完成后回填 `brand_mentioned/brand_rank/has_parseable_citation` 的管线设计（提示词模式 vs 文本匹配器 `aiMentionSpans` 移植），与 `parser_version` 升级策略。
- **A-03**：追踪器 API 契约定稿——V-01~V-12 的 OpenAPI schema、错误码体系（扩展 `GEOErrorCode`）、`QuotaFeature` 扩展、与现有 geo-promotion 路由的挂接方式。
- **A-04**：趋势 cell 算法与 coverage 门禁的模块化——移植 OpenSEO `loadAiTrend` 语义（MIT 参考，不拷贝代码）为 Autograph 口径；明确与 `GEOMetricsService` 五指标的并存边界。

### 8.2 给 backend（实现，依赖 A-01~A-04）
- B-01：实现 F-01~F-07（追踪器 CRUD / 解析回填 / 手动运行 / 结果 / 答案+来源 / 趋势 / 调度）。
- B-02：实现 F-10/F-11（成本估算 / 导出），依赖 A-03。
- B-03：实现 F-12~F-14（Prompt 生成建议 / 竞品 gap / 关键词指标槽位）。
- B-04：回归保障——现有 `geo_*`/citation 测试不破（`backend/tests/`）；新端点的 pytest 用例（对齐 `test_citation_observe_api.py` 风格）。

### 8.3 给 designer（交互稿，3 个）
- D-01：AI Visibility 追踪器配置页（tracker 列表 + 问题集选择 + 周期/启停 + 引擎）。
- D-02：结果与趋势页（行级结果卡片 + 品牌提及高亮 + 来源列表 + 趋势图 + 覆盖率提示 + evidence 下载）。
- D-03：关键词指标槽位展示（指标列 + 「来源：自估/外部/不可用」标记）；以及「四套口径」在 UI 上的文案规范（§4 红线落地为文案规范）。

### 8.4 给 qa（验收，8 条 P0 全验 + P1 抽验）
- Q-01：按 §6 P0 的 12 条逐条执行（重点是「真实路径不再恒 None」「coverage 门禁」「语义红线文案」「用户隔离」）。
- Q-02：回归 `test_citation_observe_api.py` / `test_citation_verify_api.py` / geo 采样相关测试，确认本设计未破坏现有闭环。

---

## 9. 声明

- ✅ 本卡**未读任何真实密钥**：仅确认环境变量存在性（`DATAFORSEO_API_KEY`/`OPENSEO_API_KEY`/`JINA_READER_API_KEY` 均 missing）；未修改 `.env*`；文档中出现密钥一律 `[REDACTED]`/占位。
- ✅ 本卡**未改任何业务代码**（全部只读核对）。
- ✅ 本卡**未 fork / 未 push / 未 merge**；参照源码仅在 `workspace/openseo-reference/`（gitignore 排除，未入库）。
- ✅ 本卡**未编造任何指标数值**：所有 volume/KD/CPC/mention 相关判断均为「缺失」或「依赖付费数据源」。
- ✅ 全部 Autograph 现状断言来自 **2026-11-13 读码**（含 文件:行）；未引用 2026-10-25 报告的行号当现状。
- ✅ 文档不含任何真实密钥/token/DSN/连接串/口令；不含堆叠星号。

---

## 附：核对清单（执行记录）

| 核对项 | 结果 |
|---|---|
| `workspace/openseo-reference/` 可读、结构与卡面一致（tag v0.1.27, commit 4fa42c8） | ✅ |
| OpenSEO AI Visibility 工具数实测 | **14** 个（`ai-visibility-tools.ts`：generate/complete/research/get_tracker/save_tracker/estimate/set_schedule/run/get_run/get_results/get_answer/get_sources/get_trend/export）＋ `explore_prompt`（卡面写 13，实测 14，以实测为准） |
| Autograph `AICitationDetector` 5 平台 | 类与平台字典存在（`ai_citation_detector.py` L36–67），**实现为桩**，唯一路由 410（`geo_audit.py` L332–351） |
| Autograph `DATAFORSEO_API_KEY` | **missing**（环境 + 仓库 `.env*` + `settings.py` 均无） |
| Autograph saved_keywords 指标列 | 列在（`db_models.py` L336–342）恒空，无写入路径 |
| Autograph 自有 MCP 工具数 | **21**（实测，卡面写 27 有出入，以实测为准） |
| 四套口径红线 | 沿用 OS-03 结论，§4 落为禁则 |