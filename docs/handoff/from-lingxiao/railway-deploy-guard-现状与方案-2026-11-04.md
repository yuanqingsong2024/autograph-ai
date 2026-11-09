# RDG-01 · Railway 部署面现状调查 + 方案对比（生产防误触发）

- 日期：2026-11-04 23:0x CST
- 角色：architect（墨轩）
- 任务：Kanban `t_3e6e6fbe`（RDG-01）
- 交接卡（契约来源）：`~/.hermes/shared/handoff/from-linchen/railway-deploy-guard-20261104.md`
- 上游回执：`~/.hermes/shared/handoff/from-lingxiao/receipt-20261104-quota-free-tier-merge.md`（其「建议下一步 1」）
- 本卡授权边界：**只做调查与方案**。未改任何部署配置、未部署、未跑生产迁移、未碰 main/master、未碰 `.env*`、未改 `railway.json`。

---

## 0. 结论速览（先看这段）

| # | 结论 | 证据强度 |
|---|------|---------|
| 1 | `railway.json` 的 `releaseCommand` 自 2026-08-27 引入以来**从未有过环境判断**，历史上也没有「曾有判断后被移除」 | ✅ 已实测（git log -p） |
| 2 | GitHub 仓库 `yuanqingsong2024/autograph-ai` **没有 `main` / `master` 分支**，只有 `develop` + 若干 feat/fix 分支 | ✅ 已实测（ls-remote） |
| 3 | Gitee `origin` **有** `master`（`03a816f`）与 `develop`（`59439a24`，落后 GitHub） | ✅ 已实测（ls-remote） |
| 4 | 11-04 18:41:35 的合并**确实产生了 GitHub push 事件**（Actions 在 18:41:45 以 `head_sha=52de98d6` 触发 `CI`，`event=push`, `head_branch=develop`） | ✅ 已实测（Actions API） |
| 5 | GitHub 仓库的 **Deployments 记录 = 0 条**（`[]`）。注意：Railway 的 GitHub App 集成**不写** GitHub Deployment 记录，所以这条**不能**用来否定「Railway 触发了部署」 | ✅ 已实测 + ⚠️ 解释边界 |
| 6 | 该次合并**零迁移文件变更**（10 个文件，`backend/alembic/versions/` 0 个） | ✅ 已实测（git show --stat） |
| 7 | `env.py` 的「DATABASE_URL 被忽略 → 迁移落进容器内 SQLite」历史缺陷**已修复**（`resolve_db_url`，commit `8b586f1e`/`39c6619d`，`52de98d6` 树内已含），因此「DATABASE_TYPE 默认 sqlite 导致迁移落进 SQLite」这一紧急判据**在当前代码面不成立** | ✅ 已实测（git show + 源码） |
| 8 | **Railway 实际连接的是 GitHub 还是 Gitee、watch 哪些分支、有几个 environment、18:41 是否真跑过一次 deployment、`releaseCommand` 是否执行过** —— 本机**无法自证**（CLI `Unauthorized`，无 token），需用户在面板确认 | ❓ 需面板确认（见 §4） |
| 9 | 部署配置文件除 `railway.json` 外**只有 `Procfile`**（启动命令），无 `railway.toml` / `nixpacks.toml` / `Dockerfile` / `.railway/` | ✅ 已实测（全仓 find） |

**紧急发现：无。** 判据：18:41 那次合并零迁移变更 + `env.py` 修复在位 ⇒ 即使 Railway 真的触发了一次部署，最坏后果也只是「一次正常部署 + `alembic upgrade head` 为 no-op（或补齐历史迁移）」，不构成数据事故。真正的风险在**下一次带迁移的 develop push**，即本卡方案要解决的对象。

**推荐项一句话**：推荐 **(a) 分支/环境隔离**（生产 environment 只 watch 发布分支，develop 不自动上生产）；**(b) releaseCommand 环境判断** 只在 (a) 落地前的短期止血场景下使用，且注意它在 2026-12-01 后随 Config-as-Code 弃用而失效（§6/§7）。

---

## 1. 已实测证实的现状（每条附实跑命令 + 原始输出）

> 所有命令在 `/Volumes/software/new-code/autograph.ai`（`git rev-parse --show-toplevel` 实测确认）执行，当前分支 `develop`，工作区只有 untracked 文档、无 modified tracked 文件。

### 1.1 `railway.json` 现况

命令：`read_file railway.json`（等价 `cat`）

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
    "releaseCommand": "cd backend && alembic upgrade head",
    "numReplicas": 1,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

结论：`deploy.releaseCommand` 是**无条件**的 `cd backend && alembic upgrade head`，**没有任何环境判断**（与指挥官预核一致，本次复跑未被改动）。

### 1.2 `railway.json` 变更历史（何时引入 releaseCommand、是否有过环境判断）

命令与输出：

```
$ git ls-files --error-unmatch railway.json
railway.json

$ git log --oneline --all -- railway.json
b65096e4 feat(ui): 前端 UI 重构 - 侧边栏、卡片、图标优化
c5927185 feat(deploy): Vercel 前端 + Railway 后端部署配置
```

```
$ git log -p --all -- railway.json
commit b65096e4 … Date: Thu Aug 27 00:14:43 2026 +0800
@@ -9,6 +9,7 @@
   "deploy": {
+    "releaseCommand": "cd backend && alembic upgrade head",
     "numReplicas": 1,

commit c5927185 … Date: Mon Jul 13 22:24:42 2026 +0800
+  "deploy": {
+    "numReplicas": 1,
+    "restartPolicyType": "ON_FAILURE",
+    "restartPolicyMaxRetries": 10
+  }
```

结论：
- 2026-07-13（`c5927185`）首次创建 `railway.json`，当时**没有** `releaseCommand`；
- 2026-08-27（`b65096e4`，一次「前端 UI 重构」提交里顺手加的）引入 `releaseCommand`，**从引入第一天起就没有环境判断**；
- 全历史**不存在**「曾经有环境判断、后来被移除」的痕迹。

### 1.3 分支面（GitHub vs Gitee）

