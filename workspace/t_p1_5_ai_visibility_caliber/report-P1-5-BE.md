# 后端交接 - P1-5-BE · AI 可见度采样 provider/model 回填

> 任务单：`t_dd826ea3` ｜ 分支：`wt/t_p1_5_be_ai_vis_provider_model` ｜ 基线：`develop @ c264fbb8`
> 本卡是 P1-5 后端半；前端半（`P1-5-FE`）依赖本卡 `_trend_runs()` 新增字段。

## 改动摘要
- AI-VIS 采样 run **实际执行之后**，把真实供应商/模型回填到已有 `GEOSamplingRun.provider` / `.model` 列（此前创建时置空、worker 从不回填）。
- `_trend_runs()` 输出**新增** `provider` / `model` 字段；`_run_row()`（喂给 `/runs` 列表与 run 详情）同步补齐；`recent_runs`（tracker 详情）也补齐；两个 Pydantic schema 放开字段。
- 未接第三方引擎、未写迁移去回填存量空行、未用模型名反推 provider、未往 `platform` 塞模型名。

## 模型名 / 供应商名的实测来源（关键）
以**实测**为准（未照抄任务单假设，实测有差异处已写明）：

| 字段 | 来源对象/属性 | 关键代码行 | 说明 |
|---|---|---|---|
| **model** | `AISearchResult.model`（`geo_search_adapter.search()` 返回值） | `backend/services/geo_search_adapter.py:86` `model_used = result.get("model", self._model_name or "unknown")` → `:98` 写进 dataclass | chat 返回体携带 `model` 键，adapter 落到 `result.model`。观测行 `raw_metadata["ai_visibility"]["model"]` 已有留痕，本卡只是把它提到 run 级。 |
| **provider** | `AISearchResult.raw_response["provider"]`（chat 返回体原样携带） | `backend/services/ai_adapters/openai_adapter.py:158` 返回体含 `"provider": provider`；`ai_model_manager.py:388` 透传；`sdk_bridge.py` `chat()` 原样返回 | **不反推**。真实 SDK 返回体的 `provider` 键是唯一可信来源；缺该键时如实留空。 |

### 实测差异（与任务单「⚠️ 必须先实测」项对照）
- 任务单提示「`ModelManagerAIAdapter.chat()` 是否带 `model` 键需实测」→ **实测确认带**：`manager.chat()` 直接返回 adapter 结果，返回体同时含 `model` 和 `provider`（`openai_adapter.py:133-134,158-160`）。所以 `model` 与 `provider` 都可真实取得，无需阻塞。
- `GEOAISearchAdapter()` 由 `_build_search_adapter()`（`:1362-1365`）**无参**构造 ⇒ `self._model_name=None`；但 chat 返回体自带 `model` 键，故 `model_used` 取真实值，**不会**落到 `"unknown"`（仅当返回体异常无该键时才可能）。

### 回填取值优先级
- 单观测内：仅**采集成功路径**（非 `raw_response.error`）才捕获 `result.model` / `raw_response["provider"]`，避免异常观测的 `model="error"` 污染。
- run 级：**首个 answered 观测 > 首个有值观测**；两者皆无 ⇒ 如实留空（不编造）。
- 回填发生在观测循环之后、`_finish_run()` 之前，`self.db.commit()` 持久化；`update_run_status` 只更 status/completed_at/lease，不覆盖 provider/model。

## 涉及路径
- `backend/services/geo_ai_visibility_service.py`
  - `process_ai_visibility_run()`：新增 `backfill_model/provider`、`first_model/provider` 捕获变量 + 采样后回填块（commit+refresh）。
  - `_execute_observation()`：新增 `captured: dict` 参数，在采集成功路径提取 `result.model` / `raw_response["provider"]` 写入 `captured`。
  - `_run_row()`：补 `provider` / `model`（喂 `/runs` 列表与 run 详情）。
  - `_trend_runs()`：`result.append({...})` 补 `provider` / `model`。
- `backend/routers/geo_ai_visibility.py`：`recent_runs` 补 `provider` / `model`。
- `backend/schemas/geo_ai_visibility.py`：`TrackerRecentRunOut`、`TrendRunOut` 新增 `provider` / `model: Optional[str]`。
- `backend/tests/api/test_ai_visibility_api.py`：新增 `ProviderSearchAdapter` + 3 个单测。

## API / 行为变化
- 新增字段（均为 `Optional`，存量/不可得时为 `null`，向后兼容）：
  - `GET /ai-trackers/{id}/runs` → `runs[].provider` / `.model`
  - `GET /ai-trackers/{id}` → `recent_runs[].provider` / `.model`
  - `GET /ai-trackers/{id}/runs/{run_id}` → `.provider` / `.model`（走 `_run_row`）
  - `GET /ai-trackers/{id}/trend` → `runs[].provider` / `.model`
