# 后端交接 - BUG-QUOTA-PG-01 配额 PG 参数绑定

## 改动摘要

- 修复 `quota_engine._db_query_rows` 的 PostgreSQL 分支：将 SQLite 风格 `?` 位置占位符和 `list/tuple` 参数转换为 SQLAlchemy 命名占位符与字典绑定。
- 保留 dict 命名参数和无参数调用行为；SQLite 分支未修改。
- 新增真实 PostgreSQL 集成回归，覆盖配额读取、配额闸消费、list/dict 参数形态及旧实现变异鉴别。

## 根因与方案

`_get_db_usage` 和 `rebuild_cache_from_db` 使用 `?` + list 参数。SQLite 原生支持该形态；PostgreSQL 的 `text()` 不识别 `?`，SQLAlchemy 2.x 也不接受直接传入的 list，抛出 `ArgumentError: List argument must consist only of dictionaries`，导致配额闸端点 500。

采用在 `_db_query_rows` PG 底层连接分支内转换参数的方案，而不是改用 `db_manager.execute_query` 公共门面。原因是该函数按既有设计绕过公共门面，避免业务测试对 `execute_query` 的 monkeypatch 污染权威配额判定；同时不改动 `db_manager` 公共接口。转换算法与 `database_config.py` 已有 PostgreSQL 门面算法保持一致。

## 涉及路径

- `backend/services/quota_engine.py:52-70`
  - `list/tuple`：逐个将 `?` 替换为 `:param_N`，构造 `{param_N: value}`。
  - dict：按命名参数原样传递。
  - None/空参数：无参数执行。
- `backend/tests/integration/test_pgwrite_quota_param_binding.py:1-203`
  - 真实 PG 回归、配额闸链路、dict 兼容、旧实现变异测试。
- `workspace/t_44656ae9/fix-quota-pg-param-binding.md`
  - 本交接文档。

## 调用方与同类问题核查

`_db_query_rows` 全仓只有两处业务调用：

- `quota_engine.py:370`：`_get_db_usage`，4 个 `?` + list 参数。
- `quota_engine.py:389-395`：`rebuild_cache_from_db`，1 个 `?` + list 参数。

未发现 dict 或无参业务调用；实现仍兼容这两种形态。

全仓直接 `session.execute(text(...), ...)` 核查结果：

- `backend/services/quota_engine.py`：本缺陷点已修复；dict 透传分支是合法命名绑定。
- `backend/core/database_config.py:245/247/249, 272/274/276, 302`：公共门面已有 list/tuple 转换、dict 透传、无参执行，不存在第二处直接把 list 传给 SQLAlchemy。
- `backend/core/compat_db.py:120`：绑定值为 dict。
- migrations/scripts 中其余 `execute(text(...))` 均无参数，属于 DDL/无参查询。

## PG 实测输出

测试库：真实 PostgreSQL，宿主 `127.0.0.1:5434`，专用库名已脱敏为 `autograph_test`；凭据未进入文档或 Git。

### 自动化回归

```text
7 passed, 1 warning in 1.90s
```

包含：本卡 4 个 PG 回归用例（`?`+list 4 参/1 参、dict 命名参数、配额闸 `consume_or_raise`、变异鉴别）以及 BUG-PGWRITE 既有 3 个 PG 用例。

配额闸回归真实执行 `_get_db_usage -> _db_query_rows`，修复后不抛 ArgumentError，并确认消费后的 `quota_usage.usage_count=1` 可由独立 PG session 读回。

### 变异鉴别力

临时将 PG list 分支还原为：

```text
session.execute(text(sql), params or {})
```

真实 PG 运行回归得到：

```text
3 failed
sqlalchemy.exc.ArgumentError: List argument must consist only of dictionaries
quota_usage 读取失败 subject=user:812955887 feature=citation_check: List argument must consist only of dictionaries
```

还原修复后再次运行：`7 passed`。因此测试对目标变异有鉴别力。

### HTTP 端点

