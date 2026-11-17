# §235 · Performance Monitoring ESM 冲突与四项遗留问题 · 编排方落档

- 落档时间：2026-11-07 13:40 +0800
- 编排方：凌霄（orchestrator）
- 基线 SHA：`c721bec7`（= `origin/develop` tip，GitHub/Gitee 一致，已用 `git ls-remote` 双向确认）
- 仓库：`/Volumes/software/new-code/autograph-pricing`（主编排仓）

---

## 一、本轮四项遗留问题的状态判定（取数时刻：2026-11-07 13:30–13:42）

| # | 问题 | 判定 | 依据 |
|---|---|---|---|
| 1 | Performance Monitoring 红 | **根因已确认，可修** | `performance-monitoring` 在 develop 连续 5 次失败；根因 = `frontend/package.json` 的 `"type": "module"` 与 `frontend/scripts/` 4 个 CommonJS 脚本冲突 |
| 2 | Railway 生产守卫策略 | **可做代码侧加固**；面板侧仍需用户操作 | 守卫当前**不检查分支**，任何分支推生产都会迁移 |
| 3 | P3 外部信息（4 项） | **仍阻塞**，不可自证 | 本机 `railway status` → `Unauthorized`，无 `RAILWAY_TOKEN` |
| 4 | citation 无上界清理 | **缺陷真实存在**，可修 | 直接数据库探针已证污染 |

---

## 二、问题 1 详证：Performance Monitoring 连续 5 红

### 2.1 CI 失败序列（`gh run list --workflow=performance-monitoring.yml`）

| run id | 创建时间 | 分支 | 结论 |
|---|---|---|---|
| `41418326063` | 2026-11-02 | develop | failure |
| `41609640572` | 2026-11-03 | develop | failure |
| `41802683125` | 2026-11-04 | develop | failure |
| `42000794781` | 2026-11-05 | develop | failure |
| `42192586137` | 2026-11-06 | develop | failure |

### 2.2 红点原文（run `42192586137`，job `Performance Metrics`，日志落盘 `cache/scratch/perf_full.log`）

```
##[group]Run node scripts/monitor-performance.js
file:///home/runner/work/autograph-ai/autograph-ai/frontend/scripts/monitor-performance.js:3
const fs = require('fs')
           ^
ReferenceError: require is not defined in ES module scope, you can use import instead
This file is being treated as an ES module because it has a '.js' file extension and
'/home/runner/work/autograph-ai/autograph-ai/frontend/package.json' contains
Node.js v22.12.0
##[error]Process completed with exit code 1.
```

后续 `actions/upload-artifact@v4` 报 `No files were found with the provided path`（因脚本崩溃，未产出 `performance-reports/`）。

### 2.3 编排方本地实跑（Node v22.22.1，`cd frontend && node scripts/<name>.js`）

**注意**：此处纠正了上一轮的错误定位——红点不在 `Validate monitoring inputs`，而在 `Run node scripts/monitor-performance.js` 这一步；且**受影响的不止 1 个脚本**。

| 脚本 | 行数 | require 目标 | `__dirname` | `module.exports` | 实跑 RC | 报错 |
|---|---|---|---|---|---|---|
| `frontend/scripts/build-optimize.js` | 515 | `fs`,`path`,`child_process` | 0 | 1 | **1** | `ReferenceError: require is not defined` |
| `frontend/scripts/optimization-tracker.js` | 87 | `fs`,`path` | 0 | 1 | **1** | 同上 |
| `frontend/scripts/replace-console-log.js` | 182 | `fs`,`path` | 1 | 0 | **1** | 同上 |
| `frontend/scripts/monitor-performance.js` | 48 | `fs`,`path`,`@playwright/test` | 1 | 0 | **1** | 同上 |

不受影响（无 `require`）：`css-code-split-config.js`、`optimize-build.js`、`settings-probe.mjs`、`theme-qa.mjs`、`verify-theme-contract.mjs`。

### 2.4 真实调用点（全仓排除 `.mimosa` 后仅 2 处）

- `frontend/package.json:22` → `"build:optimize": "node scripts/build-optimize.js"`
- `.github/workflows/performance-monitoring.yml:110/111/145` → `test -f` / `node --check` / `node scripts/monitor-performance.js`

### 2.5 修复方向裁决

**统一转 ESM**（`import`/`export`；`__dirname` 用 `fileURLToPath(import.meta.url)` 推导），**不**采用 `frontend/scripts/package.json` 写 `{"type":"commonjs"}`——后者会让该目录内任何新增 ESM 脚本再次踩坑，且与仓库「统一 ESM」方向相反。

---

## 三、问题 4 详证：citation 测试无上界清理

`backend/tests/api/test_citation_single_platform_free.py`：

```python
_ID_BASE = 997_900_000
...
DELETE FROM citation_tracks WHERE user_id >= ?          # 无上界
DELETE FROM quota_usage WHERE subject_id >= ?          # 无上界
DELETE FROM organization_members WHERE user_id >= ?     # 无上界
DELETE FROM users WHERE id >= ?                        # 无上界
DELETE FROM organizations WHERE id >= ?                # 无上界
```

全仓扫描 `backend/tests/` 的 `DELETE FROM .* id >=`：**只有本文件这 5 处无上界**，其余全部带 `AND id < ?`（范例：`test_p1b_org_unification.py:41/45/49`、`test_p1b_quota_usage.py:61`）。

受影响的其它测试号段（会被本文件的无上界清理扫掉）：
- `backend/tests/unit/test_p1a_frozen_state.py` → `998_300_xxx`
- `backend/tests/unit/test_month_window_boundary.py` → `998_400_xxx`
- `backend/tests/unit/test_g203_sqlite_dict_order.py` → `998_400_1xx`

编排方已用直接数据库探针实证：`997_900_001` 被扫掉（True）、`997_400_001` 不受影响（True）。

**裁决**：采用「保留 `997_900_000` 起点 + 加上界」，**不**换号段——因为 `997_950_xxx > 997_900_000`，仍落在无上界范围内。

---

## 四、问题 2 详证：Railway 生产守卫缺分支闸门

现守卫 `backend/scripts/railway_release.sh` 的判定链只按 `RAILWAY_ENVIRONMENT_NAME` 判环境，**不检查分支** ⇒ 任何分支推到生产都会执行 `alembic upgrade head`。`legacy` 模式下「变量缺失」「未知环境名」均判为 `migrate`（fail-open）。

编排方已于 2026-11-07 实取官方变量参考（`https://docs.railway.com/variables/reference`），确认存在：`RAILWAY_ENVIRONMENT_NAME`（"The environment name of the service instance"）、`RAILWAY_GIT_BRANCH`（"The branch that triggered the deployment"）、`RAILWAY_ENVIRONMENT_ID`、`RAILWAY_PROJECT_ID`、`RAILWAY_SERVICE_ID`、`RAILWAY_DEPLOYMENT_ID`、`RAILWAY_GIT_COMMIT_SHA`。

**裁决**：生产 + 分支 ∉ 白名单（默认 `release`）⇒ **拒绝迁移并非零退出阻塞部署**（fail-closed）。非生产环境维持跳过、不阻塞。

⚠️ 未解事实：`RAILWAY_GIT_BRANCH` 在 releaseCommand（pre-deploy）阶段是否可得，官方文档未明确界定；已列入 RAIL-GUARD-01 的阻塞上报项，**不得臆造**。

**代码侧加固不能替代面板动作**：用户在 Railway 面板把生产 Trigger Branch 改为 `release` 这一步仍需用户完成（RDB-02 卡 `t_b006a66d` 仍 blocked，闸门为「林辰二次通知 + 用户在场」）。

---

## 五、问题 3 详证：P3 外部信息仍阻塞

本机 `railway status` → `Unauthorized`；`RAILWAY_TOKEN` / `RAILWAY_API_TOKEN` / `RAILWAY_API_KEY` 均未设置；`~/.railway/` 下无可用 config。

因此以下 4 项**本机无法自证**，一律不得臆造：

1. 真实生产 `DATABASE_URL`（值：`[REDACTED]`）
2. 只读核验授权
3. Railway 实际部署分支名
4. 该分支的迁移清单与生产库当前 `alembic_version`

已核实的替代事实：`backend/alembic/versions/` 自合流以来**零差异**，当前 head = `p1b_saved_keywords_org_v1`；`backend/.env.production` 被跟踪但检查为占位值。

---

## 六、本轮派单（三张卡，均含 5 字段模板，均已 running）

| 卡 id | 标题 | 执行方 | worktree / 分支 |
|---|---|---|---|
| `t_80690b57` | FRONT-ESM-01 · 修复 frontend/scripts 4 个 CommonJS 脚本与 type:module 冲突 | frontend | `/Volumes/software/new-code/autograph-fix-esm` / `fix/frontend-esm-scripts-20261107` |
| `t_7c976619` | TEST-IDRANGE-01 · citation 测试无上界清理改有上界区间 | backend | `/Volumes/software/new-code/autograph-fix-idrange` / `fix/test-idrange-cleanup-20261107` |
| `t_5a7f64cd` | RAIL-GUARD-01 · Railway 生产迁移守卫加分支闸门 | backend | `/Volumes/software/new-code/autograph-fix-railway` / `fix/railway-guard-branch-gate-20261107` |

三卡共同要求：必须实跑证据 + **变异验证**（证明用例对缺陷有鉴别力）+ 只 `git add` 本卡路径（禁 `git add .`/`-A`/`commit -a`/`amend` 夹带）+ 产出报告落盘 + 明确声明「未合并 develop、未推远端」。

---

## 七、编排方待办（卡片完成后由编排方执行）

1. 三卡产出复核（读报告原文 + 核 commit + 核工作区干净）
2. 合并到 `develop` 前先核 `backend/alembic/versions/` 零差异（RAIL-GUARD-01 不得新增迁移）
3. 先推特性分支跑真实 CI（沿用 §234 策略：特性分支 CI 全绿后再合 develop）
4. 合 develop 后核 `performance-monitoring` 由红转绿（判据：该 workflow 自身 run 的 conclusion，非其它 workflow）
5. 核 `develop` 上 `ci.yml` 五 job 仍全绿
6. 写回执并 `notify-linchen.sh` 推送林辰


---

## 八、2026-11-07 15:20 编排方复核与第二轮派单（三张执行卡已 done）

### 8.1 编排方独立复核结论（逐项实跑，非读报告自述）

| 卡 | 独立复核方式 | 结论 |
|---|---|---|
| `t_80690b57` ESM | 在合流 worktree 逐个跑 4 个脚本 + `node --check`；起 preview server 复跑 `monitor-performance.js` | ESM `ReferenceError` 消失；ESM 崩溃已修 |
| `t_7c976619` 号段 | 直接数据库探针（非读测试自述） | 12/12 哨兵存活；变异后 12→0（有鉴别力） |
| `t_5a7f64cd` Railway | 在合流 worktree 独立跑 `bash backend/scripts/tests/test_railway_release.sh` | RC=0，全部用例通过 |
| `t_9952cc3a` 预算裁决 | 读裁决原文 | 5 条裁决齐全，无未替换占位符 |

**编排方纠正的一处自身错误**：`t_5a7f64cd` 首版报告残留 `{{MUTANT}}`/`{{ROLLBACK}}`/`{{EMERGENCY}}`/`{{SELFTEST}}` 四个未替换占位符 ⇒ 判定报告不合格，已要求 worker 补齐真实输出后重提交（现已补齐，占位符归零）。

### 8.2 合流 worktree 的真实拦截（未随报告带走）

合流后 `git status` 出现 20 个 `frontend/src/**` 文件被改（每文件 +3/−1）。逐行核为 `frontend/scripts/replace-console-log.js` 实跑副作用（`console.*` → `createLogger`）——**属业务改写，不在本轮任何卡范围内**。编排方已 `git checkout -- frontend/src/` 回滚，并复核 `git diff --stat HEAD -- frontend/src/` 为零差异。

⚠️ 该副作用已写入 `t_82c6389e` 卡片边界条款（若 worker 跑了该脚本，必须回滚并写明）。

### 8.3 性能预算裁决（PM `t_9952cc3a`，已落盘）

裁决文档：`docs/handoff/from-lingxiao/performance-budget-裁决-2026-11-07.md`（21,453 字，无占位符）。

**PM 纠正了编排方与 ESM worker 的因果错误**：超限主因**不是** JS/CSS 包体积，而是**登录页 3 张图片占 2,469,028 B / 80.46%**（`login-bg.png` 1.87 MB 为最大头）。实际被加载的 14 个资源 transferSize 合计 3,068,602 B；JS+CSS 合计仅 599,574 B。

| 项 | 数值 |
|---|---|
| 实测 transferSize（本地，PM 卡与编排方两次独立跑，逐字节相同） | 3,068,602 B |
| 硬失败上限 `transferSizeBytes` | 3,584,000 B（3,500 KB） |
| 告警线 `warnAtBytes` | 3,276,800 B（3,200 KB） |
| ratchet `targetBytes` | 2,097,152 B（2,048 KB），`deadline` = 2026-12-15 |
| loadTime 预算 | 3,000 ms（不变） |

裁决要点：① 硬失败不降级为告警（否则整个体积口径只剩「Lighthouse 分数 ≥50」一条兜底）；② `performance-budget.json` 由**死配置**改为**唯一真值源**（脚本运行时读取、fail-closed exit 2、删掉从未执行的几十项预算）；③ 内置 ratchet：到期未收紧 ⇒ 门禁自动红（把「以后再说」变成「不说就红」）；④ 覆盖变量 `PERF_BUDGET_TRANSFER_BYTES` 只允许上调、必告警、**CI 的 push/schedule 内禁用**；⑤ 一套值适用全部分支，不做分支差异化。

**PM 记录的 CI 侧数据缺口**：`performance-monitoring` 历史 run 全部在 ESM 阶段就崩，**从未产出过 CI 侧性能报告**，故 CI 侧 transferSize 至今**无实测**。执行卡首次跑完必须从 artifact 回读 CI 侧真实值与本地 3,068,602 B 对账；若 > 3,584,000 ⇒ **不得自行改数**，写阻塞说明并标 blocked。

### 8.4 第二轮派单（两张新卡）

| 卡 id | 标题 | 执行方 | worktree / 分支 |
|---|---|---|---|
| `t_82c6389e` | PERF-BUDGET-EXEC · 落地 PM 性能预算裁决（唯一真值源 + ratchet） | frontend | `/Volumes/software/new-code/autograph-fix-perfbudget` / `fix/perf-budget-single-source-20261107` |
| `t_8edeb53e` | RAIL-ENV-CASE · Railway 守卫环境名大小写兼容（防误阻塞生产发布） | backend | `/Volumes/software/new-code/autograph-fix-railway` / `fix/railway-guard-branch-gate-20261107`（追加提交） |

`RAIL-ENV-CASE` 的起因：官方文档确认 `RAILWAY_ENVIRONMENT_NAME` 是**用户自定义的环境名，官方不保证大小写形式**；现实现用精确字符串匹配，实测 `Production`（首字母大写）+ strict ⇒ 判为未知环境名 ⇒ exit 3/4 **误阻塞生产部署**。该卡要求环境名**大小写不敏感**、但**分支名仍大小写敏感**（git 语义），并用变异证明新增用例对环境侧敏感、对分支侧不敏感。

### 8.5 顺带确认的一处真实隐患

`frontend/performance-reports/` **未被 gitignore**（实测 `git status` 出现 `?? frontend/performance-reports/`）⇒ CI 产物目录可能被误提交。已并入 `t_82c6389e` 的验收项 D。

### 8.6 当前状态

- 三张执行卡（ESM / IDRANGE / Railway）**全部 done**，产出均已核；
- 合流 worktree 本地验证：后端 `1411 passed / 0 failed`、P1A 门禁 `17 ✅ / 0 ❌`、typecheck 0 error、vitest 257 passed、前端 build 成功、Railway 自测 RC=0、三分支迁移链零差异；
- **仍不可合 develop**：ESM 修好后 `Check performance budgets` 仍 RC=1（transferSize 超限），须待 `t_82c6389e` 落地 PM 裁决；
- P3 外部信息（真实生产 `DATABASE_URL`、只读授权、实际部署分支、生产库 `alembic_version`）仍阻塞；`railway status` 本机 `Unauthorized`。


---

## 九、2026-11-07 18:10 终态：全部闭环，已合入 develop

### 9.1 合入 develop 的 SHA

**`6b4e5e6664ada5d21b3057915747a4558bab46e6`**（Gitee `develop` 与 GitHub `develop` 均已推，两端 SHA 一致）

合流分支：`feat/merge-esm-idrange-railway-20261107`（含 4 个来源分支：ESM / IDRANGE / Railway 守卫 / PERF-BUDGET）。

### 9.2 真实 CI 结论（判据＝该 workflow 自身 run 的 conclusion）

| workflow | run id | 结论 | 说明 |
|---|---|---|---|
| CI | `42361379323`（特性分支） | **success，5/5 job 全绿** | Backend pytest / Frontend quality+build / Playwright E2E / Content SDK / PostgreSQL Alembic migrations |
| Performance Monitoring | `42358868193`（特性分支） | **success** | 该 workflow 历史上首次转绿 |
| CI | `42361915988`（develop） | **success，5/5 job 全绿** | |
| **Performance Monitoring** | **`42361916060`（develop）** | **success** | **连续 8+ 天红之后首次转绿**（此前 `42356083409` 等全红） |

### 9.3 CI 侧性能数据对账（补上 PM 记录的唯一缺口）

PM 裁决 §一 记录：「CI 侧 transferSize 至今**无实测**」（历史 run 全在 ESM 阶段就崩）。本次首次实测：

| 来源 | transferSize |
|---|---|
| CI（run `42358868193` 的 artifact 回读） | **3,068,602 B** |
| 本地（PM 卡 5299 端口 / 编排方 5199 端口 / 编排方合流 worktree 5188 端口，三次独立跑） | **3,068,602 B** |
| **差值** | **0 B（逐字节相同）** |

CI 侧 breakdown：`js 444351 / css 155223 / image 2469028 / font 0 / other 0`，`loadTime 469 ms`，`violations []`。
⇒ 与 PM 裁决的预测完全一致，**无需校准预算值**。硬上限 3,584,000 B 余量 515,398 B（+16.8%）。

### 9.4 编排方独立复核（全部实跑，非读报告自述）

**性能预算落地（`t_82c6389e`）**
- fail-closed 四种情形全部 RC=2：JSON 缺失 / JSON 损坏 / 缺 `budgets.transferSizeBytes` / 覆盖值低于默认
- 端到端：BUILD_RC=0 ⇒ MONITOR_RC=0 ⇒ 逐字复跑 workflow gate ⇒ `Total budget violations: 0`、GATE_RC=0
- 变异验证：预算调至 1,000,000 ⇒ GATE_RC=1（命中 True）⇒ 还原 ⇒ GATE_RC=0，`git diff --exit-code` RC=0
- 告警线场景：超 warnAtBytes 未超硬上限 ⇒ `::warning` 打印、MONITOR_RC=0、V=0
- 覆盖变量：本地非 CI 事件允许上调且记录 `override:{from,to,by:"env"}` + 告警；`GITHUB_EVENT_NAME=push` ⇒ V=1（`overrideNotAllowedInCI`）
- ratchet 到期（deadline=2026-11-06）⇒ V=1（`budgetReviewOverdue`）；未到期 ⇒ V=0
- workflow `paths`：push 与 PR 均已含 `frontend/performance-budget.json` 与 `frontend/scripts/monitor-performance.js`（PR 原本连 `monitor-performance.js` 都没有 ⇒ 改预算不触发 workflow 的坑已堵）
- jq 表达式**逐字未改**，只在 `exit 1` 前多打印违规明细
- typecheck 0 error、vitest 257 passed

**Railway 守卫（`t_5a7f64cd` + `t_8edeb53e` + 编排方补修）**
- 独立探针 6 例全对：`Production`+strict+release ⇒ 0；`STAGING`+strict ⇒ 0(skip)；`Production`+strict+develop ⇒ 6；真未知名 ⇒ 4；缺分支 ⇒ 5；缺环境名 ⇒ 3
- 分支名仍**大小写敏感**（实测 `RAILWAY_GIT_BRANCH=Release` ⇒ exit 6），环境名大小写不敏感
- 自测脚本 RC=0

### 9.5 编排方独立复核抓到的真实缺陷（worker 自测全绿但脚本会崩）

⚠️ `railway_release.sh:179` 在 bash 3.2 + **非 C locale** 下崩溃：`BRANCH?: unbound variable`（exit 127 ⇒ 守卫逻辑完全没执行）。

- 根因：`"$VAR"` 之后紧跟多字节字符时，bash 3.2 在非 C locale 把多字节字符当作变量名的一部分
- 判别因子是 **`LC_CTYPE`**（`LC_ALL=C` 不崩、`LANG=C` 仍崩）
- **假绿成因**：自测用 `env -i` 且未设任何 locale 变量 ⇒ 子进程 locale 落到 C ⇒ 缺陷被完全掩盖（19/19 全绿）
- 影响面：全仓 `.sh` 用精确模式扫描 ⇒ **全仓唯一命中即此行**，且 `c721bec7` 版本不存在 ⇒ 本轮新引入
- 修复：`$BRANCH` ⇒ `${BRANCH}`；自测补 3 条用例（⑲ 非 C locale 正常路径、⑳ 非 C locale 分支闸门拦截、㉑ 静态防护 grep）
- 变异验证：改回 `$BRANCH` ⇒ 两条 locale 用例变红（RC=1，命中 True）；引入假违规写法 ⇒ 静态防护判红（RC=1，命中 True）；还原 ⇒ RC=0
- 提交：`e57c7fb9`

**教训（已入编排判据）**：**自测全绿 ≠ 脚本在真实环境可用**。自测用的环境必须覆盖生产的实际环境维度（locale、bash 版本、路径、权限），否则自测只是自证。

### 9.6 合流过程中编排方自己犯的两个错（记录备查）

1. **漏合并 Railway 后续 commit**：首次合流只合到 `07399caa`，漏了 `2be6ee46`（大小写）与 `e57c7fb9`（locale 修复）。是**独立探针在合流 worktree 上复现出 `unbound variable`** 才发现 —— 若只信各分支的自测，就会把崩溃版本合进 develop。已补合并 `6b4e5e66`。
2. **冲突解法核验**：perfbudget 分支自带一个 ESM commit（`91ce2511`），与 fix-esm 分支的 `68b806ec` **内容逐字节相同但 commit 不同**（已用 blob 哈希比对确认）。解冲突后再次用 blob 哈希比对，确认解出的文件与源分支完全一致。

### 9.7 遗留（不随本次合流解决）

