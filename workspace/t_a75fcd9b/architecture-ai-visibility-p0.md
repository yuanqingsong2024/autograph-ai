# 架构设计文档 · Autograph 自有 AI 可见度追踪（AI Visibility Tracking）P0

> 任务卡：`t_a75fcd9b`（AI-VIS-A01～A04）｜执行人：architect｜日期：2026-11-13
> 唯一设计依据：`docs/design/ai-visibility-feature-requirements-2026-11-13.md`（AI-VIS-REQ-01）+ 林辰交接卡 `ai-visibility-p0-20261113.md`
> 基线：develop @ `53fee98911344043142143f27d5bc4a9087e9050`（执行时已复核，HEAD 一致）
> 参照语义来源：`workspace/openseo-reference/`（gitignore 排除，只读；**只移植语义，不拷贝代码**）
> 配套文件：`architecture-ai-visibility-p0-schema.md`（可直接抄进代码的 DDL / OpenAPI schema / 错误码清单，本文档 §15 有索引）

---

## 0. 执行摘要（六个架构裁决）

| # | 决策点 | 裁决 | 详见 |
|---|---|---|---|
| D-1 | **A-01** 观测行物理实现 | `geo_ai_observations` 用**独立物理表**（非视图/只读关联表） | §3.1 |
| D-2 | **L2 人工标注回写** | **不改 `GEOSamplingResult` 任何列**；标注落在 `geo_ai_observations` 的 `verification_*` 列（三态覆盖，对齐 `citation/verify`）；展示/趋势读取「覆盖后值」 | §7 |
| D-3 | **A-02 解析接通主路径** | 追踪器驱动的采样 run 走**新采样分支**，直接复用 `GEOAISearchAdapter`（其 `search()` + 提示词/`_parse_response` 模式）；普通采样 run 保持现状（`ModelAPIAdapter` 不动） | §4 |
| D-4 | **A-03 QuotaFeature** | 扩展**独立 `QuotaFeature.AI_VISIBILITY_SAMPLE = "ai_visibility_sample"`**；**禁止复用 `eeat_analyze` / `core_eeat_audit`**；档位数值未定稿 → 不编造，按现有采样配额规则（现状：采样创建端点无强制配额闸）落地 | §5.4 |
| D-5 | **A-04 趋势算法** | 移植 OpenSEO `loadAiTrend` 语义：cell = prompt×engine（P0 market 恒为品牌 locale）；`answered/expected < 0.9 → comparison=incomplete 且 change=null`；failed/no_answer 计入 coverage 永不计为「未提及」；branded prompt 不进趋势；与 `GEOMetricsService` 五指标**并存不混** | §6 |
| D-6 | **F-07 调度** | 新建独立 worker `geo_ai_visibility_worker.py`，沿用 `geo_monitoring_worker` 领取模式；`enabled=false` 的 tracker **不被领取**（过滤条件见 §8） | §8 |

**四个 A 项与验收标准全文对应关系**：A-01 → §3（数据模型 + 迁移）；A-02 → §4（管线）；A-03 → §5（API + 错误码 + 配额）；A-04 → §6（趋势）。F-07/F-05/L2 分别见 §8/§9/§7。§6 验收 12 条的架构支撑逐条见 §2.2。

---

## 1. 范围与约束

### 1.1 本轮 P0 范围（来自交接卡，冲突以 §5/§6 需求文档为准）

- F-01～F-09：追踪器 CRUD、解析接通、手动运行、结果查询、答案+来源落表、趋势、调度、前端两页（前端归 frontend/designer 卡，本卡只给后端契约与口径）。
- §0 第 9 条「来源落表=P1」与 §5/§6 冲突——**以 §5/§6 为准（F-05 来源落表是本轮 P0）**，交接卡已裁决。

### 1.2 本轮明确不做（non-goals，硬约束）

- **API**：V-11 成本估算、V-12 导出——本轮不实现。
- **功能**：F-10 成本估算、F-11 导出、F-12 Prompt 生成建议、F-13 竞品 gap、F-14 关键词真实指标槽位、F-15 浏览器自动化完善、F-16 多引擎/多市场、F-17 researchLog、F-18 Prompt Explorer。
- **集成**：不接 OpenSEO 服务端（托管/自托管均不接）、不接 DataForSEO、不需要/不索取/不写入 `OPENSEO_API_KEY` / `DATAFORSEO_API_KEY`。
- **基座红线**：不改任何 `.env*`（含 `.env.example`）；不加 MCP 工具；不复活 `ai_citation_detector.py` 的 5 平台桩（`POST /api/v1/geo-audit/citations` 已 410，实测确认）；不整仓合并/fork OpenSEO；不动现有 `geo_score` / `citation_tracker` / `keyword_research` 既有行为。
- **迁移**：不改与本功能无关的迁移期望；新迁移挂 `unify_generated_content_v1` 之后保持单头。

### 1.3 语义红线（§4 需求，落地约束全文生效）

1. ❌ 不得把 OpenSEO mentioned 比例写成 Autograph `geo_score` 的 `score/grade`。
2. ❌ 不得把 `citation/observe` 的 `status=observed` 表述为「已被某 AI 产品引用」。
3. ❌ 不得把 Autograph 自有采样五指标与 OpenSEO 口径**合并统计**或声称同源（分母/采集主体不同）。
4. ❌ 不得新增任何「score ↔ 引用率」换算字段。
5. 任何 UI 出现「已被 AI 引用」绿灯，除非证据来自 AI 答案观测且带来源。

**工程落地**（本卡 API schema 与后续文案必须遵守，具体见 §10）：
- 对外接口字段、schema 描述、前端文案均使用「**品牌提及（mentions）/ 引用来源（citations）**」表述；**禁止出现** Appearance Rate / Mention Rate / 「已被 AI 引用」等效表述（含英文缩写与等效中文）。
- `citation/observe` 的 `status=observed` 只允许出现在 Citation 观察区（`citation_tracker.py` 现有端点），AI Visibility 新端点不产生、不引用该语义。

---

## 2. 现状核实记录（2026-11-13 读码，行号以 develop @ 53fee989 为准）

### 2.1 已复核的现码事实

