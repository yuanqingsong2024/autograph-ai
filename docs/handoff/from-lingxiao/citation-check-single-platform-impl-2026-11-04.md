# 后端交接 · ACP-02 免费档 citation_check 单平台强制

- **作者**：后端（雷霆）
- **日期**：2026-11-04
- **任务卡**：t_18f36586（ACP-02）
- **契约来源**：`docs/design/architecture-citation-check-single-platform-2026-11-04.md`（commit da1d4d14）
- **分支**：`feat/citation-check-single-platform-20261104`（基点 `github/develop@52de98d6`，开发期 develop tip 未前进）
- **PR**：https://github.com/yuanqingsong2024/autograph-ai/pull/3 （base=`develop`，head 同上；未合入，合并由指挥官执行）

---

## 一、改动文件清单

| 文件 | 改动 | 说明 |
|---|---|---|
| `backend/services/citation_tracker_service.py` | 新增 `FREE_TIER_PLATFORMS`（5 项）、`FREE_TIER_DEFAULT_PLATFORM="perplexity"`、`UnknownCitationPlatformError`、`CitationTracker.resolve_platform_config()`、`scan_platforms(platform_ids)`；`check_citation` 平台解析不再回落 doubao | ADR-001/ADR-005 |
| `backend/routers/citation_tracker.py` | `CitationCheckRequest` 增 `platforms: Optional[List[str]]`；新增 `_normalize_requested_platforms` / `_resolve_effective_platforms` 纯函数；`check_citation` 按档位解析并新增响应字段；`/track`、`/rescan` 补配额闸并复用同一解析；`GET /platforms` 下发 `tier.allowed_platforms` 并删除 `:878` 死路由；`observe` 修 `'settings' in dir()` 恒假（P-06） | ADR-002/003/004，P-02/P-05/P-06 |
| `backend/core/settings.py` | `Settings` 显式声明 `JINA_READER_API_KEY` 字段（observe 修复所需，`extra="ignore"` 下未声明恒 None） | P-06 连带 |
| `backend/tests/unit/test_citation_single_platform.py` | 新增 6 个服务层用例（白名单一致性、未知平台报错、Jina 计数口径） | 本卡新增 |
| `backend/tests/api/test_citation_single_platform_free.py` | 新增 18 个真实端点行为用例（覆盖免费/付费 4 条验收 + 配额净 0 + `/track`/`/rescan`/`/platforms`） | 本卡新增 |
| `backend/tests/api/test_citation_observation.py` | 假绿用例改为真实签名断言（`_has_quota_dependency`） | 本卡修正 |

**未动**：`pricing.json`（0 行）、`AI_PLATFORMS`（仍 14 项）、付费档配额与行为、`backend/services/ai_citation_detector.py`（死路径，设计文档未要求动）。

---

## 二、契约字段逐条对照（设计文档 §4.1 / §4.2 / §4.3）

