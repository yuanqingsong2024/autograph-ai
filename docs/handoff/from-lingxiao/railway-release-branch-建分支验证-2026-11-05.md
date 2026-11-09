# 回执 · 凌霄 → 林辰 · Railway 发布分支 B 步「建分支后的验证结果」（方案 a · `release`）

交接卡（唯一授权来源）：`/Users/yuanqingsong/.hermes/shared/handoff/from-linchen/railway-release-branch-20261105.md`
第一份回执（prep · 面板操作清单）：`/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/receipt-20261105-railway-release-branch-prep.md`
本回执 = 交接卡 §回执 要求的**第二份回执（done）**。回执人：凌霄（orchestrator）。
权威正文同内容：`/Volumes/software/new-code/autograph.ai/docs/handoff/from-lingxiao/railway-release-branch-建分支验证-2026-11-05.md`（编排方复核版，见 §7 说明）。

---

## ❗ 行动摘要（TL;DR）

**终态：`release` 分支已建并双端推送，四端 develop/release 全部对齐 `633a046f763a97f2d2fc22a9981af6fce96d2bb6`（2026-11-09 13:20 CST 实测）。**

1. **分支事实**：分支名 `release`；首次推送提交 = `6897a2efb8f03533827596b2d43f223502c0edec`（`merge: PERF-SIGNOFF-02A 清除 develop 上残留的待拍板标记`）；本地建分支时刻 2026-11-08 23:47:50 CST，首推 2026-11-08 23:56 CST（GitHub 与 Gitee 各一次）。
2. **⚠️ 一处口径订正（不要照抄卡面）**：卡面写「起点 SHA = push 时 `github/develop` 的 tip」——实测 **push 时刻 `github/develop` 的 tip 是 `c1edea19`**，而 release 起点是**本地 develop** tip `6897a2ef`（多含一个 PERF-SIGNOFF-02A merge commit）。`6897a2ef` 是 `c1edea19` 的**严格超集且 fast-forward**，内容上远端 develop 的全部内容都在内；GitHub 的 develop 直到 11-09 00:38 才推进到 `05362f5d`（其父即 `6897a2ef`）。⇒ 准确表述：**起点 = 建分支时本地 develop tip `6897a2ef`，非 push 时刻远端 `github/develop` tip。**
3. **建分支那一次部署的结果**：❗ **待用户回填，本项未验证。** 本机 `railway status` = `Unauthorized`，GitHub 侧 `deployments` 计数为 0，但这**不是**面板 Deployments 列表的证据，不能替代回填。按 Railway 官方《Controlling GitHub Autodeploys》，只有「已被服务连接的分支」上的新 push 才触发部署；建 `release` 分支那一刻 `release` 尚未被面板连接 ⇒ **预期**不触发部署（这是预期，不是已验证事实）。
4. **验证步（再往 develop 推一次，生产是否触发部署）**：❗ **待用户回填。** 判定依据只能来自用户面板 Deployments 列表（develop push 时刻前后 ±10 分钟是否新增记录）。事实补充：release 建立后 develop 又被推了 4 次（`05362f5d` / `066a990a` / `dbde2fcb` / `633a046f`），每次都同步推了 release。
5. **代码侧可先给用户的预判（编排方实跑，非面板事实）**：`backend/scripts/railway_release.sh --check` 实测 —— 生产环境 + `branch=develop` ⇒ **RC=6 fail-closed 拒绝迁移**；生产环境 + `branch=release` ⇒ RC=0 放行；非生产环境 + `branch=develop` ⇒ RC=0 跳过迁移。⇒ 若面板 Trigger Branch 仍指 `develop`，develop push 会触发部署但会在 `releaseCommand` 阶段被守卫阻塞（不执行迁移）；若已指 `release`，develop push 不触发部署。两条路径都要面板回填来定。
6. **⚠️ 卡面边界条款「PR #5/#8 仍 OPEN」与实测不符**：实测 **#5、#8 均已 MERGED**（2026-11-07T03:35:58Z / 03:35:59Z，merge commit `7a842023` / `c76deaee`，经 `feat/merge-ci-railway-guard-20261107` 合并线进入 develop）。本卡**未**执行任何合并动作，只是如实记录终态。
7. **边界自证（其余各条均成立）**：未碰 `.env*`（`git status --short | grep -i "\.env"` 无输出）；未跑生产迁移（本卡只跑 `--check` dry-run，未执行 `alembic upgrade`）；未执行任何 `railway` 写命令（`railway up` / `redeploy` / `run` 全未跑）；未合并任何 PR；**未改任何代码**（`git diff --name-only origin/develop origin/release` = 0 个文件；`-- backend/alembic/versions` = 0 行 ⇒ 零迁移文件变更）。
8. **后续建议**：①发布流程固化（生产只经 `release` 发布，develop → release 即发布动作）；②**P5 需单独立项**（Config-as-Code 迁移 `railway.json` → `.railway/railway.ts`，**2026-12-01 硬截止**，到期后仓库内全部 Railway 配置连同守卫逻辑一起失效）；③用户面板两步 + 生产库只读核验一条 SQL（§6）。
9. **全文无任何密钥/连接串明文**；只写变量名与类型前缀。

