# QA 独立回归验收报告 · CORE-EEAT（content-quality-auditor v20.2.0 发布门禁）

> 任务：`t_deb3b0ac`（CORE-EEAT-05 · 独立回归验收）
> 执行：@qa（瑾瑜）2026-11-12
> 验收对象：**本地 develop = `d2b49d3d`**（CORE-EEAT 后端 4 提交 `5efae3cd..d59b43d9` + 前端 1 提交 `d2b49d3d`，全部已合入本地 develop；远端三通道仍为 `1e94c2ce`，未推送，属批次约定，推送由下游 `t_bbd4158e` 执行）
> 口径依据：林辰交接卡 `content-quality-auditor-20261112.md`（验收 1–7 原始口径，已核）
> 执行环境：独立 detached worktree `autograph-core-eeat-verify` / `autograph-core-eeat-mut`（均 = d2b49d3d）+ 主仓 venv（`backend/venv/bin/python`，Python 3.12.11）+ 全程 `env -u PYTHONPATH -u VIRTUAL_ENV`
> 证据落盘：`workspace/t_deb3b0ac/evidence/`（backend-core-eeat-tests.txt / backend-full-suite.txt / frontend-full-suite.txt / mutation-log.txt / sha256-manifest.txt / sha256-upstream-compare.txt）

---

## 0. 结论总览

| 验收条 | 结论 | 一句话证据 |
|--------|------|-----------|
| 1（BLOCK 拒审 / FIX≤59 可送审） | ✅ 通过 | 探针 C1/C2/C8 + 单元/API 用例 |
| 2（SHIP 可送审、无自动批准发布） | ✅ 通过 | 探针 C7 + 代码路径核对 + API 用例 |
| 3（Unknown ⇒ UNDECIDED 无分数） | ✅ 通过 | 探针 C3 + API 用例（无 raw/final 键，非 0） |
| 4（四门失败 SHIP 也不放行） | ✅ 通过 | 探针 C4 + 单元用例 |
| 5（不承诺排名/AI 引用；不写回正文） | ✅ 通过 | 文案原文摘录 + 写回路径 grep 0 命中 |
| 6（钉死版本/许可证；NOT_SCORED 无假结论） | ✅ 通过 | sha256 9/9 MATCH 上游 v20.2.0 原件 + 探针 C5/C6 |
| 7（配额含失败退配额；只合 develop） | ✅ 通过（附注见 §7） | 配额用例 4+55 passed；分支状态核清 |
| B（变异鉴别力，6 判定判据） | ✅ 通过 | 6/6 变异全部落地且判红（见 §B） |
| C（门禁与测试） | ✅ 通过 | 后端全量 1439 passed / 0 failed；前端新用例 21 passed；typecheck RC=0；build 成功 |

**独立判定：验收通过（PASS）。遗留问题见 §8，不阻塞本卡。**

---

## A. 验收 1–7 逐条核对（实跑证据）

### 验收 1：两票否决 ⇒ BLOCK 送审被拒；一票 T04 ⇒ FIX 且 final ≤ 59，可送审并见提示 — ✅

**实跑证据（探针 + 用例，develop 原件）：**

1. **BLOCK 场景**（真实 vendored scorer 跑 80 项，C01+R10 fail）：探针 C1 显示 `submit_for_review` 抛 `AssetReviewError(error_code=GEO_CORE_EEAT_BLOCKED)`。探针特别构造 **`overall_passed=True` + `verdict=BLOCK`** 的报告——即使原四门全过也拒绝，证明显式否决独立生效（而非依赖 overall_passed）。
   - API 全链路：`test_audit_block_links_overall_passed_and_blocks_submission` — POST audit ⇒ 200 + `verdict=BLOCK`、无 final_score；送审 ⇒ **HTTP 409 + error_code=GEO_CORE_EEAT_BLOCKED** ✅
   - 单元：`test_submit_review_rejected_when_core_eeat_block` ✅

2. **FIX 场景**（T04 一票 fail）：探针 C2/C8 实测 `verdict=FIX`、`raw=98`、**`final=min(98,59)=59`**、`cap_applied=True`、`veto_items_failed=["CORE-EEAT-T04"]`、fix_items 含 `CORE-EEAT-T04`；送审成功（`pending_review`）。
   - 单元：`test_fix_one_veto_caps_final_at_59` + `test_submit_review_allowed_when_core_eeat_fix` ✅