```
$ git ls-remote --heads github
52de98d68b058933ae45b0f8c6d9355547d8532e	refs/heads/develop
a9bf16b1da9a3161788e4d134974f726fcad26bc	refs/heads/feat/citation-check-single-platform-20261104
8b3a2ba8063cfcc3101686ae0a4a0d8aee557620	refs/heads/feat/citation-check-single-platform-20261104-frontend
6df42ab0a43aae31f33afa727e6af1a8c5aab6d4	refs/heads/feat/quota-free-tier-20261104
6575067a84ca6bd5a866672c0f8b6a94375da950	refs/heads/fix/agent-audit-downgrade-noop
cb1741640d8cf7f8c11834a31794e004725fe467	refs/heads/fix/content-table-unify
bd8b27cd555818f9ba129c9620bbdd149b56cba2	refs/heads/fix/migration-align
ac409a7fce6b41384ea16ee6920b0f503be508b0	refs/heads/fix/p0-closure
da9ecf89eb15c6f1d0cf035fcd6e69d00c900933	refs/heads/fix/pg-verify
569a4f0fe987a72bf92e4a29298b9972453691f3	refs/heads/fix/qa-2026-10-16
cf4e01360041c91f6ecaede8092115cf0f5be1eb	refs/heads/fix/qa-r2
231ac27fdaabb5766d56f667a7619f2af28bfa72	refs/heads/fix/qa-r4
d16cdc782c150c4133a5c2da2d06e06a90bdd079	refs/heads/fix/qa-r5
ea5fe4efb4cbb02f14a410c727387be93b785a19	refs/heads/fix/qa-r7
dcc9a34efdb72f7137fdaeb2d190d7e2ad680650	refs/heads/fix/qa-r9
e8312c0cd55f7e85d74d3e86c2b019892a77faf5	refs/heads/merge/unify-develop

$ git ls-remote --heads github | grep -E 'refs/heads/(main|master)'
(无输出)
```

```
$ git ls-remote --heads origin      # Gitee
e05df2593a73ab68fd58a698ce6874e79329c023	refs/heads/dev
cff0a952fd6c97d0704aec87badcfc23c62a79f3	refs/heads/dev-1.0
59439a247b36d1ed529a7366d7d9f7c867f27946	refs/heads/develop
…
03a816fdeefa6e060d103ed975da9401dfa0ae5f	refs/heads/master

$ git remote -v
github	https://github.com/yuanqingsong2024/autograph-ai.git (fetch/push)
origin	https://gitee.com/moments_of_eternity/autograph.ai.git (fetch/push)
```

结论：**GitHub 侧无 `main`/`master`**（(a) 方案必须处理的前置约束成立）；Gitee 侧有 `master` 与 `develop`（`59439a24`，落后 GitHub 的 `develop`）。两个 remote 并存 ⇒ Railway 只可能连其中一个，这是本次最大的未知项（§4）。

补充（消除混淆）：**本地工作区存在一个 `master` 本地分支**，但它是 Gitee `master`（`03a816f`）的本地镜像 —— 创建于 2025-11-13，最后一次更新是 2026-06-09 的 `pull origin master`（之后未再跟踪，内容停留在 2025-11-13 的「清理文件」提交），**与 GitHub 仓库无关**。`git branch -r --contains 52de98d6` 亦确认合并 commit 只属于 `github/develop` 及其 feature 分支。所以「GitHub 上建 main 分支」仍然要从 `develop` 新建，本地这条 `master` 镜像不能直接用于 GitHub 侧的发布分支。

### 1.4 GitHub 侧：deployments / actions 记录

```
$ gh api repos/yuanqingsong2024/autograph-ai --jq '{default_branch, visibility, pushed_at, html_url}'
{"default_branch":"develop","visibility":"private","pushed_at":"2026-11-04T14:43:17Z"}

$ gh api repos/yuanqingsong2024/autograph-ai/deployments --paginate
[]
$ gh api repos/yuanqingsong2024/autograph-ai/deployments --paginate | jq 'length'
0

$ gh api repos/yuanqingsong2024/autograph-ai/actions/runs --jq '…' | head
{"conclusion":null,"created_at":"2026-11-04T14:51:54Z","event":"push","head_branch":"develop","head_sha":"475d500de4094f6bea64d7d47760fa3b6cf10363","id":41851826638,"name":"CI","status":"in_progress"}
…
{"conclusion":"failure","created_at":"2026-11-04T10:41:45Z","event":"push","head_branch":"develop","head_sha":"52de98d68b058933ae45b0f8c6d9355547d8532e","id":41815863085,"name":"CI","status":"completed"}

$ gh api "repos/…/actions/runs" | jq '.total_count'
65

$ gh api repos/yuanqingsong2024/autograph-ai/hooks --jq '.[] | {id,name,events,active,url}'
(空 —— repo 层 webhook 列表为空)
```

解读（重要，勿过度推断）：
- **`deployments = 0` 不能否定 Railway 部署**。GitHub 的 Deployments 是 Deployment API 的对象；Railway 的 GitHub App 集成靠 webhook 拉代码构建，不写该记录。所以「0 条」只说明「没有第三方/工作流用 Deployment API 记录过部署」。
- **Actions 证实 18:41 的 push 事件真实发生**：`2026-11-04T10:41:45Z`（= 18:41:45 CST）`push` 到 `develop`，`head_sha=52de98d6`，这就是 PR #1 合并后的推送。
- repo 层 `hooks` 为空同样**不能**否定 GitHub App 集成（App 的 webhook 挂在 installation 上，不列在 repo hooks；本机 `gh` token 无权限查 installation，返回 401 JWT 解码失败）。
- **调查期间 develop 又前进了两次**：`475d500d`（PR #3 ACP-02）与 `91de2e44`（PR #2 ACP-03），均由 ACP-04 在途任务合并（14:51Z 起的 Actions run 可证）。两次合并**同样零迁移文件**（`git diff --name-only 52de98d6..91de2e44 -- backend/alembic/versions` → 0 个）。若 Railway watch 的确实是 GitHub `develop`，这三次合并会各自触发一次部署 —— 后果面同样是「正常部署 + 无迁移变更」。

### 1.5 18:41 合并的改动面（是否含迁移文件）

```
$ git show -s --format='%H%n%P%n%aI%n%s' 52de98d6
52de98d68b058933ae45b0f8c6d9355547d8532e
d5ac2c1a7dfe4758197dc087c0a33459e7cc0ce3 6df42ab0a43aae31f33afa727e6af1a8c5aab6d4
2026-11-04T18:41:35+08:00
Merge pull request #1 from yuanqingsong2024/feat/quota-free-tier-20261104

$ git show 52de98d6 --stat
 backend/services/quota_engine.py                   |  32 +-
 backend/tests/unit/test_qa1016_quota_refund.py     |   7 +-
 .../CI-28-03-nextactions-evidence-t_895dbb0a.md    |  61 ++++
 .../competitor-ideas-dev-report-2026-10-28.md      | 342 +++++++++++++++++++++
 .../quota-free-tier-impl-2026-11-04.md             | 222 +++++++++++++
 docs/testing/smoke-runs/2026-11-01.md              | 254 +++++++++++++++
 frontend/src/components/NextActionsPanel.vue       |  13 +
 .../composables/__tests__/useNextActions.spec.ts   | 191 ++++++++++++-
 frontend/src/composables/useNextActions.ts         |  79 ++++-
 pricing.json                                       |  14 +-
 10 files changed, 1172 insertions(+), 43 deletions(-)
```

结论：**该次合并不含任何 `backend/alembic/versions/` 迁移文件**，与上游回执「零 migration 变更」一致（本次独立复跑确认）。

### 1.6 迁移文件清单

```
$ git ls-tree -r --name-only 52de98d6 | grep 'backend/alembic/versions' | wc -l
39
```

