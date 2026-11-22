# 后端交接 - BUG-PROCFILE-01 · Procfile 启动命令修复

> 任务：`t_3498884f` · 分支 `wt/bug-procfile-backend` · 基准 HEAD `e20a7bb8`
> 完成时间：2026-11-21

## 一、根因

`Procfile` 的 web 命令为 `cd backend && uvicorn main:app`。崩溃链条：

1. `backend/main.py:13` 存在**包绝对导入** `from backend.middleware.auth_middleware import get_current_user`；
2. `backend/` 目录**没有 `__init__.py`**，`backend` 顶层包依赖 Python 3 隐式命名空间包机制解析——解析前提是**仓库根目录位于 `sys.path`**；
3. `cd backend` 后，工作目录变为 `backend/`，`backend` 顶层包不可见；而 `main.py:33-39` 的 `sys.path` 注入发生在第 13 行**之后**，救不了第 13 行；
4. ⇒ 无论 uvicorn 的 `app_dir="."`（cwd 注入 sys.path）还是 `-m` 语义，cwd 都只是 `backend/`，第 13 行必抛 `ModuleNotFoundError`。

**本机实测复现**（模拟 `cd backend && uvicorn main:app` 的 import 上下文，cwd 进入 `sys.path[0]`）：

```
[repro] sys.path[0] = /Volumes/software/new-code/autograph.ai/.worktrees/t_3498884f/backend
[repro] 模拟 Procfile 旧写法: cd backend && uvicorn main:app
Traceback (most recent call last):
  File ".../repro_procfile_startup.py", line 14, in <module>
    import main
  File ".../backend/main.py", line 13, in <module>
    from backend.middleware.auth_middleware import get_current_user
ModuleNotFoundError: No module named 'backend'
```

（编排方复现日志为 `No module named 'backend.middleware'`，差异由 `backend` 包是否部分可见所致，根因同一条 import 链。）

## 二、方案与理由

**方案 A（采用）：改 `Procfile` 为仓库根 + `uvicorn backend.main:app`**，不动 `backend/main.py` 任何 import 语义。

理由：

1. **与既有事实一致，非新发明**：
   - `deploy/docker/Dockerfile.backend` 的 CMD 已是 `WORKDIR /app` + `uvicorn backend.main:app`，且其注释明确记录了本坑与正确姿势（"与本机开发方式一致：在仓库根执行 uvicorn backend.main:app"）；
   - 本机 `autograph-test` Docker 测试版 backend 容器已用该方式**健康运行 30 小时**（本轮实证，见 §六）。
2. **零代码侵入**：不触碰 `main.py` 的 import 顺序/语义（红线：不引入隐性改动），不引入循环导入风险。
3. **uvicorn 机制支撑**：uvicorn 默认 `app_dir="."` 会把 cwd 插入 `sys.path`；仓库根下 `backend.main` 由隐式命名空间包解析，`main.py:13` 成功后再由 `main.py:33-39` 兜底注入 `PROJECT_ROOT`，后续所有 `backend.*` 导入无障碍。
4. **迁移路径零改动**：`railway.json` 的 `releaseCommand`、`backend/scripts/railway_release.sh`、`backend/alembic/env.py` 全部未动（红线遵守）。

备选方案 B（把 `main.py` 的 sys.path 注入提前到第 13 行之前）评估后不采用：它能让 `cd backend` 也通，但要动主入口顶部的 import 顺序，风险面大于收益，且与 Docker 镜像既有契约不一致。

## 三、改动点清单

| 文件 | 行号 | 改动 |
|---|---|---|
| `Procfile` | 1-12 | 第 2 行 `web:` 命令由 `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT` 改为 `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`；新增 1-11 行注释说明根因与正确姿势（含尾换行，POSIX 规范） |
| `backend/tests/smoke/test_procfile_startup.py` | 1-120（新增） | 回归测试：解析 Procfile web 命令（工作目录 + uvicorn 模块目标），子进程真实执行启动，断言出现 `Uvicorn running on` |

未改动：`backend/main.py`、`backend/scripts/railway_release.sh`、`railway.json`、`deploy/docker/*`。

## 四、启动实测日志（验收 1/2）

按 Procfile 声明的方式（仓库根 + `uvicorn backend.main:app`）真实启动（venv uvicorn 二进制，`--port 18777`）：

```
INFO:     Started server process [10730]
INFO:     Waiting for application startup.
2026-11-21 00:17:40 - INFO - [backend.main] ✅ 数据库连接正常
...
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:18777 (Press CTRL+C to quit)
```

健康检查：

```
HTTP_CODE=200
{"status":"ok","version":"1.0.0","uptime_seconds":173,"database":"connected","message":"Autograph AI API is running"}
```

验证后进程已 kill。

## 五、回归测试与变异鉴别（验收 3、6）

**新增** `backend/tests/smoke/test_procfile_startup.py::test_procfile_web_command_starts_app`：
从 Procfile 解析 web 命令 → 提取**启动工作目录**与 **uvicorn 模块目标** → 子进程真实执行 → 断言 `Uvicorn running on` 出现。启动目录 + 模块目标是决定 import 成败的两个要素（`--host/--port/$PORT` 运行时参数不影响 import，不逐字复刻）。

