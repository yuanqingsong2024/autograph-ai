# 后端交接 · CORE-EEAT v20.2.0 发布门禁（vendoring + core_eeat 字段 + 独立配额）

> 任务：`t_6fee22e1`（CORE-EEAT-03 · 后端实现）
> 执行：@backend（雷霆）2026-11-12
> 基线：develop tip `1e94c2ce`（执行时核对，未前移）→ 本卡 commit 后 `d59b43d9`
> 上游方案：`workspace/t_99b14441/architecture-core-eeat-接入方案.md`（726 行，照此实现）
> 口径唯一事实源：林辰交接卡 `~/.hermes/shared/handoff/from-linchen/content-quality-auditor-20261112.md`

## 改动摘要

在 develop 上实现 CORE-EEAT 发布门禁后端侧：vendoring 钉死 Aaron Marketing
Skills v20.2.0 的 `content-quality-auditor` 子集（9 个上游文件逐字未改 + LICENSE +
本地 NOTICE + MANIFEST.sha256），新增独立 service 计算 `core_eeat` 结论并作为
**独立字段**写入 `quality_report`（不覆盖原四门 `gates`），纳入 `overall_passed`
判定与送审否决（BLOCK 新错误码 `GEO_CORE_EEAT_BLOCKED`），新增**独立配额**
feature `core_eeat_audit`（含失败退配额），API 文案写明「不保证排名或 AI 引用」。

## 涉及路径

| 路径 | 改动 |
|------|------|
| `backend/vendor/aaron-marketing-skills-v20.2.0/` | **新增**：vendored 钉死副本（见 §vendoring） |
| `backend/services/core_eeat_audit_service.py` | **新增**：审计服务（vendor 探测 → 装配 run → rubric-score.py 子进程 → core_eeat 组装 → 落库联动） |
| `backend/services/core_eeat_observation.py` | **新增**：80 项观察 LLM 适配器（只判 state/证据，不产分数） |
| `backend/routers/geo_promotion_business.py` | 新增 `POST /assets/{id}/versions/{vid}/core-eeat-audit`（manual 配额） |
| `backend/schemas/geo_trusted.py` | `GEOErrorCode` 增 `GEO_CORE_EEAT_BLOCKED`/`GEO_CORE_EEAT_UNDECIDED`/`GEO_CORE_EEAT_RUNTIME_UNAVAILABLE`；新增 `CoreEeaTAuditRequest` |
| `backend/services/geo_asset_review_service.py` | `submit_for_review` BLOCK 显式优先否决（原四门逻辑零改动） |
| `backend/services/quota_engine.py` | `QuotaFeature.CORE_EEAT_AUDIT` + `_DEFAULT_PLAN_LIMITS` 四 plan 键 |
| `backend/services/resource_quota_service.py` | `FEATURE_NAMES_CN["core_eeat_audit"]` |
| `backend/routers/quota.py` | `QUOTA_FEATURE_LABELS` |
| `pricing.json` | `quota_features.enum` + `by_plan` 四 plan |
| `backend/tests/unit/test_core_eeat_audit.py` | **新增**：18 用例 |
| `backend/tests/api/test_core_eeat_audit_routes.py` | **新增**：6 用例 |

commit（develop，未推远端）：
- `5efae3cd` feat: 钉死 v20.2.0 vendoring + core_eeat 门禁 + 独立配额
- `180d6f17` fix: 补入 vendored LICENSE（全局 `.gitignore_global` 忽略 LICENSE，需 `git add -f`）
- `0876d2cd` fix: CORE-EEAT API 测试配额读取改用 asyncio.run（get_usage 为 async）
- `d59b43d9` fix: CORE-EEAT API 测试落库断言适配 seed 报告结构

## A. Vendoring（钉死 + 归属）

- 落点：`backend/vendor/aaron-marketing-skills-v20.2.0/`（方案 §4.2）
- 下载来源固定 tag：`https://codeload.github.com/aaron-he-zhu/aaron-marketing-skills/tar.gz/refs/tags/v20.2.0`
- tarball sha256：`d58a12de58827161337f32ab0760cc9d6e3c033c0a72a709f4a8a2d5e43c36cf`（实测一致）
- 上游文件**逐字未改**（NOTICE 与 README 均已声明零改动）：
  落盘校验见 `workspace/t_6fee22e1/manifest_check.txt`（`shasum -a 256 -c MANIFEST.sha256` 全 OK）

