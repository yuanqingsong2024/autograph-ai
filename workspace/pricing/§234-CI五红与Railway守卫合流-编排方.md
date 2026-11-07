# §234 —— CI 五红合流 ＋ Railway 迁移守卫合入 `develop`

> 落档方：@orchestrator｜落档时刻：**2026-11-07 11:30 CST**｜合流分支 HEAD：`7a842023`
> 取数时刻统一标注在每节小标题内；全部结论均为**实跑取证**，非推断。

## 一、问题定性：CI 五红**不是**新改动引入，是「修复成果未合入」

用户授权「测试没问题就合并推送」后，编排方先定位红因（不猜）。

### 1.1 实测证据

| 项 | 取数时刻 | 实测结果 |
|---|---|---|
| `gh run list` | 11-07 01:0x CST | 编排方自己的两次 push（`0f48fc8e` / `65019350`）⇒ **5 个 job 全 failure** |
| `Backend · pytest` 日志 | 同上 | `ERROR: Could not find a version that satisfies the requirement volcenginesdkarkruntime>=0.1.0` |
| `PostgreSQL · Alembic` 日志 | 同上 | **同一个** `volcenginesdkarkruntime` 包名不存在 |
| `Content SDK · pytest` 日志 | 同上 | `ImportError: openai 库未安装` ＋ `ImportError: qianfan 库未安装` |
| `Frontend · quality and build` 日志 | 同上 | `vue-tsc` **24 个 TS 错误** |
| `Frontend · Playwright E2E` 日志 | 同上 | `Error: Timed out waiting 120000ms from config.webServer` |

### 1.2 根因：修复躺在 4 个未合并分支上

`git cherry -v origin/develop <branch>` 实测（取数 11-07 01:0x CST）：

| 分支 | 未进 develop（＋） | 已等价（－） |
|---|---|---|
| `fix/ci-deps-20261104` | **5** | 0 |
| `fix/ci-five-jobs-20261104` | **14** | 0 |
| `fix/ci-frontend-20261104` | **3** | 0 |
| `fix/ci-sdk-20261104` | **1** | 0 |
| `feat/railway-deploy-guard-20261104` | **1** | 0 |

⇒ 修复**存在、已验证全绿**（该分支上 5 个 PR run 全 `success`：41902636225 / 41898670963 / 41897456664 / 41895754880 / 41893955252），但**没进 `develop`** ⇒ 每次 push 都重现五红。

### 1.3 双向实证（`vue-tsc` 隔离 worktree 实跑，11-07 01:0x CST）

| worktree | `vue-tsc` 错误数 |
|---|---|
| `origin/develop` | **24** |
| `fix/ci-five-jobs-20261104` | **0** |

## 二、Railway 生产迁移红线（此前未解）

`railway.json` 合并前仍是 `"releaseCommand": "cd backend && alembic upgrade head"` ⇒ **无环境判断，push 即触发生产迁移**。

合并后变为 `"releaseCommand": "bash backend/scripts/railway_release.sh"`（守卫脚本，含 Railway 官方变量 `RAILWAY_ENVIRONMENT_NAME` 判定 ＋ 本地互锁 ＋ legacy/strict 双模式 ＋ 自带测试）。

## 三、合流操作（隔离 worktree，未污染任何既有 worktree）

- 新建 worktree `/Volumes/software/new-code/autograph-merge`，分支 `feat/merge-ci-railway-guard-20261107`，基线 `origin/develop` = `65019350`
- `git merge --no-ff fix/ci-five-jobs-20261104` ⇒ **无冲突**
- `git merge --no-ff feat/railway-deploy-guard-20261104` ⇒ **无冲突**
- 净改动：32 files changed / 1147 insertions(+) / 72 deletions(-)

## 四、验证（全部实跑，取数 11-07 11:2x CST，worktree `autograph-merge`）