3. **审核页可见修复项**：前端 21 用例全过（16 展示 + 4 错误码 + 1 渲染证据）；渲染证据 `t_85ccc3f2/render-evidence/panel-fix.html` 独立抽查含「修复项 ×2 / 一票否决已封顶 final ≤ 59 / CORE-EEAT-T04 ×2」。

### 验收 2：完整、无否决、≥75 ⇒ SHIP，可送审，仍须人审 — ✅

1. **SHIP 送审成功**：探针 C7 实测 80 项全 pass ⇒ `verdict=SHIP, score_state=SCORED, raw=final=100`；送审成功。API 用例 `test_audit_success_persists_and_consumes_quota` 同口径（submit 200）。
2. **自动批准/自动发布路径不存在**（代码路径核对 + 负向用例）：
   - 探针 C7（**负向用例**）：SHIP 送审后 `asset.status=pending_review`、`version.approval_status=pending_review`、**`can_publish=False`** —— 送审绝不等同批准。
   - 代码路径：`review_version`（唯一置 approved 的入口）只在人工审核接口 `POST /asset-versions/{id}/reviews` 被调用（grep 确认无其他调用方），必须人工传 `decision="approve"`；`publish_asset` 要求 `approval_status=="approved"` 且 `asset.status=="approved"`。
   - `grep -rn "auto_approve|auto_publish|自动批准|自动发布" backend`（排除测试/vendor）0 命中业务逻辑（仅注释性声明）。
   - 前端：SHIP 徽标「仍需人审」、面板「本审计结论不会自动批准或自动发布」，无任何自动按钮/逻辑。

### 验收 3：适用项 Unknown ⇒ UNDECIDED、无分数、不能当 SHIP — ✅

- 探针 C3：T04 注入 `state=unknown` ⇒ `verdict=UNDECIDED, status=NEEDS_INPUT, score_state=NOT_SCORED`，**`raw_score`/`final_score` 键完全不存在（不是 0）**。
- API 用例 `test_audit_undecided_is_not_failure`：响应 `data["core_eeat"]` 断言 `"raw_score" not in data and "final_score" not in data`（键缺失，非 0 值）；落库 `overall_passed` 维持 True（不算失败）；送审放行；**前端不得渲染通过态**（UNDECIDED 灰徽标「未评分/无门禁结论」，前端用例断言）。
- 机制：分数键只在 scorer 输出 `raw_overall_score`/`final_overall_score` 时挂载（`_attach_optional_scores`，代码核对）；80 项缺证据 ⇒ scorer 输出 NOT_SCORED，无分数键。

### 验收 4：原四门失败时，即使 CORE-EEAT=SHIP 也不可送审 — ✅

- 探针 C4：报告 `overall_passed=False, error_code=GEO_UNSUPPORTED_FACT`（source_coverage 失败）+ `core_eeat={verdict:SHIP}` ⇒ `submit_for_review` 抛 `error_code=GEO_UNSUPPORTED_FACT`（四门硬门禁优先，SHIP 不覆盖）。
- 单元：`test_four_gate_failure_blocks_even_when_core_eeat_ship` ✅。
- 机制核对：`apply_core_eeat_to_report` 只有 BLOCK 才改 overall_passed=false；SHIP/FIX/UNDECIDED 不改（`test_non_block_verdicts_do_not_change_overall_passed` 参数化 3 例 ✅）；四门 gates 逐字保留（`test_core_eeat_does_not_overwrite_four_gates` ✅）。

### 验收 5：API/文案不承诺排名或 AI 引用；审计结论不自动写入已发布正文 — ✅

**文案原文摘录（落盘）：**

后端（`backend/routers/geo_promotion_business.py`）：
- L254（docstring）：`CORE-EEAT 审计为**内容质量质检摘要，不保证排名或 AI 引用**；本审计不构成对搜索结果、引用或流量的任何承诺。审计结论只写入 quality_report.core_eeat，**不写入已发布正文**，也不自动批准/发布（人审仍必需）。`
- L297（成功响应 message）：`CORE-EEAT 审计完成（质检摘要，不保证排名或 AI 引用）`

前端：
- `CoreEeatBadge.vue:97`：`分数仅为质检摘要，不保证排名或 AI 引用`
- `CoreEeatReviewPanel.vue:109`：`分数仅为质检摘要，不保证排名或 AI 引用；本审计不构成对搜索结果、引用或流量的任何承诺。`
- `CoreEeatReviewPanel.vue:103`（高风险 YMYL）：`本审计仅核对证据与表述，不构成医学/法律/财务等专业意见；本结论不代表任何专业审阅背书。`（无「专家」字样）
- 高风险定位：`CoreEeatReviewPanel.vue:122` 命中 medical/health/legal/finance 等关键词时仅审证据与表述

