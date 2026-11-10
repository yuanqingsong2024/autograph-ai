# 回归报告 · ACP-05 免费档 citation_check 单平台（叶知 / QA）

- **任务卡**：`t_f08ed4f3`（ACP-05 · 回归验收 · assignee=qa）
- **上游卡**：`t_05653eba`（ACP-04 合入 develop）、`t_18f36586`（ACP-02 后端实现）、`t_ba81a4bf`（ACP-03 前端实现）
- **交接卡**：`~/.hermes/shared/handoff/from-linchen/citation-check-single-platform-20261104.md`
- **合并回执**：`~/.hermes/shared/handoff/from-lingxiao/receipt-20261104-citation-check-single-platform.md`
- **验证 date**：2026-11-04 23:40 – 2026-11-05 00:3x CST
- **结论**：**验收通过（Accept）**，无 P0/P1/P2 缺陷，**不需要打回**；仅 2 条 P3 观察项与 1 条上游已知限制（BUG-02，范围外）需记录。

---

## 0. 环境与 tip SHA（独立复核）

| 项 | 值 | 复核方式 |
|---|---|---|
| `github/develop` tip | **`91de2e44bb30c3f12f6d9c5710b72a994ec37841`** | `git fetch github` 后 `git rev-parse github/develop` + `git ls-remote --heads github develop` **一致** |
| 验证 worktree | `/Volumes/software/new-code/autograph-acp-verify` @ `91de2e44`（detached，从未 push） | `git rev-parse HEAD` |
| worktree 状态 | 干净（回归结束后 `git status --short` 为空） | 变异后逐次 `git checkout --` 还原 |
| 后端解释器 | `/Volumes/software/new-code/autograph.ai/backend/venv/bin/python` + `env -u PYTHONPATH -u VIRTUAL_ENV` | 每次执行均带 |
| 前端 Node | `v22.22.1` / npm `10.9.4`（`$HOME/.nvm/versions/node/v22.22.1/bin`） | `node -v` / `npm -v` |
| 前端依赖 | worktree 内无 `node_modules`，本次执行 `npm ci` 安装（exit 0） | `package-lock.json` 存在，`npm ci` 完成 |
| 测试库 | 隔离 SQLite（脚本内 `tempfile.mkdtemp` + `alembic upgrade head` + `Base.metadata.create_all`） | 未触碰仓库 `database/autograph_ai.db`、未触碰任何生产库 |

> develop tip 与合并回执 §1 完全一致（`91de2e44`），不存在「基于旧基线」的问题。

---

## 1. 逐条验收结论表（交接卡 9 条）

| # | 验收标准 | 结论 | 证据位置 |
|---|---|---|---|
| 1 | 免费账号不传平台 ⇒ 只查 perplexity，`total_platforms_checked == 1` | ✅ 通过 | §3.1 端点级实测：`status=200, platform=perplexity, total_platforms_checked=1, effective_platforms=["perplexity"], tier_applied=free, jina_calls=1`；pytest `test_free_default_scans_only_perplexity` |
| 2 | 免费账号传 `[kimi]` ⇒ 只查 kimi | ✅ 通过 | §3.1：`platform=kimi, platform_name=Kimi, total=1, jina=1`；`test_free_single_selected_platform_kimi` |
| 3 | 免费账号传 ≥2 个 ⇒ 行为与实现报告一致（400 或裁剪），且**不重复扣配额** | ✅ 通过（实现选 **400 `FREE_TIER_SINGLE_PLATFORM`，不裁剪**，与 ACP-02 报告 §四一致） | §3.1：`400, error_code=FREE_TIER_SINGLE_PLATFORM, jina_calls=0, quota_net=0`；§3.3 独立复算净扣 0 |
| 4 | 付费账号不传平台 ⇒ 仍查全平台（平台集与改前一致，**不得**变大） | ✅ 通过 | §3.1：pro/agency/enterprise 均 `total=14, effective=AI_PLATFORMS 全集`；§3.2 改前基线同为 14/14 |
| 5 | 免费单次最坏 Jina 调用数 ≈ 改前的 1/5（改前/改后实测 + 计数口径） | ✅ 通过（实测 **14 → 1**，即 **1/14**，优于 1/5） | §3.2：改前基线 worktree@52de98d6 = 14；改后 = 1；3 次周期 42 → 3 |
| 6 | 前端免费档平台选择为单选 + 有「升级可全平台」提示 | ✅ 通过 | §4：`el-radio-group`（5 选 1）+ `FREE_TIER_UPGRADE_HINT='免费档每次仅检测 1 个平台，升级可全平台'`；vitest spec 8 passed |
| 7 | 配额相关 pytest 全过（含 `test_qa1016_quota_refund.py`），**失败仍退配额** | ✅ 通过 | §2：15 文件 182 passed、`test_qa1016_quota_refund.py` 4 passed、全量 1381 passed；§3.3 针对本次功能的失败退配额实测 + M4 变异证明该断言有鉴别力 |
| 8 | 已在 develop（回执写 PR / merge SHA），**未触碰 main** | ✅ 通过（独立验证） | §5：merge commits 存在；github 无 main/master；origin/master 仍 `03a816fd` |
| 9 | 回执已写入并 webhook 通知林辰（复核文件存在 + 通知记录） | ✅ 通过 | §6：回执文件存在（24016 B）；orchestrator 会话记录 `notify-linchen.sh` → **HTTP 200** + `runUuid: d04d7f8e-…` |