| 事实 | 位置（已读核实） |
|---|---|
| `GEOCampaign`（聚合根，`user_id`/`brand_profile_id`(unique)/`name`/`status`/`locale`/`target_markets`) | `backend/models/geo_trusted_models.py` L91–121；`uq_campaign_user_name` L107 |
| `GEOBrandProfile`（`canonical_name`/`website_url`(nullable)/`locale`/`aliases`(JSON)/`industry`) | 同文件 L123–141；`uq_brand_profile_user_name_locale` L139 |
| `GEOQuestionSet`（freeze + `set_hash`） | L342–374；`uq_question_set_version`/`uq_question_set_hash` L361–362 |
| `GEOQuestion`（`question_text`/`question_hash`/`intent`/`target_entity`/`is_active`） | L378–404；`uq_question_position`/`uq_question_hash` L396–397 |
| `GEOSamplingRun`（`purpose ∈ {baseline,retest,ad_hoc}`、状态机、`request_hash` 幂等 `uq_sampling_run_request_hash`） | L407–463 |
| `GEOSamplingResult`（`brand_mentioned`/`brand_rank`/`has_parseable_citation` 均 nullable；`parser_version` 非空；**无 updated_at（不可变）**；`UniqueConstraint(user_id, run_id, question_id, name="uq_sampling_result_run_question")`；`CK brand_rank IS NULL OR brand_rank > 0`） | L472–511 |
| `GEOEvidenceAttachment`（`result_id` nullable、`storage_key`、`retention_until`） | L520–551 |
| `GEOMonitoringSchedule`（`interval_rule`、`status ∈ {active,paused,completed}`、`next_run_at`、唯一 `(user_id, asset_version_id, baseline_run_id)`——非 tracker 语义） | L726–753；`uq_monitoring_schedule_unique` L746 |
| `GEOReportJob` | L818–843 |
| 真实路径恒 None：`brand_mentioned=None, brand_rank=None, has_parseable_citation=None` | `backend/services/sampling/adapters/model_api.py` L171–173（真实路径），桩路径反而有真值 L118–120 |
| 采样提示词「请以用户视角直接回答…不要引用任何外部来源」 | `model_api.py` L148–151 |
| `GEOAISearchAdapter.search`（模型自报 JSON：answer/brand_mentioned/brand_rank/has_citation/sources）；`AISearchResult.sources: list[str]` **只在内存不落库**；`_get_system_prompt` L116–131；`_build_search_prompt` L133–157；`_parse_response`（JSON → 文本启发式降级）L159–206 | `backend/services/geo_search_adapter.py` 全文件（226 行） |
| `geo_sampling_worker._next_queued_run`（`status=="queued"`）L50–60；`_process_run`（`claim_run` → `registry.get(source_type)` → 遍历 `is_active` questions → `collect_first_envelope` → `service.add_result` + `add_evidence`）L63–207；`run_sampling_worker` L210–236 | `backend/workers/geo_sampling_worker.py` |
| `SamplingEnvelope` 字段集（**无 sources 字段**、无 ai_visibility 标记） | `backend/services/sampling/adapters/base.py` L62–77 |
| `claim_due_schedule`：`status == "active" AND next_run_at <= now` → 租约（`next_run_at = now + lease_seconds`） | `backend/repositories/geo_monitoring_repository.py` L258–284 |
| `run_monitoring_worker`（5s 轮询领取 → `trigger_retest` → 推进 next_run_at） | `backend/workers/geo_monitoring_worker.py` L88–106 |
| 五指标：`mention_rate/first_recommend_rate/average_rank/citation_rate/fact_accuracy`；分母=有效样本；`denominator==0 → value=None, measured=False`；跨期 delta + `_validate_comparison`（campaign/question_set/version/hash/source/provider/platform/model 一致） | `backend/services/geo_metrics_service.py` L85–117、L156–164、L215–236 |
| `geo_promotion.py` 主 router：`prefix="/api/v1/geo-promotion"`，include 9 个子 router | `backend/routers/geo_promotion.py` L16–25 |
| `geo_promotion_sampling.py`：`router = APIRouter()`（无 prefix），端点 `/sampling/runs`（202，**无 require_quota**）等 8 个 | `geo_promotion_sampling.py` L41、L122–136、端点清单 L122/139/169/183/203/232/246/263 |
| 公共助手：`user_id`/`response`/`error(status,msg,code)`/`payload_hash`/`replay_or_conflict`/`remember_response`/`check_if_match`/`not_found`（404 防泄露）/`invalid_state`（409） | `backend/routers/geo_promotion_support.py` 全文件 |
| `GEOErrorCode`（全部 `GEO_` 前缀，含 NOT_FOUND/COMPARISON_INCOMPATIBLE/SAMPLING_CONFLICT/CREDENTIAL_NOT_CONFIGURED 等） | `backend/schemas/geo_trusted.py` L23–62 |
| `BaseResponse(success, message, data, error_code, request_id)`；`PaginatedList(items,total,limit,offset)` | `geo_trusted.py` L69–83 |
| `QuotaFeature` 枚举（含 `EEAT_ANALYZE="eeat_analyze"`、`CORE_EEAT_AUDIT="core_eeat_audit"`） | `backend/services/quota_engine.py` L111–127 |
| `_DEFAULT_PLAN_LIMITS`（free/pro/agency/enterprise；free 有 geo_score 10 等；均为 feature→int，-1 不限） | `quota_engine.py` L135–190 |
| pricing.json `quota_features.enum`（10 个）与 `by_plan`（free/pro/agency/enterprise；null=沿用量） | 仓库根 `pricing.json` L327–391 |
| `require_quota(QuotaFeature.X, mode=...)` 作为 FastAPI 依赖（`geo_score.py` L175 实例） | `backend/middleware/quota_middleware.py` L11–27 + `geo_score.py` L170–175 |
| **旧版配额** `GEOQuotaService.QUOTA_TYPES = {generation, sampling, publish}`（usage_tracker 日 token/cost，非 QuotaFeature 体系；仅工作流路径用） | `backend/services/geo_quota_service.py` L52–66 |
| `CompetitorProfile`（`user_id`, `domain`；无 website_url） | `backend/models/db_models.py` L455–482 |
| `get_current_user`（未登录/无效 → 401「请先登录」） | `backend/middleware/auth_middleware.py` L19–33 |
| `citation/verify` 三态 `unverified/user_verified/rejected`；user_verified 必须 evidence_url 或 evidence_note；非本人 404 | `backend/routers/citation_tracker.py` L948–1011（verify）、L1014+（update） |
| Alembic：40 个 versions 文件、**单头 `unify_generated_content_v1`**（`down_revision = "p1b_saved_keywords_org_v1"`）；env.py `render_as_batch=True`、PG `version_num VARCHAR(255)` | `alembic heads` 实测；`backend/alembic/versions/2026_10_29_unify_generated_content.py`；`env.py` L104–124 |
| 仓库尚未存在任何 `geo_ai_*` 模型 / GeoAI schema（搜索 0 命中） | 全仓搜索 |
| `User` 表名 `users`（`id` PK） | `db_models.py` L29–48 |

### 2.2 需求 §6 P0 12 条验收 → 架构支撑映射

| # | 验收 | 支撑 | 关键点 |
|---|---|---|---|
| 1 | 创建后 GET 返回 configured=true/prompts/engines | §3 表 A/B + §5 V-01/V-03 | `engines` 默认 `["own_model_api"]`；prompts 创建时从冻结问题集生成 |
| 2 | 同名 tracker 409 | §3 表 A 唯一约束 `(user_id, campaign_id, name)` + §5 错误码 `GEO_AI_TRACKER_CONFLICT` | DB 约束兜底 + 服务预检 |
| 3 | enabled=false 不被领取 | §8 claim 过滤 `enabled == True AND next_run_at <= now` | 新 tracker worker |
| 4 | ad_hoc run 后 brands 为布尔非 null | §4 主路径（GEOAISearchAdapter）+ §3 表 C + §7 覆盖 | 解析失败降级策略见 §4.4 |
| 5 | answer_status ∈ {answered,no_answer}，无答案不计数为未提及 | §4.5 + §6.2 | failed/no_answer 只进 coverage |
| 6 | sources 返回 url/domain/title/position/ownership 非空 | §3 表 D + §4.5 + §9 | ownership 归类 |
| 7 | 只有一期 → comparison=no_previous 且 change=null | §6.3 状态机 | 不编造变化 |
| 8 | 10 requested / 8 answered → incomplete + change=null | §6.2 coverage 门禁 | MIN_COVERAGE=0.9 |
| 9 | 前端配置页（F-08） | 契约见 §5，UI 归 designer/frontend | — |
| 10 | 前端结果/趋势页 + first_mention_offset（F-09） | §5 V-07/V-08 + §4.6 span 计算 | first_mention_offset 由轻量文本匹配给出（判定主路径仍是提示词，见 §4.6 的边界说明） |
| 11 | 全链路无红线文案；observe 只进 Citation 观察区 | §10 | schema 描述/字段名一并遵守 |
| 12 | 401 / 跨用户 404 | §11 | 全部 `Depends(get_current_user)`；`not_found()` 防泄露 |

---

## 3. A-01 · 数据模型落地

### 3.1 裁决：`geo_ai_observations` 用**独立物理表**（非视图/只读关联表）

**结论：物理表**。理由（对齐验收标准给定要点）：

1. **避免双写、单一事实源**：`GEOSamplingResult` 是采样层的不可变原始事实（答案哈希/证据/采样源），由采样 worker 写入；`geo_ai_observations` 是产品层的「观测视图 + 判定快照 + 标注载体」，由 AI Visibility 执行服务写入。观测行**不复制 `answer_text`**——答案与证据仍唯一存于 `GEOSamplingResult` / `GEOEvidenceAttachment`，观测行只持有 `result_id` 外键。两表写入路径不同、事实维度不同，不存在「同一事实写两遍」。
2. **承载可变标注状态**：L2 人工核实（三态 `unverified/user_verified/rejected`）是**可更新的产品层判定**；`GEOSamplingResult` 不可变（无 updated_at）且「回写」会被拒绝；视图无法承载更新；物理观测表可以（其不可变部分——解析快照、来源——由写入纪律保证只写一次）。
3. **可索引与约束**：需要 `(user_id, tracker_id, run_id, status)` 过滤索引、`(user_id, run_id, prompt_id, engine)` 唯一约束——物理表可表达，视图不能。
4. **FK 支撑**：`geo_ai_sources.observation_id` 必须 FK 到观测表主键；视图不能作为 FK 目标。
5. **生命周期解耦**：观测行可随 tracker 运行批量产生/冻结，与采样原始表解耦；未来多引擎（F-16）时 1 run 可投影 N 个观测行（engine 维度），物理表天然支持。
6. **趋势/展示计算路径简单**：趋势按观测行聚合，无需每次 join 视图复杂条件。

