# Railway 生产迁移守卫 · 分支闸门加固报告（RAIL-GUARD-01）

- 看板任务：`t_5a7f64cd`（RAIL-GUARD-01）
- 执行角色：backend（雷霆）
- 日期：2026-11-07（CST）
- 本卡 worktree（**唯一改动目录**）：`/Volumes/software/new-code/autograph-fix-railway`
- 分支：`fix/railway-guard-branch-gate-20261107`，起点 `c721bec7`（= `origin/develop` tip）
- 代码提交：`0aa882f2e3ba8aad25e0cc628feeee607a80bd87`（短 SHA `0aa882f2`）
- 本报告位于上述提交之后的**第二个提交**（报告需引用第一个提交的 SHA，故分两次提交，未使用 `amend`）

---

## §0 一页纸结论

| 项 | 结论 |
|---|---|
| 缺陷是否复现 | ✅ 复现。改动前脚本：`production` + `develop` ⇒ 执行 `alembic upgrade head`，退出码 0（§2 原始输出） |
| 是否修掉 | ✅ 修掉。加固后同输入 ⇒ **拒绝迁移**，退出码 **6**，桩 0 次调用（§4 用例②） |
| 生产迁移能力是否保留 | ✅ 保留。`production` + `release` ⇒ 照常执行迁移（用例①）；白名单扩展后 `hotfix` 亦可（用例⑥） |
| 是否可回滚 | ✅ 可回滚，且**无需改代码**：面板设 `RAILWAY_BRANCH_GATE=off` 立即恢复加固前行为（§6、§8 实测） |
| 本地安全互锁是否被破坏 | ✅ 未破坏。无任何 Railway 变量时 `--check` 仍不执行迁移，退出码 0（§4.1） |
| 面板侧是否已解决 | ❌ **未解决，需用户操作**。本卡只做代码侧加固，不能替代在 Railway 面板把生产服务 Trigger Branch 改为 `release`（§7） |
| 关键未知项 | ⚠️ `RAILWAY_GIT_BRANCH` 在 pre-deploy 阶段是否真被注入，**本机无凭据不可自证**；官方文档支持「可访问应用环境变量」但未逐条列举 Git 变量（§5 给出证据与风险处置） |

---

## §1 判定链：现状 vs 新

### 1.1 现状（HEAD `c721bec7` 的脚本）

| # | 条件 | 决策 | 退出码 | 问题 |
|---|---|---|---|---|
| 1 | 无任何 Railway 注入变量 | 强制 dry-run | 0 | — （本地互锁，正确） |
| 2 | `RAILWAY_ENVIRONMENT_NAME` ∈ 生产名单（`production`） | `migrate` | 0 | **不检查分支** ⇒ 任何分支推生产都迁移 |
| 3 | `RAILWAY_ENVIRONMENT_NAME` ∈ 非生产名单 | `skip` | 0 | — |
| 4 | 变量缺失（legacy 默认） | `migrate` | 0 | fail-open |
| 5 | 未知环境名（legacy 默认） | `migrate` | 0 | fail-open |

**缺陷本质**：判定只覆盖「环境」一个维度。生产服务只要 Trigger Branch 还 watch 着 `develop`（现状即如此），每次 `develop` push 都会执行生产迁移——这正是本卡要修掉的一类误触发。

### 1.2 加固后（本提交）

第一层（环境，语义与加固前一致）：

| # | 条件 | 决策 |
|---|---|---|
| 1 | 无任何 Railway 注入变量 | 强制 dry-run（本地互锁优先） |
| 2 | `RAILWAY_ENVIRONMENT_NAME` ∈ 生产名单 | 需要迁移 → 进入第二层 |
| 3 | `RAILWAY_ENVIRONMENT_NAME` ∈ 非生产名单 | `skip`，退出码 0（第二层不参与） |
| 4 | 变量缺失（legacy） | 需要迁移 → 进入第二层；strict ⇒ 退出码 3 |
| 5 | 未知环境名（legacy） | 需要迁移 → 进入第二层；strict ⇒ 退出码 4 |

第二层（**新增**分支闸门，仅对「需要迁移」生效）：

