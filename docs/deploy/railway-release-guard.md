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
   ⚠️ 自 SEC-GUARD-SQLITE-01 起，「显式 `DATABASE_TYPE=sqlite` + postgres 前缀
   `DATABASE_URL`」这个组合**不再只是人工确认项**：守卫会直接 **fail-closed（退出码 7）**
   阻塞部署（详见 §6.1）。⇒ 合并本 PR 前必须先在面板确认生产环境**没有**
   `DATABASE_TYPE=sqlite`（含 `SQLite` 等大小写变体），否则首次生产发布会以 7 阻塞。
4. **接受时效性**：本补丁基于 `railway.json`，2026-12-01 后 Config-as-Code 停止读取
   （RDG-01 §6），到期必须迁到 `.railway/railway.ts`，不能把本 PR 当永久方案。

## 4. 回滚

- 代码侧：`git revert` 本 PR（releaseCommand 恢复为 `cd backend && alembic upgrade head`）。
  注意：回滚推送到 develop 会触发一次部署。
- 行为侧：本脚本在 `legacy` 模式下对生产的行为与历史完全一致，即使回滚前忘记处理，
  生产语义也不变。
- **库目标守卫（exit 7）没有独立回滚开关**：它与分支闸门同属本脚本，`git revert` 即回滚。
  若只是临时需要放行，**不要**改回「只告警」——正确做法是在 Railway 面板修正
  `DATABASE_TYPE`（删除它，或改为 `postgresql`），或把该环境加入 `RAILWAY_NON_PROD_ENVS`。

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

另含 SEC-GUARD-SQLITE-01（库目标守卫）用例：

- ⑳⓪ 生产 + `DATABASE_TYPE=sqlite` + postgres `DATABASE_URL` ⇒ **fail-closed，退出码 7，不调桩**
  （含 `Production` 大小写变体、`postgres://` 前缀、`--check` 只读模式，以及「守卫先于分支闸门」
  的优先级用例：生产 + 误配 + develop ⇒ 退出码恒为 **7** 而非 6）。
- 非生产（staging）+ 同一变量组合 ⇒ `DECISION=skip` ⇒ **RC=0，不报错、不调桩**（不得误伤）。
- 非生产 + `DATABASE_TYPE=sqlite` + 无 `DATABASE_URL` ⇒ 行为不变（RC=0 跳过）。
- 生产 + `DATABASE_TYPE` **未设置** + postgres URL ⇒ RC=0 放行并执行迁移（正常生产主路径）。
- 生产 + `DATABASE_TYPE=postgresql` + postgres URL ⇒ RC=0 放行并执行迁移。
- 本地互锁（无任何 Railway 注入变量）+ 误配组合 ⇒ 仍强制 dry-run、绝不执行迁移，守卫结论
  **只提示不置非零退出码**（RC=0）。
- **变异鉴别力**：同一脚本、仅把 `DATABASE_TYPE` 由 `sqlite` 改成 `postgresql` ⇒ 退出码必须从
  非 0（7）变回 **0**；两者同码即判据恒真 = 假绿，测试直接判失败。
- **脱敏断言**：守卫输出中不得出现 `DATABASE_URL` 的值或口令（grep 断言）。
- **静态断言**：守卫脚本中必须存在 `exit 7`（防止有人删掉 fail-closed 语义而测试仍绿）。

## 6. 环境变量清单（官方核实）

| 变量 | 来源 | 用途 |
|---|---|---|
| `RAILWAY_ENVIRONMENT_NAME` | docs.railway.com/variables/reference | 判环境唯一依据 |
| `RAILWAY_GIT_BRANCH` / `RAILWAY_GIT_COMMIT_SHA` | git 集成注入（官方："provided if the deploy originated from a GitHub trigger"） | 分支闸门判定 + 日志留痕 |
| `RAILWAY_RELEASE_BRANCHES` | 项目变量（可选） | 发布分支白名单，默认 `release` |
| `RAILWAY_BRANCH_GATE` | 项目变量（可选） | `enforce`（默认）/ `off`（回滚开关） |
| `RAILWAY_BRANCH_GATE_MISSING` | 项目变量（可选） | `block`（默认）/ `allow`（缺分支变量时应急放行） |
| `DATABASE_TYPE` / `DATABASE_URL` | 项目变量 | 脱敏打印 + **库目标守卫（exit 7）** |
| `ALEMBIC_BIN` 等 | 本脚本测试钩子 | 测试注入桩，勿用于生产 |

## 6.1 库目标守卫（SEC-GUARD-SQLITE-01 · 2026-11-09 加固）

