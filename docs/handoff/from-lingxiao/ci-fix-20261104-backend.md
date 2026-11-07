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

### 4. 后端全量 pytest（验收命令逐字照抄，worktree 内执行）— 修复前

```
$ cd /Volumes/software/new-code/autograph-ci-fix-backend
$ env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
====== 1357 passed, 34 skipped, 2 xfailed, 4 warnings in 70.42s (0:01:10) ======
```

满足基线 **1357 passed, 0 failed**（含 34 skipped / 2 xfailed）。

### 5. CI Backend job 首次真跑暴露的 4 类失败与修复（指挥官 2026-11-04 补充要求，本卡内处理）

依赖解析修复后，CI run `41862609279 / job 126526317538` 首次真正执行 pytest，暴露此前被依赖安装失败掩盖的 **9 failed + 14 errors（1392 passed, 12 skipped, 2 xfailed）**。逐类根因与修法（全部为 **CI 环境适配 / 测试数据**，**零生产业务逻辑改动**）：

| # | 失败 | 根因 | 修法（文件） |
|---|---|---|---|
| 1 | `ModuleNotFoundError: No module named 'mcp'`（1 failed） | `mcp_integration/tools/keyword_research.py` 顶层 `from mcp.types import ...`；mcp 未声明为 CI 依赖。**注意：mcp 2.3.0 会把 starlette 升到 1.x，直接破坏 fastapi 0.119（本地实测 `Router.__init__() got an unexpected keyword argument 'on_startup'`）**，因此不能把无版本约束的 mcp 加进 requirements | `test_keyword_domain_preexisting_bugs.py` 该用例加 `pytest.importorskip("mcp")`（与仓库既有 `test_ai_adapters.py` 对 pytest-mock 的处理同口径；本地主仓 venv 有 mcp 2.0.0 时仍会真跑） |
| 2 | `FileNotFoundError: backend/services/org_context.py` 等（4 failed + 1 alembic CommandError） | 测试用**仓库根相对路径**（`open("backend/...")`、`_AlembicConfig("backend/alembic.ini")`），而 CI backend job 的 `working-directory: backend` → 路径不存在（本地在仓库根跑才通过） | `test_p1b_keyword_quota.py` / `test_p1b_org_unification.py` / `test_p1b_quota_usage.py`：引入 `_REPO_ROOT = Path(__file__).resolve().parents[3]`，所有源码静态断言改用绝对路径，不再依赖 cwd |
| 3 | `sqlite3.OperationalError: unrecognized token: "997_300_100"`（12 teardown errors） | `_cleanup_all()` 的 DELETE SQL 里直接写了 `997_300_100` **文本**（Python 数字下划线写法混进 SQL 字面量）。SQLite **< 3.46 不支持数字下划线字面量**（本地 3.51.2 支持所以本地绿，CI 的 libsqlite 较旧 → teardown 崩） | `test_p1a_batch_operations_auth.py`：`_cleanup_all()` 改**参数化查询**（`IN (?, ?)` + Python int 参数） |
| 4 | UNIQUE constraint failed / 计数 3==1、3==2 等（3 failed） | 第 3 类的连带：teardown 清理 SQL 崩 → 种子数据残留 → 后续用例插入撞 UNIQUE、org 计数被污染 | 同第 3 类修好后自愈（实测复跑全绿） |
| 5 | `mocker` fixture setup error（2 errors，test_publishers） | CI 只装 `pytest pytest-asyncio pytest-cov`，缺 **pytest-mock**；CI 装了 playwright-stealth 后 TestPlaywrightBasePublisher 不再 skip，真跑到 `mocker` 用例就 setup error（本地因缺 playwright-stealth 而 skip 整类，故本地未暴露） | `.github/workflows/ci.yml` backend job 安装行补 `pytest-mock` |

### 6. 双口径验证（指挥官要求：本地验收口径 + CI job 口径分别实跑）

**口径 A · 本地验收命令（主仓 venv，仓库根，与卡上验收逐字一致）**：

```
$ cd /Volumes/software/new-code/autograph-ci-fix-backend
$ env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
====== 1357 passed, 34 skipped, 2 xfailed, 4 warnings in 65.03s (0:01:05) ======
```

**口径 B · CI 同构环境（干净 venv_b：Python 3.12.11 + `requirements.txt` + `requirements-optional.txt` + `pytest pytest-asyncio pytest-cov pytest-mock`；cwd=`backend`；`DATABASE_TYPE=sqlite`；命令与 ci.yml 逐字一致）**：

```
$ cd .../autograph-ci-fix-backend/backend
$ python -m pytest -q --tb=short -m 'not external' \
    --cov=. --cov-report=term-missing --cov-report=term-missing:skip-covered \
    --cov-fail-under=40
TOTAL   51890  18885   64%
Required test coverage of 40% reached. Total coverage: 63.61%
===== 1385 passed, 6 skipped, 2 xfailed, 34 warnings in 119.64s (0:01:59) ======
```

口径 B 比口径 A 多 28 个用例，差异原因：CI 装了 `requirements-optional.txt` 的 playwright + playwright-stealth，本地主仓 venv 无 playwright-stealth → 整类 Playwright 测试在 A 被 skip（34 skipped）、在 B 真跑（6 skipped）。

## 改动文件清单

