# Railway 部署防误触发 —— 代码侧落地说明（RDG-02）

> 上游方案：`docs/handoff/from-lingxiao/railway-deploy-guard-现状与方案-2026-11-04.md`（RDG-01）
> 实现分支：`feat/railway-deploy-guard-20261104`（PR 待拍板，**未合并**）
> 日期：2026-11-04

## 1. 本 PR 改了什么

| 文件 | 改动 | 说明 |
|---|---|---|
| `railway.json` | `deploy.releaseCommand` 改为 `bash backend/scripts/railway_release.sh` | 一行接线，生产语义不变（见 §2） |
| `backend/scripts/railway_release.sh` | 新增守卫脚本 | 按 `RAILWAY_ENVIRONMENT_NAME` 决定是否跑迁移；`set -euo pipefail`；本地安全互锁 |
| `backend/scripts/tests/test_railway_release.sh` | 新增自测脚本 | 全覆盖「变量缺失 / production / 非 production」，只用桩 |
| `docs/deploy/railway-release-guard.md` | 本文档 | 方案说明 + 面板配套操作 + 回滚 |

未改动：`backend/alembic/env.py`、`backend/alembic/versions/**`、`pricing.json`、`.env*`、`main`/`master`。

## 2. 为什么这样改（与 RDG-01 的关系）

RDG-01 推荐方案 (a)（面板分支/环境隔离：生产只 watch 发布分支）—— 那是**首选、长期有效**的
方案，但它是面板操作，本机无权执行、也无法用代码 diff 交付，且需用户先行拍板分支模型。

RDG-01 同时给出 (b)（releaseCommand 环境判断）作为 **P3 过渡止血补丁**（< 1 个月，随
2026-12-01 Config-as-Code 硬截止失效），且仅当 P2 暂时做不了时启用。

本 PR 交付的就是 (b) 的**代码现成品**：`railway.json` 只改一行，守卫脚本对
RDG-01 指出的 (b) 两大缺陷做了加固：

- **「环境名静默失配 ⇒ 生产不跑迁移」**：本脚本在环境名缺失或不在名单时，`legacy` 模式
  **按历史行为执行迁移**（不会静默跳过生产），`strict` 模式则直接报错阻塞（退出码 3/4）；
  另将 `RAILWAY_GIT_BRANCH` / `RAILWAY_GIT_COMMIT_SHA` 打印进部署日志，供面板核对
  「这次部署来自哪个分支」（即 RDG-01 §3.2/§3.4 需要人工确认的两项，日志化后可自查）。
- **「只挡迁移不挡部署」**：这不是本脚本能解决的，必须等 (a) 落地；所以本 PR 只是过渡补丁，
  **合并前请先完成 §3 的面板配套操作**，并评估 2026-12-01 Config-as-Code 迁移（RDG-01 §6）。

生产语义：环境中 `RAILWAY_ENVIRONMENT_NAME` 为 `production`（大小写不敏感，见 §8；或缺失/未知名，
legacy 模式）⇒ `cd backend && alembic upgrade head`，与现状完全一致。

## 3. 合并本 PR 前的面板配套操作（用户操作，未完成前请勿合并）

1. **确认环境名真实取值**：脚本依赖的 `RAILWAY_ENVIRONMENT_NAME` 是官方注入变量
   （docs.railway.com/variables/reference，RDG-01 §7.3）。合并后看一次部署日志里
   `RAILWAY_ENVIRONMENT_NAME = ...` 这一行：若是 `production`，行为不变；若其它值，
   `legacy` 模式仍会跑迁移（安全侧），但要把它加进 `RAILWAY_NON_PROD_ENVS` 才不跑。
2. **推荐先做 (a)**（RDG-01 §5）：面板把生产服务 Trigger Branch 改为发布分支
   （建 `main` 的注意顺序见 RDG-01 §4 方案 (a) 缺点 2），develop 不再自动上生产。
   (a) 落地后，本脚本只是冗余兜底，可保留。
