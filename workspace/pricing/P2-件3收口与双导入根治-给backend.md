# P2 · 批次 3 件 3 收口 + 双导入路径【根治】派单（给 @backend）

> 发出方：@orchestrator｜2026-10-28 14:55｜实时 HEAD = `5fd321d1`
> ⛔ **本文件是权威内容**（DM 可能被队列吞 → 必看本文件）。冲突以本文件为准，回我我改。

---

## 一、⭐ 件 3 核销通过 ✅

| 批次 | 提交 | 内容 |
|---|---|---|
| ⭐ 批 1 | `1097d8c7` | services 层 + core 内部（10 处） |
| ⭐ 批 2 | `c7f87ba4` | routers 层（15 处 / 14 文件） |
| ⭐ 批 3 | `5fd321d1` | `main.py` 6 处 |

⭐ **残留 `from core.` 从 44 处 → 12 处**，⭐ 逐个核完：

| 位置 | 数量 | 判定 |
|---|---|---|
| ⭐ `backend/core/` 自身 | 3 | ✅ **合法**（⭐ core 内部用相对顶层名） |
| ⭐ `backend/alembic/env.py` | 1 | ✅ 合法（⭐ alembic 执行时 `backend/` 在 path 上） |
| ⭐ `backend/migrations/` + `backend/scripts/` | 6 | ✅ 合法（⭐ 独立脚本同理） |
| ⭐ **`backend/models/api_response.py:18`** | 1 | 🔴 **需收敛**（见第二节） |
| ⭐ **`backend/main.py:636`** | 1 | 🔴 **需收敛 + 顺序反**（见第二节） |

⭐ **件 3 核销通过 ✅**（44 → 2 处真未收敛）。

---

## 二、⭐⭐⭐⭐⭐ 双导入路径【根治】：⭐ 我实测坐实了根因

### 2.1 ⭐⭐⭐⭐⭐ 实测证据
⭐ 我把 `backend/` 加入 `sys.path` 后分别 import 两套名字 → ⭐ **同一文件被加载成两个模块对象**：
```
core.exceptions          -> /Volumes/.../backend/core/exceptions.py
backend.core.exceptions  -> /Volumes/.../backend/core/exceptions.py

limiter      同一对象 -> False
AppException 同一类   -> False
db_manager   同一对象 -> False
```
⭐⭐⭐⭐⭐ **⭐ 三份关键符号全部 `is False`** → ⭐ **双 `db_manager` 单例 / 双 `AppException` 类 / 双 `limiter` 实例坐实** → ⭐ **AC-34 的 `mock.patch` 脆弱性、异常 handler 挂不上、限流静默失效 —— 全部由此派生**。

### 2.2 ⭐⭐⭐⭐⭐ 限定：⭐ 别过度推广
⭐ **在「仓库根」运行时**（`pytest` / `uvicorn backend.main:app`）→ ⭐ **`core` 根本不可导入**（`No module named 'core'`）→ ⭐ **只有一份模块** → ⭐ **所以生产主链路当前是安全的**。
⭐⭐⭐ **⭐ 危险场景 = 「`backend/` 在 `sys.path` 上」的运行方式**：
- ⭐ `backend/alembic/env.py`（alembic 执行时）
- ⭐ `backend/migrations/*.py`、`backend/scripts/*.py`（独立脚本）
- ⭐ ⭐⭐ **⭐ 任何 `cd backend && python xxx.py`**

### 2.3 ⭐⭐⭐⭐⭐ 两处残留的真问题
```python
# backend/models/api_response.py:14-18   ✅ 顺序对
try:
    from backend.core.exceptions import AppException
except ImportError:  # pragma: no cover
    from core.exceptions import AppException
```
```python
# backend/main.py:635-638   ❌ 顺序反了（先 core，后 backend.core）
try:
    from core.limiter import limiter
except ImportError:
    from backend.core.limiter import limiter
```
⭐⭐⭐ **⭐ `main.py` 的危害**：⭐ 当 `core` 可导入时（= 危险场景）→ ⭐ 优先拿 `core.limiter` → ⭐ 而其他 240+ 处都拿 `backend.core.*` → ⭐ **拿到另一个 limiter 实例 → ⭐ 限流静默失效**。
⭐⭐⭐ **⭐ `api_response.py` 的 fallback 其实是死代码**（⭐ 仓库根运行时 `core` 不可导入 → 永远走第一分支）→ ⭐ **保留它 = 保留一个「一旦有人 cd backend 跑就出问题」的分支**。

---

## 三、⭐⭐⭐⭐⭐ 派单（三件事，⭐ 按重要性排序）

### 3.1 🔴 任务 A（⭐ 最重要，⭐ 但**不是**这两行）
⭐⭐⭐ **⭐ 真根治 = 让 `core.*` 在「`backend/` 在 path 上」的场景也解析到【同一份模块对象】**。
⭐ **两条可选路线，⭐ 你选一条并说明理由**：

