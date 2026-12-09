# 后端交接 - P1-8 · ai_visibility_sample 配额：免费档每周期 3 次

## 改动摘要
- **只改一处事实源**：`pricing.json` 的 `quota_features.by_plan.free.ai_visibility_sample`：`null` → `3`。
- 走现有 `pricing.json` / `quota_engine` 配额引擎，**未新做计费**。
- 新增一条回归测试 `backend/tests/unit/test_p1_8_ai_vis_quota.py`（5 用例）锁定生效值 + 超额拦截 + 唯一事实源。
- `_DEFAULT_PLAN_LIMITS`、`quota_engine.py`、`.env` **未改**（`git diff backend/services/quota_engine.py` 为空）。
- `pro` / `agency` / `enterprise` 的 `ai_visibility_sample` **保持 `null` 不变**（本卡不落付费档）。

## 涉及路径
- `pricing.json`（第 354 行，唯一事实源）
- `backend/tests/unit/test_p1_8_ai_vis_quota.py`（新增）
- 产出：`workspace/t_p1_8_ai_vis_quota/report-P1-8.md`（本文件）
- 证据脚本（已入 git）：`workspace/t_p1_8_ai_vis_quota/probe_state.py`（事实源探针）、`mutate_surgical.py`（外科式变异，不重排整文件）

## API / 行为变化
- **生效口径**：免费档用户每月（自然月）AI 可见度采样上限从「不限（-1）」变为「3 次」。
- **两条路径同时生效**（共用同一配额口径，只改 `pricing.json` 即生效）：
  - 手动运行：`backend/routers/geo_ai_visibility.py` 的 `require_quota(QuotaFeature.AI_VISIBILITY_SAMPLE)`。
  - 自动采样：`backend/workers/geo_ai_visibility_worker.py` 的 `_quota_available()`。
- 超额返回 `429 QUOTA_EXCEEDED`（`backend/core/exceptions.py:162`）。
- 周期语义：`quota_features.note` 写明「计费周期为自然月」⇒ 免费档 = **每自然月 3 次**。

## 验收对照

| 验收项 | 结果 | 证据 |
|---|---|---|
| `pricing.json` free = 3 | ✅ | `probe_state.py` 输出：`free = 3`；`git diff pricing.json` 仅一行 |
| pro/agency/enterprise 保持 null | ✅ | `probe_state.py`：`pro/agency/enterprise = None` |
| `_DEFAULT_PLAN_LIMITS` 未改 | ✅ | `git diff backend/services/quota_engine.py` = 空 |
| 实测生效值 = 3 | ✅ | `test_effective_limit_for_free_is_3` + `test_get_quota_limit_returns_3_not_sentinel` |
| 超额被拦（第 4 次拒 / 第 3 次过） | ✅ | `test_free_plan_4th_sample_rejected_3rd_passes` |
| `test_pricing_consistency.py` 全绿 | ✅ | 80 passed（见下） |
| `test_pricing_service.py` 全绿 | ✅ | 同上合并跑 |
| 付费档对外表述不是「不限」 | ✅ | 四处派生文档均无 `ai_visibility_sample` 维度（见下） |
| 页面/文档无编造数值 | ✅ | 未新增任何前端/文档数值 |
| 不新做计费系统 | ✅ | 只改 `pricing.json` + 一条测试 |
| 不改 `.env` | ✅ | `git status` 无 `.env` |
| 变异后打红 | ✅ | null 与 4 两种变异均 4 failed（见下） |

## 实测生效值证据

`probe_state.py` 输出（走磁盘事实源）：
```
=== pricing.json quota_features.by_plan.ai_visibility_sample ===
  free         = 3
  pro          = None
  agency       = None
  enterprise   = None
```

走 `quota_engine` 限额解析路径实测（新增测试，5 passed）：
```
tests/unit/test_p1_8_ai_vis_quota.py::test_pricing_json_free_is_3_and_paid_tiers_stay_null PASSED
tests/unit/test_p1_8_ai_vis_quota.py::test_default_plan_limits_untouched PASSED
tests/unit/test_p1_8_ai_vis_quota.py::test_effective_limit_for_free_is_3 PASSED
tests/unit/test_p1_8_ai_vis_quota.py::test_get_quota_limit_returns_3_not_sentinel PASSED
tests/unit/test_p1_8_ai_vis_quota.py::test_free_plan_4th_sample_rejected_3rd_passes PASSED
========================= 5 passed, 1 warning in 2.08s =========================
```

关键断言：
- `QuotaEngine.PLAN_LIMITS["free"]["ai_visibility_sample"] == 3`（非 -1、非 null）。
- `_get_quota_limit("org:0", "free", "ai_visibility_sample") == 3`（不是 0 禁用、不是 999999999 不限哨兵）。
- `_DEFAULT_PLAN_LIMITS["free"]["ai_visibility_sample"] == -1` 仍成立（兜底值未被改，唯一事实源原则）。

## 超额拦截实测

`test_free_plan_4th_sample_rejected_3rd_passes`：
- 第 1/2/3 次 `consume_or_raise` 全部成功（返回配额 info dict）。
- 第 4 次抛 `QuotaExceededError`，`exc_info.value.code == "QUOTA_EXCEEDED"`。
- DB 权威值 `quota_usage.usage_count == 3`（第 4 次失败不计数，符合「失败消耗不得计数」硬语义）。