**职责边界（写入纪律）**：
- 采样层（现有代码）= 写 `GEOSamplingResult` + `GEOEvidenceAttachment`，一行不改（除了 §4 新采样分支会**并行写** 这两张表——仍是同一采样事实，由新分支一次性写入，非双写）。
- 产品层（新代码）= 写 `geo_ai_trackers` / `geo_ai_tracker_prompts` / `geo_ai_observations` / `geo_ai_sources`。
- 观测行字段分两类：**不可变判定快照**（brand_mentioned/brand_rank/citation_count/parse_quality/parser_version——写入后不改）与**可变标注**（verification_*——L2 覆盖，可改）。downgrade 语义见 §3.4。

### 3.2 四张新表完整字段清单

> 类型风格对齐 `geo_trusted_models.py`（整数 PK、直接保存 user_id、FK `ondelete=RESTRICT`、JSON 顶层 schema_version、时间 UTC）。`naming`：表名 `geo_ai_trackers` 等；索引名 `ix_...`、唯一约束 `uq_...`、检查约束 `ck_...` 与现有风格一致。

#### 表 A：`geo_ai_trackers`（追踪器）

| 列名 | 类型 | nullable | 默认 | FK / 说明 |
|---|---|---|---|---|
| `id` | Integer PK autoincrement | 否 | — | |
| `user_id` | Integer | 否 | — | FK → `users.id` (RESTRICT)，index |
| `campaign_id` | Integer | 否 | — | FK → `geo_campaigns.id` (RESTRICT) |
| `brand_profile_id` | Integer | 否 | — | FK → `geo_brand_profiles.id` (RESTRICT)；自有品牌身份 |
| `name` | String(200) | 否 | — | 追踪器名称 |
| `engines` | JSON | 否 | `["own_model_api"]` | `{"schema_version":1, "engines":[...]}`；P0 仅 `own_model_api`，其余引擎槽位保留（chatgpt/gemini/claude/perplexity/google_ai_overview 属 F-16，本轮不得写库） |
| `location_code` | Integer | 是 | NULL | 市场国家（预留）；NULL = 品牌 locale（P0 恒 NULL） |
| `language_code` | String(16) | 是 | NULL | 市场语言（预留）；P0 恒 NULL |
| `schedule_interval` | String(16) | 否 | `weekly` | `daily/weekly/monthly` |
| `enabled` | Boolean | 否 | `true` | 开关 |
| `next_run_at` | DateTime(tz) | 是 | NULL | 下次运行（创建时 = now + 1 个 interval，首个 check 一周后） |
| `last_run_id` | Integer | 是 | NULL | FK → `geo_sampling_runs.id` (SET NULL) |
| `last_skip_reason` | String(64) | 是 | NULL | `INSUFFICIENT_CREDITS` 等 |
| `created_at` / `updated_at` | DateTime(tz) | 否 | now/onupdate | 可变表（含 updated_at，与 monitoring schedule 风格一致） |

**约束**：
- `UniqueConstraint("user_id", "campaign_id", "name", name="uq_ai_tracker_user_campaign_name")` → 验收 2 的 409 根
- `Index("ix_ai_tracker_pickup", "user_id", "enabled", "next_run_at")` → F-07 领取
- `CheckConstraint("schedule_interval IN ('daily','weekly','monthly')", name="ck_ai_tracker_schedule_interval")`
- `CheckConstraint("enabled IN (0,1)", name="ck_ai_tracker_enabled")`（SQLite/PG 布尔约束按 dialect，可选）

#### 表 B：`geo_ai_tracker_prompts`（追踪器 × 问题桥接）

| 列名 | 类型 | nullable | 默认 | FK / 说明 |
|---|---|---|---|---|
| `id` | Integer PK | 否 | — | |
| `user_id` | Integer | 否 | — | FK → `users.id` (RESTRICT)，index |
| `tracker_id` | Integer | 否 | — | FK → `geo_ai_trackers.id` (RESTRICT) |
| `question_id` | Integer | 否 | — | FK → `geo_questions.id` (RESTRICT)。**不复制问题文本**：frozen set 的 `question_hash` 保证同一措辞（与 OpenSEO「改文本=新问题」语义等价，Autograph 更强：freeze 后不可改） |
| `topic` | String(100) | 否 | `General` | 主题分组（需求默认 General） |
| `branded` | Boolean | 否 | `false` | 创建时判定（§6.5） |
| `paused` | Boolean | 否 | `false` | 暂停（不参与新 run） |
| `archived` | Boolean | 否 | `false` | 归档（不参与新 run；历史观测行保留） |
| `created_at` / `updated_at` | DateTime(tz) | 否 | now/onupdate | 可变表 |

**约束**：`UniqueConstraint("user_id", "tracker_id", "question_id", name="uq_ai_tracker_prompt")`；`Index("ix_ai_tracker_prompt_active", "user_id", "tracker_id", "paused", "archived")`。

#### 表 C：`geo_ai_observations`（观测行，**物理表**，一次 prompt×engine×run）

| 列名 | 类型 | nullable | 默认 | FK / 说明 |
|---|---|---|---|---|
| `id` | Integer PK | 否 | — | |
| `user_id` | Integer | 否 | — | FK → `users.id` (RESTRICT)，index |
| `tracker_id` | Integer | 否 | — | FK → `geo_ai_trackers.id` (RESTRICT) |
| `run_id` | Integer | 否 | — | FK → `geo_sampling_runs.id` (RESTRICT) |
| `prompt_id` | Integer | 否 | — | FK → `geo_ai_tracker_prompts.id` (RESTRICT) |
| `question_id` | Integer | 否 | — | FK → `geo_questions.id` (RESTRICT)；冗余自 prompt 便于直接 join 结果 |
| `result_id` | Integer | 是 | NULL | FK → `geo_sampling_results.id` (SET NULL)；failed/no_answer 可 NULL。**答案文本不复制，由此引用** |
| `engine` | String(64) | 否 | `own_model_api` | cell 维度的引擎槽位（P0 恒 `own_model_api`；模型细节在 result.provider/model） |
| `status` | String(24) | 否 | `pending` | `pending/completed/failed`（观测状态机，与采样结果状态机映射） |
| `answer_status` | String(16) | 是 | NULL | `answered/no_answer`（completed 时非空） |
| `brand_mentioned` | Boolean | 是 | NULL | **判定快照**（不可变），completed+answered 时布尔（§4.4 降级保证）；L2 覆盖后展示见 §7 |
| `brand_rank` | Integer | 是 | NULL | 判定快照；未提及为 NULL；CK `brand_rank IS NULL OR brand_rank > 0` |
| `citation_count` | Integer | 否 | 0 | 判定快照；引用来源数（pc 为 sources 中 ownership=own 数，见 §6.3） |
| `parse_quality` | String(16) | 否 | `none` | `structured/fallback/unknown`（模型 JSON 成功 / 文本启发式 / 无法判定） |
| `parser_version` | String(64) | 否 | `ai-visibility-v1` | 与 `GEOSamplingResult.parser_version` 同值来源 |
| `collected_at` | DateTime(tz) | 是 | NULL | completed 时写入 |
| `error` | String(64) | 是 | NULL | 稳定错误码（如 `RATE_LIMITED`），failed 时非空 |
| `verification_status` | String(24) | 否 | `unverified` | L2 标注（可变）：`unverified/user_verified/rejected` |
| `verification_evidence_url` | String(1000) | 是 | NULL | user_verified 时必须 |
| `verification_note` | Text | 是 | NULL | user_verified 时 evidence_url 或 note 至少一个 |
| `verification_platform` | String(100) | 是 | NULL | 对齐 citation verify |
| `verified_by` | Integer | 是 | NULL | FK → `users.id` (SET NULL) |
| `verified_at` | DateTime(tz) | 是 | NULL | |
| `created_at` | DateTime(tz) | 否 | now | |
| `updated_at` | DateTime(tz) | 否 | now/onupdate | 仅标注变更触发 |

**约束**：
- `UniqueConstraint("user_id", "run_id", "prompt_id", "engine", name="uq_ai_observation_run_prompt_engine")` → 一个 run 内同一 prompt×engine 至多一行
- `Index("ix_ai_observation_run_status", "user_id", "run_id", "status")`
- `Index("ix_ai_observation_tracker_time", "user_id", "tracker_id", "collected_at")`
- `Index("ix_ai_observation_source", "user_id", "source_type", "platform", "model")`（冗余自 result，为趋势 engine 聚合预留；P0 可建）
- `CheckConstraint("status IN ('pending','completed','failed')", name="ck_ai_observation_status")`
- `CheckConstraint("answer_status IS NULL OR answer_status IN ('answered','no_answer')", name="ck_ai_observation_answer_status")`
- `CheckConstraint("verification_status IN ('unverified','user_verified','rejected')", name="ck_ai_observation_verification_status")`
- `CheckConstraint("parse_quality IN ('structured','fallback','unknown','none')", name="ck_ai_observation_parse_quality")`

