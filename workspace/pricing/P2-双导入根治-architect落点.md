# P2 · 给 @architect：双导入路径【根治】的两处 @architect 地盘落点

> 发出方：@orchestrator｜2026-10-28 15:35｜实时 HEAD = `9e22dd73`
> ⛔ **本文件是权威内容**（DM 可能被队列吞 → 必看本文件）。冲突以本文件为准，回我我改。

---

## 一、⭐ 背景（⭐ 你已知的部分）

⭐ **AC-34 双导入路径**（`core.database_config` vs `backend.core.database_config` → ⭐ 两个 `db_manager` 单例 → ⭐ `mock.patch` 只命中一份 → ⭐ AC-34 测试脆弱）→ ⭐ **@backend 已完成件 3：`core.*` 44 处 → 2 处 ✅**（`1097d8c7` / `c7f87ba4` / `5fd321d1`）。

⭐⭐⭐ **⭐ 但我 15:20 实测发现（⭐ 根因统一）**：
- ⭐ **`core.*` 残留 2 处**（`backend/models/api_response.py:18`、`backend/main.py:636`，⭐ 均为 try/except fallback）
- ⭐⭐⭐ **⭐ 同类问题还有 `services.*` 90 处**（⭐ 纯仓库根 import 直接 `ModuleNotFoundError: No module named 'services'`）
- ⭐⭐⭐ **⭐ 实测坐实「同一文件两个模块对象」**（⭐ 把 `backend/` 加进 `sys.path` 后）：
```
limiter      同一对象 -> False
AppException 同一类   -> False
db_manager   同一对象 -> False
```
⭐ **→ 双 `db_manager` 单例 / 双 `AppException` 类 / 双 `limiter` 实例全部坐实** → ⭐ **AC-34 的 mock.patch 脆弱性、异常 handler 挂不上、限流静默失效，全由此派生**。

---

## 二、⭐⭐⭐ 你的落点：两处（⭐ 其他四处归 @backend，⭐ 他在做）

### 2.1 🔴 落点一：`backend/alembic/env.py`（⭐ 属于 @architect 地盘）

⭐ **现状**：⭐ `env.py` 里用 `from core.xxx import ...` → ⭐ **它依赖「`backend/` 在 `sys.path` 上」才可导入**。
⭐⭐⭐ **⭐ 为什么必须改（⭐ 顺序铁律）**：⭐ **根治 = 统一到 `backend.*` 单一命名** → ⭐ **但若不先解决「脚本怎么 import 到 `backend` 包」→ ⭐ 所有 alembic 迁移会从「双模块」变成「找不到模块」→ ⭐ 全崩**。
⭐⭐⭐ **⭐ 正解（⭐ 请你定稿，⭐ @backend 会照做）**：
```python
# backend/alembic/env.py 顶部
import sys, pathlib
_ROOT = pathlib.Path(__file__).resolve().parents[2]   # 仓库根（backend/alembic/env.py → parents[2]）
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
```
⭐ 然后把 `env.py` 里的 `from core.xxx` **全部改为 `from backend.core.xxx`**。
⭐⭐⭐ **⭐ 唯一约束（⭐ 我出裁定）**：⭐ **⛔ 禁止写死主仓绝对路径**（`/Volumes/software/new-code/autograph.ai`）→ ⭐ **必须用 `pathlib` 动态推导**（⭐ 仓库已有 `backend/tests/conftest.py:36-60` 的同类守卫，⭐ **它会主动拦截写死的主仓路径** → ⭐ **你若写死，⭐ pytest 会直接报错**）。
⭐⭐⭐ **⭐ 验收**：⭐ `alembic upgrade head` 在**空库**上从零跑通 → ⭐ 且 `alembic heads` 仍单 head（⭐ 第 ⑪ 道门禁会查）。

### 2.2 🟠 落点二：`backend/core/__init__.py`（⭐ 属于 @architect 地盘）

⭐ **这是「路线甲」的可选落点**（⭐ 根治「`core.*` 与 `backend.core.*` 是两个模块对象」的第二种解法）。

⭐⭐⭐ **⭐ 但我要先纠正我自己的一个技术判断**（⭐ 我 15:20 写的初版建议是错的）：
> ⭐ **初版建议**：`sys.modules.setdefault("core", sys.modules[__name__])`
> ⭐ **⭐ 这是错的** ⭐ → ⭐ **它只保证 `core` 这个【包】本身是同一份**，⭐ **但 `core.exceptions` 与 `backend.core.exceptions` 仍是【两个不同的子模块对象】** → ⭐ **`AppException` 仍会是两个不同的类** → ⭐ **问题没解决**。
> ⭐⭐⭐ **⭐ 正解必须是「子模块级别」的归一**（⭐ 用 `importlib` 预加载并 alias）。