| # | 条件 | 结果 | 退出码 |
|---|---|---|---|
| 6 | `RAILWAY_BRANCH_GATE=off` | 不检查分支（回滚开关） | 按第一层继续 |
| 7 | `RAILWAY_GIT_BRANCH` 为空 + `RAILWAY_BRANCH_GATE_MISSING=allow` | 告警放行（应急，fail-open） | 继续 |
| 8 | `RAILWAY_GIT_BRANCH` 为空（默认 `block`） | **拒绝迁移**，打印环境名/分支/白名单/缺失项 | **5** |
| 9 | `RAILWAY_GIT_BRANCH` ∉ 白名单 | **拒绝迁移**，打印不符项 | **6** |
| 10 | `RAILWAY_GIT_BRANCH` ∈ 白名单 | 执行 `alembic upgrade head` | 0 / alembic 自身退出码 |

**闸门覆盖范围的设计选择（需评审知悉）**：第二层作用于**所有最终判定为「需要迁移」的路径**，包含 legacy 模式兜底兜到的「环境名缺失/未知」路径，而不只是 `production` 字面值。理由：风险动作是「执行迁移」本身，而不是「环境名恰好叫 production」；若只对 `production` 字面值设闸门，把环境改名成 `Production`/`prod`（legacy 下同样 migrate）就能绕过。非生产名单路径（`skip`）完全不受影响，符合「非生产环境语义不变」。

**分支值归一化**：比较前去掉 `refs/heads/`、`origin/` 前缀；白名单接受逗号或空格分隔，归一化为单词列表比较。

---

## §2 复跑的基线事实（改动前，证明缺陷存在）

- 注入方式：把 HEAD 原版脚本从 git 取出到独立目录（保留 `scripts/../../backend` 目录结构，使 `BACKEND_DIR` 正常解析），全程注入桩 `ALEMBIC_BIN`：

```bash
OUT=~/.hermes/profiles/backend/cache/scratch/railguard
mkdir -p "$OUT/base2/backend/scripts"
git -C /Volumes/software/new-code/autograph-fix-railway \
  show HEAD:backend/scripts/railway_release.sh > "$OUT/base2/backend/scripts/railway_release.sh"
chmod +x "$OUT/base2/backend/scripts/railway_release.sh"
env -i PATH="$PATH" ALEMBIC_BIN="$OUT/alembic-stub" ALEMBIC_STUB_LOG="$OUT/baseline-stub.log" \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=develop \
  bash "$OUT/base2/backend/scripts/railway_release.sh"
```

原始 stdout + 退出码：

```text
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = develop
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release] 决策=migrate：开始执行数据库迁移（行为与历史 releaseCommand 一致）。
[STUB-ALEMBIC] cwd=/Users/yuanqingsong/.hermes/profiles/backend/cache/scratch/railguard/base2/backend argv=upgrade head
[railway-release] 数据库迁移执行完成（exit=0）。
EXIT=0
```

**判定值**：`DECISION=migrate`，退出码 `0`，桩被调用一次（`argv=upgrade head`）⇒ **缺陷确认成立**：`develop` 分支触发生产时会执行生产迁移。

---

## §3 改动清单

| 文件 | 类型 | 说明 |
|---|---|---|
| `backend/scripts/railway_release.sh` | 修改 | 新增分支闸门 + 退出码 5/6 + 白名单 `RAILWAY_RELEASE_BRANCHES` + 回滚开关 `RAILWAY_BRANCH_GATE` + 应急开关 `RAILWAY_BRANCH_GATE_MISSING`；保留 `set -euo pipefail` 与本地安全互锁 |
| `backend/scripts/tests/test_railway_release.sh` | 修改 | 自测扩到 11 条用例，逐条断言「退出码 + 桩调用次数」（旧版断言的「production 无分支 ⇒ 迁移」正是被删掉的缺陷行为） |
| `docs/deploy/railway-release-guard.md` | 修改 | 更新 §5 自测说明、§6 变量清单，新增 §7「分支闸门」与回滚说明 |

**未改动（逐项核对见 §4.6）**：`railway.json`（`deploy.releaseCommand` 原样）、`backend/alembic/env.py`、`backend/alembic/versions/**`、`frontend/**`、`backend/tests/**`、`pricing.json`、`.env*`。

### 3.1 注入方式（可复制复跑）

```bash
cd /Volumes/software/new-code/autograph-fix-railway
OUT=~/.hermes/profiles/backend/cache/scratch/railguard
mkdir -p "$OUT"
cat > "$OUT/alembic-stub" <<'EOF'
#!/usr/bin/env bash
printf '[STUB-ALEMBIC] cwd=%s argv=%s\n' "$PWD" "$*"
printf 'STUB_CALLED argv=%s\n' "$*" >> "${ALEMBIC_STUB_LOG:-/dev/null}"
exit 0
EOF
chmod +x "$OUT/alembic-stub"
```

