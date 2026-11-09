# 合并细节 · ACP-04 免费档 citation_check 单平台合入 develop

- 日期：2026-11-04（22:50–23:30 CST）
- 角色：orchestrator（凌霄）
- 任务卡：`t_05653eba`（ACP-04）
- 交接卡：`/Users/yuanqingsong/.hermes/shared/handoff/from-linchen/citation-check-single-platform-20261104.md`
- 设计契约：`docs/design/architecture-citation-check-single-platform-2026-11-04.md`（commit `da1d4d14`）

---

## 1. 合并前基点核对

```
$ git fetch github && git rev-parse github/develop
52de98d68b058933ae45b0f8c6d9355547d8532e      ← 与预期一致，合并窗口内未前进
$ git rev-parse develop
52de98d68b058933ae45b0f8c6d9355547d8532e
```

两个 PR 的 base/head/可合状态（`gh pr view` 原始返回）：

```
PR #3: baseRefName=develop  headRefName=feat/citation-check-single-platform-20261104
       headRefOid=a9bf16b1da9a3161788e4d134974f726fcad26bc
       state=OPEN  mergeable=MERGEABLE  mergeStateStatus=UNSTABLE
       url=https://github.com/yuanqingsong2024/autograph-ai/pull/3

PR #2: baseRefName=develop  headRefName=feat/citation-check-single-platform-20261104-frontend
       headRefOid=8b3a2ba8063cfcc3101686ae0a4a0d8aee557620
       state=OPEN  mergeable=MERGEABLE  mergeStateStatus=UNSTABLE
       url=https://github.com/yuanqingsong2024/autograph-ai/pull/2
```

`mergeStateStatus=UNSTABLE` 的成因：仓库 CI 既有红（见 §7），**与本次改动无关**——`gh run list --branch develop` 显示合并前的 `52de98d6` push run（41815863085）同样是 5 个 job 全 failure，失败首因是 `Install Python deps` 阶段 `ERROR: Could not find a version that satisfies the requirement volcenginesdkarkruntime>=0.1.0`（PyPI 依赖解析），发生在任何测试执行之前。

## 2. 改动面复核（是否落在设计文档授权范围内）

### 2.1 PR #3（后端）

```
$ git diff --stat 52de98d6 a9bf16b1
 backend/core/settings.py                           |  13 +
 backend/routers/citation_tracker.py                | 505 +++++++----
 backend/services/citation_tracker_service.py       | 106 ++-
 backend/tests/api/test_citation_observation.py      |  40 +-
 .../api/test_citation_single_platform_free.py      | 417 +++++++++++++
 backend/tests/unit/test_citation_single_platform.py |  98 +++
 docs/design/architecture-citation-check-single-platform-2026-11-04.md | 806 +++
 docs/handoff/from-lingxiao/citation-check-single-platform-impl-2026-11-04.md | 110 +++
 8 files changed, 1906 insertions(+), 189 deletions(-)
```

⇒ 6 个业务/测试文件（`settings.py` / `citation_tracker.py` / `citation_tracker_service.py` / 3 个 pytest）+ 2 个文档（ACP-01 设计文档、ACP-02 实现报告）。与后端实现报告 §「改动文件清单」**逐项一致**，无超范围文件。

### 2.2 PR #2（前端）

```
$ git diff --stat 52de98d6 8b3a2ba8
 docs/handoff/from-lingxiao/citation-check-single-platform-frontend-impl-2026-11-04.md | 146 ++++++
 frontend/src/api/modules/citationTracker.ts |  64 ++-
 frontend/src/views/GEO/CitationTracker.vue  | 274 +++++++---
 frontend/src/views/GEO/__tests__/citationPlatformTier.spec.ts | 363 +++++++++++++
 frontend/src/views/GEO/citationPlatforms.ts |  31 ++
 5 files changed, 825 insertions(+), 53 deletions(-)
```

⇒ 4 个前端文件（api 模块 / 页面 / 本地白名单 / 新增 vitest）+ 1 个实现报告。与前端实现报告 §1「改动文件清单」**逐项一致**。