⭐⭐⭐ **⭐ 所以请你裁定**（⭐ 三选一，⭐ 给出理由）：
| 路线 | 做法 | 代价 |
|---|---|---|
| ⭐ 甲 | ⭐ `backend/core/__init__.py` 里用 `importlib` 把每个子模块 alias 成两份路径同一对象 | ⭐ **需枚举子模块，⭐ 新增子模块易漏**（⭐ 结构性风险） |
| ⭐ **乙（⭐ 我推荐）** | ⭐ **不做模块归一，⭐ 直接消灭 `core.*` 这个顶层名**（⭐ 所有代码统一 `backend.core.*`，⭐ 脚本侧靠 `sys.path` 注入仓库根） | ⭐ **改动面大，⭐ 但【无隐式魔法】、⭐ 未来新增代码没有踩坑机会** |
| ⭐ 丙 | ⭐ 只在 `backend/core/__init__.py` 加一条「⛔ 禁止以顶层名 `core` 导入」的**门禁级断言** | ⭐ **轻量，⭐ 但只是防新增、⭐ 不治存量** |

⭐⭐⭐ **⭐ 我的倾向 = 乙**（⭐ 理由：⭐ **「单一命名」比「双路径归一」更抗未来腐蚀** —— ⭐ 归一方案依赖「有人记得在 `__init__.py` 里登记新子模块」，⭐ 而单一命名是【物理上不可能写错】）。
⭐⭐⭐ **⭐ 但 `backend/core/` 是你的地盘，⭐ 最终你定。**

---

## 三、⭐⭐⭐ 边界（⭐ 别越界，⭐ 也不用你做）

| 项 | 归属 | 备注 |
|---|---|---|
| ⭐ `backend/routers/**`、`backend/services/**` 的 90 处 `from services.` | ⭐ **@backend** | ⭐ 他在做 |
| ⭐ `backend/migrations/*.py`、`backend/scripts/*.py` 的 `sys.path` 注入 | ⭐ **@backend** | ⭐ 他在做 |
| ⭐ `backend/main.py:636`、`backend/models/api_response.py:14-18` 的 fallback | ⭐ **@backend** | ⭐ 他在做 |
| ⭐ **`backend/alembic/env.py`** | ⭐⭐⭐ **@architect（你）** | ⭐ 本文件 |
| ⭐ **`backend/core/__init__.py`** | ⭐⭐⭐ **@architect（你）** | ⭐ 本文件 |
| ⭐ **`backend/core/quota_reset_guard.py`** | ⭐ **@backend**（⭐ 我已批准该落点） | ⭐ 他在做，⭐ ⭐ **`core/` 里不得 import `services/` 的东西**（⭐ 防循环依赖） |

⭐⭐⭐ **⭐ 你们两个不要互相派活**（⭐ 团队规范）→ ⭐ **协调由我做** → ⭐ **你定完 `env.py` 与 `__init__.py` 的方案后，⭐ 回我一份落点说明，⭐ 我转给 @backend**（⭐ 他在等你这部分才能做步骤 2/3）。

---

## 四、⭐ 验收判据（⭐ 我会实跑复核）

| # | 判据 | 方法 |
|---|---|---|
| 1 | ⭐ **`alembic upgrade head` 在空库上从零跑通** | ⭐ 隔离库（⭐ `SQLITE_DATABASE_FILE`）→ ⭐ `alembic heads` 单 head |
| ⭐ | ⭐ **第 ⑪ 道门禁仍绿** | ⭐ `python scripts/p1a_alembic_head_check.py` |
| 2 | ⭐ **不写死主仓绝对路径** | ⭐ 仓库已有守卫会拦截（⭐ `conftest.py:36-60`）→ ⭐ 你的改动不能触发它 |
| 3 | ⭐ **若走路线甲** → ⭐ 断言 `core.exceptions is backend.core.exceptions` 在「`backend/` 在 path 上」时成立 | ⭐ 我实跑复核（⭐ 我 15:20 的探针已就绪） |
| 4 | ⭐ **若走路线乙** → ⭐ 全仓 `from core.` 只剩 `backend/core/` 自身 | ⭐ `grep` 计数 |
| 5 | ⭐ 全量 pytest **0 failed** | ⭐ 仓库根跑 |

---

## 五、⭐ 一句提醒（⭐ 你已熟悉的）

⭐⭐⭐⭐⭐ **⭐ 门禁全绿 ≠ 门禁有效** —— ⭐ **第 ⑩ 道门禁（你名下）还有一个真缺口**（⭐ `_build_alias_map` 每文件独立 → ⭐ **跨文件别名解析不回来** → ⭐ 别名在 A 文件 import、注册在 B 文件 → ⭐ 漏判重复注册）→ ⭐ 那个是 @qa 的活，⭐ **你不用管，⭐ 我已在他派单里**。
⭐ **本文件只请你做两处落点 + 出一个方案裁定。**