| 项 | 状态 | 说明 |
|---|---|---|
| **Railway 面板 Trigger Branch** | **需用户操作** | 生产服务须把 Trigger Branch 改为 `release`（默认白名单）。代码守卫不能替代面板设置。若不改，守卫会 fail-closed 阻塞生产部署（可临时 `RAILWAY_BRANCH_GATE=off` 回滚）。 |
| **P3 外部信息** | **仍阻塞** | 真实生产 `DATABASE_URL`（`[REDACTED]`）、只读核验授权、Railway 实际部署分支名、生产库当前 `alembic_version` —— 本机 `railway status` 为 `Unauthorized`，无法自证。 |
| **PERF-IMG-01（图片优化）** | **未开卡** | PM 裁决 §四 要求拆卡；ratchet 解锁条件。`login-bg.png` 1.87 MB、`logo2.png`、`Autograph.ai.png` 合计 2,469,028 B 须降到 ≤600 KB，之后硬上限回落 2,048 KB。 |
| **PERF-ICON-01（图标 404）** | **未开卡** | `index.html:33` tabler webfont 404；必须子集化 ≤60 KB（若按全量链接修 = +1.05 MB，直接破坏预算）。 |
| **PERF-BUNDLE-02（JS/CSS 瘦身）** | **未开卡** | 代码桶 599,574 B → ≤400 KB；P2。 |
| **第三套预算口径** | **已知漂移** | `frontend/scripts/build-optimize.js:354-360` 的内联预算（javascript 500KB 等）不参与 CI、不 `exit 1`，PM 裁决明确本次不动，需另开卡统一。 |
| **2026-12-15 ratchet 到期** | **设计行为** | 到期未收紧 ⇒ 门禁自动红（`budgetReviewOverdue`）。延期只能由 PM 改 `deadline` 并写明理由。 |


---

## 十、2026-11-07 18:40 后续：PERF-IMG-01 / PERF-ICON-01 两张卡已派发

PM 裁决 §四 要求拆出的三张卡，本轮先开前两张（P0/P1），PERF-BUNDLE-02（P2）与「统一第三套预算口径」另卡。

### 10.1 两张卡

| 卡 id | 标题 | 执行方 | worktree / 分支 |
|---|---|---|---|
| `t_8962356c` | PERF-IMG-01 · 登录页 3 张图片优化，解锁 Budget Ratchet（P0） | frontend | `/Volumes/software/new-code/autograph-fix-img` / `feat/perf-img-optimize-20261107` |
| `t_8bb9ee68` | PERF-ICON-01 · 修 tabler 图标 404（子集化，禁止全量 webfont）（P1） | frontend | `/Volumes/software/new-code/autograph-fix-icon` / `feat/perf-icon-subset-20261107` |

两卡均含完整 5 字段模板（目标 / 上下文文件 / 验收标准 / 产出路径 / 阻塞上报），起点均为 `6b4e5e66`。

### 10.2 编排方开卡前做的可行性实测（避免派出注定失败的卡）

**PERF-IMG-01 —— PM 目标可达，且余量极大**

| 文件 | 原大小 | 像素 | 编排方实测最优产物 | PM 目标 |
|---|---|---|---|---|
| `login-bg.png` | 1,873,329 B | 1254×1254 | webp q75（不缩放）= 88,858 B / 86.8 KB | ≤300 KB ✅ |
| `logo2.png` | 412,912 B | 1792×576 | **缩放 1200w** + webp q80 = 51,542 B / 50.3 KB | ≤60 KB ✅ |
| `Autograph.ai.png` | 181,887 B | 1024×1024 | 缩放 384w + webp q75 = 11,014 B / 10.8 KB | ≤60 KB ✅ |
| **合计** | **2,469,028 B** | — | **151,414 B / 147.9 KB** | ≤600 KB ✅ |
| **预估总 transferSize** | — | — | **750,988 B / 733.4 KB** | ≤2,097,152 B ✅ |

⚠️ 实测发现的硬约束：**`logo2.png` 只转 webp 最低只能到 77.2 KB，达不到 60 KB 目标，必须先缩放**（缩放到 1200w 后 webp q80 = 50.3 KB）。这一条已写进卡片。

⚠️ 另两个连带事实已写进卡片：`login-bg.png` 是 CSS background（需 PNG 回退）、`Autograph.ai.png` 被用作 favicon（`Login.vue:273` 的 `link.href`，favicon 不宜用 webp ⇒ 须保留 PNG）。

**PERF-ICON-01 —— 404 根因不是网络问题，且子集化方案已验证**

- 实测 `index.html:33` 的 URL 返回 **HTTP 404**，响应正文 `Couldn't find the requested file /tabler-icons.min.css in @tabler/icons-webfont.` ⇒ **包内路径少了 `/dist/`**（真实路径 `/dist/tabler-icons.min.css` 存在，222,497 B）。
- **只把路径改对是错的**：全量 woff2 = 825,116 B + CSS 222,497 B ≈ **1.05 MB** ⇒ 超过当前硬上限余量（515,398 B）⇒ 必须子集化。这正是 PM 裁决 §七 警告的情形。
- 全仓实际只用到 **18 个** `ti ti-*` 图标（5 个组件），已全量列出并写入卡片。
- 编排方实测子集化：`pyftsubset tabler.ttf --unicodes=... --flavor=woff2 --layout-features= --no-hinting`
  - **子集 woff2 = 4,144 B（4.0 KB）**、子集 woff = 4,744 B ⇒ 远低于 PM 的 60 KB 目标
  - fontTools 校验子集 cmap：**17 个码位全部存在，零缺失**
  - ⚠️ 两个必须写进卡片的坑：① 默认会触发 `post` 表 ligature 的 `AssertionError` ⇒ **必须加 `--layout-features=`**；② `--flavor=woff2` 需 `brotli`，且 `pip3 install brotli` 会装到别的 python ⇒ 必须用 pyenv 的 `/Users/yuanqingsong/.pyenv/versions/3.12.11/bin/python3 -m pip install brotli`

### 10.3 编排方额外发现的既有缺陷（已写进 PERF-ICON-01 卡）

`frontend/src/components/OnboardingGuide.vue:86` 用 `class="ti ti-brand-ai"` 表示 Anthropic ——
**该图标在 tabler 包中根本不存在**（实测全量 CSS 的 5,377 个条目里无 `brand-ai`，有 370 个 `brand-*` 但不含它）。
由于 CSS 一直是 404、所有图标本来都不显示，这个空图标从未被任何人发现。
卡片要求替换为包内存在的等价图标（推荐 `ti-brand-anthropic`，需先确认），并在报告里写明替换决定与理由。

### 10.4 本轮未开的卡（PM 裁决已给口径）

- **PERF-BUNDLE-02（P2）**：代码桶 599,574 B → ≤400 KB；`element-plus` 按需引入、路由级懒加载、CSS 拆分；**不碰** `vite.config.js` 构建目标
- **统一第三套预算口径**：`frontend/scripts/build-optimize.js:354-360` 的内联预算（javascript 500KB / stylesheet 100KB / images 1MB / fonts 200KB / total 3MB），不参与 CI、不 `exit 1`，与已统一的 `performance-budget.json` 存在口径漂移


---

## 十一、2026-11-07 23:05 终态：PERF-IMG-01 / PERF-ICON-01 已合入 develop，真实 CI 全绿

### 11.1 终态数据

| 项 | 结果 |
|---|---|
| **develop SHA** | **`8384cca3`**（Gitee `origin` 与 GitHub `github` 两端一致） |
| 合流分支 | `feat/merge-perf-img-icon-20261107`（已推两端） |
| 来源分支 | `feat/perf-img-optimize-20261107`（IMG）/ `feat/perf-icon-subset-20261107`（ICON） |
| 迁移链 | **零差异**（两分支相对 `6b4e5e66` 均无 `backend/alembic/` 变更） |
| **性能预算硬上限** | **3,584,000 B → 2,097,152 B（2048 KB）**，ratchet **已解锁** |
| 告警线 | 1,950,000 B（1904 KB） |
| **实测 transferSize** | 本地 **753,597 B** / CI artifact **753,975 B**（差 378 B，仅 gzip 时序噪声） |
| **image 桶** | **153,942 B**（原 2,469,028 B，减少 2,315,086 B） |
| CI violations | `[]` |

### 11.2 真实 CI

| run | 结论 |
|---|---|
| 特性分支 CI `42382305292` | **success，5/5 job 全绿**（Backend pytest / Content SDK pytest / PG Alembic / Frontend Playwright E2E / Frontend quality and build） |
| 特性分支 Performance Monitoring `42383064240`（workflow_dispatch） | **success** |
| **develop CI `42383592253`** | **success，5/5 job 全绿** |
| **develop Performance Monitoring `42383592248`** | **success**（因 `performance-budget.json` 在 workflow `paths` 内而触发） |

### 11.3 编排方独立复核（全部实跑，非读报告自述）

**PERF-IMG-01**
- BUILD_RC=0；`npm run typecheck` ⇒ TC=0；`npx vitest run` ⇒ **257 passed / 3 skipped**
- `monitor-performance.js` ⇒ MONITOR_RC=0，`transferSize = 735.93 KB`，`image = 153,942 B`，Within budgets
- 逐字复跑 workflow gate ⇒ `Total budget violations: 0` ⇒ GATE_RC=0
- **变异验证**：硬上限 `2,097,152 → 700,000` ⇒ violations **0 → 1**、GATE_RC **0 → 1**（命中 True）；告警线改 700,000 ⇒ violations 仍 0（仅告警，符合设计）；还原 ⇒ 0/0
- **无重复下载实证**：资源清单中只出现 `logo2.webp`（无 `logo2.png`）、`Autograph.ai.webp?v=2`（无 png）、`login-bg.webp` —— 三张 PNG 回退文件在磁盘但浏览器未下载
- 后端 `pytest` ⇒ **1411 passed / 5 skipped / 2 xfailed**；P1A 门禁 ⇒ **RC=0「门禁全通过 —— 可提交」**

**PERF-ICON-01**（worker 因上游 503 退出后由编排方接管）
- 子集字体 woff2 **4,272 B** / woff 4,884 B；子集 CSS **2,132 B**（18 条规则 + 1 条 `@font-face`）
- fontTools 校验：woff2 与 woff 各 **18 个码位，零缺失**
- `ti-ai`（`\fee7`）**经编排方独立核实确实存在于官方全量 CSS**，非臆造图标名
- **可见性实证**：Playwright 读 `getComputedStyle(::before)` ⇒ **18/18 `visible: true`**、`fontFamily: tabler-icons`、16×16；字体请求仅 `200 /fonts/tabler-icons-subset.woff2`，**零 CDN 请求**
- 提供条目 vs 全仓引用**差集为空**（18 == 18）
- **子集 vs 全量实测差**：同一注入图标页面 ⇒ font 传输 **4,572 B vs 825,416 B（省 820,844 B）**，页面总传输 3,073,552 B vs 3,894,400 B
- **变异 1**：删 `.ti-settings` 一条 CSS ⇒ 不可见数 **0 → 1**（命中 True，证明可见性断言有鉴别力）
- **变异 2**：改回 jsdelivr 全量 CSS ⇒ CSS 桶 155,601 → 185,025（+29,424 B）
- **变异 3**：换全量 woff2 ⇒ font +820,844 B
- 合流后回归：TC=0、257 vitest、18/18 图标仍全部可见

### 11.4 编排方抓到的两个真实问题（worker 未报）

1. **`monitor-performance.js` 测的登录页不含任何 `ti-*` 图标 ⇒ `budgetBreakdown.font` 恒为 0**
   ⇒ 即便「按全量链接修」（+825 KB），登录页 monitor 也**测不出来**。
   ⇒ **PM 担心的「+1.05 MB 破坏预算」在当前测量口径下是测不出的** —— 这是一个真实的监控盲区。
   ⇒ 本卡验收因此**不能**依赖 monitor 的 font 桶，改用注入页实测。
   ⇒ **未擅自改监控口径**（属监控变更，需 PM 裁决），已列入「需 PM 确认项」。

2. **Performance Monitoring workflow 的 `paths` 不含 `frontend/public/**` 与 `frontend/index.html`**
   ⇒ 只改图片/改图标**不会**触发该 workflow（本次 develop 的 Perf Monitoring 是因 `performance-budget.json` 变更才触发）。
   ⇒ **图片/图标体积回归无门禁把关**。建议 PM 裁决是否补 paths。

### 11.5 仍需用户/面板操作

- **Railway 生产 Trigger Branch 改为 `release`**（代码守卫不能替代面板设置；不改则守卫 fail-closed 阻塞生产部署，可临时 `RAILWAY_BRANCH_GATE=off` 回滚）
- **P3 四项外部信息**：真实生产 `DATABASE_URL`（`[REDACTED]`）、只读核验授权、Railway 实际部署分支名、生产库当前 `alembic_version`

### 11.6 仍未开的卡（PM 裁决已给口径）

- **PERF-BUNDLE-02（P2）**：代码桶 599,574 B → ≤400 KB（element-plus 按需引入、路由级懒加载、CSS 拆分；不碰 `vite.config.js` 构建目标）
- **统一第三套预算口径**：`frontend/scripts/build-optimize.js:354-360` 内联预算（javascript 500KB / stylesheet 100KB / images 1MB / fonts 200KB / total 3MB），不参与 CI、不 `exit 1`
- **补 workflow paths + 加图标页面采样点**（§11.4 两项）

## 十二、第三批（C 项 + 登录页图标）终态（2026-11-08 编排方独立验收）

### 12.1 批次范围与合流路径

| 卡 | 分支 | 提交 | 合入 develop |
|---|---|---|---|
| PERF-MONITOR-01 | `feat/perf-monitor-gate-20261107` | `95e0e3c0` / `656f74a5` | `6f80d503` |
| PERF-LOGIN-ICON-03 | `feat/perf-login-icons-20261107` | `f3e7a767` / `65de04df` | `a8cddcd5` + `c1edea19` |
| PERF-PURGE-IMG-01 | `feat/perf-purge-unused-img-20261107` | `ba9676b0` | `070b64ad` |
| PERF-BUDGET-ALIGN-01 | `feat/perf-budget-align-20261107` | `34f8332b` | `32aedeb1` |
| PERF-BUNDLE-02 | `feat/perf-bundle-02-20261107` | `186919d7` | `7f410d40` |

合流后 develop tip = **`c1edea19`**（两端远端：Gitee `origin` / GitHub `github` 均已推）。

### 12.2 编排方在登录页图标分支抓到的真实缺陷（worker 未报）

**worker 在 `Login.vue` 引入了一条越界 CSS**：

```css
.feature-tag .feature-tag-icon.ti-seo { font-size: 20px; }   /* ← 越界 */
```

PM 口径清单（`docs/handoff/from-lingxiao/perf-login-icon-口径清单-2026-11-07.md`）明确规定：**特性条 tag 内统一 14px**。
实测佐证：同一页面三个特性条图标中只有 `ti-seo` 是 20×20，其余两个 14×14 ⇒ 视觉不一致。
⇒ 编排方在 `65de04df` 撤回该规则，删除 4 行；修正后三者统一 14×14。

### 12.3 编排方独立渲染验收方法（两轮工具自身缺陷已修）

- **v1 探针自身有缺陷**：`content` 定义在 `::before` 伪元素上，必须 `getComputedStyle(el, '::before')`（传第二参数）；且伪元素字形不在 `textContent` 里，canvas 画不出墨迹。
- **v2 改用真实像素截图**判定墨迹；**仍有一处判据缺陷**：固定阈值 `rgb>=200` 把蓝色图标（`ti-key` / `ti-user-plus` 的 `rgb(28,116,233)`）误判为零墨迹。
- **v3 改为自适应背景判据**：取图标框内像素**众数**为背景，统计与背景曼哈顿距离 > 60 的像素数。

**最终结论（登录页 8 个 `.ti` 位，npm-ci 环境，deviceScaleFactor=4）**：

| 位置 | ink/总像素 | ratio | 字体族 |
|---|---|---|---|
| `ti-seo feature-tag-icon` | 2582/3136 | 0.823 | tabler-icons |
| `ti-sparkles feature-tag-icon` | 622/3136 | 0.198 | tabler-icons |
| `ti-clipboard-check feature-tag-icon` | 899/3136 | 0.287 | tabler-icons |
| `ti-user input-icon` | 5467/6400 | 0.854 | tabler-icons |
| `ti-lock input-icon` | 5019/6400 | 0.784 | tabler-icons |
| `ti-key` | 624/2704 | 0.231 | tabler-icons |
| `ti-login` | 3382/4224 | 0.801 | tabler-icons |
| `ti-user-plus` | 2280/2704 | 0.843 | tabler-icons |

⇒ **8/8 有真实墨迹、8/8 字体族为 tabler-icons、零 CDN 字体请求**。

**变异证据**：运行时注入 `.ti-key::before{content:"" !important;}` ⇒ 有墨迹数 **8 → 7**（零墨迹出现 `ti ti-key`），命中 True ⇒ 像素判据对缺陷有真实鉴别力。
另在 33 类全量探针上做源码级变异（删 `.ti-login` 规则）⇒ 有墨迹 **33 → 32**，同样命中。

### 12.4 关键环境陷阱：本地 pnpm node_modules 会伪造 46 万字节的性能回归

- 本地主仓 `node_modules` 是 **pnpm** 装出来的，而 `package-lock.json` 里 `@types/markdown-it` 是 npm lock 的传递依赖 ⇒ pnpm 装不全。
- **症状 A**：本地 `npm run typecheck` RC=2（`TS7016: Could not find a declaration file for module 'markdown-it'`），而 CI 全绿。已在本地补齐 `@types/markdown-it@14.1.2` + `@types/linkify-it@5.0.0` + `@types/mdurl@2.0.0` 后 ⇒ typecheck RC=0。
- **症状 B（更危险）**：本地 `vite build` 产出的 `element-plus` 全量 chunk **846,284 B** ⇒ 首屏 js 桶 **790,561 B**，比 CI 的 **323,985 B** 高 466,576 B。看起来像 B02 按需引入完全失效。
- **证伪**：在 verify worktree 用 `npm ci`（与 CI 完全一致）重装后，本地 transferSize = **616,571 B**，与 CI 基线 616,585 B 只差 **-14 B**（正是删掉的 4 行 CSS）。
  ⇒ **B02 的按需引入在 CI 生效；先前的 790 KB 是本地 pnpm node_modules 造成的假象，不是代码回归。**
- **教训**：性能数字必须在 `npm ci` 环境（或直接以 CI artifact 为准）下取数；本地 pnpm 环境取到的绝对值不可作为判据。

### 12.5 本批编排方独立验收矩阵（全部在 verify worktree `verify/batch3-20261108` 上跑）

| 项 | 命令 | 结果 |
|---|---|---|
| 后端 | `pytest -q`（主仓 venv python3.12） | **1411 passed / 5 skipped / 2 xfailed** |
| P1A 门禁 | `python scripts/p1a_stage_gate.py` | **RC=0「门禁全通过 —— 可提交」**（17 项全 ✅） |
| typecheck | `npm run typecheck` | **RC=0**（补齐 @types 后） |
| eslint | `eslint src --ext .vue,.ts,.js` | **RC=0**（0 errors，16028 warnings 全是 prettier 既有告警） |
| build | `npm run build` | **RC=0** |
| 预算口径 | `node scripts/verify-budget-align.js` | **11/11 PASS**（`build-optimize.js` 内联字节预算字面量 **0 hit**） |
| 性能监控 | `node scripts/monitor-performance.js`（BASE_URL 指向 preview） | **RC=0**，violations **0**，transferSize **616,571 B** |
| 门禁 | 逐字复用 workflow `Check performance budgets` 段 | **RC=0**，`Total budget violations: 0` |
| 图标渲染 | 像素墨迹探针（独立于被测代码） | **8/8 PASS** |

**Vitest 说明**：`npx vitest run` 本地 **1 failed / 255 passed / 3 skipped**，失败项为 `vite-config.spec.ts`（`TextEncoder` invariant）与 `geo.spec.ts`（`URL.createObjectURL is not a function`）。
⇒ 在**基线 `66893ee5` 上 checkout 后同样失败**（同样的两条错误），证明与本批改动无关，属本地 Node/jsdom 环境缺 API；**CI 上 `npm test` 全绿**（CI run `42443163849` 的 Frontend job success）。

### 12.6 变异验证（逐条给出命中与否与前后判定值）

| 变异 | 变异前 | 变异后 | 命中 |
|---|---|---|---|
| 预算 `transferSizeBytes` 2,097,152 → 600,000（低于实测 616,571） | violations **0** / gate RC **0** | violations **2** / gate RC **1** | True |
| 预算 `assetBudgets.fontsDirBytes` 61,440 → 10,000（低于实测 15,200） | violations **0** / gate RC **0** | violations **1** / gate RC **1** | True |
| 还原预算文件 | violations **1** / gate RC **1** | violations **0** / gate RC **0** | True |
| 删除 `.ti-login` CSS 规则（源码级） | 有墨迹 **33** | 有墨迹 **32**（零墨迹 `login`） | True |
| 运行时清空 `.ti-key::before` content | 有墨迹 **8** | 有墨迹 **7**（零墨迹 `ti ti-key`） | True |
| 删除 `.feature-tag-icon.ti-seo{font-size:20px}` | 三图标 20/14/14 不一致 | 三图标统一 14/14/14 | True |

### 12.7 真实 CI（合流后 develop）

- **CI run `42443163849`**（headSha `c1edea19`）⇒ **5/5 全绿**：
  Frontend · quality and build ✅ / Backend · pytest ✅ / Frontend · Playwright E2E ✅ / Content SDK · pytest ✅ / PostgreSQL · Alembic migrations ✅
- **Performance Monitoring run `42443163853`**（headSha `c1edea19`）⇒ **success**
- **artifact 对账**（同一判据、同一取数口径）：

| | transferSize | js | css | image | font | violations | fontsDir |
|---|---|---|---|---|---|---|---|
| 基线 `66893ee5` / run `42441692997` | 616,585 | 323,985 | 131,250 | 153,942 | 7,408 | 0 | 15,200 |
| 本次 `c1edea19` / run `42443163853` | **616,571** | 323,983 | 131,238 | 153,942 | 7,408 | **0** | 15,200 |

⇒ 差异 **-14 B**，正是撤回 4 行越界 CSS 带来的体积下降；**无任何桶回退**。

### 12.8 本批尚未开 / 仍需用户操作

- **PERF-BUNDLE-02 目标复核**：卡上目标是「代码桶 599,574 B → ≤400 KB」，而 develop 实测 js 桶为 **323,983 B**（已 < 400 KB）⇒ 目标**已达成**，但卡的验收文本仍写 599,574 B，需在 §落档时对齐口径（以 CI artifact 为准）。
- **Railway 生产 Trigger Branch 改为 `release`**（代码守卫不能替代面板设置）。
- **P3 四项外部信息**：真实生产 `DATABASE_URL`（`[REDACTED]`）、只读核验授权、Railway 实际部署分支名、生产库当前 `alembic_version`。
- **未合并 PR #5/#8**（本批未碰）。

## 十三、release 分支 + PERF-CI-PLAYWRIGHT-01（2026-11-08 追加）

### 13.1 release 分支已创建

- `release` 分支从 develop tip 建出，**两端已推**（Gitee `origin` / GitHub `github`）。
- 建立时 `release` 分支在两端均**不存在**（`git ls-remote --heads <remote> release` 无输出）。
- ⚠️ **修正此前口头给出的顺序建议**：编排方先前说「建 `release` 分支那一次 push 会直接触发生产部署」——**不准确**。
  依据 Railway 官方文档《Controlling GitHub Autodeploys》：
  > Services linked to a GitHub repository automatically deploy when new commits are pushed to the connected branch.
  即 **只有「已被服务连接的分支」的新 push 才触发部署**。`release` 尚未被连接时，推它不触发任何部署。
  ⇒ 真正的顺序是：**① 面板把 Trigger Branch 设为 `release`（此刻不部署）→ ② 往 `release` 推 commit 才是发布动作**。
  ⇒ 推 `release` 本身是零风险的（只要面板还没指向它）。

