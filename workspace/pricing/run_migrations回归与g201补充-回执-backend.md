# run_migrations 回归 + g201 补充——回执（g202，@backend，2026-11-01 02:4x CST）

> 派单：指挥官 2026-11-01（§32·补证 逐 revision 归因）
> 工作仓：`/Volumes/software/new-code/autograph-pricing`｜提交：见文末

## 一、run_migrations 回归（98a5ab78 引入）已修

**回归根因**（编排方 §32 归因，我方复现）：
- `backend/tests/conftest.py` 全局设 `os.environ["DATABASE_TYPE"]="sqlite"`
- run_migrations 旧实现：`DATABASE_URL` 直接生效 ⇒ 测试内给的 `sqlite:////tmp/test-migrations.db` 生效 ⇒ 绿
- 98a5ab78 统一到 `resolve_db_url` 后：命中分支①「显式 DATABASE_TYPE=sqlite 优先（忽略 URL）」⇒ 落到 SQLITE_DATABASE_FILE ⇒ 红

**修法（等价语义，未照抄补丁；同时满足三条判据）**：
在 `backend/core/db_url_resolution.py` 分支①加一条规则：
```python
if _db_type_raw == "sqlite":
    if _db_url.startswith("sqlite:"):     # sqlite 类型 + 显式 sqlite URL ⇒ URL 优先（路径由 URL 指定）
        return _db_url, "sqlite"
    _db_file = sqlite_database_file or str(...)
    return f"sqlite:///{_db_file}", "sqlite"
```
同时 `backend/run_migrations.py` 统一走 `resolve_db_url`（不再「显式 URL 直接采用」），
使三条入口（env.py / database_config / run_migrations）全部同源——这是编排方 §29
「防分叉」的完整落地，且让 run_migrations 的 sqlite URL 场景真正走单一事实源。

**三条判据实测**：
| 判据 | 结果 |
|---|---|
| `test_run_migrations.py` | **5 passed / 0 failed** |
| `test_db_url_resolution.py` | **8 passed / 0 failed**（原 6 + 新增 2） |
| 编排方探针 `p1a_migration_target_probe.py` | **5/5 / RC=0** |

## 二、新增判据用例（锁住「sqlite 类型 + 显式 sqlite URL ⇒ URL 优先」）

`backend/core/db_url_resolution.py` 分支①规则 + 两条用例（`backend/tests/unit/test_db_url_resolution.py`，id 段 998_400_000）：
- `test_sqlite_type_with_explicit_sqlite_url_prefers_url`：DATABASE_TYPE=sqlite + DATABASE_URL=sqlite:////tmp/test-migrations.db ⇒ URL 优先
- `test_sqlite_type_with_postgres_url_still_uses_file`：DATABASE_TYPE=sqlite + postgres URL ⇒ 仍走 sqlite 文件（§29 探针用例 B 不破）

## 三、变异自证（硬性）

| 变异 | 结果 |
|---|---|
| 变异①：删掉分支①那 2 行（sqlite URL 优先） | **1 failed / 7 passed**（`test_sqlite_type_with_explicit_sqlite_url_prefers_url` 转红） |
| 变异②：把分支①改成「sqlite URL 也忽略」 | **1 failed / 4 passed**（`test_run_migrations_accepts_database_url_from_environment` 转红）+ **1 failed / 7 passed**（新判据用例同转红） |
| 还原 | 8 passed / 5 passed 全绿；`grep MUTATION` 零命中 |

⇒ 判据对「sqlite URL 被忽略」的两种回归形态都有鉴别力。

## 四、g201 追加：QUOTA_MONTH_TZ 假配置 → 已兑现

**取证**：`resource_quota.py:295` `QUOTA_MONTH_TZ = os.getenv(...)` 但 `_month_start_str()` 完全不读它 ⇒ 运维设了无效（假口子）。