**承诺词 grep（0 命中）：** `提升排名|保证被 AI 引用|权重提升`：前端 `src/`（排除测试文件）0 命中、`src/views/GEO/` 0 命中（唯一命中在测试文件里是断言「不含」）；后端核心代码 0 命中（唯一命中 `seo_chat.py:146` 为**既存无关代码**，`git log d59b43d9..d2b49d3d -- seo_chat.py` 为空证明未被 CORE-EEAT 触碰）。

**写回正文路径核对：** `core_eeat` 生产代码引用仅 7 个文件（router / schema / audit 服务 / observation / review 服务 BLOCK 检查 / quota_engine / resource_quota_service），**无任何 `version.content` / 已发布正文写入**；发布器 `backend/services/publishers/` 对 `core_eeat` **0 引用**（grep 实测）；`publish_asset` 只认人工 `approved`。前端 core_eeat 引用仅类型定义 + 徽标 + 面板（展示用）。

### 验收 6：报告记录钉死版本与许可证；无 scorer 时只有 NOT_SCORED，无假结论 — ✅

1. **sha256 对齐（QA 独立下载上游 v20.2.0 tarball 实测）**：
   - tarball 实测 sha256 = `d58a12de58827161337f32ab0760cc9d6e3c033c0a72a709f4a8a2d5e43c36cf`（与实现方记录一致）。
   - vendored 9 个上游文件逐一与 tarball 原件比对 **9/9 MATCH**（LICENSE / SKILL.md / auditor-runbook / scoring-semantics / core-eeat-benchmark / framework-catalog.json / framework-catalog.schema.json / audit-run.schema.json / rubric-score.py）；`shasum -a 256 -c MANIFEST.sha256` 全 OK。
2. **NOTICE**（`backend/vendor/aaron-marketing-skills-v20.2.0/NOTICE`）：含上游 `aaron-he-zhu/aaron-marketing-skills`、tag **v20.2.0**、Apache-2.0、下载源、vendoring 日期 2026-11-12、零改动声明；运行时只读、不拉可变远端。
3. **破坏 scorer 实测**：
   - 探针 C5：vendor 文件齐全但 `rubric-score.py` 非零退出 ⇒ 抛 `CoreEeaTRuntimeUnavailable`（**绝不伪造分数**）。
   - 探针 C6：`runtime_unavailable_core_eeat` ⇒ `score_state=NOT_SCORED, verdict=UNDECIDED, status=BLOCKED`，**无 raw_score/final_score 键**。
   - API 用例：`test_audit_runtime_unavailable_does_not_charge`（响应 NOT_SCORED、无分数、不扣配额）、`test_audit_scorer_failure_refunds_quota`（NOT_SCORED、无分数、退配额）。
   - 代码自证：`run_scorer`/`_attach_optional_scores`/`runtime_unavailable_core_eeat` 中不存在默认分/兜底分常量（变异 M3/M5 也证明这些保护一旦被移除立即判红）。

### 验收 7：配额测试（含失败退配额）通过；只合 develop — ✅（附注）

1. **配额测试实跑计数**：
   - CORE-EEAT 配额语义 4 用例（API）：正常扣费 +1、**失败退配额（用量恢复）**、runtime 不可用不扣费、资产 404 不扣费 —— 全过（含于 24 passed）。
   - 既有配额子集 6 文件：`test_p1b_quota_usage / test_qa1016_quota_429 / test_p1b_quota_contract / test_p2_quota_reset_guard / test_seo_quota / test_qa1016_quota_refund` ⇒ **55 passed / 0 failed**。
   - 独立配额 feature：`QuotaFeature.CORE_EEAT_AUDIT="core_eeat_audit"`，CORE-EEAT 路径对 `eeat_analyze` 0 引用（实现方 grep 自证 + 代码核对）。