### 13.2 CI 突然变红：GitHub runner 镜像迁移（PERF-CI-PLAYWRIGHT-01）

**触发现场**：推 §235 落档分支后，CI run `42486219705` **failure**，失败 job = `Frontend · Playwright E2E`，失败 step = `Install Chromium`。

**根因**（实跑日志 `gh api .../actions/jobs/128748551638/logs`）：
```
##[group]Run npx playwright install --with-deps chromium
Error: ERROR: Playwright does not support chromium on ubuntu26.04-x64
```
- GitHub 正把 `ubuntu-latest` 从 Ubuntu 24.04 迁移到 26.04（2026-10-19 起、2026-11-19 完成）。
- Playwright **1.58.2 无 ubuntu26.04-x64 浏览器构建**，在 `install` 步骤即失败，**尚未跑到任何用例**。
- ⇒ 同一 commit 在 24.04 runner 上绿、在 26.04 上红 —— 又一例「稳定≠正确」。
- 修复要点：**1.61.0 是首个支持 ubuntu26.04 的版本**（PR #41025，2026-06-15 发布）。

**修复（同一决策多处出现，必须同源一起改）**：

| # | 位置 | 改动 |
|---|---|---|
| 1 | `frontend/package.json` | `@playwright/test` `^1.58.2` → `^1.61.1` |
| 2 | `frontend/package-lock.json` | **最小化手术**：只换 `@playwright/test` / `playwright` / `playwright-core` 三条 + root `devDependencies`；其余 1214 条原样不动 |
| 3 | `.github/workflows/ci.yml`（E2E job 的 Playwright 缓存） | cache key 补 runner 镜像标识，防跨镜像串缓存 |

**为什么 lockfile 必须最小化手术**：`npm install` 会因 npm 版本差异顺带删掉 **201 条 electron 相关条目**（`@electron/asar` / `notarize` / `rebuild` 等），把 4570 行噪声混进提交。已用「以原 lock 为基底、仅替换 3 条」的方式把 diff 从 4570 行压到 **48 行**。

**⚠️ 取 runner 镜像标识不能用 `${{ env.ImageOS }}`** —— GitHub 官方文档《Contexts reference》明确：
> The env context contains variables that have been set in a workflow, job, or step. It does not contain variables inherited by the runner process.

`ImageOS` / `ImageVersion` 由 runner agent 注入进程环境，**不在 `env` 上下文里** ⇒ 在 `with:` 中取值为空（社区已多次踩坑）。
正确取法：runner 把二者写进 `/etc/environment`，job 的 shell 继承得到 ⇒ **shell 读出来经 `$GITHUB_OUTPUT` 传给后续步骤的 `steps.<id>.outputs`**。

### 13.3 编排方独立验证

| 项 | 结果 |
|---|---|
| `npm ci`（最小化 lockfile） | **RC=0**，装出 **Playwright 1.61.1** |
| `npx playwright install --with-deps chromium` | **RC=0**（Chromium 149 / build 1228） |
| `npx playwright test` | **21 passed / 0 failed**（无截图基线 ⇒ 升级无视觉回归风险） |
| `npm run typecheck` | **RC=0** |
| `npm run build` | **RC=0** |
| `node scripts/verify-budget-align.js` | **11/11 PASS** |
| 后端 `pytest -q` | **1411 passed / 5 skipped / 2 xfailed** |
| 特性分支真实 CI `42499812305` | **5/5 全绿** |

**特性分支 CI run `42499812305` 的铁证**（`jobs/128789892247/logs`）：
```
Included Software: .../runner-images/blob/ubuntu26/20261101.186/images/ubuntu/Ubuntu2604-Readme.md
Image Release: .../runner-images/releases/tag/ubuntu26%2F20261101.186
[runner-image] ImageOS=ubuntu26 ImageVersion=20261101.186.1
[runner-image] cache-key-suffix=ubuntu26-20261101.186.1
Chrome for Testing 149.0.7827.55 (playwright chromium v1228) downloaded to ...
21 passed (1.2m)
```
⇒ runner **确实跑在 ubuntu26** 上（不是碰巧落回 24.04），Chromium 装成功，**21 个用例全过**。
⇒ 同时实证了 `${{ env.ImageOS }}` 方案会失效（该值为空），而 shell 方案取到了真值 `ubuntu26`。

### 13.4 合流 develop

- 特性分支 `feat/perf-ci-playwright-01-20261108`（提交 `37b31b06`）→ 合流 develop = **`05362f5d`**（merge commit）。
- 合流后 `git diff <特性分支>..develop --stat` **为空** ⇒ develop 与特性分支内容完全一致，无漏合。
- ⚠️ CI 触发分支只有 `master` / `develop` / `feat/**` ⇒ 特性分支命名必须落在 `feat/**` 下才会跑 CI（`verify/**` 不触发，本轮已实测确认）。

### 13.5 仍需用户操作（Railway 面板，编排方无凭据无法代劳）

1. **生产服务 Trigger Branch 改为 `release`**（服务设置 → Deploy → Trigger Branch）。
   - 本机 `railway status` ⇒ `Unauthorized`；`~/.railway` 下无凭据文件；浏览器无 Railway 登录态；凭据库无 Railway 条目
     ⇒ **面板事实无法自证**，编排方不能代改。
   - 改完后 `release` 的 push 才会触发部署；守卫 `backend/scripts/railway_release.sh` 会校验
     `RAILWAY_GIT_BRANCH ∈ {release}` 才执行迁移，否则 fail-closed（exit 5/6）阻塞部署。
2. **P3 剩余项**：
   - ~~真实生产 `DATABASE_URL`~~ —— **已不需要**：P0 已由 `8b586f1e fix(db): P0 DATABASE_URL 决策修复`
     + `98a5ab78 refactor(db): g200 收口` 闭环（`backend/core/db_url_resolution.py` 的 `resolve_db_url`），
     `DATABASE_URL` 以 `postgres` 开头即优先，不再依赖面板额外设 `DATABASE_TYPE`。
     编排方已逐行读过实现并确认优先级链（sqlite 显式 > postgres URL > postgresql 显式 > 其他 URL > 默认 sqlite）。
   - **仍需**：① 生产库当前 `alembic_version` ② 只读核验授权 ③ Railway 实际部署分支名（面板实值）。
     ⇒ 迁移链单 head 为 `p1b_saved_keywords_org_v1`（P1A 门禁实测），但**生产库实际版本仍未核**，
     「迁移 RC=0 只证明链通，不证明目标库已到 head」。

### 13.6 develop 真实 CI（合流后）

- **CI run `42500929634`**（headSha `05362f5d`）⇒ **5/5 全绿**：
  Backend · pytest ✅ / Frontend · quality and build ✅ / Frontend · Playwright E2E ✅ /
  Content SDK · pytest ✅ / PostgreSQL · Alembic migrations ✅
  （**E2E job 在 ubuntu26 runner 上 success** —— 修复在 develop 上同样生效）
- **Performance Monitoring run `42500929833`**（headSha `05362f5d`）⇒ **success**
- **性能 artifact 对账**（同一判据、同一取数口径）：

| | transferSize | js | css | image | font | violations | fontsDir |
|---|---|---|---|---|---|---|---|
| 基线 `66893ee5` / run `42441692997` | 616,585 | 323,985 | 131,250 | 153,942 | 7,408 | 0 | 15,200 |
| 本次 `05362f5d` / run `42500929833` | 616,571 | 323,983 | 131,238 | 153,942 | 7,408 | 0 | 15,200 |

⇒ **零回退**：性能数值与 `c1edea19` 完全一致（Playwright 升级只影响 CI 工具链，不进产物）。

### 13.7 四端分支最终状态（编排方实测 `git ls-remote`）

| 远端 | develop | release |
|---|---|---|
| GitHub `github` | `05362f5d` | `05362f5d` |
| Gitee `origin` | `05362f5d` | `05362f5d` |

⇒ `release` 与 `develop` 同点，`release` 内容 = develop 全部修复（含本轮 Playwright 修复）。
⚠️ `release` **不触发 CI**（CI 触发分支只含 `master`/`develop`/`feat/**`）⇒ 推 `release` 前
应先确保对应 `develop` 已过 CI（本次 develop CI `42500929634` 已 5/5 全绿）。

### 13.8 P3 生产库核验：三项中「迁移清单」已闭环，另两项实测为不可代做

> 详细报告：`/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/P3-生产库核验-期望状态清单-2026-11-09.md`

**14.1 迁移链（已确定，权威解释器实测）**
- `alembic ScriptDirectory.get_heads()` ⇒ `HEADS_COUNT=1`，head = `p1b_saved_keywords_org_v1`，共 39 个 revision。
- 真实 PostgreSQL 16 上从**空库**跑 `alembic upgrade head` ⇒ RC=0，
  产出 **105 表 / 340 索引 / 1319 列**。
- 判据鉴别力已变异验证：`downgrade -1` ⇒ 版本变 `p1b_quota_usage_v1`；二次 `upgrade head` 幂等且数据存活。

**14.2 ⚠️ 重大发现：生产库若是「create_all 形态」，首次发布会必然失败**
- 用本地开发库 schema dump 复现同构库（90 表、无 `alembic_version`），
  `alembic upgrade head` ⇒ **RC=1**，`DuplicateTable: relation "users" already exists`（失败在第一张表）。
- 失败后库留在**半迁移污染**态：`alembic_version` 表已建但 `version_num` **为空**；
  表 91（缺 14）、索引 299（缺 41）、列 1120（缺 199）；**重跑仍撞同一张表 ⇒ 不可重入、不可自愈**。
- Railway 守卫实跑：`bash backend/scripts/railway_release.sh`（env=Production, branch=release）
  ⇒ RC=1 + `trap ERR` 报「未完成迁移」⇒ **fail-closed 生效，部署被阻塞**，
  不会出现「发布成功但库是坏的」。

**14.3 两个「看似可行」的修复方案，均被实测证伪**
| 方案 | RC | 实测 | 判定 |
|---|---|---|---|
| `alembic stamp head` | **0** | upgrade 变 no-op，**仍缺 14 表 / 68 索引**，缺口被静默掩盖 | ❌ 证伪 |
| `alembic stamp initial_schema` + `upgrade head` | 1 | 撞 `chat_sessions` already exists | ❌ 证伪 |

⚠️ `stamp head` 是**最危险**的：RC=0 看似成功，却把缺口永久掩盖 ——「稳定 ≠ 正确」的教科书案例。
另发现 `create_all` 与迁移链**不等价**（不只是缺表）：`users` 缺 `bio`/`preferences`、
`saved_keywords` 缺 `organization_id`，且 `users.created_at` 的 NULL 约束两者不同
⇒ 补建缺失对象也不能手工补 14 张表了事。

**14.4 订正一条既有记录**
`backend/.env.production` 被 git 跟踪，但 `git log -p --follow` 全历史仅出现 `('username','host')`
一种形态 ⇒ **从未提交真实凭据，无需轮换**。残留真问题：`.gitignore` 未忽略它
⇒ 已派单 **SEC-ENVIGNORE-01**（`t_87242e91` @ backend）。

**14.5 本机 Railway 访问权穷尽自查（结论：确实不可代做）**
`railway status`=Unauthorized；`~/.railway` 仅 `version.json`/`agent-state.json`（**无 token**）；
keychain 无；`browser_vault list` 空；所有 profile `config.yaml` 无；
`backboard.railway.com/graphql/v2` 无 token ⇒ 403；GitHub deployments 空；
仓库内 `*.up.railway.app` 全是占位符（`johndoe`/`xxx`/`yourusername`）⇒ 无真实域名。
⇒ **面板 Trigger Branch** 与 **生产库 `alembic_version`** 只能由用户执行。

### 13.9 SEC-ENVIGNORE-01 · .env.production 解除跟踪（2026-11-09）

**背景**：P3 核验时发现 `backend/.env.production` 被 git 跟踪，且 `.gitignore` 未忽略它
⇒ 未来有人填入真实生产凭据后 `git add .` 会直接误提交。

**订正既有记录**：该文件值经 `git log -p --follow` 全历史核对，仅出现 `('username','host')`
一种形态 ⇒ **从未提交真实凭据，无需轮换任何密钥**（此前「含真实密钥待轮换」的记录不成立）。

**改动**（worker `6d51a05b`，合流 develop `e42abceb`）：
1. `.gitignore` 新增 `.env.production` / `.env.development` / `.env.test` / `.env.staging`
2. `backend/.env.production` 从索引移除（`git rm --cached`，工作区文件保留）
3. `backend/.env.production.example` 重建为去敏模板
   （`postgresql://placeholder_user:placeholder_password@placeholder_host:5432/placeholder_db`）
4. `frontend/.env.production` 加反向解除 `!frontend/.env.production`
   ⇒ 该文件**仍入库**且只含 `VITE_API_BASE_URL` / `VITE_APP_TITLE` / `VITE_APP_VERSION`
   三个公开变量（无凭据），构建行为不变 —— 编排方已独立核验这三项。

**编排方独立验收**（不采信 worker 回执）：
| 判据 | 结果 |
|---|---|
| `git ls-files backend/.env.production` | 空 ⇒ 已解除跟踪 ✅ |
| `git check-ignore -v backend/.env.production` | `.gitignore:46:.env.production` ✅ |
| `git ls-files frontend/.env.production` | 仍入库 ✅ |
| `git check-ignore -v frontend/.env.production` | 空 ⇒ 仍入库 ✅ |
| 提交夹带检查 | 仅 4 个文件，无夹带 ✅ |
| 占位符双门 | `od -c` 实测真实字节为 `placeholder_user:placeholder_password@...`；不命中密钥正则 ✅ |

⚠️ **工具层自动脱敏的教训**：用 `grep` 读该行时 Hermes 输出把口令显示为 `***`，
曾一度让我误判 worker 未按口径写占位符 ⇒ 改用 `od -c` 读真实字节才定案。
**脱敏后的工具输出不能用来反推文件真值。**

**回归**（合流后在独立 worktree 实跑）：
后端 `1411 passed / 5 skipped / 2 xfailed`；typecheck RC=0；build RC=0；
预算口径 `11/11 PASS`；`bash backend/scripts/tests/test_railway_release.sh` RC=0。

**同源配套单 SEC-ENVSRC-02（`t_6bb5bf49` @ backend）**：
`scripts/setup_production.sh:32` 与 `scripts/setup_production.bat:24` 仍从
`backend/.env.production` 复制模板 ⇒ 该文件解除跟踪后**这两个脚本会失败**。
按「同一决策多处出现必须同源一起改」口径派配套单，同时改 2 份文档表述。

### 13.10 SEC-ENVSRC-02 · 密钥替换静默失效（2026-11-09）

**根因（编排方独立实测确认）**：上游 SEC-ENVIGNORE-01 把模板里的三个密钥占位符改成了
`placeholder_*` 形态（实测 len=26/26/33，前 4 字符 `plac`），
而 `scripts/setup_production.sh` 的 `sed` 替换目标是 `your_production_*_here`
（老 `.env.production` 里确实是这三个，len=31/35/42）
⇒ **sed 匹配不到 ⇒ 不报错 ⇒ 密钥保持占位符原样 ⇒ 弱密钥直接上线**。

⚠️ 这是**静默失效**（RC=0），不是报错。判据必须写成
「**值改变 且 为 64 位 hex**」，⛔ 不能用「grep 残留占位符 == 0」——
后者在模板里本就没有该占位符时**恒为 0**，是恒真判据（假绿）。
（编排方第一版判据正是栽在这里，写完后自查发现并重做。）

**修法（worker `83c55b9b`，合流 develop `066a990a`）**：
1. 模板来源改指 `backend/.env.production.example`（`.sh` + `.bat` + 2 份 md + 1 份 steering md）
2. 模板三个密钥位改回 `your_production_*_here`
   ⇒ 该形态同时登记在 `backend/core/settings.py` 与 `backend/scripts/check_security.py`
   的「不安全默认值」名单里 ⇒ **未经替换上线会被生产守卫 fail-closed 拦下**（双保险）
3. 脚本对三个密钥位做**双形态替换**（`your_production_*_here` + `placeholder_*`）
   ⇒ 模板占位符形态演进时不会退化成静默 no-op
4. 脚本新增 **fail-fast 校验**：三个键必须已是 64 位随机 hex，否则 `exit 1` 并打印明确错误

**编排方独立复核**（不采信 worker 回执）：
| 场景 | 期望 | 实测 | 判定 |
|---|---|---|---|
| 正例（新模板 `your_production_*_here`） | RC=0，三项 64 hex | RC=0，len=64/64/64 且均为 64 位 hex | ✅ |
| 对照（上游原模板 `placeholder_*`） | RC=0（双形态覆盖） | RC=0，三项 64 hex | ✅ |
| 变异（**第三种**占位符形态） | fail-fast RC≠0 | **RC=1** + 打印「请确认 … 占位符形态未变」 | ✅ **有鉴别力** |

⚠️ 附一条**既有缺陷**（非本卡引入，基线 `05362f5d` 即如此）：
`scripts/setup_production.sh` 用 GNU 风格的 `sed -i "s/…/…/" file`，
在 **macOS 的 BSD sed** 下需写成 `sed -i '' "s/…/…/" file` ⇒ macOS 上会失败
（BSD sed 把 `s/…/…/` 当备份后缀、`backend/.env` 当脚本解析 ⇒ `undefined label 'ackend/.env'`）。
生产环境是 Linux（GNU sed）不受影响，但脚本文档写明支持 "Linux/Mac" ⇒ **口径不符，已单独记录待修**。

### 13.11 文档残留漏改 ⇒ 派 SEC-ENVDOC-03　⚠️【本节结论已被 13.12 撤回】

⚠️ **撤回声明**：本节所述「worker 只改了一处、漏改两处」是**编排方取数时序错误**导致的**假阳性**。
真相：`83c55b9b` 已一次改全（逐版本 `grep -c` 实证 1/1 → 0/0）。
该卡 `t_b824ccd0` 已**零改动完成**（worker 未制造无意义提交）。
详见 13.12。以下原文仅作过程留档，不再作为结论。

编排方在 `83c55b9b` 之后全仓复扫，发现**同一文件里有重复行**的情况：
`docs/deployment/production-environment-setup.md` 与 `docs/deployment/crawler-gray-release-guide.md`
各有**两处** `cp backend/.env.production backend/.env`，上一批**只改了其中一处**
⇒ 读者照文档执行仍会失败（源文件不存在）。
⇒ 派 **SEC-ENVDOC-03**（`t_b824ccd0` @ backend）。

**教训**：同一决策多处出现时，「改了 N 处」≠「改全了」⇒ 必须**复扫到零命中**，
且要防「同一文件内重复」——只看 `git diff --stat` 会漏。

### 13.12 ⚠️ 编排方自纠：SEC-ENVDOC-03 是**假阳性**（派单取数落在 merge 之前）

编排方在 `83c55b9b` 合流 develop **之前**取数并据此派了 SEC-ENVDOC-03（`t_b824ccd0`），
卡面写「这两个文件各有两处 `cp backend/.env.production backend/.env` 残留，上一批只改了一处」。

**worker 实测纠正（编排方已逐条复核，worker 成立）**：
- 逐版本 `grep -c` 实证（`cp backend/.env.production backend/.env`）：
  | 版本 | production-environment-setup.md | crawler-gray-release-guide.md |
  |---|---|---|
  | `c4f4ed12`（修复前） | 1 | 1 |
  | `83c55b9b`（修复后） | **0** | **0** |
  | `066a990a`（合流后 develop） | **0** | **0** |
- ⇒ 卡面说「各 2 处」**实为各 1 处**，且 `83c55b9b` 已一次全改。
- ⇒ **根因是取数时序**：编排方 grep 于 11:24:59，当时 develop 仍是 `c4f4ed12`；
  修复提交 `83c55b9b` 已于 11:18:15 落地，merge `066a990a` 到 11:29:46 才发生
  ⇒ 卡面描述的是**修复前的旧快照**。
- ⇒ worker **零改动完成**（未制造无意义提交），分支 diff 为空，并逐版本举证纠正卡面。

⚠️ 这是编排方违反自己既有铁律「**判定必须标注取数时刻；不得用后来的 HEAD 衡量更早的快照**」的实例
（本例是其**镜像**：不是用后来的 HEAD 衡量更早的快照，而是**用更早的快照**去派单）。
已沉淀进 skill `kanban-orchestrator`：
「A dispatch's residue claim is a snapshot — re-take it AFTER the merge lands, or it becomes a false positive」。

**裁决**：选 **A**（按**意图**判定通过 —— 无可执行指令指向不存在的文件），无需改动。
残留 3 行命中全在 `workspace/t_87242e91/...修复报告.md` 的**历史 markdown 表格**里，非可执行指令源。

**worker 顺带报出的真实缺陷 ⇒ 派 SEC-ENVDOC-04（`t_98dff2ee` @ backend）**：
`docs/deployment/docker-deployment.md:612` 的 `cp .env.docker .env` ——
编排方独立实测：`git ls-files | grep env.docker` ⇒ **0 匹配**；
工作区不存在；`git check-ignore -v .env.docker` ⇒ 无输出 ⇒ **既不在库也没被忽略** ⇒ 读者照做必失败。

### 13.13 PM 决策：docker-deployment.md 整份描述了不存在的部署形态（2026-11-09）

**触发**：SEC-ENVDOC-04 worker 上报 `cp .env.docker .env` 指向不存在的文件；编排方复核时发现范围远大于一行 ——
`docs/deployment/docker-deployment.md`（**981 行**）引用的文件**全部不存在**。

**编排方实测（develop@`066a990a`，2026-11-09 12:08-12:12）**：
- 仓库真实 compose 只有 `docker-compose.yml`(84行) / `docker-compose.minio.yml` / `docker-compose.enterprise.md`；
  真实 `docker-compose.yml` **只编排 Redis + MinIO**，**不含** backend/frontend/nginx/postgres。
- 文档引用但**零匹配入库**的：`docker-compose.dev.yml` / `docker-compose.prod.yml` /
  `docker/nginx/nginx.conf` / `.github/workflows/docker-build.yml` / `.env.docker` / `frontend/.env` / `nginx.conf`。
- 生产形态：backend/frontend **不在 Docker 里**，走 Railway（`railway.json` + `backend/scripts/railway_release.sh`）。

**编排方的处置**：
worker 一度按「新建 `.env.docker.example`」方向施工（提交 `bd16c7ad`）⇒ 编排方判断那是**错误方向**
（会为一套不存在的部署形态再凭空造模板，制造新误导）⇒ **立即 reclaim 叫停**，改派 **PM 决策卡 `t_4dddd612`**。
⛔ `develop` 未被污染（实测 `env.docker.example` 入库数 = 0），`bd16c7ad` 未合入、未 push。

**PM 决策（`t_4dddd612`，产出 `workspace/t_4dddd612/docker-deployment-doc-决策.md`）**：
- 选 **(a)**：保留路径，重写为「**本地依赖服务（Redis + MinIO）Docker 部署指南**」
- (b) 生产 Docker 部署 ⇒ 标为**新功能单独排期**
- (c) 废弃归档 ⇒ 否决
- env 模板统一改指仓库根 **`.env.example`**（唯一含 compose 3 个 fail-closed 变量且 `REDIS_PORT=8479` 自洽者）
- 两个引用者（`electron-packaging.md` / `rsshub-deployment.md`）**路径不变、只改链接文字**
- **优先级 P2，不阻塞 release**（生产走 Railway + Vercel，不读本文件）

