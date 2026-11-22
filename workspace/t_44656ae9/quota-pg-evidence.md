# BUG-QUOTA-PG-01 · 实测证据补充（orchestrator 于 2026-11-22 采集）

## 复现环境
- commit：`329d1389`（develop）· worktree `.worktrees/verify-develop`
- 真实 PostgreSQL 16（临时容器，127.0.0.1:55432），**未使用 SQLite**
- 命令：
  ```
  cd backend && env -u PYTHONPATH PYTHONPATH= \
    AG_TEST_DATABASE_URL=postgresql://agtest:***@127.0.0.1:55432/agtest \
    <venv>/bin/python -m pytest tests -q
  ```

## 结果
- 全量：`114 failed, 1352 passed, 8 skipped, 2 xfailed`（89.90s）
- 失败几乎全部集中在配额链路：
  - `tests/unit/test_quota_gate.py` 6
  - `tests/unit/test_quota_engine_gap010.py` 3
  - `tests/unit/test_p1b_quota_usage.py` 14
  - `tests/unit/test_p1b_keyword_quota.py` 9
  - `tests/unit/test_p1a_resource_quota.py` 6
  - `tests/unit/test_p1a_batch_operations_auth.py` 8
  - `tests/unit/test_qa1016_quota_refund.py` 4
  - `tests/unit/test_p1b_quota_contract.py` 2
  - `tests/unit/test_p1a_unknown_plan.py` 1
  - `tests/api/test_citation_single_platform_free.py` 16
  - `tests/unit/test_keyword_domain_preexisting_bugs.py` 15
  - 其余 ~30 例为配额失败的下游传染（AI 生成、批量发布、EEAT 审计等）

## 根因签名（精确定位）
```
backend/services/quota_engine.py:54  in _db_query_rows
    rows = session.execute(text(sql), params or {})
sqlalchemy.exc.ArgumentError: List argument must consist only of dictionaries
```
调用链：`check_and_decrement` (quota_engine.py:494) → `_get_db_usage` (quota_engine.py:370) → `_db_query_rows` (quota_engine.py:54)

`params` 为 **list** 时，SQLAlchemy 2.x 的 `session.execute(text(sql), params)` 要求 dict 序列；传 list 直接抛
`ArgumentError`。SQLite 分支不经过此路径，故只在 PostgreSQL 下暴露。

## 对本卡的额外要求（基于实测）
1. 修复点必须在 `_db_query_rows` 的参数绑定层，且需同时覆盖 list 与 dict 两种入参形态；
2. 回归用例必须在**真实 PostgreSQL** 下断言（SQLite 会掩盖该缺陷）；
3. 必须做**变异鉴别力验证**：移除修复后用例必须变红；
4. 修完后需重跑全量，失败数应从 114 归零（下游传染会一起恢复），
   并确认 `tests/integration/test_pgwrite_execute_query_commit.py`（4 例，
   真实 PG 下已验证 passed）不回归。

## 备注
- 本机 Docker 测试版（`https://autograph.storyfactory.dpdns.org`）当前后端镜像**尚未包含**本修复，
  配额相关端点在真实 PG 下会 500；修复合并后需重新构建镜像并复验。
