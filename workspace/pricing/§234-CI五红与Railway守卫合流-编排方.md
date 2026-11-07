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