2. **分支一致性核对（2026-11-12 实跑 `git fetch --all` + ls-remote）**：
   - `origin/develop`（Gitee）= `github/develop` = `githubssh/develop` = **`1e94c2ce`**（三通道远端一致 ✅；本次 `git fetch github` 未再报 HTTP2 framing error）。
   - 本地 develop = **`d2b49d3d`** = `1e94c2ce` + 5 个 CORE-EEAT 提交（后端 4 + 前端 1），全部显式 add 合入 develop，**未推远端**（本批次约定：远端对齐由下游 `t_bbd4158e` 推送）。
   - **未合 main**：本地无 `main` 分支（`git for-each-ref refs/heads/main` 空、`rev-parse main` 报 unknown revision）；三远端 ls-remote `main` 均为空。
   - **未建/推 release**：本地 `release` = `aaeac244`（未变），三远端 `release` = `1e94c2ce`（未变）；`5efae3cd`（CORE-EEAT 首提交）非 `release`/远端 release 祖先（merge-base 断言 OK）。
   - 附注：验收 7「三端一致」在**当前时点**为「远端三通道一致 + 本地领先 5 提交」，差异即本批次 CORE-EEAT 变更本身，将由 `t_bbd4158e` 推送后达成四端同点；本 QA 卡判定不因该约定状态置红。

---

## B. 变异鉴别力实证（6/6 落地且判红）

方法：在独立 worktree `autograph-core-eeat-mut`（= d2b49d3d 原件）对每个判据施加一处变异 → **先断言变异后副本 ≠ 原件（mutation landed）** → 跑同一探针/用例 → 期望由绿变红 → `git checkout` 恢复原件并断言恢复成功。探针为 QA 独立编写（`probe_core_eeat_acceptance.py`，基线 8/8 全绿），非实现方测试。

| # | 判据（变异 = 移除该保护） | mutation landed | 变异点（文件） | 判据前后取值（原件 ⇒ 变异件） | 结果 |
|---|--------------------------|-----------------|----------------|------------------------------|------|
| M1 | `core_eeat.verdict=BLOCK` 不再否决送审 | **True** | `geo_asset_review_service.py` `if core.get("verdict")=="BLOCK"` → `and False` | C1：`error_code=GEO_CORE_EEAT_BLOCKED` ⇒ 送审被放行 | **RED（C1）** |
| M2 | 一票否决封顶 59 被移除 | **True** | vendored `scripts/rubric-score.py` `min(raw, veto_ceiling)` → `raw` | C2：`final=59 cap_applied=True` ⇒ `final=98` | **RED（C2）** |
| M3 | `UNDECIDED` 被当作 SHIP（伪造/兜底分数） | **True** | `core_eeat_audit_service.py` `_attach_optional_scores` 注入 `setdefault(raw_score/final_score,100)` | C3：无分数键 ⇒ `raw_score=final_score=100` | **RED（C3）** |
| M4 | 原四门失败仍放行（SHIP 覆盖四门） | **True** | `geo_asset_review_service.py` overall_passed 检查豁免 SHIP | C4：`error_code=GEO_UNSUPPORTED_FACT` ⇒ 送审被放行 | **RED（C4）** |
| M5 | 无 scorer 时伪造/兜底出分数 | **True** | `core_eeat_audit_service.py` `run_scorer` 非零退出分支返回伪造 SCORED | C5：抛 `CoreEeaTRuntimeUnavailable` ⇒ 返回 `raw=final=90, verdict=SHIP` | **RED（C5）** |
| M6 | 失败路径不退配额 | **True** | `geo_promotion_business.py` 移除 `await quota.refund()` | refund 用例：用量恢复 ⇒ 用量 +1 不恢复 | **RED（refund 用例失败）** |

- 每个变异仅击落目标判据，其余判据保持 PASS（单点对应，无串扰）。
- 变异前后副本 `diff` 已确认（mutation landed: True × 6），文件全部恢复原件（`git status --porcelain` 两 worktree 均干净）。
- 完整日志：`evidence/mutation-log.txt`（含每变异 diff、判据输出、restore 标记）。

---

## C. 门禁与测试计数（develop d2b49d3d 实跑）

**后端**（`env -u PYTHONPATH -u VIRTUAL_ENV` + 主仓 venv，verify worktree）：
| 测试集合 | 命令 | 结果 |
|---------|------|------|
| CORE-EEAT 新增单元 18 + API 6 | `pytest backend/tests/unit/test_core_eeat_audit.py backend/tests/api/test_core_eeat_audit_routes.py -q` | **24 passed / 0 failed** |
| 配额相关 6 文件 | `pytest test_p1b_quota_usage test_qa1016_quota_429 test_p1b_quota_contract test_p2_quota_reset_guard test_seo_quota test_qa1016_quota_refund` | **55 passed / 0 failed** |
| **后端全量** | `pytest -q`（全量模式，无 --fast/--full 之分） | **1439 passed / 6 skipped / 2 xfailed / 0 failed**（65–74s，两次运行一致） |