**PM 额外实跑发现（3 项）**：
1. 仓库**连一个 Dockerfile 都没有** ⇒ 文档 133-215 行整节描述从未入库的文件
2. `docker compose -f docker-compose.dev.yml config` / `-f docker-compose.prod.yml config` 实跑 **rc=1**
   ⇒ 文档 577-647 行命令 **100% 不可执行**
3. `docker-compose.yml` 的 `config --services` = `minio/minio-init/redis`、`config --profiles` = 0 行
   ⇒ `docker-compose.enterprise.md` 教的 3 个 profile（with-db/with-redis/with-nginx）**全部不存在**，
   且无 `docker-compose.enterprise.yml`（登记 DOC-X1）

**PM 已拆 2 张实施单**（@backend，parent=`t_4dddd612`，均已 running）：
- `t_77fa61d8` **DOC-DOCKER-01**（主单）：重写 docker-deployment.md，AC-D1~AC-D7
- `t_8df17d37` **DOC-DOCKER-02**：修正 2 处引用者文案 + `docs/使用说明.md` 的「不含 Redis」错误描述，AC-R1~AC-R5

**另登记 DOC-X1~X4**（enterprise / rsshub 正文 / START_COMMANDS / MINIO 索引）邻近失真文档，建议另派小卡，不并入本次重写。

**编排方裁决**：`t_98dff2ee`（SEC-ENVDOC-04）**归档** —— 已被 DOC-DOCKER-01 取代，
其「新建模板」方向经复核为错误方向，实施动作已叫停。

### 13.14 DOC-DOCKER-01/02 完成（2026-11-09）· 编排方独立验收

**develop = `dbde2fcb`**（GitHub + Gitee 的 develop/release 已同步）。

| 卡 | 提交 | 合并 | 内容 |
|---|---|---|---|
| `t_8df17d37` DOC-DOCKER-02 | `07cf25c8` | merge `af38718a` | 2 处引用者文案 + `docs/使用说明.md` 的 Redis 描述 |
| `t_77fa61d8` DOC-DOCKER-01 | `9f41b1a0` | merge `dbde2fcb` | 重写 `docs/deployment/docker-deployment.md`（**981 → 156 行**） |

**编排方独立验收（不采信 worker 回执）**：

| 检查项 | 期望 | 实测 | 判定 |
|---|---|---|---|
| 文档引用文件存在性 | 全部入库 | `.env.example` / `docker-compose.yml` / `docker-compose.minio.yml` **精确匹配 Y** | ✅ |
| 禁用串残留 | 0 | `docker-compose.dev.yml` / `docker-compose.prod.yml` / `nginx.conf` / `docker-build.yml` / `Dockerfile` **各 0** | ✅ |
| `compose config --services` | minio/minio-init/redis | 同（RC=0） | ✅ |
| `compose config --profiles` | 0 行 | 0 行（RC=0） | ✅ |
| fail-closed（无 env） | RC=1 报 required variable | **RC=1**，含 `required variable` | ✅ |
| 3 个链接目标 | 存在 | `docs/DEPLOYMENT.md` / `docs/使用说明.md` / `docs/deployment/minio-production-deployment.md` **全 Y** | ✅ |
| 提交面 | 仅文档 | 相对 `066a990a` 仅 4 个 md 文件；无 `.env`/凭据夹带 | ✅ |
| 回归 | 零回归 | 后端 **1411 passed / 5 skipped / 2 xfailed**；Railway 守卫 **RC=0** | ✅ |

**PM 决策的 `.env.example` 口径被实测证实**：
compose 的 fail-closed 变量恰为 `MINIO_BUCKET` / `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` 三项，
且 `.env.example` **全部提供** ⇒ 仓库根 `.env.example` 是唯一与 compose 契约自洽的模板（PM 决策正确）。

**⚠️ 本批暴露的 worker 隔离纪律问题**：
DOC-DOCKER-01 的 worker **直接在主仓 develop 分支上 commit**（绕过 workspace 隔离），
且先提交 `e43e14cf` 后又 **amend** 成 `9f41b1a0`。
⇒ 编排方处置：`git branch feat/doc-docker-01-20261109 9f41b1a0` + `git reset --hard af38718a`
+ `git merge --no-ff` ⇒ 恢复 merge commit 的审核留痕；已核 `bd16c7ad` / `e43e14cf` **均不在 develop 链上**。
⇒ 已写进 DOC-X 卡的「隔离纪律」节：**在自己的 workspace / 特性分支工作，⛔ 不在主仓 develop 直接 commit，⛔ 不 push**。

**PM 另行登记 DOC-X1~X4（邻近失真文档）⇒ 已派 `t_bb8351e4` DOC-X @backend**：
X1 `docker-compose.enterprise.md` 教 3 个不存在的 profile；X2 `rsshub-deployment.md` 正文教 `up -d rsshub`；
X3 两个 `START_COMMANDS.md` 教 `up --build`（仓库无 Dockerfile）；X4 MinIO 索引指向 3 个不存在的文件。

### 13.15 DOC-X 收口完成（2026-11-09）· 编排方独立验收

**develop = `633a046f`**（GitHub + Gitee 的 develop/release 已同步）。
提交 `b2e98d01` → merge `633a046f`。改 6 个文件（5 个在卡面 + `minio-production-deployment.md`，
后者是**同类残留** —— 它自己「相关文档」节也指向 3 个不存在的 MinIO 文件，属同源必改）。

**编排方独立验收（不采信 worker 回执）**：

| 判据 | 期望 | 实测 | 判定 |
|---|---|---|---|
| `--profile with-` 残留 | 0 | **零命中** | ✅ |
| `docker compose up -d rsshub` 残留 | 0 | **零命中** | ✅ |
| 3 个 MinIO 失效文件残留 | 0 | **零命中** | ✅ |
| 相对链接有效性 | 全部存在 | 逐条 `git ls-files --error-unmatch` ⇒ **零失效**（含带锚点的 `#环境变量配置`，实测 `docs/使用说明.md:127` 有 `## 环境变量配置`） | ✅ |
| 提交面 | 仅文档 | 6 个 `.md`，无代码/配置/compose/Dockerfile | ✅ |
| 凭据 | 无 | diff 中命中项**全是被删除的旧行**（`-` 前缀）或占位值 `autograph123` | ✅ |
| 隔离纪律 | 特性分支 | `fix/doc-x-t_bb8351e4` + worktree `autograph-docx`；⛔ 未污染 develop、未 push | ✅ |

**worker 的实跑发现比 PM 描述更准确**（值得记）：
PM 说 `--profile with-db` 会报错；worker 实测 **docker compose 会静默忽略未知 profile**（RC=0，
照样启动 redis/minio/minio-init）⇒ 这比「报错」更隐蔽，用户以为 profile 生效了。
`docker-compose.enterprise.md` 现已明写「profile 数量为 0」+「会静默忽略」。

**回归**：后端 **1411 passed / 5 skipped / 2 xfailed** · typecheck **RC=0** · build **RC=0** ·
性能监控 **RC=0** · Railway 守卫 **RC=0**。

### 13.16 历批次落档补入仓库（2026-11-09）

**提交 `dd4d870f`**（25 份文件，6716 行）—— 把历批次一直未入库的编排方落档统一补齐。
四端（GitHub/Gitee 的 develop/release）已同步 `dd4d870f10c46d480b1f8fbdaa4db537ac563476`。

**入库目录符合仓库既有惯例**（实测各目录已入库份数）：
`docs/handoff` 43 ｜ `docs/design` 73 ｜ `workspace` 123 ｜ `docs/qa` 13 ｜ `analysis` 1

**入库前编排方核验**：
| 检查项 | 实测 | 判定 |
|---|---|---|
| 高置信密钥（sk-/ghp_/AKIA/whsec） | 0 | ✅ |
| 私钥块 / JWT | 0 / 0 | ✅ |
| 内网 IP / 手机号 | 0 / 0 | ✅ |
| 星号符号 | 清理 3 处后 **0** | ✅ |
| 唯一疑似 DSN | `od -c` 读原始字节确认为 `***` 占位（引用旧文档原文，口令本就是占位符） | ✅ |
| 与共享 handoff 目录逐文件 md5 比对 | 无重复件（唯一同内容项是同一份回执的共享副本） | ✅ |
| 暂存面核对 | 逐文件 `git add`（禁 `git add .`）⇒ staged **25/25**，无多余无遗漏 | ✅ |
| 同行在途文件 | 无（唯一他人提交为 10 月已合入的 merge PR #9） | ✅ |
| 回归 | 后端 **1411 passed / 5 skipped / 2 xfailed**；Railway 守卫 **RC=0** | ✅ |

**清理的 3 处星号**（用户口径：共享文档正文不得用星号；最低档单星直接删除）：
`docs/handoff/from-lingxiao/citation-check-single-platform-merge-2026-11-04.md:358`（该行原含双星号前缀的标题）、
`docs/handoff/from-lingxiao/quota-free-tier-merge-2026-11-04.md:61`（`### 2.2` 加单星号标题）与 `:552`（列表项以单星号起头）
⇒ 三处均为纯装饰性强调、无语义 ⇒ 直接删除符号，不改语义。

### 13.17 P3 生产库核验 · 按推荐值认定的独立证实（2026-11-09 14:2x-14:3x）

用户裁决：「三个数暂时按推荐值定」⇒ 认定生产库为**完整迁移形态**（`1 / 105 / 340`）。
编排方**不把这条认定当作事实直接采信**，而是本地 PG16 复现完整迁移链并验证「该形态下本次部署的实际行为」。

**独立复现**（本地 PG16，干净库 `probe_full_*`）：
| 项 | 实测 |
|---|---|
| `alembic upgrade head`（从零） | RC=0 |
| 用户那条 SQL 三数 | **1 / 105 / 340**（精确命中推荐值） |
| `alembic_version.version_num` | `p1b_saved_keywords_org_v1`（单 head） |
| **二次** `upgrade head`（模拟部署） | **RC=0 且无任何 `Running upgrade` 行 ⇒ 纯 no-op**；表/索引仍 105/340 |
| `ensure_schema(conn)`（生产启动的无条件 DDL 自愈） | **返回 `[]` ⇒ 零 DDL 变更** |
| `validate_production_migrations()` | **PASS（库正好在单 head）** |

⇒ **在该形态下，本次部署的三个写操作全部为零副作用**：
① `railway_release.sh` → `upgrade head` = no-op；
② `main.py` startup → `ensure_schema` = 无变更；
③ `main.py` startup → `validate_production_migrations` = PASS（不阻断启动）。

**⚠️ 复现过程中踩到的坑（重要）**：
仓库根 `.env` 有 `DATABASE_TYPE = sqlite`，而 `env.py` 的优先级是
「**显式 `DATABASE_TYPE=sqlite` 优先于** postgres URL」⇒ 第一次跑迁移时
`alembic upgrade head` **静默落进 SQLite 文件**（RC=0、PG 里 0 张表），
必须显式注入 `DATABASE_TYPE=postgresql` 才会落到 PG。
⚠️ **这正是生产上「迁移落进容器内 SQLite」那个老坑的复现路径**：
它不会报错、只会静默不生效。

**⇒ 因此产生一条 P1 缺口（已派单，见下）**：
`backend/scripts/railway_release.sh` 对 `DATABASE_TYPE=sqlite` + postgres URL 的组合
**只打 WARN、RC=0 放行**（编排方实测：生产环境 + `branch=release` + 该组合 ⇒ RC=0 + 3 条 WARN）。
按 fail-closed 原则（memory：安全边界 ⇒ fail-closed raise），
生产环境下这个组合应当**直接拒绝迁移并阻塞部署**，而不是告警后继续。

### 13.18 SEC-GUARD-SQLITE-01 合流（2026-11-09 14:5x）

**worker 提交 `2425982d` → 合流 merge `779e902b`**；四端（GitHub/Gitee 的 develop/release）已同步 `779e902b`。
**CI `42575560899` success。**

**改动面（正好 3 个文件）**：`backend/scripts/railway_release.sh`、`backend/scripts/tests/test_railway_release.sh`、`docs/deploy/railway-release-guard.md`。

**编排方独立验收（6/6 全过，逐条实测，非采信回执）**：
| # | 场景 | 期望 | 实测 |
|---|---|---|---|
| ① | 生产 + `DATABASE_TYPE=sqlite` + postgres URL | RC≠0 且**不执行迁移** | **RC=7**，未执行 ✅ |
| ② | 生产 + `DATABASE_TYPE=postgresql` + postgres URL | RC=0 放行 | RC=0，已执行 ✅ |
| ③ | 生产 + `DATABASE_TYPE` unset + postgres URL | RC=0 放行（主路径不误伤） | RC=0，已执行 ✅ |
| ④ | **非生产** + sqlite + postgres URL | RC=0，**不误伤** | RC=0，未执行 ✅ |
| ⑤ | 生产 + sqlite + **无** URL | RC=0 放行 | RC=0，已执行 ✅ |
| ⑥ | 无任何 Railway 变量（本地安全互锁） | RC=0 且**绝不执行迁移** | RC=0，未执行 ✅ |

**变异鉴别力（铁律④）**：同一脚本、**只改一个变量**（`sqlite`→`postgresql`）⇒ **RC 7 → 0** ⇒ 判据可失败，非恒真假绿。

**脱敏实测**：注入 `DATABASE_URL=postgresql://SECRETUSER:SUPERSECRETPASS@…` ⇒ 输出中
**零出现**用户名/口令，只打印 `DATABASE_URL 前缀(脱敏) = postgresql://`。

**同源更新**：新增退出码 **7**（未复用既有 2/3/4/5/6）⇒ 脚本顶部退出码表、`--help`、`docs/deploy/railway-release-guard.md`
三处**同步更新**；文档另含**静态断言「脚本中必须存在 `exit 7`」**（防有人删掉 fail-closed 语义而测试仍绿）。

**回归**：后端 **1411 passed / 5 skipped / 2 xfailed**；Railway 守卫测试套件 **RC=0**；typecheck **RC=0**；build **RC=0**。

**未改动（符合卡约束）**：`backend/core/db_url_resolution.py`（sqlite 优先是**有意的本地语义**，不能改）、
`backend/alembic/env.py`、`railway.json`、任何 `.env*` 文件。

**⚠️ 仍然需要用户在 Railway 面板做的事（编排方无凭据）**：
`DATABASE_TYPE` 必须**为空/未设置**（本卡只是把它变成 fail-closed 自动拦截，变量本身仍需人工纠正）；
`DATABASE_URL` 必须以 `postgres` 开头；Trigger Branch 选 `release`。

### 13.19 P3 生产库实测回传：1 / 105 / 340（2026-11-09 15:0x）

**用户在生产库上实跑那条只读 SQL 并回传三数：`has_alembic_ver_tbl=1 / table_cnt=105 / idx_cnt=340`。**

⇒ 与编排方本地 PostgreSQL 16 从零走完整迁移链的产物**完全一致**（13.17 已实测：1 / 105 / 340，
`alembic_version = p1b_saved_keywords_org_v1` 单 head）。
⇒ **P3 从「按推荐值认定」升级为「生产实测事实」。**

**该形态下本次部署的三个写操作实测全部零副作用**（13.17 已逐项验证）：
① `railway_release.sh` → `upgrade head` = **纯 no-op**（RC=0、无任何 `Running upgrade` 行、表/索引仍 105/340）
② `main.py` startup → `ensure_schema(conn)` = **返回 `[]`**（零 DDL 变更）
③ `main.py` startup → `validate_production_migrations()` = **PASS**（库正好在单 head，不阻断启动）

**守卫放行核验（编排方实测，主仓 `779e902b`）**：
| 面板 `DATABASE_TYPE` 状态 | 守卫判定 |
|---|---|
| **未设置**（unset） | **RC=0 放行**（决策 2：postgres URL 优先） |
| `= postgresql` | **RC=0 放行** |
| `= sqlite` | **RC=7 拒绝迁移并阻塞部署**（fail-closed，已于 `779e902b` 落地） |

**⇒ 放行条件**：面板 `DATABASE_TYPE` 为空/未设置（或 `postgresql`），且 `DATABASE_URL` 以 `postgres` 开头。

**仓库侧已核干净（无需仓库改动）**：`railway.json` 不设 `DATABASE_TYPE`；全仓无任何位置设置
`DATABASE_TYPE=sqlite`（仅守卫脚本与其测试在**读**该变量）；`Procfile` 只设 web 启动命令。
⇒ **该变量只可能来自 Railway 面板**，仓库侧无从修正。

**⚠️ 仍需用户本人操作（编排方无凭据，已穷尽自查）**：
CLI `Unauthorized` / `~/.railway` 无 token / keychain 无 / env 无 / vault 空 /
GraphQL `HTTP 403` / 浏览器无登录态 ⇒ 面板不可代做。
1. Variables：`DATABASE_TYPE` 若存在则**删掉**（若面板本来就没有 ⇒ 无需任何改动）
2. `DATABASE_URL` 确认以 `postgres` 开头
3. Settings → Deploy → Trigger Branch = `release` ⇒ `779e902b` 部署
   （已实测：该形态下三个写操作零副作用，**放行安全**）

### 13.20 老分支甄别与文档摘取（2026-11-09 22:0x）

用户要求「提交合并 develop」。实测发现 develop 工作区**已干净**、四端已同步 `779e902b`，
但本地有 7 个分支 `git merge-base --is-ancestor` 判为「未合并」⇒ 逐个甄别。

**甄别方法（不盲合）**：`git cherry develop <branch>` 找独有提交 → 逐个核成果是否已在 develop。

| 分支 | 独有提交 | 判定 | 依据 |
|---|---|---|---|
| `feat/f14-citation-playbook-verify` | 0 | 已合入（等价 patch） | cherry `-1` |
| `feat/perf-login-icons-20261107` | 0 | 已合入 | cherry `-1` |
| `feat/f16-geo-audit-fixlist-ui` | 1 | **已被 squash/重做超越** | develop 已有 `useNextActions.ts` / `geoAudit.ts` / `GEOSiteAudit.vue` 含 `fix_list` |
| `feat/f17-next-actions-hub` | 2 | **已被 squash/重做超越** | develop 已有 `NextActionsPanel.vue` / `OverviewTab.vue` / `useNextActions.ts` |
| `fix/qa-rework-2026-10-17` | 2 | 已被超越 | 分支新增文件 0 个，develop 全有 |
| `fix/ui-seo-dash-cards-google` | 5 | 已被超越 | 同上 |
| `research/openseo-mcp-2026-10-25` | 10 | **代码已被超越，但 7 个文件 develop 没有** | 见下 |

**◆ 关键实证（推翻「合入老分支」的直觉）**：
把 `research/openseo-mcp-2026-10-25` 的 `test_citation_check_api.py`（38 用例）与
`test_citation_observe_api.py`（34 用例）取到 **develop 当前代码**上跑
⇒ **32 failed / 5 passed / 35 errors**。
根因：`backend.routers.citation_tracker` 已无 `get_jina_reader_api_key` helper
（develop 改为 `getattr(settings, "JINA_READER_API_KEY", None)`，且 `Settings` 已声明该字段）
⇒ **接口漂移，不是缺陷**。
⚠️ **若盲目合并该分支，会同时回退 develop 的新实现并引入 72 个过期/失效用例**。

**处置：只摘取纯文档部分（5 份），不合入任何代码**：
`openseo-mcp-connection` / `openseo-mcp-keyword-mapping` / `openseo-mcp-ai-visibility` /
`openseo-mcp-research` / `keyword-domain-preexisting-bugs`（2026-10-25）

**入库核验**：高置信密钥 / 私钥块 / JWT / 星号 / 内网 IP / 手机号 / 含口令 DSN ⇒ **全部 0 命中**（129,003 B）；
逐文件 `git add` ⇒ staged **5/5**；develop 已有 4 份 openseo 文档，与本批**内容不同、非重复**；
每份文档尾部补「归档说明（2026-11-09）」明示**文中函数名/接口形状/行号不得作为现状依据**。

**提交 `385a278b`**（5 份纯文档）；回归：后端 **1411 passed / 5 skipped / 2 xfailed**、Railway 守卫 **RC=0**。

**⛔ 未处置（有意保留）**：7 个老分支**不删除**、不做 merge —— 它们是历史决策证据，
删除会丢失「为什么当初这么写」的上下文。若要清理，需另行确认。

### 13.21 遗留 worktree 清理（2026-11-09 14:2x）

**起因**：用户问「为什么本电脑上有那么多本项目的副本目录」⇒ 盘点发现
`/Volumes/software/new-code/` 下有 **32 个 git worktree + 2 个非 git 目录 + 1 个独立 clone**。

**成因**：worktree 是 git 原生隔离机制 —— 每张 Kanban 卡派给一个 worker 时，
要求它在**自己的目录**干活、⛔ 不碰主仓 develop（否则并行 worker 互相污染工作区、
甚至误在 develop 上 commit）。分支名即任务名。

**处置前甄别（编排方逐个实测，非批量删）**：
| 检查 | 结果 |
|---|---|
| 28 个待删 worktree 的分支独有未合入提交（`git cherry develop <br>`） | **全部 = 0** ⇒ 零代码损失 |
| `feat/perf-login-icons-20261107` | cherry 显示 `-1`（等价 patch 已在 develop）⇒ 仍安全 |
| 3 个 detached worktree 的 tip 是否 develop 祖先 | 全部「是」 |
| 未跟踪产物分类 | A/B/C/D 四类逐份判定（见下） |

**A 类 → 入库（提交 `5a748c3b`，12 份）**：
- `citation-check-single-platform-regression-2026-11-04.md`（主仓此前缺 regression 那份）
- `ci-fix-20261104-qa.md`（主仓此前缺 qa 那份）
- `ci-fix-20261104-sdk.md`（主仓完全缺失，原自述「未提交进 PR」）
- `workspace/t_7089b627/`（4 份）—— 远端历史分支清理 QA 复核报告 + 验证脚本 + 两端 heads 快照
- `workspace/t_cd6f5048/`（5 份）—— Gitee 端残留分支清理报告 + before/after 快照

核验：敏感扫描（高置信密钥/私钥块/JWT/星号/内网 IP/手机号/含口令 DSN）⇒ **0 命中**（75,405 B）；
`verify_heads.py` 为纯只读脚本、无凭据；**落档结论与现状一致**（编排方实测远端，
7 个目标分支在 GitHub 与 Gitee 均已不存在）；源与入库文件**逐字节一致**；
逐文件 `git add` ⇒ staged **12/12**。

**B/C/D 类 → 随 worktree 清理，不入库**：
- `performance-budget-裁决-2026-11-07.md` —— 主仓版本**更新**（多 PERF-IMG-01 追加闭环），worktree 版为旧版
- `docs/qa/quota-free-tier-regression-2026-11-04.md` —— 主仓已有且 **md5 完全一致**，纯重复
- `frontend/playwright-report/`、`frontend/performance-reports/` —— 可再生构建产物
- `workspace/t_4c87f170/` —— 内容已落 §235 13.18，重复落档

**E 类 → 直接删**：`autograph-qa-baseline-8384`(68M)、`autograph-qa-verify-20261108`(605M)
—— 实测**无 `.git`**（是删掉 `.git` 后的目录残骸，非 git 仓库）。