## 1bis. 补充必做项

| 项 | 结论 | 证据 |
|---|---|---|
| 鉴别力检查（变异验证） | ✅ 完成 5 次变异，**全部打红**，用例有鉴别力 | §7 |
| 独立复跑（不抄上游数字） | ✅ 后端全量 / 15 文件 / 前端 vitest / typecheck 全部自己跑 | §2 |
| 付费档与免费档**分别**实测（端点级） | ✅ 用 TestClient 打真实端点 + 真实 `quota_usage` 表，双档分别实测 | §3 |
| 报告写明是否触发 Railway 部署 + 是否在已部署环境验证 | ✅ 写明（事件侧条件已满足，本机无法自证；**本次验证不在已部署环境**） | §8 |

---

## 2. 独立复跑真实输出（develop tip `91de2e44`）

### 2.1 后端全量

```
$ cd /Volumes/software/new-code/autograph-acp-verify
$ env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
====== 1381 passed, 34 skipped, 2 xfailed, 4 warnings in 65.17s (0:01:05) ======
```

对照基线（`52de98d6` 的 1357 passed / 34 skipped / 2 xfailed）：**+24 passed，0 failed / 0 error**，与 ACP-04 复跑一致，独立复现。

### 2.2 配额 + 新增 citation 测试（15 文件，必须分段跑以规避 `test_pricing_service.py` 的 sys.path 污染）

```
$ ... -m pytest \
    backend/tests/unit/test_qa1016_quota_refund.py backend/tests/unit/test_quota_gate.py \
    backend/tests/unit/test_quota_engine_gap010.py backend/tests/unit/test_p1b_quota_contract.py \
    backend/tests/unit/test_p1b_quota_usage.py backend/tests/unit/test_qa1016_quota_429.py \
    backend/tests/unit/test_p1a_resource_quota.py backend/tests/unit/test_p1b_keyword_quota.py \
    backend/tests/unit/test_p2_quota_reset_guard.py backend/tests/unit/test_keyword_domain_preexisting_bugs.py \
    backend/tests/test_agent.py backend/tests/unit/test_citation_single_platform.py \
    backend/tests/api/test_citation_single_platform_free.py backend/tests/api/test_citation_observation.py \
    backend/tests/api/test_citation_verify_api.py -q
======================= 182 passed, 2 warnings in 9.47s ========================
```

### 2.3 任务卡点名的退款用例 + 隔离跑

```
$ ... -m pytest backend/tests/unit/test_qa1016_quota_refund.py -q
========================= 4 passed, 1 warning in 1.64s =========================

$ ... -m pytest backend/tests/test_pricing_service.py -q
======================== 44 passed, 1 warning in 1.89s =========================

$ ... -m pytest backend/tests/unit/test_citation_single_platform.py backend/tests/api/test_citation_single_platform_free.py -q
======================== 24 passed, 1 warning in 2.33s =========================
```

> `test_pricing_service.py:18-19` 硬编码 `sys.path.insert(0, "/Volumes/software/new-code/autograph-pricing")` 会把另一 worktree 的 `backend` 包插到最前，与 citation 新测试同批跑必 collection ImportError。本次按指挥官提示**分两次跑**，双双全绿。属仓库既有污染，非本次引入。

### 2.4 前端 vitest（全量）