使用新代码实例连接真实 PG，端口 `8766`：

- `POST /api/v1/auth/login`：HTTP 200。
- `POST /api/v1/citation/track`，免费档已用满时：HTTP 429 `QUOTA_EXCEEDED`，说明 PG 配额读取成功并正确执行超限判定，不再是 500。
- 同端点使用不支持的平台：HTTP 400 `INVALID_PLATFORM`，说明已越过配额读取阶段进入业务校验。
- 使用免费档白名单平台 `kimi`：HTTP 200，响应：

```json
{"success":true,"message":"创建了 1 个追踪任务","data":{"tracks":[{"id":12,"platform":"kimi","platform_name":"Kimi","citation_status":"error","was_cited":false}]}}
```

`citation_status=error` 是 Jina API 未配置返回 401 后被既有业务捕获的结果；后端日志无 `ArgumentError`，不影响本缺陷结论。

### 启动缓存重建与重启

在真实 PG `quota_usage` 中准备 2 个当月 key，启动新代码实例并重启验证。启动日志原文：

```text
2026-11-22 17:29:37 - INFO - [backend.main] quota 缓存启动重建完成（回填 2 个 key）
```

重启后的独立新进程仍输出上述日志，启动后 PG 查询 `SELECT count(*) FROM quota_usage` 返回 `2`。同时运行 60 秒 PostgreSQL 活动语句监控，未捕获 `DELETE/TRUNCATE/DROP` quota_usage 语句。该证据证明进程重启后缓存从 PG 回填，而不是回退空缓存。

## 测试结果

- 定向 SQLite 配额测试：`45 passed`。
- SQLite 全量：`3 failed, 1465 passed, 9 skipped, 2 xfailed`。
  - 3 个失败全部是既有 `test_pgwrite_execute_query_commit.py` 的 PostgreSQL 专用用例在 SQLite 下设计性失败。
  - 本卡新增 3 个 PG 专用用例在 SQLite 下正确 skip，没有新增失败。
- 真实 PG 定向回归：`7 passed`。
- `py_compile`：`backend/services/quota_engine.py` 与新增测试通过。
- `git diff --check`：通过。

### PG 全量残余说明

真实 PG 全量从修复前证据的 `114 failed` 降为：

```text
36 failed, 1433 passed, 8 skipped, 2 xfailed
```

配额参数绑定相关测试（包括 `test_quota_gate.py`、`test_quota_engine_gap010.py`、`test_qa1016_quota_refund.py`、`test_p1b_quota_contract.py`、`test_p1a_unknown_plan.py`、`test_citation_single_platform_free.py`）修复后定向结果为 `61 passed`；移除修复的对照运行出现 `15 failed`，证明本卡根因已消除。

剩余 36 个失败不是本卡代码回归：主要来自 QA 测试 fixture 在 PG 上执行 SQLite 专用 `datetime('now')`（`psycopg2.errors.UndefinedFunction`），涉及 `test_p1b_keyword_quota.py`、`test_p1b_org_unification.py`、`test_p1a_batch_operations_auth.py`、`test_p1a_publish_consistency.py`、`test_qa_r2_batch_publish_status.py`、`test_p1b_quota_usage.py`；另有 1 个既有测试因 fixture 用户不存在触发 FK violation。上述测试文件不属于本卡改动范围，未越界修改。

## 风险 / 未做项

- 未修改 `db_manager` 公共接口。
- 未修改 SQLite 分支。
- PG 全量剩余 36 个测试 fixture 的 SQLite 专用 SQL/数据准备问题需由测试 owner 另行适配；它们与本卡的 `ArgumentError` 参数绑定缺陷独立。
- Jina API 401 是本机实测环境缺少外部服务凭据的既有行为；`citation/track` 已验证不再因配额参数绑定返回 500。
- 临时测试账号与 PG 测试数据仅存在于本地专用测试库，凭据未写入 Git；文档中的密码、JWT、DSN 均未记录。