| 契约点 | 实现 | 测试 |
|---|---|---|
| 请求 `platforms: Optional[List[str]]`（优先于单值 `platform`；空列表等同 None） | `CitationCheckRequest.platforms`；`_normalize_requested_platforms` 显式把空列表归一为 `None` | `test_free_empty_platform_list_falls_back_to_default` |
| 免费档不传 → `["perplexity"]`，`total_platforms_checked == 1` | `_resolve_effective_platforms("free", None)` → `[FREE_TIER_DEFAULT_PLATFORM]`；响应带 `total_platforms_checked/effective_platforms/tier_applied` | `test_free_default_scans_only_perplexity` |
| 免费档传 `[kimi]` → 只查 kimi | 校验 `pid in FREE_TIER_PLATFORMS` 后单平台扫描 | `test_free_single_selected_platform_kimi` |
| 免费档传 ≥2 个 → **400 `FREE_TIER_SINGLE_PLATFORM`（选择方案 A，不裁剪）**，净扣 0 | `len(requested) > 1` 抛 400；中间件对 4xx 退配额（`quota_middleware.py:227`），`QuotaInfo._refunded` 幂等 | `test_free_multi_platform_returns_400_and_refunds_quota`（断言 400 + `_used == before`） |
| 免费档白名单外平台 → 400 `INVALID_PLATFORM`（不回落豆包） | `pid not in FREE_TIER_PLATFORMS` → 400；服务层 `UnknownCitationPlatformError` | `test_free_invalid_platform_returns_400_without_charge` |
| 付费档不传 → 全平台 = `AI_PLATFORMS` 14，**不得因免费白名单扩大** | `_resolve_effective_platforms(非 free, None)` → `list(AI_PLATFORMS.keys())`（14） | `test_paid_default_scans_all_ai_platforms`（pro/agency/enterprise 参数化；断言 youcom/phind 不在集合） |
| 付费档勾选子集 | 校验 `p in AI_PLATFORMS` 后按子集扫描 | `test_paid_subset_still_supported` |
| 响应新增 `total_platforms_checked / effective_platforms / tier_applied` | 单平台与全平台两个分支均写入 | 各用例逐项断言 |
| 错误 detail 用 `{"error_code", "message"}` 形状 | 400 两条错误均为此形状 | `test_free_multi_platform_returns_400_and_refunds_quota` 等 |
| P-02：`/track`、`/rescan` 挂配额闸并复用同一解析 | 两端点签名加 `quota: QuotaInfo = Depends(require_quota(QuotaFeature.CITATION_CHECK))`；`/track` 免费档多平台 400、`/rescan` 免费档白名单外平台 400 | `test_free_track_multi_platform_rejected_without_charge`、`test_track_quota_gate_returns_429_after_free_limit`、`test_rescan_has_quota_gate_and_single_platform` |
| P-05：`GET /platforms` 下发 `tier.allowed_platforms` | 端点新增 `tier` 对象（plan/allowed_platforms/default_platform/max_platforms_per_request）；免费读取 `resolve_quota_subject(user_id).plan` | `test_platforms_endpoint_reports_free_tier_whitelist`、`test_platforms_endpoint_reports_paid_full_set` |
| P-06：observe 恒 503 | `'settings' in dir()` → 直接引用模块全局 `settings`；未配置 key 仍 503（不扣费） | 既有 observe 用例（无 key 503 行为不变）；按设计文档，配了 key 才测 200 |

---

## 三、Jina 调用数改前/改后实测（ADR-005 口径：`CitationTracker._search_with_jina` 调用次数，打桩计数、不打生产 Jina）

实测脚本（`/tmp/acp02_measure.py`）输出：

```
改前（不传平台 / scan_all_platforms）_search_with_jina calls = 14
改后（免费档单平台 perplexity）calls = 1
改后（免费档单平台 kimi）calls = 1
改后（免费档单平台 youcom）calls = 1
改后（免费档单平台 phind）calls = 1
改后（免费档单平台 metaso）calls = 1
AI_PLATFORMS count = 14, FREE_TIER_PLATFORMS count = 5
```

- 免费档单次最坏：**14 → 1**（降至改前约 **1/14**，优于产品口径「≈1/5」）
- 免费档 3 次配额周期累计最坏：42 → 3（−92.9%）
- 付费档不传平台：14 次（**与改前一致，零变化**）
- 同一度量也由 `test_paid_default_scans_all_ai_platforms`（14 次）与 `test_free_*`（1 次）以 pytest 形式锁死

---

## 四、≥2 平台的处理方式

**选方案 (A)：返回 400 `FREE_TIER_SINGLE_PLATFORM`，不裁剪。**