### 2.3 硬边界复核（逐条附证据）

| 硬边界 | 判定 | 证据 |
|---|---|---|
| `pricing.json` 零改动 | ✅ | `git diff 52de98d6 91de2e44 -- pricing.json` 输出**为空**（`<END>` 前无内容） |
| 付费档路径（pro/agency/enterprise）零改动 | ✅ | 见下方 §2.4 |
| 无 `.env*` 改动 | ✅ | 两个 PR 的 `--name-only` 清单中无任何 `.env` 文件 |
| 无密钥 | ✅ | 两个 PR diff 的密钥正则扫描仅 1 处命中，为测试桩 SQL 字符串 `"INSERT INTO users (id, username, password_hash, ...)"`（列名，非密钥值） |
| 无 `alembic/versions` 迁移文件改动 | ✅ | `git diff --name-only 52de98d6 91de2e44 -- backend/alembic/versions` 输出**为空**；迁移文件数合并前后均为 **39**（`git ls-tree -r --name-only <sha> backend/alembic/versions \| wc -l`） |
| 无 `railway.json` / `Procfile` 改动 | ✅ | `git diff --name-only 52de98d6 91de2e44 -- railway.json railway.toml Procfile` 输出**为空** |

### 2.4 付费档路径零改动证据

**（a）`AI_PLATFORMS` 字典逐字未改**（付费全扫的集合来源）：

```
$ diff <(git show 52de98d6:backend/services/citation_tracker_service.py | sed -n '/^AI_PLATFORMS/,/^}/p') \
       <(git show a9bf16b1:backend/services/citation_tracker_service.py | sed -n '/^AI_PLATFORMS/,/^}/p')
IDENTICAL: AI_PLATFORMS 字典逐字未改
```

**（b）付费三档配额数值零改动**（`pricing.json` 本次完全未进入 diff，见 §2.3）：

```
--- 52de98d6 ---
pro        = {"agent_chat": -1, "ai_generation": 1000, "citation_check": -1, ...}
agency     = {"agent_chat": -1, "ai_generation": 5000, "citation_check": -1, ...}
enterprise = {"agent_chat": -1, "ai_generation": -1,   "citation_check": -1, ...}
--- 91de2e44（合并后 develop）---
pro        = {"agent_chat": -1, "ai_generation": 1000, "citation_check": -1, ...}
agency     = {"agent_chat": -1, "ai_generation": 5000, "citation_check": -1, ...}
enterprise = {"agent_chat": -1, "ai_generation": -1,   "citation_check": -1, ...}
```

**（c）运行时配额引擎实跑（develop tip `91de2e44`）**：

```
$ env -u PYTHONPATH -u VIRTUAL_ENV .../backend/venv/bin/python -c "..."
free = {"agent_chat": 10, "ai_generation": 30, "citation_check": 3, "eeat_analyze": 2, "geo_chat": 10, "geo_score": 3, "keyword_expand": 5, "technical_seo": 1, "website_audit": 1}
pro  = {"agent_chat": -1, "ai_generation": 1000, "citation_check": -1, ...}
agency     = {"agent_chat": -1, "ai_generation": 5000, "citation_check": -1, ...}
enterprise = {"agent_chat": -1, "ai_generation": -1,   "citation_check": -1, ...}
runtime free citation_check = 3
runtime pro  citation_check = -1
runtime agency citation_check = -1
runtime ent  citation_check = -1
self_check = True
```

**（d）付费档行为实测（见 §4.2）**：pro/agency/enterprise 不传平台 → 14 平台 / 14 次 Jina，与改前完全一致。

## 3. 合并动作