```
$ export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"; cd frontend && npm run test
 Test Files  22 passed (22)
      Tests  257 passed | 3 skipped (260)
   Duration  5.90s
```

### 2.5 前端新增 spec 单跑

```
$ npx vitest run src/views/GEO/__tests__/citationPlatformTier.spec.ts
 Test Files  1 passed (1)
      Tests  8 passed (8)
```

### 2.6 前端 typecheck

```
$ npm run typecheck   # exit code 2
24 个 error TS
$ npm run typecheck 2>&1 | grep -E "CitationTracker|citationTracker|citationPlatforms"
NONE (0 errors in changed files)
```

24 个错误全部落在 `Pricing.vue / EEATChecklist.vue / GeoCitability.vue / BriefEditorDrawer.vue / Keywords.vue / AIProviderConfig.vue / useAIProviders.ts / WebsiteAudit.vue / SchemaGeneratorDrawer.vue` —— 与改前基线 24 个一致，**改动 4 文件相关错误 0**。

---

## 3. 免费档 / 付费档分别实测（端点级，独立脚本，不抄上游数字）

计数口径（ADR-005）：`CitationTracker._search_with_jina` 调用次数；monkeypatch 打桩，**不打生产 Jina**。
脚本（本次自建，未复用 ACP-04 脚本）：
- 改后：`~/.hermes/profiles/qa/cache/scratch/acp05_measure_after.py`
- 改前：`~/.hermes/profiles/qa/cache/scratch/acp05_measure_before.py`
均通过 `FastAPI TestClient` 打真实路由（真实鉴权 override、真实配额中间件、真实 `quota_usage` 表），非纯函数断言。

### 3.1 改后（develop tip `91de2e44`）实测输出（节选）

```json
{
  "constants": {
    "AI_PLATFORMS_count": 14,
    "FREE_TIER_PLATFORMS_count": 5,
    "FREE_TIER_PLATFORMS": ["perplexity","youcom","phind","kimi","metaso"],
    "FREE_TIER_DEFAULT_PLATFORM": "perplexity"
  },
  "cases": [
    {"name":"free / 不传平台","status":200,"platform":"perplexity","platform_name":"Perplexity",
     "total_platforms_checked":1,"effective_platforms":["perplexity"],"tier_applied":"free",
     "jina_calls":1,"quota_used_before":0,"quota_used_after":1,"quota_net":1},
    {"name":"free / platforms=[kimi]","status":200,"platform":"kimi","platform_name":"Kimi",
     "total_platforms_checked":1,"effective_platforms":["kimi"],"tier_applied":"free",
     "jina_calls":1,"quota_net":1},
    {"name":"free / platforms=[perplexity,kimi]（≥2）","status":400,
     "detail":{"error_code":"FREE_TIER_SINGLE_PLATFORM","message":"免费档仅支持单平台检测，请只选择一个平台"},
     "jina_calls":0,"quota_used_before":0,"quota_used_after":0,"quota_net":0},
    {"name":"free / platforms=[doubao]（白名单外）","status":400,
     "detail":{"error_code":"INVALID_PLATFORM","message":"免费档不支持的平台: doubao"},
     "jina_calls":0,"quota_net":0},
    {"name":"pro / 不传平台（全平台）","status":200,"total_platforms_checked":14,
     "effective_platforms":["doubao","wenxin","kimi","qwen","spark","tiangong","chatgpt","claude",
                            "gemini","perplexity","deepseek","metaso","hailuoai","yuanbao"],
     "tier_applied":"paid","jina_calls":14,"quota_net":1},
    {"name":"agency / 不传平台（全平台）","status":200,"total_platforms_checked":14,"jina_calls":14},
    {"name":"enterprise / 不传平台（全平台）","status":200,"total_platforms_checked":14,"jina_calls":14},
    {"name":"pro / platforms=[kimi,perplexity]（子集）","status":200,"total_platforms_checked":2,
     "effective_platforms":["kimi","perplexity"],"jina_calls":2}
  ],
  "free_cycle_3x": {"statuses":[200,200,200],"jina_calls_total":3,"used_after_cycle":3,"4th_request_status":429},
  "failure_refund_scoped": {
    "first_ok_status":200,"used_after_ok":1,
    "multi_platform_status":400,"error_code":"FREE_TIER_SINGLE_PLATFORM",
    "used_after_failure":1,"net_charge_of_failure":0
  }
}
```

