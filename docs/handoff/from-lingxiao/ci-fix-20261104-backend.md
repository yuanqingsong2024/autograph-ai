# 后端交接 · CI-01：修复 volcengine 依赖解析失败（Backend pytest + PostgreSQL Alembic）

- 任务：`t_5cbce217`（CI-01 · Backend/PG-Alembic）
- 实现者：@backend（lingxiao）
- 分支：`fix/ci-deps-20261104`（基点 `52de98d6` = GitHub develop tip `52de98d68b058933ae45b0f8c6d9355547d8532e`）
- 日期：2026-11-04

## 选中方案：方案 A（推荐方案）

**从 `backend/requirements-optional.txt` 移除 `volcenginesdkarkruntime>=0.1.0`，只保留 `volcengine-python-sdk>=1.0.0`，业务代码零改动。**

### 依据（实跑验证）

任务卡列出的方案 A 前提是「实跑验证 `pip install volcengine-python-sdk` 后 `import volcenginesdkarkruntime` 可用」。已实跑确认：

1. **PyPI 解析**：`volcengine-python-sdk>=1.0.0` 可正常解析（最新 5.0.56）；`volcenginesdkarkruntime` 作为独立包名在 PyPI 无发行版（CI 原失败原因）。
2. **子包可用**：`pip install volcengine-python-sdk==5.0.56` 后，`import volcenginesdkarkruntime` 成功（该 SDK 是聚合包，自带 `volcengine-ark-runtime 5.0.56` 依赖，提供 `volcenginesdkarkruntime` 模块）：
   ```
   python: 3.12.11
   IMPORT_OK: .../site-packages/volcenginesdkarkruntime/__init__.py
   ```
3. **doubao_adapter.py 现有 9-16 行 try/except 导入守卫完整**：`from volcenginesdkarkruntime import AsyncArk` 在 ImportError 时走 `VOLCENGINE_AVAILABLE = False` 降级路径，不阻塞启动与其余测试。因此本题不需要改业务代码 import。

### 为什么不选 B / C

- **方案 B（迁移 `arkruntime` 发行版）**：需要改 `doubao_adapter.py` 的 import（越出「不改业务逻辑」边界）。既然方案 A 的 import 守卫可直接沿用且运行时模块名不变（仍是 `volcenginesdkarkruntime`），没有迁移必要。
- **方案 C（移到 CI 不装的可选层）**：`requirements-optional.txt` 本身就在 CI 里被安装（两个 job 均 `pip install -r requirements-optional.txt`），此方案无意义；且方案 A 已解决解析失败，无需重构安装方式。

## 实跑输出

### 1. `pip install`（干净 venv，Python 3.12.11，覆盖 CI 的 requirements.txt + requirements-optional.txt）

首次直连默认源因本地网络读取超时（files.pythonhosted.org Read timed out）失败 1 次，改用清华镜像重试成功：

```
... Successfully installed ... volcengine-ark-runtime-5.0.56 volcengine-python-sdk-5.0.56 ... (exit 0)
```

关键：`pip install --dry-run --no-deps -r requirements-optional.txt` 输出（无 `No matching distribution`）：

```
Downloading playwright_stealth-2.0.3-py3-none-any.whl (34 kB)
Using cached volcengine_python_sdk-5.0.56-py2.py3-none-any.whl (8.7 kB)
Downloading google_generativeai-0.8.6-py3-none-any.whl (155 kB)
Using cached psycopg2_binary-2.9.13-cp312-cp312-macosx_11_0_arm64.whl (3.8 MB)
Would install google-generativeai-0.8.6 playwright-1.64.1 playwright-stealth-2.0.3 psycopg2-binary-2.9.13 volcengine-python-sdk-5.0.56
```

Clean 环境完整 `pip install -r requirements.txt -r requirements-optional.txt` 成功（exit 0）。安装完成环境验证：

```
IMPORT_OK: .../site-packages/volcenginesdkarkruntime/__init__.py
```