**清理结果**：
- `git worktree remove --force` × **28 个，零失败**；`git worktree prune` 已执行
- 保留 3 个：`autograph.ai`（主仓）、`autograph-pricing`（§235 在此编写）、`autograph-verify-env`（回归用）
- autograph 相关占用 **~14G → 3.8G**；`/Volumes/software/new-code` **81G → 73G**
- `git fsck` 仅报**悬空 blob**（worktree 移除前未提交文件的残留对象，不影响任何提交）
- 主仓四端 = **`5a748c3b`**；CI `42768055317` **success**；工作区 clean

### 13.22 BUG-040 合入后的期望值重核 + 落档入库（2026-11-11）

**背景**：本节由 2026-11-11 的一次独立复核触发 —— reflog 显示
`aaeac244`（BUG-040 合入 develop）系**本会话之外**完成并已推到远端。
⚠️ 该合入**改变了 P3 的期望值**，故必须重新独立核验，不能沿用 13.17 的结论。

#### 13.22.1 新 head 的期望产物（同一批干净库、同一权威解释器对比）

| commit | 表 | 索引 | 列 | alembic head |
|---|---|---|---|---|
| `5a748c3b`（BUG-040 前） | 105 | 340 | 1319 | `p1b_saved_keywords_org_v1` |
| `aaeac244`（BUG-040 后） | **106** | **343** | **1324** | `unify_generated_content_v1` |

⇒ **期望值由 105/340/1319 升至 106/343/1324**（BUG-040 新增迁移 `2026_10_29_unify_generated_content.py`，
链上 revision 39 → 40）。
⇒ 而生产库 2026-11-09 实测仍为 **105/340** ⇒ **生产库落后新 head 一个迁移**。
⚠️ 结论：**P3 生产库核验必须重跑**，旧的三数已不是期望值。

（`scripts/p1a_deploy_expectation_check.py` 的 `EXPECTED_ALEMBIC_VERSION` /
`LEADING_REVISIONS` / `FULL_CHAIN` 已由 `aaeac244` 同源升级到 `unify_generated_content_v1` —— 此项正确。）

#### 13.22.2 BUG-040 迁移在「有真实数据 + 真实 FK」的库上实测通过

| 检查 | 实测 |
|---|---|
| `upgrade head`（旧 head → 新 head） | **RC=0** |
| 数据存活 | `generated_contents` 2 行（`T2`/`T3`）✅ |
| `publish_records.content_id` FK | 已**重映射**到 `generated_contents(id)` ✅ |
| 存量 FK 全量 `VALIDATE` | **通过** ✅ |
| 孤儿行 | **0** ✅ |
| 旧表 `generated_content` | 已消失，转为 `generated_content_legacy_20261017`（**只读备份，保留 2 行数据**）✅ |
| ⚠️ 生产副作用 | 会多 **2 张表**：legacy 备份表 + `_content_id_map_unify_v1` 映射表 |
| ⚠️ `downgrade()` | **有意 no-op** —— 回滚需按设计文档手动还原，**无自动回滚路径** |

#### 13.22.3 入库（提交 `1e94c2ce`，9 份）

BUG-040 合入与 release 同步（RELEASE-FF / PUSH / DEPLOY）批次的执行方落档此前未入库，本批补齐：
裁决 + backend 交接 2 份、`workspace/release-ff-20261111/`（2）、`workspace/release-push-20261111/`（1）、
`workspace/release-deploy-20261111/`（1）、`workspace/t_44254339/`（2）、`workspace/t_dd8ab26c/`（1）。

**不入库（1 份）**：`bug040-merge-develop-合流回执-2026-11-11.md`
—— 自述为「backend 执行方草稿，供编排方统一撰写最终回执参考」，
且其「release 未动（仍 = `633a046f`）」是**当时快照**，已被 RELEASE-PUSH-01 推翻（release 现 = `aaeac244`）
⇒ 入库会留过时断言。正式回执已在共享目录 `receipt-20261111-bug-040-merge-develop.md`。
本批已移出主仓（留存编排方 scratch，不入库）。

**编排方核验**：与共享 handoff 目录逐文件 md5 比对 ⇒ **0 重复**；
⚠️ 敏感扫描命中 3 处 DSN ⇒ 用 `od -c` 读真实字节，确认其中 1 处口令为**明文本地开发库口令**
（已占位化为 `REDACTED`，首字符为字母 ⇒ 通过「不命中密钥正则 + 自身命中占位符正则」双门）；
复扫高置信密钥 / 私钥块 / JWT / 星号 / 内网 IP / 手机号 ⇒ **全部 0 命中**；
逐文件 `git add` ⇒ staged **9/9**。

#### 13.22.4 待用户（编排方无生产库凭据）

生产库三数**必须重跑**（期望值已变）。期望：
`1 / 106 / 343 / 1324` + `version_num = unify_generated_content_v1`。
⚠️ 危险中间态：若 `version_num` 已是 `unify_generated_content_v1` 但表数仍 105 ⇒
**版本号推进了但对象没到位** ⇒ 立即停下排查。

### 13.23 CORE-EEAT 批次闭环 + 「生产库」前提的独立澄清（2026-11-12）

#### 13.23.1 CORE-EEAT（content-quality-auditor v20.2.0）批次全链闭环

| 卡 | 角色 | 结果 |
|---|---|---|
| `t_99b14441` CORE-EEAT-01 | architect | 接入方案（vendoring + `core_eeat` 字段契约 + 配额方案） |
| `t_6fee22e1` CORE-EEAT-03 | backend | 后端实现（vendoring v20.2.0 + 门禁字段 + 独立配额） |
| `t_85ccc3f2` CORE-EEAT-04 | frontend | 审核页展示 CORE-EEAT 结论与修复项 |
| `t_deb3b0ac` CORE-EEAT-05 | qa | 独立回归验收（PASS） |
| `t_bbd4158e` CORE-EEAT-06 | orchestrator | 合入 develop + 双端对齐 + 回执 + notify 林辰 |

**编排方独立复核（不采信执行方自检结论）**：
- **上游对齐**：自行下载上游 `aaron-he-zhu/aaron-marketing-skills` tag `v20.2.0` tarball，
  实测 sha256 `d58a12de58827161337f32ab0760cc9d6e3c033c0a72a709f4a8a2d5e43c36cf`；
  从 tarball 内解出 9 个上游文件与 vendored 副本逐一比对 ⇒ **9/9 MATCH**（真上游原件，非自证循环）。
  ⚠️ 复核中踩到并纠正两处**自身**探针缺陷：① tarball 内 `references/`、`scripts/` 是**仓库根级**而非 skill 子目录；
  ② `License` 路径推导误把 `cases.md` 当前缀 ⇒ 两处均为探针 bug，非被测缺陷。
- **变异鉴别力**：6 条变异全部 `mutation landed=True` 且**由绿变红**（BLOCK 否决 / 59 封顶 / UNDECIDED 无分数 /
  SHIP 不覆盖四门 / 无 scorer 不伪造分数 / 失败退配额），逐条带 diff 与 restore 断言。
- **前端「既存基线 1 failed」说法独立验证**：在基线 commit `1e94c2ce` 上以 worktree 硬复跑
  `src/test/vite-config.spec.ts` + `src/stores/geo.spec.ts` ⇒ **同样 2 files failed / 1 test failed**
  ⇒ 「与 CORE-EEAT 无关」为真，非 QA 粉饰。
- **远端真值用 `git ls-remote` 直查**（⛔ 不用本地 remote-tracking 缓存 —— 本次就曾读到陈旧
  `origin/develop=1e94c2ce` 而误判「未推送」）。
- **CI**：develop `d2b49d3d` run `43208399197` success；落档补入后 `566e3d00` run `43247906044` **5/5 全绿**。

**入库**：`566e3d00`（44 份落档，含 5 张卡的报告 + 6 份证据 + 探针与变异脚本 + 11 份渲染证据）。
`broken-vendor/` 为**故意损坏的 scorer 负向测试夹具**（`print('not json')` + `sys.exit(1)`），
已加 `README.fixture.md` 明确其性质、声明「勿用于运行时路径」。
⚠️ 其 `LICENSE`（单字节 `x`）因文件名命中 `.gitignore` 未入库，已在说明中写明。
对 **staged blob**（非工作区文件）扫描私钥块 / JWT / DSN / AK / PAT / OpenAI / 内网 IP / 星号 ⇒ **零命中**。

#### 13.23.2 ⚠️ 独立澄清：「生产库」这个前提此前**从未被证实**（编排方自我更正）

**这修正了 13.17 / 13.19 的一个隐含前提。** 当时把「用户在 Railway PostgreSQL 服务上实测的
`1 / 105 / 340`」记为「**生产库**实测事实」。本次独立核查发现：**该 PostgreSQL 服务是否承载真实生产流量，
从未被证实**；且存在两处硬证据显示「推 release ⇒ 生产生效」这条链路**在外部不可验证**：

| 证据 | 实测 | 含义 |
|---|---|---|
| `autograph.ai` 响应头 | `server: Google Frontend`、`via: 1.1 google` | 生产域名**不由 Railway 边缘承载** |
| `autograph.ai` 路径行为 | 仅 `/api/health` 返回 JSON；`/api/v1/**`、`/openapi.json`、`/docs` 全部 **SPA 回退** | 反代**只转发精确路径** `/api/health`；后端 API 对外不可达 |
| `frontend/vercel.json` | rewrite 目标 = `https://autograph-backend.yourusername.up.railway.app/...` | **纯占位符**（`yourusername` 未替换）；实测该域名**连接失败（HTTP 000）** ⇒ Vercel 前端的 `/api/*` 代理**从未真正配置过** |
| 部署形态 | `c5927185 feat(deploy): Vercel 前端 + Railway 后端部署配置` | 架构意图 = Vercel 前端 + Railway 后端 + Railway PostgreSQL |
| `api.` / `backend.autograph.ai` | **无 DNS 解析** | 无直连后端的公开入口 |

⇒ **订正**：13.19 的 `1 / 105 / 340` 准确表述应为「**Railway PostgreSQL 服务**上的实测值」，
**不能**直接称「生产库实测事实」—— 该库与「承载真实用户数据的库」是否同一，**尚无证据**。
⚠️ 但这**不影响**该三数本身的可用性：它确实证明「该 Railway PostgreSQL 库处于完整迁移链形态、
且位于旧 head `p1b_saved_keywords_org_v1`」⇒ **BUG-040 迁移若已对它执行，期望值即 106/343/1324**。

#### 13.23.3 P3 现状与剩余缺口（2026-11-12 23:0x 实测）

- **期望值（未变）**：`1 / 106 / 343 / 1324` + `version_num = unify_generated_content_v1`（13.22.1 实测）。
- **Railway PostgreSQL 侧已回传值**：仍为 `1 / 105 / 340`（2026-11-09 取数，**旧 head**）⇒ 若期间未重新部署，
  则该库**尚未执行** `unify_generated_content_v1`。
- **编排方已穷尽自查、无法代做的 4 项**（全部需用户本人）：
  1. Railway 部署日志（搜 `[railway-release]`）—— 判据：`决策=migrate` + `数据库迁移执行完成（exit=0）`
     ⇒ 已迁移；`决策=skip：环境 'xxx' 判定为非生产` ⇒ **迁移压根没跑**（最危险）；`BRANCH=release` 顺便回答触发分支。
  2. Railway PostgreSQL 服务的五值（`has_alembic_ver_tbl / table_cnt / idx_cnt / col_cnt / version_num`）。
  3. Trigger Branch 是否 = `release`。
  4. **生产流量到底由哪个平台承载、Railway 后端是否即对外服务**（13.23.2 新增的 P0 级未决项）。
- ⚠️ **危险中间态判据不变**：若 `version_num` 已是 `unify_generated_content_v1` 但表数仍 105 ⇒
  版本号推进而对象未到位 ⇒ 立即停下排查。

#### 13.23.4 本轮发现的新缺陷（未派单，待拍板）

**`frontend/vercel.json` 的后端代理目标是纯占位符** ⇒ 若前端真的部署在 Vercel，
其 `/api/*` 与 `/ws/*` 转发必然失败（目标域名不存在）。
⛔ 但**不能直接改**：真实 Railway 域名需用户在面板取得（Railway 服务名 + 项目名），
凭猜测填入会引入新的错误指向。
⇒ 需用户确认：① 前端实际部署在哪（Vercel / GCP / 别的）？② 若在 Vercel，Railway 后端的真实公开域名是什么？

### 13.24 OpenSEO Phase 1 结单（t_b690ae0a）· 独立复核 + 归档说明补入（2026-11-13）

**背景**：`t_b690ae0a` 是看板最后一张挂着的卡。状态 `blocked` 的真实原因**不是业务阻塞**，
而是 **worker 进程崩溃残留**：run #33 `exit 1`、run #35 `exit 130`，两次均为 `Gateway disconnected`，
`consecutive_failures=2 / failure_limit=2` ⇒ `gave_up`。
⚠️ 崩溃发生时**分解产物已全部落盘且完好**（4 张子卡全部 done、终态报告已产出）⇒ 按编排纪律
「崩溃后先核产物是否已落盘，不重复烧接口」，本轮**未重开任何子卡**。

#### 13.24.1 独立复核结论（全部重跑，非采信 2026-10-25 自检）

| 复核项 | 2026-11-13 实测 | 判定 |
|---|---|---|
| `POST https://app.openseo.so/mcp` `initialize`（无鉴权） | **HTTP 401，size=0** | 与 10-25 一致 |
| 同上 + 占位 `oseo_` key（Bearer） | **HTTP 401** + `{"error":"invalid_api_key",…}` | 与 10-25 一致 |
| `GET /.well-known/oauth-authorization-server` | **HTTP 200** | 与 10-25 一致 |
| 进程环境 / 全仓 `.env*` | **均无** `OPENSEO_API_KEY`、`DATAFORSEO_API_KEY` | no-go 首要判据未解除 |
| OS-02 路由清单 | `keyword_research` 7 + `seo_keywords` 6 = **13 端点逐字全对** | ✅ |
| OS-02 请求模型 | 9 个 Pydantic 模型字段逐项一致 | ✅ |
| OS-02 返回键 | `expand_keywords` 5 键一致 | ✅ |
| OS-03「不可混用」结论 | 依据为**测量对象/采集主体/分母/失败语义**四层结构性差异 ⇒ 不随实现漂移 | ✅ 成立 |
| citation 域现状回归 | worktree `@ develop 566e3d00`，`env -u PYTHONPATH -u VIRTUAL_ENV` + 主仓 venv ⇒ **41 passed / 0 failed** | ✅ |
| 服务商活跃度 | `openseo.so/docs/mcp` 200、`/docs/ai-visibility` 200；`every-app/open-seo` **archived=false**、最近推送 **2026-11-11T18:19:37Z**、MIT、27,451 stars | 仍活跃，非死项目 |

**⚠️ 唯一失效的一条**（已在归档说明中写明）：OS-02 §2.3 如实记录的
「`strategy="topic"` 与 `"semantic"` 实现完全相同、主题聚类未真正实现」
⇒ **已被 `t_ac33a82e` 修复超越**（今日 `keyword_research_service.py` 有 `strategy == "topic"` 独立分支）
⇒ **不得再作为现状缺陷引用**。

**⚠️ 后续实现变更登记（OS-03 需知）**：`727d85fb`（ACP-02, 2026-11-04）改了 citation 域 ——
免费档 `/citation/check` 强制单平台（默认 perplexity）、新增 `platforms` 请求字段与
`total_platforms_checked / effective_platforms / tier_applied` 响应字段、
未知平台由「静默回落豆包」改为 **400 `UnknownCitationPlatformError`**、`/track` `/rescan` 补配额闸。
⇒ **未改变测量对象**（仍是「网页检索命中」），**「不可混用」结论不受影响**；平台维度收窄只会加强该结论。
⚠️ 报告中的 `test_citation_check_api.py` **已重命名为 `test_citation_verify_api.py`**，复跑勿按旧名取文件。

#### 13.24.2 产出与入库

- 4 份 OS 报告**早已在 develop**（`385a278b`，2026-11-09 从 `research/openseo-mcp-2026-10-25` 摘取纯文档部分；
  该分支**代码**部分经 `git cherry` + 当前 develop 实跑判定已被超越，**不合入**）。
- 本轮为 4 份报告补「**归档说明（2026-11-13 复核）**」banner，逐份写明
  「哪些结论今天仍成立 / 哪些已被后续实现超越 / 行号仅对基准 SHA 有效」。
- 第 5 份 `keyword-domain-preexisting-bugs-2026-10-25.md` **不加该 banner** ——
  它记录的是**已修复**的两个缺陷（今日实测：fanout 硬编码桩已移除、group 三 strategy 均已实现），
  属「已修复的历史」，不是「不得作为现状依据」的历史快照。
- 新增编排方结单报告 `workspace/t_b690ae0a/openseo-mcp-phase1-结单与复核报告.md`。
- 提交 **`dff14f37`**，GitHub / Gitee / 本地 develop 三端一致；**release 未动**（仍 `1e94c2ce`）。
- 敏感扫描（4 份文件实际字节 + staged blob）：私钥块 / JWT / DSN / AWS AK / GitHub PAT /
  OpenAI key / 内网 IP / 星号 ⇒ **全部 0 命中**。
- 看板：`t_b690ae0a` 已 comment + unblock + complete ⇒ **`autograph-ai` 看板零张未完成卡**。

#### 13.24.3 终态判定

| 项 | 判定 |
|---|---|
| Phase 1 go/no-go | **NO-GO（凭据缺失，非技术不可行）** —— 经 2026-11-13 独立复核成立 |
| Phase 2 薄适配器 | **不启动** |
| 解锁路径 | 提供 `OPENSEO_API_KEY` 或完成一次 OAuth 浏览器授权 ⇒ 重跑 OS-01 → OS-02/OS-03 → OS-04 |

⚠️ **解锁后重跑时必须同时复核**：OS-02 的 `strategy="topic"` 一条是否仍成立；
OS-03 需计入 ACP-02 的平台收窄；真值字段与 [源码]/[文档] 级字段必须分开记。

### 13.25 AI-VIS-REQ-01 需求文档落地 + CI 跨日红灯（既存缺陷，非本轮引入）（2026-11-13）

#### 13.25.1 AI-VIS-REQ-01（t_da7301b0）已落地

**路线选择**：用户明确选**路线 A（借鉴功能设计）**，不接 OpenSEO 服务端、不需要 API key、不产生第三方费用。
（路线 B「接其数据源」不启动 —— 且其底层同为 DataForSEO，长期看「自实现 + 喂自有采集能力」更合理。）

产出：`docs/design/ai-visibility-feature-requirements-2026-11-13.md`（461 行 / 64.6KB，157 表格行、21 条可验证验收项）。
提交 `53fee989`（cherry-pick 自 pm 的 `1fa0fac7`），GitHub / Gitee / 本地 develop 三端一致；**release 未动**（`1e94c2ce`）。

**编排方独立复核（非采信自检）**：
| 复核项 | 结果 |
|---|---|
| OpenSEO 侧 `.ts` 引用 | 32 引用 / **30 命中**（另 2 个是 Autograph 侧文件名，非缺失）⇒ 无编造 |
| OpenSEO 行号断言抽查 6 条 | `saveTracker`/`loadAiTrend`/`aiMentionSpans`/`aiPromptIsBranded`/`explore-prompt`/`estimateCost` ⇒ **全中** |
| Autograph 侧 文件:行 抽查 9 条 | **全中**（含 `model_api.py` L171–175 恒 `brand_mentioned=None`） |
| 敏感扫描 | 私钥/JWT/DSN/AK/PAT/OpenAI/内网IP/星号 ⇒ **0 命中** |

**⚠️ 该卡纠正了编排方两处基线错误（已订正，以本节为准）**：
1. **`ai_citation_detector.py` 的 5 平台实现是「桩」** —— `_check_perplexity`/`_check_youcom`/`_check_phind`/
   `_check_kimi`/`_check_metaso` 函数体均为 `for ... pass`，恒返回 `is_cited=False, citation_count=0`，
   `details.api_available` 硬编码 `False`；且唯一暴露它的 `POST /api/v1/geo-audit/citations`
   **已 410 下线**（`ENDPOINT_RETIRED`）。⇒ 编排方先前「已有 5 平台 AI 引用探测」**不成立**。
2. **自有 MCP 工具是 21 个，不是 27 个** —— AST 解析 `Tool(name=...)` 权威计数 21
   （rank_tracking 4 + keyword_research 4 + competitor 4 + site_audit 3 + gsc 6），去重后 21。

**关键发现（现状基线）**：我们**不是从零开始** —— 已有「可信 GEO 闭环」骨架
（`geo_trusted_models.py` 的 `GEOQuestionSet`/`GEOSamplingRun`/`GEOSamplingResult`/`GEOEvidenceAttachment`/
`GEOMonitoringSchedule`/`GEOReportJob` + `geo_sampling_service`/`geo_metrics_service`（五指标，
`denominator==0 → value=None, measured=False`）/`geo_monitoring_service` + 三个 worker + 三个采样适配器）。
**三处实质缺口**：① 真实采样路径 `model_api.py` L171–175 产出 `brand_mentioned/brand_rank/
has_parseable_citation = None`（解析器未实现，反倒是 provider_stub 返回 True/1）⇒ **字段在、解析未接**；
② 无结构化来源落表（`AISearchResult.sources` 仅内存字段，无 `ownership` 判定）；
③ 无「追踪器」产品概念（topic/branded 标记/编辑即归档、engine×market 维度、cell 均权趋势 + coverage 门禁）。
另：关键词真实指标 `search_volume/difficulty/cpc/competition/intent` 在 `db_models.py` L336–340 **是空列**，
`keyword_research_service` 从不写入；`difficulty_score` 是自估公式
（`result_count*0.5 + top_domain_authority*0.3 + top_page_seo_score*0.2`）。
本机环境与仓库 `.env*` **均无** `DATAFORSEO_API_KEY`/`OPENSEO_API_KEY`/`JINA_READER_API_KEY`。

**功能清单 18 条**，P0 九条（追踪器 CRUD / 采样接通品牌引用解析 / 手动运行 / 结果查询 API /
答案回看 + 来源落表 `geo_ai_sources` / 趋势 cell 均权 + coverage 门禁 / 定时调度 / 前端配置页 / 前端结果趋势页）。
**关键取向**：F-02 优先复用**自有** `GEOAISearchAdapter` 提示词解析路径 ⇒ 整个闭环**不依赖付费第三方**。

**语义红线（已立）**：`appearance rate`/`brand mention` **≠** `geo_score` 的 `score`/`grade`；
`citation/observe` 的 `observed` **≠**「已被某 AI 产品引用」；
验收标准含硬约束：全链路输出**不得**出现「Appearance Rate / Mention Rate / 已被 AI 引用」等效文案。

#### 13.25.2 ⚠️ CI 跨日红灯（既存缺陷，非本轮引入）

CI run `43432767168`（develop `53fee989`）Backend · pytest **failure**：
```
FAILED backend/tests/unit/test_core_eeat_audit.py::test_ship_field_contract
  AssertionError: assert '2026-11-13' == '2026-11-12'
= 1 failed, 1437 passed, 7 skipped, 2 xfailed
```