| 相对路径 | sha256 | 备注 |
|---------|--------|------|
| `LICENSE` | `664cd12e1c315650bf14cb1385359d13d4724ac03940ac10918390ef78e4f5e7` | Apache-2.0 全文 202 行（被全局 .gitignore 忽略，`-f` 入库） |
| `seo-geo/tune/content-quality-auditor/SKILL.md` | `24d7edeaf3692404b19e3b87d9605a2f9281e9ebe2145591fc4c99e0974de08c` | 口径锚点文档（非运行入口） |
| `references/auditor-runbook.md` | `2fddd2dd19dd4b95676715bec812c8e3866bac9e3399b204977b37c017cf70c4` | |
| `references/scoring-semantics.md` | `c4e3eb8c5dc6d3e5dd2d30594a85b2610df2addce829e305c365ce9311b6b59b` | |
| `references/core-eeat-benchmark.md` | `70177b0f097301ea8451cec228f10b0f8b66e49027c33631c185ec39d8771a96` | 80 项基准 |
| `references/framework-catalog.json` | `931ac8f66f96d211ec704713f88f5a98d15250659e83c9fffc6c71987d37ba68` | catalog_version=20.2.0 |
| `references/framework-catalog.schema.json` | `84d45e42a62b365f5e97c7a19740a66a5e6d09b10d89feec01029e6f3b72ec13` | 可选（测试/自检） |
| `references/audit-run.schema.json` | `2e1ba86c930a6d1a6385fed60a9351c9811cf2610b50af374e7691b6412ae5ba` | run 输入契约 |
| `scripts/rubric-score.py` | `c328acfa495c432d2b7f70ade64804ac5b8227ca39be9e69c4e1db3d1d745915` | 唯一分数来源（子进程 CLI） |

本地新增（非上游）：`NOTICE`（Apache-2.0 §4(d) 归属）、`README.vendored.md`（来源/tag/日期/升级流程/改动记录）、`MANIFEST.sha256`。

grep 自证（落盘 `grep_no_main_ref.txt`）：运行时代码（service/observation/router）对
`git clone|git fetch|npx skills|refs/heads/main|github.com|http(s)://` **0 命中**。

## B. `core_eeat` 字段与 `overall_passed`

### 字段样例（SHIP，80 项全 pass）

```json
{
  "verdict": "SHIP", "status": "DONE", "score_state": "SCORED",
  "raw_score": 100, "final_score": 100, "cap_applied": false,
  "veto_items_failed": [], "veto_count": 0, "fix_items": [],
  "coverage": 100, "score_confidence": "high",
  "score_interval": [100, 100], "dimension_coverage": {"C": 100, "O": 100, "R": 100, "E": 100, "Exp": 100, "Ept": 100, "A": 100, "T": 100},
  "dimension_scores": {"C": 100, "O": 100, "R": 100, "E": 100, "Exp": 100, "Ept": 100, "A": 100, "T": 100},
  "gaps": [],
  "profile": "product-review", "content_type": "product-review", "market": "us",
  "target": "审计资产#v1", "observed_at": "2026-11-12",
  "run": {...}, "scorer_output": {...},
  "upstream_version": "20.2.0", "license": "Apache-2.0",
  "catalog_version": "20.2.0", "schema_version": "3.0"
}
```

- 一票否决（T04）样例关键值：`verdict=FIX, status=DONE_WITH_CONCERNS, cap_applied=true, final_score=min(raw,59), veto_items_failed=["CORE-EEAT-T04"]`
- 二票否决（C01+R10）：`verdict=BLOCK, veto_items_failed=["CORE-EEAT-C01","CORE-EEAT-R10"], **无 final_score**`
- 缺证据（T04 unknown）：`score_state=NOT_SCORED, verdict=UNDECIDED, status=NEEDS_INPUT, **无 raw/final**`
- 否决 ID 白名单：仅 `CORE-EEAT-C01/CORE-EEAT-R10/CORE-EEAT-T04`（scorer 输出短 ID 映射全称，白名单外过滤）

### `overall_passed` 判定表（代码注释 + 测试固化）

| CORE-EEAT verdict | 原四门 | overall_passed | error_code | 送审 |
|-------------------|--------|----------------|------------|------|
| 无 core_eeat | 全过 | true（现状） | 无 | 放行 |
| 无 core_eeat | 任一失败 | false（现状） | 沿用现有 | 拒绝 |
| SHIP | 全过 | true | 无 | 放行（人审必需） |
| SHIP | 任一失败 | false | 沿用现有 | **拒绝**（SHIP 不放行四门失败） |
| FIX | 全过 | true（**不置 false**） | 无 | 放行（带 fix_items；人审必需） |
| FIX | 任一失败 | false | 沿用现有 | 拒绝 |
| **BLOCK** | 任意 | **false** | **GEO_CORE_EEAT_BLOCKED** | **拒绝（显式优先）** |
| UNDECIDED | 全过 | true（不算失败） | 无 | 放行（前端展示未出分；不得当 SHIP） |
| UNDECIDED | 任一失败 | false | 沿用现有 | 拒绝 |

