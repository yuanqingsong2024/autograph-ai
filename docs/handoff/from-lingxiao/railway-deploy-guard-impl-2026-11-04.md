# 后端交接 - RDG-02 · Railway 部署防误触发：代码侧改动（PR 不合并）

- 日期：2026-11-04
- 角色：backend（雷霆）
- 任务：Kanban `t_8b406bbf`（RDG-02）
- 上游方案：RDG-01 `docs/handoff/from-lingxiao/railway-deploy-guard-现状与方案-2026-11-04.md`（推荐 (a) 分支/环境隔离，本文档实现 RDG-01 §5 P3 允许的 (b) 过渡补丁代码现成品，**不改变生产语义**）
- 分支：`feat/railway-deploy-guard-20261104`（独立 worktree `/Volumes/software/new-code/autograph-railway-guard`）
- PR：<https://github.com/yuanqingsong2024/autograph-ai/pull/5>（base=`develop`，**OPEN，未合并**）
- **未触发部署、未跑生产迁移**（自证见 §6）

---

## 1. 改动文件清单（`git diff --stat github/develop...HEAD`）

```
 backend/scripts/railway_release.sh            | 200 ++++++++++++++++++++++++++
 backend/scripts/tests/test_railway_release.sh |  93 ++++++++++++
 docs/deploy/railway-release-guard.md          |  79 ++++++++++
 railway.json                                  |   2 +-
 4 files changed, 373 insertions(+), 1 deletion(-)
```

| 文件 | 改动摘要 |
|---|---|
| `railway.json` | `deploy.releaseCommand` 改为 `bash backend/scripts/railway_release.sh`（唯一一行改动） |
| `backend/scripts/railway_release.sh` | 新增守卫脚本：按 `RAILWAY_ENVIRONMENT_NAME` 判定生产/非生产；`set -euo pipefail`；本地安全互锁（无 Railway 运行时变量 ⇒ 强制 dry-run）；strict 模式 fail-closed；日志打印 `RAILWAY_GIT_BRANCH`/`RAILWAY_GIT_COMMIT_SHA`/脱敏 DB 目标 |
| `backend/scripts/tests/test_railway_release.sh` | 新增自测：6 个场景，`ALEMBIC_BIN` 全程注入桩，不连生产 |
| `docs/deploy/railway-release-guard.md` | 新增落地说明：方案关系、面板配套操作、回滚、环境变量清单 |

未改动（自证见 §5）：`backend/alembic/env.py`、`backend/alembic/versions/**`、`pricing.json`、任何 `.env*`、`main`/`master`、无新增迁移。

## 2. `deploy.releaseCommand` 新内容（全文引用）

```json
"releaseCommand": "bash backend/scripts/railway_release.sh",
```

`railway.json` 全量（改动后，`python3 -m json.tool railway.json` 通过）：