清单（39 个，节选首尾）：

```
backend/alembic/versions/2026_08_01_add_geo_tables.py
backend/alembic/versions/2026_08_04_add_event_tracking_tables.py
…
backend/alembic/versions/2026_10_28_p1b_quota_usage.py
backend/alembic/versions/2026_10_28_p1b_saved_keywords_org.py
backend/alembic/versions/a1f2b3c4d5e6_add_geo_report_jobs.py
backend/alembic/versions/add_organizations.py
backend/alembic/versions/bd5a042d4d5c_geo_trusted_closed_loop.py
backend/alembic/versions/initial_schema.py
backend/alembic/versions/merge_unify_develop_v1_merge_heads_align_schema_agent_audit.py
```

### 1.7 其它部署配置扫描（避免只看 railway.json 漏判）

```
$ find . -maxdepth 3 \( -name 'railway.toml' -o -name 'railway.json' -o -name 'Procfile' -o -name 'nixpacks.toml' -o -name 'Dockerfile' -o -name '.railway' \) \
    -not -path './node_modules/*' -not -path './frontend/node_modules/*' -not -path './backend/venv/*'
./Procfile
./railway.json
```

`Procfile` 内容（2 行）：

```
# Railway 启动命令：工作目录切到 backend/，然后运行 uvicorn
web: cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT
```

另有一处**独立于 Railway 的 GitHub Actions 部署面**（列出以免漏判，不在本卡处置范围）：

```
$ ls .github/workflows/
ci.yml  deploy-crawler.yml  performance-monitoring.yml
```

`deploy-crawler.yml` 的触发面：`on.push.branches: [main, develop]` + `paths` 限定 crawler 相关文件；其 `deploy` / `verify` / `rollback` job 全部带 `if: github.ref == 'refs/heads/main'`，而 **GitHub 无 main 分支 ⇒ 这几个 job 实际上永远不会执行**（只有 `test` job 会跑）。该 workflow 不部署到 Railway，仅用于 crawler 脚本部署，与本卡的生产误触发无直接关系，但可作为「仓库配置面存在 main 分支假设却未建 main」的旁证。

### 1.8 Railway CLI 状态（未授权，本次复跑确认）

```
$ railway --version
railway 5.26.1

$ railway status
Unauthorized. Please login with `railway login`

$ [ -n "$RAILWAY_TOKEN" ] && echo SET || echo "RAILWAY_TOKEN NOT set"
RAILWAY_TOKEN NOT set
```

结论：**本机没有任何可用的 Railway 凭据**（无 `~/.railway` 登录态生效、无环境变量 token）⇒ 面板侧事实一律不可自证，不得臆造。

### 1.9 数据库迁移落库路径（紧急风险判据的实测结果）

`backend/alembic/env.py`（`52de98d6` 树内）已改为调用单一事实源：

```python
# 优先级（P0 修复兑现注释，第二十八节）：显式 DATABASE_TYPE=sqlite（本地语义）
#   > DATABASE_URL 以 postgres 开头（Railway 主路径，不再要求 DATABASE_TYPE）
#   > 显式 postgresql 的 PG_* 回退
#   > 其他 DATABASE_URL > 默认 SQLite
# ⚠️ 历史缺陷（已修）：原代码 `os.getenv("DATABASE_TYPE", "sqlite")` 默认 sqlite，
# 使 DATABASE_URL 被首分支忽略 → Railway 迁移落进容器内 SQLite（RC=0 但 PG 未变）。

DB_URL, _chosen_type = _resolve_db_url(
    database_type=os.getenv("DATABASE_TYPE"),
    database_url=os.getenv("DATABASE_URL", ""),
    …
)
```

```
$ git log --oneline --all -- backend/core/db_url_resolution.py
39c6619d fix(db): g202 run_migrations 回归修复 + QUOTA_MONTH_TZ 兑现 + 顺序依赖修复
8b586f1e fix(db): P0 DATABASE_URL 决策修复——迁移真正落 PostgreSQL（第二十八节）

$ git ls-tree -r --name-only 52de98d6 | grep db_url_resolution
backend/core/db_url_resolution.py
backend/tests/unit/test_db_url_resolution.py
```

结论：**「迁移落进容器内 SQLite」的旧缺陷已在当前 develop 代码面修复**。只要 Railway 注入了 `DATABASE_URL` 且其值以 `postgres` 开头，`alembic upgrade head` 就会落到 PostgreSQL。残留的不确定项只剩「面板上 `DATABASE_URL` 的实际取值是否真的是 PG 连接串 / `DATABASE_TYPE` 是否被显式设成 `sqlite`」（`DATABASE_TYPE=sqlite` 会覆盖，见 §4 确认项 4）。这一条把本卡的**紧急风险从「很可能」降级为「需面板排除」**。

> 注：`backend/core/settings.py` 的业务侧默认值仍是 `database_type: str = Field(default="sqlite")`，但迁移链路走 `env.py → resolve_db_url`，不依赖该默认值；应用启动侧的 `database_config.py` 同样共用 `resolve_db_url`（P0 修复的第二个落点）。

---

## 2. 对「11-04 18:41 合并后有没有触发部署」的判定

**能自证的部分（有证据）**：
1. 18:41:35 在 GitHub `develop` 上产生了 merge commit `52de98d6`；
2. 18:41:45（10:41:45Z）GitHub 收到 `push` 事件并触发了 `CI` workflow（run 41815863085，`head_sha=52de98d6`）——说明**推送事件本身确实发生了**，Railway 若订阅同一仓库的 push，事件侧条件是满足的；
3. 该 commit **零迁移文件变更**，因此即便触发了部署，`alembic upgrade head` 也不会引入新 schema 变更（最多补齐历史上未执行的迁移）。

**不能自证的部分（必须面板确认）**：
- Railway 项目是否连的是 GitHub 仓库（而不是 Gitee `origin`，后者的 `develop` 停在 `59439a24`，根本不含 `52de98d6`）；
- 若连 GitHub，生产服务的 trigger branch 是否为 `develop`；
- 是否开了 `Wait for CI`（若开着，而仓库 CI 长期 failure，则部署会被置 `SKIPPED`——这可能解释「没有部署发生」）；
- 18:41 之后 Railway Deployments 列表里是否新增记录，以及该记录的 pre-deploy/release 阶段日志是否显示 `alembic upgrade head` 输出。

**明确结案口径**：本卡**不宣称**「18:41 触发了生产部署」，也**不宣称**「没有触发」。可确证的只有：推送事件已发生、迁移面为空、迁移落 SQLite 的旧缺陷已修；**是否发生 Railway deployment 必须由用户在面板按 §4 的步骤判定**（判定方法已给出，逐条可照做，不需要猜测）。

---

## 3. 需用户在 Railway 面板确认的清单（逐条可照做）

> 本机 CLI 无授权，以下 5 项**全部**需用户操作。每项给出：路径 / 看什么 / 期望值 / 异常值含义 / 记录方式。