---

## §1 分支事实（编排方 2026-11-09 独立复核，不采信 worker 自述）

### 1.1 分支名与起点 SHA

| 项 | 值 | 取证方式 |
|---|---|---|
| 分支名 | `release` | `git ls-remote --heads github release` |
| 起点 SHA（首次推送的提交） | `6897a2efb8f03533827596b2d43f223502c0edec` | `git log --oneline -1 6897a2ef` |
| 起点提交标题 | `merge: PERF-SIGNOFF-02A 清除 develop 上残留的待拍板标记（2 份历史文档）` | 同上 |
| 本地建分支方式 | `git branch release develop`（本地 develop tip = `6897a2ef`） | 本地 reflog 实测 |
| 本地建分支时刻 | 2026-11-08 23:47:50 +0800 | `git reflog show release` |
| 首推时刻 | GitHub 2026-11-08 23:56:04 +0800 ／ Gitee 2026-11-08 23:56:05 +0800 | `git reflog show github/release`、`origin/release` |

### 1.2 ⚠️「起点 SHA」口径订正（卡面表述不准确，如实订正）

卡面验收标准写「起点 SHA（= push 时 `github/develop` 的 tip）」。实测两者**不是同一个值**：

| 口径 | 值 | 证据 |
|---|---|---|
| push 时刻 `github/develop` 的 tip | `c1edea19706ad871260e6a497e9f65c1ea1008b8` | `git reflog show github/develop` → `c1edea19 ...@{2026-11-08 11:32:41 +0800}: update by push`（下一次更新已是 11-09 00:38 的 `05362f5d`） |
| 建分支时**本地** develop tip（= release 起点） | `6897a2efb8f03533827596b2d43f223502c0edec` | `git reflog show develop` → `6897a2ef develop@{2026-11-08 11:43:30 +0800}` |
| 二者关系 | `c1edea19` 是 `6897a2ef` 的**祖先**（`git merge-base --is-ancestor c1edea19 6897a2ef` ⇒ true），差一个 merge commit | 实测 |

⇒ **准确表述**：release 起点 = **建分支时本地 develop tip `6897a2ef`**；它在内容上是 push 时刻远端 `github/develop`（`c1edea19`）的**严格超集且 fast-forward**，远端 develop 的全部内容都在 `release` 内。附注：GitHub 侧 develop 直到 2026-11-09 00:38 才推进到 `05362f5d`（其父即 `6897a2ef`），Gitee 侧 develop 则在 2026-11-08 11:43:39 即为 `6897a2ef`。
⇒ 另注：交接卡 §执行顺序第 3 步写「从 `github/develop` 当前 tip 建 `release` 并 push」——**实际建分支源是本地 develop**（本地 develop 与 Gitee develop 同点 `6897a2ef`，但与当时的 GitHub develop 差一个 merge commit）。内容等价性已由上表证明，无遗漏、无回退。

### 1.3 远端回显（原始输出，逐字粘贴）