```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS",
    "nixpacks": {
      "env": {
        "PYTHON_VERSION": "3.12"
      }
    }
  },
  "deploy": {
    "releaseCommand": "bash backend/scripts/railway_release.sh",
    "numReplicas": 1,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

判定模型（脚本头注释 + `docs/deploy/railway-release-guard.md` 均有全文）：

- `RAILWAY_ENVIRONMENT_NAME` ∈ 生产名单（默认 `production`）⇒ `cd backend && alembic upgrade head`，**生产语义与现状一致**；
- ∈ 非生产名单（默认 `staging develop dev preview test qa`）⇒ 跳过迁移、仅记录；
- 环境名缺失/未知名：legacy 模式（默认）按历史行为执行迁移并大声告警（消除 RDG-01 指出的「生产静默跳过迁移」风险）；strict 模式（`RAILWAY_RELEASE_MODE=strict`）拒绝执行并退出 3/4；
- **本地安全互锁**：`RAILWAY_ENVIRONMENT_NAME`/`RAILWAY_ENVIRONMENT_ID`/`RAILWAY_PROJECT_ID`/`RAILWAY_SERVICE_ID`/`RAILWAY_DEPLOYMENT_ID` 全缺失 ⇒ 判定非 Railway 运行时，强制 dry-run，**绝不执行迁移**；
- 失败可读：`trap ERR` 打印 行号 / mode / 环境 / 分支 / 决策；`RAILWAY_GIT_BRANCH`/`RAILWAY_GIT_COMMIT_SHA` 打印进部署日志，供面板核对部署来源；
- 已知陷阱（RDG-01 §1.9，env.py 缺陷已修）：脚本不碰 `env.py`，仅脱敏打印 `DATABASE_TYPE` 与 `DATABASE_URL` 前缀，并对「`DATABASE_TYPE=sqlite` + postgres 前缀 URL」大声告警，供面板日志核对。

## 3. 本地自测（真实输出，未连生产，全程桩）

### 3.1 必需三场景 + 增强场景（`bash backend/scripts/tests/test_railway_release.sh`）

**① 变量缺失（无 Railway 变量）** → exit=0，强制 dry-run，桩未被调用：

```
[railway-release][WARN]  未检测到任何 Railway 运行时注入变量
[railway-release][WARN]    （RAILWAY_ENVIRONMENT_NAME / RAILWAY_ENVIRONMENT_ID / RAILWAY_PROJECT_ID / RAILWAY_SERVICE_ID / RAILWAY_DEPLOYMENT_ID 均未设置）。
[railway-release][WARN]    判定为本地/非 Railway 运行时，强制 dry-run —— 本次绝不执行迁移。
[railway-release] 环境自查:
[railway-release]   RAILWAY_ENVIRONMENT_NAME = <unset>
…
[railway-release] 决策=migrate，但处于 dry-run/check 模式：本次未执行迁移。
[railway-release]   将执行的命令（未运行）：(cd backend && /var/folders/.../alembic-stub upgrade head)
```

**② 判定为 production** → exit=0，走迁移分支（由桩替代真实 alembic，正好 1 次调用）：

```
[railway-release]   RAILWAY_ENVIRONMENT_NAME = production
…
[railway-release]   环境名 'production' ∈ 生产名单（production）
[railway-release] 决策=migrate：开始执行数据库迁移（行为与历史 releaseCommand 一致）。
[railway-release] 数据库迁移执行完成（exit=0）。
```

**③ 判定为非 production（staging）** → exit=0，跳过迁移、桩未被调用：

```
[railway-release]   RAILWAY_ENVIRONMENT_NAME = staging
…
[railway-release]   环境名 'staging' ∈ 非生产名单（staging develop dev preview test qa）
[railway-release] 决策=skip：环境 'staging' 判定为非生产，跳过数据库迁移（仅记录，不阻塞部署）。
```

**增强**：strict 模式缺失名 → exit=3（`ERROR 未取到 Railway 官方注入变量 RAILWAY_ENVIRONMENT_NAME… 拒绝执行迁移`）；strict 模式未知名（`Production`）→ exit=4（`拒绝执行迁移（宁可阻塞部署，不做静默跳过）`）；production + `--dry-run` → exit=0 且桩未被调用。

测试收尾断言：

```
===== 迁移执行证明 =====
missing-railway-vars/staging/strict/--dry-run 均未调用桩；只有 production 正常分支调用一次桩。
本测试从未调用真实 alembic；ALEMBIC_BIN 全程注入本地桩。
全部 Railway release guard 自测通过。TEST_EXIT=0
```

### 3.2 证明「任何情况下都不会在本地真的执行迁移」

1. **无 Railway 变量本地裸跑**（非测试桩、无任何注入，真实环境）：
   ```
   $ bash backend/scripts/railway_release.sh --check; echo "exit=$?"
   …
   判定为本地/非 Railway 运行时，强制 dry-run —— 本次绝不执行迁移。
   exit=0
   ```
   且 `database/autograph_ai.db` 的 mtime 前后不变（`1792951184 = 1792951184`）⇒ 本地未触碰数据库。
2. 测试全程 `ALEMBIC_BIN` 注入本地桩；真实 `alembic` 二进制从未被调用。

## 4. 验收对照

- [x] 独立 worktree + 新分支 `feat/railway-deploy-guard-20261104`；主仓 develop 未被切分支（详见 §6）
- [x] `railway.json` 合法 JSON（`python3 -m json.tool railway.json` 通过）；releaseCommand 新内容见 §2 全文
- [x] 新脚本 `set -euo pipefail`，分支逻辑清晰，错误信息含 环境/分支/变量名（§3 输出可见）
- [x] 本地自测覆盖「变量缺失 / production / 非 production」并贴真实输出（§3.1）
- [x] 已证明本地不真执行迁移（§3.2：互锁 + 桩 + DB mtime 不变）
- [x] PR 已创建，base=`develop`，OPEN、非 draft、未合并：
  `{"baseRefName":"develop","headRefName":"feat/railway-deploy-guard-20261104","isDraft":false,"mergedAt":null,"number":5,"state":"OPEN","url":"https://github.com/yuanqingsong2024/autograph-ai/pull/5"}`
- [x] 改动文件清单见 §1，未超授权范围
- [x] `main`/`master` 未触碰（§6）
- [x] 未触发部署、未跑生产迁移（§6）
- [x] 无密钥明文、无 `.env*` 改动（§6）
- [x] 本实现报告已写入指定路径

## 5. 未改动项自证命令

```bash
# 提交内容不含 .env* / alembic/versions / pricing.json
git show --stat --format='%h %s' HEAD | grep -E '\.env|alembic/versions|pricing.json'
# 输出：无（提交仅 4 个文件）