#### 表 D：`geo_ai_sources`（来源，被引页面）

| 列名 | 类型 | nullable | 默认 | FK / 说明 |
|---|---|---|---|---|
| `id` | Integer PK | 否 | — | |
| `user_id` | Integer | 否 | — | FK → `users.id` (RESTRICT)，index |
| `observation_id` | Integer | 否 | — | FK → `geo_ai_observations.id` (RESTRICT) |
| `run_id` | Integer | 否 | — | FK → `geo_sampling_runs.id` (RESTRICT)；冗余便于查询 |
| `url` | String(1000) | 否 | — | 归一化 URL（§4.5） |
| `domain` | String(253) | 否 | — | urlparse 提取 |
| `title` | String(500) | 是 | NULL | 模型自报或 NULL |
| `position` | Integer | 是 | NULL | 模型自报推荐位；CK NULL 或 >0 |
| `ownership` | String(16) | 否 | `other` | `own/competitor/other`（§9） |
| `detected_by` | String(16) | 否 | `model_report` | `model_report/text_fallback` |
| `created_at` | DateTime(tz) | 否 | now | 不可变（无 updated_at） |

**约束**：`UniqueConstraint("user_id", "observation_id", "url", name="uq_ai_source_observation_url")`；`Index("ix_ai_source_observation", "user_id", "observation_id")`；`Index("ix_ai_source_domain", "user_id", "domain")`；`Index("ix_ai_source_ownership", "user_id", "ownership")`；`CheckConstraint("ownership IN ('own','competitor','other')", name="ck_ai_source_ownership")`。

### 3.3 与其他表的关联图

```mermaid
erDiagram
    GEO_CAMPAIGN ||--o{ GEO_AI_TRACKER : "campaign_id"
    GEO_BRAND_PROFILE ||--o{ GEO_AI_TRACKER : "brand_profile_id"
    GEO_AI_TRACKER ||--o{ GEO_AI_TRACKER_PROMPT : "tracker_id"
    GEO_QUESTION ||--o{ GEO_AI_TRACKER_PROMPT : "question_id"
    GEO_AI_TRACKER ||--o{ GEO_AI_OBSERVATION : "tracker_id"
    GEOSAMPLING_RUN ||--o{ GEO_AI_OBSERVATION : "run_id"
    GEOSAMPLING_RUN ||--o{ GEOSAMPLING_RESULT : "run_id"
    GEO_AI_TRACKER_PROMPT ||--o{ GEO_AI_OBSERVATION : "prompt_id"
    GEOSAMPLING_RESULT ||--o| GEO_AI_OBSERVATION : "result_id"
    GEO_AI_OBSERVATION ||--o{ GEO_AI_SOURCE : "observation_id"
```
- `GEOSamplingResult` 仍由采样层写入（不可变）；观测行通过 `result_id` 读 `answer_text` / 证据，**不复制**。
- tracker 的 `last_run_id` 指向最近的 `GEOSamplingRun`（与 monitoring schedule 的 `last_run_id` 同模式）。

### 3.4 Alembic 迁移方案

**迁移文件**：`backend/alembic/versions/2026_11_13_geo_ai_visibility_p0.py`

- `revision = "geo_ai_visibility_p0_v1"`
- `down_revision = "unify_generated_content_v1"`（当前唯一 head，`alembic heads` 实测）
- `branch_labels = None`、`depends_on = None`
- **手工编写**（创建 4 张新表，不涉及既有表 alter，避免 autogenerate 漂移）；可用 `sa.Column` 直接写 DDL。表创建顺序：`geo_ai_trackers` → `geo_ai_tracker_prompts` → `geo_ai_observations` → `geo_ai_sources`（先父后子）。
- **downgrade 语义**：`drop_table` 逆序（sources → observations → tracker_prompts → trackers）。本功能尚未发布，无用户数据；与 `unify_generated_content_v1` 的 no-op downgrade（保护用户数据）不同，此处 drop 安全。文档标注：若将来已上线，downgrade 需先做数据导出手工确认。
- **不动现有迁移期望**：不改任何既有 versions 文件；不重排链；`alembic heads` 保持单头 `geo_ai_visibility_p0_v1`。
- **env.py 补充（推荐，可选但防 `alembic check` 漂移）**：`backend/alembic/env.py` 的 import 段追加 `from backend.models.geo_trusted_models import GEOAITracker, GEOAITrackerPrompt, GEOAIObservation, GEOAISource  # noqa: F401`，使 `Base.metadata` 注册新表（现有 env.py 未 import geo_trusted_models，新迁移为手工编写不依赖它；加 import 仅为未来 autogenerate/check 一致性）。
- 模型文件：4 个新模型类追加到 `backend/models/geo_trusted_models.py` 末尾（继承 `db_models.Base`），同步更新 `__all__`；不加入 `GEO_TRUSTED_TABLES` 元组（该元组是「设计第 6 节规定的表名」，历史迁移 `bd5a042d4d5c` 用它做 downgrade 循环，新表由新迁移自行管理）。

---

## 4. A-02 · 采样解析接通方案（F-02 / F-05）

### 4.1 设计原则

- **主路径（硬性）**：追踪器驱动的采样 run 直接复用 **`GEOAISearchAdapter` 提示词模式**——即 `geo_search_adapter.py` 已可解析的路径（`search()` → `_build_search_prompt` + 要求模型自报 JSON `{answer, brand_mentioned, brand_rank, has_citation, sources}` → `_parse_response`，L116–206 实测可解析）。**禁止**把独立文本匹配器作为本轮唯一方案；**禁止**为解析接付费第三方。
- **隔离红线**：`ModelAPIAdapter`（`sampling/adapters/model_api.py`）**不改**；普通采样 run（非追踪器驱动）行为保持现状——它的真实路径仍产出 None（现状），**不把「现有 geo 采样闭环」行为改掉**。追踪器闭环是**并行新增分支**。
- 一次模型调用同时产出答案 + 字段（不二次调用模型补解析）。

### 4.2 执行引擎分层（对齐需求 §3.3）

| 层 | 来源 | P0 状态 | 本卡职责 |
|---|---|---|---|
| L1 自有模型 API 采样（主路径） | `ModelManagerAIAdapter` + **`GEOAISearchAdapter` 提示词模式** | **P0 启用** | §4.3–4.6 |
| L2 人工核实 + 标注（兜底/校准） | 用户/QA 标注 | **P0 接口口径**（§7）；完整标注 UI 视排期，回执说明 | §7 |
| L3 浏览器自动化 | `browser_automation` 适配器 | P1 完善 | 本轮不做 |
| L4 通用网页检索观察 | `citation/observe`（Jina） | 已有实现；**语义隔离** | 不并入 AI Visibility |

### 4.3 管线设计（调用点）

```
V-05 POST /ai-trackers/{id}/runs          §5 新端点
   │  require_quota(AI_VISIBILITY_SAMPLE)   §5.4
   ▼
GEOSamplingService.create_run(...)         复用现有服务（frozen 校验 / request_hash 幂等）
   │  config_snapshot: {"schema_version":1, "adapter_config_ref":"ai_visibility",
   │                    "ai_visibility":{"tracker_id":ID, "engines":["own_model_api"]}}
   │  + 预建 geo_ai_observations（status=pending，每个 active prompt 一行）   ← 新服务 GeoAIVisibilityService
   ▼
geo_sampling_worker 领取 run（现有 _next_queued_run 不变）
   │
   ├── run.config_snapshot.ai_visibility 不存在 → 现有 _process_run（全量 questions，行为不变）
   │
   └── run.config_snapshot.ai_visibility 存在 → 新分支 _process_ai_visibility_run（§4.4）
```

