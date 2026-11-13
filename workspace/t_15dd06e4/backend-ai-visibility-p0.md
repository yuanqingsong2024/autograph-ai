# 后端交接 · AI 可见度追踪（AI Visibility Tracking）P0（F-01～F-07 + pytest + 回归）

> 任务卡：`t_15dd06e4`（AI-VIS-B01/B04）｜执行人：backend｜日期：2026-11-14
> 设计依据：`workspace/t_a75fcd9b/architecture-ai-visibility-p0.md`（架构方案）+ 配档 `architecture-ai-visibility-p0-schema.md` + 需求 `docs/design/ai-visibility-feature-requirements-2026-11-13.md`
> 提交：develop 本地 @ `edbb27d1`（本卡提交链 `57786e48` 主体实现 → `85f4c3c8` 守卫同步 → `04857e44` → `8392edcf`/`a8a82f71`/`2d1132ac`/`2c4cbab7`/`ac759c31`/`489371b5` 修复 → `edbb27d1` 交接文档，共 10 个；**未推送远端**，合入卡统一推）
> 注：`16ce89c6`（其后的 HEAD）为并行跨日修复卡 `t_7935bf04` 的提交，不属于本卡

---

## 0. 改动摘要

- **新增 4 张表**（Alembic `geo_ai_visibility_p0_v1`，单头挂 `unify_generated_content_v1`）：
  `geo_ai_trackers` / `geo_ai_tracker_prompts` / `geo_ai_observations` / `geo_ai_sources`
- **F-01 追踪器 CRUD**：`POST/GET/PATCH /api/v1/geo-promotion/ai-trackers`（V-01～V-04），同名 409，PATCH 支持 enabled/engines/schedule_interval/prompt_patches
- **F-02 解析接通**：`geo_sampling_worker._process_run` 新增 AI Visibility 分支（`config_snapshot.ai_visibility` 标记），复用 `GEOAISearchAdapter` 提示词模式，结果行 `brand_mentioned/has_parseable_citation` 真值回填（不再恒 null）
- **F-03 手动运行**：`POST .../ai-trackers/{id}/runs`（202）+ `GET .../runs`（列表）+ **`GET .../runs/{run_id}`（单运行详情，本轮补全）**
- **F-04 结果查询**：`GET .../runs/{run_id}/results`（engine/topic/brand_scope 过滤 + coverage + summaries + answer_status）
- **F-05 来源落表**：`geo_ai_sources`（url/domain/title/position/ownership/detected_by）+ `GET .../runs/{run_id}/sources` + `GET .../answers/{observation_id}`（answer_text + spans + first_mention_offset）
- **F-06 趋势**：`GET .../ai-trackers/{id}/trend?days=7`（cell=prompt×engine 均权、0.9 coverage 门禁、failed/no_answer 只计 coverage、branded prompt 排除、comparison 状态机）
- **F-07 调度**：新独立 worker `geo_ai_visibility_worker.py`，`claim_due_tracker` 过滤 `enabled==True AND next_run_at<=now`（enabled=false 不被领取），配额不足 → `last_skip_reason=INSUFFICIENT_CREDITS` + 推进 next_run_at
- **L2 人工核实**：`POST /ai-trackers/observations/{observation_id}/verify`（三态 unverified/user_verified/rejected，落 `geo_ai_observations.verification_*`，不改 GEOSamplingResult）
- **配额**：`QuotaFeature.AI_VISIBILITY_SAMPLE = "ai_visibility_sample"`（`quota_engine.py` 枚举 + 四档默认 `-1`；`pricing.json` enum + by_plan 四档 `null`）
- **守卫/契约同步**：`quota_reset_guard.py` 链头白名单 + `scripts/p1a_deploy_expectation_check.py` 期望值（EXPECTED_ALEMBIC_VERSION / LEADING_REVISIONS / FULL_CHAIN）同窗口升级

## 1. 涉及路径

**新增（8 个）**：
- `backend/models/geo_trusted_models.py`（追加 GEOAITracker/GEOAITrackerPrompt/GEOAIObservation/GEOAISource + 常量）
- `backend/alembic/versions/2026_11_13_geo_ai_visibility_p0.py`
- `backend/schemas/geo_ai_visibility.py`
- `backend/repositories/geo_ai_visibility_repository.py`
- `backend/services/geo_ai_visibility_service.py`
- `backend/workers/geo_ai_visibility_worker.py`
- `backend/routers/geo_ai_visibility.py`
- `backend/tests/api/test_ai_visibility_api.py`