# 未改 env.py（文件与 develop 相同）
git diff --stat github/develop...HEAD -- backend/alembic/env.py      # 无输出
```

## 6. 边界自证（未触发部署 / 未污染 / 未碰 main/master / 未改 .env*）

```bash
$ git ls-remote --heads github develop
91de2e44bb30c3f12f6d9c5710b72a994ec37841	refs/heads/develop   # develop 未被我推进（与开工时一致）
$ git ls-remote --heads github | grep -E 'refs/heads/(main|master)' ; echo "rc=$?"
rc=1   # GitHub 无 main/master；本次也未创建/推送任何 main/master
$ git branch --show-current   # 主仓 /Volumes/software/new-code/autograph.ai
develop                         # 主仓仍停在 develop，未被切分支
$ git status --short           # 主仓
?? analysis/… ?? docs/…        # 仅 untracked 同行文档；无 modified tracked 文件（主仓未被污染）
```

- **未触发部署**：仅 `git push github feat/railway-deploy-guard-20261104` 推送新 feature 分支，未推送 develop；Railway 即使 watch `develop` 也不会因该分支触发。GitHub Actions 侧，CI workflow 对 feat 分支 push/PR 有运行（`event=push|pull_request`，name=CI），属仓库 CI 非 Railway 部署；仓库无 Railway 部署 workflow（deploy-crawler 的 deploy job 以 `refs/heads/main` 为条件，GitHub 无 main ⇒ 永不执行，RDG-01 §1.7 已证）。未运行 `railway up/redeploy/run`、未 `railway login`、未运行 `alembic upgrade`。
- **未跑生产迁移**：无 Railway 凭据（`railway status`=Unauthorized）；本地仅以上述 dry-run + 桩测试，DB mtime 未变（§3.2）。
- **无 `.env*` 改动**：未读未写任何 `.env*`；提交文件清单无 `.env*`；本文档无密钥明文（DB 连接串仅打印前缀）。

## 7. 风险 / 待拍板项

1. **该 PR 依赖 `releaseCommand` 字段被 Railway 兼容读取**（RDG-01 §7.2：现行字段为 `preDeployCommand`，旧字段兼容性需面板日志核对）。合并后首次部署看日志是否出现 `[railway-release]` 前缀输出即可判定。
2. **`railway.json` 将在 2026-12-01 停止被读取（Config as Code 硬截止，RDG-01 §6）**：本补丁是过渡期止血，需在截止前迁到 `.railway/railway.ts`（建议单开卡）。
3. **推荐方案 (a) 未落地**：本 PR 只解决「非生产误跑迁移」，不阻止 develop 误上生产；生产 Trigger Branch 改发布分支仍需用户在面板操作 + 指挥官拍板分支模型。
4. **未做项**：`backend/alembic/env.py` 逻辑未改（RDG-01 §1.9 已证该缺陷已修复，脚本仅打印告警检查）；未新增迁移；未改面板；未合 PR（待拍板）。