约定：所有用例都用 `env -i PATH="$PATH" ...` 从**干净环境**启动，`ALEMBIC_BIN` 指向桩，因此**不连任何数据库、不调用真实 alembic**；桩被调用即证明脚本确实走到了 `upgrade head`。

---

## §4 验收证据（原始输出）

### 4.1 `--check`（无任何 Railway 变量注入）仍不执行迁移

```bash
env -i PATH="$PATH" ALEMBIC_BIN=$OUT/alembic-stub bash backend/scripts/railway_release.sh --check
```

```text
[railway-release][WARN]  未检测到任何 Railway 运行时注入变量
[railway-release][WARN]    （RAILWAY_ENVIRONMENT_NAME / RAILWAY_ENVIRONMENT_ID / RAILWAY_PROJECT_ID / RAILWAY_SERVICE_ID / RAILWAY_DEPLOYMENT_ID 均未设置）。
[railway-release][WARN]    判定为本地/非 Railway 运行时，强制 dry-run —— 本次绝不执行迁移。
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = <unset>
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = <unset>
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = enforce（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   RAILWAY_ENVIRONMENT_NAME=<unset>（branch=<unset>）
[railway-release][WARN]  未取到 RAILWAY_ENVIRONMENT_NAME；legacy 模式按历史行为继续走「需要迁移」判定，
[railway-release][WARN]   并请到面板/部署日志核对该变量的实际取值（RDG-01 §3.4）。
[railway-release][ERROR] 分支闸门拒绝执行迁移（fail-closed，阻塞本次部署）。
[railway-release][ERROR]   判定到的环境名 : <unset>
[railway-release][ERROR]   判定到的分支   : <unset>
[railway-release][ERROR]   发布白名单     : release（来自 RAILWAY_RELEASE_BRANCHES）
[railway-release][ERROR]   缺失项         : RAILWAY_GIT_BRANCH 未注入 —— 无法证明本次部署来自发布分支
[railway-release][ERROR]   处置：① 面板把该服务 Trigger Branch 改为发布分支（默认 release），并让发布分支承载迁移；
[railway-release][ERROR]        ② 如确有多个发布分支，在面板设置 RAILWAY_RELEASE_BRANCHES=release,hotfix 覆盖白名单；
[railway-release][ERROR]        ③ 应急回滚：设置 RAILWAY_BRANCH_GATE=off 恢复旧行为（生产迁移照旧执行，风险自担）。
[railway-release][ERROR]   说明：前置脚本未执行 alembic，数据库未被改动。
[railway-release][WARN]  本地安全互锁优先：本次为非 Railway 运行时的自查，闸门结论仅提示，不置非零退出码（仍绝不执行迁移）。
[railway-release] 决策=migrate，但处于 dry-run/check 模式：本次未执行迁移。
[railway-release]   将执行的命令（未运行）：(cd backend && /Users/yuanqingsong/.hermes/profiles/backend/cache/scratch/railguard/alembic-stub upgrade head)
EXIT=0
```

**判定值**：本地互锁生效（`LOCAL_ONLY=1`，强制 dry-run）；分支闸门结论只作告警、不置非零退出码；**未执行迁移**，退出码 0。本地安全互锁未被破坏。

### 4.2 六条用例（逐条原始 stdout + 退出码）

执行器 `run_cases.sh` 的核心形式（每条用例一行，`STUB_CALLS` = 该条用例引起的桩调用次数增量）：

```bash
env -i PATH="$PATH" ALEMBIC_BIN=$STUB ALEMBIC_STUB_LOG=$LOG \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=develop \
  bash backend/scripts/railway_release.sh
```