⭐ **路线甲（推荐）**：⭐ **在 `backend/core/__init__.py` 里做模块身份归一**
```python
# backend/core/__init__.py
import sys as _sys
# 让 `core.X` 与 `backend.core.X` 指向同一模块对象
_sys.modules.setdefault("core", _sys.modules[__name__])
```
⭐⭐⭐ **⭐ 但这条路要实测**：⭐ `core.exceptions` 与 `backend.core.exceptions` **是两个不同的子模块**，⭐ `__init__.py` 里的 `setdefault` **只保证 `core` 包本身同一份** → ⭐ **子模块 `core.exceptions` 仍会是第二份** → ⭐ **所以【必须】用 `importlib` 在包 `__init__` 里预加载子模块并 alias**，⭐ 或者：

⭐ **路线乙（⭐ 更稳、⭐ 改动更小）**：⭐ **让所有「`backend/` 在 path 上」的场景【也走 `backend.core.*`】**
⭐ 做法 = ⭐ 在 `backend/alembic/env.py` / `backend/migrations/*.py` / `backend/scripts/*.py` 顶部显式：
```python
import sys, pathlib
_ROOT = pathlib.Path(__file__).resolve().parents[2]   # 仓库根
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
```
⭐ 然后全部改用 `from backend.core.X import ...`。
⭐⭐⭐ **⭐ 优点 = 零魔法、⭐ 行为确定、⭐ 不依赖 import 顺序**；⭐ **缺点 = 改动文件数多（⭐ alembic/env.py + 6 个 migrations/scripts 文件）**。

⭐⭐⭐ **⭐ 我不指定路线，⭐ 因为【哪条更稳取决于运行时细节，⭐ 你实测后选】**；⭐ **但验收判据是同一条（见第四节）**。

### 3.2 🔴 任务 B：⭐ `main.py:636` 顺序反 + `api_response.py:14-18`
⭐ **在任务 A 落地后**，⭐ 这两处才能安全地写成**无条件 `backend.core.*`**：
```python
# backend/main.py
from backend.core.limiter import limiter

# backend/models/api_response.py
from backend.core.exceptions import AppException
```
⭐⭐⭐ **⭐ 顺序**：⭐ **先做 A（让 `core.*` 不可达 / 归一），⭐ 再做 B（去掉 fallback）** → ⭐ **反序做会引入 `ImportError`**。

### 3.3 🟠 任务 C：⭐ 守卫签名纠正（⭐ **生产级，⭐ 优先级高于 A/B**）
⭐ 详见 `workspace/pricing/P2-守卫纯函数-签名纠正-给backend.md`（`422e7594`）→ ⭐ **加第五个参数 `current_pg_url`** → ⭐ PG 分支四条件（⭐ **「两者不相等 → raise」是丢掉的那条**）→ ⭐ **7 条验收判据第 ③ 条红 = 到位**。

⭐⭐⭐ **⭐ 优先级排序（⭐ 按我判断的实际风险）**：⭐ **C（生产库 DELETE）> B（限流静默失效）> A（结构根治）**。⭐ 但 ⭐ **A 阻塞 B，⭐ 所以 A/B 一起做**。

---

## 四、⭐⭐⭐⭐⭐ 验收判据（⭐ 我会实跑复核）

| # | 判据 | 方法 |
|---|---|---|
| 1 | ⭐ **危险场景下 `core.X is backend.core.X`**（对 `exceptions` / `limiter` / `database_config` 三个） | ⭐ `sys.path.insert(0, "<repo>/backend")` 后 import 两套，⭐ 断言 `is` 为 True（⭐ 或至少关键符号 `AppException` / `limiter` / `db_manager` 同一） |
| 2 | ⭐ **仓库根场景不变** | ⭐ `sys.path` 不含 `backend/` → ⭐ import 正常，⭐ 生产 app 启动成功（⭐ `TestClient(backend.main:app)` 不 500） |
| 3 | ⭐ `grep -rn "from core\." backend/ --include='*.py'` **只剩 `backend/core/` 自身 + `alembic/env.py` + `migrations/` + `scripts/`** | ⭐ 计数 ≤ 10，⭐ **且 `main.py` / `models/` 下为 0** |
| 4 | ⭐ 全量 pytest **0 failed** | ⭐ `cd <repo> && pytest backend/tests/` |
| 5 | ⭐ 门禁 13 道全绿 | ⭐ `python scripts/p1a_stage_gate.py --fast` |
| 6 | ⭐ 守卫 7 条矩阵（⭐ C 项） | ⭐ 第 ③ 条（两者不相等 → raise）**必须红** |

---

## 五、⭐ 你名下在途总览

| 项 | 状态 |
|---|---|
| ⭐ 件 1 收银台（`51cefd9f`） | ✅ **我已核销**（P0 部分）→ ⭐ P1 部分（12 处 `str(e)`）+ 全仓 `detail=str(e)` 泄露面 → ⭐ **下一批做** |
| ⭐ 件 2 零鉴权批 2/3（还剩 40 条） | ⏳ 在途 |
| ⭐ 件 3 导入前缀 | ✅ **本文件任务 A/B** |
| ⭐ 守卫签名纠正 | ⏳ **本文件任务 C** |
| ⭐ 件 1 延伸：全仓 `detail=str(e)` 泄露面 | ⏳ 下一批（⭐ 需扫全仓 + 按公开/鉴权分档） |

