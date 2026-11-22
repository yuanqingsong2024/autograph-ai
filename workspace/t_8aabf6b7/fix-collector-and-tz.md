# 后端交接 - BUG-COLLECT-TZ-01

## 改动摘要

- 修复工作流 collect 节点构造 `CollectorManager()` 缺少必需 `config_manager` 参数的问题。
- collect 节点现在传递 `user_id`，完成初始化、采集和资源清理，并按 `CollectionResult` 的 `items/collected_count` 字段生成节点输出。
- 修复临时采集会话的过期时间基准：过期时间写入、查询、清理和延长统一使用 UTC；PG 无时区列回读的 naive datetime 显式按 UTC 解释。
- 新增缺陷 A/B 单元测试、PG 时区/retain 集成测试和变异鉴别测试。

## 根因与方案

### 缺陷 A：collect 节点缺少 `config_manager`

根因：`backend/services/workflow_engine.py` 原来直接调用 `CollectorManager()`，但 `CollectorManager.__init__` 的 `config_manager` 是必需参数，因此工作流 run 记录虽能落库，后台 collect 节点必然以 `missing 1 required positional argument: 'config_manager'` 失败。

方案：在 `_exec_collect` 中按现有 `data_collection` 路径构造 `ConfigManager()`，再以 `CollectorManager(config_manager, user_id=user_id)` 创建管理器，调用 `initialize(user_id)` 后执行采集，最后在 `finally` 中清理适配器资源。`WorkflowEngine.run()` 已将用户 ID 注入 `node.params`，因此 collect 节点使用 `params.get("user_id")`。

另发现并一并修复必要的后续崩溃：`CollectorManager.collect()` 返回 `CollectionResult` dataclass，不支持 `len(results)`；现在使用 `results.collected_count` 和 `results.items`。

### 缺陷 B：PG UTC 与本地 CST 的 naive 墙钟混用

根因核实：

- `temp_collection_results.expires_at` 的真实 PG 类型为 `timestamp without time zone`。
- PG 应用连接会话时区被 `backend/core/db_timezone.py` 强制为 UTC。
- 原代码使用本地进程 `datetime.now()` 生成无偏移字符串，再用本地 `datetime.now()` 与数据库返回的 naive 墙钟比较。
- PG 无时区列回读时会丢失 `+00:00`，返回 naive datetime；SQLite TEXT 则保留偏移。这是两条实际不同的回读路径。
- 实测旧行为：UTC 墙钟写入、CST 进程读取时，一个实际还有 4 小时才到期的会话被判为已过期，提前 8 小时；反向 CST 墙钟写入、UTC 读取时，已到期会话被判为未过期，晚 8 小时。

方案：

- `create`、`extend_expiry` 使用 `datetime.now(timezone.utc)` 生成带 `+00:00` 的过期时间。
- `cleanup_expired`、`get_by_user`、`get_user_sessions` 的过期比较参数统一使用 UTC ISO 时间。
- `is_session_expired` 解析后若 `tzinfo is None`，使用 `replace(tzinfo=timezone.utc)`；然后与 `datetime.now(timezone.utc)` 比较。
- `created_at` 保持原有本地墙钟写入语义，因为它是展示/排序字段，不参与过期判断；`expires_at` 链路统一 UTC。

## 涉及路径

- [workflow_engine.py](/Volumes/software/new-code/autograph.ai/.worktrees/t_8aabf6b7/backend/services/workflow_engine.py:188)
  - collect 构造、初始化、用户 ID 传递、清理和 `CollectionResult` 输出。
- [temp_result_repository.py](/Volumes/software/new-code/autograph.ai/.worktrees/t_8aabf6b7/backend/repositories/temp_result_repository.py:15)
  - UTC 写入与过期判定，重点行 75、418、493-496、614、674。
- [test_workflow_engine_collect.py](/Volumes/software/new-code/autograph.ai/.worktrees/t_8aabf6b7/backend/tests/unit/test_workflow_engine_collect.py:1)
  - 缺陷 A 节点传参、生命周期、工作流节点成功态和旧写法变异测试。
- [test_temp_result_repository_tz.py](/Volumes/software/new-code/autograph.ai/.worktrees/t_8aabf6b7/backend/tests/unit/test_temp_result_repository_tz.py:1)
  - SQLite UTC/CST/naive 表示一致性、过期边界、PG naive 兜底变异测试。