### 3.0 前置：让本机 CLI 能查（二选一）

**方式 A（推荐，浏览器 OAuth）**

```bash
railway login          # 会打开浏览器，用 Railway 账号确认
railway status         # 验证：应输出已链接的 project / environment，而不是 Unauthorized
railway environment    # 列出/选择 environment（若子命令不存在，`railway --help` 确认；也可 `railway environment list`）
```

> 注意：`railway login` 只建立本机凭据，**不会**触发部署、不会改面板设置。登录后建议先 `railway status`（只读），在未 `railway link` 前不要执行 `railway up` / `railway redeploy`。

**方式 B（browserless，需 token）**

1. Railway 面板 → Account Settings → Tokens → 创建 **Project Token**（或 Account Token，权限最小化为准）；
2. 本机：`export RAILWAY_TOKEN=<token 值>`（**不要写进任何文件、不要贴进聊天**）；
3. 验证：`railway status` 应能识别项目；`railway environment list`（或 `railway environment`）应列出环境。

**验证判据**：`railway status` 若仍返回 `Unauthorized` ⇒ 凭据未生效，重做；若报「No project linked」⇒ 需要在项目目录执行 `railway link`（只读关联，不部署）。

### 3.1 【最关键】Railway 项目实际连接的是 GitHub 还是 Gitee？

- **路径**：Railway 面板 → 打开项目 → 左上角项目名 → **Settings**（或服务卡片 → **Service → Source**）。
- **看什么**：`Source Repo` / `Connected Repository` 字段里显示的仓库 URL 与 provider 图标；再看该服务 **Deployments** 页每条部署卡片是否带 commit 信息（`owner/repo@sha`）。
- **判定**：
  - 显示 `github.com/yuanqingsong2024/autograph-ai` ⇒ 连 GitHub（那么 GitHub 侧的 push 事件与本项目直接相关）；
  - 显示 `gitee.com/moments_of_eternity/autograph.ai` ⇒ 连 Gitee（那么 18:41 的 GitHub 合并**不会**触发它，风险面应改到 Gitee 的分支策略上）；
  - 若 Source 是「Docker Image」或无 repo（用 `railway up` 上传）⇒ 自动部署未启用，本次合并不可能触发部署，但需要评估「谁在什么时候手动 up」。
- **记录**：把仓库 URL 原文与截图路径记入回执（**不要**记录任何环境变量值）。

### 3.2 分支 watch 规则（哪些 push 会触发 build/deploy）

- **路径**：Railway 面板 → 该项目 → 对应服务 → **Settings → Source / GitHub** 区块 → **Trigger Branch**（触发分支）；同区块查看 **Watch Paths**（若配置了，只有命中路径的 push 才部署）。
- **同时看**：**Settings → Deploy** 区块的 **Wait for CI** 开关状态。
- **判定**：
  - Trigger Branch = `develop` ⇒ 每次 develop push 都会 build+deploy（= 本卡风险成立）；
  - Trigger Branch = 其它分支 ⇒ 记录该分支名，并核对该分支在 GitHub/Gitee 上是否存在（GitHub 无 main）；
  - Wait for CI = ON 且仓库 CI 长期 failure ⇒ 部署会被跳过，需查看 Deployments 里的 `SKIPPED` 记录（点 **Show Skipped**）。
- **记录**：trigger branch 名、watch paths（有/无及内容）、Wait for CI 开关状态。

### 3.3 environment 数量与 production/staging 是否分离

- **路径**：Railway 面板 → 项目页顶部 environment 下拉框（通常显示 `production` 等）；或 CLI `railway environment list`。
- **判定**：
  - 只有 `production` 一个 ⇒ (a) 方案只能走「退化形态」（develop 完全不自动部署）或先建 staging；
  - 有 `production` + `staging`（或类似） ⇒ 记录各自 service 的 trigger branch 与变量差异（尤其 `DATABASE_URL` 是否指向不同库）。
- **记录**：environment 名称列表；每个 environment 的 service 数、trigger branch。

### 3.4 18:41 之后是否产生过 deployment，以及 `releaseCommand` 是否真的执行过

- **路径**：面板 → 服务 → **Deployments** 列表（按时间倒序）。
- **看什么**：
  1. 是否有 `2026-11-04 18:41`（±10 分钟）之后创建的部署记录，状态（`SUCCESS` / `FAILED` / `SKIPPED` / `CRASHED`）；
  2. 点开该部署 → **Build Logs** 找 pre-deploy/release 阶段（日志中会打印 `Running upgrade …` 或 `alembic` 输出）；
  3. CLI 也可：`railway deployment list --service <service> --environment <env> --json | head`。
- **判定**：
  - 有部署且 pre-deploy 日志显示 alembic 执行 ⇒ 触发了，且迁移跑过（因本次零迁移，输出应为 `Running upgrade` 无新增或直接 `(no changes)`）；
  - 有部署但无 pre-deploy 日志 ⇒ 说明 `releaseCommand` 字段当前**未被 Railway 识别**（旧字段兼容性问题，见 §7.2），需记录并升级处置；
  - 无部署记录 ⇒ 要么未连 GitHub/未 watch develop，要么被 Wait for CI 跳过，回到 3.1/3.2 交叉验证。
- **记录**：部署 ID、时间戳、状态、pre-deploy 日志关键行（不含密钥）。

### 3.5 当前生产 `DATABASE_TYPE` / `DATABASE_URL` 的实际取值

- **路径**：面板 → 服务 → **Variables**（`DATABASE_URL` 若来自 PostgreSQL 插件，通常以引用形式 `${{Postgres.DATABASE_URL}}` 存在）；Postgres 插件 → **Connect** 页可看完整连接串。
- **判定**：
  - `DATABASE_URL` 以 `postgresql://` / `postgres://` 开头且指向 Railway 插件 ⇒ 迁移落 PG（正常）；
  - `DATABASE_TYPE` 被显式设为 `sqlite` ⇒ **危险**：会覆盖 URL 判定（§1.9 优先级第 1 条），迁移会落容器内 SQLite，必须纠正；
  - 两者都不存在 ⇒ 应用会默认 SQLite，需立即纠正。
- **记录**：只记录「变量名 + 类型前缀（`postgresql://` / `sqlite:`）+ 是否存在」，**不得**记录用户名/密码/host 明文。本文档所有引用一律用占位符 `DATABASE_URL_VALUE_PLACEHOLDER`。

---

## 4. 方案对比

> 三个方案都按「机制 / 生效范围 / 优点 / 缺点与风险 / 对 `railway.json` 改动量 / 回滚办法 / 操作人」七元组写。方案 (a)(b) 为交接卡指定必写项，(c) 为补充。

### 方案 (a) 分支/环境隔离：生产只 watch 发布分支，develop 不自动上生产