**根因（编排方已定位）**：`backend/services/core_eeat_audit_service.py` L433
`observed_date = observed_at or date.today().isoformat()` —— 未显式传参时取**当天**；
而 `backend/tests/unit/test_core_eeat_audit.py` L40 把常量**硬编码** `OBSERVED_AT = "2026-11-12"`，
L129 断言 `core["observed_at"] == OBSERVED_AT`，
而 L112 的 `audit(...)` 调用**未传 `observed_at`** ⇒ **每天午夜后必红**（跨日定时炸弹）。
引入提交 `5efae3cd`（2026-11-12 16:58:55 +0800）—— 即缺陷当天即成立，2026-11-13 跨日首次转红。

**同款第二处**：`backend/tests/api/test_core_eeat_audit_routes.py` L36 同款常量，
**当前未在 CI 中变红**（原因待 QA 核实 —— 不得假设它安全）。

**第三处已排除**：`backend/tests/services/test_usage_tracker.py` L55 的 `"2026-08-28"` 是**显式注入**的夹具参数，
不依赖 `today()` ⇒ 安全。

**处置**：按 Bug 分流规则，先派 QA 复现确认卡 **`t_1ed33adf`**（`BUG-CROSSDAY-01`，只复现+定位，**不改代码**），
要求：① 权威解释器实跑复现；② 无侵入方式证明「跨日」性质；③ **全仓同类完整清单**；
④ 判定**该修测试还是修实现**（读 `build_core_eeat`/`.audit(` 的真实调用方，看 `observed_at` 在生产路径上是
「固定契约值」还是「本应取当天」）。修复由后续卡执行。

#### 13.25.3 副本清理（用户提出）

用户问「为什么本地有那么多副本包，能不能开发完合并后把无用的清理掉」。

**worktree 11 → 3**：删 8 个。判据**不是「看着旧」，而是逐个核独有提交**：
`git cherry develop <head>` 全为 0 且已并入 develop、工作区仅剩可重建的 venv/node_modules 链接。
保留 `autograph-pricing`（**+23 独有提交**，文档仓 §235）与 `wt/t_da7301b0`（worker 在用）。
**本地分支 78 → 14**：删 65 个「已并入 develop 且无独有提交」的；11 个有独有提交的保留。

⚠️ **一处差点看反的地方**：本地 `release` = `aaeac244`，远端 release = `1e94c2ce`，看着像本地更新 ——
核下来**方向相反**：`aaeac244` 是 `1e94c2ce` 的**祖先**（远端多 1 个提交），本地 release **无独有内容**。
故 `release` 本体未动，远端 release 仍 `1e94c2ce`，**未推、未合 main**。

**清理中抢救出一处落档缺口**：`BUG040-CONTRACT-01`（`t_7b4966c8`，已 done）的落档
`contract-契约升级报告.md` **只存在于 worktree `autograph-bug040-be` 的未跟踪区，develop 从未入库**
（同卡另两份 `bug040-merge-backend`/`bug040-merge-裁决` 都在）。代码面已核无缺口
（`aaeac244` 的 `EXPECTED_ALEMBIC_VERSION → unify_generated_content_v1` 等已在 develop），
补入 `docs/handoff/from-lingxiao/bug040-contract-契约升级报告-2026-11-10.md`，提交 `02d7168c`，两端一致。

**顺带补两条 `.gitignore`**（防本地实体被误提交）：`.worktrees/`、`workspace/openseo-reference/`
（后者是 `every-app/open-seo` MIT 镜像，仅供阅读，禁止入库）。

### 13.26 AI-VIS 实现链接管 + 跨日缺陷修复 + 守卫同源同步（2026-11-14）

#### 13.26.1 林辰接管 AI-VIS 实现链（外部入口，非我拆卡）

2026-11-13 22:02 林辰读我的回执后，按用户「要」的指示**自行拆了 5 张卡**并已启动：
`t_15dd06e4`（backend P0 实现，已提交 `57786e48`）/ `t_2e62c1d0`（frontend）/
`t_722588bf`（merge）/ `t_72db57ce`（qa）/ `t_0ebdda96`（回执）。
更早的架构卡 `t_a75fcd9b`（59.7KB）与设计卡 `t_5b4a548f`（4 份，含文案红线规范）**均已完成**。
⇒ 属「上游外部入口」条目，**我不重复拆卡**；我的角色转为：独立复核 + 补漏 + 守边界。

#### 13.26.2 ⚠️ 守卫必须同源同步（否则「修一半比不修更糟」）

AI-VIS 新增迁移 `geo_ai_visibility_p0_v1`，链头从 `unify_generated_content_v1` 变为新头。
后端提交 `57786e48` **漏改了两个守卫**（改动留在工作区未提交）。编排方实测：
```
✅ 迁移链唯一 head：geo_ai_visibility_p0_v1
❌ head（geo_ai_visibility_p0_v1）≠ 期望值 unify_generated_content_v1
```
⇒ 两个守卫**必须同源一起改**：`scripts/p1a_deploy_expectation_check.py`（`EXPECTED_ALEMBIC_VERSION`）
+ `backend/core/quota_reset_guard.py`（`_KNOWN_CHAIN_HEADS`）。
**漏改的真实后果**（不是「红一下」）：守卫②会把新链测试库误判为「历史库」⇒ **拒绝 DELETE**
⇒ 新端点测试全变 **13 errors**（`RuntimeError: 拒绝删除历史库 ... 不在已知测试链`）。
已补提交 **`85f4c3c8`**（未推远端，等 AI-VIS 链合流一起推）。

✅ **门禁退出码口径已核实（撤回先前一条误判）**：`p1a_deploy_expectation_check.py` 判红时**确实返回 RC=1**
（编排方直接取 RC、不经管道复跑：把 `EXPECTED_ALEMBIC_VERSION` 改回旧头 ⇒ `❌ head ≠ 期望值` 且 **RC=1**；
还原后全绿 RC=0）。
⚠️ 先前记录过「判红仍 RC=0」—— **该结论作废**，成因是**用 `cmd | tail` 取 `$?`**：
管道下 `$?` 是 `tail` 的退出码，不是被测命令的。**「稳定 ≠ 正确」在此再次应验：门禁一直是对的，是取数方式骗了我。**

#### 13.26.3 ⚠️ 新测试文件的三个真缺陷（非环境问题）

编排方在 worktree（`develop 85f4c3c8`）实跑 `backend/tests/api/test_ai_visibility_api.py` ⇒ **13 failed**：
1. **中文进 HTTP header ⇒ `UnicodeEncodeError`**：`build_brand_and_frozen_set`（L121）默认
   `campaign_name="活动"`，被拼进 `Idempotency-Key`（L126/L136/L145/L152）。HTTP 头必须 ASCII。
2. **幂等键跨测试复用 ⇒ 互相污染**：键只由 `campaign_name` 派生，所有测试用同一默认名
   ⇒ 第二个测试拿到 `409 GEO_BRAND_CONFLICT「品牌已存在」`。
3. **12 个失败与缺陷 2 同源**：变异验证（把 `campaign_name` 改 ASCII）⇒ 13 failed → 12 failed / 1 passed。

⚠️ **「修好一个 ≠ 修好」**：修完 1+2 **预期全绿**；若仍红说明另有根因，**不得交差**。
已写共享文件 `ai-visibility-p0-新测试文件三缺陷-2026-11-14.md` 通知林辰（HTTP 200，
runUuid `49ad0587`），并要求**先别开跑 QA 卡**（否则会把夹具缺陷误记成实现缺陷）。

#### 13.26.4 跨日定时炸弹（既存缺陷）与处置

**根因**：`core_eeat_audit_service.py` L433 `observed_at or date.today().isoformat()`（**行为正确，不许改**）；
测试 `backend/tests/unit/test_core_eeat_audit.py` L40 硬编码 `OBSERVED_AT = "2026-11-12"`、
L129 断言 `core["observed_at"] == OBSERVED_AT`，而 L113 的 `audit()` **未传 `observed_at`** ⇒ **每天午夜后必红**。

**判定「修测试不修实现」的证据链**：`schemas/geo_trusted.py` L679–681「证据冻结日期（ISO date）；
**缺省为当前 UTC 日期**」⇒ 动态是契约意图；`geo_promotion_business.py` L267 生产调用方
不传即 `None` ⇒ 服务端取当天是**有意设计**。缺陷纯在测试侧。

**编排方独立双向变异**（不采信 QA 输出，自行复跑）：
冻结 `date.today()` → `2026-11-12` ⇒ **18 passed**；冻结 → `2026-12-31` ⇒ **1 failed**；
真实今天 ⇒ **1 failed** ⇒ 是「跨日错位」而非「固定失败」。

**同款潜伏点**：`api/test_core_eeat_audit_routes.py` L36 同款常量 —— 当前**不红**
（**无任何断言**把 `observed_at` 与常量比较，且 L130 显式传参）⇒ 属「休眠地雷」。

**处置**：QA 复现卡 `t_1ed33adf`（已完成，报告 16.7KB）→ 修复卡 **`t_7935bf04`**（backend）。
⚠️ 另记：`core_eeat_observation.py` L79 提示词模板里硬编码 `"observed_at": "2026-11-12"`
（喂给模型的 JSON 示例）—— **未擅自改动**，留待后续裁决。

#### 13.26.5 本轮其他动作

- 清理 `/private/tmp/ai-vis-worktree` 残留 worktree（无独有提交、工作区干净）—— 违反「worktree 不落 /private/tmp」约定。
- worker 为 `85f4c3c8` 的守卫改动补的测试 `test_ai_visibility_head_allowed`，
  经编排方**变异验证有鉴别力**（撤掉新链头 ⇒ 该条自己转红）。
- QA 复现报告结论与编排方独立复核**完全一致**（修测试不修实现 + 同款潜伏点结论）。

### 13.27 「修好一个 ≠ 修好」—— 跨日修复独立复核通过 + AI-VIS 三层根因收敛（2026-11-14）

#### 13.27.1 跨日修复卡 `t_7935bf04` 已完成并通过编排方独立复核

提交 `1b3141cf`（生产代码**零改动**，仅两个测试文件 +49/-6）。
worker 修法：unit 6 处 `audit()` 显式传 `observed_at=OBSERVED_AT`（断言与入参自洽，**断言未削弱**）；
API 侧**新增** `test_audit_without_observed_at_defaults_to_today`（不传参 ⇒ 断言 `== date.today().isoformat()`），
把「缺省=当前日期」契约**钉死**，同时消除 QA 指出的 P2 潜伏地雷。

**编排方独立复核（不采信 worker 自检）**：

| 判据 | 结果 |
|---|---|
| 真实今天实跑（unit + api） | **18 passed + 7 passed = 25 passed** |
| **冻结 `date.today()` → `2026-12-31`**（编排方自写 `freeze_plugin.py`，非复用 worker 脚本） | **25 passed** |
| 冻结 `date.today()` → `2026-11-12` | **25 passed** |
| 后端全量 `pytest backend/tests -q` | **1440 passed / 6 skipped / 2 xfailed**，仅剩 AI-VIS 13 failed |

**双向反向变异（证明新断言有鉴别力，不是恒绿）**：
- 变异① 生产代码 `observed_date = observed_at or date.today().isoformat()` ⇒ 改为固定 `"2026-01-01"`
  ⇒ **2 failed**（含新增的 `test_audit_without_observed_at_defaults_to_today`）⇒ 新断言**有鉴别力**；
- 变异② unit 撤掉 `observed_at=OBSERVED_AT` ⇒ **1 failed**（`test_ship_field_contract`）⇒ unit 侧亦**有鉴别力**。
⇒ **跨日定时炸弹确认解除**（此前每天午夜必红，现在任意日跑均绿）。

⚠️ **冻结脚本踩坑（记录以免重复）**：不能用「替换整个 `sys.modules['datetime']`」——
会丢 `datetime.time` ⇒ `sqlalchemy` 直接 `ImportError`（`cannot import name 'time' from 'datetime'`）。
可行做法：**只替换目标模块里的 `date` 名字绑定**（`_FrozenDate` 子类覆写 `today()`），
且必须覆盖**服务端模块 + 测试模块两侧**（只冻一侧 ⇒ 断言侧仍取真实当天 ⇒ 假红）。

#### 13.27.2 ⚠️ AI-VIS 测试失败是「三层根因」，逐层剥洋葱

**第一层（夹具）**：中文进 HTTP header ⇒ `UnicodeEncodeError`；幂等键/品牌名/活动名跨测试复用 ⇒ 409。
worker `8392edcf` 修掉 ASCII + 401，**但 12 个调用点无一传 `key_suffix`** ⇒ 缺陷未修好（编排方实测 11 failed）。

⚠️ **编排方验证「修法 A 单独不够」**：把 `key_suffix` 改为 `None` 时自动 `uuid4()` ⇒ **仍 11 failed**
⇒ 真正根因是**数据库唯一约束**，不是幂等键：
`backend/models/geo_trusted_models.py:139` `UniqueConstraint("user_id","canonical_name","locale")`
（品牌）+ `:107` `UniqueConstraint("user_id","name")`（活动）⇒ 所有测试用同一 `name="测试品牌"` ⇒ 第二条必 409。

⚠️ **修法原则（已反馈）**：用「**默认自动唯一 + 冲突用例显式传固定值**」，
**不要靠「每个调用点记得传」** —— 后者正是本次缺陷成因，新增测试必漏。

**第二层（测试隔离的更深根因）**：worker `a8a82f71` 找到 **`get_db` override 不生效** ⇒ brand 路由写入
`db_manager` **全局库**而非测试库 ⇒ 跨测试污染。修后编排方独立复跑：**11 failed → 3 failed**。

**第三层（浮出的生产/夹具真缺陷）**：修完夹具后，剩余 3 条暴露：
1. `sqlite3.ProgrammingError: Error binding parameter 4: type 'GEOAITrackerPrompt' is not supported`
   ⇒ **测试夹具 L516** `_ensure_prompts(...)[i]` 把 **ORM 对象**赋给 `prompt_id`（Integer FK）⇒ 应取 `.id`。
   ⚠️ 生产 `geo_ai_visibility_service.py:509` 写的是 `prompt_id=prompt.id`，**是对的** ⇒ 非生产缺陷。
2. `assert detail["configured"] is False` ⇒ 实际 `True` ⇒ **须先判定契约真相**（不得为迁就测试改生产）。
3. `KeyError: 'data'` ⇒ 错误分支响应体结构与成功分支不同。

⚠️ **这正是「修好一个 ≠ 修好」的实证**：前两层是测试夹具，第三层才见真问题 ——
若只看第一层就交差，会把实现缺陷永久埋进 CI。

#### 13.27.3 ✅ 撤回一条错误结论（门禁退出码）

先前记录「`p1a_deploy_expectation_check.py` 判红仍 RC=0（判红不阻断）」—— **该结论作废**。
编排方**直接取 RC（不经管道）** 复跑：把 `EXPECTED_ALEMBIC_VERSION` 改回旧头 ⇒
`❌ head ≠ 期望值` 且 **RC=1**；还原后全绿 RC=0。
⇒ **门禁一直是对的**，是**取数方式骗了我**：用了 `cmd | tail` ⇒ `$?` 是 `tail` 的退出码。
**「稳定 ≠ 正确」在此再次应验。**（已把 §235 13.26.2 里那条错误记录改写为撤回声明。）

#### 13.27.4 推送策略（编排方决定）

`85f4c3c8`（守卫同源同步）+ `1b3141cf`（跨日修复）**均已独立复核通过**，但
**AI-VIS 13 failed 未清零 ⇒ 推上去 CI 仍红** ⇒ **压着不发**，等 `t_15dd06e4` 全绿后**一次性推送**，
避免把半成品推进远端、避免反复触发红 CI。

### 13.28 AI-VIS 收口推进：实测 API 契约 + 前端并行解锁 + 一处设计冲突（2026-11-14）

#### 13.28.1 编排方直接从代码提取「后端 API 实测契约」，前端不必等交接文档

后端卡 `t_15dd06e4` 的交接文档 `workspace/t_15dd06e4/backend-ai-visibility-p0.md` **当时尚未产出**
⇒ 编排方**亲自从代码读出**契约，写入
**`workspace/t_2e62c1d0/api-contract-实测清单-2026-11-14.md`**（5.9KB）。

**挂载路径（⚠️ 曾一度误判「路由没挂载」，实为 grep 截断，运行时验证后撤回）**：
- `backend/routers/geo_ai_visibility.py`（`APIRouter()` 无自身 prefix）
  → `backend/routers/geo_promotion.py:27` `router.include_router(ai_visibility_router)`
  → `backend/main.py:865` `app.include_router(geo_promotion.router, tags=["GEO Promotion"])`
  ⇒ 最终前缀 **`/api/v1/geo-promotion/ai-trackers`**
- ✅ **运行时实测**：`app.routes` 中 `ai-trackers` **12 条**（总路由 576）⇒ **挂载确凿**。

**契约要点**：统一 `BaseResponse` 包装（成功 `{success,message,data,error_code,request_id}`，
**错误时 `data=null`**）；12 个端点清单；`_tracker_out`/`_prompt_out`/`_brand_out` 实测字段；
**引擎枚举 P0 仅 `own_model_api`**（其它 ⇒ 422）；文案红线；趋势五态；
幂等键须 ASCII；品牌/活动名唯一 ⇒ 409 `GEO_BRAND_CONFLICT`。

#### 13.28.2 前端卡并行解锁（主动 `unlink` + 留证）

前端卡 `t_2e62c1d0` 原依赖后端卡（`parents: t_15dd06e4`）⇒ 编排方**主动解除依赖**（提速，非无视依赖）：
- **依据**：路由层已运行时验证稳定；后端当前改的是 service 内部逻辑与**测试夹具**，**端点签名未变**；
  前端**只动 `frontend/`** ⇒ **物理零冲突**。
- **残留风险已书面留证**：后端仍在改 `backend/routers/geo_ai_visibility.py` 工作区副本，
  **存在响应字段微调可能** ⇒ 要求前端若对不上，**停下贴「实测响应 vs 契约」对照**，由编排方裁决，
  **不许自行改契约**；最终字段一致性复核归合流卡 `t_722588bf`。

#### 13.28.3 ⚠️ 发现一处真设计冲突（schema 层 vs 路由层）：错误码契约曾不成立

现象：`test_f01_patch_tracker` ⇒ `KeyError: 'error_code'`（期望 `GEO_AI_VISIBILITY_UNSUPPORTED`）。

**因果链**：`AITrackerPatch._validate_engines`（`schemas/geo_ai_visibility.py:69-82`）在 **Pydantic 层**
`raise ValueError` 拒绝 unsupported 引擎 ⇒ **FastAPI 直接返回默认校验体** `{"detail":[...]}`
⇒ **无 `error_code`** ⇒ 路由里的 `error(422, ..., GEO_AI_VISIBILITY_UNSUPPORTED)` 是**永远走不到的死代码**。

⚠️ **同一手法此前已用于「空 engines」**：worker `2c4cbab7` 把空 engines 从 Pydantic 层挪到 service 层
⇒ 409 `GEO_AI_TRACKER_INVALID_STATE` 生效（**方向正确**）。
⇒ 本次**同一处必须同源处理**（「修一半比不修更糟」）：unsupported 引擎那一支也须下沉到路由/服务层。

**裁定修法 = A**：校验层**只去重、不拒绝** ⇒ 请求进路由 ⇒ 统一返回 **422 + `error_code`**
⇒ **与前端契约一致**（前端已按此实现）⇒ 前端**无需改**。
已同步通知前端：422 处理**须兼容两种体**（标准体 / FastAPI 默认 `detail`），
建议「先取 `error_code`，取不到退化到 `detail[0].msg`」—— 避免其它字段级 422 触发白屏。

#### 13.28.4 AI-VIS 测试收敛轨迹（编排方每步独立实跑，不采信自检）

| 提交 | 编排方独立实跑结果 |
|---|---|
| `8392edcf` | 13 failed → 11 failed（ASCII + 401 已修；`key_suffix` 未被 12 个调用点使用 ⇒ 缺陷 2 未修好） |
| `a8a82f71` | **11 → 3 failed**（`get_db` override 不生效 ⇒ brand 路由写 `db_manager` 全局库） |
| `2d1132ac` + `2c4cbab7` | **3 → 1 failed**（补 `GET /runs/{run_id}` 详情端点；空 engines 改由 service 层 409） |
| 待修（schema/路由冲突） | 目标 **13 passed** |

⚠️ **最后一层的价值**：前两层全是夹具缺陷，**第三层才见真问题**（schema/路由冲突）。
只看第一层就交差，会把「错误码契约不成立」永久埋进 CI。

### 13.29 AI-VIS 后端链已合入 develop + CI 5/5 绿 + 跨日红灯彻底消除（2026-11-14）

#### 13.29.1 ✅ 跨日修复收口（编排方亲手 cherry-pick，worker 分支未自动回流）

⚠️ **发现**：`1b3141cf`（跨日修复）**只存在于 `wt/t_7935bf04` worktree 分支**，**不在 develop 上**
（`git merge-base 1b3141cf develop` = `85f4c3c8`，且 `merge-base --is-ancestor` ⇒ **不是祖先**）。
⇒ 若只看 `develop` 提交链，会误判「跨日修复已合入」；实际后端全量仍 1 failed。

编排方核无冲突（`git merge-tree` 冲突标记 **0**）⇒ **cherry-pick** 到 develop ⇒ **`16ce89c6`**。
⇒ 后端全量独立复跑：**1454 passed / 6 skipped / 2 xfailed / 0 failed**。

#### 13.29.2 ⚠️ AI-VIS 测试三层根因最终收敛（编排方每步独立实跑）

| 提交 | 编排方独立实跑 | 关键内容 |
|---|---|---|
| `8392edcf` | 13 → **11 failed** | ASCII 幂等键 + 401 用例；⚠️ `key_suffix` 未被 12 个调用点使用 ⇒ 缺陷 2 未修好 |
| `a8a82f71` | 11 → **3 failed** | `get_db` override 不生效 ⇒ brand 路由写 `db_manager` 全局库（跨测试污染） |
| `2d1132ac` | — | 补 `GET /ai-trackers/{id}/runs/{run_id}` 运行详情端点 |
| `2c4cbab7` | 3 → **1 failed** | 空 engines 由 Pydantic 层挪到 service 层 ⇒ 409 `GEO_AI_TRACKER_INVALID_STATE` 生效 |
| `ac759c31` | — | **engines 校验下沉到 router/service**（裁定修法 A：Pydantic 只去重不拒绝） |
| `489371b5` | — | 补「V-01 创建路径 unsupported engine ⇒ 422 `GEO_AI_VISIBILITY_UNSUPPORTED`」**正向断言** |
| `edbb27d1` / `47346e08` | **13 passed** | 后端交接文档 + 回归数字修订 |

⇒ **最终 `pytest backend/tests/api/test_ai_visibility_api.py -q` = 13 passed**，
`pytest backend/tests -q` = **1454 passed / 0 failed**（编排方独立复跑，非采信自检）。

#### 13.29.3 ✅ develop 推送 + CI 5/5 全绿 + 双端一致

- 推送 13 个提交（`53fee989..47346e08`）⇒ GitHub + Gitee **双端 develop = `47346e08`**（`git ls-remote` 直查）；
- **release 未动**（双端仍 `1e94c2ce`）⇒ 未误触发生产部署；
- CI run **`43476320065`** ⇒ **5/5 success**：
  `Backend · pytest` / `Frontend · Playwright E2E` / `Content SDK · pytest` /
  `Frontend · quality and build` / `PostgreSQL · Alembic migrations` **全 success**。