| 项 | PR #3（后端 ACP-02） | PR #2（前端 ACP-03） |
|---|---|---|
| 命令 | `gh pr merge 3 --merge` | `gh pr merge 2 --merge` |
| CLI 返回 | 空输出（exit 0，**无 502**） | 空输出（exit 0，**无 502**） |
| merge commit SHA | `475d500de4094f6bea64d7d47760fa3b6cf10363` | `91de2e44bb30c3f12f6d9c5710b72a994ec37841` |
| mergedAt | 2026-11-04T14:51:51Z | 2026-11-04T14:52:37Z |
| mergedBy | `yuanqingsong2024`（id `U_kgDODltgvQ`，非 bot） | `yuanqingsong2024`（id `U_kgDODltgvQ`，非 bot） |
| 合并后 state | `MERGED` | `MERGED` |

**未发生 502**（上一轮 QUOTA-02 曾遇 502 但合并已落地），两次合并均一次成功，**未执行任何重试**。

本地同步：

```
$ git pull --ff-only github develop
$ git rev-parse develop
91de2e44bb30c3f12f6d9c5710b72a994ec37841
```

合并后 develop 提交链：

```
$ git log --oneline -3 github/develop
91de2e44 Merge pull request #2 from yuanqingsong2024/feat/citation-check-single-platform-20261104-frontend
475d500d Merge pull request #3 from yuanqingsong2024/feat/citation-check-single-platform-20261104
a9bf16b1 docs(acp): ACP-02 实现报告（免费档 citation_check 单平台，PR #3）
```

## 4. develop 上复核（全部在 detached worktree `autograph-acp04-verify` @ `91de2e44` 内跑）

验证 worktree：`git worktree add --detach /Volumes/software/new-code/autograph-acp04-verify github/develop`（**从未 push**，远端无同名分支）。

> ⚠️ **一个实测到的仓库既有隐患（非本次引入）**：`backend/tests/test_pricing_service.py:18-19` 硬编码 `sys.path.insert(0, "/Volumes/software/new-code/autograph-pricing")` 与 `.../autograph-pricing/backend`。当该文件与 citation 新测试**同一次 pytest 调用**时，它会把 `autograph-pricing` 的 `backend` 包插到 `sys.path` 最前，导致后续 `from backend.services.citation_tracker_service import ...` 解析到 **autograph-pricing worktree**（旧代码，无 `FREE_TIER_PLATFORMS`）→ collection ImportError。这是执行顺序相关的既有污染（与 QUOTA-02 回执 §4.1 记录的同一现象）。**解法：分两次跑**（下方 §4.1 / §4.2），两次均全绿。

### 4.1 配额回归 + 新增 citation 测试（15 文件）

```bash
cd /Volumes/software/new-code/autograph-acp04-verify
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
  backend/tests/unit/test_qa1016_quota_refund.py \
  backend/tests/unit/test_quota_gate.py \
  backend/tests/unit/test_quota_engine_gap010.py \
  backend/tests/unit/test_p1b_quota_contract.py \
  backend/tests/unit/test_p1b_quota_usage.py \
  backend/tests/unit/test_qa1016_quota_429.py \
  backend/tests/unit/test_p1a_resource_quota.py \
  backend/tests/unit/test_p1b_keyword_quota.py \
  backend/tests/unit/test_p2_quota_reset_guard.py \
  backend/tests/unit/test_keyword_domain_preexisting_bugs.py \
  backend/tests/test_agent.py \
  backend/tests/unit/test_citation_single_platform.py \
  backend/tests/api/test_citation_single_platform_free.py \
  backend/tests/api/test_citation_observation.py \
  backend/tests/api/test_citation_verify_api.py -q
```

**结果：`182 passed, 2 warnings in 9.84s`（0 failed / 0 error）**

任务卡点名的文件单独跑：

```bash
env -u PYTHONPATH -u VIRTUAL_ENV .../backend/venv/bin/python -m pytest \
  backend/tests/unit/test_qa1016_quota_refund.py -q
```

**结果：`4 passed, 1 warning in 2.40s`**

`test_pricing_service.py` 单独跑（避开上述既有 sys.path 污染）：

**结果：`44 passed, 1 warning in 1.93s`**

### 4.2 后端全量

```bash
env -u PYTHONPATH -u VIRTUAL_ENV .../backend/venv/bin/python -m pytest backend/tests -q
```