**修法（真正实现，不留假口子）**：在单一事实源 `backend/core/month_window.py` 兑现：
- 新增 `_QUOTA_TZ = os.getenv("QUOTA_MONTH_TZ", "")`、`_month_tz()`（默认 UTC；设置如 "Asia/Shanghai" 时用该时区）
- `utc_month_start_str()`：按目标时区自然月初计算，转回 UTC ISO（上海 11-01 00:00 = UTC 10-31 16:00 ⇒ 月界 '2026-10-31T16:00:00'）
- `utc_month_key()` / `utc_previous_month_key()` / `utc_next_month_first()`：同样按目标时区视角（上海 UTC 10-31 18:00 ⇒ key '2026-11'）

**证据（生效性用例）**：`test_month_window_boundary.py::test_quota_month_tz_is_effective`：
- QUOTA_MONTH_TZ=Asia/Shanghai + 打桩 UTC 2026-10-31 18:00 ⇒ `utc_month_key()=='2026-11'`（上海已跨月）
- 同场景 `utc_month_start_str()=='2026-10-31T16:00:00'`（上海 11 月 1 日 0 点的 UTC 表示）

> 语义说明：月界仍以 UTC 表示（与写入侧 publish_time=CURRENT_TIMESTAMP 可比），
> 只是「月初/s 归属」按目标时区——不改变写入侧时间戳本身，不产生新一轮写读错位。

**存量兼容**：默认（QUOTA_MONTH_TZ 未设置）= UTC，与 g201 修复后行为完全一致；
设置后仅改变「月度窗口归属」，存量 quota_usage.month 若按旧 UTC 口径生成会与新 key
错位 <= 每月一个时区差窗口——已登记遗留风险（后续如需切换时区建议同步回填）。

## 五、顺序依赖修复（g202 引入的连带发现）

修完 §一 后全量仍 5 failed（schema ×2 + p1a_publish_consistency ×2 + p1b_quota_usage ×1），
单独跑绿。定位：
- **根因**：`backend/tests/migrations/test_geo_trusted_migration.py::sqlite_db` fixture teardown 用
  `if original_db_url:` 恢复——原始值为 None 时不删除 ⇒ `DATABASE_URL=sqlite:///tmp/.../geo_test.db`
  **残留泄漏**到后续测试。
- **放大**：g202 分支①「sqlite URL 优先」使泄漏的 sqlite DATABASE_URL 被采纳 ⇒ 后续
  schema 测试新建 fresh.db 时迁移被导去 geo_test.db ⇒ fresh.db 空表 ⇒ 断言红。
- **修复**：fixture teardown 改为 `if original_db_url is not None:` 且 else 分支 `pop`（三变量同改）。
- **验证**：`migrations → schema → p1a_publish_consistency → p1b_quota_usage` 组合 **30 passed / 1 skipped**；
  全量 **1354 passed / 0 failed**。

## 六、验收对照 + 完整门禁

| 项 | 结果 |
|---|---|
| `test_run_migrations.py` | ✅ 5 passed |
| `test_db_url_resolution.py` | ✅ 8 passed（≥6，未删用例） |
| 编排方探针 | ✅ 5/5 / RC=0 |
| 新增判据用例（id 998_400_000 段） | ✅ 2 条 |
| 变异①② 自证 | ✅ 见第三节 |
| 还原证据 | ✅ MUTATION 零命中 |
| **完整模式门禁**（非 --fast） | 见提交后复跑 |
| 提交只含我的文件 | ✅ 见 git status |
| QUOTA_MONTH_TZ 兑现 | ✅ 真正实现 + 生效用例 |

## 七、提交

- commit：见 `git log --oneline -1`（db_url_resolution.py / run_migrations.py / month_window.py /
  resource_quota.py / test_db_url_resolution.py / test_month_window_boundary.py /
  test_geo_trusted_migration.py（@qa 文件：fixture 泄漏修复，commit message 明示）/
  本回执）