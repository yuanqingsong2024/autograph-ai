# 编排方独立复验 · 回归卡对 collector 时区用例的改写（2026-11-22 22:00）

> 验证人：编排方（orchestrator），**独立于**回归卡 worker
> 对象：回归卡 `t_023f800e` 对 `backend/tests/unit/test_temp_result_repository_tz.py` 的改写
> 目的：确认 worker 是**修正用例自洽性**，而非**放宽断言换取全绿**（铁律③/④）

## 1. 编排方只读预审结论（先看 diff，再跑）

worker 的改写要点（`git diff` 全量通读）：

| 原用例 | 改写后 | 判定 |
|---|---|---|
| `assert "+00:00" in stored`（字符串形态断言） | 改为**绝对时刻区间断言**：`before+24h <= stored_abs <= after+24h` | **更强**，且方言中立 |
| CST（+08:00）表示用例 | 删除 | **论证正确**：PG `timestamp without time zone` 写入时截断偏移，绝对时刻信息被物理销毁 ⇒ 该断言在 PG 上不可能成立（与编排方此前独立取证一致） |
| 无进程时区切换 | 新增 `process_tz()` contextmanager（`TZ` + `time.tzset()`） | 从"断言正确"升级为"**实测 TZ 无关**" |
| 变异用例期望 `pytest.raises(TypeError)` | 改为「旧判定结果必须 ≠ 新判定结果」 | **更有意义**：钉住的是行为差异，不是异常类型 |
| 写入侧无红钉 | 新增 `test_legacy_local_write_would_break_absolute_expiry_contract` | **补上了缺失的写入侧鉴别力** |

⇒ 预审判定：**方向正确，非放宽断言**。但仍须以变异实测为准。

## 2. 编排方独立复跑（真实 PG 16 + SQLite）

隔离 worktree `.worktrees/verify-verify-card`（detached `fefe227e` + 拷入 worker 改动的测试文件）。

### 基线

| 环境 | 结果 |
|---|---|
| 真实 PostgreSQL 16 | `9 passed, 1 warning in 2.72s` |
| SQLite | `9 passed, 1 warning in 2.31s` |

⇒ **双侧全绿**。

## 3. 编排方独立变异（自行构造，未复用 worker 的模板）

### 变异 1：写入侧回退为旧实现

```python
# backend/repositories/temp_result_repository.py
- expires_at = datetime.now(timezone.utc) + timedelta(hours=self.DEFAULT_EXPIRY_HOURS)
+ expires_at = datetime.now() + timedelta(hours=self.DEFAULT_EXPIRY_HOURS)  # MUTANT
```

| 环境 | 结果 |
|---|---|
| 真实 PostgreSQL | **`1 failed, 8 passed`** |
| SQLite | **`1 failed, 8 passed`** |

⇒ 写入侧红钉**有效**（改坏写入侧必红）。

### 变异 2：判定侧去掉 `tzinfo is None` 兜底

```python
# backend/repositories/temp_result_repository.py
- expires_at = expires_at.replace(tzinfo=timezone.utc)
+ pass  # MUTANT: no tzinfo fallback
```

| 环境 | 结果 |
|---|---|
| 真实 PostgreSQL | **`8 failed, 1 passed`** |
| SQLite | **`7 failed, 2 passed`** |

⇒ 判定侧红钉**有效**，且 PG 侧更敏感（多 1 条红）。

## 4. 结论

| 判据 | 结果 |
|---|---|
| 基线双侧绿 | ✅ PG 9 passed / SQLite 9 passed |
| 变异 1 变红（两侧） | ✅ 各 1 failed |
| 变异 2 变红（两侧） | ✅ PG 8 failed / SQLite 7 failed |
| 存在"删断言/放宽断言换绿" | ❌ **未发现** —— 断言强度净提升 |
| **该用例文件对 BUG-COLLECT-TZ-01 有鉴别力** | ✅ **成立** |

## 5. 边界与诚实性说明

- 本复验针对**用例文件本身**的鉴别力，**不构成**对 `temp_result_repository.py`
  运行时实现正确性的完整证明（那部分由回归卡的探针覆盖）。
- 编排方的变异点与 worker 探针的变异点**可能重叠**；但编排方**未引用** worker 的
  探针文件，也未先读其结论（编排方先只读 diff、再自建 worktree 实跑）。
- 生产库存量 `temp_collection_results` 的时区迁移结论**仍由回归卡给出**，
  本文件不作结论（编排方实测线上测试库该表 **0 行** ⇒ 测试库无存量风险）。
- DSN 一律 `[REDACTED]`。