**结果：`1381 passed, 34 skipped, 2 xfailed, 4 warnings in 66.96s (0:01:06)`**

基线对照：上游基线 `1357 passed, 34 skipped, 2 xfailed` ⇒ **+24 passed（= ACP-02 新增 24 个真实行为测试），0 failed / 0 error / 0 新增 skip 或 xfail**。

### 4.3 前端 vitest（develop tip `91de2e44` 对应提交）

```bash
cd /Volumes/software/new-code/autograph-acp04-verify/frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
npm run test
```

**结果：`Test Files 22 passed (22)` / `Tests 257 passed | 3 skipped (260)` / `Duration 7.64s`**

新增 spec 单独跑：

```
npx vitest run src/views/GEO/__tests__/citationPlatformTier.spec.ts
→ Test Files 1 passed (1) / Tests 8 passed (8)
```

### 4.4 前端 typecheck

```bash
npm run typecheck   # exit code 2
```

**结果：24 个既有 TypeScript 错误，与改前基线（24 个）逐条一致，本次改动涉及的 4 个文件相关错误 = 0。**

```
$ npm run typecheck 2>&1 | grep -cE "error TS"
24
$ npm run typecheck 2>&1 | grep -E "CitationTracker|citationTracker|citationPlatforms"
NONE (0 errors in changed files)
```

24 个错误分布在 `EEATChecklist.vue` / `GeoCitability.vue` / `BriefEditorDrawer.vue` / `Keywords.vue` / `AIProviderConfig.vue` / `useAIProviders.ts` / `WebsiteAudit.vue`——**全部与本次改动无关**（与 ACP-03 报告 §4 记录的基线一致）。

### 4.5 免费档 / 付费档行为 + Jina 调用数实测（ADR-005 口径）

计数口径（设计文档 ADR-005）：`CitationTracker._search_with_jina` 调用次数，monkeypatch 打桩，**不打生产 Jina**。

脚本：`~/.hermes/profiles/orchestrator/cache/scratch/acp04_jina_measure.py`，在 `autograph-acp04-verify`（develop tip）内实跑。

```
[1] 常量
  AI_PLATFORMS count = 14
  FREE_TIER_PLATFORMS count = 5 ['kimi', 'metaso', 'perplexity', 'phind', 'youcom']
  FREE_TIER_DEFAULT_PLATFORM = perplexity
  AI_PLATFORMS - FREE_TIER = ['chatgpt', 'claude', 'Anthropic', 'doubao', 'gemini',
                               '4onn', 'qwen', 'spark', 'tiangong', 'wenxin', 'yuanbao']

[2] 档位解析（纯函数实跑）
  plan=free        req=None                   -> n= 1 tier=free  first=perplexity
  plan=free        req=['kimi']               -> n= 1 tier=free  first=kimi
  plan=free        req=['perplexity','kimi']   -> RAISE HTTPException
                    detail={'error_code': 'FREE_TIER_SINGLE_PLATFORM',
                            'message': '免费档仅支持单平台检测，请只选择一个平台'}
  plan=pro         req=None                   -> n=14 tier=paid  first=doubao
  plan=pro         req=['kimi']               -> n= 1 tier=paid  first=kimi
  plan=pro         req=['perplexity','kimi']   -> n= 2 tier=paid  first=perplexity
  plan=agency      req=None                   -> n=14 tier=paid  first=doubao
  plan=agency      req=['kimi']               -> n= 1 tier=paid  first=kimi
  plan=agency      req=['perplexity','kimi']   -> n= 2 tier=paid  first=perplexity
  plan=enterprise  req=None                   -> n=14 tier=paid  first=doubao
  plan=enterprise  req=['kimi']               -> n= 1 tier=paid  first=kimi
  plan=enterprise  req=['perplexity','kimi']   -> n= 2 tier=paid  first=perplexity

[3] Jina 调用数
  免费档 不传平台（改后）              plan=free req=None    -> platforms= 1 jina_calls=1
  免费档 传 [kimi]（改后）             plan=free req=['kimi']-> platforms= 1 jina_calls=1
  付费档 不传平台（改后）              plan=pro  req=None    -> platforms=14 jina_calls=14
  付费档 传子集 2 个                   plan=pro  req=['perplexity','kimi'] -> platforms= 2 jina_calls=2
  改前基线 scan_all_platforms（付费旧路径）              -> platforms=14 jina_calls=14
```