```text

##### ==== 用例 ① production + release ====
$ env -i PATH="$PATH" ALEMBIC_BIN=<stub> ALEMBIC_STUB_LOG=<log> RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=release bash backend/scripts/railway_release.sh
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = release（归一化: release）
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = enforce（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release] 分支闸门通过：branch 'release' ∈ 发布白名单（release）
[railway-release] 决策=migrate：开始执行数据库迁移（分支 'release' 已通过闸门）。
[STUB-ALEMBIC] cwd=/Volumes/software/new-code/autograph-fix-railway/backend argv=upgrade head
[railway-release] 数据库迁移执行完成（exit=0）。
EXIT=0
STUB_CALLS=1
EXPECT: exit=0 stub_calls=yes | RESULT: PASS

##### ==== 用例 ② production + develop ====
$ env -i PATH="$PATH" ALEMBIC_BIN=<stub> ALEMBIC_STUB_LOG=<log> RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=develop bash backend/scripts/railway_release.sh
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = develop（归一化: develop）
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = enforce（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release][ERROR] 分支闸门拒绝执行迁移（fail-closed，阻塞本次部署）。
[railway-release][ERROR]   判定到的环境名 : production
[railway-release][ERROR]   判定到的分支   : develop
[railway-release][ERROR]   发布白名单     : release（来自 RAILWAY_RELEASE_BRANCHES）
[railway-release][ERROR]   不符项         : RAILWAY_GIT_BRANCH=develop 不在发布白名单内
[railway-release][ERROR]   处置：① 面板把该服务 Trigger Branch 改为发布分支（默认 release），并让发布分支承载迁移；
[railway-release][ERROR]        ② 如确有多个发布分支，在面板设置 RAILWAY_RELEASE_BRANCHES=release,hotfix 覆盖白名单；
[railway-release][ERROR]        ③ 应急回滚：设置 RAILWAY_BRANCH_GATE=off 恢复旧行为（生产迁移照旧执行，风险自担）。
[railway-release][ERROR]   说明：前置脚本未执行 alembic，数据库未被改动。
EXIT=6
STUB_CALLS=0
EXPECT: exit=6 stub_calls=no | RESULT: PASS

##### ==== 用例 ③ production + 无分支变量 ====
$ env -i PATH="$PATH" ALEMBIC_BIN=<stub> ALEMBIC_STUB_LOG=<log> RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test bash backend/scripts/railway_release.sh
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = <unset>
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = enforce（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release][ERROR] 分支闸门拒绝执行迁移（fail-closed，阻塞本次部署）。
[railway-release][ERROR]   判定到的环境名 : production
[railway-release][ERROR]   判定到的分支   : <unset>
[railway-release][ERROR]   发布白名单     : release（来自 RAILWAY_RELEASE_BRANCHES）
[railway-release][ERROR]   缺失项         : RAILWAY_GIT_BRANCH 未注入 —— 无法证明本次部署来自发布分支
[railway-release][ERROR]   处置：① 面板把该服务 Trigger Branch 改为发布分支（默认 release），并让发布分支承载迁移；
[railway-release][ERROR]        ② 如确有多个发布分支，在面板设置 RAILWAY_RELEASE_BRANCHES=release,hotfix 覆盖白名单；
[railway-release][ERROR]        ③ 应急回滚：设置 RAILWAY_BRANCH_GATE=off 恢复旧行为（生产迁移照旧执行，风险自担）。
[railway-release][ERROR]   说明：前置脚本未执行 alembic，数据库未被改动。
EXIT=5
STUB_CALLS=0
EXPECT: exit=5 stub_calls=no | RESULT: PASS

##### ==== 用例 ④ staging + develop ====
$ env -i PATH="$PATH" ALEMBIC_BIN=<stub> ALEMBIC_STUB_LOG=<log> RAILWAY_ENVIRONMENT_NAME=staging RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=develop bash backend/scripts/railway_release.sh
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = staging
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = develop（归一化: develop）
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = enforce（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'staging' ∈ 非生产名单（staging develop dev preview test qa）
[railway-release] 决策=skip：环境 'staging' 判定为非生产，跳过数据库迁移（仅记录，不阻塞部署）。
EXIT=0
STUB_CALLS=0
EXPECT: exit=0 stub_calls=no | RESULT: PASS

##### ==== 用例 ⑤ production + release + 白名单 release,hotfix ====
$ env -i PATH="$PATH" ALEMBIC_BIN=<stub> ALEMBIC_STUB_LOG=<log> RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=release RAILWAY_RELEASE_BRANCHES=release,hotfix bash backend/scripts/railway_release.sh
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = release（归一化: release）
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release hotfix (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = enforce（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release] 分支闸门通过：branch 'release' ∈ 发布白名单（release hotfix）
[railway-release] 决策=migrate：开始执行数据库迁移（分支 'release' 已通过闸门）。
[STUB-ALEMBIC] cwd=/Volumes/software/new-code/autograph-fix-railway/backend argv=upgrade head
[railway-release] 数据库迁移执行完成（exit=0）。
EXIT=0
STUB_CALLS=1
EXPECT: exit=0 stub_calls=yes | RESULT: PASS

##### ==== 用例 ⑥ production + hotfix + 白名单 release,hotfix ====
$ env -i PATH="$PATH" ALEMBIC_BIN=<stub> ALEMBIC_STUB_LOG=<log> RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=hotfix RAILWAY_RELEASE_BRANCHES=release,hotfix bash backend/scripts/railway_release.sh
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = hotfix（归一化: hotfix）
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release hotfix (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = enforce（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release] 分支闸门通过：branch 'hotfix' ∈ 发布白名单（release hotfix）
[railway-release] 决策=migrate：开始执行数据库迁移（分支 'hotfix' 已通过闸门）。
[STUB-ALEMBIC] cwd=/Volumes/software/new-code/autograph-fix-railway/backend argv=upgrade head
[railway-release] 数据库迁移执行完成（exit=0）。
EXIT=0
STUB_CALLS=1
EXPECT: exit=0 stub_calls=yes | RESULT: PASS
```