| 项 | 命令 | 结果 |
|---|---|---|
| Railway 守卫自测 | `bash backend/scripts/tests/test_railway_release.sh` | ✅ RC=0（staging 跳过 / strict 缺名 exit=3 / strict 未知名 exit=4 / production dry-run exit=0） |
| 门禁（完整模式，非 `--fast`） | `PYTHONPATH=<wt> <权威 venv>/bin/python scripts/p1a_stage_gate.py` | ✅ **17/17 全绿**，RC=0 |
| 后端全量 | `pytest backend/tests -q` | ✅ **1411 passed / 5 skipped / 2 xfailed**，RC=0（比合并前 1410 多 1 = CI 修复分支新增的 `test_qa_r4_website_audit.py`） |
| 前端类型检查 | `npx vue-tsc --noEmit -p tsconfig.json` | ✅ **0 错误**（合并前 24） |
| 前端单测 | `npx vitest run` | ✅ 22 files / **257 passed** / 3 skipped，RC=0 |
| 前端构建 | `npm run build` | ✅ `✓ built in 6.22s` |
| Content SDK | 独立 venv `pip install -e ".[all]"` 后 `pytest -q` | ✅ **147 passed**，RC=0 |
| E2E | `npx playwright test` | ✅ **21 passed / 1 skipped**（跳过项需真实凭据），RC=0 |

⚠️ **SDK 验证中的一个坑（须记）**：本机 `PYTHONPATH` 注入的是 hermes 的 **python3.14 site-packages**，会让 3.12 venv 里的 `pydantic_core` 版本冲突（`ImportError: cannot import name 'ArgsKwargs'`）⇒ 表现为「qianfan 库未安装」的**假象**。
⇒ 真因要靠 `env -u PYTHONPATH` ＋ 隔离 venv 才能看清；**「ImportError: xxx 库未安装」在本机不可直接采信**，须先排除 PYTHONPATH 污染。

## 五、推送策略（防「push 即红 / push 即触发生产迁移」）

**不直接推 `develop`**。先推特性分支让 CI 跑完：

- `origin`（Gitee）：`feat/merge-ci-railway-guard-20261107` = `7a842023` ✅
- `github`（GitHub）：同上 ✅ ⇒ 已触发 CI（`on.push.branches` 含 `feat/**`）

⚠️ **推 `feat/**` 不会触发 Railway 部署**（Railway 认 `develop` 分支）⇒ 在 CI 绿之前，`develop` 上的 `railway.json` 仍是旧的无守卫版本 ⇒ **生产迁移红线仍然在**，直到本合流进 `develop`。

## 六、仍待办（不属本次合流范围）

1. ❗ **CI 绿后才把本合流合进 `develop`**（合并 PR 或本地 merge ＋ push）
2. ❗ **P3 四样**（真实 `DATABASE_URL` / 只读核验授权 / Railway 实际部署分支名 / 该分支迁移清单 ＋ 生产库 `alembic_version`）—— 外部依赖，只能从 Railway 面板取，已催办 @pm
3. ◉ `Performance Monitoring` 定时任务红（`ReferenceError: require is not defined in ES module scope`）—— 独立根因，未在本次范围
4. ◉ lingxiao 的**无上界通配清理**（`DELETE FROM users WHERE id >= ?`）会扫掉 `998_3xx`/`998_4xx` 三个文件的种子行 —— 别人文件，只上报未代改


## 七、终态（CI 全绿 → 已合入 develop，取数 11-07 11:35-11:40 CST）

### 7.1 CI 在特性分支上先验绿（run `42334012463`，headSha `7a842023`）

| Job | 结论 |
|---|---|
| Backend · pytest | ✅ success |
| PostgreSQL · Alembic migrations | ✅ success |
| Content SDK · pytest | ✅ success |
| Frontend · quality and build | ✅ success |
| Frontend · Playwright E2E | ✅ success |

⇒ **run 总体 `success`**（此前两次 push 的五红已消除）。

### 7.2 合入 develop 的安全判定（推 develop 会触发 Railway releaseCommand ⇒ 必须先核迁移是 no-op）