**Jina 调用数结论**：

| 场景 | 改前 | 改后 | 变化 |
|---|---|---|---|
| 免费档，不传平台 | 14 次（= 付费旧路径，档位无区分） | **1 次** | 14 → 1（**1/14**，优于产品口径「≈1/5」） |
| 免费档，传 1 个平台 | 1 次 | 1 次 | 不变 |
| 免费档，传 ≥2 个平台 | （无 `platforms` 字段，无法表达） | **400 `FREE_TIER_SINGLE_PLATFORM`**，净扣 0 | — |
| 免费档 3 次配额周期累计最坏 | 42 次（14×3） | **3 次** | −92.9% |
| 付费档，不传平台 | 14 次 / 14 平台 | **14 次 / 14 平台** | **零变化** |

## 5. 未触碰 main / master / 生产（自证命令输出）

```
$ git ls-remote --heads github | grep -Ei 'refs/heads/(main|master)$'
（无输出 ⇒ github remote 不存在 main / master 分支）

$ git ls-remote --heads github | sed 's#.*refs/heads/##' | sort
develop
feat/citation-check-single-platform-20261104
feat/citation-check-single-platform-20261104-frontend
feat/quota-free-tier-20261104
fix/agent-audit-downgrade-noop
fix/ci-sdk-20261104
fix/content-table-unify
fix/migration-align
fix/p0-closure
fix/pg-verify
fix/qa-2026-10-16
fix/qa-r2
fix/qa-r4
fix/qa-r5
fix/qa-r7
fix/qa-r9
merge/unify-develop
（无 main / master）

$ git branch -r --contains 475d500de4094f6bea64d7d47760fa3b6cf10363
  github/develop
$ git branch -r --contains 91de2e44bb30c3f12f6d9c5710b72a994ec37841
  github/develop

$ git rev-parse origin/master
03a816fdeefa6e060d103ed975da9401dfa0ae5f
$ git log --oneline -1 origin/master
03a816fd 清理文件
```

⇒ 两个 merge commit **仅**存在于 `github/develop`；GitHub remote 无 `main`/`master`；Gitee `origin/master` tip 仍为 `03a816fd`（本次操作前后未变）。

**未执行任何生产动作**：本卡只做了 `gh pr merge` × 2 + `git pull --ff-only` + 只读探测；**未运行** `railway` 部署命令、**未跑** `alembic upgrade`（仅 `alembic heads` / `alembic history` 只读查询）、**未 push** 任何分支（验证 worktree 为 `--detach` 本地 worktree）。

**未提交同行在途文件**：主仓 `git status --short` 全程只有 12 个 untracked 文档（竞品周报 / 配额回执等），**无任何 modified tracked 文件**；本次未执行任何 `git add` / `git commit`（合并全部走 GitHub PR 通道，文件由上游 worker 各自提交）。

**部署就绪度门禁（仓库自带判据，合并后在 develop 上实跑）**：

```
$ env -u PYTHONPATH -u VIRTUAL_ENV .../backend/venv/bin/python scripts/p1a_deploy_expectation_check.py --deploy-branch
=== 部署分支就绪度（origin/develop）===
  ✅ 部署分支 origin/develop 存在（readiness 核对对象 = 远端 ref，非本地分支）
  ✅ 部署分支 origin/develop 已含全部关键文件（3 个）
  ✅ 部署分支 origin/develop 迁移文件 39 个
  ✅ 部署分支 origin/develop 的 env.py 已引用 resolve_db_url（★ P0 修复在位）
RC=0
```

## 6. Railway 部署判定

### 6.1 触发条件是什么（仓库侧可核实部分）

