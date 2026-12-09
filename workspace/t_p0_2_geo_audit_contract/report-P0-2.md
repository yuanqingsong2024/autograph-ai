# 后端交接 - P0-2 · 对齐 GEO 网站审计契约（/geo-audit/website ↔ GEOSiteAudit.vue）

任务：t_cf8f44d8 · 分支：wt/t_cf8f44d8-p0-2-geo-audit-contract
裁定：**后端字段为准，前端适配后端**（未新造第三套字段，未重写审计引擎）

## 字段对照表（后端键 → 前端读法 → 值来源）

| 后端 summary 键 | 前端读法（GEOSiteAudit.vue） | 值来源（现成，非新算） |
|---|---|---|
| `avg_geo_score` | 概览「GEO 总分」 | `round(report.overall_geo_score, 1)` |
| `pages_analyzed` | 概览「分析页面」分子 | `report.analyzed_pages` |
| `total_pages` | 概览「分析页面」分母（**补齐**） | `report.total_pages` |
| `pages_failed` | （暂未渲染，保留） | `report.total_pages - report.analyzed_pages` |
| `dimension_avgs.structure` | 维度条「结构化程度」 | `round(report.avg_structure_score, 1)` |
| `dimension_avgs.answerability` | 维度条「引用友好度」（citation_score 代理） | `round(report.avg_citation_score, 1)` |
| `dimension_avgs.eeat` | 维度条「实体密度」（entity_score 代理，**补齐**） | `round(report.avg_entity_score, 1)` |
| `dimension_avgs.readability` | 维度条「可读性」（**补齐**） | `round(report.avg_readability_score, 1)` |
| `issues_summary.critical` | 概览「严重问题」 | `sum(1 for f in fix_list if f.get("priority") == "high")` |

### fix_list 项字段

| 后端 fix_item 键 | 前端读法 | 备注 |
|---|---|---|
| `dimension_label` | `{{ item.dimension_label }}` | **新增**，值 = `DIMENSION_LABELS[dimension]`（现成常量，未知维度回退原键） |
| `evidence_pages` | `v-for pageUrl in item.evidence_pages`，`:href="pageUrl"`，文案 `getUrlPath(pageUrl)` | **仍是 URL 字符串数组**，前端由「按对象读」改为「按字符串读」 |
| `dimension` / `priority` / `message` / `affected_pages` / `pages_analyzed` | 不变 | — |

### 严重问题数口径（本卡裁定）
`issues_summary.critical` = **fix_list 中 `priority == "high"` 的条目数**，与 PDF 分支
`geo_audit.py` `/report` 的 `issues_critical` **同口径**（`sum(1 for f in fix_list if f.get("priority") == "high")`）。
⚠️ 这**不是** `report_to_dict` 的 `critical_issues_count`（那是页面级 issue 统计，两套口径不同）。
本卡只输出这一个 `critical`，**不同时输出两个名字指两个值**。

## 改动摘要

### 后端
1. `backend/routers/geo_audit.py` `/website` 响应 `summary`：
   - 补 `total_pages`、`dimension_avgs.eeat`、`dimension_avgs.readability`（均为现成属性，非新算分）。
   - 新增 `issues_summary.critical`（fix_list high 计数，与 PDF 分支同口径）。
   - **字段名未改**，未输出 `analyzed_pages` / `overall_geo_score` / `dimension_scores` 等别名。
2. `backend/services/geo_audit_fix_list.py` `build_fix_list()`：
   - `fix_item` 新增 `dimension_label`，取自现成 `DIMENSION_LABELS`。

### 前端（本卡授权的字段适配范围）
3. `frontend/src/api/modules/geoAudit.ts`：
   - `AuditSummary` 改为后端那套（`pages_analyzed`/`avg_geo_score`/`dimension_avgs{structure,answerability,eeat,readability}`/`issues_summary{critical}`/`total_pages`/`pages_failed`）。
   - `EvidencePage` 由 `interface {url,title?,snippet?}` 改为 `type EvidencePage = string`。
   - `FixItem.evidence_pages` 同步为 `string[]`；补 `rank_reason?`。
   - `auditWebsiteGeo()` 返回 `data` 载荷裁剪为后端实际字段（移除不存在的 `url/domain/audit_time/top_issues/platform_recommendations`）。
4. `frontend/src/views/GEOSiteAudit/GEOSiteAudit.vue`：
   - 概览三块、四条维度条、`headerStats`、成功文案改读后端键。
   - 证据页 `v-for` 改为遍历 URL 字符串，`:href=字符串`、文案 `getUrlPath(字符串)`。
   - 未动 `response.data` 解包层（`client.ts` 拦截器那层解包是对的）。

## 涉及路径
- `backend/routers/geo_audit.py`
- `backend/services/geo_audit_fix_list.py`
- `backend/tests/unit/test_geo_audit_website_contract.py`（**新增契约测试**）
- `backend/tests/unit/test_keyword_domain_preexisting_bugs.py`（补 `_FakeReport` 桩 2 属性）
- `frontend/src/api/modules/geoAudit.ts`
- `frontend/src/views/GEOSiteAudit/GEOSiteAudit.vue`

