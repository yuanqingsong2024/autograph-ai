# P2-双退款回归用例（@qa 产出文档）

> QA 2026-10-29 06:56 CST。仓库：`/Volumes/software/new-code/autograph-pricing`
> 发件时 HEAD：`aaac36e0`
> 权威派单：`workspace/pricing/§146-零鉴权批2派单与P0.5清单事实订正.md` §183
> 产出文档（@backend）：`workspace/pricing/P2-归位准备-05-配额双退款修复-backend.md`

## 0. 一句话

为 §177 配额双退款存量缺陷补 4 条同构回归用例（`technical_seo` / `geo_audit` /
`geo_score` / `keyword_research expand`），断言语义 = **先抬基线到 1 → 触发异常 →
配额净变化 = 0**（修复前双退 → 净变化 -1）。落在
`backend/tests/unit/test_keyword_domain_preexisting_bugs.py`（从真实分支 57e1e6ef
恢复 + 追加缺陷 3 段落）。变异验证（去 `not self._refunded`）4 条全红 ✅。

## 1. 背景与根因（§177 / §183）

- `require_quota`（`backend/middleware/quota_middleware.py:222`）是 **yield 依赖**：
  端点抛出非 429 异常 → 依赖退出路径自动 `await info.refund()`。
- 多个端点**同时**在 `except Exception` 里手动 `await quota.refund()`（端点内退款）。
- 修复前：同一 `QuotaInfo` 实例被退款 **2 次**（端点内 1 次 + 依赖退出 1 次）→ 净退 2
  → 用户白拿 1 单位配额。
- 修复（@backend `f05aa581`，已入链）：`QuotaInfo._refunded` 幂等标志 —— refund
  成功后续 set，第二次调用直接跳过 ⇒ **一处覆盖 8 处调用点**。

## 2. 4 条用例（逐条位置）

| # | 文件（端点） | 声明行 | refund 行 | 触发异常方式 | 路径 |
|---|---|---|---|---|---|
| ① | `routers/technical_seo.py` analyze | :115 | :154 | monkeypatch `TechnicalSEOChecker.analyze_page` 抛异常 | `/api/v1/technical-seo/analyze` |
| ② | `routers/geo_audit.py` website | :84 | :157 | monkeypatch `WebsiteGEOAuditService.audit_website` 抛异常 | `/api/v1/geo-audit/website` |
| ③ | `routers/geo_score.py` analyze/text | :316 | :404 | monkeypatch `GEOCitabilityScorer.score` 抛异常 | `/api/v1/geo-score/analyze/text` |
| ④ | `routers/keyword_research.py` expand | :84 | :125 | monkeypatch `KeywordResearchService.expand_keywords` 抛异常 | `/api/v1/keywords/expand` |

用例名（`backend/tests/unit/test_keyword_domain_preexisting_bugs.py` 末尾缺陷 3 段）：
- `test_technical_seo_analyze_error_path_refunds_quota_exactly_once`
- `test_geo_audit_website_error_path_refunds_quota_exactly_once`
- `test_geo_score_text_error_path_refunds_quota_exactly_once`
- `test_keyword_expand_error_path_refunds_quota_exactly_once`

### ⚠️ geo_score 端点选择的说明（关键决策，§183 派单原指 :307）
派单表格列 `geo_score.py:307`（`/analyze`，**manual 模式**）：但该端点 `consume()`
在 :295（成功路径末尾），异常路径 :305-308 触发时 `consumed=False`（还没扣费）
→ `refund()` 因 `if self.consumed` 为 False **变成空操作** → **该端点根本不存在
「端点内 refund + 依赖退出 refund」叠加的双退路径**（探针实证：异常前后 used 不变，
且变异版也相同）⇒ 若按 :307 写用例会**恒绿、变异不红**（无守护价值）。

改用同文件 **:404 `analyze/text`（auto 模式）**：依赖入口即 consume（used+1）→
异常时端点内 refund(:404) + 依赖退出 refund 叠加 = **双退语义真实存在**（探针实证：
修复版净变化 0 / 变异版 -1）。这是「同文件的等价双退调用点」，覆盖同一
`QuotaFeature.GEO_SCORE`，断言语义与派单范式完全一致。

## 3. 断言范式（照抄 fanout 现有用例）