**逐条判定汇总**：

| 用例 | 期望 | 实测 | 结论 |
|---|---|---|---|
| ① production + release | 执行迁移（桩 1 次）、exit 0 | 桩 1 次、exit 0 | ✅ |
| ② production + develop | 不迁移、exit ≠ 0 | 桩 0 次、exit 6 | ✅ |
| ③ production + 无分支变量 | fail-closed（本卡选择） | 桩 0 次、exit 5 | ✅ |
| ④ staging + develop | 不迁移、exit 0 | 桩 0 次、exit 0 | ✅ |
| ⑤ production + release + 白名单 `release,hotfix` | 执行迁移 | 桩 1 次、exit 0 | ✅ |
| ⑥ production + hotfix + 白名单 `release,hotfix` | 执行迁移 | 桩 1 次、exit 0 | ✅ |

### 4.3 变异验证（证明用例②对缺陷有鉴别力）

变异方式：**只改一个默认值**，把闸门默认从 `enforce` 改回「不检查分支」（即加固前语义），其余代码不动：

```diff
- BRANCH_GATE="${RAILWAY_BRANCH_GATE:-enforce}"
+ BRANCH_GATE="${RAILWAY_BRANCH_GATE:-off}"   # <-- MUTANT
```

变异体上重跑用例②（`production` + `develop`）的原始输出：

```text
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = develop（归一化: develop）
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = off（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release][WARN]  分支闸门已关闭（RAILWAY_BRANCH_GATE=off）：不检查分支，等同加固前的历史行为。
[railway-release] 决策=migrate：开始执行数据库迁移（分支 'develop' 已通过闸门）。
[STUB-ALEMBIC] cwd=/Volumes/software/new-code/autograph-fix-railway/backend argv=upgrade head
[railway-release] 数据库迁移执行完成（exit=0）。
EXIT=0
```

| 版本 | `RAILWAY_BRANCH_GATE` 判定值 | 决策 | 桩调用 | 退出码 |
|---|---|---|---|---|
| 加固后（本提交） | `enforce` | 拒绝迁移（`GATE=block-branch`） | 0 | **6** |
| 变异体（闸门默认关闭） | `off` | `migrate` | 1（`upgrade head`） | **0** |

**结论**：用例②对缺陷有鉴别力（闸门一旦失效立即由 6/不迁移翻转为 0/迁移）。

**变异已完全还原**：还原后 `sha256(backend/scripts/railway_release.sh)` = `6aaf1f6957836bc144fbc445e7eb643d2ba5cf4dcb05b8381a1092beba9467a0`，与变异前逐字节一致（无残留）。

### 4.4 回滚开关与应急开关实测

回滚开关（恢复加固前行为，`production` + `develop` 又变成执行迁移）：

```text
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = develop（归一化: develop）
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = off（缺分支处置=block）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release][WARN]  分支闸门已关闭（RAILWAY_BRANCH_GATE=off）：不检查分支，等同加固前的历史行为。
[railway-release] 决策=migrate：开始执行数据库迁移（分支 'develop' 已通过闸门）。
[STUB-ALEMBIC] cwd=/Volumes/software/new-code/autograph-fix-railway/backend argv=upgrade head
[railway-release] 数据库迁移执行完成（exit=0）。
EXIT=0
```

缺分支应急放行（`RAILWAY_BRANCH_GATE_MISSING=allow`，fail-open，仅用于面板确实不注入该变量时）：