**免费档 / 付费档分别实测结论**：
- 免费档：默认 1 平台（perplexity）、可 5 选 1、≥2 平台 400 且净扣 0、白名单外 400 且不回落豆包、3 次配额周期只打 3 次 Jina、第 4 次 429。
- 付费档：pro/agency/enterprise 不传平台均扫描 **14 个平台、14 次 Jina**（与改前完全一致）；可正常选子集（2 个 → 2 次 Jina）。**平台集未变大**（`AI_PLATFORMS` 14 项；免费白名单中的 `youcom`/`phind` 未进入付费扫描集）。

### 3.2 改前 / 改后 Jina 调用数对比（真值，非抄回执）

| 场景 | 改前（`52de98d6` 基线 worktree 实测） | 改后（`91de2e44`） | 变化 |
|---|---|---|---|
| 免费档不传平台（单次最坏） | **14 次**（`scan_all_platforms` 遍历 `AI_PLATFORMS`） | **1 次** | **1/14**（优于产品口径 ≈1/5） |
| 免费档传 1 个平台 | 1 次（等价单平台） | 1 次 | 不变 |
| 免费档传 ≥2 个平台 | 无法表达（请求无 `platforms` 字段） | **400，净扣 0** | 新增拒绝路径 |
| 免费档 3 次配额周期累计最坏 | **42 次** | **3 次** | −92.9% |
| 付费档不传平台 | **14 次 / 14 平台** | **14 次 / 14 平台** | **零变化** |
| 付费档选子集 2 个 | 2 次 | 2 次 | 不变 |

改前基线实测原始输出（`acp05_measure_before.py`，worktree@52de98d6）：

```json
{"cases":[{"name":"free / 不传 platform（改前=全平台扫描）","status":200,"jina_calls":14,"quota_net":1},
          {"name":"pro / 不传 platform（改前=全平台扫描）","status":200,"jina_calls":14,"quota_net":1}],
 "free_cycle_3x":{"statuses":[200,200,200],"jina_calls_total":42,"used_after_cycle":3}}
```

### 3.3 失败仍退配额（针对本次功能的独立证据）

同一免费用户先成功 1 次（`used` 0→1），再传 `[kimi, metaso]` 触发本次新增的 400：

```
400 FREE_TIER_SINGLE_PLATFORM；used_after_ok=1 → used_after_failure=1；net_charge_of_failure=0
```

即：**「免费档多平台 400」这条新失败路径真实退款，净扣 0**，不是复用旧用例的结论。

---

## 4. 前端免费档单选 + 升级提示（代码 + 测试双证）

`frontend/src/views/GEO/CitationTracker.vue`：

```vue
<el-radio-group v-if="isFree" v-model="checkForm.platform" class="platform-radio-group"
                data-testid="free-platform-radio">
  <el-radio v-for="p in freeTierOptions" :key="p.id" :value="p.id">{{ p.name }}</el-radio>
</el-radio-group>
<el-form-item v-if="isFree">
  <div class="upgrade-hint" data-testid="upgrade-hint">
    <el-icon><InfoFilled /></el-icon><span>{{ FREE_TIER_UPGRADE_HINT }}</span>
  </div>
</el-form-item>
```

`frontend/src/views/GEO/citationPlatforms.ts`：
```ts
export const FREE_TIER_DEFAULT_PLATFORM = 'perplexity'
export const FREE_TIER_PLATFORMS = [perplexity, youcom, phind, kimi, metaso]   // 5 选 1
export const FREE_TIER_UPGRADE_HINT = '免费档每次仅检测 1 个平台，升级可全平台'
```

- 免费档渲染 `el-radio-group`（**单选**，5 项），付费档渲染 `el-select multiple`（多选，留空=全平台）。
- 新 spec `citationPlatformTier.spec.ts` 8 个断言面全过（含「free：单选控件存在、多选不存在」「默认选中 perplexity」「出现升级提示」「free 提交 platforms 恰 1 个且走 checkCitation 而非 observe」）。
- **观察项（P3）**：`citationPlatforms.ts` 顶部有 `TODO(P-05)` —— 前端仍用本地白名单常量，未消费后端 `GET /citation/platforms` 的 `tier.allowed_platforms`。后端已下发该字段（`test_platforms_endpoint_reports_free_tier_whitelist` 通过），前端消费属后续优化，不影响本次验收；建议另开卡。

---

## 5. 已在 develop / 未触碰 main（独立验证，不抄回执）