- [test_pgwrite_retain_tz.py](/Volumes/software/new-code/autograph.ai/.worktrees/t_8aabf6b7/backend/tests/integration/test_pgwrite_retain_tz.py:1)
  - 真实 PG 列回读形态、TZ=Asia/Shanghai/UTC 跨进程判定一致性及 retain 写点 3 复验。

## 实测证据

### 缺陷 A

在单元测试中执行真实 `WorkflowEngine.run()` 的单 collect DAG（用户 ID 42），collect 节点输出：

- `status = "success"`
- `collected_count = 2`
- `items` 包含两条替身采集结果
- `CollectorManager` 收到 `config_manager` 和 `user_id=42`，并完成 initialize/cleanup

这是节点执行层成功态证据；测试覆盖了原工作流节点失败的构造路径。

### 缺陷 B 修复前独立实测

真实 PostgreSQL（会话时区 UTC，`expires_at` 为 `timestamp without time zone`）探针：

- UTC 基准写入 `expires_at = now() + 4h`，库内值为 UTC 墙钟；CST 进程 `is_session_expired=True`，UTC 进程 `False`。实际还有 4 小时才过期，CST 进程提前 8 小时误判。
- CST 进程写入 `expires_at = now() + 0h`；CST 进程判定 `True`，UTC 进程判定 `False`。实际已过期，UTC 进程晚 8 小时漏判。

### 修复后真实 PG 集成结果

`test_pgwrite_retain_tz.py`：

```text
6 passed, 1 warning
```

覆盖内容：

- 实测 PG `timestamp without time zone` 回读为 naive datetime，`tzinfo is None` 兜底路径生效。
- UTC aware 与 naive-UTC 写入形态判定一致。
- 未来 4 小时和过去 4 小时边界判定一致。
- `repository.create()` 写入的 PG 墙钟与 UTC 当前时间加 24 小时相符，偏差小于 60 秒。
- 同一行在 `TZ=Asia/Shanghai` 与 `TZ=UTC` 两个独立进程中均判定 `False`（未过期）。
- retain 后 `collected_data` 独立查询有 1 行，临时会话行数为 0；再次 retain 返回 404，会话删除逻辑正确。

## 变异鉴别力

- 缺陷 A：临时改回 `CollectorManager()` 无参后，collect 测试 `2 failed, 2 passed`；错误为缺少 `config_manager`。
- 缺陷 A 返回值变异：恢复 `len(CollectionResult)` 后对应测试抛 `TypeError`。
- 缺陷 B：临时将写入和判定改回 `datetime.now()` naive 后，SQLite 测试 `7 failed`。
- 缺陷 B PG 变异：临时恢复旧实现后，PG 测试 `3 failed`，其中：
  - UTC 墙钟断言偏差实测约 `28799.98s`（约 8 小时）。
  - TZ 一致性断言实测 `CST=True vs UTC=False`。
- 以上变异均在验证后还原，生产代码再次通过修复版测试。

## 如何验证

- [x] `py_compile`：5 个变更 Python 文件 RC=0。
- [x] `git diff --check`：RC=0。
- [x] 缺陷 A/B 单元测试：`11 passed`。
- [x] 真实 PG 集成测试：`6 passed`。
- [x] 全量 SQLite 测试：`1476 passed, 6 skipped, 2 xfailed`；另有 9 个 PG-only 设计性失败（既有 PG 写入测试 3 个 + 本任务 PG 测试 6 个），无业务回归失败。
- [x] ruff 已执行。仓库既有文件存在大量历史 lint 问题（目标后端文件的类型标注、广泛异常捕获、导入风格等）；本任务未进行无关全文件重构。核心语法与 diff 门禁已通过。

## 风险 / 未做项

- `expires_at` 历史存量行可能是旧的本地 naive 墙钟；新读取逻辑会按 UTC 解释。新写入路径已统一 UTC。若需要精确迁移旧存量数据，应另立迁移任务并依据写入来源判定原时区。
- PG-only 集成测试需要 `AG_TEST_DATABASE_URL` 指向专用测试库；未设置时按既有项目约定以环境守卫失败，不应将其视为业务回归。
- 未修改前端、数据库迁移或产品行为。