### 2. SQLite alembic（CI backend job 同款 env：DATABASE_TYPE=sqlite）

```
$ alembic heads
p1b_saved_keywords_org_v1 (head)

$ alembic upgrade head   # DATABASE_TYPE=sqlite, SQLITE_DATABASE_FILE=缓存路径
INFO [alembic.runtime.migration] Running upgrade ... 39 个 revision 全部执行
...
INFO [alembic.runtime.migration] Running upgrade p1b_quota_usage_v1 -> p1b_saved_keywords_org_v1, ...
EXIT=0
```

### 3. PostgreSQL 16 alembic（CI postgres-migrations job 同款：DATABASE_TYPE=postgresql）

本机以 `docker run postgres:16`（host port 55433，容器内 POSTGRES_DB=autograph_ci）实跑：

```
$ alembic heads
p1b_saved_keywords_org_v1 (head)

$ alembic upgrade head    # DATABASE_URL=postgresql://postgres:***@localhost:55433/autograph_ci
... 39 个 revision 全部执行 ... EXIT=0

$ alembic current
p1b_saved_keywords_org_v1 (head)
```

### 4. 后端全量 pytest（验收命令逐字照抄，worktree 内执行）

```
$ cd /Volumes/software/new-code/autograph-ci-fix-backend
$ env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
====== 1357 passed, 34 skipped, 2 xfailed, 4 warnings in 70.42s (0:01:10) ======
```

满足基线 **1357 passed, 0 failed**（含 34 skipped / 2 xfailed）。

## 改动文件清单

| 文件 | 改动 |
|---|---|
| `backend/requirements-optional.txt` | 删除第 13 行假包名 `volcenginesdkarkruntime>=0.1.0`；保留 `volcengine-python-sdk>=1.0.0` 并注释说明「含 volcenginesdkarkruntime 子包」 |

`backend/services/ai_adapters/doubao_adapter.py` **零改动**（方案 A：现有 try/except 导入守卫 9-16 行已覆盖 ImportError 降级，import 符号 `volcenginesdkarkruntime.AsyncArk` 在安装 `volcengine-python-sdk` 后可用）。

## 验收对照

- [x] 干净环境 `pip install -r requirements.txt && pip install -r requirements-optional.txt` 成功，无 `No matching distribution`（实跑输出见上）
- [x] SQLite `alembic heads` + `alembic upgrade head` 通过
- [x] PostgreSQL 16 `alembic heads/upgrade head/current` 通过
- [x] 全量 pytest **1357 passed / 0 failed**（34 skipped / 2 xfailed），≥ 基线
- [x] `git diff` 只动依赖声明（单文件），未碰 `pricing.json`、`.env*`、`main`/`master`
- [ ] 推分支 + 开 PR（见下节）

## 推分支与 PR

- 分支：`fix/ci-deps-20261104`（未合 develop）
- 修复提交 tip SHA：`0cfacf0ca13aa619f74cc024c2d97db07257cf42`（commit `0cfacf0c`，PR 创建时的 head；本报告文档提交紧随其后，PR 页面可见最终 head）
- PR：#6 https://github.com/yuanqingsong2024/autograph-ai/pull/6（base=`develop`，head=`fix/ci-deps-20261104`）
- 远程：`github`（github.com/yuanqingsong2024/autograph-ai）；同时备份推送到 `origin`（Gitee）

## 风险 / 未做项

- 本地首次直连 PyPI 曾网络超时（与包名无关，镜像重试即成功；GitHub Actions 环境不受影响）。
- 未对 `doubao_adapter.py` 的运行时日志/错误提示文案（如「安装命令: pip install volcengine-python-sdk volcenginesdkarkruntime」）做文字更新——该行若照做会安装一个不存在的包名导致失败。属「不改业务逻辑」边界之外的低风险优化，若后续允许可顺带清理；本次为守住边界未动。