```json
// railway.json（本次合入未改动此文件）
"deploy": {
  "releaseCommand": "cd backend && alembic upgrade head",
  "numReplicas": 1,
  "restartPolicyType": "ON_FAILURE",
  "restartPolicyMaxRetries": 10
}
```

- `releaseCommand` **无条件**执行 `alembic upgrade head`，**无任何环境判断**。
- 仓库内**没有** `railway.toml` / `nixpacks.toml` / `Dockerfile` / `.railway/` 目录；部署配置文件仅 `railway.json` + `Procfile`（`web: cd backend && uvicorn main:app ...`）。
- 仓库内**机器可读**的部署分支事实源：`scripts/p1a_deploy_expectation_check.py:58-59`
  ```python
  # 部署分支（用户 2026-11-01 确认）
  EXPECTED_DEPLOY_BRANCH = "develop"
  ```
  （引入 commit `c2584862`，2026-11-01，提交信息逐字：「部署分支develop确认」）
- GitHub Actions 侧：`ci.yml` 在 push 到 `develop` 时触发（`branches: [master, develop, feat/**]`）；`deploy-crawler.yml` 也监听 `develop`，但带 `paths:` 过滤（仅 `backend/services/crawlers/**` / `backend/routers/crawler_monitoring.py` / `scripts/deploy_*.py` / 自身），**本次合并未命中该 paths 过滤** ⇒ 实测 `gh run list --workflow=deploy-crawler.yml` 最新一条仍是 2026-11-01，无本次触发的 run。

### 6.2 本次合入是否满足该条件

**满足（事件侧条件成立）**：

```
$ gh run list --branch develop --limit 3
completed  failure  Merge pull request #2 ...  CI  develop  push  41851956733  2026-11-04T14:52:40Z
completed  failure  Merge pull request #3 ...  CI  develop  push  41851826638  2026-11-04T14:51:54Z
completed  failure  CI                     CI  develop  push  41815863085  2026-11-04T10:41:45Z
```

⇒ 本次合入在 GitHub `develop` 上产生了 **2 次真实 push 事件**（14:51:54Z / 14:52:40Z = 22:51:54 / 22:52:40 CST），GitHub 侧已收到 push 并触发 workflow。

**零 schema 影响（自证）**：

```
$ git diff --name-only 52de98d6 91de2e44 -- backend/alembic/versions
（空）
$ git ls-tree -r --name-only 52de98d6  backend/alembic/versions | wc -l  → 39
$ git ls-tree -r --name-only 91de2e44 backend/alembic/versions | wc -l  → 39
```

⇒ 即使触发了部署，`alembic upgrade head` 也**无新迁移可执行**（最多补齐历史上未执行的迁移），对生产 schema **零新增变更**。

### 6.3 结论（明确、不含糊）

> **本次合入在 GitHub `develop` 上产生了 2 次 push 事件，满足 Railway「watch develop 即自动部署」的触发条件；仓库侧不存在任何阻止该触发的配置（`railway.json` 的 `releaseCommand` 无条件、CI 不 gate 部署、deploy-crawler 的 paths 过滤未命中）。**
>
> **因此：若 Railway 服务的 Trigger Branch = `develop` 且 Source Repo = GitHub（仓库内既有事实源 `EXPECTED_DEPLOY_BRANCH = "develop"` 与用户 2026-11-01 确认均指向这一点），则本次合入会触发 2 次部署（含 `alembic upgrade head`）。**
>
> **但「是否真的触发」这一点，本机无法自证，必须由用户在 Railway 面板确认** —— 原因见 §6.4。**本回执不宣称「未触发生产部署」**，只宣称「未执行任何部署动作、且零 schema 变更、且触发条件在事件侧已满足」。

### 6.4 为什么「无法自证」——已穷尽的取证手段与结果

