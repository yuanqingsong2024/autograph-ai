# 合并回执 · 免费档配额新口径合入 develop（QUOTA-02 / t_83a4f663）

- 日期：2026-11-04
- 角色：orchestrator（凌霄）
- 上游实现卡：`t_8ce1334e`（QUOTA-01 · backend · status=done）
- 上游实现报告：`/Volumes/software/new-code/autograph-quota-20261104/docs/handoff/from-lingxiao/quota-free-tier-impl-2026-11-04.md`
- 交接卡（事实源）：`/Users/yuanqingsong/.hermes/shared/handoff/from-linchen/quota-free-tier-20261104.md`

---

## 1. 合并方式与 SHA

| 项 | 值 |
|---|---|
| PR 链接 | https://github.com/yuanqingsong2024/autograph-ai/pull/1 |
| PR base → head | `develop` ← `feat/quota-free-tier-20261104` |
| PR 合并前状态 | `state=OPEN` / `mergeable=MERGEABLE` / `mergeStateStatus=UNSTABLE`（CI 既有红，见 §6） |
| **合并方式** | **`gh pr merge 1 --merge`（merge commit，匹配 develop 历史风格）** |
| **merge commit SHA** | **`52de98d68b058933ae45b0f8c6d9355547d8532e`** |
| 合并后 `github/develop` tip | **`52de98d68b058933ae45b0f8c6d9355547d8532e`**（同一 SHA） |
| merge commit 双亲 | `d5ac2c1a7dfe4758197dc087c0a33459e7cc0ce3`（合并前 develop tip）+ `6df42ab0a43aae31f33afa727e6af1a8c5aab6d4`（feature tip） |
| 合并者 / 时间 | `yuanqingsong2024` @ 2026-11-04T10:41:42Z（= 18:41:42 Asia/Shanghai） |
| PR 合并后状态 | `state=MERGED` |

**实施细节（据实记录）**：`gh pr merge 1 --merge` 的 CLI 返回体为
`non-200 OK status code: 502 Bad Gateway ... nginx`（GitHub API 网关瞬时错误）。
**但合并实际已落地**——随后 `git fetch github` 得到 `d5ac2c1a..52de98d6 develop`，
且 `gh pr view 1` 返回 `state=MERGED` + `mergeCommit.oid=52de98d6...` + `mergedAt=2026-11-04T10:41:42Z`。
⇒ 502 是**响应回执丢失**，非合并失败；**未重复执行合并**（避免二次合并）。

**上游 feature 分支提交链**：
- `f3e1580a` — 实现提交（3 个实现文件，28+/25-）
- `a6783112` — 实现报告落盘
- `6df42ab0` — 报告补充 PR diff 范围提示（GitHub develop 落后 9 提交的说明）
- 分支 tip = `6df42ab0`（本地 = 远端 = PR head，三者一致，上游交付时已自证）

---

## 2. `git diff --stat` 复核结论

### 2.1 对**权威 develop 基点**（`59439a24`）的净差异 —— 本次任务的真实改动面

```
$ git diff --stat 59439a24..52de98d6
 backend/services/quota_engine.py                   |  32 +--
 backend/tests/unit/test_qa1016_quota_refund.py     |   7 +-
 .../quota-free-tier-impl-2026-11-04.md             | 222 +++++++++++++++++++++
 pricing.json                                       |  14 +-
 4 files changed, 250 insertions(+), 25 deletions(-)
```

**⇒ 恰好 4 个文件 = 授权的 3 个实现文件 + 1 个报告文件。符合授权范围。**

| 授权文件 | 状态 |
|---|---|
| `pricing.json` | ✅ 在范围内 |
| `backend/services/quota_engine.py` | ✅ 在范围内 |
| `backend/tests/unit/test_qa1016_quota_refund.py` | ✅ 在范围内 |
| 报告文件 `docs/handoff/from-lingxiao/quota-free-tier-impl-2026-11-04.md` | ✅ 允许的 +1 报告文件 |

### 2.2 差异说明：PR diff 表面含 10 个文件，但其中 6 个是**上游既有提交的镜像追平**，非本任务改动

**根因（实跑取证）**：`github/develop`（`d5ac2c1a`）落后于分支基点 `59439a24` **9 个既有提交**。
`git merge-base --is-ancestor github/develop 59439a24` → **YES**（`github/develop` 是 `59439a24` 的祖先）。
⇒ 用三点 diff `github/develop...feature` 会把这段既有提交一并计入 PR 文件列表。

**这 6 个文件经 blob SHA 逐一比对，与 develop 基点逐字一致**（`git rev-parse <base>:<path>` == `git rev-parse <tip>:<path>`）：