**机制**：在 Railway 服务设置里把生产服务的 **Trigger Branch** 改为发布分支（建议 `main`）；`develop` 的 push 不再自动部署到生产。二选一落地：
- 有 staging environment 时：develop 部署到 staging（staging 服务的 trigger branch = `develop`），生产只 watch `main`；
- 无 staging environment 时（退化形态）：生产只 watch `main`，develop **完全不自动部署**，需要时用面板 `Deploy Latest Commit` 或 `railway up` 手动触发。

**生效范围**：部署触发层 —— 一次 push 是否进入 build → pre-deploy → deploy 全链路。覆盖面比 (b) 大（(b) 只覆盖 pre-deploy 阶段）。

**优点**：
1. 同时挡住两类风险：未审阅代码上生产 + 迁移误执行；(b) 只挡后者。
2. 是面板机制，不依赖脚本里的环境变量判断，不会「环境名不匹配就静默失效」。
3. 不受 Config-as-Code 弃用影响（§7.1），长期有效。
4. 顺带减少 develop 高频 push 对生产 build 队列/构建时长的消耗。
5. 与「releaseCommand 失败 ⇒ 部署失败」的语义解耦：即使以后迁移失败，也只影响发布分支的发布，不会因 develop 日常提交引发生产失败告警。

**缺点与风险**：
1. **前置硬约束：GitHub 当前无 `main`/`master` 分支**（§1.3 实测）。必须先建发布分支并约定「develop → main」的发布动作，这是一次**发布流程变更**（需要产品/指挥官拍板分支模型），不是纯技术开关。
2. 建分支与改 watch 的**顺序**需要谨慎：若先建 `main` 再从 `develop` 推内容，且 Railway 当时 watch 的是 `main`，则该 push 会触发一次生产部署（内容是当前 develop 的副本）——这未必是坏事，但必须**显式预期**，不能在不知情下发生。建议顺序：先在面板把 trigger branch 改为 `main`（此时 `main` 尚不存在 ⇒ 不会触发任何部署）→ 再创建 `main` 分支（这一次 push 会触发一次部署，需用户在场确认）→ 验证。
3. 无 staging 时，develop 完全没有自动部署环境，联调/验收需要手动触发，团队体验下降。
4. 需要用户面板操作（本卡无权执行），无法用代码 diff 评审，只能靠截图/记录留痕。
5. Config-as-Code 弃用后（2026-12-01），trigger branch 属于面板服务设置，需在 IaC 迁移时一并纳入 `.railway/railway.ts`，否则未来 IaC apply 可能覆盖回旧值（需在迁移时核对）。

**对 `railway.json` 改动量**：**0 行**（本方案不动代码配置）。

**回滚办法**：面板把 Trigger Branch 改回 `develop`（1 分钟，立即生效，下一次 push 即恢复自动部署）；新建的 `main` 分支保留无害（不删也不影响）；若新建了 staging environment，直接删除该 environment（不影响 production）。**不需要**任何代码回滚，不产生 git 历史噪音。

**操作人**：用户（Railway 面板）为主；建 `main` 分支属仓库操作，需用户/指挥官明确授权（本卡明确不碰）。

---

### 方案 (b) releaseCommand 内加环境判断

**机制**：把 `deploy.releaseCommand` 从无条件命令改为按环境分支。两种写法：

**(b-1) shell 条件写法**（改 1 行）：

```json
"releaseCommand": "if [ \"$RAILWAY_ENVIRONMENT_NAME\" = \"production\" ]; then cd backend && alembic upgrade head; else echo \"skip migrations in $RAILWAY_ENVIRONMENT_NAME\"; fi"
```

**(b-2) 官方 per-environment override 写法**（`railway.json` 增加 `environments` 块）：

```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": { … },
  "deploy": {
    "releaseCommand": "cd backend && alembic upgrade head",
    "numReplicas": 1,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  },
  "environments": {
    "production": { "deploy": { "releaseCommand": "cd backend && alembic upgrade head" } },
    "staging":    { "deploy": { "releaseCommand": "echo skip migrations in staging" } }
  }
}
```

官方文档明确支持 `environments.[name]` 覆盖，优先级为：**环境特定代码配置 > 基础代码配置 > 服务设置**（来源见 §7.2）。因此 (b-2) 比 (b-1) 更「声明式」，不依赖 shell 兼容性。

**生效范围**：只影响 **pre-deploy / release 阶段是否执行 `alembic upgrade head`**。**不阻止代码部署**：develop push 仍会把新代码 build 并部署到生产。

**优点**：
1. 改动最小（(b-1) 1 行 / (b-2) 增加 1 个块），可代码评审、可 diff、可 git 回滚；
2. 不需要建分支、不需要改发布流程；
3. 对「迁移误执行」这个最危险动作有直接、精准的保护；
4. 不依赖面板权限（代码合并即生效），在面板授权迟迟拿不到时是唯一可落地的止血手段。

**缺点与风险**（这是本方案的核心，必须写清）：
1. **只挡迁移、不挡部署**：develop push 仍会把未审阅代码上生产。本卡标题是「生产防误触发」，若诉求是「防 develop 误上线」，(b) 只解决了一半。
2. **环境名静默失效风险（最严重）**：判断依赖 Railway 注入的 `RAILWAY_ENVIRONMENT_NAME`，其值是「environment name of the service instance」（官方定义，§7.2）。若团队把环境命名为 `Production` / `prod` / `开发` 等，`= "production"` 不匹配 ⇒ 生产**不跑迁移**，而部署照常成功 ⇒ schema 静默漂移，比「迁移跑错」更难发现。上线前必须用面板/日志确认环境名精确值。
3. **`|| true` 是陷阱**：(b) 若采用「非生产跑迁移 + `|| true`」的写法，等价于吞掉失败；若把 `|| true` 也用到生产，会造出「迁移失败但部署成功」的最坏状态（运行时代码与库不一致）。**本文档明确不推荐 `|| true` 用于生产**。
4. 旧字段兼容性：仓库现用 `deploy.releaseCommand`（旧名），官方现行配置字段是 `deploy.preDeployCommand`（§7.2）。若 Railway 对旧字段的兼容读取发生变化，条件逻辑可能整体不生效（§3.4 的日志核对就是为发现这一点）。
5. 多环境共享同一份 `railway.json`；(b-2) 通过 `environments` 块解决，但等于把**环境名硬编码进仓库**，重命名/新增环境时静默失配（新增环境无 override ⇒ 落到 base config ⇒ 又会跑迁移）。
6. **时效性致命伤**：Config as Code 已于官方文档标注 **deprecated，2026-12-01 硬截止**（§7.1）。今天是 2026-11-04，本方案有效期**不足 1 个月**；到期后 `railway.json` 不再被读取，条件逻辑整体失效，届时必须迁移到 `.railway/railway.ts`（IaC）重新表达。

**对 `railway.json` 改动量**：(b-1) 1 行（`releaseCommand` 字符串替换）；(b-2) 约 6–8 行（新增 `environments` 块）。