```
$ git rev-parse github/develop
91de2e44bb30c3f12f6d9c5710b72a994ec37841
$ git ls-remote --heads github develop
91de2e44bb30c3f12f6d9c5710b72a994ec37841	refs/heads/develop

$ git branch -r --contains 475d500de4094f6bea64d7d47760fa3b6cf10363
  github/develop
  github/feat/railway-deploy-guard-20261104
$ git branch -r --contains 91de2e44bb30c3f12f6d9c5710b72a994ec37841
  github/develop
  github/feat/railway-deploy-guard-20261104

$ git ls-remote --heads github | grep -Ei 'refs/heads/(main|master)$'
（无输出 ⇒ github 不存在 main / master）

$ git rev-parse origin/master
03a816fdeefa6e060d103ed975da9401dfa0ae5f
```

**说明（与回执表述的偏差，如实记录）**：回执 §7 写「两个 merge commit **仅**存在于 `github/develop`」。实测两个 merge commit 也出现在 `github/feat/railway-deploy-guard-20261104` 分支上。核查该分支：
- 它与 develop 的 merge-base = `91de2e44`（即**从本次合并后的 develop tip 分叉**）；
- 独占提交仅 `b5415c4c`（`feat(deploy): Railway releaseCommand 环境守卫（RDG-02）`，2026-11-04 23:29:07）；
- ⇒ 该分支是合并**之后**另起的 RDG-02 工作分支，**不是 main/master**，不构成「本次合入触碰 main」。回执「仅含于 develop」的表述属不精确（P3 观察项），不影响结论。

**结论**：两个 merge commit 均已在 `github/develop`；GitHub 无 `main`/`master`；Gitee `origin/master` 仍 `03a816fd`（未变）。**未触碰 main**。

---

## 6. 回执与 webhook 通知复核

| 项 | 复核结果 |
|---|---|
| 回执文件 | ✅ 存在：`/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/receipt-20261104-citation-check-single-platform.md`，24016 B，mtime 2026-11-04 23:33 |
| 回执关键内容 | ✅ 含 PR #3 / #2 链接、merge SHA `475d500d` / `91de2e44`、develop tip `91de2e44`、pytest 摘要、Jina 改前/改后、400 策略、Railway 判定 |
| 通知记录 | ✅ orchestrator 会话历史（`20261104_190807_519c27dc`，run 60 `worker_result.last_output`）记录：`notify-linchen.sh` **HTTP 200**，响应体 `{"success":true,"runUuid":"d04d7f8e-..."}`；与回执 §12 所写 `runUuid: d04d7f8e-2596-4418-8d89-924b68a8ce7a` 前缀一致 |
| 本地持久日志 | ⚠️ notify 输出未落本地日志文件（`process-results/` / `serve.log` 中无该 runUuid 记录），复核依据为会话 DB 中的 tool/worker_result 记录；如实说明 |

---

## 7. 变异验证记录（鉴别力检查）

方法：在 develop tip worktree 内**临时改坏**目标逻辑 → 跑对应测试确认**变红** → `git checkout -- <file>` 还原 → 确认 worktree 干净、24 用例复绿。
所有变异**均未提交、未 push**，还原后 `git status --short` 为空。

| # | 变异点 | 变异内容 | 目标用例 | 结果 |
|---|---|---|---|---|
| M1 | `_resolve_effective_platforms` 免费分支 | `return [FREE_TIER_DEFAULT_PLATFORM]` → `return list(AI_PLATFORMS.keys())`（恢复全平台缺陷） | `test_free_default_scans_only_perplexity` / `test_free_empty_platform_list_falls_back_to_default` | **2 failed, 16 passed** ✅ 有鉴别力 |
| M2 | 免费档 ≥2 平台拒绝 | `if len(requested) > 1:` → `if len(requested) > 1 and False:` | `test_free_multi_platform_returns_400_and_refunds_quota` / `test_free_track_multi_platform_rejected_without_charge` | **2 failed, 16 passed** ✅ 有鉴别力 |
| M3 | 付费档默认集合 | `list(AI_PLATFORMS.keys())` → `list(FREE_TIER_PLATFORMS.keys())`（付费缩水成 5） | `test_paid_default_scans_all_ai_platforms[pro/agency/enterprise]` | **3 failed, 15 passed** ✅ 有鉴别力 |
| M4 | 配额退款路径 | `quota_middleware.py`：`if status != 429 and info.consumed:` → `... and False`（禁用 4xx 退款） | `test_free_multi_platform_returns_400_and_refunds_quota` + `test_free_invalid_platform_returns_400_without_charge` + `test_paid_invalid_platform_returns_400` + `test_free_track_multi_platform_rejected_without_charge` | **4 failed, 14 passed** ✅ 证明「失败仍退配额」断言非假绿 |
| M5 | 前端免费档单选 | `v-if="isFree"` → `v-if="isFree && false"`（免费档退回多选） | `citationPlatformTier.spec.ts::免费档：平台选择是单选（5 选 1），且默认选中 perplexity` | **1 failed, 7 passed** ✅ 有鉴别力 |