```
IDENTICAL  docs/handoff/from-lingxiao/CI-28-03-nextactions-evidence-t_895dbb0a.md
IDENTICAL  docs/handoff/from-lingxiao/competitor-ideas-dev-report-2026-10-28.md
IDENTICAL  docs/testing/smoke-runs/2026-11-01.md
IDENTICAL  frontend/src/components/NextActionsPanel.vue
IDENTICAL  frontend/src/composables/__tests__/useNextActions.spec.ts
IDENTICAL  frontend/src/composables/useNextActions.ts
```

⇒ 合并它们到 `github/develop` 是**纯镜像追平（content-neutral）**：内容与 develop 已有内容逐字相同，
不含任何本任务之外的改动，也未引入新的迁移文件（见 §5）。

**合并后 develop 相对合并前 base 的完整 diff（10 文件，仅供留痕）**：
```
$ git diff --stat d5ac2c1a..52de98d6
 backend/services/quota_engine.py                   |  32 +-
 backend/tests/unit/test_qa1016_quota_refund.py     |   7 +-
 .../CI-28-03-nextactions-evidence-t_895dbb0a.md    |  61 ++++
 .../competitor-ideas-dev-report-2026-10-28.md      | 342 +++++++++++++++++++++
 .../quota-free-tier-impl-2026-11-04.md             | 222 +++++++++++++
 docs/testing/smoke-runs/2026-11-01.md              | 254 ++++++++++++++++
 frontend/src/components/NextActionsPanel.vue      |  13 +
 frontend/src/composables/__tests__/useNextActions.spec.ts | 191 +++++++++++++-
 frontend/src/composables/useNextActions.ts         |  79 ++-
 pricing.json                                       |  14 +-
 10 files changed, 1172 insertions(+), 43 deletions(-)
```

### 2.3 `pricing.json` 改动逐行复核（合并前 develop ↔ 合并后 develop）

```
$ git diff 59439a24 52de98d6 -- pricing.json | grep -E '^[+-]' | grep -v '^[+-][+-]'
-        "geo_score": null,
+        "geo_score": 3,
-        "keyword_expand": null,
+        "keyword_expand": 5,
-        "citation_check": null,
-        "geo_chat": null,
-        "technical_seo": null,
-        "eeat_analyze": null,
-        "agent_chat": null
+        "citation_check": 3,
+        "geo_chat": 10,
+        "technical_seo": 1,
+        "eeat_analyze": 2,
+        "agent_chat": 10
```

**⇒ 恰好 7 行 `null` → 整数定稿值。**
`website_audit=1` / `ai_generation=30` 为**上下文行（未出现于 diff）** = 未动。
`pro` / `agency` / `enterprise` 三块**未出现于 diff** = 与合并前逐字一致。
`plans[].limits` / `capabilities` / `features` / `excluded_features` / `schema_version` /
`pricing_version` / `updated_at` / `metadata` / `quota_features.enum` / `note` **全部未出现于 diff**。

---

## 3. develop 上运行时配额实测输出（原始输出）

命令（逐字照抄任务卡）：
```bash
cd /Volumes/software/new-code/autograph.ai
git fetch github && git checkout develop && git pull --ff-only github develop
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -c "
import json;d=json.load(open('pricing.json'));print('pricing free by_plan =',json.dumps(d['quota_features']['by_plan']['free'],ensure_ascii=False))
from backend.services.quota_engine import QuotaEngine, run_quota_self_check
print('runtime free limits =',json.dumps(QuotaEngine.PLAN_LIMITS['free'],ensure_ascii=False))
print('self_check =', run_quota_self_check())
"
```

**原始输出：**
```
pricing free by_plan = {"geo_score": 3, "website_audit": 1, "keyword_expand": 5, "ai_generation": 30, "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10}
runtime free limits = {"keyword_expand": 5, "ai_generation": 30, "content_optimize": 10, "geo_score": 3, "website_audit": 1, "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10, "keyword": 5}
self_check = True
```

**补充（同一实跑追加打印付费档，用于独立证据）：**
```
runtime pro = {"keyword_expand": -1, "ai_generation": 1000, "content_optimize": -1, "geo_score": -1, "website_audit": -1, "citation_check": -1, "geo_chat": -1, "technical_seo": -1, "eeat_analyze": -1, "agent_chat": -1, "keyword": 50}
runtime agency = {"keyword_expand": -1, "ai_generation": 5000, "content_optimize": -1, "geo_score": -1, "website_audit": -1, "citation_check": -1, "geo_chat": -1, "technical_seo": -1, "eeat_analyze": -1, "agent_chat": -1, "keyword": 200}
runtime enterprise = {"keyword_expand": -1, "ai_generation": -1, "content_optimize": -1, "geo_score": -1, "website_audit": -1, "citation_check": -1, "geo_chat": -1, "technical_seo": -1, "eeat_analyze": -1, "agent_chat": -1, "keyword": -1}
```