**修改（7 个）**：
- `backend/routers/geo_promotion.py`（include ai_visibility_router）
- `backend/workers/geo_sampling_worker.py`（AI Visibility 分支）
- `backend/schemas/geo_trusted.py`（GEOErrorCode +6）
- `backend/services/quota_engine.py`（QuotaFeature + 默认限额）
- `pricing.json`（quota_features.enum + by_plan）
- `backend/core/quota_reset_guard.py`（链头白名单；由并发提交 `85f4c3c8` 落地）
- `scripts/p1a_deploy_expectation_check.py`（期望值契约；由 `85f4c3c8` 落地）
- `backend/tests/unit/test_p2_quota_reset_guard.py`（新链头放行用例）

## 2. 实际采用的解析路径（F-02）

**主路径 = `GEOAISearchAdapter` 提示词模式**（架构方案 §4.3/§4.4，非文本匹配器）：

```
geo_sampling_worker._process_run
  └─ config_snapshot.ai_visibility 存在 → GeoAIVisibilityService.process_ai_visibility_run
       ├─ 对每个 pending observation：GEOAISearchAdapter.search(
       │      query=question_text, brand_name=canonical_name,
       │      context={competitors, industry})
       │    → 模型自报 JSON {answer, brand_mentioned, brand_rank, has_citation, sources}
       │    → _parse_response 失败降级文本启发式
       ├─ ① GEOSamplingResult.add_result（brand_mentioned/has_parseable_citation 真值，
       │      parser_version=ai-visibility-v1）
       ├─ ② observation 回填（status/answer_status/brand_mentioned/citation_count/parse_quality）
       ├─ ③ geo_ai_sources 落表（URL 归一化、非 URL 丢弃、ownership 归类）
       └─ ④ 证据附件（raw_response JSON）
```

- **parse_quality**：`structured`（content 可 JSON 解析）/ `fallback`（文本启发式命中）/ `unknown`（无法判定，brand_mentioned 落 False 标记，L2 可纠正）/ `none`（无回答）
- **unknown 语义**：值落 False 是展示层最小保守值，不等于「未提及」（parse_quality 标记 + L2 可纠正；趋势只计 answered）
- **sources**：`title` 来自模型自报 `{url,title}` 对象（本版提示词未强制，纯字符串 URL 时 title=NULL，列 nullable）；`position` 为数组序号 1-based
- **规范**：`ModelAPIAdapter`（普通采样）**未改动**，普通 run 行为不变；新分支仅由 `config_snapshot.ai_visibility` 触发

## 3. 配额 Feature

- **`QuotaFeature.AI_VISIBILITY_SAMPLE = "ai_visibility_sample"`**（独立；**禁复用 eeat_analyze / core_eeat_audit**）
- `quota_engine._DEFAULT_PLAN_LIMITS` 四档默认 `-1`（不限，与现状采样「无强制闸」一致，**不编造档位数字**）
- `pricing.json` `quota_features.enum` + `by_plan` 四档 `null`（null = 定稿未规定 → 沿用 quota_engine 存量默认）
- 挂接：`POST /ai-trackers/{id}/runs` 端点 `Depends(require_quota(AI_VISIBILITY_SAMPLE))`（auto 模式）
- F-07 worker 触发前 `check_quota` 预检，不足 → `last_skip_reason="INSUFFICIENT_CREDITS"` + 推进 `next_run_at`（不创建 run）

## 4. 迁移与 schema

- **迁移名**：`geo_ai_visibility_p0_v1`（文件 `2026_11_13_geo_ai_visibility_p0.py`）
- `down_revision = "unify_generated_content_v1"`；`alembic heads` 实测**单头** `geo_ai_visibility_p0_v1`
- `alembic upgrade head` 在干净 SQLite（`DATABASE_TYPE=sqlite + SQLITE_DATABASE_PATH=...`）实测 EXIT=0
- downgrade = drop 4 表（功能未发布，无用户数据）
- 与架构稿差异记录：架构稿表 C 提到 `ix_ai_observation_source` 索引，但字段清单无 source_type/platform/model 列 → **按配档 §A-3 不建该索引**（以配档为准）