| 取证手段 | 结果 | 能否定证 |
|---|---|---|
| `railway status` / `railway environment list` | `Unauthorized. Please login with railway login`（CLI 5.26.1 未登录，`~/.railway/agent-state.json` 无 token） | ❌ |
| `RAILWAY_TOKEN` 环境变量 / keychain / `~/.hermes/*.env` | 未设置；keychain 无 `Railway` 条目 | ❌ |
| `gh api .../deployments`（GitHub Deployment API） | `[]`（0 条）；`.../environments` → `total_count: 0` | ❌ **不能否定**：Railway 的 GitHub App 集成**不写** GitHub Deployment 记录（RDG-01 §1.4 同结论） |
| `gh api .../hooks` / `.../installations` | hooks 空；installations 401/404（本机 token 无 admin 权限） | ❌ 不能否定（App webhook 挂在 installation 上） |
| 仓库内 `*.up.railway.app` 主机名 | 全部为占位符（`your-backend-url` / `johndoe` / `xxx` / `<host>`），**无真实生产主机名** | ❌ 无法据此定位服务 |
| 猜测 Railway 主机名 | `autograph-backend-production.up.railway.app` → `{"status":"error","code":404,"message":"Application not found"}`（Railway 边缘返回，非本项目） | ❌ |
| `api.autograph.ai` / `app.autograph.ai` / `autograph.ai` | `api.autograph.ai` DNS/连接失败（curl 000）；`app.autograph.ai` → 301 → `autograph.ai`（**静态站，非本后端**，server: Google Frontend） | ❌ 定位不到后端服务 |
| `gh api .../commits/91de2e44/status` | `state=pending, total_count=0`；`check-runs` 只有 5 个 CI job（无任何 deploy 集成） | ❌ |
| 部署面风险已由上游 architect 卡独立调查 | `docs/handoff/from-lingxiao/railway-deploy-guard-现状与方案-2026-11-04.md`（RDG-01）结论一致：**本机无法自证**，需面板确认 | — |

⇒ **仍缺的信息（只有用户在面板能拿到）**：① Railway 项目的 Source Repo 是 GitHub 还是 Gitee（Gitee `develop` 停在 `59439a24`，**不含**本次两个 merge commit ⇒ 若连 Gitee，则本次合入**不会**触发）；② 生产服务的 Trigger Branch 实际值；③ 是否开了 `Wait for CI`（若开且 CI 长期 failure，部署会被置 `SKIPPED` —— 本仓库 CI 恰好长期红）；④ Deployments 列表里 22:51/22:52 之后是否有新记录及其 pre-deploy 日志；⑤ 生产 `DATABASE_TYPE` / `DATABASE_URL` 实际取值（`DATABASE_TYPE=sqlite` 会覆盖 URL 判定）。

### 6.5 本次是否已擅自阻断 deploy

**没有。** 交接卡明确写「用户尚未决定部署如何按环境拆分（新加坡服务器测试环境方案待定）」，且本次合入在授权范围内（合入 develop）。本卡**未修改** `railway.json`、**未改** Trigger Branch、**未执行**任何 `railway up` / `railway redeploy` / `railway run`。

## 7. CI 状态（全红 = 仓库既有状态，非本次改动引入）

合并后 develop 的两个 CI run **全部 failure**（5 个 job），与合并前的基线 run `41815863085`（`52de98d6`）**同为全红**，失败首因相同：

| job | 失败首因 | 与本次改动相关性 |
|---|---|---|
| Backend · pytest | `Install Python deps`：`ERROR: Could not find a version that satisfies the requirement volcenginesdkarkruntime>=0.1.0` | 无关（PyPI 依赖解析，在测试执行前退出） |
| PostgreSQL · Alembic migrations | 同上 | 无关 |
| Content SDK · pytest | `ImportError: openai 库未安装` / `qianfan 库未安装` | 无关（CI 缺可选 SDK 依赖） |
| Frontend · quality and build | `src/views/WebsiteAudit/WebsiteAudit.vue(238,35): error TS2339: Property 'fix_categories' does not exist` | 无关（前端既有类型漂移，与 §4.4 的 24 个基线错误同源） |
| Frontend · Playwright E2E | `Error: Timed out waiting 120000ms from config.webServer` | 无关（E2E 服务启动超时） |