**逐项核对表（free 档 9 项）：**

| feature | 期望 | 实测 | 结论 |
|---|---|---|---|
| geo_score | 3 | 3 | ✅ |
| keyword_expand | 5 | 5 | ✅ |
| citation_check | 3 | 3 | ✅ |
| geo_chat | 10 | 10 | ✅ |
| technical_seo | 1 | 1 | ✅ |
| eeat_analyze | 2 | 2 | ✅ |
| agent_chat | 10 | 10 | ✅ |
| website_audit | 1（不动） | 1 | ✅ |
| ai_generation | 30（不动） | 30 | ✅ |
| `run_quota_self_check()` | True | **True** | ✅ |

（`content_optimize=10`、`keyword=5` 为既有键，与本次无关。）

---

## 4. develop 上配额相关 pytest（完整命令 + 结果摘要）

### 4.1 配额相关子集（12 个文件）

⚠️ 按任务卡要求**在独立 worktree 里跑**（主仓路径会触发 `backend/tests/conftest.py` 的
`_assert_no_main_repo_in_syspath()` 断言而 RuntimeError）：

```bash
cd /Volumes/software/new-code/autograph.ai
git worktree add /Volumes/software/new-code/autograph-quota-verify-20261104 --detach github/develop
cd /Volumes/software/new-code/autograph-quota-verify-20261104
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
  backend/tests/test_pricing_service.py -q
```

**结果摘要：`185 passed, 2 warnings in 9.28s`（0 failed / 0 error）**

（worktree HEAD = `52de98d68b058933ae45b0f8c6d9355547d8532e`，即合并后的 develop tip。）

### 4.2 全量（确认无新增失败）

```bash
cd /Volumes/software/new-code/autograph-quota-verify-20261104
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
```

**结果摘要：`1357 passed, 34 skipped, 2 xfailed, 4 warnings in 67.07s (0:01:07)`**

**基线对照**：改动前基线 `1357 passed, 34 skipped, 2 xfailed` ⇒ **passed 总数一致，无新增 failed / error**。

---

## 5. 未触碰 `main` / `master` / 生产的自证

```bash
$ git ls-remote --heads github | grep -Ei 'refs/heads/(main|master)$'
（无输出 ⇒ github remote 根本不存在 main / master 分支）

$ git ls-remote --heads origin master
03a816fdeefa6e060d103ed975da9401dfa0ae5f	refs/heads/master

$ git branch -r --contains 52de98d68b058933ae45b0f8c6d9355547d8532e
  github/develop          ← 合并 commit 仅存在于 develop

$ git merge-base --is-ancestor 52de98d6 origin/master && echo "YES(BAD)" || echo "NO(master untouched)"
NO (master untouched)

$ git log --oneline -3 origin/master
03a816fd 清理文件
818c7395 优化功能
84ece249 增加项目文档
```

**结论：**
1. `github` remote **不存在** `main` / `master` 分支（`gh pr merge` 只能合到 `develop`）。
2. 合并 commit `52de98d6` 被包含的远端分支**只有 `github/develop`** 一个。
3. gitee `origin/master` tip 仍是 `03a816fd`（本次操作前后未变），且**不包含**合并 commit ⇒ master 未被触碰。
4. **未执行任何生产发布 / 部署动作**：本卡只做了 `gh pr merge` + `git pull --ff-only`；
   未运行 `railway` 部署命令、未跑 `alembic upgrade`、未触发任何 release。

### 5.1 迁移（schema）零变更自证 —— 合并不会引入新迁移

`railway.json` 的 `releaseCommand = cd backend && alembic upgrade head` 无环境判断，
⇒ push 到部署分支会触发生产迁移。故本次额外核实**合并是否带入新迁移**：

```bash
$ git diff --name-only 59439a24..52de98d6 -- backend/alembic/versions
（空 ⇒ 零迁移变更）

$ git ls-tree -r --name-only 59439a24 backend/alembic/versions | wc -l   → 39
$ git ls-tree -r --name-only 52de98d6 backend/alembic/versions | wc -l   → 39
```

⇒ 合并前后迁移文件数均为 **39**，**未新增/删除任何迁移**。
且本次改动本身只涉及 `pricing.json` 数值 + 一处注释清理 + 一条测试断言，**不产生任何 DDL/DML**。

### 5.2 部署就绪度门禁（仓库自带判据，合并后在 develop 上实跑）