3. **核对 DB 变量**（RDG-01 §3.5）：确认 `DATABASE_URL` 为 postgres 前缀、没有显式
   `DATABASE_TYPE=sqlite`。合并后每个部署日志都会打印脱敏的 `DATABASE_URL 前缀` 一行，
   便于持续核对。
4. **接受时效性**：本补丁基于 `railway.json`，2026-12-01 后 Config-as-Code 停止读取
   （RDG-01 §6），到期必须迁到 `.railway/railway.ts`，不能把本 PR 当永久方案。

## 4. 回滚

- 代码侧：`git revert` 本 PR（releaseCommand 恢复为 `cd backend && alembic upgrade head`）。
  注意：回滚推送到 develop 会触发一次部署。
- 行为侧：本脚本在 `legacy` 模式下对生产的行为与历史完全一致，即使回滚前忘记处理，
  生产语义也不变。

## 5. 本地自测

```bash
bash backend/scripts/tests/test_railway_release.sh
```

覆盖：①无 Railway 变量（本地互锁 dry-run，含 `--check`）②production + release 执行迁移
③production + develop 被分支闸门拦截（exit 6）④production + 缺 `RAILWAY_GIT_BRANCH`（exit 5）
⑤`RAILWAY_BRANCH_GATE=off` 回滚开关恢复旧行为 ⑥staging 跳过 ⑦/⑧strict 缺名/未知名（exit 3/4）
⑨/⑩白名单覆盖 `release,hotfix` 的拦截与放行 ⑪production + `--dry-run`
⑫~⑱环境名大小写（`Production`/`PRODUCTION` 判生产、`Staging` 判非生产、自定义名单同样忽略大小写、
环境名归一化不短路分支闸门、分支名仍大小写敏感）。全程注入桩 `ALEMBIC_BIN`，**不连生产库、不调真实
alembic**。执行后也会在仓库根跑一次 `bash backend/scripts/railway_release.sh --check` 验证
本地互锁（本机无 Railway 变量 ⇒ 必为 dry-run）。

## 6. 环境变量清单（官方核实）

| 变量 | 来源 | 用途 |
|---|---|---|
| `RAILWAY_ENVIRONMENT_NAME` | docs.railway.com/variables/reference | 判环境唯一依据 |
| `RAILWAY_GIT_BRANCH` / `RAILWAY_GIT_COMMIT_SHA` | git 集成注入（官方："provided if the deploy originated from a GitHub trigger"） | 分支闸门判定 + 日志留痕 |
| `RAILWAY_RELEASE_BRANCHES` | 项目变量（可选） | 发布分支白名单，默认 `release` |
| `RAILWAY_BRANCH_GATE` | 项目变量（可选） | `enforce`（默认）/ `off`（回滚开关） |
| `RAILWAY_BRANCH_GATE_MISSING` | 项目变量（可选） | `block`（默认）/ `allow`（缺分支变量时应急放行） |
| `DATABASE_TYPE` / `DATABASE_URL` | 项目变量 | 脱敏打印 + 陷阱告警 |
| `ALEMBIC_BIN` 等 | 本脚本测试钩子 | 测试注入桩，勿用于生产 |

## 7. 分支闸门（RAIL-GUARD-01 · 2026-11-07 加固）

RDG-02 版守卫只按环境名判定，**任何分支**推到生产都会执行 `alembic upgrade head`。本版在
「需要迁移」的判定之后追加一层分支闸门：