**调用点逐句**：
1. `geo_sampling_worker._process_run`（`backend/workers/geo_sampling_worker.py` L63）在 `registry.get(run.source_type)` 之后加一次判断：`snapshot = run.config_snapshot or {}; if snapshot.get("ai_visibility"): 执行新分支`。
2. 新分支放在 `backend/services/geo_ai_visibility_service.py`（新服务）：
   - 遍历该 run 的 `geo_ai_observations`（status=pending，按 prompt 的 `paused/archived=False` 过滤——注意：预建时已过滤，这里只需 status=pending）。
   - 对每个 observation：构造 `GEOAISearchAdapter.search(query=question.question_text, brand_name=GEOBrandProfile.canonical_name, context={competitors, products, industry})`（context 来自品牌档案/竞品表，参照 `_build_search_prompt` 已支持的能力）。
   - 结果落库（单次事务内完成 ①–④）：
     1. 写 `GEOSamplingResult`（`service.add_result`，**品牌字段直接带真值**，`parser_version=AI_VISIBILITY_PARSER_VERSION`，status="succeeded"/"failed"/"unparseable" 按 §4.4）；
     2. 写/更新 `geo_ai_observations`（status、answer_status、判定快照、parse_quality、collected_at、error、result_id）；
     3. 写 `geo_ai_sources`（§4.5）；
     4. 证据由现有 `add_evidence` 写（raw_response JSON）。
   - run 收尾复用现有 `update_run_status`（succeeded/partial_failed/failed）。
3. `GEOAISearchAdapter` **不落库问题不变**：它仍是无状态适配器；落库由新服务完成。`AISearchResult.sources` 从内存打到 `geo_ai_sources` 表——正是 P0-B「来源落表」接通点。

### 4.4 失败降级与字段取值（回答验收 4：brands[].mentioned/cited 必须布尔，不能恒 null）

对每个观测行，`brand_mentioned` / `citation_count` 的取值路径：

| 路径 | 条件 | brand_mentioned | citation_count | parse_quality |
|---|---|---|---|---|
| structured | 模型返回合法 JSON（`_parse_response` 成功） | `data.brand_mentioned`（bool） | `len(有效 sources)` | `structured` |
| fallback | JSON 失败 → 文本启发式（`_parse_response` 降级：品牌名子串 + 来源标志 + URL 正则） | 启发式命中与否（bool） | URL 命中数 | `fallback` |
| unknown | answer 存在但既无 JSON 也无启发式可判定 | `False`（**不允许 null**） | 0 | `unknown`（`raw_metadata.parse_note="无法判定，等待 L2 人工核实"`） |
| failed / no_answer | 调用失败 / 空回答 | 不适用（observation.status=failed；result.status=failed/unparseable） | 0 | `none` |

**规则**：
- **不允许 null**：completed+answered 的观测行，`brand_mentioned`/`citation_count`/观测行快照全部布尔/整数（验收 4）。`brand_rank` 允许 null（未提及/无法判定时 null，沿用现有 `ck_sampling_result_rank` 语义）。
- **unknown 的语义纪律**：值落 `False` 是「展示层最小保守值」，**不等于「未提及」**——由 `parse_quality=unknown` 标记 + L2 可纠正（§7）；趋势覆盖纪律见 §6.2（failed/no_answer 永不视为缺席；unknown 视为 answered 但 no mention，因为它是「有答案但不可判」，不算缺席）。
- 采集异常映射复用 `model_api.py` 的 `ERROR_MAP`（`RATE_LIMITED/TIMEOUT/CREDENTIAL_INVALID/...`），error 落 observation.error + result.error_code。

### 4.5 sources 抽取与落表时机

- **时机**：与观测行回填**同一事务**（§4.3 步骤 2–3 一起提交），保证观测行与来源原子可见。
- **来源来源**：① 模型自报 JSON `sources` 数组（可含 URL 或来源名）；② 文本启发式兜底（`_parse_response` 的 URL 正则提取）。
- **入库过滤**：
  - URL 归一化：`urllib.parse` 处理（scheme 补齐 `https://` 当缺省、去 fragment、`www.` 前缀保留在 host 去重判定时忽略、小写 host）；
  - 非 URL 条目（如纯来源名「维基百科」）不入库（验收 6 要求 url/domain 非空）；
  - `domain = hostname`（小写、去 `www.`）；`title = 模型自报 title ?? NULL`；`position = 数组序号或模型自报`（1-based）；
  - 同 `(user_id, observation_id, url)` 去重（唯一约束兜底）。
- **ownership 归类**：写入时即时计算（§9），存入 `ownership` 列。
- **counting**：`citation_count = 该观测行 sources 中 `ownership='own'` 的行数`（对齐 OpenSEO「cited = 答案链接到自有域名」语义，§6.3）；`has_parseable_citation`（GEOSamplingResult 列）= 结构化路径 `data.has_citation` 或 sources 非空。

### 4.6 parser_version 取值与升级策略

- **取值**：新常量 `AI_VISIBILITY_PARSER_VERSION = "ai-visibility-v1"`（放 `geo_ai_visibility_service.py` 或 `geo_trusted_models.py` 常量区）。`GEOSamplingResult.parser_version` 与 `geo_ai_observations.parser_version` 同值。
- **语义**：`ai-visibility-v{n}` = 该行字段来自「AI Visibility 解析管线」第 n 版提示词/解析逻辑。与现有 `"1.0"`（ModelAPIAdapter 默认行）区分——**普通采样 run 的 parser_version="1.0" 与追踪器 run 的 "ai-visibility-v1" 并存**，互不影响。
- **升级策略**：改提示词模板或解析逻辑 → 版本号 +1（如 `ai-visibility-v2`）。**旧行不改**（GEOSamplingResult 不可变；观测行判定快照也遵守只写一次的纪律），新 run 用新版本；跨版本趋势置信提示（`parse_quality` 联合判断）留给 P1。版本常量集中定义，禁止散落字符串。
- **span / first_mention_offset**：判定主路径是提示词模式，但验收 10 需要 `first_mention_offset`。实现用一个**独立的轻量展示层匹配器**（仅计算 span，不参与判定）：对 `answer_text` 做 NFD 归一 + 词边界匹配 `canonical_name + aliases`，排除 URL/email（语义对应 OpenSEO `aiMentionSpans`，**只移植判定语义，不拷贝代码**）。该匹配器输出 `brand_mentions_spans[]`，仅用于 V-08 展示；**不**作为 brand_mentioned 的判定来源（避免与 §1.3 语义红线冲突、避免「文本匹配＝判定」的歧义）。

---

## 5. A-03 · 追踪器 API 契约定稿

### 5.1 挂接方式

- 新建 `backend/routers/geo_ai_visibility.py`：`router = APIRouter()`（无 prefix，与 `geo_promotion_sampling.py` 同风格），端点路径 `@router.post("/ai-trackers")` 等 → 在 `backend/routers/geo_promotion.py`（L16–25）`include_router` 追加一行，统一挂到 `/api/v1/geo-promotion`。
- 使用 `geo_promotion_support` 公共助手：`user_id/response/error/not_found/invalid_state`；写端点按需用 `payload_hash/replay_or_conflict/remember_response`（幂等风格与现有端点一致）。
- Schema 定义：**新增 `backend/schemas/geo_ai_visibility.py`**（Pydantic），错误码扩展追加在 `backend/schemas/geo_trusted.py` 的 `GEOErrorCode` 类内（保持现有文件单一错误码源）。完整 schema（可直接抄）见 `architecture-ai-visibility-p0-schema.md`。
- 服务：新增 `backend/services/geo_ai_visibility_service.py`（tracker CRUD + run 编排 + 观测/来源读取 + 趋势计算入口）与 `backend/repositories/geo_ai_visibility_repository.py`（查询/领取）。

### 5.2 端点清单（V-01～V-10，对应需求 §3.2）