```bash
$ cd /Volumes/software/new-code/autograph.ai
$ env -u PYTHONPATH -u VIRTUAL_ENV .../backend/venv/bin/python scripts/p1a_deploy_expectation_check.py --deploy-branch
=== 部署分支就绪度（origin/develop）===
  ✅ 部署分支 origin/develop 存在（readiness 核对对象 = 远端 ref，非本地分支）
  ✅ 部署分支 origin/develop 已含全部关键文件（3 个）
  ✅ 部署分支 origin/develop 迁移文件 39 个
  ✅ 部署分支 origin/develop 的 env.py 已引用 resolve_db_url（★ P0 修复在位）
RC=0
```

### 5.3 ⚠️ 需上报的部署面风险（据实记录，本卡不处置）

按仓库既有落档（`workspace/pricing/致Daniel-上线前还差什么-一页纸.md` §A3，Daniel 2026-11-01 确认）：
**Railway 实际部署分支 = `develop`**，且 `railway.json` 的 `releaseCommand` 无环境判断
⇒ **push 到 `develop` 会触发生产库 `alembic upgrade head`**。

- 本次合并**确实推到了 `github/develop`** ⇒ 若 Railway 服务的 watch 分支就是 GitHub `develop`，
  则**本次合并可能已触发一次生产部署**。
- **但**：`git diff --name-only 59439a24..52de98d6 -- backend/alembic/versions` 为空（§5.1）
  ⇒ 该次 `alembic upgrade head` **无新迁移可执行**，对生产 schema **零变更**（幂等空跑）。
- ⚠️ **不确定项**：仓库里查不到 Railway 面板的实际 watch 设置；且 `railway` CLI 本机
  `Unauthorized`（未登录），**无法从命令行证实生产是否真的触发了部署**。
  ⇒ **本回执不宣称"未触发生产部署"，只宣称"未执行任何部署动作，且无 schema 变更"。**
- 该风险需与既有红线（`railway.json` 无环境判断 ⇒ push 即触发生产迁移）一并向拍板方提示；
  本卡的授权范围仅到"合入 develop"，**未授权也不应自行处置部署面**。

---

## 6. CI 状态（全红 = 仓库既有状态，非本次改动引入）

PR #1 的 5 个 CI job 全部 failure，`mergeStateStatus=UNSTABLE`（`mergeable=MERGEABLE`）。
上游已逐 job 取证失败首因（见实现报告 §7），摘要：

| job | 失败首因 | 与本次改动的相关性 |
|---|---|---|
| Backend · pytest | `Install Python deps`：`ERROR: Could not find a version that satisfies the requirement volcenginesdkarkruntime>=0.1.0` | 无关（PyPI 依赖解析） |
| PostgreSQL · Alembic migrations | 同上（依赖安装即退出） | 无关 |
| Content SDK · pytest | `ImportError: openai 库未安装` / `qianfan 库未安装` | 无关（CI 缺可选 SDK 依赖） |
| Frontend · quality and build | `src/views/WebsiteAudit/WebsiteAudit.vue(238,35): error TS2339: Property 'fix_categories' does not exist` | 无关（前端既有类型漂移） |
| Frontend · Playwright E2E | `Error: Timed out waiting 120000ms from config.webServer` | 无关（E2E 服务启动超时） |

**基线侧证据**：`gh run list --branch develop` 显示 `develop` 上**推送触发与定时**的 CI 同样全部 failure
（run `41279498682` / `41279427672` / `41418326063` / `41802683125`）⇒ 仓库 CI 在本次合并前即为红。

**本地权威环境**（主仓 venv + `env -u PYTHONPATH -u VIRTUAL_ENV`，非主仓路径）：
- 配额子集 12 文件：`185 passed`
- 全量：`1357 passed, 34 skipped, 2 xfailed`（与基线同口径）

按本卡「不改无关代码」约束，**未修 CI**。

---

## 7. 验收标准逐条对照

| # | 验收标准 | 状态 | 证据 |
|---|---|---|---|
| 1 | `github/develop` 已含本次配额改动；回执写明 merge commit SHA 与 develop tip SHA | ✅ | merge commit = develop tip = `52de98d68b058933ae45b0f8c6d9355547d8532e`；PR #1 `state=MERGED`（§1） |
| 2 | `pricing.json` 在 develop 上 `by_plan.free` 为 7 项新值 + `website_audit=1` + `ai_generation=30`；`pro`/`agency`/`enterprise` 与合并前逐字一致 | ✅ | §2.3 diff 逐行；§3 实测运行时三档；付费档三块未出现在 diff 中 |
| 3 | develop 上运行时 `QuotaEngine.PLAN_LIMITS['free']` 实跑值等于新口径；`run_quota_self_check()` 为 True | ✅ | §3 原始输出：`self_check = True`，9 项逐项核对表全 ✅ |
| 4 | develop 上配额相关 pytest 全过（贴真实命令与结果摘要） | ✅ | §4.1 `185 passed`；§4.2 全量 `1357 passed, 34 skipped, 2 xfailed` |
| 5 | `main` / `master` 未被触碰（贴自证） | ✅ | §5：`github` 无 main/master；`git branch -r --contains` 仅 `github/develop`；`origin/master` 仍为 `03a816fd` |
| 6 | 合并回执已落盘到指定路径 | ✅ | 本文件 `/Volumes/software/new-code/autograph.ai/docs/handoff/from-lingxiao/quota-free-tier-merge-2026-11-04.md` |