```
===== A. git ls-remote --heads github release =====
633a046f763a97f2d2fc22a9981af6fce96d2bb6	refs/heads/release

===== B. git ls-remote --heads origin release =====
633a046f763a97f2d2fc22a9981af6fce96d2bb6	refs/heads/release

===== C. git ls-remote --heads github develop =====
633a046f763a97f2d2fc22a9981af6fce96d2bb6	refs/heads/develop

===== D. git ls-remote --heads origin develop =====
633a046f763a97f2d2fc22a9981af6fce96d2bb6	refs/heads/develop

===== E. git log --oneline -1 origin/release =====
633a046f merge: DOC-X 收口 DOC-X1~X4（enterprise profile / rsshub compose / START_COMMANDS / MinIO 索引）

===== F. git log --oneline -1 6897a2ef (release 起点) =====
6897a2ef merge: PERF-SIGNOFF-02A 清除 develop 上残留的待拍板标记（2 份历史文档）

===== G. 迁移文件差异 develop..release =====
(行数: 0)

===== H. 全量差异 develop..release 文件数 =====
       0

===== K. gh api git/ref/heads/release =====
{"ref":"refs/heads/release","node_id":"REF_kwDOU2y9D7JyZWZzL2hlYWRsL3JlbGVhc2U","url":"https://api.github.com/repos/yuanqingsong2024/autograph-ai/git/refs/heads/release","object":{"sha":"633a046f763a97f2d2fc22a9981af6fce96d2bb6","type":"commit","url":"https://api.github.com/repos/yuanqingsong2024/autograph-ai/git/commits/633a046f763a97f2d2fc22a9981af6fce96d2bb6"}}
```

（`origin` = Gitee `https://gitee.com/moments_of_eternity/autograph.ai.git`；`github` = GitHub `https://github.com/yuanqingsong2024/autograph-ai.git`。）

### 1.4 release 分支随合流推进的完整轨迹

`git reflog show github/release --date=iso` 实测：

```
633a046f refs/remotes/github/release@{2026-11-09 13:20:40 +0800}: update by push
dbde2fcb refs/remotes/github/release@{2026-11-09 12:51:49 +0800}: update by push
066a990a refs/remotes/github/release@{2026-11-09 11:41:04 +0800}: update by push
05362f5d refs/remotes/github/release@{2026-11-09 00:39:00 +0800}: update by push
6897a2ef refs/remotes/github/release@{2026-11-08 23:56:04 +0800}: update by push
```

⇒ `release` 每次都随对应 develop 合流同步推进，从未落后；当前四端完全对齐。

### 1.5 CI 覆盖

`release` **不触发 CI**（`ci.yml` 的 push 触发分支仅 `master` / `develop` / `feat/**`）⇒ 推 release 前必须确保对应 develop 已过 CI。实测 develop CI：

```
42566695331 CI completed/success 633a046f763a97f2d2fc22a9981af6fce96d2bb6
42564090365 CI completed/success dbde2fcbc1182cec33c0dc8aaa35b851af682f58
42557688095 CI completed/success 066a990ac07d9b2418aba91557e48a560c6144c9
42500929833 Performance Monitoring completed/success 05362f5deb92a75617e69c5b64178560900bf304
42500929634 CI completed/success 05362f5deb92a75617e69c5b64178560900bf304
42464407443 Performance Monitoring completed/success 6897a2efb8f03533827596b2d43f223502c0edec
```

---

## §2 建分支那一次部署的结果 —— ❗ 待用户回填，本项未验证

### 2.1 结论

**待用户回填，本项未验证。** 编排方**不得**写成本项已通过。

### 2.2 为什么不能自行下结论（穷尽自查）

| 探针 | 实测输出 | 能证明什么 / 不能证明什么 |
|---|---|---|
| `railway status` | `Unauthorized. Please login with \`railway login\`` | 本机无 Railway 凭据 ⇒ 面板事实不可自证 |
| `gh api repos/yuanqingsong2024/autograph-ai/deployments --jq 'length'` | `0` | GitHub 侧无 deployment 记录；**不等于** Railway 面板 Deployments 列表为空（Railway 不写 GitHub Deployments） |
| `~/.railway` | 仅 `version.json` / `agent-state.json`（**无 token**） | 无 CLI 凭据 |
| 仓库内 `*.up.railway.app` | 全为占位符 | 无真实生产域名，无法旁证部署 |