| 条件（第一层已判定为「需要迁移」） | 结果 |
|---|---|
| `RAILWAY_BRANCH_GATE=off` | 不检查分支（回滚开关，等同加固前行为） |
| `RAILWAY_GIT_BRANCH` 为空且 `RAILWAY_BRANCH_GATE_MISSING=allow` | 告警放行（应急，fail-open） |
| `RAILWAY_GIT_BRANCH` 为空（默认 `block`） | 拒绝迁移，退出码 5（阻塞部署，fail-closed） |
| `RAILWAY_GIT_BRANCH` ∉ `RAILWAY_RELEASE_BRANCHES` | 拒绝迁移，退出码 6（阻塞部署） |
| `RAILWAY_GIT_BRANCH` ∈ 白名单 | 执行迁移 |

要点：

- 闸门覆盖范围 = **所有最终判定为「需要迁移」的路径**（生产名单 + legacy 兜底兜到的
  缺失/未知环境名）；`skip`（非生产）路径不受影响。
- 白名单按逗号/空格分隔，默认 `release`；分支值先去掉 `refs/heads/`、`origin/` 前缀再比较。
- 非零退出码在 Railway pre-deploy 阶段表示「部署不继续」（官方 pre-deploy 文档：
  "If your command fails, it will not be retried and the deployment will not proceed."）。
- 本地互锁优先：无任何 Railway 注入变量时仍强制 dry-run；此时闸门结论只打印告警，不置非零退出码。
- **回滚**：面板设置 `RAILWAY_BRANCH_GATE=off` 立即恢复加固前行为，无需回滚代码；或在代码侧
  `git revert` 本次提交。
- 面板侧仍需用户动作：把生产服务 **Trigger Branch 改为 `release`**（本脚本不能替代该操作），
  并确认部署日志里 `RAILWAY_GIT_BRANCH` 的实际取值。

## 8. 环境名匹配规则：大小写不敏感（RAIL-ENV-CASE · 2026-11-07）

`RAILWAY_ENVIRONMENT_NAME` 是面板里**用户自定义**的值，官方文档只说 "The environment name of
the service instance"，**不保证大小写形式**（Railway UI 新建环境常见首字母大写 `Production`）。
此前用精确字符串比较，`RAILWAY_ENVIRONMENT_NAME=Production` 会被判为「未知环境名」——strict
模式直接 `exit 4` 阻塞生产发布，属于**误阻塞**。

现行规则：

| 比较对象 | 归一化 | 说明 |
|---|---|---|
| `RAILWAY_ENVIRONMENT_NAME` | 转小写后比较（`tr '[:upper:]' '[:lower:]'`） | `Production` / `production` / `PRODUCTION` 等价 |
| `RAILWAY_PROD_ENVS` | 同样转小写后比较 | 用户自定义名单也享受大小写宽容 |
| `RAILWAY_NON_PROD_ENVS` | 同样转小写后比较 | 同上（`Staging` / `STAGING` 均判非生产） |
| `RAILWAY_GIT_BRANCH` vs `RAILWAY_RELEASE_BRANCHES` | **不归一化，精确匹配** | git 分支名本身大小写敏感，`Release` ≠ `release` |

要点：

- 归一化**只影响匹配**：日志同时打印**原始值**（面板实际注入值，便于人工核对）与**小写比较值**，
  例如 `环境名 'Production' ∈ 生产名单（原始名单 'production'；忽略大小写比较值 'production' ∈ 'production'）`。
- **名单内容未变**：默认生产名单仍然只有 `production`，非生产名单仍为
  `staging develop dev preview test qa`，没有新增别名。
- **退出码语义未变**：strict 未知环境名仍 `exit 4`、缺环境名仍 `exit 3`；legacy 未知环境名仍
  走「需要迁移」+ 告警；分支闸门仍 `exit 5` / `exit 6`。
- **fail-closed 未放松**：大小写归一化只把「同一环境名的不同写法」合并，不会把任何陌生环境名
  变成生产名；`unknown-env` 之类仍按未知名处理（strict 下 `exit 4`）。
- 分支闸门**不随环境名归一化短路**：`Production` + `develop` 仍被分支闸门 `exit 6` 拦下
  （自测用例 ⑮）。