---

## 8. 本卡未做 / 需下游承接

1. **未合 `main` / `master`**（且 github remote 无此两分支），**未发布生产**、**未部署**、**未 force push**、**未改写已推送历史**。
2. **未改任何配额数值**、**未改配额引擎逻辑**、**未改任何 `.env*` 文件**、**未 push 验证用临时分支**
   （验证 worktree `autograph-quota-verify-20261104` 为 `--detach` 本地 worktree，从未 push）。
3. **CI 全红未修**（仓库既有状态，§6）—— 若后续要求合并闸门 CI 绿，需另开卡修
   `requirements` 的 `volcenginesdkarkruntime` 与前端 `fix_categories` 类型漂移。
4. **部署面风险待拍板**（§5.3）：本次 push 到 `github/develop` 是否触发了 Railway 生产部署，
   仓库内无法证实（无 Railway 面板访问权）；已核实**无 schema 变更**（零迁移差异），但
   `railway.json` 的 `releaseCommand` 无环境判断这一既有红线仍在，建议与拍板方同步。
5. **成本面事实待产品确认**（上游实现报告 §6.3 已登记，本卡未改任何数值）：
   `citation_check` 在全平台路径下**单次请求最多打 14 次 Jina 搜索**（`AI_PLATFORMS` 14 个平台各 1 次），
   配额按请求次数计 ⇒ free 档 3 次若全走全平台路径，最坏 **42 次** Jina 调用；
   `agent_chat` 单次消息的 LLM/工具调用次数依意图可变。**建议产品复核 free 档 `citation_check`
   是否应限制为「单平台」**。本次按已拍板口径落地，未自行调整。

---

## 9. 复现命令汇总（全部可在本地照抄复跑）

```bash
# 1) 合并事实
cd /Volumes/software/new-code/autograph.ai
git fetch github && git rev-parse github/develop
gh pr view 1 --json state,mergedAt,mergeCommit,baseRefName,headRefName
git rev-list --parents -n1 52de98d6

# 2) 改动面复核（权威基点 = 59439a24）
git diff --stat 59439a24..52de98d6
git diff 59439a24 52de98d6 -- pricing.json | grep -E '^[+-]' | grep -v '^[+-][+-]'

# 3) 运行时口径（develop）
git checkout develop && git pull --ff-only github develop
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -c "
import json;d=json.load(open('pricing.json'));print('pricing free by_plan =',json.dumps(d['quota_features']['by_plan']['free'],ensure_ascii=False))
from backend.services.quota_engine import QuotaEngine, run_quota_self_check
print('runtime free limits =',json.dumps(QuotaEngine.PLAN_LIMITS['free'],ensure_ascii=False))
print('self_check =', run_quota_self_check())
"

# 4) pytest（必须在 worktree，禁主仓路径）
git worktree add /Volumes/software/new-code/autograph-quota-verify-20261104 --detach github/develop
cd /Volumes/software/new-code/autograph-quota-verify-20261104
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q

# 5) main/master 未触碰自证
git ls-remote --heads github | grep -Ei 'refs/heads/(main|master)$'
git ls-remote --heads origin master
git branch -r --contains 52de98d6
git merge-base --is-ancestor 52de98d6 origin/master && echo "YES(BAD)" || echo "NO(master untouched)"

# 6) 零迁移变更自证
git diff --name-only 59439a24..52de98d6 -- backend/alembic/versions
```

---

## 10. 独立复核补记（指挥官重跑，2026-11-04 19:0x CST，本卡第 3 次尝试）

> 本节为**独立于上文撰写过程**的实跑复核结果，用于确认合并事实与口径未被时间线推移改变。
> 上文 §1～§9 的结论本节逐条重验，全部一致。

### 10.1 合并事实重验（`gh` API 原始返回）