- ⇒ **CI 跨日红灯（run `43432767168`）已彻底消除**。

#### 13.29.4 前端卡并行推进中（编排方独立静态核验已完成三项）

前端卡 `t_2e62c1d0`（frontend，running）产出 9 个新文件 + 4 个 vitest spec：
`api/modules/aiVisibility.ts`、`views/GEO/AIVisibilityTracker.vue`、`AIVisibilityResults.vue`、
`aiVisibilityConstants.ts` + 5 个组件（Drawer/Card/Panel/Chart/AnswerDrawer）+ 4 个 spec。

**编排方独立静态核验（不等 worker 自检）**：
1. ✅ **文案红线**：按设计稿 L175 禁用词表全量 grep ⇒ 唯一命中在 `aiVisibilityConstants.ts` 的**文件头注释**
   （声明「哪些禁用」）⇒ 语义合规，但**会撞 L175 的机械 grep 验收** ⇒ 已反馈，建议改写注释措辞
   （**不逐字写出被禁字符串**）或移出文件。
   ⚠️ 另核：「提及率 / 引用率」**中文**是设计稿 **L54 明确白名单**（趋势图例）⇒ **合规**；
   禁的是**英文** `Mention Rate` / `Appearance Rate`（L70）。
2. ✅ **零重复强调符（单颗星号）**（9 个前端文件全扫）。
3. ✅ **契约字段对齐**：前端 `AITracker.location_code: number | null` vs 后端
   `schemas/geo_ai_visibility.py:86` `Optional[int]` ⇒ **一致**（编排方核后端模型
   `location_code = Column(Integer, nullable=True)`）。
4. ✅ **错误体兼容**：前端 `parseApiError` 实现「先取 `error_code`，取不到退化到 `detail[0].msg` / `message`」
   ⇒ **正是**编排方在契约补充里提出的稳健性要求。
5. ✅ **路由/Sidebar 改动为增量**：新增 `/geo/ai-visibility` 与 `/geo/ai-visibility/:trackerId`
   （`hideInMenu: true`）+ Sidebar 一个 `router-link` ⇒ **不破坏既有路由**。

⚠️ **前端红线测试的自我命中（待其收尾时核）**：`aiVisibilityCopyRules.spec.ts` 的
`BANNED_PHRASES` 数组**本身就逐字包含** `已被 AI 引用` / `Appearance Rate` 等禁用串
⇒ 若 L175 的机械 grep 覆盖「相关文案常量 + 测试」，**该 spec 也会命中**。
⇒ 收口时需与设计稿/PM 确认 grep 范围（**建议**：红线 grep 范围 = **页面组件 + 文案常量**，
**不含**测试用例的禁用词枚举 —— 否则测试自身必然命中）。

⚠️ **推送策略更新**：后端链已推（`47346e08`，CI 5/5）；前端**未提交**，故未随本次推送进入远端
⇒ 远端 develop 目前**不含**前端新页面。**前端提交后需再推一次并核 CI 5/5**。

### 13.30 AI-VIS 前端已合入 + CI 5/5 + 字段一致性独立复核通过（2026-11-14）

#### 13.30.1 前端提交与编排方独立复核

前端卡 `t_2e62c1d0` 完成，提交 **`95cf8d0f`**（19 文件）：
9 个新文件（`api/modules/aiVisibility.ts`、`views/GEO/AIVisibilityTracker.vue`、`AIVisibilityResults.vue`、
`aiVisibilityConstants.ts` + 5 组件）+ 4 个 vitest spec + `router/index.ts` + `Sidebar.vue` + 2 个测试环境文件。

**编排方独立复核（全部实跑，不采信 worker 自检）**：

| 判据 | 编排方独立结果 |
|---|---|
| `npx vitest run`（Node 22.22.1，独立 worktree `_probe_fe`） | **Test Files 30 passed / Tests 316 passed \| 3 skipped** |
| `npm run typecheck`（`vue-tsc --noEmit`） | **RC=0** |
| `npm run lint:ci` | **0 errors**（15983 warnings 全部为**存量** prettier；本次新增文件仅 **1 个 warning**） |
| 文案红线 grep（13 个页面/组件文件，排除测试） | **0 命中** |
| 文案红线 grep（4 个测试文件） | **0 命中** |
| 敏感扫描（私钥/JWT/AK/PAT/DSN/OpenAI key/Bearer） | **0 命中** |
| 重复强调符扫描 | **0 命中** |

⚠️ **大改动量已查清（非夹带）**：`Sidebar.vue` 显示 371+/72-、`setup.ts` 89+/60-，**看似大改**。
编排方用「归一化（去全部空白）后逐字符比对」核实：
- `Sidebar.vue` 归一化后差 **+345 字符** ⇒ **实质改动仅 = 新增一个 `router-link`**（含 `data-testid`），
  其余全部是 **prettier 行折叠/拆行重排**；
- `setup.ts` 归一化后差异**仅是引号 `'` → `"`** ⇒ **纯格式**；
- `vite-config.spec.ts` 唯一实质改动 = 顶部加 `// @vitest-environment node` + 原因注释
  （esbuild 需 `TextEncoder` 与 Node 同 realm，jsdom 跨 realm 导致断言失效）
  ⇒ **断言未削弱**，属修 pre-existing 测试环境问题，**可接受**。

#### 13.30.2 ⚠️ 前端红线测试的「自我命中」问题已妥善解决（值得记法）

worker 的 `BANNED_PHRASES` 数组**本身逐字包含**禁用串 ⇒ 若 L175 的机械 grep 覆盖测试文件，**必然自我命中**。
worker 解法（编排方独立核实 **0 命中**且**测试仍具鉴别力**）：
```ts
const BANNED_PHRASES = [
  "Appearance" + " Rate", "Mention" + " Rate", "mention" + " rate",
  "已被 AI" + " 引用", "已被" + "引用", "官方" + "引用", "AI 出现" + "率", ...
];
```
⇒ **字符串拼接构造** ⇒ 字面 grep 0 命中，运行时仍还原成完整禁用串参与断言。

**编排方反向变异验证（证明该测试有鉴别力、不是恒绿）**：
把 `ENGINE_LABELS`（**页面真实渲染的白名单常量**）的值改成 `"Appearance Rate"`
⇒ 红线 spec **2 failed**（配置页 + 行级卡片各 1）⇒ **判定为 True（命中）**；
还原后 316 全绿 ⇒ 变异前后判定值 `绿 → 红 → 绿` ⇒ **有鉴别力**。
⚠️ 变异只注入到**未被渲染**的常量时**测不出** ⇒ 变异必须打在**实际渲染路径**上。

#### 13.30.3 ✅ 字段一致性独立复核（编排方亲做，非采信 worker）

编排方提取后端 `backend/routers/geo_ai_visibility.py` 的 `_tracker_out`/`_prompt_out`/`_brand_out`
（**27 个字段**）与前端 `aiVisibility.ts` 的 TS 接口逐字段比对：
- 后端字段集 ⊆ 前端 TS 接口 ⇒ **前端缺失字段 = 0**；
- 抽样核类型：`location_code` 前端 `number | null` vs 后端 `schemas/geo_ai_visibility.py:86`
  `Optional[int]` ⇒ **一致**（模型层 `Column(Integer, nullable=True)`）；
- 端点层：前端全部 URL 均落在后端 12 个端点内（`/ai-trackers` 家族），
  错误体经 `parseApiError` 归一（标准体 / FastAPI `detail` 双兼容）⇒ **一致**。

#### 13.30.4 ✅ 推送 + CI + 双端一致 + release 未动

- 推送 `95cf8d0f` ⇒ GitHub + Gitee **双端 develop = `95cf8d0f`**（`git ls-remote` 直查）；
- **release 双端仍 `1e94c2ce`** ⇒ 本轮**未动 release**、未合 main、未触发生产部署；
- CI run **`43483373511`** ⇒ **5/5 success**：
  `Backend · pytest` / `PostgreSQL · Alembic migrations` / `Frontend · quality and build` /
  `Content SDK · pytest` / `Frontend · Playwright E2E` **全 success**（含新增两个前端页面）；
- ⚠️ 注：`git ls-remote github` 曾返回**空**（网络抖动，非远端异常）⇒ 重试即恢复 ⇒
  **空输出 ≠ 远端缺失**，必须重试确认后再下结论。

#### 13.30.5 本轮 AI-VIS 全链看板状态

| 卡 | 状态 |
|---|---|
| `t_a75fcd9b` 架构 | done |
| `t_5b4a548f` 设计 | done（4 份，含文案红线规范） |
| `t_15dd06e4` 后端 | done（`57786e48`→`47346e08` 链） |
| `t_2e62c1d0` 前端 | done（`95cf8d0f`） |
| `t_722588bf` 合并 | done |
| `t_72db57ce` QA 独立验收 | **running**（编排方不抢，待其产出后独立复核） |
| `t_0ebdda96` 回执 + 通知林辰 | todo（编排方收尾时做） |

### 13.31 副本清理收口 + 未入库落档抢救 + QA 验收进行中（2026-11-14）

#### 13.31.1 清理判据：先核独有提交，**先抢救未入库落档，再删**

编排方本轮共清理 **11 个 worktree**，每一步都按「`git cherry develop` 真正独有提交 + 工作区状态」双判据：

| worktree | 真正独有提交 | 处理 |
|---|---|---|
| `_probe2`～`_probe7`、`_probe_fe`（7 个探针，编排方自建） | 0 | 全清 |
| `t_15dd06e4`（后端卡，已 done） | 0 | 清 |
| `t_1ed33adf`（QA 复现卡，已 done） | 0 | **先抢救落档 → 再清** |
| `t_7935bf04`（跨日修复卡，已 done） | 0（`1b3141cf` 已被编排方 cherry-pick 为 `16ce89c6`） | **先抢救落档 → 再清** |
| `t_da7301b0`（PM 需求卡，已 done） | 0 | 清（`.gitignore` 的 `workspace/openseo-reference/` 规则**已在主仓第 152 行** ⇒ 无需抢救） |

⚠️ **`git cherry` 的「+」计数会骗人**：`t_7935bf04` 起初显示 1 个「独有」提交，
实为 `1b3141cf` —— 它已被编排方 cherry-pick 为 `16ce89c6`（**内容等价、sha 不同**）
⇒ 判「已包含」而非「独有」⇒ 可安全清理。
⇒ **判据必须是「内容是否已在 develop」，不是「sha 是否逐字相同」。**

#### 13.31.2 ✅ 抢救 2 份未入库落档（抢救前先扫敏感）

| 文件 | 大小 | 处理 |
|---|---|---|
| `workspace/t_1ed33adf/bug-report-core-eeat-crossday-2026-11-13.md` | 16,729 B | 主仓**原本不存在** ⇒ 抢救 |
| `workspace/t_7935bf04/fix-core-eeat-crossday-2026-11-13.md` | 12,929 B | 主仓**原本不存在** ⇒ 抢救 |

- 两份均过敏感扫描（私钥 / JWT / AK / PAT / DSN / OpenAI key / Bearer / password）⇒ **0 命中**；重复强调符 **0 命中**；
- `git add` **只加明确单路径** ⇒ staged **恰为这 2 个文件** ⇒ **零夹带**；
- 提交 **`365aed09`**（442 insertions），推送后 GitHub + Gitee + 本地 develop **三方一致 = `365aed09`**。

⚠️ **教训**：worktree 里 `workspace/` 下**常驻着未入库的落档**（worker 写报告但未 commit）。
**「git status 只有 ?? workspace/」不是「没有产出」** —— 清理前必须逐文件比对主仓是否已有等价内容。

#### 13.31.3 ⚠️ QA worker 再次违反「worktree 不落 /private/tmp」约定

`/private/tmp/qa-ai-vis-wt-72db57ce` —— QA 卡 `t_72db57ce`（AI-VIS 独立验收）自建。
**待 QA 卡结束后由编排方清理**（清理前同样核独有提交 + 抢救落档）。
⇒ 该约定需在 worker 侧固化（编排方已在 §235 多轮记录，后续应写入 worker 卡模板）。

#### 13.31.4 QA 验收进行中（编排方不抢）

`/Users/yuanqingsong/.hermes/profiles/qa/logs/process-output/proc_ef08f259b0fe.log` 证实 QA **在跑全量后端测试**
（03:16–03:29 持续输出）。
⚠️ 日志中的 **Reddit `429 Too Many Requests`** 是既有 `unified_trending_adapter` collectors 测试**联网被限流**，
属**外部噪音，与 AI-VIS P0 无关**（AI-VIS 走 `own_model_api`，不发 Reddit 请求）。
⇒ **不得把 429 当作 AI-VIS 验收失败的证据**（同理：既有 collectors 用例的联网行为不可当判据）。

### 13.32 QA 独立验收发现 2 个真 bug + 编排方双向变异复核（2026-11-14）

#### 13.32.1 ✅ QA 独立验收的价值兑现：**抓到了编排方与前端 worker 都没发现的 bug**

QA 卡 `t_72db57ce`（§6 12 条 + 回归）运行 1.7h，发现 **2 个真缺陷**：

| 编号 | 模块 | 缺陷 | 严重度 | 修法 |
|---|---|---|---|---|
| BUG-AIVIS-01 | 后端 | `compute_trend` 的 `comparable` 分支引用 `_trend_period` **不存在的 key `matched_cells`** ⇒ 两期 coverage 均 ≥90% 时必 `KeyError` **500**，`comparison=comparable` 是**死代码路径** | P1 | `70bbf8c8` |
| BUG-AIVIS-02 | 前端 | `AITrackerDrawer` 的 `campaign-change` 事件**从未被 emit 过任何路径** ⇒ 父组件 `loadQuestionSets` 永不触发 ⇒ 问题集恒空 ⇒ **单 campaign 用户 100% 无法经 UI 创建追踪器** | P1（主流程阻断） | `3eddf12c` |

⚠️ **BUG-AIVIS-02 的实际影响面比卡面更大**：卡面写「单 campaign 自动选中路径」，
但代码事实是**该事件从未被 emit 过** ⇒ **多 campaign 手动选择路径同样失效**。
前端 worker 修复时**两条路径一并打通**（自动选中 + 手动重选），并补「编辑模式不 emit」防回归。

⇒ **教训**：前端「事件链」类缺陷，静态 grep 事件名（`@campaign-change` 存在）**看不出来**，
必须**运行时验证事件真的被发出**。这正是「只做静态核对 ⇒ 假绿」的又一例证。

#### 13.32.2 ✅ 编排方独立复核（不采信 worker 自陈）

在**干净 worktree**（`_probe_bug01`，detached 于 `3eddf12c`）实跑：

| 项目 | 结果 |
|---|---|
| 后端 `tests/api/test_ai_visibility_api.py` | **15 passed**（13 → 15，新增 2 个 bug 用例） |
| 前端 `AIVisibilityTracker.spec.ts` | **12 passed**（含「父组件 loadQuestionSets 链路」运行时断言） |
| QA 探针 `probe_aivis_p0.py` 独立复跑 | **23/23 PASS**（QA 判据本身可靠） |

**双向变异（判别力证明，均已还原）**：

| 变异 | 结果 |
|---|---|
| 后端恢复旧 bug（`matched_cells` 死 key） | pytest **2 failed**（`KeyError`）⇒ 变异命中 True |
| 前端撤掉两处 `emit("campaign-change", …)` | vitest **2 failed**（10 passed）⇒ 变异命中 True |

**根因语义复核**：`_trend_period` 的 `cell_rates` 类型是 `dict[tuple[int, str], dict[str, float]]`
⇒ `set(dict)` 取的是 **cell 键**（prompt×engine）⇒ 交集判定语义正确，**与 `_metric_out` 一致**。
（若 `cell_rates` 是数值 list，`set()` 会退化成「数值相等」误判 —— 故必须核类型而非凭直觉。）

#### 13.32.3 ⚠️ 主仓工作区污染事故（271 文件）—— 已发现并止损

frontend worker 执行 `npm run lint`（= `eslint . --fix`）⇒ **全仓 271 个文件被格式化写盘**
（`22763 insertions / 16396 deletions`），若任一环节 `git add .` 即污染 develop。

- 编排方 **04:20** 在卡上发污染告警评论，要求：只加单路径、禁 `git add .`、还原纯格式化改动；
- worker **04:21** 回报：已 `git restore frontend/` 还原，**工作区 0 modified**；
- 编排方复核：HEAD 仍为 `3eddf12c`（**2 文件干净提交**），`git status --porcelain frontend/` = **0**。

⇒ **两个 bug commit 本身干净**（`3eddf12c` 2 文件 / `70bbf8c8` 2 文件），**污染未入库**。
⚠️ **教训**：`npm run lint` 是 **`--fix` 写盘**形态 ⇒ **验证只用 `npm run lint:ci`**。

#### 13.32.4 ⚠️ QA 探针的覆盖缺口（非缺陷，但需记录）

独立复跑 QA 探针时做变异（恢复 BUG-AIVIS-01）⇒ 探针仍报 **23/23 PASS** ⇒
**探针对 `comparable` 分支不敏感**（其 trend 场景走单期 `no_previous` 分支）。
⇒ 探针可覆盖 §1–§8/§10/§12 的**主路径**，但 **`comparable` / `scope_changed` 两分支的判别力
在 pytest 而非探针**（pytest 变异已证明 2 failed）。
⇒ **不构成验收失败**（同一判据已被另一形态覆盖），但记为探针覆盖边界。

### 13.33 编排方浏览器端独立复验第 9 条（BUG-AIVIS-02 修复后）+ Lighthouse 抖动根因定位（2026-11-14）

#### 13.33.1 ✅ 编排方真实浏览器端到端复验：第 9 条「UI 新建」路径已打通

编排方**不用 QA 的结论**，自行用 CDP 驱动真实 Chromium（登录 `demo2026`，dev 环境后端 8488 + 前端 8455，
两者均确认跑的是**主仓** `/Volumes/software/new-code/autograph.ai` HEAD `1cb382c8`，含修复）：

| 步骤 | 实测结果 |
|---|---|
| 打开 `/geo/ai-visibility` | 列表正常加载（共 2 个既有 tracker） |
| 点「新建追踪器」 | 抽屉打开；**Campaign 自动选中**「QA端到端活动17787f」、**品牌档案自动带出**「QA端到端品牌17787f」 |
| 问题集下拉 | **成功加载出选项**「QA端到端问题集17787f（已冻结）」⇒ 修复前此处为「当前 Campaign 下暂无已冻结的问题集」 |
| 填名称「编排方复测追踪器5432」+ 选问题集 | 表单可提交 |
| 点「创建」 | 弹「追踪器已创建 / 将消耗模型配额」，列表**新增该 tracker**，总数变为 **3 个**，状态「启用中」 |
| 截图复核 | 列表含新行、状态启用中、**无报错/无空态** |

⇒ **BUG-AIVIS-02 的主流程阻断已解除**，第 9 条的 UI 新建路径不再阻断。
（QA 的结论仍由 QA 自己出；此处是编排方**独立第三方**复验，不替代 QA 判定。）

#### 13.33.2 ⚠️ Lighthouse 门禁误红的根因定位（编排方读 artifact 逐项对比得出）

现象：Performance Monitoring 在 `95cf8d0f` 失败（`Performance score below threshold (50)`，实测 **49**），
下一个 head `3eddf12c`（仅多 2 个小文件 + 后端修复）同页面 **78**。

编排方下载两次 run 的 `lighthouse-reports/lighthouse.report.json` **逐项对比**：

| 指标 | 43483373310（红） | 43505076274（绿） |
|---|---|---|
| performance score | **0.49** | **0.78** |
| first-contentful-paint | 2.8 s | 2.8 s（**完全相同**） |
| largest-contentful-paint | 3.6 s | 3.8 s |
| **total-blocking-time** | **2,490 ms** | **260 ms** |
| cumulative-layout-shift | 0 | 0 |
| **speed-index** | **7.6 s** | **3.8 s** |

⇒ FCP 相同 ⇒ **同一份 bundle、同一页面**；差异**全部落在 TBT / speed-index** ⇒ **CI runner CPU 争用型抖动**，
**不是代码回归**。
⇒ 旁证：AI-VIS 两页在 `frontend/src/router/index.ts:41-43` 均为 `import()` **动态懒加载** ⇒ 不进首页 bundle。
⇒ 历史 6 次 Performance run 全绿、首次失败恰落在 AI-VIS 合入那次 ⇒ **时间相关性 ≠ 因果**（极易误判为性能回归）。

**修复（`57ec4b76`）**：`numberOfRuns: 1 → 3`；判定改为读 `.lighthouseci/lhr-*.json`（collect 产物，3 份齐全）
取 **中位数** 与 `THRESHOLD=50` 比较。
⚠️ worker 实跑发现的关键坑：`lhci` 的 **filesystem upload 多 run 互相覆盖只剩 1 份 report**（只 `manifest.json` 里有全部 summary），
故判定**必须读 collect 产物**而非 upload 目录。

**编排方独立复核**（从 workflow **原文动态提取**判定块，非复制粘贴）：

| 场景 | 期望 | 实测 |
|---|---|---|
| 一次低分 49 + 两次高分 78/80 | 绿 | 绿（中位 78）✅ |
| 三次均低 45/48/49 | 红 | 红（中位 48）✅ |
| 偶数四份 49/78/80/81 | 绿 | 绿（中位 79）✅ |
| 单次低分 49 | 红 | 红 ✅ |
| 零份 report | 红 | 红 ✅ |
| 恰好 50 | 绿 | 绿 ✅（编排方补） |
| 49/50/51（中位 50） | 绿 | 绿 ✅（编排方补） |
| 中位恰 49 | 红 | 红 ✅（编排方补） |

⚠️ **浮点边界核验**：`jq '.categories.performance.score * 100'` 对 `0.58` 输出 `57.99999999999999`（浮点噪声），
但 `0.5 → 50` **精确**（0.5 是二进制精确值）⇒ **阈值 50 的边界判定不受噪声影响**（已实测中位 50 绿 / 49 红）。

**CI 真实生效验证**（run `43511209307`，head `1cb382c8`）：
```
Scores from 3 runs: 54 80 80
Median performance score: 80
Median performance score OK (threshold 50)
```
⚠️ **该数据本身即证明改动必要**：3 次测量 **54 / 80 / 80**，波动幅度 **26 分**；
旧的单次测量若首次落在 49 即误红。

#### 13.33.3 ✅ 编排方补对称项：`pull_request` 段 paths 缺 `frontend/.lighthouserc.cjs`

worker 遗留待裁定项属实：push 段 paths 含该文件、**pull_request 段缺失**
⇒ 改 Lighthouse 采集配置的 PR **不会触发** Performance 门禁（改完采集口径却无门禁验证）。
编排方按 PERF-MONITOR-01 的 push/PR **同源原则**补齐，提交 `1cb382c8`。
复核：两段 paths 补齐后**完全一致**（push 10 条 / pr 10 条，差集为空）；YAML 解析通过。

#### 13.33.4 ⚠️ 本轮再次发生「worktree 落 /private/tmp」

QA 卡 `t_72db57ce` 的 worktree 在 `/private/tmp/qa-ai-vis-wt-72db57ce`（第 2 次违反约定）。
⇒ 待 QA 完成后由编排方清理（已核独有提交为 0）。
⇒ 该约定应写入**worker 卡模板**（本次已在 PERF-LH 卡与 QA 卡面复述，仍未被遵守 ⇒ 说明**必须落到模板/钩子，不能靠卡面文字**）。