**回滚办法**：`git revert` 对应 commit（或直接把 `releaseCommand` 改回原字符串）。**注意**：回滚提交推送到 `develop` 会**再次触发一次部署**（若 (a) 未落地），所以回滚前应先在面板确认 watch 状态，或接受这一次部署。若用 (b-2)，也可只 `git revert` 该块。

**操作人**：代码侧（下游 RDG-02 实施 + 评审），合入需指挥官/用户确认（合并到 develop 即会触发部署）。

---

### 方案 (c)（补充）迁移改为手动流水线/独立 job，移除 releaseCommand

**机制**：删除 `deploy.releaseCommand`；迁移由显式动作执行：
- 人工：面板 Shell / `railway run --service <svc> alembic upgrade head`；
- 或 CI：GitHub Actions + Railway Project Token 执行 `railway run`。

**生效范围**：pre-deploy 阶段完全移除迁移；部署链路只剩 build + start。

**优点**：
1. 部署与迁移彻底解耦，迁移时机由人掌握（可在低峰期、可先备份）；
2. 不再有「任何 push 都自动跑迁移」的隐式行为；
3. 代码改动极小（删除 1 行），且不受环境名影响。

**缺点与风险**：
1. **漏执行风险**：部署成功但迁移没跑 ⇒ 新代码访问不存在的表 ⇒ 5xx。必须配合「部署 checklist + 部署后健康检查」；
2. 依赖人的纪律与权限（面板/CLI 可用）；
3. `railway run` 会用生产变量在**本地**执行命令 —— 如果命令写错（例如误连本地 sqlite），后果不可控；需要在容器 Shell 里执行更安全；
4. 仍然需要面板/CLI 授权，且与 (a) 一样是流程性方案，不是「配置一改就完事」。

**对 `railway.json` 改动量**：删除 1 行。

**回滚办法**：把 `releaseCommand` 加回（同样面临「推送触发部署」的问题）。

**操作人**：代码 + 运维流程（用户）。

---

### 方案对比总表

| 维度 | (a) 分支/环境隔离 | (b) releaseCommand 环境判断 | (c) 迁移改手动 |
|---|---|---|---|
| 挡住「未审阅代码上生产」 | ✅ 是 | ❌ 否（只挡迁移） | ❌ 否 |
| 挡住「迁移误执行」 | ✅ 是（连带） | ✅ 是（依赖环境名正确） | ✅ 是（改为人工） |
| 静默失效风险 | 低（面板设置可见可核对） | **高**（环境名/字段兼容/`|| true`） | 中（漏执行） |
| `railway.json` 改动 | 0 行 | 1 行 / +8 行 | −1 行 |
| 需要建 main 分支 | ✅ 需要（当前没有） | ❌ 不需要 | ❌ 不需要 |
| 需要面板操作 | ✅ 是 | ❌ 否（代码合并即可） | 部分 |
| 受 2026-12-01 Config-as-Code 截止影响 | ❌ 不受 | **✅ 受（<1 个月失效）** | ❌ 不受 |
| 回滚难度 | 极低（面板 1 分钟） | 中（revert 触发部署） | 中 |
| 团队体验影响 | 中（多一次 promote 动作） | 无 | 中（多一步人工迁移） |

---

## 5. 推荐项（单一推荐 + 理由 + 分阶段落地）

### 推荐：**方案 (a) 分支/环境隔离**（生产只 watch 发布分支，develop 不自动上生产）

**为什么推荐 (a)**：
1. 本卡要防的是「develop push 误触发生产」——(a) 在**触发层**阻断，同时消灭「误部署」和「误迁移」两个风险；(b) 只消灭后者，留下最大的敞口。
2. (a) 的机制是面板设置，不依赖环境变量名、不依赖 shell 兼容性、不随 Config-as-Code 2026-12-01 截止失效；生产防护最不能容忍「静默失效」，而 (b) 恰恰把正确性押在「环境名恰好叫 production」上。
3. (a) 的回滚成本最低（改一个下拉框，1 分钟），且不产生 git 历史噪音、不触发新的部署。
4. 副作用可控：多一次「develop → 发布分支」的 promote 动作，是行业标准做法（trunk-based + release branch），不是额外负担。

**为什么不推荐 (b) 作为主方案**：
- 它不阻止部署本身，只把迁移按环境开关，等于「门禁只锁了保险柜、没锁仓库门」；
- 环境名匹配失败时**静默跳过生产迁移**，会产生比现状更隐蔽的 schema 漂移；
- `railway.json` 将在 2026-12-01 后停止被读取（官方硬截止），届时补丁整体失效，等于一个月后必须重做一遍。

**为什么 (b) 仍有价值**：如果用户在 P1 面板核实时发现「生产确实 watch GitHub develop、且暂时没有 staging、且短期内不能让 develop 停止部署」，(b-2) 可作为**短期止血补丁**（< 1 个月），但必须在 Config-as-Code 截止前完成 IaC 迁移或改用 (a)。这是「过渡」不是「终局」。

### 分阶段落地顺序（先做什么、什么条件下才做下一步）

| 阶段 | 动作 | 前置条件 | 操作人 | 风险 |
|---|---|---|---|---|
| **P0（本卡，已完成）** | 证据采集 + 方案对比（本文档）。零变更 | — | architect | 无 |
| **P1** | 用户 `railway login`（或配 `RAILWAY_TOKEN`）→ `railway status` 验证 → 按 §3.1–3.5 逐项确认，把结果记入回执 | 用户在场 | 用户 | 只读，无 |
| **P2** | 按 P1 结论二选一路径：<br>• 若连 GitHub 且 watch `develop` ⇒ 走 (a)：先把 trigger branch 改为 `main`（此时 main 不存在、不触发），再建 `main`（触发一次已知内容的部署），如需 staging 则新建 environment 并把 develop 指过去<br>• 若连 Gitee ⇒ 风险面转到 Gitee，方案 (a) 需改为「Gitee 发布分支策略或关闭 Gitee 自动部署」，重新评估<br>• 若未连 repo（CLI 上传）⇒ 无需 (a)，改为禁用/规范化手动 up | P1 结论明确 + 指挥官授权面板变更 | 用户 + 指挥官 | 建 main 那一刻会触发一次部署（内容 = 当前 develop，零迁移） |
| **P3（可选，仅当 P2 暂时做不了）** | 下游 RDG-02 在 `railway.json` 用 (b-2) 形式加 per-environment `releaseCommand` 兜底 | 用户确认环境名精确值 = `production`；且接受该补丁 2026-12-01 失效 | backend（RDG-02）+ 评审 | 环境名失配会静默跳过生产迁移 → 必须有面板日志核对 |
| **P4（流程固化）** | 写入发布规范：生产发布只经发布分支；迁移只在生产 pre-deploy 执行；develop 合并不等于上线 | P2 完成 | 指挥官/PM | 无 |
| **P5（时效性任务，建议单开卡）** | Config-as-Code 迁移：`railway.json` → `.railway/railway.ts`（2026-12-01 硬截止前） | 独立排期 | architect + backend | 未迁移则所有基于 railway.json 的配置（含 (b)）失效 |