| 核项 | 取数时刻 | 实测结果 |
|---|---|---|
| 守卫在 production 下的行为 | 11:07 11:38 | `legacy` 模式 ＋ `RAILWAY_ENVIRONMENT_NAME ∈ production` ⇒ **仍执行迁移**（与合并前 `alembic upgrade head` 行为一致） |
| 迁移链是否被合并改变 | 11:07 11:39 | `git diff origin/develop HEAD -- backend/alembic/versions/` ⇒ **零差异**（39 个迁移文件，head 仍是 `p1b_saved_keywords_org_v1`） |
| 门禁「迁移链单 head」 | 11:07 11:24 | ✅ 绿（上一轮完整模式 17/17） |
| 推 develop 的迁移后果 | — | **no-op**（迁移链未变 ＋ 目标版本未变）⇒ 不新增生产迁移风险 |

⚠️ **守卫的真实作用**：它防的是「**非生产环境**误跑迁移」（staging/develop/dev/preview/test/qa ⇒ skip）与「**本地误跑**」（无 Railway 变量 ⇒ 强制 dry-run），**不防生产环境** —— 生产环境仍按历史语义执行迁移，这是设计意图（不改变生产语义）。

### 7.3 推送结果

| 远端 | 分支 | 结果 |
|---|---|---|
| Gitee `origin` | `develop` | ✅ `65019350..a52a99b3` |
| GitHub `github` | `develop` | ✅ `65019350..a52a99b3` |
| Gitee ＋ GitHub | `feat/merge-ci-railway-guard-20261107` | ✅ `7a842023`（先跑 CI 的过渡分支，保留可追溯） |
| 两远端最终一致 | `develop` | ✅ 均为 `a52a99b3f17522b13666067b7efb59713218e612` |

### 7.4 本地 worktree 同步

| worktree | 操作 | 终态 |
|---|---|---|
| `autograph-merge` | 新建（隔离合流） | `feat/merge-ci-railway-guard-20261107` = `a52a99b3` |
| `autograph.ai`（本地 develop 检出点） | `git merge --ff-only origin/develop` | ✅ `91de2e44` → `a52a99b3`（原本落后 22 个提交） |
| `autograph-pricing`（编排方工作仓） | `git merge --ff-only origin/develop` | ✅ `65019350` → `a52a99b3`（原分支独有提交 = 0 ⇒ 内容全部已进 develop） |

⚠️ `autograph.ai` worktree 里有 **16 个未跟踪文件**（`docs/handoff/*`、`docs/design/*`、`analysis/*` 等，均为 lingxiao 的交接文档）⇒ **未动、未提交**（不属本次范围，且⛔禁提交同行在途文件）。

### 7.5 ⚠️ 仍无法本地核验的项

`railway status` ⇒ **`Unauthorized. Please login with railway login`** ⇒ 本地**看不到**部署是否成功、`alembic_version` 现值是多少 ⇒ 这正是 **P3 四样**必须由 Daniel 从 Railway 面板提供的原因（仓库侧零线索，已核）。

## 八、本次合流**未**解决的（明确留档，不粉饰）

1. ❗ **P3 四样**（真实 `DATABASE_URL` / 只读核验授权 / Railway 实际部署分支名 / 该分支迁移清单 ＋ 生产库 `alembic_version`）—— 外部依赖，已催办 @pm
2. ❗ **生产迁移守卫不防生产环境**（设计如此）⇒ push develop 仍会跑生产迁移；本次为 no-op，但**下次有新迁移时就不是**
3. ◉ `Performance Monitoring` 定时任务红（`ReferenceError: require is not defined in ES module scope`）—— 独立根因，本次未处理
4. ◉ lingxiao 的**无上界通配清理**（`DELETE FROM users WHERE id >= ?`）会扫掉 `998_3xx`/`998_4xx` 三个文件的种子行 —— 别人文件，只上报未代改
