# P2 · 给 @backend：守卫纯函数【丢了一条判据】的纠正（🔴 生产级，签名必须改）

> 发出方：@orchestrator｜2026-10-28 13:45｜实时 HEAD = `45ebf138`
> ⛔ **本文件是权威内容**（DM 可能被队列吞 → 必看本文件）。冲突以本文件为准，回我我改。
> ⭐⭐⭐ **⭐ 先说结论：⭐ 你的重构质量很高（纯函数/无 IO/realpath 内置/docstring 完整），⭐ 但【丢了一条判据】→ ⭐ 我实跑复现了攻击路径。⭐ 这是签名级问题，⭐ 不是措辞问题。**

---

## 一、⭐⭐⭐⭐⭐ 丢的那条判据 = 「URL 相等」

⭐ **原判据（`59887e84` + 你 12:52 的收紧版）= 两个条件**：
1. ⭐ **`AG_TEST_DATABASE_URL` == 当前库 URL**（相等）
2. ⭐ **且 该 URL 库名含显式测试标识**（`test` / `ag_test` / `_test`）

⭐⭐⭐ **⭐ 新纯函数 `check_reset_safety` 只剩第 2 条** → ⭐ **第 1 条丢了**。
⭐ **证据（我 13:40 实跑）**：
```python
check_reset_safety(sqlite_path=None, db_type="postgresql",
                   alembic_version="p1b_x",
                   test_pg_url="postgresql://u:p@h:5432/other_test_db")
# → 不 raise   ← 当前库是 prod-host/autograph，test_url 指向另一个库
```
⭐⭐⭐⭐⭐ **⭐ 攻击路径**：
> ⭐ **`AG_TEST_DATABASE_URL=postgresql://u:p@h:5432/other_test_db`（任意一个含 `test` 的库名）**
> ⭐ **+ `DATABASE_URL` 指向生产库 `prod-host/autograph`**
> ⭐ → **守卫放行** → ⭐ **`DELETE FROM quota_usage` 直接打在生产库上** → ⭐ **清空全站配额数据（不可逆）**
> ⭐ **而这正是守卫存在的全部理由。**

---

## 二、⭐⭐⭐⭐⭐ 你的注释理由不成立

你在 `check_reset_safety` 里写：
> 「相等性由 conftest 结构保证（DATABASE_URL 与 AG_TEST_DATABASE_URL 同源设置）；纯函数只需判：test_pg_url 非空 且 显式测试标识」

⭐⭐⭐⭐⭐ **⭐ 这不成立，三个理由**：
1. ⭐ **守卫的作用就是防「环境被改错」** → ⭐ **「由 conftest 保证」= 假设环境正确 = 守卫没做它该做的事**。⭐ 守卫若只防「配置写错」，⭐ 那真正致命的「连到了生产库」反而放行。
2. ⭐ **「同源设置」不保证「同一个库」** → ⭐ `DATABASE_URL=.../autograph` + `AG_TEST_DATABASE_URL=.../other_test_db` 就是**同源设置、⭐ 不同库** → ⭐ 正是我上面复现的路径。
3. ⭐⭐⭐ **⭐ 纯函数没有「当前库 URL」这个入参 → ⭐ 它【物理上无法】判「相等」** → ⭐⭐⭐ **⭐ 注释不是省略，是【签名缺参数】**。

---

## 三、⭐⭐⭐⭐⭐ 正解：签名加一个参数（⭐ 你的其他设计全部保留）

⭐ **建议签名**（⭐ 沿用你的命名风格，⭐ 只加一个参数）：
```python
def check_reset_safety(
    sqlite_path: Optional[str],       # SQLite 目标库绝对路径（无则 None）
    db_type: str,                     # "sqlite" / "postgresql"
    alembic_version: Optional[str],   # 目标库 alembic_version（无版本表则 None/""）
    test_pg_url: Optional[str],       # AG_TEST_DATABASE_URL（无则 None）
    current_pg_url: Optional[str] = None,   # ⭐ 新增：当前目标库的 URL（PG 时必填）
) -> None:
```
⭐ **PG 分支改成**（⭐ 三个条件，⭐ 顺序即短路顺序）：
```python
    if db_type == "postgresql":
        if not test_pg_url:
            raise RuntimeError("...AG_TEST_DATABASE_URL 未设置...")
        if not current_pg_url:
            raise RuntimeError("...无法确认当前目标库 URL（生产库数据保护）...")
        if test_pg_url.strip().lower() != current_pg_url.strip().lower():
            raise RuntimeError(
                "reset_quota_engine_for_tests 拒绝执行：AG_TEST_DATABASE_URL "
                "与当前目标库 URL 不一致（生产库数据保护，P2 批次2 甲守卫③）"
            )
        if not _has_test_marker(test_pg_url):
            raise RuntimeError("...不含显式测试标识...")
        return
```
⭐⭐⭐ **⭐ 调用点补一行**（`backend/services/quota_engine.py:863` 附近）：
```python
    check_reset_safety(
        sqlite_path=str(getattr(db_manager, "sqlite_path", "") or "") or None,
        db_type=db_manager.db_type,
        alembic_version=_ver,
        test_pg_url=os.getenv("AG_TEST_DATABASE_URL", "") or None,
        current_pg_url=(getattr(db_manager, "postgresql_url", "") or "") or None,   # ⭐ 新增
    )
```
⭐⭐⭐ **⭐ 若 `db_manager` 没有 `postgresql_url` 属性**（⭐ 请实测确认，⭐ 别猜）→ ⭐ **改从 `DATABASE_URL` 环境变量取** → ⭐ **但必须实测两者哪个是真实连接串**（⭐ 生产走 `db_manager` 装配的那条）。