> 关键闸门：**P3 只有在 P2 无法执行时才做**；P2 一旦落地，P3 的 releaseCommand 判断就只是冗余兜底（可做可不做）。P5 是硬时限任务，与本卡方案选择无关，必须单独立项。

---

## 6. 时效性约束（新增发现，必须上报指挥官）

**Railway Config as Code（`railway.json` / `railway.toml`）已被官方标注 deprecated，硬截止 2026-12-01**：

- 来源：<https://docs.railway.com/infrastructure-as-code>（IaC vs Config as Code 对照表，明确 "Existing Config as Code files stop being read on 2026-12-01 (hard cutoff)"）
- 影响：今天 2026-11-04，**距今不足 1 个月**。任何通过修改 `railway.json` 实现的防护（即方案 (b)）都只有短命效果；`build.builder=NIXPACKS`、`PYTHON_VERSION=3.12`、`releaseCommand`、`numReplicas`、`restartPolicy*` 全部需要迁移到 `.railway/railway.ts`。
- 建议：本卡不处置，但**强烈建议单开一张卡**（交 architect + backend），排期在 2026-11-20 前完成迁移设计与实施，留出验证窗口。

**另一处时效性/兼容性风险**：仓库 `railway.json` 使用的是旧字段 `deploy.releaseCommand` 与旧 schema URL（`railway.app/railway.schema.json`），而官方现行配置文档使用 `deploy.preDeployCommand`（见 §7.2）。旧字段当前是否仍被兼容读取，无法从仓库侧证明——§3.4 的面板日志核对即为验证手段。若日志中看不到 pre-deploy 输出，说明该字段未被识别，这会把「迁移是否会自动执行」的结论整个推翻，需立即上报。

---

## 7. 官方文档依据（方案 (b) 的变量名与语义均经官方文档核实）

### 7.1 Config as Code 弃用与硬截止

- <https://docs.railway.com/config-as-code/reference>：Config as Code 定义、`railway.json`/`railway.toml`、「Configuration defined in code will always override values from the dashboard」、「The resulting build and deploy config will be used **only for the current deployment**」。
- <https://docs.railway.com/infrastructure-as-code>：**"Config as Code is deprecated. Prefer Infrastructure as Code (`.railway/railway.ts`)"**；对照表 "Existing Config as Code files stop being read on **2026-12-01** (hard cutoff)"。
- <https://docs.railway.com/config-as-code>：同样标注 deprecated 与 2026-12-01 硬截止。

### 7.2 releaseCommand / pre-deploy 语义与「多 environment 能否各自覆盖」

- **多 environment 可覆盖（官方明确支持）**：<https://docs.railway.com/config-as-code/reference> —— "Configuration can be overridden for a specific environment by nesting it in a `environments.[name]` block. When resolving the settings for a deployment, Railway will use this priority order: 1. Environment specific config in code 2. Base config in code 3. Service settings"，示例即 `environments.staging.deploy.startCommand`。⇒ **(b-2) 写法有官方依据，不必用 shell if 硬拼**。
- **pre-deploy 执行位置**：<https://docs.railway.com/deployments/pre-deploy-command> —— "Pre-deploy commands execute between building and deploying your application… They execute within your private network and have access to your application's environment variables."
- **失败语义（方案 (b) 成败关键）**：同页 —— **"If your command fails, it will not be retried and the deployment will not proceed."**；且 "Pre-deploy commands execute in a separate container from your application. Changes to the filesystem are not persisted and volumes are not mounted."
- 历史佐证：<https://railway.com/changelog/2025-01-10-pre-deploy-command> —— "It is important to note that the deployment of your app will fail if the pre-deploy command fails!"（同样说明失败 ⇒ 部署失败；该 changelog 也说明该能力是 2025-01 引入，对应旧称 release phase/releaseCommand）
- 超时控制：同 pre-deploy 页 —— 默认无超时；可在 service settings 设 **Pre-deploy Timeout**（1–3600 秒），超时则容器被移除、部署失败。⚠️ 对 `alembic upgrade head` 这种**可能长时间持锁**的命令，建议设超时（例如 600 秒），否则一个卡住的迁移会把部署无限期挂起。

> ⚠️ 字段名注意：仓库用 `deploy.releaseCommand`（旧名），官方现行文档写 `deploy.preDeployCommand`（IaC DSL 为 `preDeploy`；`railway config pull` 渲染为 `deploy: { preDeployCommand: [...] }`，来源 <https://docs.railway.com/infrastructure-as-code/reference>）。本卡**无法验证旧字段当前是否仍被识别**，§3.4 的日志核对是唯一可靠手段。

### 7.3 Railway 注入的环境变量名（供方案 (b) 使用）

- **`RAILWAY_ENVIRONMENT_NAME`**：官方变量参考 —— "The environment name of the service instance"（<https://docs.railway.com/variables/reference>；同一表格还列 `RAILWAY_ENVIRONMENT_ID`、`RAILWAY_PROJECT_NAME`、`RAILWAY_PROJECT_ID`、`RAILWAY_SERVICE_NAME`、`RAILWAY_SERVICE_ID`、`RAILWAY_DEPLOYMENT_ID`、`RAILWAY_REPLICA_ID` 等）。
- **`RAILWAY_ENVIRONMENT`**：官方指南亦将其列为 Railway-provided variable（<https://docs.railway.com/guides/build-time-vs-runtime-secrets>：「Railway-provided variables like `RAILWAY_ENVIRONMENT`」；Dockerfile 指南 <https://docs.railway.com/builds/dockerfiles> 同）。Railway 官方 SDK 文档列出的引用名同时包含 `RAILWAY_ENVIRONMENT` 与 `RAILWAY_ENVIRONMENT_ID`（<https://github.com/railwayapp/railway-ts-sdk/blob/main/docs/railway-config-dsl.md>）。
- **实测旁证（第三方，非官方）**：Railway Central Station 多个用户线程显示容器内 `RAILWAY_ENVIRONMENT_NAME` 的实际值为 `production`（例如 <https://station.railway.com/questions/service-variables-not-injected-into-runn-55e712e7>：`RAILWAY_PROJECT_NAME = merry-spontaneity`、`RAILWAY_ENVIRONMENT_NAME = production`）。这佐证了取值形态，但**不保证本项目的环境名就叫 production**。
- **git 集成相关**：`RAILWAY_GIT_BRANCH`、`RAILWAY_GIT_COMMIT_SHA`、`RAILWAY_GIT_REPO_OWNER`、`RAILWAY_GIT_REPO_NAME` 会由 git 触发的部署注入（第三方 SDK 整理：<https://github.com/kartikgola/opentelemetry-resource-detector-railway/blob/main/doc.go>）。**这是一个额外的面板判定抓手**：如果生产容器里存在 `RAILWAY_GIT_BRANCH`，说明该部署来自 git 集成（可进一步看它的值是 develop 还是 main）；若不存在，说明是 CLI/镜像上传部署。