| # | 方法 & 路径（均在 `/api/v1/geo-promotion` 下） | 请求（data 外包装：无 body 的用 query） | 响应 data | 状态码/错误 |
|---|---|---|---|---|
| V-01 | `POST /ai-trackers` | `{campaign_id, brand_profile_id?, name, question_set_id, engines?=["own_model_api"], schedule_interval?="weekly"}` | `{tracker: GeoAITrackerOut, created: N}`（N=生成的 prompt 数） | 201；409 `GEO_AI_TRACKER_CONFLICT`（同名）、`GEO_QUESTION_SET_CONFLICT`（问题集不属于 campaign）；422 `GEO_AI_VISIBILITY_UNSUPPORTED`（engines 含 P0 不支持值） |
| V-02 | `GET /ai-trackers` | `limit/offset/campaign_id?` | `{trackers: [GeoAITrackerOut], total, limit, offset}` | 200 |
| V-03 | `GET /ai-trackers/{tracker_id}` | — | `{configured: bool, tracker, topics[], prompts[], brands[], engines[], recent_runs[]}` | 200；跨用户/不存在 404 `GEO_NOT_FOUND` |
| V-04 | `PATCH /ai-trackers/{tracker_id}` | `{enabled?, engines?, schedule_interval?, prompt_patches?[{question_id, topic, paused, archived}]}` | `{tracker, updated, skipped}` | 200；404；409 `GEO_AI_TRACKER_INVALID_STATE`（如 engines 空） |
| V-05 | `POST /ai-trackers/{tracker_id}/runs` | `{purpose?="ad_hoc", max_cost?}` | `{run: {id, status, purpose, total_count, created_at}}` | 202；404；409 `GEO_AI_TRACKER_NOT_CONFIGURED`（无 active prompts / engines 空）、`GEO_AI_TRACKER_RUN_IN_PROGRESS`（已有 queued/running run）、`GEO_SAMPLING_INVALID_STATE`（问题集未冻结，复用现有 create_run）；429/403 配额（`require_quota`） |
| V-06 | `GET /ai-trackers/{tracker_id}/runs` | `limit/offset` | `{runs: [{id, status, trigger, expected, completed, failed, pending}], total}` | 200 |
| V-07 | `GET /ai-trackers/{tracker_id}/runs/{run_id}/results` | `engine?, topic?, brand_scope?=neutral/branded/all` | `{rows: [GeoAIObservationOut], coverage: {expected, completed, no_answer, failed, pending}, summaries: [GeoAIBrandSummary]}` | 200；404 |
| V-08 | `GET /ai-trackers/{tracker_id}/runs/{run_id}/answers/{observation_id}` | — | `{observation, answer_text, sources[], brand_mentions_spans[]}` | 200；404 |
| V-09 | `GET /ai-trackers/{tracker_id}/runs/{run_id}/sources` | `group_by?=url/domain, ownership?=all/own/competitor/other` | `{rows: [GeoAISourceOut], total}` | 200；404 |
| V-10 | `GET /ai-trackers/{tracker_id}/trend` | `days?=7/28/90` | 见 §6（GeoAITrendOut） | 200；404 |

> V-01 的 `brand_profile_id` 缺省时取 `GEOCampaign.brand_profile_id`（campaign 已绑唯一品牌档案）；`created` = 创建时从问题集 active questions 生成的 prompt 数。V-11/V-12 **本轮不实现**（保持 404 即可，不做 stub）。

### 5.3 错误码扩展（追加到 `GEOErrorCode`）

| 新错误码 | HTTP | 语义 |
|---|---|---|
| `GEO_AI_TRACKER_CONFLICT = "GEO_AI_TRACKER_CONFLICT"` | 409 | 同 campaign 下 tracker 重名 / prompt 重复绑定（验收 2） |
| `GEO_AI_TRACKER_NOT_CONFIGURED = "GEO_AI_TRACKER_NOT_CONFIGURED"` | 409 | 无 active prompts 或 engines 空时发起 run（对齐 OpenSEO `TRACKER_REQUIRED`） |
| `GEO_AI_TRACKER_RUN_IN_PROGRESS = "GEO_AI_TRACKER_RUN_IN_PROGRESS"` | 409 | 该 tracker 已有 queued/running run（同时仅 1 个 active run，对齐 OpenSEO `RUN_IN_PROGRESS`） |
| `GEO_AI_TRACKER_INVALID_STATE = "GEO_AI_TRACKER_INVALID_STATE"` | 409 | 其余状态机冲突（如 patch engines 为空、对已归档 tracker 操作） |
| `GEO_AI_VISIBILITY_UNSUPPORTED = "GEO_AI_VISIBILITY_UNSUPPORTED"` | 422 | engines/location/language 使用了 P0 不支持的枚举（如 `chatgpt`） |
| `GEO_AI_OBSERVATION_INVALID = "GEO_AI_OBSERVATION_INVALID"` | 422 | L2 标注状态非法 / user_verified 缺证据（对齐 citation verify 422） |
| 401 未登录 | 401 | 由 `auth_middleware.get_current_user` 统一返回（`detail="请先登录"`），**不新增错误码** |
| 跨用户/不存在 | 404 | 一律 `not_found()` → `GEO_NOT_FOUND`（复用，防存在性泄露，**不返回 403**） |

### 5.4 QuotaFeature 裁决（D-4）

**结论：扩展独立 `QuotaFeature.AI_VISIBILITY_SAMPLE = "ai_visibility_sample"`。**

- **现状事实（已核实）**：现有 GEO 采样创建端点（`POST /geo-promotion/sampling/runs`，`geo_promotion_sampling.py` L122–136）**未挂任何 `require_quota`**；`geo-sampling/search` 同样无配额闸。「现有采样配额规则」= **无强制频次闸**（旧 `GEOQuotaService.QUOTA_TYPES["sampling"]` 是 usage_tracker 日 token/cost 体系，仅工作流路径使用，与 QuotaFeature 体系不同源，不做复用）。
- **为什么不复用**：
  - 禁止复用 `eeat_analyze` / `core_eeat_audit`（交接卡硬约束）——它们是 CORE-EEAT 审计与评分维度；
  - 不复用 `AI_GENERATION`（语义是内容生成次数，不是采样查询次数）；
  - 不复用旧 `GEOQuotaService.sampling`（非 QuotaFeature 枚举，无法走 `require_quota` 依赖注入与 pricing.json 派生）。
- **改动两处（数值不编造）**：
  1. `backend/services/quota_engine.py`：`QuotaFeature` 枚举加 `AI_VISIBILITY_SAMPLE = "ai_visibility_sample"`；`_DEFAULT_PLAN_LIMITS` 各 plan 追加 `"ai_visibility_sample": -1`（**-1 = 不限，与现状「采样无强制闸」一致**，不引入新档位数字）。
  2. 仓库根 `pricing.json`：`quota_features.enum` 加 `"ai_visibility_sample"`；`by_plan` 各档加 `"ai_visibility_sample": null`（**null = 定稿未规定，沿用 quota_engine 存量默认**——符合 `_load_pricing_derived_limits` 的 null 语义，L193–218 已核实）。
- **挂接**：V-05 端点 `quota: QuotaInfo = Depends(require_quota(QuotaFeature.AI_VISIBILITY_SAMPLE))`（mode 默认，即创建 run 即扣 1 次；manual 模式语义不适合「run 一旦创建必执行」，用默认扣减）。F-07 调度 worker 触发前**检查**（`quota_engine` 查询剩余额度），不足 → `last_skip_reason="INSUFFICIENT_CREDITS"` + 推进 `next_run_at`（对齐 OpenSEO Q-02 语义，表 A 已有该列）。
- **回执口径**：本卡回执写明「配额 feature = `ai_visibility_sample`，档位数值未定稿，P0 按 -1（不限，等同现有采样无强制闸）+ pricing.json null 落地」。

---

## 6. A-04 · 趋势 cell 算法与 coverage 门禁（F-06）

> 移植 OpenSEO `loadAiTrend`（`workspace/openseo-reference/src/server/features/ai-visibility/services/aiVisibilityTrend.ts`）**语义**到 Autograph 口径；**只移植语义，不拷贝代码**。以下全部为语义化描述。

### 6.1 cell 定义

- **cell = `prompt_id × engine × market × brand_identity`**（P0 内 market 恒为品牌 locale、brand_identity 恒为品牌档案 → **cell = prompt × engine**）。
- market：`location_code/language_code` 均 NULL 时取品牌档案 `locale`（`GEOBrandProfile.locale`）；P0 不落库 market 维度，但 cellKey 语义预留（未来 F-16 启用时按 location/language 扩展）。
- brand_identity：`canonical_name + aliases + website 域名`（品牌档案）。
- **cellKey 语义**（在服务内构造，不落冗余列）：`[prompt_id, engine, brand 标识].join("|")`。

### 6.2 coverage 与失败纪律

- 每期（current/previous）对**非 branded 观测行**统计：

| 指标 | 定义 |
|---|---|
| `runs` | 该期 run 数 |
| `expected` | 该期非 branded 观测行总数（含 failed/no_answer） |
| `answered` | `status=completed AND answer_status=answered` 行数 |
| `no_answer` | `status=completed AND answer_status=no_answer` 行数 |
| `failed` | `status=failed` 行数 |

- **纪律**：`failed` / `no_answer` **只计入 coverage，永不计为「未提及」**（tally 只累计 answered 行——语义对照 OpenSEO `addAnswer` L53–58；**不复制代码**）。
- **门禁**：`complete(part, total) = total > 0 && part/total >= 0.9`（MIN_COVERAGE）。**任一期间 `answered/expected < 0.9` → `comparison=incomplete` 且 `change=null`**（两侧都 >= 0.9 才 comparable）。