还原后复跑确认：

```
$ ... -m pytest backend/tests/unit/test_citation_single_platform.py backend/tests/api/test_citation_single_platform_free.py -q
======================== 24 passed, 1 warning in 2.30s =========================
$ git status --short
（空）
```

**结论**：ACP-02/ACP-03 新增用例对目标缺陷**均有鉴别力**，不存在「变异后仍绿」的无效用例。M4 尤其证明本次功能的「失败退配额」是真实被断言的，而非复用旧用例。

---

## 8. Railway 部署判定（独立复核）

### 8.1 独立核实的事件侧事实

| 判据 | 实测 | 说明 |
|---|---|---|
| develop 上的 push 事件 | `gh run list --branch develop --limit 3` → `41851956733`（`14:52:40Z`，PR #2 merge）、`41851826638`（`14:51:54Z`，PR #3 merge）、`41815863085`（`10:41:45Z`，合并前） | **2 次 push 真实发生** |
| 部署分支事实源 | `scripts/p1a_deploy_expectation_check.py:59` `EXPECTED_DEPLOY_BRANCH = "develop"` | 仓库内机器可读事实 |
| `railway.json` | `"releaseCommand": "cd backend && alembic upgrade head"`（**无条件、无环境判断**） | 本次合入未改该文件 |
| schema 变更 | 本次改动 13 文件无 `alembic/versions` | 即使部署，`alembic upgrade head` 为幂等空跑 |
| GitHub Deployments API | `gh api repos/.../deployments` → `[]` | **不能否定**（Railway GitHub App 不写 GitHub Deployment 记录） |
| GitHub environments | `total_count: 0` | 同上，不构成否定证据 |
| check-runs（`91de2e44`） | 5 个 CI job，全部 `failure`，**无任何 deploy 集成** | 无 deploy 记录可查 |
| CI 全红原因 | 与合并前基线 run 首因相同（`volcenginesdkarkruntime` 依赖解析 / 前端既有类型漂移 / E2E 超时 / SDK 缺可选依赖） | **非本次引入**，未修（超范围） |

### 8.2 结论

> **触发条件在事件侧已满足**（develop 2 次真实 push + `releaseCommand` 无环境判断 + 部署分支事实源=develop），**本机无法自证 Railway 是否真的触发**（`railway` CLI 未登录 / Deployments API 为空不能否定 / 仓库内无真实生产主机名）。
> **本次未执行任何部署动作**（未 `railway up` / `redeploy` / 未跑 `alembic upgrade`），**零 schema 变更**。
> 是否真触发仍需用户在 Railway 面板确认（Source Repo 是 GitHub 还是 Gitee、Trigger Branch、Wait for CI、22:51/22:52 之后的 Deployments 记录）。

### 8.3 本次验证是否在已部署环境上做的 —— **不是**

全部验证在本地 detached worktree（`91de2e44`）的**隔离 SQLite 测试库**上完成；未连接任何已部署/生产环境，未发起任何生产请求，未打生产 Jina（打桩计数）。因此本报告的「功能正确性」结论 = **develop tip 代码正确性**，不等于「生产已生效」——生产是否生效取决于 §8.2 的部署判定。

---

## 9. 发现的问题与严重程度