```text
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
[railway-release]   RAILWAY_PROJECT_NAME     = <unset>
[railway-release]   RAILWAY_SERVICE_NAME     = <unset>
[railway-release]   RAILWAY_GIT_BRANCH       = <unset>
[railway-release]   RAILWAY_GIT_COMMIT_SHA   = <unset>
[railway-release]   RAILWAY_RELEASE_MODE     = legacy (RAILWAY_RELEASE_MODE)
[railway-release]   发布分支白名单           = release (RAILWAY_RELEASE_BRANCHES)
[railway-release]   RAILWAY_BRANCH_GATE      = enforce（缺分支处置=allow）
[railway-release]   DATABASE_TYPE            = <unset>
[railway-release]   DATABASE_URL 前缀(脱敏)  = <unset>
[railway-release][WARN]  DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release][WARN]  RAILWAY_GIT_BRANCH 未注入（RAILWAY_BRANCH_GATE_MISSING=allow ⇒ 应急放行，fail-open）：本次按历史行为继续。
[railway-release] 决策=migrate：开始执行数据库迁移（分支 '' 已通过闸门）。
[STUB-ALEMBIC] cwd=/Volumes/software/new-code/autograph-fix-railway/backend argv=upgrade head
[railway-release] 数据库迁移执行完成（exit=0）。
EXIT=0
```

### 4.5 自测脚本（一条命令可复跑）

```bash
bash backend/scripts/tests/test_railway_release.sh
```

用例汇总行（完整原始输出已随本报告落盘，脚本本身逐条断言退出码与桩调用次数）：

```text
===== missing-railway-vars（exit=0，stub 调用=0）=====
===== missing-railway-vars-check（exit=0，stub 调用=0）=====
===== production-release（exit=0，stub 调用=1）=====
===== production-develop（exit=6，stub 调用=0）=====
===== production-missing-branch（exit=5，stub 调用=0）=====
===== production-gate-off（exit=0，stub 调用=1）=====
===== staging（exit=0，stub 调用=0）=====
===== strict-missing-name（exit=3，stub 调用=0）=====
===== strict-unknown-name（exit=4，stub 调用=0）=====
===== whitelist-block-develop（exit=6，stub 调用=0）=====
===== whitelist-allow-hotfix（exit=0，stub 调用=1）=====
===== production-dry-run（exit=0，stub 调用=0）=====
===== 汇总 =====
全部用例通过：只有 production + 发布白名单分支调用桩；其余一律不调用桩。
```

### 4.6 静态与范围校验

| 校验项 | 命令 | 结果 |
|---|---|---|
| 脚本语法 | `bash -n backend/scripts/railway_release.sh` | ✅ 通过 |
| 保持 `set -euo pipefail` | `grep -n 'set -euo pipefail'` | ✅ 第 62 行（仍在脚本顶部、任何逻辑之前） |
| `railway.json` 合法 | `python3 -m json.tool railway.json` | ✅ 通过 |
| `deploy.releaseCommand` 未改动 | `grep -n releaseCommand railway.json` | ✅ 仍为 `"bash backend/scripts/railway_release.sh"` |
| 脚本无密钥/连接串明文 | `grep -nEi '(password\|passwd\|secret\|api[_-]?key\|token\|BEGIN .*PRIVATE)'` | ✅ 无命中 |
| `DATABASE_URL` 只打印前缀 | `grep -n DATABASE_URL` | ✅ 仅做 `case` 前缀判定后打印 `postgresql://` / `postgres://` / `sqlite:` / `<unset>` / `<other-非标准前缀>` |
| `backend/alembic/versions/**` 零差异 | `git diff --stat HEAD -- backend/alembic/versions/` | ✅ 空 |
| `backend/alembic/env.py` 未改 | 同上命令含 `backend/alembic/env.py` | ✅ 空 |
| `frontend/**` 未改 | 同上含 `frontend/` | ✅ 空 |
| `backend/tests/**` 未改 | 同上含 `backend/tests/` | ✅ 空 |
| 本次提交文件仅 3 个 | `git diff --cached --name-only` | ✅（见 §3） |

---

## §5 关键未知项：`RAILWAY_GIT_BRANCH` 在 pre-deploy 阶段是否可得

这一项**无法在本机自证**：本机 `railway status` → `Unauthorized`，无 `RAILWAY_TOKEN`，面板侧事实一律不可自证。以下只陈述**查证到的官方文档原文**与由此推出的风险，**不臆造**该变量在 pre-deploy 阶段一定可得。

### 5.1 官方文档原文（2026-11-07 实测抓取，`curl` HTTP 200）