## 定价一致性测试实跑输出

```
tests/test_pricing_consistency.py + tests/test_pricing_service.py
...
======================== 80 passed, 1 warning in 4.09s =========================
```

包含任务单点名的 7 个用例：
- `test_pricing_json_matches_canonical` ✅
- `test_api_plans_matches_canonical` ✅
- `test_api_plans_limits_keyset_exact` ✅
- `test_doc_tables_match_pricing_json[使用说明.md / DEVELOPMENT_PLAN.md]` ✅
- `test_derived_pricing_docs_cover_all_limit_dimensions` ✅
- `test_three_sources_cross_consistent_limits` ✅
- `test_pricing_md_field_table_matches_pricing_json` ✅

**结论**：`quota_features.by_plan` 不在这套一致性测试的 `LIMIT_FIELDS` 校验范围内（`LIMIT_FIELDS` 是 `limits` 的 6 项资源维度），故只改 `quota_features` 不触发派生文档同步要求。相关配额族测试也全绿：
```
test_p1b_quota_usage.py + test_p1b_quota_contract.py + test_p1b_keyword_quota.py
+ test_quota_gate.py + test_p1a_resource_quota.py + test_p2_quota_reset_guard.py
======================= 84 passed, 2 warnings in 43.95s ========================
```

## 对外表述检查结论

逐处检查（`grep -n "ai_visibility_sample\|AI 可见\|可见度采样\|可见度追踪"`）：
- `frontend/src/views/Billing/Pricing.vue`：**无** `ai_visibility_sample` 维度展示。
- `PRICING.md`：**无** `ai_visibility_sample` 展示；文件中出现的「不限」均属 `limits` 维度（如 enterprise 网站数/AI 生成数），与采样配额无关。
- `docs/使用说明.md`、`DEVELOPMENT_PLAN.md`：**无**该维度。

⇒ **付费档本就未对外呈现为「不限」**（该维度在四处派生文档均未展示），**无需改中性表述**；也不存在编造的数值指标。付费档拍板前若要在页面上线该维度，应显式按下方「建议」标注「以配置为准」，不得写「不限」。

## 变异测试结果

用 `mutate_surgical.py` 外科式改 `pricing.json`（不重排整文件）：

| 变异 | free 值 | 测试结果 |
|---|---|---|
| 基线（本卡定稿） | `3` | **5 passed** |
| 变异 ①：改回 null | `null` | **4 failed, 1 passed**（`test_pricing_json_free_is_3...` / `test_effective_limit...` / `test_get_quota_limit...` / `test_free_plan_4th...` 均红；`test_default_plan_limits_untouched` 仍绿） |
| 变异 ②：改成 4 | `4` | **4 failed, 1 passed**（同上 4 个用例红） |

变异 ① 错误样例：
```
E   AssertionError: free.ai_visibility_sample 生效值应为 3（pricing.json 覆盖 _DEFAULT_PLAN_LIMITS），实际 -1
E   assert -1 == 3
E   AssertionError: _get_quota_limit 应返回 3，实际 999999999
E   Failed: DID NOT RAISE QuotaExceededError
```
变异后已还原为 `3` 并复跑 5 passed。

## 付费档建议（**建议，未拍板**，未落代码）

代码里**没有**现成付费档比例：`pricing.json` 三档 `ai_visibility_sample` 均为 `null`，`quota_engine._DEFAULT_PLAN_LIMITS` 三档均为 `-1`（存量默认，非 Daniel 定稿）。

| 档 | 建议值 | 理由 |
|---|---|---|
| `pro` | `-1`（不限） | 与该档其它配额惯例一致（geo_score/website_audit/keyword_expand 等多为 `-1`）；pro 已为付费门槛，采样成本可计入订阅。 |
| `agency` | `-1`（不限）或高上限（如 200/月） | agency 多客户并行，硬上限易误伤；若担心滥用，可给高上限（与 `ai_generation=5000` 同量级的宽松约束）。 |
| `enterprise` | `-1`（不限） | 与该档「定制报价 + 高权益」定位一致，且 enterprise `ai_generation` 本就是 `-1`。 |

⚠️ **拍板前不得在页面上、文档里、对外表述里把付费档说成「不限」**（任务单红线）。建议口径与 `pricing.json` 既有惯例一致（付费档多用 `-1` 或高上限），但**这是建议、未拍板**，请用户定稿后另行落卡（届时 `pricing.json` 三档从 `null` 改为目标值即可，无需改引擎）。

## 风险 / 未做项
- 付费档三档值仍为 `null`（沿用 `_DEFAULT_PLAN_LIMITS` 的 `-1` 存量默认 = 实际不限）——**本卡按裁定不落付费档**，等用户拍板。
- 未改前端页面 / `PRICING.md` / `docs/`（该维度在四处均未展示，无需同步）。
- 已提交本 worktree 分支 `wt/t_p1_8_ai_vis_quota`（`pricing.json` + 测试 + 本报告 + 变异脚本），未合入 develop（由指挥官决定合入时机）。

## 改动文件清单
- `pricing.json`（+1/-1，单行：`null` → `3`）
- `backend/tests/unit/test_p1_8_ai_vis_quota.py`（新增，5 用例）