### 6.3 指标计算（对外字段名：`mentions` / `citations`，禁用 Mention Rate 字面量）

- 每 cell 的 tally：`answers / mentions / citations`（仅 answered 行进入；`mentions` = 该行品牌被提（观测判定快照或标注覆盖后的值）；`citations` = 该行 `citation_count`）。
- 每 cell 比例（内部计算）：`mentions_rate = mentions/answers*100`；`citations_rate = citations/answers*100`（cell 无 answered → 该 cell 无 rate，不进均权）。
- **均权**：`期间率 = mean(各 cell 比例)`（非全体样本合并）。
- **matched cells**：两期**都有 rate 的 cell** 集合。
- `current` = matched 存在时 `mean(matched current rates)`，否则 `mean(全部 current rates)`；`previous` = `mean(matched previous rates)`；`change = current - previous`（保留 1 位小数）。
- **change 只在 `comparison=comparable` 时报告**；其余状态 `change=null`（`no_previous` 时 current/previous 可见但 change=null——验收 7）。
- 输出结构（GeoAITrendOut）：`mention`/`citation` 各为 `{current, previous, change, matched_cells, current_cells, previous_cells}`；`engines[]` 按 engine 分组重复同一 metric；`runs[]` 每 run 的 `mention_rate, citation_rate, coverage`（内部字段名可保留 ratio 语义但 schema 描述用中文「品牌提及比例/引用来源比例」）。
- 期间窗口：`current = [now - days, now]`；`previous = [now - 2*days, now - days]`（按 run.created_at 归属）。

### 6.4 comparison 状态机

```
无 current runs          → "no_data"
有 current、无 previous   → "no_previous"
matched_cells == 0        → "scope_changed"
双期 coverage ≥ 0.9       → "comparable"
否则                      → "incomplete"
```
（`scope_changed` 也要求**不报 change**，同 incomplete。）

### 6.5 `branded` 判定规则（prompt 级，创建/绑定时落列）

- **输入**：`GEOQuestion.question_text` × `GEOBrandProfile.canonical_name + aliases + website 域名`。
- **判定语义**（对齐 OpenSEO `aiPromptIsBranded`，**只移植语义**）：
  1. canonical_name（非空时，且不是缺省占位名）以词边界出现在问题文本 → branded；
  2. 任一 alias 同规则命中 → branded；
  3. 品牌 `website_url` 的域名（去 `www.`）以词边界出现在问题文本（域名标签边界：`openseo.so.evil.example` 不算 `openseo.so` 命中，语义对照参照码 L116–125）→ branded；
  4. 归一化：NFD、小写；匹配前把 URL/email 视为非正文（语义对应 `aiMentionSpans` 排除逻辑）。
- **落点**：`geo_ai_tracker_prompts.branded` 列；**品牌档案后续变更不改历史行**（快照在绑定时）。
- **趋势排除**：`branded=true` 的 prompt 不进趋势（§6.2 只统计非 branded 行）。

### 6.6 与 `GEOMetricsService` 五指标的并存边界（硬）

| 维度 | 现有五指标（`geo_metrics_service.py`） | 新趋势（`geo_ai_visibility_service`） |
|---|---|---|
| 服务对象 | campaign 效果（基线/复测双 run） | tracker 可见度（任意 run 序列） |
| 聚合方法 | **全体有效样本合并法**（分母=有效样本数） | **cell 均权**（mean of cell rates） |
| 数据源 | `GEOSamplingResult`（全 source 类型） | `geo_ai_observations` × `geo_ai_tracker_prompts` |
| 失败语义 | `denominator==0 → value=None, measured=False` | coverage 门禁 + 失败不计缺席 |
| 跨期 | `delta`（双 run，仅两侧 measured 时算） | `change`（双期 cell 均权，仅 comparable 时报） |
| 冲突处理 | **并存不混、不换算、不互相调用** | 同左 |

工程约束：趋势服务**不得 import 或调用** `GEOMetricsService` 的计算函数；五指标**不得**消费 `geo_ai_observations`；二者各自独立测试。

---

## 7. L2 人工核实的接口口径（本卡必须给出结论的设计点）

### 7.1 结论

- **不回写 `GEOSamplingResult` 的任何列**（新增列 ✗、更新列 ✗）——它不可变（无 updated_at），且「采样原始事实」与「用户认可判定」必须分层。
- **不新增独立标注记录表**（P0 单行三态覆盖足够，对齐 `citation/verify` 的更新语义；审计需求弱，`verified_by/verified_at` 即可，历史事件表留给 P1）。
- **标注状态落在 `geo_ai_observations.verification_*` 列**（§3.2 表 C）——观测行是产品层「可更新的视图载体」（A-01 物理表裁决的自然推论）。
- **读取/趋势语义**（覆盖规则）：
  - `verification_status == "user_verified"` → 展示/趋势中 `mentioned/cited` 视为真（用户确认了事实）；
  - `"rejected"` → 视为假；
  - `"unverified"` → 使用解析快照值。
- 与需求 §3.3「标注结果回流 `GEOSamplingResult` 字段」的差异说明：需求表述的是业务效果（人工标注最终影响判定），架构上通过观测层覆盖实现同等效果，同时满足不可变约束——这是本卡对「回写如何落」的裁决。

### 7.2 接口形态（新端点，对齐 `citation/verify` 三态）

```
POST /api/v1/geo-promotion/ai-trackers/observations/{observation_id}/verify
请求: {status: "unverified"|"user_verified"|"rejected",
       evidence_url?: str, evidence_note?: str, platform_label?: str}
响应: {observation_id, verification_status, verified_at, ...}
```
- `user_verified` 时 `evidence_url` 或 `evidence_note` 至少一个（否则 422 `GEO_AI_OBSERVATION_INVALID`）——对齐 `citation_tracker.py` L981/L1042 已验证语义。
- 校验 observation 属于当前用户（join tracker/user），否则 404。
- 写 `verification_*` + `verified_by` + `verified_at`；`updated_at` 刷新。
- 该端点**不计费**（对齐 citation verify 免费语义）。

---

## 8. F-07 · 调度方案

- **领取模式**：仿 `geo_monitoring_repository.claim_due_schedule`（L258–284，已核实）写 `claim_due_tracker`（放 `GeoAIVisibilityRepository`）：
  - 候选过滤：`GEOAITracker.enabled.is_(True)`（**enabled=false 不被领取**）`AND (next_run_at <= now)`；
  - 按 `next_run_at, id` 排序取最早；租约写入 = `next_run_at = now + lease_seconds`（与 monitoring 相同策略，`synchronize_session=False` 原子更新，更新数 != 1 视为已被他人领取）。
- **worker**：新建 `backend/workers/geo_ai_visibility_worker.py`（`run_ai_visibility_worker(max_iterations=None)`，5s 轮询，`LEASE_SECONDS=300`，`WORKER_ID_PREFIX="ai-visibility-worker"`）——**不混入** `geo_monitoring_worker`（职责分离，且「动现有 worker」违反红线）。领取后：
  1. 配额预检（`QuotaFeature.AI_VISIBILITY_SAMPLE`）：不足 → `last_skip_reason="INSUFFICIENT_CREDITS"` + 按 interval 推进 `next_run_at` + **不创建 run**；
  2. 创建 `GEOSamplingRun`：`purpose = "baseline"`（tracker 无 last_run 时）或 `"retest"`（有 last_run 时）；`source_type="model_api"`；`config_snapshot` 带 `ai_visibility.tracker_id`；预建 pending observations（同 V-05 路径，复用同一服务方法）；
  3. 记录 `last_run_id`、推进 `next_run_at`（`_advance_next_run` 逻辑同 `geo_monitoring_worker.py` L27–48 的 daily/weekly/monthly 映射）。
- **与现有采样 worker 的衔接**：创建的 run 入队 `queued`，由现有 `geo_sampling_worker` 领取（`_next_queued_run` 不变）→ §4.3 新分支执行。
- **幂等**：`GEOSamplingService.create_run` 的 `request_hash` 幂等兜底 + V-05 的「同 tracker 已有 queued/running run → 409」（§5.2）双保险。

---

## 9. F-05 · ownership 归类

- **判定输入**：
  - own：`GEOBrandProfile.website_url`（域名解析，去 `www.`，小写）+ source.domain 相等或 `source.domain` 以其为后缀（`ends_with("." + brand_domain)`）→ `own`；
  - competitor：`CompetitorProfile`（`user_id` 过滤，`domain` 列，`db_models.py` L455–482）同后缀匹配 → `competitor`；
  - 其他 → `other`。