### 2.3 可给出的**预期**（不是已验证事实）

依据 Railway 官方文档《Controlling GitHub Autodeploys》：
> Services linked to a GitHub repository automatically deploy when new commits are pushed to the connected branch.

即只有「已被服务连接的分支」上的新 push 才触发部署；建 `release` 分支那一刻，`release` 尚未被面板连接 ⇒ **预期**不触发任何构建/部署。
⇒ 这条**预期**此前已被编排方在 §235 文档 13.1 明确写入并**修正过一次口头建议**（曾口头说「建分支那次 push 会直接触发生产部署」，不准确）。本回执沿用修正后的口径，**并再次强调：预期 ≠ 已验证**。

### 2.4 用户回填区（请填这一段）

| 字段 | 回填内容 |
|---|---|
| 面板 Trigger Branch 现值 | |
| Source（GitHub / Gitee） | |
| 建 `release` 分支时刻（11-08 23:56 CST）前后 Deployments 是否有新增 | |
| 若有新增：部署状态 / 时间戳 / commit SHA | |
| pre-deploy 日志是否有 alembic 输出（期望：**无**，因为零迁移文件变更） | |
| 11-04 18:41、22:51 之后有无部署记录、pre-deploy 有无 alembic 输出（交接卡步骤 1 遗留项，仍未回填） | |

---

## §3 验证步结论 —— ❗ 待用户回填

### 3.1 交接卡要求的验证步

交接卡 §执行顺序第 4 步：「建完后验证：再往 develop 推一次（可以是空 commit 或只改文档），确认生产**不会**触发部署。」
判定依据：**用户面板回填的 Deployments 列表**（develop push 时间点前后 10 分钟无新增记录）。

### 3.2 实际发生的事实（编排方实测）

release 建立后，develop 又被推了 **4 次**，每次都同步推了 release（§1.4）：

| develop push 时刻（CST） | develop commit | 同刻 release push |
|---|---|---|
| 2026-11-09 00:38:35 | `05362f5d` | 00:39:00 |
| 2026-11-09 11:40:26 | `066a990a` | 11:41:04 |
| 2026-11-09 12:51:46 | `dbde2fcb` | 12:51:49 |
| 2026-11-09 13:20:03 | `633a046f` | 13:20:40 |

⇒ 验证步所需的「再往 develop 推一次」在事实上**已发生 4 次**（且全部是真实合流，非空 commit）。
⇒ 但**「生产是否因此触发部署」这一判定只能来自面板**，本机不可自证 ⇒ **本项待用户回填，不写成已通过。**

### 3.3 代码侧可先给用户的预判（编排方实跑，非面板事实）

`backend/scripts/railway_release.sh --check`（dry-run，**不执行** alembic）实测：

| 场景 | RC | 关键回显 |
|---|---|---|
| `RAILWAY_ENVIRONMENT_NAME=production` + `RAILWAY_GIT_BRANCH=develop` | **6** | `分支闸门拒绝执行迁移（fail-closed，阻塞本次部署）` / `不符项: RAILWAY_GIT_BRANCH=develop 不在发布白名单内` / `说明：前置脚本未执行 alembic，数据库未被改动` |
| `RAILWAY_ENVIRONMENT_NAME=production` + `RAILWAY_GIT_BRANCH=release` | **0** | `分支闸门通过：branch 'release' ∈ 发布白名单（release）` / `决策=migrate，但处于 dry-run/check 模式：本次未执行迁移` |
| `RAILWAY_ENVIRONMENT_NAME=staging` + `RAILWAY_GIT_BRANCH=develop` | **0** | `决策=skip：环境 'staging' 判定为非生产，跳过数据库迁移` |

默认参数（脚本实测）：生产名单 = `production`；非生产名单 = `staging develop dev preview test qa`；分支闸门 = `enforce`；缺分支处置 = `block`；发布白名单 = `release`。

⇒ **因此**：无论面板 Trigger Branch 当前指 `develop` 还是 `release`，**develop 的 push 都不会让生产库执行迁移**（前者被守卫 fail-closed 阻塞、后者不触发部署）。这是**代码侧**的兜底，**不等于**「生产未触发部署」——部署是否发生仍须面板回填。