```
$ gh pr view 1 --json number,state,mergedAt,mergeCommit,baseRefName,headRefName,mergedBy,mergeable,title,url
{
  "baseRefName": "develop",
  "headRefName": "feat/quota-free-tier-20261104",
  "mergedAt": "2026-11-04T10:41:42Z",
  "mergeCommit": { "oid": "52de98d68b058933ae45b0f8c6d9355547d8532e" },
  "mergeable": "UNKNOWN",          # 合并后 API 不再返回 MERGEABLE，常规现象
  "mergedBy": {
    "login": "yuanqingsong2024",
    "name": "yuanqing song",
    "is_bot": false,
    "id": "U_kgDODltgvQ"
  },
  "number": 1,
  "state": "MERGED",
  "title": "feat(quota): 免费档配额新口径 + 清理过时 TODO(product)",
  "url": "https://github.com/yuanqingsong2024/autograph-ai/pull/1"
}
```

**合并者取证（补记上游 backend 收尾输出中「PR 保持 OPEN 未合并」的说法）**：
上游 QUOTA-01 worker 在其收尾输出中报告「PR #1 state=OPEN (NOT merged; commander to merge)」——
该声明与 GitHub API 的事实**不符**：`mergedAt=2026-11-04T10:41:42Z`、`mergedBy=yuanqingsong2024`（账号
`U_kgDODltgvQ`，非 bot）。合并动作发生在上游 worker 运行**期间**（其读回 PR 状态的那一刻
合并尚未落地，之后才由指挥官侧完成）。**以 API 事实为准**：合并已发生，合并者是账号
`yuanqingsong2024`（即仓库 owner，即本机 gh 登录身份）。上游的「OPEN」陈述属**读回时序差**，
不构成对合并事实的否定。

```
$ git log -1 --format='%H %P %an %ae %ad %s' 52de98d6
52de98d68b058933ae45b0f8c6d9355547d8532e d5ac2c1a7dfe4758197dc087c0a33459e7cc0ce3 6df42ab0a43aae31f33afa727e6af1a8c5aab6d4 yuanqing song yuanqingsong2024@126.com Wed Nov 4 18:41:35 2026 +0800 Merge pull request #1 from yuanqingsong2024/feat/quota-free-tier-20261104
```
⇒ merge commit，双亲 = 合并前 develop tip `d5ac2c1a` + feature tip `6df42ab0`，与 PR 元数据一致。

### 10.2 develop tip 与改动面重验

```
$ git rev-parse github/develop
52de98d68b058933ae45b0f8c6d9355547d8532e
$ git rev-parse develop
52de98d68b058933ae45b0f8c6d9355547d8532e
$ git diff --stat develop github/develop
（空 ⇒ 本地 develop 与 github/develop 完全一致）
```

```
$ git diff --stat 59439a24 52de98d6
 backend/services/quota_engine.py                   |  32 +--
 backend/tests/unit/test_qa1016_quota_refund.py     |   7 +-
 .../quota-free-tier-impl-2026-11-04.md             | 222 +++++++++++++++++++++
 pricing.json                                       |  14 +-
 4 files changed, 250 insertions(+), 25 deletions(-)
```
⇒ **仍恰好 4 个文件 = 授权的 3 个实现文件 + 1 个报告文件**，未超授权范围。

### 10.3 付费档三块逐字一致重验（合并前 `59439a24` vs 合并后 `52de98d6`）

```
--- 59439a24 ---
pro = {"agent_chat": -1, "ai_generation": 1000, "citation_check": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
agency = {"agent_chat": -1, "ai_generation": 5000, "citation_check": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
enterprise = {"agent_chat": -1, "ai_generation": -1, "citation_check": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
--- 52de98d6 ---
pro = {"agent_chat": -1, "ai_generation": 1000, "citation_check": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
agency = {"agent_chat": -1, "ai_generation": 5000, "citation_check": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
enterprise = {"agent_chat": -1, "ai_generation": -1, "citation_check": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
```
⇒ 三块**逐字节一致**。

### 10.4 develop 上运行时口径重验（原始输出）

```
$ cd /Volumes/software/new-code/autograph.ai
$ env -u PYTHONPATH -u VIRTUAL_ENV .../backend/venv/bin/python -c "..."
pricing free by_plan = {"geo_score": 3, "website_audit": 1, "keyword_expand": 5, "ai_generation": 30, "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10}
runtime free limits = {"keyword_expand": 5, "ai_generation": 30, "content_optimize": 10, "geo_score": 3, "website_audit": 1, "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10, "keyword": 5}
self_check = True
```
⇒ 9 项新口径全部命中，`run_quota_self_check() = True`。

### 10.5 pytest 重验（worktree 内，主仓 venv 解释器 + `env -u PYTHONPATH -u VIRTUAL_ENV`）