### 为什么必须 fail-closed（不能只告警）

`backend/core/db_url_resolution.py:resolve_db_url` 的优先级里，**「显式
`DATABASE_TYPE=sqlite`」高于「`DATABASE_URL` 以 postgres 开头」**：

| 档 | 条件 | 采用 |
|---|---|---|
| 1 | 显式 `DATABASE_TYPE=sqlite` | SQLite 文件路径（**忽略** `DATABASE_URL`） |
| 2 | `DATABASE_URL` 以 `postgres` 开头 | 该 URL |
| 3 | 显式 `postgresql` + 无 URL | `PG_*` 拼装 |

⇒ 当 Railway 面板上**同时**存在 `DATABASE_TYPE=sqlite` 和一个 postgres 前缀的
`DATABASE_URL` 时，迁移会**静默落进容器内 SQLite 文件**：`alembic upgrade head`
返回 RC=0、生产 PG 库**零变更**，部署「成功」但生产库根本没迁移 —— 这是**静默失效**
（不是报错），不会触发任何既有防线。

RDG-01 §1.9 记录了这个历史缺陷；§3.5「确认项 4」要求面板上核对
「`DATABASE_URL` 为 postgres 前缀、**没有**显式 `DATABASE_TYPE=sqlite`」。
本守卫把这条**人工确认项**升级为**代码强制项**。

### 判定与作用域

| 条件（第一层已判定为「需要迁移」） | 结果 |
|---|---|
| `DATABASE_TYPE=sqlite`（显式，忽略大小写与首尾空白）+ `DATABASE_URL` 为 postgres 前缀 | **拒绝迁移，退出码 7**（阻塞部署，fail-closed） |
| `DATABASE_TYPE=sqlite` + `DATABASE_URL` 为非 postgres 前缀（含 `sqlite:` / 其它） | 放行（与 resolve_db_url 语义一致，不存在覆盖冲突） |
| `DATABASE_TYPE` 未设置（unset）+ postgres URL | 放行（**这是正常的生产主路径**，不得误伤） |
| `DATABASE_TYPE=postgresql`（或其它非 sqlite）+ postgres URL | 放行（不得误伤） |

要点：

- **作用域 = 所有最终判定为「需要迁移」的路径**（生产名单 + legacy 兜底兜到的
  缺失/未知环境名）；`skip`（非生产）路径**不受影响**（仍然 RC=0 跳过）。
  这与分支闸门是同一层原则：闸门只对「要执行迁移」的判定生效。
- **判定先于分支闸门**：这是与分支无关的「面板变量误配」事实，先报出来对运维更有
  指向性；生产 + 误配的组合退出码**恒为 7**，不被分支闸门的 5/6 掩盖。
- **`--check` / `--dry-run` 同样 fail-closed**（退出码 7）：只读自查也必须把误配报出来。
- **本地安全互锁优先**：无任何 Railway 注入变量时仍强制 dry-run、绝不执行迁移；
  此时守卫结论**只打印告警，不置非零退出码**（与分支闸门一致）。
- **错误信息脱敏**：只输出环境名、分支、`DATABASE_TYPE` 的值与 `DATABASE_URL` 的**前缀**，
  ⛔ 绝不打印连接串本体、⛔ 绝不打印任何口令。
- **无 off 开关**：分支闸门有 `RAILWAY_BRANCH_GATE=off` 应急回滚，本守卫**刻意没有** ——
  它挡住的是「静默失效」（部署假成功、生产库没迁移），不是流程摩擦。确有需要时请走
  面板变量修正，或把该环境加入 `RAILWAY_NON_PROD_ENVS`。
- **不改 `env.py` / `db_url_resolution.py`**：优先级是**有意设计**（sqlite 是本地语义），
  本守卫只在「要迁移」这一层阻断误配，不改变 URL 解析本身。

### 退出码

| 码 | 含义 |
|---|---|
| 0 | 跳过迁移 / dry-run / 闸门通过且迁移成功 |
| 2 | 参数错误 |
| 3 | strict 模式缺环境名 |
| 4 | strict 模式未知环境名 |
| 5 | 分支闸门拦截：`RAILWAY_GIT_BRANCH` 缺失 |
| 6 | 分支闸门拦截：分支不在发布白名单 |
| **7** | **库目标守卫拦截：`DATABASE_TYPE=sqlite` + postgres 前缀 `DATABASE_URL`** |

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
- **与库目标守卫（§6.1）是同一层原则**：两道闸门都只对「需要迁移」的判定生效，
  非生产路径一律 RC=0 跳过。本地互锁时两者都只提示、不置非零退出码。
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