| # | 问题 | 严重程度 | 影响 | 处置建议 |
|---|---|---|---|---|
| 1 | 回执 §7「两个 merge commit **仅**存在于 `github/develop`」表述不精确：实测也含于 `github/feat/railway-deploy-guard-20261104`（该分支基于 develop tip 分叉，含 RDG-02 独占提交 `b5415c4c`，非 main） | **P3**（文档精确性） | 不影响「未触碰 main」结论 | 报告已如实订正；无需打回 |
| 2 | 前端 `citationPlatforms.ts` 仍用本地白名单常量，未消费后端 `GET /citation/platforms` 的 `tier.allowed_platforms`（`TODO(P-05)`），存在后端改白名单时前后端漂移风险 | **P3**（可维护性） | 当前 5 项与后端逐项一致，功能无缺陷 | 另开卡做前端消费后端字段 |
| 3 | **BUG-02**（Jina 响应解析 `was_cited` 可能恒 `False`，commit `66abd42c`）不在 develop | **上游已知限制（P1 级的独立缺陷，但非本卡引入）** | 影响「结果正确性」，**不影响**本卡「平台数 / Jina 次数」验收 | 按 ACP-02 §七与回执待拍板 #3 另开卡带回；不据此判本卡失败 |
| 4 | `test_pricing_service.py:18-19` 硬编码 `sys.path.insert` 污染后续 `backend.*` 导入（仓库既有） | **P3**（测试基建） | 同批跑 citation 新测试必 ImportError；已用分次跑规避 | 另开卡修根因 |
| 5 | 仓库 CI 5 个 job 全红（`volcenginesdkarkruntime` 依赖 / 前端类型漂移 / E2E 超时 / SDK 可选依赖） | **P3（相对本卡）** | 合并前即红，非本次引入 | 另开卡 |

**无 P0 / P1 / P2 缺陷由本次改动引入。**

---

## 10. 结论

- **复现/验收结论：验收通过（Accept）。** 交接卡 9 条验收标准逐条通过；补充必做项（变异验证、独立复跑、双档端点级实测、部署判定）全部完成。
- **是否需要打回：不需要。** 未发现由 ACP-02/ACP-03 引入的 P0–P2 缺陷。
- **残留风险（供指挥官决策）**：
  1. **Railway 是否真触发部署需用户在面板确认**（本机不可自证）；生产是否生效取决于该确认。
  2. **BUG-02（`was_cited` 解析）不在 develop** —— 单平台上线后「引用命中」判定可能仍恒 False，产品侧可能误判为「改完仍未引用」。建议在对外宣布前先决策是否另开卡带回。
  3. 前端未消费后端 `tier.allowed_platforms`（P3 可维护性）。
- **测试代码鉴别力**：5 次变异全部打红，新增 24 后端用例 + 8 前端用例对目标缺陷有真实鉴别力，不是假绿。

---

## 附录 A：本次使用的命令（可复现）

```bash
# 0. 事实源
cd /Volumes/software/new-code/autograph.ai && git fetch github && git rev-parse github/develop

# 1. 验证 worktree（detached，从未 push）
cd /Volumes/software/new-code/autograph-acp-verify && git rev-parse HEAD   # 91de2e44

# 2. 后端全量
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q

# 3. 配额+新增用例（分两次，规避 sys.path 污染）
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest <15 文件…> -q
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests/test_pricing_service.py -q

# 4. 前端
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
cd frontend && npm ci && npm run test && npm run typecheck

# 5. 独立实测（改后 / 改前）
WT=/Volumes/software/new-code/autograph-acp-verify <venv python> ~/.hermes/profiles/qa/cache/scratch/acp05_measure_after.py
git -C /Volumes/software/new-code/autograph.ai worktree add --detach /Volumes/software/new-code/autograph-acp05-baseline 52de98d6
WT=/Volumes/software/new-code/autograph-acp05-baseline <venv python> ~/.hermes/profiles/qa/cache/scratch/acp05_measure_before.py

# 6. 变异（改坏 → 跑红 → git checkout -- 还原）
#    见 §7 表格（M1–M5）

# 7. 部署判定独立复核
gh run list --branch develop --limit 3
gh api repos/yuanqingsong2024/autograph-ai/deployments
gh api repos/yuanqingsong2024/autograph-ai/environments
grep -n EXPECTED_DEPLOY_BRANCH scripts/p1a_deploy_expectation_check.py
cat railway.json
```

## 附录 B：本次未做的事（边界声明）

- 未修改任何业务代码（变异均为临时改坏并已还原，`git status` 为空）。
- 未 `git add` / `commit` / `push` 任何分支；未 merge；未触碰 main/master。
- 未跑 `alembic upgrade`（仅测试库内由脚本执行，隔离临时文件）；未执行任何部署动作。
- 未打生产 Jina / 未连接生产库 / 未发任何外部业务请求。