> 结论性提示：方案 (b) 应使用 **`RAILWAY_ENVIRONMENT_NAME`**（官方文档语义明确 = 环境名），不要用 `RAILWAY_ENVIRONMENT`（官方未在变量参考表给出明确取值语义，只作为「Railway-provided variable」被引用，语义可能与 ID/别名混用）。两者都应在面板/日志实证后再写进条件。

### 7.4 Git 集成与分支触发（方案 (a) 的依据）

- <https://docs.railway.com/deployments/github-autodeploys>：**"Services linked to a GitHub repository automatically deploy when new commits are pushed to the connected branch"**；"To update the branch that triggers automatic deployments, go to your **Service Settings** and choose the appropriate **trigger branch**"；另有 **Watch Paths**（paths 不匹配则不部署，空 commit 不触发）与 **Wait for CI**（新部署停在 `WAITING`，任一 GitHub Actions 工作流失败则部署 `SKIPPED`，生产继续跑旧版本）。
- <https://docs.railway.app/deploy/railway-up>（Services 页）：「Deploying from a GitHub repo… You must link your Railway account to GitHub, to enable Railway to connect to your GitHub repositories」——说明官方 git 集成路径是 GitHub App。**注意**：这不等于「Railway 只能连 GitHub」（也可用 Docker Image 或 CLI `railway up` 上传），因此实际连接源仍需面板确认（§3.1）。
- <https://docs.railway.com/guides/ship-on-merge-pr-canaries>：官方推荐的 trunk-based 发布模型（PR → merge 到 main → 自动部署生产 + Wait for CI + healthcheck 切流 + 一键回滚），正是方案 (a) 的官方范式参考。

---

## 8. 边界自证（本卡未越界，附实测输出）

| 边界 | 自证方式与结果 |
|---|---|
| 未改 `railway.json` | `git status --short` 无任何 modified tracked 文件（只有 untracked 文档） |
| 未碰 main/master | `git ls-remote --heads github \| grep -E 'refs/heads/(main\|master)'` → 无输出；未创建、未推送任何分支 |
| 未碰 `.env*` | 未 `cat`/未编辑任何 `.env` / `.env.production` / `.env.example`；`git status` 无 `.env*` 变更；本文档不含任何密钥明文（引用一律用 `DATABASE_URL_VALUE_PLACEHOLDER` 形式占位符） |
| 未部署、未跑迁移 | 未执行 `railway up` / `railway redeploy` / `railway run`；未 `railway login`（`railway status` 仍 `Unauthorized`）；未执行 `alembic upgrade` |
| 未改面板 | 无 Railway 凭据，物理不可达 |
| 只读操作 | 仅 `git log/show/ls-tree/ls-remote`、`git fetch github develop`（read-only）、`gh api`（GET）、`railway status`（失败） |
| 未干扰同行工作区 | 未 `git checkout` / `git stash` / `git add -A`；未提交任何文件；发现 ACP-04 正在向 `develop` 推送（`475d500d`、`91de2e44`），仅只读观察，未干预 |
| 产出未入库 | 本文档仅落盘，**未 commit、未 push**（push 到 develop 会触发部署，与本卡主题相悖） |

---

## 9. 待拍板 / 下一步

1. **【需用户】授权面板只读核实**：按 §3.0 配置 CLI 凭据，按 §3.1–3.5 逐项确认，把结论回填交接卡（尤其 §3.1 连的是 GitHub 还是 Gitee、§3.2 trigger branch、§3.4 18:41 部署记录）。
2. **【需指挥官】分支模型决策**：是否接受「develop → main」发布模型（方案 (a) 的前置）。这涉及团队发布流程，不是纯技术决定。
3. **【需指挥官】P3 是否排期**：若 P1 结论是「确实 watch GitHub develop」但 P2 短期做不了，是否授权 RDG-02 先上 (b-2) 止血补丁（注意 < 1 个月失效）。
4. **【建议单开卡】Config-as-Code 迁移（P5）**：2026-11-20 前完成 `.railway/railway.ts` 设计与实施，否则 2026-12-01 后 `railway.json` 全部配置（含 (b) 补丁）失效。
5. **【附】上游回执建议的 notify 脚本 bug**：交接卡 A 步提到「notify-linchen.sh 第 9 行 ENV_FILE 路径 bug 的修复 diff」——本卡是 Kanban 卡的「调查与方案」范围，未包含脚本修改授权；如需处置，请单独授权（该脚本属脚本层改动，可直接改）。

---

## 10. 附录：本次实跑命令清单

```bash
# 仓库与配置
git rev-parse --show-toplevel && git branch --show-current && git status --short
cat railway.json / read_file
git ls-files --error-unmatch railway.json
git log --oneline --all -- railway.json
git log -p --all -- railway.json

# 分支面
git remote -v
git ls-remote --heads github
git ls-remote --heads origin
git ls-remote --heads github | grep -E 'refs/heads/(main|master)'

# 合并面与迁移面
git show -s --format='%H%n%P%n%aI%n%s' 52de98d6
git show 52de98d6 --stat
git ls-tree -r --name-only 52de98d6 | grep 'backend/alembic/versions'
git diff --name-only 52de98d6..91de2e44 -- backend/alembic/versions   # → 0
git log --oneline 52de98d6..91de2e44

# GitHub API（只读 GET）
gh auth status
gh api repos/yuanqingsong2024/autograph-ai --jq '{default_branch,visibility,pushed_at,html_url}'
gh api repos/yuanqingsong2024/autograph-ai/deployments --paginate        # → []
gh api repos/yuanqingsong2024/autograph-ai/actions/runs --jq '…'
gh api repos/yuanqingsong2024/autograph-ai/hooks --jq '…'               # → 空
gh api repos/yuanqingsong2024/autograph-ai/installation                 # → 401（token 无权限）

# 部署配置扫描
find . -maxdepth 3 \( -name 'railway.toml' -o -name 'railway.json' -o -name 'Procfile' \
   -o -name 'nixpacks.toml' -o -name 'Dockerfile' -o -name '.railway' \) \
   -not -path './node_modules/*' -not -path './frontend/node_modules/*' -not -path './backend/venv/*'
ls .github/workflows/
sed -n '1,200p' .github/workflows/deploy-crawler.yml

# CLI 状态
railway --version
railway status
[ -n "$RAILWAY_TOKEN" ] && echo SET || echo "RAILWAY_TOKEN NOT set"

# 迁移落库路径
sed -n '1,100p' backend/alembic/env.py
sed -n '1,70p' backend/core/db_url_resolution.py
git log --oneline --all -- backend/core/db_url_resolution.py
```

---

**文档状态**：调查与方案完成，等用户 P1 面板核实结果 + 指挥官分支模型拍板。本卡未做任何生产侧变更。