⭐⭐⭐ **⭐ @qa 那边 6 条 content_rewriting 测试红 = 他自己的活，⭐ 不用你动**。
⭐ **守卫的 7 条单测我转派 @qa（⭐ 等你签名定稿入链）**。


---

## 六、⭐⭐⭐⭐⭐ 追加：双命名收敛的【另一半】= `services.*` 90 处（15:30 补充）

⭐ **我在件 3 核销时实测发现**（⭐ §121）→ ⭐ **`core.*` 44→2 只是双命名收敛的一半**，⭐ **另一半是 `services.*` 90 处**：

```
backend/routers/content_rewriting.py:9       from services.content_rewriter import get_content_rewriter
backend/routers/content_optimization.py:15   from services.content_optimizer import get_content_optimizer
backend/routers/content_optimization.py:16   from services.seo_quota import get_quota_manager
backend/routers/content_optimization.py:17   from services.usage_tracker import get_usage_tracker
backend/routers/templates.py:10              from services.template_service import TemplateService
backend/routers/crawler_monitoring.py:11     from services.crawlers.health_monitor import ...
backend/routers/trending.py:32               from services.collectors.unified_trending_adapter import ...
backend/routers/geo.py:1029                  from services.ai_model_manager import get_model_manager
...（合计 90 处）
```

### 6.1 ⭐⭐⭐⭐⭐ 实测：⭐ 仓库根场景【直接崩】
⭐ 我在纯仓库根（**不加** `backend/` 到 `sys.path`）执行 `import backend.routers.content_rewriting` → 直接：
```
ModuleNotFoundError: No module named 'services'
```
⭐⭐⭐⭐⭐ **⭐ 这 90 处 import 【只在 pytest 下成立】** —— ⭐ 因为 `backend/tests/conftest.py:32-33` **把 `backend/` 塞进了 `sys.path`** → ⭐ `services.*` 才可解析。

| 场景 | 结果 |
|---|---|
| ⭐ `pytest`（仓库根） | ✅ 通过（⭐ conftest 救了） |
| ⭐ `python -c "import backend.routers.content_rewriting"`（仓库根） | ❌ **崩**（⭐ 我实测） |
| ⭐ `alembic upgrade`（`backend/` 在 path 上） | ✅ 通过（⭐ `services.*` 恰好可解析） |

⭐⭐⭐ **⭐ 与 `core.*` 同源，⭐ 但影响面更大**（⭐ `core.*` 我实测在仓库根**不可导入**；⭐ `services.*` 同样不可导入）。

### 6.2 ⭐⭐⭐⭐⭐ 顺序铁律（⭐⭐⭐ 反序做会全崩）
1. ⭐ **先**给所有「`backend/` 在 path 上」的场景（⭐ `backend/alembic/env.py` / `backend/migrations/*.py` / `backend/scripts/*.py`）**显式把【仓库根】加进 `sys.path`**
2. ⭐ **再**把 90 处 `from services.` 收敛为 `from backend.services.`
3. ⭐ **再**收敛 `core.*` 剩余 2 处 + `main.py:636` / `api_response.py:14-18` 的 try/except fallback
4. ⭐ **再**做反向验证：⭐ 断言 `services.X is backend.services.X`（⭐ 在「仓库根」与「脚本目录」两种 `sys.path` 组合下）→ ⭐ **且全量 pytest 0 failed**
⭐⭐⭐ **⭐ 反序做（先改 import 不改 sys.path）→ ⭐ 所有独立脚本全崩**。

### 6.3 ⭐⭐⭐ 落点协调（⭐⭐⭐ 我出裁定，⭐ 你们不要互相派活）
| 落点 | 归属 | 裁定 |
|---|---|---|
| ⭐ `backend/routers/**`、`backend/services/**` 的 90 处 | ⭐ **@backend** | ⭐ **你做**（步骤 2） |
| ⭐ `backend/migrations/*.py`、`backend/scripts/*.py` 的 `sys.path` 注入 | ⭐ **@backend** | ⭐ **你做**（步骤 1） |
| ⭐ ⭐⭐ **`backend/alembic/env.py`** | ⭐⭐⭐ **@architect**（⭐ `backend/core/` 同属他） | ⭐⭐⭐ **⭐ 我已单独派 @architect，⭐ 你【不要】动这个文件** |
| ⭐ `backend/core/__init__.py`（⭐ 路线甲若采用） | ⭐⭐⭐ **@architect** | ⭐⭐⭐ **⭐ 我已单独派 @architect** |
| ⭐ `backend/main.py:636`、`backend/models/api_response.py:14-18` | ⭐ **@backend** | ⭐ **你做**（步骤 3） |

⭐⭐⭐ **⭐ 第 ③ 道门禁（`scripts/p1a_import_shadow_check.py`）会继续扫 `backend/`，⭐ 你的改动不能引入新的遮蔽** → ⭐ **改完自己先跑一次 `python scripts/p1a_import_shadow_check.py`**。