**前端**（Node v22.22.1（nvm）/v22.23.1（.local）双可用，主仓 frontend）：
| 测试集合 | 命令 | 结果 |
|---------|------|------|
| CORE-EEAT 新增 3 文件 | `vitest run CoreEeatDisplay.spec.ts apiErrorExtract.spec.ts CoreEeatRenderEvidence.spec.ts` | **21 passed / 0 failed**（16+4+1） |
| 全量 | `vitest run` | **276 passed / 3 skipped / 1 failed**（2 个失败文件） |
| 类型检查 | `npm run typecheck`（vue-tsc --noEmit） | **RC=0** |
| 构建 | `npm run build`（vite build） | **✓ built in 13.32s，RC=0** |

前端全量 1 failed 的 2 个文件经独立核对为本卡无关的**既存基线环境问题**：
- `src/test/vite-config.spec.ts`：`Invariant violation: "new TextEncoder().encode("") instanceof Uint8Array" is incorrectly false`（esbuild/node 环境 TextEncoder 常量不变量）。
- `src/stores/geo.spec.ts`：`URL.createObjectURL is not a function`（jsdom 环境缺 API，导致「should generate PDF report」断言 false）。
- 客观佐证：`git diff --stat d59b43d9..d2b49d3d -- <这两个文件>` 为空（CORE-EEAT 提交未触碰）；前端卡在其报告中也 stash 自证过同样失败发生在基线上。

---

## D. 边界核对

- ✅ 未合 main（本地/三远端均无 main 分支）、未建/推 release（本地 release=aaeac244、远端 release=1e94c2ce，均不含 CORE-EEAT）、未改 Railway/生产面板；未把未部署当已上线验收。
- ✅ 未改写原四门 `gates`（逐字保留，测试断言）；未替换 `/geo/eeat`+`EEATAnalyzer`；未做 optimizer/serp-markup-builder。
- ✅ 本卡只读验证 + 探针/变异（worktree 内），主仓 develop 未做任何新提交（git status 干净，仅有既存未跟踪 workspace 目录）。
- ✅ 未顺手修与本卡无关问题（前端 2 个基线失败只记录不修；`seo_chat.py` 既存文案只记录不修）。

---

## 8. 遗留问题 / 提示（不阻塞）

1. **远端对齐待 `t_bbd4158e`**：本地 develop `d2b49d3d` 领先远端 `1e94c2ce` 5 个 CORE-EEAT 提交，推送与三端对齐由下游 CORE-EEAT-06 卡执行（本卡不推）。
2. **配额数值待定价方定稿**：`core_eeat_audit` free=2 / pro/agency/enterprise=-1 为架构建议值（后端报告遗留项，非本卡范围）。
3. **观察层提示词为初版**：`ModelCoreEeaTObservationAdapter` 80 项判定 prompt 未调参；无模型时 fail-closed NOT_SCORED（不扣费），不会假判定。后续调参不改变字段契约。
4. **叶知回归仍需由林辰转达**：送审/发布路径的完整人工回归不在本卡（自动化覆盖已全绿）。
5. 前端全量既有 2 个环境基线失败（TextEncoder / createObjectURL）已确认与本卡无关（见 §C），建议后续统一修环境，非本卡边界。
6. UNDECIDED 送审默认放行（与未审计兼容现状）；「送审前必须完成 CORE-EEAT 且不得 UNDECIDED」为产品开关，不在本卡。

---

## 附：证据文件清单

- `evidence/backend-core-eeat-tests.txt`：24 用例 + 8/8 探针 + 55 配额子集
- `evidence/backend-full-suite.txt`：1439 passed / 6 skipped / 2 xfailed / 0 failed
- `evidence/frontend-full-suite.txt`：276 passed / 3 skipped / 1 failed + typecheck RC=0
- `evidence/mutation-log.txt`：6 变异 diff + 判据输出 + 汇总表
- `evidence/sha256-manifest.txt`、`evidence/sha256-upstream-compare.txt`：9/9 MATCH + tarball sha256
- 探针/变异脚本：`probe_core_eeat_acceptance.py`、`run_mutations.py`（本目录）