落库联动仅发生在 BLOCK：`overall_passed=false` + `status=quality_failed` +
`error_code=GEO_CORE_EEAT_BLOCKED`（`apply_core_eeat_to_report`）。FIX/UNDECIDED
**不改** overall_passed。`submit_for_review` 在现有四门检查**之前**显式 BLOCK 否决。

### NOT_SCORED 自证（验收 B 硬约束）

实证落盘 `verify_service.txt` case6 + `pytest_core_eeat.txt`（单元 3 条自证）：
- 缺 vendor 文件 ⇒ `check_runtime` 非 None ⇒ `core_eeat` 只有
  `score_state=NOT_SCORED / status=BLOCKED / verdict=UNDECIDED` + `runtime_error`，**无分数键**；
- vendor 文件齐全但 `rubric-score.py` 非零退出 ⇒ 抛 `CoreEeaTRuntimeUnavailable`；
- 观察含非法 state ⇒ scorer 报错 ⇒ runtime 不可用（不编造分数）。

代码中 **不存在任何默认分/兜底分常量**（grep 自证 + 测试）。

### 三类结果复现（rubric-score.py 真实执行）

落盘 `verify_scorer.txt`：

```
one_veto_T04:          SCORED FIX  DONE_WITH_CONCERNS raw=98 final=59 cap=True  veto=['T04']
two_veto_BLOCK:        SCORED BLOCK DONE               raw=97 final=None cap=False veto=['C01','R10']
unknown_UNDECIDED:     NOT_SCORED UNDECIDED NEEDS_INPUT raw=None final=None
all_pass_SHIP:         SCORED SHIP  DONE               raw=100 final=100
two_veto_plus_unknown: NOT_SCORED BLOCK DONE           raw=None final=None veto=['C01','R10']
```

80 项缺证据落 `unknown`（无 renormalization，权重只由 scorer 从
`framework-catalog.json` 读取，任何代码/提示不得重分配）。

## C. 送审与 API 文案

- `POST /assets/{asset_id}/versions/{version_id}/core-eeat-audit`：
  - `submit`（人工/前端）触发：body 含 `profile/content_type/market/observed_at/items(可选)/skip_confirmations(可选)`
  - 成功 200 `{success, data: {core_eeat}}`（与落库一致）
  - **文案**（docstring/响应 message）：「CORE-EEAT 审计为内容质量质检摘要，
    **不保证排名或 AI 引用**；本审计不构成对搜索结果、引用或流量的任何承诺。」
  - 审计结论**只写入 `quality_report.core_eeat`**，不写入已发布正文、不自动批准/发布
    （`publish_asset` 只认人工 `approved`，代码路径上不存在自动写入已发布内容的写入）
- `submit_for_review`：BLOCK ⇒ 409 `GEO_CORE_EEAT_BLOCKED`；FIX/UNDECIDED 放行。
- 分数语义仅质检摘要，无「提升排名/保证被 AI 引用」类承诺（grep 无此类文案）。

## D. 独立配额

- `QuotaFeature.CORE_EEAT_AUDIT = "core_eeat_audit"`（**禁止复用 eeat_analyze**；
  grep 自证落盘 `grep_no_eeat_analyze.txt`：CORE-EEAT 路径 0 命中 `eeat_analyze`）
- `quota_engine._DEFAULT_PLAN_LIMITS`：free=2 / pro=-1 / agency=-1 / enterprise=-1
- `pricing.json quota_features`：`enum` 增 `core_eeat_audit`；`by_plan` free=2、
  pro/agency/enterprise=-1（建议初值，**待定价方定稿**；pricing.json 为定价唯一
  事实源，`_load_pricing_derived_limits` 自动派生，无需新代码）
- `FEATURE_NAMES_CN["core_eeat_audit"]="CORE-EEAT 审计"`（resource_quota_service 唯一来源，
  契约模块动态引用）；`QUOTA_FEATURE_LABELS[CORE_EEAT_AUDIT]="CORE-EEAT 审计"`
- 扣费/退款语义：
  - runtime 探测失败（vendor 缺文件）⇒ **不扣费**，200 + NOT_SCORED（#3）
  - 审计执行失败（观察层/scorer 异常）⇒ **手动 `quota.refund()`** 后退配额，
    200 + NOT_SCORED + runtime_error（服务未成功提供结论）
  - 成功（含 SHIP/FIX/BLOCK/UNDECIDED/NOT_SCORED-覆盖不全）⇒ 扣 1 不退（服务已提供结论）