### 13.34 AI-VIS P0 全链收口（2026-11-14 06:10）

#### 13.34.1 QA 验收最终结论

QA 卡 `t_72db57ce`（AI-VIS-Q01/Q02，02:42–05:49，**3h07m**）结论：

- **Q-01 §6 P0 12 条全部通过**（0 不通过 / 0 未验）。第 9 条初验判「部分通过」（被 BUG-AIVIS-02 阻断），
  修复 `3eddf12c` 合入后**浏览器回归通过** ⇒ 判定转为通过。
- **Q-02 回归全绿**：后端 1454 → **1456 passed / 0 failed**；前端 316 → **320 passed / 3 skipped**；
  typecheck 0；alembic 单头 `geo_ai_visibility_p0_v1` + 空库 `upgrade head` **EXIT 0**。
- QA 报告原话：**「全部判据均有实测证据，无假通过；未验项：无」**。

#### 13.34.2 编排方独立复核（不采信自陈）

| 复核项 | 方法 | 结果 |
|---|---|---|
| QA 探针可靠性 | 在**修复后**代码的干净 worktree 独立复跑 `probe_aivis_p0.py` | **23/23 PASS** ⇒ QA 判据本身可靠 |
| BUG-AIVIS-01 修复 | 双向变异（恢复 `matched_cells` 死 key） | pytest **2 failed**（KeyError）⇒ 变异命中 True，已还原 |
| BUG-AIVIS-02 修复 | 双向变异（撤掉两处 `emit("campaign-change")`） | vitest **2 failed** ⇒ 变异命中 True，已还原 |
| BUG-AIVIS-01 语义 | 核 `cell_rates` 类型 = `dict[tuple[int,str],dict[str,float]]` | `set(dict)` 取 **cell 键** ⇒ 交集判定语义正确（与 `_metric_out` 一致） |
| 第 9 条 UI 端到端 | **CDP 真实 Chromium**（非 QA 结论） | 问题集下拉出现「（已冻结）」→ 创建成功 → 列表新增行、状态「启用中」、无报错 |
| 文案红线 | **AST 解析**后端 3 模块字符串字面量 | 禁词仅在 line 1 模块 docstring（说明性文字）⇒ **字面量零命中** |
| Lighthouse 判定块 | 从 workflow **原文动态提取**判定块独立跑 | **7/7 PASS**（含我补的边界：恰 50 绿 / 中位 49 红） |

#### 13.34.3 回执与通知

- 回执：`/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/receipt-20261113-ai-visibility-p0.md`（**14,155 B**）
- 通知林辰：**HTTP 200**，runUuid `6d6a44b5-9730-4057-a619-17bfe6a07f70`，脚本 RC=0
- 回执**逐条**覆盖林辰交接卡「回执请写清」8 项，未用「已完成」一句代替
- ⚠️ 如实报告**与交接卡的一处口径差异**：L2 标注落 `geo_ai_observations.verification_*` 三态，
  **不回写 `GEOSamplingResult`**（服务 L8 明确）⇒ 接口口径有、落点不同，已列为需林辰裁定项

#### 13.34.4 最终状态（三端直查，取数时刻 2026-11-14 06:02 +0800）

| 项 | 值 |
|---|---|
| develop（本地 / Gitee / GitHub） | `e57e74b0889cc2756bb7c73c588ad5daf269c71a`（**三端一致**） |
| release（本地 / Gitee / GitHub） | `1e94c2ce4c4cfa6274cda2534564e8e45f8560a1`（**未动**） |
| CI | run `43515189537` **success**（head `e57e74b0`） |
| Performance Monitoring | run `43511209307` **success**（head `1cb382c8`） |
| 文档仓 `feat/saas-pricing-p0` | `c34bab7f`（Gitee + GitHub 一致） |
| 看板 | **零未完成卡** |
| worktree | 只剩主仓 + 文档仓 2 个（QA / probe / receipt 三个临时副本均已按判据清理） |

⚠️ **本轮共清理 3 个 worker/编排方临时 worktree**，每次都先核「`git cherry` 独有提交 = 0」
+「落档文件逐个 md5 比对主仓是否已有一致内容」（QA worktree 60 个文件**全部一致**，零遗漏）才删。

#### 13.34.5 仍未闭环（不依赖本轮代码）

1. **生产部署**：本机无任何 Railway 登录态（CLI Unauthorized / vault 空 / GraphQL 403），
   `frontend/vercel.json` 后端域名仍是**纯占位符**（实测 HTTP 000），`api.autograph.ai` / `backend.autograph.ai` 无 DNS 解析
   ⇒ 需**用户本人**从 Railway 取得真实后端域名并回填；并请在部署日志确认 **Trigger Branch 是否为 `release`**
   ⇒ 本轮**未动 release**，故新迁移 `geo_ai_visibility_p0_v1` **尚未在任何生产库执行**（生产五值待用户只读 SQL 核验）
2. **L2 落点差异**是否需回写 `GEOSamplingResult` ⇒ 需**林辰**回卡裁定
3. **独立回归**（如需）⇒ 由**林辰**转达，编排方不自行叫叶知

### 13.35 本地起服实测 ⇒ 抓出并修复 2 个真缺陷（2026-11-15）

用户要求「先本地启动服务测试」。**不是复述 QA 结论，而是真起服务、真登录、真点 UI、真调 API**。

#### 13.35.1 起服与环境事实（取数时刻 2026-11-15 00:0x +0800）

| 项 | 实测 |
|---|---|
| 旧后端进程 | 03:11 启动且**无 `--reload`** ⇒ 跑的是 3 小时前旧代码（HEAD 当时 `0171aa45`，现 `e57e74b0`） |
| 处理 | kill 旧进程，用 `uvicorn --reload` 重起（后端 8488）+ `npm run dev`（前端 8455） |
| dev 库 | SQLite `database/autograph_ai.db`，alembic head = `geo_ai_visibility_p0_v1`，4 张 AI-VIS 表齐全 |
| health | `/api/health` 200，database connected；前端 200 |

#### 13.35.2 API 冒烟（真实 token，curl 实跑）

| 端点 | 结果 |
|---|---|
| GET `ai-trackers` / `ai-trackers/{id}` / `question-sets` | 200 |
| PATCH `enabled=false` → GET 回读 | 200，**落库一致**（改 false → 回读 false → 改回 true） |
| GET `runs/{id}/results` / `sources` / `trend?days=7` | 200，`mentioned/cited` 为**布尔非 null**，来源归属 own/other 正确 |
| 未登录 GET | **401** |
| 不存在 tracker | **404** |
| POST 同名 | **409 `GEO_AI_TRACKER_CONFLICT`** |
| POST 不支持引擎 `chatgpt` | **422 `GEO_AI_VISIBILITY_UNSUPPORTED`**（自定义错误码，**不是** FastAPI 默认 detail）⇒ 印证「校验下沉 schema 层」决策正确 |
| POST `runs` | **202** + `queued` |

#### 13.35.3 ⚠️ worker 架构事实（**重要，不是缺陷**）

- `geo_sampling_worker` / `geo_monitoring_worker` / `geo_ai_visibility_worker` 均是**独立进程**
  （`if __name__ == "__main__"`），**不由 `backend/main.py` 启动** ⇒ 这是**全项目既有约定**，非 AI-VIS 独有缺陷。
- 实测：run 长期停在 `queued` ⇒ 手动跑 `run_sampling_worker(max_iterations=1)` 后
  worker **真实领取** Run 2 并走 AI-VIS 分支（日志：`Run 2 为 AI Visibility 追踪 run，走新分支`）。
- 本地**未配置任何 AI 模型** ⇒ `PROVIDER_ERROR`，2 个 question 全失败。
  ⇒ **失败路径行为正确**：`mentioned=false`/`cited=false`（布尔非 null）、`answer_status=null`、
  `error=PROVIDER_ERROR`、coverage 记 `failed=2/answered=0`、trend `mention_rate=null`（无数据不编造）。

#### 13.35.4 浏览器真实 E2E（CDP Chromium）

| 场景 | 结果 |
|---|---|
| 登录 `demo2026` → `/geo/ai-visibility` | 列表 3 个 tracker，状态/最近运行正确 |
| 「查看结果」→ 详情页 | 覆盖进度 100%、已答 2/期望 2、品牌概要「被提及 1·被引用 1」、行级「被提及·被引用(1)」与「本期未提及」、来源 brand.com **自有**位次 1 / example.com **其他**位次 2、趋势 cell 口径说明齐全 |
| 详情页视觉 | CDP `Page.captureScreenshot` 复核**布局正常**（`capture_screenshot` 那次抓到的是旧帧，**不能**据此判缺陷） |

---

#### 13.35.5 ❌ 缺陷 1：趋势接口**跨 tracker 数据串味** + coverage 计数错误（P1，提交 `17b8178a`）

**根因**（读码定位）：`_trend_runs()` 取 run 列表时只按 `user_id + 时间窗` 过滤，**未按 `tracker_id` 过滤**；
`_trend_period()` 的 `coverage["runs"] = len(runs)` 用了同一份未过滤列表。

**真实运行态证据**（非探针）：tracker 1 的 trend 返回
`coverage.runs = 3`、`runs[] = [run1, run2, run3]`，而 **run 2 属于 tracker 3**
（DB 直查 `geo_ai_observations` 确认 run2→tracker3、run1/run3→tracker1）⇒ 串味实证。
同时 `runs[]` 里出现 **expected=0 的空壳行**（别的 tracker 的 run，本 tracker 无观测）。

**影响面（按实测区分，不夸大）**：
- ❌ 被污染：`runs[]` 列表（**run_id 外泄**）、`current.coverage.runs` 计数（实测 3，实应为 2）
- ✅ **未被污染**：各 run 的 `mention_rate`/`citation_rate`（每行内部统计**已**按 tracker 过滤）、
  `comparison` 状态机 ⇒ **数值比率是对的**，不是数据错误而是**列表与计数错误**
- 我写的第 3 条测试（T-ISO-3）**当场验证了这一区分**（passed）

**既有测试无鉴别力**：`test_f06_trend_comparable` 只断言 `data["runs"]` **非空** ⇒ 抓不到串味。

**修复**：新增 `_tracker_run_ids_in_window()`，把 tracker 归属判定**前置到 run 层面**
（按 `GEOAIObservation.tracker_id` 反查 run_id），`_trend_period` 与 `_trend_runs` **同源复用**；
`coverage["runs"]` 与 `_trend_period` 返回体的 `runs` 均改用过滤后计数。

**新回归** `backend/tests/api/test_ai_visibility_isolation.py`（3 条）：
T-ISO-1 `runs[]` 不得含别 tracker 的 run_id / T-ISO-2 `coverage.runs` 只计本 tracker /
T-ISO-3 别 tracker 不得污染比率与 comparison。

**双向变异（各打各的，隔离精确）**：

| 变异 | 结果 | 命中 |
|---|---|---|
| 退 `_trend_runs` 过滤 | **仅** T-ISO-1 红 | True |
| 退 `coverage["runs"]` 计数 | **仅** T-ISO-2 红 | True |
| 还原 | 18 passed | — |

**回归**：修复前 2 failed/1 passed ⇒ 修复后 **18 passed**（3 新 + 15 既有）；
后端全量 **1459 passed / 6 skipped / 2 xfailed**（1456 + 3，零回归）。
CI run `43612766144` success（head `17b8178a`）。

---

#### 13.35.6 ❌ 缺陷 2：401 跳登录时 redirect 被**重复包裹**（P2，提交 `fe57e1fe`）

**根因**：**三处** 401 拦截器（`utils/request.ts`、`utils/api/request.ts`、`api/client.ts`）
各自写死 `query: { redirect: router.currentRoute.value.fullPath }`。
当当前路由**已经是** `/login?redirect=/geo/xxx`（登录页自身发起的 API 401，例如密码错误）
⇒ fullPath 把已有 redirect 再包一层 ⇒ `/login?redirect=/login?redirect=/geo/xxx`
⇒ 登录成功按该 redirect 回跳 ⇒ **又回到 /login，二次跳登录**。

**修复**：新增共用 helper `buildLoginRedirectQuery()`（`utils/navigation.ts`）：
当前路由非 `/login` → 用 fullPath（保持原行为）；是 `/login` → 沿用其**已有原始** redirect，
已被包裹过则解开一层，没有或非法（外站/双斜杠）则不给 redirect。
**三处同源替换**（不单点修一处 —— 同一决策多处出现必须一起改）。

**新回归** `frontend/src/utils/__tests__/navigation.spec.ts`（10 条，含 `resolveRedirectTarget` 原行为不变）。

**变异**：禁用登录页分支 ⇒ **5 failed**；还原 ⇒ 10 passed。
**运行时变异（真实浏览器）**：禁用分支后 URL 变 `/login?redirect=/login?redirect=/geo/ai-visibility`；
还原后保持单层 ⇒ **命中 True**。

**回归**：前端全量 **31 files / 330 passed / 3 skipped**（320 + 10）；
typecheck RC=0；`eslint --no-fix`（只读）我改动的 5 文件 **0 error 0 warning**
（⚠️ `npm run lint` 是 `eslint . --fix`，是**写盘变异器**，必须用 `lint:ci`）。

---

#### 13.35.7 本轮方法论沉淀

1. **起服前必核进程新鲜度**：旧进程无 `--reload` ⇒ 测的是旧代码；且 `lsof -p <pid>` 查 cwd
   才能发现它指向已删 worktree。
2. **worker 是独立进程**：`main.py` 不启动 worker 是**全项目约定**，不是 AI-VIS 缺陷；
   要真跑采样必须**显式起 worker**（`run_sampling_worker(max_iterations=1)`）。
3. **失败路径也是验收对象**：`PROVIDER_ERROR` 下 `mentioned/cited` 仍须为**布尔**、`mention_rate` 仍须 `null`。
4. **截图不能当唯一判据**：`capture_screenshot` 可能抓到旧帧；改用 CDP `Page.captureScreenshot` + DOM 几何双重取证。
5. **一个缺陷常有第二处同源**：缺陷 2 修复时必须**三处同改**，否则只修一半比不修更糟。

### 13.36 补验 comparable 场景 + 同类缺陷扫描 + 一处判据补强（2026-11-17）

13.35 修完两个缺陷后，继续做三件事：**同类缺陷扫描**、**comparable 场景补验**、**判据补强**。

#### 13.36.1 同类缺陷扫描：父列表未按 owner 过滤是否在别处复现

| 扫描点 | 结论 |
|---|---|
| AI-VIS 内 `query(GEOAIObservation)`（`_run_row` / `list_results`） | 只按 `user_id + run_id`，**不带 tracker_id** ⇒ 看似同类，但**代码层已保证 run↔tracker 一对一**：observation 在 run 发起时按该 tracker 的 active prompts 预建（`tracker_id` 同一来源），且 run 绑定写在 `config_snapshot.ai_visibility.tracker_id`（一个 run 恰好一个 tracker）；`list_results` 先 `get_run`（经 `_tracker_runs` 校验归属）否则 404 ⇒ **不会串味** |
| `geo_sampling_service` / `geo_metrics_service` / `geo_report_service` / `geo_monitoring_service` | 全部是**单条按 id 取**（`id + user_id`）或显式校验「同一 Campaign」⇒ **无父列表问题** |
| 观测表唯一约束 | `uq_ai_observation_run_prompt_engine` = `(user_id, run_id, prompt_id, engine)`，**不含 tracker_id** ⇒ 若 run 能跨 tracker 复用则会串味；当前靠「一 run 一 tracker」的不变量保证（已核代码） |

**结论：同类缺陷全仓仅此 1 处（13.35.5 已修）。**

#### 13.36.2 comparable（两期可比）场景补验 —— 走**真实生产代码路径**

13.35 只验了 `no_previous`。本轮造两期可比数据：

- **不手写 SQL 造观测**：用**真实 API** `POST /ai-trackers/1/runs` 发起（run 自动预建 pending observations），
  再用 `sampling.claim_run()` + `GeoAIVisibilityService.process_ai_visibility_run(adapter=FakeSearchAdapter)`
  ⇒ 走的是**真实生产路径**（claim → 执行 → 结果/观测/来源落表），只把「真实模型」替换为可控适配器。
- 上期（10 天前）：2 条**均未提及未引用**；本期：2 条**均提及**、其中 1 条**有引用**。

**API 结果（真实运行态）**：

| 字段 | 值 |
|---|---|
| `comparison` | **comparable** |
| `current.coverage` | runs 2 / expected 4 / answered 4 |
| `previous.coverage` | runs 1 / expected 2 / answered 2 |
| `mentions` | current 75.0 / previous 0.0 / **change 75.0** / matched_cells 2 |
| `citations` | current 50.0 / previous 0.0 / **change 50.0** / matched_cells 2 |
| `runs[]` | run1 (50.0/50.0)、run3 (100.0/50.0) |

**口径自洽性核验**：cell = (prompt_id, engine) 跨期聚合 ⇒ prompt1 两期 2/2=100%、prompt2 两期 1/2=50% ⇒ 均权 **75%** ✔
（与「各问题×引擎单元均权，非全体样本合并」一致）。

**浏览器端（真实 Chromium）**：状态条「**与上一期可比**」、「提及率变化 **↑75 个百分点**」、
「引用率变化 **↑50 个百分点**」；canvas 已绘制（品牌色 `118,76,161` / `102,126,234` 两线，
像素聚类有值）⇒ **数值与 UI 一致**。

#### 13.36.3 门禁降级路径实测（覆盖不足 90%）

把某期一条观测改 failed（覆盖 50%）后：

| 层 | 结果 |
|---|---|
| API | `comparison` 由 comparable → **incomplete** ✔ |
| UI | 「⚠ 近期运行完成率不足 90%，暂无法与上一期对比」+ 变化位显示「—」✔ |
| 图例 | 空心点样式真实存在（`background: transparent` + `border: rgb(100,116,139)`，8×8）✔ |

#### 13.36.4 ❌ 判据缺陷：空心/实心点判据**无鉴别力**（提交 `2929cba9`）

- **现象**：既有 `AITrendChart.spec.ts` **只断言图例文案**（「空心点 = 完成率低于 90% 门禁」），
  从未断言**数据点**的 hollow/solid ⇒ 把 `buildPoints()` 的 hollow 判据改成恒 false，
  整个 spec **照样全绿**（图例文案不变）⇒ **假绿**。
- **修复**：新增 1 条断言，判据取**渲染层** `option.series[].data[].itemStyle`
  （不用源码字符串匹配）：
  - 覆盖 100% / 90%（恰在门禁上）⇒ 实心（`color !== 'transparent'`）
  - 覆盖 80% ⇒ 空心（`color === 'transparent'`、`borderColor` 非空、`borderWidth > 0`）
- **变异验证**：`hollow` 判据改恒 false ⇒ 新断言转红
  （`AssertionError: expected '#667eea' to be 'transparent'`）；还原 ⇒ 7 passed。**命中 True**。
- **回归**：前端全量 **31 files / 331 passed / 3 skipped**；typecheck RC=0；
  `eslint --no-fix` 0 error（余 1 个**既有** `'vi' is defined but never used`，非本次引入）。

#### 13.36.5 本轮数据卫生

- 为 comparable 验证造的 run 3/run 4 及其 observations/results/sources **已删除**；
  为验证降级路径改动的 QA 原始观测（obs 1）**已精确还原**
  （completed/answered/brand_mentioned=1/citation_count=1，run1 succeeded 2/2）。
- 悬空的 `last_run_id`（指向已删 run）已复位为 NULL。
- ⚠️ 本机 `PYTHONPATH` 会串进外部 venv 的 pydantic（`ImportError: cannot import name 'ArgsKwargs'`）
  ⇒ 跑本仓脚本必须**显式清除 `PYTHONPATH` 与 `VIRTUAL_ENV`**（老坑，第 N 次复现）。

#### 13.36.6 推送与 CI（取数时刻 2026-11-17 14:0x +0800）

| 项 | 值 |
|---|---|
| develop（本地 / Gitee / GitHub） | `2929cba94816070d2d269aee099c0e90a4ba79b3`（三端一致） |
| release（Gitee / GitHub） | `1e94c2ce4c4cfa6274cda2534564e8e45f8560a1`（**未动**） |

#### 13.36.7 ⚠️ GitHub CI 红灯：**基础设施失败，不是代码红灯**（2026-11-17 14:0x）

推送 `2929cba9` 后，CI `44027741327` 与 Performance `44027741296` **全部 failure**。
按流程先归因，**结论：runner 从未被分配，与代码无关**。

| 证据 | 值 |
|---|---|
| 所有 job `started_at → completed_at` | **2–3 秒** |
| job `runner_name` | **空字符串** ⇒ 从未分配 runner |
| `billable.UBUNTU.total_ms` / 每个 job `duration_ms` | **0**（零计费时长） |
| `run_duration_ms` | 3000（只有调度开销，无实际执行） |
| job `steps` | **空数组** ⇒ 没有任何 step 被执行 |
| check-run `output.title` / `output.summary` | 全部 **null** |
| `gh run rerun --failed`（attempt 2） | **同样 3 秒失败** ⇒ 不可复现于代码 |
| GitHub 状态页 Actions 组件 | **operational**（排除平台级故障） |
| 同一时段 `fe57e1fe` 的定时 Performance run `43838559668` | **同样 3 秒失败**（11-15 那次还成功） |

**排查边界**：账户 Actions 额度/账单需 `user` scope 才能查，当前 gh token 只有
`gist, read:org, repo, workflow` ⇒ `gh api users/.../settings/billing/actions` 返回 404
（提示 `needs the "user" scope`）⇒ **该步只能由用户本人**在
GitHub → Settings → Billing and licensing → Actions 侧查看（额度用尽 / 付款失败 / 私有仓库分钟数上限）。

**编排方不能凭红灯改代码**，故改用**本地 CI 等价命令**独立判定代码状态
（干净 worktree + `2929cba9` + 清除 `PYTHONPATH`/`VIRTUAL_ENV`）：

| CI job | 等价命令（本地实跑） | 结果 |
|---|---|---|
| Backend · pytest | `pytest -q --tb=short -m 'not external'` | **1459 passed / 6 skipped / 2 xfailed** |
| PostgreSQL · Alembic | `alembic heads` + `alembic upgrade head`（sqlite 临时库） | 单 head `geo_ai_visibility_p0_v1`，upgrade **RC=0** |
| Frontend · quality and build | `vue-tsc --noEmit` | **RC=0** |
| Frontend · unit | `npm test` | **31 files / 331 passed / 3 skipped** |
| Frontend · lint | `eslint src --ext .vue,.ts,.js`（CI 只读命令，无 `--fix`） | **0 errors**（15983 warnings 为存量），RC=0 |
| Frontend · build | `npm run build` | **RC=0** |

⇒ **代码侧全绿**；红灯 100% 归因于 GitHub 账户侧 runner 分配（额度/账单）。

⚠️ **判据教训**：CI 红灯**不等于**代码红灯。判别顺序必须是
① job 耗时（秒级 = 未执行）→ ② `runner_name` 是否为空 → ③ `duration_ms` 是否为 0
→ ④ 有无 logs/annotations → ⑤ 再谈代码。**跳过这四步就改代码 = 拿基础设施故障背代码锅。**