基线侧独立证据：`gh run list --branch develop` 显示 `develop` 上**推送触发与定时**的 CI 在本次合并前即全部 failure（run `41279498682` / `41291009575` / `41418326063` / `41802683125` / `41815863085`）⇒ **仓库 CI 在本次合并前即为红**，本次未修 CI（不在本卡授权范围：合并 + 复核 + 回执）。

**本地权威口径**：主仓 venv 解释器 + `env -u PYTHONPATH -u VIRTUAL_ENV` + detached worktree ⇒ 后端全量 `1381 passed / 0 failed / 0 error`，前端 `257 passed / 3 skipped`，typecheck 24 错误（与基线一致）。

## 8. 已知限制（继承自 ACP-02 报告 §七，本卡未处置）

1. **BUG-02（Jina 响应解析，commit `66abd42c`）不在 develop**：`was_cited` 命中判定仍可能恒 `False`。不影响本卡「平台数 / Jina 次数」验收（调用发生在解析前），但**结果正确性**需另卡带回（设计文档 P-08 推荐「另开卡」）。⇒ **QA 不得据此判本卡失败**。
2. **`/rescan` 免费档对白名单外平台** → 400 `INVALID_PLATFORM`（设计文档 P-02 认可的口径）。
3. **observe 修复后的 200 行为**依赖 `JINA_READER_API_KEY` 配置（未配置仍按原契约 503、不扣费）；本地/CI 均未配置该 key，未对 200 分支做实跑。
4. **`/track` 新增配额闸是行为变更**：免费档限 3 次（`citation_check=3`），第 4 次创建追踪任务将 429（原本无闸可无限建）。这是设计文档 P-02 的推荐默认值，QA 回归时注意。
5. **付费档「全平台」= 14**（现状真值）；若产品口径要求 5，需另立卡（P-03，本卡按「不改付费档」硬约束实现）。
6. **`test_pricing_service.py` 的 `sys.path` 硬编码污染**（§4 前言）：与 citation 新测试同一次 pytest 调用会导致 collection ImportError。**已在 §4.1 用「分两次跑」规避并双双全绿**；根因修复需另开卡。

## 9. 复现命令汇总（全部可照抄复跑）

```bash
# 1) 合并事实
cd /Volumes/software/new-code/autograph.ai
git fetch github && git rev-parse github/develop
gh pr view 3 --json state,mergedAt,mergeCommit,mergedBy,baseRefName
gh pr view 2 --json state,mergedAt,mergeCommit,mergedBy,baseRefName
git rev-list --parents -n1 91de2e44

# 2) 改动面复核
git diff --stat 52de98d6 91de2e44
git diff --name-only 52de98d6 91de2e44 -- pricing.json backend/alembic/versions railway.json
diff <(git show 52de98d6:backend/services/citation_tracker_service.py | sed -n '/^AI_PLATFORMS/,/^}/p') \
     <(git show 91de2e44:backend/services/citation_tracker_service.py | sed -n '/^AI_PLATFORMS/,/^}/p')

# 3) develop 上复核（必须 detached worktree，禁主仓路径）
git worktree add --detach /Volumes/software/new-code/autograph-acp04-verify github/develop
cd /Volumes/software/new-code/autograph-acp04-verify
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
# 前端
cd frontend && export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH" && npm run test && npm run typecheck

# 4) Jina 计数实测
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  ~/.hermes/profiles/orchestrator/cache/scratch/acp04_jina_measure.py

# 5) main/master 未触碰自证
git ls-remote --heads github | grep -Ei 'refs/heads/(main|master)$'
git branch -r --contains 475d500d
git branch -r --contains 91de2e44
git rev-parse origin/master

# 6) Railway 触发条件
cat railway.json
grep -n "EXPECTED_DEPLOY_BRANCH" scripts/p1a_deploy_expectation_check.py
gh run list --branch develop --limit 3
gh run list --workflow=deploy-crawler.yml --limit 5
```