## 5. 测试结果

**新端点测试**：`backend/tests/api/test_ai_visibility_api.py` → **13 passed**（F-01 CRUD/409/PATCH、F-02/F-03 布尔 brands、F-04 过滤/coverage、F-05 sources/answer/spans、F-06 no_previous + 10/8 incomplete、F-07 enabled=false 不领取、401、跨用户 404、L2 verify 三态、文案红线）——最新复跑（`_probe7` = `16ce89c6`，2026-11-14）3.57s 全绿。

**全量回归**：`pytest backend/tests -q`（`_probe7` worktree + 主仓 venv，`env -u PYTHONPATH -u VIRTUAL_ENV`）→ **1454 passed, 6 skipped, 2 xfailed, 0 failed**（65.72s）

> 修订说明：上一版交接写「1 failed / 1452 passed」的跨日漂移失败（`test_core_eeat_audit.py::test_ship_field_contract`），已由并行跨日修复卡 `t_7935bf04`（提交 `1b3141cf` / `16ce89c6`）修复并入 develop；本次复跑全量 **0 failed**。本卡未触碰 `test_core_eeat_audit.py` / `core_eeat_audit_service.py`。

**回归子集（B-04 要求）**：`test_citation_observe_api` / `test_citation_verify_api` / geo 采样相关测试在全量中全部通过（无新增失败）。

## 6. 验收对照（需求 §6 P0 12 条 → 结论）

| # | 验收 | 结论 |
|---|---|---|
| 1 | 创建后 GET 返回 configured/prompts/engines/brands/recent_runs | ✅ test_f01_create_and_get_tracker |
| 2 | 同 campaign 同名 409 | ✅ test_f01_duplicate_name_conflict |
| 3 | PATCH enabled=false 后不被领取 | ✅ test_f07_enabled_false_not_claimed |
| 4 | ad_hoc run 后 brands mentioned/cited 布尔非 null | ✅ test_f02_f03 |
| 5 | answer_status ∈ {answered,no_answer}，无答案不计未提及 | ✅ test_f04_results_filters |
| 6 | sources url/domain/title/position/ownership 非空 + 归类 | ✅ test_f05（title 模型自报、纯 URL 时 null，见 §7 未做项） |
| 7 | 只有一期 → no_previous + change=null | ✅ test_f06_trend_no_previous |
| 8 | 10 requested/8 answered → incomplete + change=null | ✅ test_f06_trend_incomplete_10_8 |
| 9/10 | 前端两页（F-08/F-09） | 后端契约就绪；前端由并行卡 t_2e62c1d0 |
| 11 | 无红线文案；observe 数据不进新端点 | ✅ test_redline_no_forbidden_phrases |
| 12 | 401 / 跨用户 404 | ✅ test_auth_401_without_token / test_cross_user_404 |

## 7. 未做 / 降级项

- **V-11 成本估算、V-12 导出、F-10～F-18**：本轮明确不做（无 stub）
- **L2 完整标注 UI**：不做（前端卡评估）；接口口径已就绪（verify 端点三态）
- **sources.title**：模型自报 `{url,title}` 对象时非空；纯字符串 URL 时 title=NULL（提示词未强制 title 字段；列 nullable。如需 title 恒非空，P1 扩展提示词要求 `{url,title}` 结构）
- **多引擎/多市场（F-16）**：engines 槽位保留，P0 仅 `own_model_api`；location_code/language_code 恒 NULL
- **OpenSEO/DataForSEO 集成**：不接；未读写任何 API key
- **`test_core_eeat_audit.py` 时间漂移失败**：跨日卡范围，本卡不越界修补（见 §5）
- **未改 `.env*`、未新增 MCP 工具、未复活 ai_citation_detector 桩**（红线确认）

## 8. 风险提示（给合入卡 / QA）

- `geo_ai_visibility_worker.py` 未注册到任何 supervisor/进程管理器（与现有 worker 一致由部署侧启动）；合入后需确认 worker 启动方式
- 新迁移为向前部署：生产/CI 执行 `alembic upgrade head` 后链头变为 `geo_ai_visibility_p0_v1`（部署期望契约已同步）
- `require_quota` 在 worker 预检路径用 `check_quota`（不扣减）；V-05 端点创建 run 时扣 1 次 `ai_visibility_sample`