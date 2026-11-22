# BUG-COLLECT-TZ-01 · 编排方独立取证（2026-11-22）

> 本文件是**编排方预审证据**，**不替代 QA 独立验收**。
> QA 必须自行复现下列结论，不得直接引用。

## 一、真实 PG 的读写不对称已确证（关键）

修复把写入侧改为 `datetime.now(timezone.utc)`（ISO 字符串带 `+00:00`），
判定侧用 `if expires_at.tzinfo is None: replace(tzinfo=timezone.utc)` 兜底。
**这个兜底分支是必需的，不是多余代码** —— 实测证据如下。

### 实测 1：PG 两种时间列的回读形态

```sql
CREATE TABLE tzprobe (id int primary key, ts timestamp without time zone, tstz timestamp with time zone);
INSERT INTO tzprobe VALUES (1, '2026-11-22T14:00:00+00:00', '2026-11-22T14:00:00+00:00');
SELECT id, ts::text, tstz::text FROM tzprobe;
```

实测结果：

| 列类型 | 回读文本 | 形态 |
|---|---|---|
| `timestamp without time zone` | `2026-11-22 14:00:00` | **naive，偏移被截断** |
| `timestamp with time zone` | `2026-11-22 14:00:00+00` | aware，偏移保留 |

SQLite `TEXT` 列：完整保留 `2026-11-22T14:00:00+00:00`（aware）。

⇒ **同一段写入代码，三种后端回读形态不同**：
PG-without-tz → naive（须补 UTC）；PG-with-tz / SQLite TEXT → aware（直接用）。

### 实测 2：真实生产列的类型（线上测试版 PG 库）

```sql
SELECT column_name, data_type FROM information_schema.columns
WHERE table_name='temp_collection_results' AND column_name LIKE '%expire%';
```

实测结果：

| column_name | data_type |
|---|---|
| `expires_at` | **timestamp without time zone** |

⇒ 生产走的是 **naive 分支**，修复里的 `tzinfo is None` 兜底正是这条路径所必需。

## 二、QA 必须独立验证的点

1. 在**真实 PG**（`timestamp without time zone` 列）构造一条记录：
   ① 确认回读到的形态；② 确认判定结果 = 「未过期」；
2. 在 **SQLite**（TEXT 列）构造同一条记录：① 确认回读形态；② 确认判定结果一致；
3. 把进程 `TZ` 分别设为 `Asia/Shanghai` 与 `UTC`，**两次判定结果必须完全一致**
   （旧实现在 CST 进程会提前 8 小时误判过期）；
4. 对「已过期」边界同样验证两侧一致；
5. 自行做**变异验证**：把修复改回 `datetime.now()`（naive 本地时间），
   确认用例在 `TZ=Asia/Shanghai` 下**变红**；变异后仍绿 ⇒ 用例无鉴别力。

## 三、缺陷 A（CollectorManager）的预审要点

修复 diff 已改为：
`CollectorManager(config_manager, user_id=user_id)` + `await collector.initialize(user_id=user_id)`
+ `finally: await collector.cleanup()`，
并顺带修正了 `len(results)`（`CollectionResult` 是 dataclass，无 `__len__`）
→ 改为 `results.collected_count` / `results.items`。

QA 须确认：
- `user_id` 的来源确实是 `params.get("user_id")`，且 `WorkflowEngine.run()` 确实会注入它
  （若不注入，则 `user_id=None`，需确认 `CollectorManager` 允许 None，否则是新的崩溃点）；
- `cleanup()` 不会掩盖 `collect()` 的原始异常；
- 工作流的 `status` 不再是 `failed`（旧行为因缺 `config_manager` 必崩）。

凭据一律 `[REDACTED]`。
