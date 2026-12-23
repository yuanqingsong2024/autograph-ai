# TEST-INFRA-1 · conftest sys.path 守卫修复报告

- **任务**：`t_1ee07967` · TEST-INFRA-1
- **分支**：`wt/conftest-guard`
- **提交**：`d0516151`
- **日期**：2026-12-22 ~ 2026-12-23
- **状态**：已合并 develop、已部署、已推送双远端

## 一、缺陷

`backend/tests/conftest.py` 的 sys.path 守卫把主仓根**硬编码**进判据集合后无条件拦截：

```python
_MAIN_REPO_ROOT = "/Volumes/software/new-code/autograph.ai"
_MAIN_REPO_BACKEND = os.path.join(_MAIN_REPO_ROOT, "backend")
_MAIN_REPO_HARDCODE_SET = (_MAIN_REPO_ROOT, _MAIN_REPO_BACKEND)
...
if _p in _MAIN_REPO_HARDCODE_SET:
    raise RuntimeError(...)
```

而同一个 conftest 在文件前部又用 `os.path.abspath(__file__)` **动态推导**并插入同一个路径：

```python
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)
for _p in (_BACKEND_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)
```

⇒ **在主仓内运行时，守卫拦住的正是 conftest 自己的合法插入**，主仓 `pytest` 一律 `RC=4`，本地无法复现任何后端测试。

守卫引入于 `94c4b374`（2026-10-27），早于本轮全部改动。

## 二、修复

判据改为**相对当前 checkout**：

| 场景 | checkout 根 | 行为 |
|---|---|---|
| 在主仓内跑 | == 主仓根 | 主仓路径来自 conftest 自身插入 ⇒ **放行** |
| 在 worktree 中跑 | != 主仓根 | sys.path 里精确等于主仓根/主仓 backend 的项只可能是别处硬编码 ⇒ **raise** |

新增三个函数：

```python
def _norm_path(p: str) -> str:
    """路径规范化，用于**精确**比较（展开符号链接 + 去尾斜杠），不做子串匹配。"""
    return os.path.normpath(os.path.realpath(p))


def _find_main_repo_pollution(sys_path, checkout_root: str, main_repo_root: str):
    checkout = _norm_path(checkout_root)
    main_root = _norm_path(main_repo_root)
    if checkout == main_root:
        # 在主仓内运行：主仓路径来自本 conftest 自己的动态插入，合法。
        return None
    hardcoded = {main_root, os.path.join(main_root, "backend")}
    for _p in sys_path:
        if not isinstance(_p, str) or not _p:
            continue
        if _norm_path(_p) in hardcoded:
            return _p
    return None


def _main_repo_pollution_message(polluted: str) -> str:
    """守卫的统一错误文案：点名**真正违规的那个路径**，并给出可执行的修法。"""
    return (...)
```

**保持既有约束**：只做精确相等（`realpath` + `normpath`），⛔ 不做前缀/子串匹配 —— 主仓 venv 的 site-packages（`.../autograph.ai/backend/venv/lib/python3.12/site-packages`）含主仓前缀但合法，必须放行。

## 三、验收（真实输出）

### 3.1 主仓内跑通（原始缺陷）

```bash
cd /Volumes/software/new-code/autograph.ai/backend
env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY -u PYTHONPATH \
  venv/bin/python -m pytest tests/unit -q
```

**修复前**：`RC=4`，`RuntimeError: sys.path 含主仓绝对路径（'/Volumes/software/new-code/autograph.ai'）`

**修复后**：
```
PYTEST_RC=0
=========== 1271 passed, 2 skipped, 21 warnings in 64.28s (0:01:04) ============
```

### 3.2 新增守卫 smoke 测试

```bash
cd .worktrees/t_1ee07967/backend
env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY -u PYTHONPATH \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  -m pytest tests/unit/test_conftest_guard.py -q
```
```
======================== 13 passed, 1 warning in 2.64s ========================
```

### 3.3 变异验证 —— 守卫仍有判别力（⛔ 关键）

在 worktree 场景下向 sys.path 插入硬编码主仓根：

```
RuntimeError: sys.path 含硬编码的主仓绝对路径（'/Volumes/software/new-code/autograph.ai'）
——当前在 worktree 中运行（checkout 根='.../.worktrees/t_1ee07967'），
该路径会把 backend 包解析到主仓，导致 P1a 新代码失效且测试与执行顺序强相关（flaky）。
请删除硬编码 insert，改用 backend/tests/conftest.py 的动态路径推导（os.path.abspath(__file__)）。
```

⇒ 守卫**仍然拦截**污染，且点名的正是违规的那一项（不是推导路径）。判别力未被削弱。

## 四、交付

| 文件 | 变更 |
|---|---|
| `backend/tests/conftest.py` | +84 / −14，判据重写 |
| `backend/tests/unit/test_conftest_guard.py` | 新增 131 行，13 例 |

提交 `d0516151`，pre-commit 门禁 29 项全过。

## 五、部署核验

| 项 | 值 |
|---|---|
| develop HEAD | `d0516151` |
| backend 镜像 | `770c71eb33f7` @ 2026-12-23 00:55:40 |
| 镜像内 `_find_main_repo_pollution` 出现次数 | **3**（新判据已进镜像） |
| 镜像内 `test_conftest_guard.py` | **在镜像里** |
| 回滚标签 | `rollback-20261222` |

端到端：`/`、`/login`、`/dashboard`、`/geo/ai-visibility`、`/api/health` 及 legacy 域全部 HTTP 200，`DEPLOY_EXIT=0`。

连续 3 次探测 `/api/health`：200 / 200 / 200（0.72s / 0.65s / 0.59s）。

## 六、推送核验（`git ls-remote` 直查，不信本地缓存）

```
gitee:  d0516151cab37c2719892e24cd4790e497c9eab5
github: d0516151cab37c2719892e24cd4790e497c9eab5
本地:   d0516151cab37c2719892e24cd4790e497c9eab5
```

三方一致。

## 七、说明

本次为**测试基础设施**改动，运行时不执行。后端镜像重建是因为 `Dockerfile.backend:72` 是 `COPY backend/ ./backend/`，会把 `backend/tests/` 一并带入镜像（既有打包习惯，不影响服务）。前端无改动，镜像保持 `6c5a40a7c7bb` 未重建 —— 内容本就一致。

## 八、遗留

无。卡片此前被误标 `done`（改动未提交），本次已补齐提交、合并、部署、推送。