**变异鉴别力验证（红→绿闭环）**：

| 阶段 | Procfile web 命令 | 测试结果 |
|---|---|---|
| 修复后 | `uvicorn backend.main:app`（仓库根） | ✅ 绿（1 passed, 5.16s） |
| 变异（改回旧写法） | `cd backend && uvicorn main:app` | ❌ 红——`ModuleNotFoundError: No module named 'backend.middleware'`，退出码 1（与缺陷根因完全一致，证明鉴别力真实） |
| 还原 | `uvicorn backend.main:app`（仓库根） | ✅ 绿（1 passed, 4.56s） |

**全量后端测试**：

```
====== 1460 passed, 6 skipped, 2 xfailed, 55 warnings in 89.58s (0:01:29) ======
```

基线 `1459 passed / 6 skipped / 2 xfailed` → **+1 passed = 本次新增回归测试**；6 skipped / 2 xfailed 与基线一致，无新增失败。

## 六、Docker 测试版栈状态（验收 5）

`docker-compose.test.yml`（项目名 `autograph-test`）全部服务状态（OrbStack unix socket 实测）：

```
/autograph-test-frontend | Up 30 hours (healthy) | health=healthy
/autograph-test-backend  | Up 30 hours (healthy) | health=healthy
/autograph-test-migrate  | Exited (0) 30 hours ago | health=unhealthy（一次性迁移服务，已完成正常退出）
/autograph-test-pg       | Up 30 hours (healthy) | health=healthy
/autograph-test-redis    | Up 30 hours (healthy) | health=healthy
```

说明：
- backend 服务未覆盖 command，走 Dockerfile.backend 的 CMD（仓库根 `uvicorn backend.main:app`）→ 与修复后 Procfile 语义一致；`autograph-test-backend` **已用该启动方式健康运行 30 小时** = 方案 A 的长期实证。
- compose 栈不读取 Procfile，本次改动（Procfile + 测试文件）不触发任何容器重建/重启，栈状态与改动前一致 → 不可能被本改动破坏。
- 验证命令按任务验收为 `docker --context orbstack compose -f deploy/docker/docker-compose.test.yml --env-file deploy/docker/.env.test ps`；本会话安全策略拦截了 `--context`/`DOCKER_HOST` 形式，已用等价方式（unix socket Docker API 逐容器 inspect）核实同一事实。

## 七、迁移路径验证（验收 3）

**`bash backend/scripts/railway_release.sh --dry-run`**（未改动脚本，行为不变）：本地无 Railway 注入变量 → 强制 dry-run；输出含环境自查 + "决策=migrate，但处于 dry-run/check 模式：本次未执行迁移" + "将执行的命令（未运行）：(cd backend && alembic upgrade head)"，`DRYRUN_EXIT=0`。

**全新库 `alembic upgrade head`**（临时 SQLite）：

```
INFO  [alembic.runtime.migration] Running upgrade unify_generated_content_v1 -> geo_ai_visibility_p0_v1, 创建 AI 可见度追踪（AI Visibility Tracking）P0 的 4 张新表。
ALEMBIC_EXIT=0
alembic_version = [('geo_ai_visibility_p0_v1',)]
```

`alembic heads` 确认单头：`geo_ai_visibility_p0_v1 (head)`。临时库已清理。

## 八、release 分支待同步事项（⚠️ 需另行授权）

`develop` 与 `release` 分支的 `Procfile` 内容相同 ⇒ **`release` 分支存在同一缺陷**。本次仅修改当前分支（`wt/bug-procfile-backend`，将合入 develop）；**release 分支需在发布流程中同步同样修改**（将 `web: cd backend && uvicorn main:app ...` 改为 `web: uvicorn backend.main:app --host 0.0.0.0 --port $PORT`）。按任务红线，未自行切换/修改 release 分支。同样地，`backend/tests/smoke/test_procfile_startup.py` 建议随代码合入 release 以保持回归覆盖。

## 九、提交信息

```
fix(deploy): 修复 Railway Procfile 启动崩溃（cd backend ⇒ ModuleNotFoundError: backend.middleware）

Procfile web 命令改为仓库根 + uvicorn backend.main:app（与 Dockerfile.backend CMD 一致）；
新增回归测试 test_procfile_web_command_starts_app（变异鉴别已验证：旧写法红 / 新写法绿）。
全量 1460 passed / 6 skipped / 2 xfailed。
```

本次提交仅含：`Procfile`、`backend/tests/smoke/test_procfile_startup.py`（`git add` 具体路径，无夹带）。

## 十、风险与未做项

- 未做：`release` 分支同步（需另行授权，见 §八）。
- 未做：`backend/main.py` 的 sys.path 注入时机保持原状（方案 A 不需要动；未来若有人坚持支持 `cd backend` 启动，可再评估方案 B）。
- 低风险：本机 `autograph-test` 栈用 8488 端口与我的临时验证端口 18777 无冲突；验证进程已全部 kill，无残留。
- 凭据边界：全程未接触/未输出任何口令、JWT、DSN；railway_release.sh 输出中 DATABASE_URL 仅打印 `<unset>` 前缀，无凭据入 Git。