- **判定顺序**：`own` → `competitor` → `other`（own 优先；同一域名同时命中两者时按 own）。
- **降级（不臆造）**：品牌档案存在但 `website_url` 为空 → 跳过 own 判定；`CompetitorProfile` 无该用户数据 → 跳过 competitor 判定；两者都无 → **归 `other`**，绝不猜测。
- 落库时机：§4.5（写 source 行时即算）；`ownership` 为可查询列（V-09 的 `ownership` 过滤参数）。
- 判定函数语义（P0 简单实现，不引第三方域名解析库）：`classify_ownership(domain, brand_domain, competitor_domains) -> "own"|"competitor"|"other"`——按上述顺序短路返回。

---

## 10. 语义红线落地约束（§4 的工程化清单）

1. **文案**：V-01～V-10 的 schema 字段名与 description、新 worker/服务日志、后续前端文案统一用「品牌提及（mentions）/ 引用来源（citations）」；禁止「Appearance Rate / Mention Rate / 已被 AI 引用」及等效表述（schema 文件已逐条核对，见配档）。
2. **observe 隔离**：`citation/observe` 的 `status=observed` 不出现在任何新端点/新 schema；AI Visibility 不读取 `citation_tracker` 表数据。
3. **四套口径隔离**：趋势（§6）只消费 `geo_ai_observations`；五指标只消费 `GEOSamplingResult`；`geo_score` 不感知任何 AI Visibility 实体（模型不动）；新代码不出现 score↔引用率换算字段（schema 无 score 字段）。
4. **禁词进测试**：backend 新增测试断言新端点响应 JSON 与前端文案模板不包含禁用词（qa 合并验收项）。

---

## 11. 鉴权与用户隔离

- 全部新端点：`current_user: dict = Depends(get_current_user)`（`backend/middleware/auth_middleware.py`）。
- **所有查询**一律带 `user_id == owner_id` 过滤（复刻 `geo_promotion_support.user_id` 模式）；资源获取函数（get_tracker/get_run/get_observation/get_source）内部强制用户隔离。
- **跨用户访问他人 tracker 一律 404**（`not_found()` → `GEO_NOT_FOUND`），不返回 403（避免存在性泄露）——与 `geo_promotion_support.not_found`（L92–94）语义一致。
- 401 由认证中间件统一（未提供/无效 token）。
- 关联资源校验：V-01 的 campaign/question_set/brand_profile 必须属于当前用户（否则 404）；V-05 的 tracker 同理。

---

## 12. 本轮不做（non-goals 汇总，衔接交接卡）

- V-11 成本估算、V-12 导出——**不实现**（无 stub，返回 404 即可，避免歧义）。
- F-10～F-18——**不做**（列表见 §1.2）。
- 不接 OpenSEO / DataForSEO；不改 `.env*`；不加 MCP 工具；不复活 `ai_citation_detector.py` 5 平台桩（`POST /api/v1/geo-audit/citations` 已 410，实测确认）。
- 不改现有 `geo_score` / `citation_tracker` / `keyword_research` / `geo_sampling_worker`（普通路径）/ `geo_monitoring_worker` 行为。
- 不实现「中英文 OpenSEO 级验证」（接数据源路线的事）。
- 不动现有 Alembic 迁移（§3.4 已定新迁移挂点）。

---

## 13. 技术风险

| 风险 | 影响 | 应对 |
|---|---|---|
| `GEOAISearchAdapter` 依赖模型供应商配置；未配置时采样失败 | 新 run 全 failed | 复用 `CREDENTIAL_NOT_CONFIGURED` 错误码；V-03 返回 `providerConfigured` 提示；不引入新配置项 |
| 模型 JSON 输出不稳定 → parse_quality=unknown 较多 | 判定噪声 | 降级路径 + L2 标注覆盖；`parse_quality` 暴露在观测行，UI 可提示低置信 |
| 同一 campaign 并行建/跑 tracker 与现有监测计划 | 采样成本叠加 | 配额 feature 独立（§5.4）；V-05 单 active run 限制（§5.2） |
| 新迁移与并发派单链冲突 | 双头/顺序错 | 单头挂 `unify_generated_content_v1`；commit 前 `alembic heads` 复核；不动既有迁移 |
| `url` 唯一索引超长（1000 VARCHAR） | 索引体积/失败 | SQLite/PG 均支持；P0 不再压缩；必要时 P1 加 url_hash 列 |
| 旧 `GEOQuotaService`（generation/sampling/publish）与新 QuotaFeature 并存易混 | 误接配额 | §5.4 明确「禁复用旧 sampling 类型」；新代码只走 QuotaFeature |
| 人工标注与自动解析并发写观测行 | 覆盖丢更新 | 只在 `verification_*` 列写标注；判定快照列 worker 只写一次；标注更新走单行 UPDATE（无并发编辑冲突面） |

---

## 14. ADR（Architecture Decision Records）

### ADR-001：`geo_ai_observations` 用独立物理表
- 状态：已接受
- 背景：观测行 = prompt×engine×run 的产品视图；需求文档要求 architect 裁决「物理表 or GEOSamplingResult 视图/只读关联表」。
- 决策：物理表（§3.1 六条理由）。
- 后果：可承载 L2 标注可变状态；可定义 FK（sources.observation_id）；趋势计算路径简单；代价是多一张表与一份写入纪律（判定快照只写一次）。

### ADR-002：L2 人工标注落在观测行 `verification_*` 列，不改 `GEOSamplingResult`
- 状态：已接受
- 背景：`GEOSamplingResult` 无 updated_at（不可变）；需求同时要求人工标注「回写」。
- 决策：标注落 `geo_ai_observations.verification_status/evidence_url/note/platform/by/at`；三态对齐 `citation/verify`；展示/趋势读覆盖后值。
- 后果：满足不可变约束；读写路径清晰；代价是需在读取处实现覆盖合并（单点函数）。

### ADR-003：追踪器采样复用 `GEOAISearchAdapter` 提示词模式，走新分支，不改 `ModelAPIAdapter`
- 状态：已接受
- 背景：主路径必须复用已可解析的提示词模式；同时不得改动现有采样栈行为。
- 决策：普通采样 run 走现有 `_process_run`（行为不变）；`config_snapshot.ai_visibility` 标记的 run 走新 `_process_ai_visibility_run`，内部调用 `GEOAISearchAdapter.search` 并落观测/来源。
- 后果：解析接通且零回归风险；代价是 worker 增加一个分支判断（低）。

### ADR-004：扩展独立 `QuotaFeature.AI_VISIBILITY_SAMPLE`，禁止复用 eeat/core_eeat
- 状态：已接受
- 背景：采样耗 token；交接卡要求确认配额 feature 且禁止默默消耗 eeat_analyze/core_eeat_audit。
- 决策：`ai_visibility_sample` 独立 feature；`quota_engine._DEFAULT_PLAN_LIMITS` 默认 -1（与现状一致）；`pricing.json` by_plan 置 null（未定稿沿用默认）；档位数值不编造。
- 后果：配额维度就绪，定价定稿后仅改 pricing.json 数值即可生效。

### ADR-005：趋势与五指标并存不混
- 状态：已接受
- 背景：需求 §3.4 要求 cell 均权趋势与样本合并五指标并存，且与四套口径红线一致。
- 决策：趋势数据源 = `geo_ai_observations`；算法 = cell 均权 + 0.9 门禁 + 失败纪律；五指标不动、不消费观测表；无 score 相关字段。
- 后果：两个口径各自独立可测；禁止未来「换算/合并」的接口面已设计死（无换算字段）。

---

## 15. 索引

- **§3** A-01 数据模型（4 表字段/约束、迁移）：主文档 §3；可抄 DDL 与模型字段表 → 配档 `architecture-ai-visibility-p0-schema.md` §A。
- **§4** A-02 解析接通管线：主文档 §4；`parser_version` / sources 时机 §4.4–4.6。
- **§5** A-03 API 契约：主文档 §5；V-01～V-10 逐条请求/响应 JSON schema + 错误码清单 → 配档 `architecture-ai-visibility-p0-schema.md` §B/§C。
- **§6** A-04 趋势算法：主文档 §6。
- **§7** L2 人工核实：主文档 §7；verify 请求/响应 schema → 配档 §D。
- **§8/§9/§10/§11** F-07 调度、F-05 归类、语义红线、鉴权。
- **§14** ADR。