1. `https://docs.railway.com/variables/reference`：
   - Railway-provided variables 段：「Railway provides the following additional system environment variables to all builds and deployments.」其中包含 `RAILWAY_ENVIRONMENT_NAME`（"The environment name of the service instance."）。
   - **Git variables 段的小标题说明**：「These variables are provided if the deploy originated from a GitHub trigger.」——`RAILWAY_GIT_BRANCH`（"The branch that triggered the deployment. Example: `main`"）在此段内。
2. `https://docs.railway.com/deployments/pre-deploy-command`：
   - 「Pre-deploy commands execute between building and deploying your application… They execute within your private network and **have access to your application's environment variables**.」
   - 「If your command fails, it will not be retried and **the deployment will not proceed**.」——这是 fail-closed 生效的机制依据（非零退出码 ⇒ 部署不继续）。

### 5.2 由此推出的风险与处置（**未解决项，需面板侧实证**）

| 风险 | 说明 | 处置（已内置） |
|---|---|---|
| R1：Git 变量在 pre-deploy 阶段未注入 | 文档只说 pre-deploy「可访问应用环境变量」，未逐条列举 Git 变量；`RAILWAY_GIT_BRANCH` 属于「GitHub trigger 提供」的一组 | 默认 fail-closed（退出码 5，部署被阻塞）。**不会静默误迁移**，且首次部署日志就会打印 `RAILWAY_GIT_BRANCH = <unset>` 一行，便于立即发现 |
| R2：生产服务 Source 是 **Gitee**（前置文档记载 `origin` = Gitee、`github` = GitHub，面板到底连哪个尚未确认） | Git 变量按文档只在 **GitHub trigger** 下提供；Gitee 触发可能没有该变量 | 同上：会阻塞并立即可见。应急解封：`RAILWAY_BRANCH_GATE_MISSING=allow`（fail-open，恢复到加固前行为），**或**先按 §7 完成面板 Trigger Branch 改造 |
| R3：`railway.json` Config-as-Code 时效 | 该补丁基于 `railway.json`，2026-12-01 后 Config-as-Code 停止读取（RDG-01 §6 已提示） | 属既有约束，本卡不改变；到期需迁到 `.railway/railway.ts` |

> **未做**：本卡**没有**、也**不能**在真实 Railway 上验证 R1/R2（无凭据、且不允许触发生产部署）。因此报告不宣称「已验证该变量可用」。首次生产部署后请把日志里 `RAILWAY_GIT_BRANCH` 的实际值回填给编排方；若为 `<unset>`，按 §5.2 处置并考虑把防线前移到面板（Trigger Branch）。

---

## §6 「分支变量缺失」两种方案的利弊与选择

| 维度 | 方案 A：fail-closed（**本卡默认实现**，`RAILWAY_BRANCH_GATE_MISSING=block`） | 方案 B：fail-open（`RAILWAY_BRANCH_GATE_MISSING=allow`，等同加固前） |
|---|---|---|
| 缺分支变量时的行为 | 拒绝迁移，退出码 5，**部署被阻塞** | 执行迁移，退出码 0 |
| 安全性 | 高：无法证明来源分支时不迁移，杜绝「未知来源分支迁移生产」 | 低：任何人（含用错远端、面板改坏变量）都能触发生产迁移 |
| 可用性 | 若 R1/R2 成立（变量真不可得），**所有生产部署会被阻塞**，直到用户改面板或设开关 | 不阻塞，但保护等于没做 |
| 可观测性 | 阻塞 + 日志明确写出「缺失项：`RAILWAY_GIT_BRANCH` 未注入」，问题立即暴露 | 静默按旧行为跑，问题被掩盖 |
| 恢复成本 | 一次面板变量设置（`RAILWAY_BRANCH_GATE_MISSING=allow`）或改 Trigger Branch 即可解除 | 无 |
| 与「不改变生产迁移能力」的关系 | 生产迁移能力不丢：分支在白名单内照常迁移（用例①⑤⑥） | 不丢，但闸门形同虚设 |

**我的选择**：方案 A（fail-closed）。理由：

1. 本卡的**目标**就是让「来源不明的部署不得迁移生产」；方案 B 在缺变量时等同于没加固。
2. 失败模式**可见且可逆**：阻塞会立刻在部署日志/面板暴露，且有一键放行开关（§4.4 已实测 exit 0 + 迁移）。
3. 与既有 `strict` 设计取向一致（脚本对未知环境名在 strict 模式下同样「宁可阻塞，不静默跳过」）。