## API / 行为变化
- `POST /api/v1/geo-audit/website` 的 `data.summary` **新增** `total_pages`、`dimension_avgs.eeat`、`dimension_avgs.readability`、`issues_summary.critical`；其余字段名不变。
- `data.fix_list[].dimension_label` **新增**。
- `data.fix_list[].evidence_pages` **仍是 URL 字符串数组**（未变，前端此前按错的对象读）。
- 未改：`report_to_dict()`（仍服务其它调用方）、GEO 审计引擎评分逻辑、`/report` PDF 分支。

## 契约测试 + 实跑输出

文件：`backend/tests/unit/test_geo_audit_website_contract.py`（5 用例，打真实端点 + monkeypatch 爬虫/评分，内存配额后端绕 Redis）。

```
$ env -u PYTHONPATH -u VIRTUAL_ENV backend/venv/bin/python -m pytest \
    backend/tests/unit/test_geo_audit_website_contract.py -q
========================= 5 passed, 1 warning in 2.53s =========================
```

断言覆盖：
- `test_summary_key_set_is_single_source` — summary 键集合固定，且 `analyzed_pages`/`overall_geo_score`/`overall_grade`/`dimension_scores` 0 命中。
- `test_dimension_avgs_has_four_keys` — 4 键 `structure/answerability/eeat/readability`，值为数值。
- `test_issues_critical_counts_high_priority_fixes` — `critical == count(priority==high)`，且 ≥1。
- `test_evidence_pages_are_url_strings` — 每项 `isinstance(str)` 且 `startswith("http")`。
- `test_fix_item_has_dimension_label` — `dimension_label == DIMENSION_LABELS[dimension]`。

### 变异验证（改回旧契约 ⇒ 变红）
临时把后端改回：`dimension_avgs` 键 `entity/citation`、`evidence_pages` 改对象数组 →
```
FAILED test_dimension_avgs_has_four_keys
FAILED test_evidence_pages_are_url_strings
==================== 2 failed, 3 passed ====================
```
另 3 个用例仍绿 ⇒ 断言精准（非全红 tautology）。**已恢复正确实现**，恢复后重跑：
```
$ ... -m pytest backend/tests/unit/test_geo_audit_fix_list.py \
    backend/tests/unit/test_keyword_domain_preexisting_bugs.py \
    backend/tests/unit/test_geo_audit_website_contract.py -q
======================= 59 passed, 11 warnings in 3.13s ========================
```

## 如何验证
- [x] summary 只有一套字段名：`sed -n '139,157p' backend/routers/geo_audit.py | grep -E '"(analyzed_pages|overall_geo_score|dimension_scores|overall_grade)"'` → **0 命中**
- [x] `dimension_avgs` 4 键，值来自现成 `avg_*_score`（契约测试 `test_dimension_avgs_has_four_keys`）
- [x] `issues_summary.critical` = fix_list high 计数（`test_issues_critical_counts_high_priority_fixes`），口径写明于本报告 + 代码注释
- [x] `fix_item.dimension_label` 取自 `DIMENSION_LABELS`（`test_fix_item_has_dimension_label`）
- [x] `evidence_pages` 前端按 URL 字符串渲染，类型同步 `string[]`（`test_evidence_pages_are_url_strings`）
- [x] 前端概览四块有值：GEO 总分 `avg_geo_score` / 分析页面 `pages_analyzed`·`total_pages` / 严重问题 `issues_summary.critical` / 四维度 `dimension_avgs` 四键
- [x] 证据页面可点击且显示 URL（`:href=字符串` + `getUrlPath`）
- [x] 失败态：审计异常走 `catch`→`ElMessage.error`，`auditResult` 保持 null → 显示既有 `el-empty`（第 323 行），不留 undefined/NaN
- [x] 后端 pytest：目标 3 文件 59 passed
- [x] 前端 `npx vue-tsc --noEmit`：**通过（exit 0）**
- [x] 前端 eslint（改动 2 文件）：**0 errors**（612 warnings 均为既有 prettier 风格，非本次引入）
- [x] 未改 `report_to_dict()`、未改审计引擎评分

## 风险 / 未做项
- **未做代理标注文案**（`answerability` 是 citation_score 代理、`eeat` 是 entity_score 代理）——按本卡边界，归 P1-6。
- 前端仅做「字段名适配」，未新增失败态 UI 组件（沿用既有 `el-empty`/`catch`/`ElMessage.error`）。若后续要求审计失败时在结果区显示内联错误卡片（而非 toast + 初始 el-empty），需另开卡。
- `_FakeReport` 桩（`test_keyword_domain_preexisting_bugs.py`）此前缺 `avg_entity_score`/`avg_readability_score`，因后端成功路径现读这两个值而补齐——属测试桩跟进新契约，非放宽断言。
- 维度条「实体密度」映射到 `dimension_avgs.eeat`、「引用友好度」映射到 `answerability`——中文标签是前端既有文案，本卡未改标签文字（改标签语义归 P1-6）。