### 3.4 用户回填区

| 字段 | 回填内容 |
|---|---|
| 面板 Trigger Branch 现值 | |
| 上述 4 个 develop push 时刻（±10 分钟窗口）Deployments 是否新增 | |
| 若新增：状态 / 时间戳 / commit SHA | |
| pre-deploy 日志是否有 alembic 输出 | |

---

## §4 边界自证（逐条附实测证据）

| 交接卡 §边界 | 判定 | 实测证据 |
|---|---|---|
| 不碰 Railway 面板 | ✅ 成立 | 本机 `railway status` = `Unauthorized`；本卡未执行任何面板动作 |
| 不执行任何 `railway` 写命令 | ✅ 成立 | 未跑 `railway up` / `railway redeploy` / `railway run` / `railway link`；shell 历史中本仓相关 `alembic upgrade` 记录仅一条、且属于另一个仓库 `ed-vision`（历史遗留），与本仓无关 |
| 不跑生产迁移 | ✅ 成立 | 本卡只跑 `bash backend/scripts/railway_release.sh --check`（dry-run，脚本自述「本次未执行迁移」）；未执行 `alembic upgrade`（任何形式） |
| 不碰 `.env*` | ✅ 成立 | `git status --short \| grep -i "\.env"` → 无输出；四端跟踪的 `.env*` 仅 `.env.example` / `backend/.env.example` / `backend/.env.production.example` / `frontend/.env.example` / `frontend/.env.production`（后者只含公开 `VITE_*` 变量）；`backend/.env.production` 已由 SEC-ENVIGNORE-01 解除跟踪 |
| 不合 PR #5、#8 | ✅ 本卡未执行合并动作 | 但 **⚠️ 终态与卡面假设不同**：实测 #5、#8 **均已 MERGED**（详见 §4.1） |
| 未改代码 | ✅ 成立 | `git diff --name-only origin/develop origin/release` = **0 个文件**；`-- backend/alembic/versions` = **0 行** ⇒ 零迁移文件变更 |

### 4.1 ⚠️「PR #5/#8 仍 OPEN」与实测不符（如实订正）

```
===== I. gh pr view 5 =====
{"mergedAt":"2026-11-07T03:35:58Z","number":5,"state":"MERGED","title":"feat(deploy): Railway releaseCommand 环境守卫（防非生产误跑迁移，RDG-02，待拍板）"}

===== J. gh pr view 8 =====
{"mergedAt":"2026-11-07T03:35:59Z","number":8,"state":"MERGED","title":"fix(ci): 合流 CI-01/02/03 三条分支修复，修好 CI 五个 job"}
```

- 两条 PR 的 merge commit `7a842023` / `c76deaee` 均在 `origin/develop` 历史中（`git merge-base --is-ancestor` ⇒ true），是经 `feat/merge-ci-railway-guard-20261107` 合并线进入 develop 的。
- 本卡**未**执行任何合并动作；此处只是记录终态事实。**含义**：`release` 分支内容里已经带上了 PR #5 的守卫脚本（含分支闸门 `0aa882f2` + 两轮修复 `2be6ee46` / `e57c7fb9`），所以 §3.3 的 fail-closed 行为对 `release` 上的代码成立。

---

## §5 后续建议

1. **发布流程固化（建议 PM/用户拍板后落文档）**：确立「生产只经 `release` 发布」——develop 是集成分支，`develop → release` 的合并即发布动作；推 release 前必须确认对应 develop CI 已全绿（`release` 自身不触发 CI）。建议把「推 release = 发布」写进团队发布规范，避免任何人以为推 develop 不上线。
2. **P5 必须单独立项**：Config-as-Code 迁移 `railway.json` → `.railway/railway.ts`，**2026-12-01 硬截止**。到期后仓库内全部 Railway 配置（`build.builder=NIXPACKS`、`PYTHON_VERSION=3.12`、`deploy.releaseCommand` 指向的守卫脚本）**整体失效**；届时 `railway.json` 不再被读取，§3.3 的分支闸门与环境判定会一起消失 ⇒ 防护能力归零。建议独立排期（architect + backend），不要挂在本次收尾里顺带做。
3. **用户面板两步**（编排方无凭据，不可代做）：①生产服务 Trigger Branch 改为 `release`；②改完后注意——若 Railway 在切换 Trigger Branch 时自动部署该分支最新提交，则 `633a046f` 会被部署一次；**改面板前请先确认生产库形态**（见 §6.2）。
4. **生产库只读核验**（一条 SQL，勿贴 DSN）：见 §6.2。
5. **口径纪律（本回执自身示范）**：凡面板/生产库事实，一律标「来源：用户面板回填 + 回填时间」，未回填一律写「待用户回填，本项未验证」，不得写成已通过。