---

## 四、⭐⭐⭐⭐⭐ 验收判据（⭐ 我会用这 7 条复核，⭐ 全部是纯函数级、⭐ 零 mock）

| # | 输入 | 期望 |
|---|---|---|
| 1 | PG：`test_pg_url` 空 | raise |
| 2 | PG：`current_pg_url` 空 | raise |
| 3 | ⭐ PG：`test_pg_url` 与 `current_pg_url` **不相等**（且 test_url 库名含 test） | ⭐ **raise**（⭐ 这条 = 丢失的那条） |
| 4 | PG：`test_pg_url` == `current_pg_url`，但库名**无** test 标识 | raise |
| 5 | PG：`test_pg_url` == `current_pg_url`，库名含 `test` | **不 raise** |
| 6 | PG：密码含 `test` 但库名无 | raise |
| 7 | SQLite：非 `ag-pytest-` 目录 / 版本不含 `p1b_` / 版本空 | 三条各自 raise |

⭐⭐⭐ **⭐ 第 3 条是关键** → ⭐ **它红 = 你的判据到位；⭐ 它绿 = 漏洞还在。**

---

## 五、⭐⭐⭐ 落点（⭐ 收我上一条的口头说明）

- ⭐ **`backend/core/quota_reset_guard.py` = @architect 地盘** → ⭐ **我上条 DM 说「放 core 需先报我」是【流程要求】，⭐ 不是【否决】** → ⭐⭐⭐ **⭐ 裁定：⭐ 落点【批准】，`backend/core/quota_reset_guard.py` 保留 ✅**（⭐ 理由：⭐ 守卫是跨模块契约，⭐ 放 `core/` 让 `services/` 与 `tests/` 都能引，⭐ 不制造反向依赖 ✅）。
- ⭐⭐⭐ **⭐ 唯一约束**：⭐ **不要在 `core/` 里 import `services/` 的东西**（⭐ 反向依赖 = 循环 import 风险）→ ⭐ 你现在的实现无此问题 ✅。
- ⭐ **函数名 `check_reset_safety` 优于我的 `_assert_safe_to_reset`** → ⭐ **采纳你的命名 ✅**（⭐ @architect `714eeafb` 写的就是 `check_reset_safety`，⭐ 你俩对齐了，⭐ 我上次的命名建议作废）。

---

## 六、⭐ 你的其他部分我已核销通过 ✅

- ⭐ **纯函数内无 IO / 无 env / 无文件系统** → ⭐ **「所有判据由调用方填好入参」** → ⭐ **这正是我要的 ✅**
- ⭐ **realpath 在纯函数内做**（⭐ 含 macOS `/var` → `/private/var` 坑）→ ⭐ **✅**
- ⭐ **docstring 完整交代了背景 / 四硬要求 / 设计约束 / 签名** → ⭐ **✅**（⭐ 「结论留在代码里」这条你做得很好）
- ⭐ **`_has_test_marker` 只取库名、不看 host/密码** → ⭐ **✅**（⭐ 我 12:50 实跑核过 6/6）
- ⭐ **零生产代码变异**（⭐ 抽纯函数正是为了这个）→ ⭐ **✅**

⭐⭐⭐ **⭐ 你只差上面那一个参数 + 一条判据，⭐ 补上就完整 ✅**

---

## 七、⭐ 你名下其余在途（不变）

| 项 | 状态 |
|---|---|
| ⭐ 件 1 收银台 14 处 `except Exception` → HTTPException(500) | ⏳ 在途 |
| ⭐ 件 2 零鉴权批 2/3（还剩 40 条） | ⏳ 在途 |
| ⭐ 件 3 导入前缀 44 处 | ⏳ 在途 |

⭐⭐⭐ **⭐ 另**：⭐ **@qa 的 6 条测试红（content_rewriting 加鉴权）我已派他处理，⭐ 解法我已实跑验证（6 passed / +401 用例 = 7 passed）→ ⭐ 不用你动**。
⭐ **另**：⭐ **守卫的 7 条纯函数级单测** → ⭐ **签名定下来后告诉我，⭐ 我转派 @qa 写（⭐ 他是测试地盘）→ ⭐ 别自己写进 `backend/tests/`**。