- 理由（设计文档 ADR-004）：诚实、可测、退款路径已被既有机制验证。
- 不重复扣配额证据链：
  1. `require_quota` auto 模式在依赖入口 `consume_or_raise` 仅扣 1 次；
  2. 400 由端点抛 `HTTPException`，退出期 `quota_middleware.py:227`（`status != 429 and info.consumed`）触发 `refund()` → 净扣 0；
  3. `QuotaInfo._refunded` 保证退款幂等。
- 测试（真实行为断言，非 mock）：`test_free_multi_platform_returns_400_and_refunds_quota` —— 断言 HTTP 400 + `detail.error_code == "FREE_TIER_SINGLE_PLATFORM"` + `jina_calls == []` + 请求后 `quota_usage.citation_check.used == 请求前`（净 0）。

---

## 五、pytest 命令与通过数（在 worktree 内、主仓 venv、`env -u PYTHONPATH -u VIRTUAL_ENV`）

```bash
cd /Volumes/software/new-code/autograph-acp-backend
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
```

- **全量**：`1381 passed, 34 skipped, 2 xfailed, 4 warnings in 73.64s`（基线 1357 passed / 34 skipped / 2 xfailed；+24 为本卡新增，无新增 failed/error）
- **新增测试**：`backend/tests/unit/test_citation_single_platform.py`（6）+ `backend/tests/api/test_citation_single_platform_free.py`（18）= 24 全过
- **配额回归**（QUOTA-01 12 文件 + citation 相关）：`112 passed`（含 `test_qa1016_quota_refund.py`、`test_qa1016_quota_429.py`、`test_quota_gate.py`、`test_seo_quota.py`、`test_p1b_quota_contract.py`、`test_p1b_quota_usage.py`、`test_p1a_resource_quota.py`、`test_p1b_keyword_quota.py`、`test_p2_quota_reset_guard.py`、`test_quota_engine_gap010.py`、`test_citation_observation.py`、`test_citation_verify_api.py`）
- **失败仍退配额**：`backend/tests/unit/test_qa1016_quota_refund.py` 全过（并入 112）

---

## 六、PR 与 tip SHA

- PR：https://github.com/yuanqingsong2024/autograph-ai/pull/3 （base=`develop`，head=`feat/citation-check-single-platform-20261104`）
- 实现提交：`727d85fb`（feat(citation): 免费档 citation_check 单平台强制（ACP-02））
- 设计文档提交（前序）：`da1d4d14`
- 分支 tip 见完成回执 `metadata.tip_sha`（本报告提交后的 `git rev-parse HEAD`）。

---

## 七、已知限制 / 未做项

1. **BUG-02（Jina 响应解析，commit 66abd42c）不在 develop**：`was_cited` 命中判定仍可能恒 `False`（`_search_with_jina` 读 `result.get("results")`，而 Jina 实际返回 `{"code":200,"data":[...]}`）。这不影响本卡「平台数/Jina 次数」验收（调用发生在解析前），但**结果正确性**需另卡带回（设计文档 P-08 推荐「另开卡」）。
2. **`/rescan` 免费档对白名单外平台**（如付费用户建的 doubao 追踪任务在免费档下重扫）→ 400 `INVALID_PLATFORM`（复用同一解析的必然结果，设计文档 P-02 认可的口径；免费用户本就只能用单平台创建任务）。
3. **observe 修复后的 200 行为**依赖 `JINA_READER_API_KEY` 配置（未配置仍按原契约 503、不扣费）；当前 CI/本地环境未配置 key，未对 200 分支做实跑。
4. **`/track` 新增配额闸是行为变更**：免费档限 3 次（citation_check=3），第 4 次创建追踪任务将 429（原本无闸可无限建）。这是设计文档 P-02 的推荐默认值，QA 回归时注意。
5. 付费档「全平台」= 14（现状真值），若产品口径要求 5（perplexity/kimi/metaso + youcom/phind）需另立卡（P-03，本卡按「不改付费档」硬约束实现）。
6. `github/develop` tip 本次复核未前进（仍为 52de98d6）；如后续前进，合并 rebase 由指挥官执行。