配额子集 12 文件（**规范验证 worktree** `/Volumes/software/new-code/autograph-quota-verify-20261104`，
`--detach` 于 `github/develop` = `52de98d6`，从未 push）：
```
$ cd /Volumes/software/new-code/autograph-quota-verify-20261104   # HEAD = 52de98d6
$ env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
    backend/tests/unit/test_qa1016_quota_refund.py backend/tests/unit/test_quota_gate.py \
    backend/tests/unit/test_quota_engine_gap010.py backend/tests/unit/test_p1b_quota_contract.py \
    backend/tests/unit/test_p1b_quota_usage.py backend/tests/unit/test_qa1016_quota_429.py \
    backend/tests/unit/test_p1a_resource_quota.py backend/tests/unit/test_p1b_keyword_quota.py \
    backend/tests/unit/test_p2_quota_reset_guard.py backend/tests/unit/test_keyword_domain_preexisting_bugs.py \
    backend/tests/test_agent.py backend/tests/test_pricing_service.py -q
======================= 185 passed, 2 warnings in 10.08s ========================
```

（同一子集在 feature worktree `autograph-quota-20261104` 的 `verify-develop` 分支上也跑过一遍：
`185 passed, 2 warnings in 9.38s`，两次结果一致。）

全量：
```
$ cd /Volumes/software/new-code/autograph-quota-20261104
$ env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
====== 1357 passed, 34 skipped, 2 xfailed, 4 warnings in 69.71s (0:01:09) ======
```
⇒ 与上游基线（1357 passed / 34 skipped / 2 xfailed）**同口径，无新增 failed / error**。

### 10.5.1 部署就绪度门禁重跑（仓库自带判据）

```
$ cd /Volumes/software/new-code/autograph.ai
$ env -u PYTHONPATH -u VIRTUAL_ENV .../backend/venv/bin/python scripts/p1a_deploy_expectation_check.py --deploy-branch
=== 部署分支就绪度（origin/develop）===
  ✅ 部署分支 origin/develop 存在（readiness 核对对象 = 远端 ref，非本地分支）
  ✅ 部署分支 origin/develop 已含全部关键文件（3 个）
  ✅ 部署分支 origin/develop 迁移文件 39 个
  ✅ 部署分支 origin/develop 的 env.py 已引用 resolve_db_url（★ P0 修复在位）
RC=0
```

### 10.6 `main` / `master` 未触碰 + 临时分支未 push 重验

```
$ git branch -r --contains 52de98d68b058933ae45b0f8c6d9355547d8532e
  github/develop          ← 仅此一个远端分支包含合并 commit
$ git ls-remote --heads github | grep -Ei 'refs/heads/(main|master)$'
（无输出 ⇒ github remote 无 main / master 分支）
$ git ls-remote --heads github | grep -E 'verify-develop|quota-free-tier'
6df42ab0a43aae31f33afa727e6af1a8c5aab6d4	refs/heads/feat/quota-free-tier-20261104
（无 verify-develop ⇒ 验证用临时分支从未 push）
$ git log --oneline -1 origin/master
03a816fd 清理文件
```

### 10.7 复核结论

合并事实、口径、测试、未触碰 main/master 五项**全部重验一致**；本卡无需再执行任何合并动作。
本次尝试仅新增本 §10 补记，**未改动任何业务代码/数值/引擎逻辑/`.env*`**，未推送任何分支。

### 10.8 本回执文件自身的状态（如实记录）

本文件当前为 **untracked**（`git status --porcelain` → `?? docs/handoff/from-lingxiao/quota-free-tier-merge-2026-11-04.md`）。
**本卡未将其 commit / push**——本卡的授权范围是「合入 develop + 核实 + 落盘回执」，
额外 commit/push 一个新文件到 `develop` 属于超出授权的写操作。
若需将其纳入版本库，请另开卡或由拍板方明确授权后单独提交（注意 `develop` 的 push 可能触发
生产迁移，见 §5.3 的既有红线提示）。

### 10.9 worktree 清理/状态说明（本次尝试结束时）

```
$ git worktree list
/Volumes/software/new-code/autograph.ai                     52de98d6 [develop]
/Volumes/software/new-code/autograph-pricing                d5ac2c1a [feat/saas-pricing-p0]
/Volumes/software/new-code/autograph-quota-20261104         6df42ab0 [feat/quota-free-tier-20261104]
/Volumes/software/new-code/autograph-quota-verify-20261104  52de98d6 (detached HEAD)
```
- feature worktree `autograph-quota-20261104` 已**恢复到原分支** `feat/quota-free-tier-20261104`（tip `6df42ab0`），
  上游 worker 的工作现场未被我方改动。
- 验证 worktree `autograph-quota-verify-20261104` 为 `--detach` 本地 worktree，**从未 push**
  （`git ls-remote --heads github` 无 `verify-develop` / 无同名分支）。
- **本轮（指挥官第 4 次尝试）新建的验证 worktree `autograph-quota-verify2`（detached @ `52de98d6`）已
  `git worktree remove --force` + `git worktree prune` 清理完毕**；上面的 `autograph-quota-verify-20261104`
  亦在本轮一并移除。最终 `git worktree list` 仅剩三个业务 worktree：

