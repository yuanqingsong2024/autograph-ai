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