| 文件 | 改动 |
|---|---|
| `backend/requirements-optional.txt` | 删除假包名 `volcenginesdkarkruntime>=0.1.0`；保留 `volcengine-python-sdk>=1.0.0` 并注释说明「含 volcenginesdkarkruntime 子包」 |
| `.github/workflows/ci.yml` | backend job 的 `pip install pytest pytest-asyncio pytest-cov` → 补 `pytest-mock`（mocker fixture 依赖） |
| `backend/tests/unit/test_p1a_batch_operations_auth.py` | `_cleanup_all()` 4 条 DELETE 改参数化查询（兼容 SQLite<3.46，修 teardown 崩） |
| `backend/tests/unit/test_p1b_keyword_quota.py` | 新增 `_REPO_ROOT`；2 处 `open("backend/...")` 改绝对路径 |
| `backend/tests/unit/test_p1b_org_unification.py` | 新增 `_REPO_ROOT`；1 处 open + 11 个路由文件列表改绝对路径 |
| `backend/tests/unit/test_p1b_quota_usage.py` | 新增 `_REPO_ROOT`；alembic.ini / script_location 改绝对路径 |
| `backend/tests/unit/test_keyword_domain_preexisting_bugs.py` | MCP 用例加 `pytest.importorskip("mcp")`（可选依赖，且 mcp 2.3 与 fastapi 0.119 冲突） |

`backend/services/ai_adapters/doubao_adapter.py` **零改动**（方案 A：现有 try/except 导入守卫 9-16 行已覆盖 ImportError 降级，import 符号 `volcenginesdkarkruntime.AsyncArk` 在安装 `volcengine-python-sdk` 后可用）。

**生产业务代码零改动**：以上测试侧改动全部是「测试读取源码的相对路径 / teardown SQL 写法 / 可选依赖 skip 守卫」，不涉及任何 `backend/` 非测试代码。

## 验收对照

- [x] 干净环境 `pip install -r requirements.txt && pip install -r requirements-optional.txt` 成功，无 `No matching distribution`（实跑输出见上）
- [x] SQLite `alembic heads` + `alembic upgrade head` 通过
- [x] PostgreSQL 16 `alembic heads/upgrade head/current` 通过
- [x] 全量 pytest **1357 passed / 0 failed**（34 skipped / 2 xfailed），≥ 基线（口径 A）
- [x] CI 同构环境 pytest **1385 passed / 0 failed**（6 skipped / 2 xfailed），cov 63.61% ≥ 40% 门禁（口径 B）
- [x] `git diff` 只动依赖声明 + CI 配置 + 测试适配；未碰 `pricing.json`、`.env*`、`main`/`master`、未改生产业务逻辑
- [x] 推分支 + 开 PR（见下节）

## 推分支与 PR

- 分支：`fix/ci-deps-20261104`（未合 develop）
- PR：#6 https://github.com/yuanqingsong2024/autograph-ai/pull/6（base=`develop`，head=`fix/ci-deps-20261104`）
- 远程：`github`（github.com/yuanqingsong2024/autograph-ai）；同时备份推送到 `origin`（Gitee）
- 提交序列（tip SHA 见本节末）：
  1. `0cfacf0c` — fix(ci): 移除 requirements-optional 中不存在的 volcenginesdkarkruntime 包名（依赖解析修复）
  2. `72b41489` — docs(ci): CI-01 实现报告（初版）
  3. `81de4aa6` — fix(ci): Backend pytest job 环境适配（4 类失败，无业务逻辑改动）
- **tip SHA（修复提交）：`81de4aa63f5d1b7f555c2288c8ed99a0860e8753`**；本报告后续文档提交的最终 head 以 PR 页面 / 完成回执 metadata 为准。

## CI 实跑结果

- 失败 run（修复前）：https://github.com/yuanqingsong2024/autograph-ai/actions/runs/41815863085
- 依赖修复后首跑（暴露 9 failed + 14 errors）：https://github.com/yuanqingsong2024/autograph-ai/actions/runs/41862609279
- **最终 run（PR head 0a501fe2）：https://github.com/yuanqingsong2024/autograph-ai/actions/runs/41880282485**
  - `Backend · pytest`：**success**（依赖安装 ✓ → Alembic 校验 ✓ → 全量 pytest ✓）
  - `PostgreSQL · Alembic migrations`：**success**（heads/upgrade/current 全过）
  - 其余 3 个 job（Content SDK / Frontend quality / Playwright E2E）仍红——属 CIFIX-02/03 卡范围，与本分支无关，由 CIFIX-04 合并后统一验收。

## 风险 / 未做项

- 本地首次直连 PyPI 曾网络超时（与包名无关，镜像重试即成功；GitHub Actions 环境不受影响）。
- 未对 `doubao_adapter.py` 的运行时日志/错误提示文案（如「安装命令: pip install volcengine-python-sdk volcenginesdkarkruntime」）做文字更新——该行若照做会安装一个不存在的包名导致失败。属「不改业务逻辑」边界之外的低风险优化，若后续允许可顺带清理；本次为守住边界未动。
- MCP 集成用例在 CI 走 `importorskip` 跳过（1 个）。根因是 mcp 2.3 与 fastapi 0.119 的 starlette 版本冲突，不可简单加依赖；若后续要 CI 真跑该用例，需把 mcp 固定到 2.0.x 并同时约束 `sse-starlette`/`starlette`，建议单独立项。