```
$ git worktree list
/Volumes/software/new-code/autograph.ai              52de98d6 [develop]
/Volumes/software/new-code/autograph-pricing         d5ac2c1a [feat/saas-pricing-p0]
/Volumes/software/new-code/autograph-quota-20261104  6df42ab0 [feat/quota-free-tier-20261104]
```

---

## 11. 第 4 次尝试：指挥官独立重跑复核（2026-11-04 19:0x CST）

前几次尝试的结论均由本卡自己产出，本节为**再次独立实跑**，不复用既有输出。

### 11.1 合并事实重验（`gh` API 原始返回）

```json
{"baseRefName":"develop","headRefName":"feat/quota-free-tier-20261104",
 "mergeCommit":{"oid":"52de98d68b058933ae45b0f8c6d9355547d8532e"},
 "mergedAt":"2026-11-04T10:41:42Z","state":"MERGED"}
```

本地 `develop` tip 与 `github/develop` tip 同为 `52de98d68b058933ae45b0f8c6d9355547d8532e` ⇒ 一致。

### 11.2 develop 上运行时口径重验（原始输出，主仓 venv 解释器）

```
$ env -u PYTHONPATH -u VIRTUAL_ENV ./backend/venv/bin/python -c "..."
pricing free by_plan = {"geo_score": 3, "website_audit": 1, "keyword_expand": 5, "ai_generation": 30, "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10}
runtime free limits = {"keyword_expand": 5, "ai_generation": 30, "content_optimize": 10, "geo_score": 3, "website_audit": 1, "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10, "keyword": 5}
self_check = True
paid tiers = {'pro': {'keyword_expand': -1, 'ai_generation': 1000, 'content_optimize': -1, 'geo_score': -1, 'website_audit': -1, 'citation_check': -1, 'geo_chat': -1, 'technical_seo': -1, 'eeat_analyze': -1, 'agent_chat': -1, 'keyword': 50}, 'agency': {...'ai_generation': 5000, ..., 'keyword': 200}, 'enterprise': {...'ai_generation': -1, ..., 'keyword': -1}}
```

⇒ 免费档 9 项新值在 `pricing.json` 与运行时 `QuotaEngine.PLAN_LIMITS['free']` **逐项一致**；
`run_quota_self_check() = True`；付费三档 `pro`/`agency`/`enterprise` 全为无限（`-1`）口径，未被本次改动影响。

### 11.3 pytest 重验（detached worktree @ `52de98d6`，主仓 venv 解释器 + `env -u PYTHONPATH -u VIRTUAL_ENV`）

配额相关 12 个文件：

```
$ ... -m pytest backend/tests/unit/test_qa1016_quota_refund.py ... backend/tests/test_pricing_service.py -q
======================= 185 passed, 2 warnings in 9.06s ========================
```

全量：

```
$ ... -m pytest backend/tests -q
====== 1357 passed, 34 skipped, 2 xfailed, 4 warnings in 69.54s (0:01:09) ======
```

⇒ 与 §4 的既有记录**逐位一致**，无新增失败。

### 11.4 `main` / `master` 未触碰重验（原始输出）

```
$ git ls-remote --heads github | sed 's#.*refs/heads/##'
develop
feat/quota-free-tier-20261104
fix/agent-audit-downgrade-noop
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

$ git rev-parse origin/master
03a816fdeefa6e060d103ed975da9401dfa0ae5f

$ git branch -r --contains 52de98d68b058933ae45b0f8c6d9355547d8532e
  github/develop          ← 仅此一个远端分支包含合并 commit

$ git merge-base --is-ancestor 52de98d6 origin/master && echo TOUCHED || echo "NOT contained (good)"
NOT contained (good)
```

⇒ 合并 commit **仅**存在于 `github/develop`；Gitee `origin/master` 未包含；GitHub 无 `main`/`master` 分支。

### 11.5 回执文件密钥扫描

```
$ grep -nEi '(api[_-]?key|token|password|secret|credential|postgres://|mysql://|redis://|Bearer )' \
    docs/handoff/from-lingxiao/quota-free-tier-merge-2026-11-04.md
NO secret-like strings found
```

⇒ 本回执未包含任何 API key / token / password / secret / credential / connection string。

### 11.6 本轮结论

合并事实、运行时口径、付费档不变、两套 pytest、`main`/`master` 未触碰、回执落盘与无密钥 ——
**六项全部重验通过**。本卡合并与核实工作**已全部完成**，无需再执行任何合并动作。
本轮**未改动任何业务代码 / 配额数值 / 引擎逻辑 / `.env*`**，**未推送任何分支**，仅清理了验证用 worktree。