- **未新增/未改动** 5 种 `comparison` 状态机（`no_data/no_previous/incomplete/scope_changed/comparable`）——「采集模型变化」的判定与展示属 P1-5-FE，本卡只负责暴露原始值。

## 回填前后 run 行对比（实跑输出）
测试 `test_p1_5_backfills_provider_model_after_sampling`（adapter 回放 `provider="openai"`, `model="kimi-k3.1-pro"`）：

| 阶段 | `run.provider` | `run.model` | `run.platform` |
|---|---|---|---|
| 创建后（采样前） | `None` | `None` | `None` |
| 采样执行后 | `"openai"` | `"kimi-k3.1-pro"` | `None`（保持原语义，未被塞模型名） |

## `_trend_runs()` 新输出样例
```
{
  "run_id": 1,
  "created_at": "2026-12-09T...",
  "provider": "openai",
  "model": "kimi-k3.1-pro",
  "mention_rate": 100.0,
  "citation_rate": 100.0,
  "coverage": {"runs": 1, "expected": 2, "answered": 2, "no_answer": 0, "failed": 0}
}
```
（字段顺序无语义；`provider`/`model` 紧随 `created_at`。）

## 如何验证
- [x] `GEOSamplingRun.provider` / `.model` 采样后有真实值 — `test_p1_5_backfills_provider_model_after_sampling`
- [x] 回填发生在实际采样之后（`process_ai_visibility_run` 内），非创建时 — 同上（先断言创建后为空，执行后再断言有值）
- [x] 实测确定模型名/供应商名来源 — 见上「实测来源」表
- [x] provider 不可得时如实留空、不反推 — `test_p1_5_provider_absent_stays_empty_no_fabrication`
- [x] 存量空行不回填假值 — `test_p1_5_existing_empty_runs_not_backfilled`
- [x] `run.platform` 保持原语义（未被塞模型名） — 第一个测试显式断言 `platform is None`
- [x] `_trend_runs()` / `/runs` / `recent_runs` / run 详情均暴露 provider/model
- [x] 不接第三方引擎（未引入新采样源）
- [x] 后端 pytest 通过（见下）
- [x] 变异后打红（见下）

## 变异测试结果
变异方式：把回填条件改为 `if False and (...)`（禁用回填赋值），其余不变。

| 用例 | 变异前 | 变异后 |
|---|---|---|
| `test_p1_5_backfills_provider_model_after_sampling` | PASSED | **FAILED**（`run.model` 仍为 `None`） |
| `test_p1_5_provider_absent_stays_empty_no_fabrication` | PASSED | **FAILED**（`run.model` 仍为 `None`） |
| `test_p1_5_existing_empty_runs_not_backfilled` | PASSED | PASSED（本就断言不回填，符合预期） |

变异后实跑输出（节选）：
```
FAILED tests/api/test_ai_visibility_api.py::test_p1_5_backfills_provider_model_after_sampling
FAILED tests/api/test_ai_visibility_api.py::test_p1_5_provider_absent_stays_empty_no_fabrication
============ 2 failed, 1 passed, 16 deselected ============
```
已恢复变异，三个用例全绿。

## pytest 实跑输出
目标用例 + 相关回归（worktree，主仓 venv，`env -u PYTHONPATH -u VIRTUAL_ENV`）：
```
tests/api/test_ai_visibility_api.py tests/api/test_ai_visibility_isolation.py
======================== 22 passed, 9 warnings in 8.22s ========================
```
更广 geo/sampling/trend 回归：
```
================= 76 passed, 2 skipped, 14 warnings in 11.39s ==================
```
后端全量：
```
= 9 failed, 1752 passed, 16 skipped, 2 xfailed =
```
9 个 failed 全部是 **既有 pgwrite Postgres 集成用例**（`tests/integration/test_pgwrite_*.py`），需 `AG_TEST_DATABASE_URL` 指向真实 PG；worktree 无该凭据时它们按设计 fail（实测报错：`本用例必须在 PostgreSQL 环境运行… 当前 db_type='sqlite'`）。与本次改动无关（memory 亦记录为已知既有失败）。

## 风险 / 未做项
- **未**写迁移回填存量空行（验收明确禁止猜值）；历史空行保持 `null`，前端需容错展示。
- provider 完全依赖 chat 返回体的 `provider` 键。当前 `openai_adapter` 会带；若未来某 adapter 返回体缺该键，`provider` 如实留空（不反推）——这是**设计取舍**，符合验收「不得用模型名反推 provider」。
- 「采集模型变化」的**判定与展示**未实现，属 `P1-5-FE`；本卡仅暴露 model/provider 原始值。
- 变异测试未覆盖 `_execute_observation` 内 `captured` 捕获逻辑本身（变异只禁用了 run 级回填赋值）。捕获与回填在同一路径，禁用回填已足以证明测试敏感度。