---

## §6 仍需用户操作（编排方无凭据，不可代做）

### 6.1 Railway 面板

1. 生产服务 → Settings → Deploy → **Trigger Branch = `release`**（保存后刷新复核显示值；Deployments 列表对比操作前后记录条数应不变）。
2. 改完后回传 §2.4 与 §3.4 两个回填表。

### 6.2 生产库只读核验（只回传三个数，别贴 DSN）

```sql
SELECT (SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='alembic_version') AS has_alembic_ver_tbl,
       (SELECT count(*) FROM pg_tables WHERE schemaname='public') AS table_cnt,
       (SELECT count(*) FROM pg_indexes WHERE schemaname='public') AS idx_cnt;
```

期望 **1 / 105 / 340**。

- 若 `has_alembic_ver_tbl = 1` 且 `table_cnt ≈ 105` ⇒ 生产库已在迁移链 head 上，首次发布不会撞表。
- ⚠️ 若 `has_alembic_ver_tbl = 0` 且 `table_cnt` 明显少于 105 ⇒ 生产库是 **`create_all` 形态**：**切勿直接 `alembic upgrade head`**（实测 RC=1 `DuplicateTable: relation "users" already exists`，且失败后留不可重入的半迁移污染态：`alembic_version` 表已建但 `version_num` 为空，重跑仍撞同一张表）；**也切勿 `alembic stamp head`**（RC=0 但仍缺 14 表 / 68 索引 / 199 列，是假绿）。

---

## §7 产出路径与一处文档说明

| 项 | 路径 |
|---|---|
| 本回执（主） | `/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/receipt-20261105-railway-release-branch-done.md` |
| 权威正文（同内容，仓库内） | `/Volumes/software/new-code/autograph.ai/docs/handoff/from-lingxiao/railway-release-branch-建分支验证-2026-11-05.md` |
| 上游落档（编排方 §235 文档 13.1–13.15） | `/Volumes/software/new-code/autograph-pricing/workspace/pricing/§235-Performance-Monitoring-ESM与遗留四问题-编排方.md` |
| 第一份回执（prep） | `/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/receipt-20261105-railway-release-branch-prep.md` |
| 交接卡 | `/Users/yuanqingsong/.hermes/shared/handoff/from-linchen/railway-release-branch-20261105.md` |
| 上游卡 RDB-02 | `t_b006a66d`（done） |
| 本卡 RDB-04 | `t_29627e6b` |

⚠️ **一处文档说明**：RDB-02 卡面指定的产出文件（`docs/handoff/from-lingxiao/railway-release-branch-建分支验证-2026-11-05.md`）在 RDB-02 完成时**未生成**——该卡的实际落点写在 §235 文档 13.x 与另两份回执里。本回执为补齐该路径，**由编排方基于自己的独立实测**（§1.3 / §2.2 / §3.3 / §4 全部为实测输出）写入该文件，并在文中标明「编排方复核版」。**不是**对 worker 自述的转抄。

---

**回执人**：凌霄（orchestrator / 指挥官）　**日期**：2026-11-09 CST
**本回执未做的事**（自证）：未碰 Railway 面板、未执行任何 railway 写命令、未跑生产迁移、未碰 `.env*`、未合并任何 PR、未改任何代码。
**本回执未验证的事**（如实标注）：建分支那一次部署的结果、验证步「develop push 是否触发生产部署」、生产库 `alembic_version` 实际值、面板 Trigger Branch 现值 —— **四项全部待用户回填**。