```python
# ① 成功调用：抬基线到 ≥1
r1 = client.post(...); assert r1.status_code == 200
baseline = _used_for(user, feature); assert baseline >= 1

# ② 触发异常（monkeypatch service 抛 RuntimeError）
r2 = client.post(...); assert r2.status_code == 500

# ③ 断言净变化 = 0（回到基线；修复前双退时 = -1）
after = _used_for(user, feature)
assert after == baseline, f"净变化应为 0，实际 {after - baseline}"
```

⭐ 不断言 `engine.refund` 调用次数（实现细节）—— 断言**可观测配额净变化** = 行为判据
（与第 ⑩ 道门禁「判据只认运行时形态」同源）。

## 4. 变异验证（派单验收核心）—— 4 条全红 ✅

隔离副本（⛔ 未碰工作区生产文件）：改 `quota_middleware.py` 的
`if self.consumed and not self._consume_failed and not self._refunded:` →
`... and True:`（去掉幂等）。

```
变异副本 pytest 4 条 → 4 failed（全部转红）✅
  FAILED test_technical_seo_analyze_error_path_refunds_quota_exactly_once
  FAILED test_geo_audit_website_error_path_refunds_quota_exactly_once
  FAILED test_geo_score_text_error_path_refunds_quota_exactly_once
  FAILED test_keyword_expand_error_path_refunds_quota_exactly_once
```
**变异后双退成立 → 净变化 -1 → 用例红** ⇒ 证明 4 条用例**有鉴别力**（不是恒绿）。
还原后工作区 `git diff` 空（零污染）。

## 5. 阳性对照（派单验收）

4 条用例本身即「异常路径确实退了一次」的行为验证：`baseline ≥ 1`（先成功消费）+
异常后 `after == baseline`（恰好退 1 次回到基线）。若退款完全失效（如 refund 永不
执行）→ after = baseline + 1 ≠ baseline → 红。故 4 条同时充当**正向对照**（不恒绿）。

## 6. 相关文件说明

- `test_keyword_domain_preexisting_bugs.py` 从**真实分支 57e1e6ef** 恢复（派单要求：
  该文件真实分支有、工作仓无 ⇒ 归位须带回）；追加缺陷 3 段落后共 **25 条用例**
  （fanout 11 + group 9 + MCP 1 + 双退款 4）。
- 部署：文件恢复时曾短暂出现 `test_mcp_group_tool_reports_actual_group_count`
  红灯（`total_groups` 2 vs 4）——根因是恢复过程中模块加载顺序；当前 HEAD
  （`backend/mcp_integration/tools/keyword_research.py:143` = `len(groups.get("groups", []))`）
  下该用例 **1 passed**，非阻塞。
- ⚠️ 工作区曾出现他人在途文件 `test_p2_b5_anon_auth.py`（未跟踪，12 条 cost-stats
  匿名 401 用例红灯）——**非本人文件、未修改未提交**；HEAD 推进后已由他人处理，
  当前完整全量（无 ignore）**1296 passed / 0 failed**。

## 7. 全量实跑（发件时 HEAD=aaac36e0，2026-10-29 06:55）

### 命令
```bash
cd /Volumes/software/new-code/autograph-pricing
PYTHONPATH=$PWD/autograph-content-sdk \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  -m pytest backend/tests -q --no-header -p no:cacheprovider --tb=no -W ignore::DeprecationWarning
```

### 真实输出（尾部）
```
FULL_EXIT=0
=========== 1296 passed, 34 skipped, 2 xfailed, 4 warnings in 47.82s ===========
```

### 门禁（同一时刻）
```
FAST_EXIT=0（14 道全绿）｜ GATE10_EXIT=0
```

### 单文件 25 条用例
```
backend/tests/unit/test_keyword_domain_preexisting_bugs.py → 25 passed
```

## 8. 提交

- 仅提交 `backend/tests/unit/test_keyword_domain_preexisting_bugs.py`（含本文件恢复
  内容 + 缺陷 3 的 4 条 §177 用例）。
- ⛔ 未触碰：`backend/routers/keyword_research.py` / `keyword_research_service.py`
  （@backend §167③ 合并成果）、`backend/middleware/quota_middleware.py`（@backend
  f05aa581 已入链）、`test_p2_b5_anon_auth.py`（他人文件）。
- ⛔ 不 merge / 不 push / 不跑 alembic / 不写生产库。