- 配额测试（API）：
  - 正常扣费：success 用例 before→after +1（free 档限额 2）
  - 失败退配额：坏 state ⇒ scorer 非零退出 ⇒ NOT_SCORED 且用量恢复 before
  - runtime 不可用：不扣费（用量不变）
  - 资产不存在：404 且不扣费

## E. 边界（不做）

- ✅ 未改写原四门 `fact_consistency/source_coverage/prohibited_claim/geo_structure`（gates 逐字保留）
- ✅ 未替换 `/geo/eeat` + `EEATAnalyzer`（并存门禁）
- ✅ 未做 `geo-content-optimizer` / `serp-markup-builder`、未用 `npx skills add`、未装 120 技能
- ✅ 未合 main、未建/推 release、未改 Railway/生产面板（当前无生产部署）
- ✅ 无自动写入已发布正文的代码路径
- ✅ 无编造分数/兜底分数路径（NOT_SCORED 自证）

## F. 自测与测试计数

执行环境：独立 worktree（detached develop tip `d59b43d9`）+ 主仓 venv
（`backend/venv/bin/python`）+ `env -u PYTHONPATH -u VIRTUAL_ENV`
（Hermes 会话注入会假红，已按戒律排除）。

| 测试集合 | 计数 | 落盘 |
|---------|------|------|
| 新增单元（core_eeat 字段/判定表/自证/送审） | 18 passed | `pytest_core_eeat.txt` |
| 新增 API（扣费/退费/BLOCK/UNDECIDED/runtime 不可用/404） | 6 passed | `pytest_core_eeat.txt` |
| 受影响面既有子集（质量门/送审/下游路由/配额/定价一致性） | 153 passed | `pytest_affected_subset.txt` |
| **全量后端测试** | **1439 passed / 6 skipped / 2 xfailed / 0 failed** | `pytest_full.txt` |

自检脚本（主仓 venv 实跑）：`verify_scorer.txt`（三类结果复现）、`verify_service.txt`
（6 项服务自检，含 NOT_SCORED 自证）、`verify_router.txt`（路由注册 +
`validate_plan_limits` 0 错误 + pricing 派生值）。

## 风险 / 未做项 / 待确认

1. **`core_eeat_audit` 数值待定价方定稿**（当前 free=2/pro=-1/agency=-1/enterprise=-1
   为架构建议值，pricing.json 已按此写入并在 README/本报告注明）。
2. **观察层提示词为初版**：`ModelCoreEeaTObservationAdapter` 的 80 项判定 prompt
   锚定 vendored benchmark，未做 Prompt 调参；无模型/模型失败时 fail-closed 返回
   NOT_SCORED（不扣费），**不会**产生假判定。后续调参不改变字段契约。
3. **UNDECIDED 送审默认放行**（与未审计一致，兼容现状）；「送审前必须完成
   CORE-EEAT 且不得 UNDECIDED」的产品开关不在本卡范围（方案 §15.2 待产品明示）。
4. **头部 vendor 目录 LICENSE**：全局 `~/.gitignore_global` 忽略 `LICENSE`，后续
   保持/升级 vendored 副本时需要 `git add -f`，README 已注明。
5. 本次 4 个 commit 均在本地 develop；**未推 GitHub/Gitee**（本卡约定不推；远端
   对齐由编排方后续统一处理）。
6. `workspace/t_6fee22e1/` 下的验证脚本/证据不入库（同 t_99b14441 方案文档约定）。

## 如何验证（QA 回归要点）

1. `POST /api/v1/geo-promotion/assets/{id}/versions/{vid}/core-eeat-audit`（body 可带
   `items` 80 项观察）→ 200 + `core_eeat`；配额 `core_eeat_audit` +1。
2. 两票否决（items 中 `C01`、`R10` 为 fail）→ BLOCK；随后送审 409
   `GEO_CORE_EEAT_BLOCKED`。
3. 一票 T04 fail → FIX + `final_score<=59` + `fix_items` 可见；可送审，人审仍必需。
4. 任意适用项 unknown → NOT_SCORED/UNDECIDED、无分数；不算失败，可送审，
   前端不得渲染通过态。
5. 原四门失败 + CORE-EEAT=SHIP → 送审仍被拒（四门硬门禁优先）。
6. 无 scorer/坏 vendor（`CORE_EEAT_VENDOR_ROOT` 指向异常目录）→ 200 + NOT_SCORED，
   不扣配额。
7. 审计结论不写入已发布正文；API 文案含「不保证排名或 AI 引用」。