**代价（必须明说）**：这**改变了「变量缺失 ⇒ 迁移」的旧生产语义**。若 R1/R2 成立，合并后第一次生产部署大概率被阻塞——这是有意的安全默认值，但**合并前必须让用户知道**，并预先准备好两条恢复路径（面板改 Trigger Branch / 设 `RAILWAY_BRANCH_GATE_MISSING=allow`）。实测证据：fail-closed = §4.2 用例③（exit 5、桩 0 次）；fail-open 开关 = §4.4 第二段（exit 0、桩 1 次）。

---

## §7 面板侧仍需用户做的动作（本卡不能替代）

> ⚠️ 本卡**只做代码侧加固**。代码闸门是「兜底」不是「正解」：它只能让误触发的部署**失败**，不能阻止误触发本身发生。真正的隔离必须由用户在 Railway 面板完成。

| # | 动作 | 在哪 | 期望结果 | 怎么确认 |
|---|---|---|---|---|
| 1 | **把生产服务 Trigger Branch 改为 `release`** | 面板 → 生产服务 → Settings → Source → Trigger Branch | 生产只在 `release` push 时部署 | 面板显示 `release`；`develop` push 不再产生生产部署记录 |
| 2 | 建 `release` 分支（若尚不存在） | GitHub 或 Gitee（**以面板 Source 实际指向的远端为准**） | `release` 存在并承载发布 | `git ls-remote --heads <remote> release` 有输出 |
| 3 | 顺序：**先改 Trigger Branch，再建 `release`** | 同上 | 反过来做，建分支那次 push 可能直接触发一次生产部署 | 见 RDG-01/操作清单 |
| 4 | 确认 Source 是 GitHub 还是 Gitee | 面板 → Settings → Source | 决定第 2 步在哪个远端建分支，也决定 `RAILWAY_GIT_BRANCH` 是否可得（§5） | 面板显示的 repo URL 原文 |
| 5 | 首次部署后回填日志 | 面板 → Deployments → 该次部署日志 | 看到 `[railway-release] RAILWAY_GIT_BRANCH = release` | 把该行值回报；若 `<unset>` 见 §5.2 |
| 6 | 核对 DB 变量（沿用既有清单） | 面板 → Variables | `DATABASE_URL` 为 postgres 前缀，无显式 `DATABASE_TYPE=sqlite` | 部署日志的「`DATABASE_URL 前缀(脱敏)`」一行 |
| 7 | 知道应急开关 | 面板 → Variables | `RAILWAY_BRANCH_GATE=off`（全放行）/ `RAILWAY_BRANCH_GATE_MISSING=allow`（仅缺分支放行） | 属于回滚路径，勿长期设置 |

---

## §8 legacy 回滚路径（两个层次，均无需改代码）

| 层次 | 操作 | 效果 | 实测 |
|---|---|---|---|
| 行为级（首选，最快） | 面板设置 `RAILWAY_BRANCH_GATE=off` | 分支闸门不检查，完全回到加固前行为（生产 + 任意分支 ⇒ 迁移），保留环境判定与本地互锁 | §4.4 第一段：`production` + `develop` + `off` ⇒ 桩 1 次、exit 0 |
| 部分放行 | 面板设置 `RAILWAY_BRANCH_GATE_MISSING=allow` | 只在「分支变量缺失」时放行；分支存在但不在白名单仍拦截 | §4.4 第二段：无分支 + `allow` ⇒ 桩 1 次、exit 0 |
| 代码级 | `git revert 0aa882f2` | 回到 RDG-02 版脚本（只判环境） | 代码 revert，注意推到触发分支会引发一次部署 |

---

## §9 声明

- ✅ **未合并 develop**、**未推远端**（本地分支 `fix/railway-guard-branch-gate-20261107` 上提交，`git status` 干净）。
- ✅ **未触碰 Railway 面板**（本机无凭据，未执行任何 Railway CLI 写操作）。
- ✅ **未执行任何生产迁移**（全程 `ALEMBIC_BIN` 指向桩，桩只会 `printf`；无任何真实 alembic 调用，无任何数据库连接）。
- ✅ 未改动 `railway.json`、`backend/alembic/env.py`、`backend/alembic/versions/**`、`frontend/**`、`backend/tests/**`。
- ✅ 代码提交 `0aa882f2` 仅包含 §3 列出的 3 个文件（本报告在第 2 个提交中单独入库）；未使用 `git add .` / `git add -A` / `git commit -a` / `amend`。
- ⚠️ **未验证**：`RAILWAY_GIT_BRANCH` 在 pre-deploy 阶段的真实可用性（§5），以及面板 Trigger Branch 现状——两者都需要面板凭据，均未凭猜测断言。
