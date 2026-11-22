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

---

## 五、补充：线上测试版已实际触发该缺陷（2026-11-22 13:33 后端启动日志）

线上 Docker 后端（真实 PostgreSQL）启动日志实测：

```
2026-11-22 13:33:22 - WARNING - [backend.main] quota 缓存启动重建失败（回退空缓存）: List argument must consist only of dictionaries
```

对应代码 `backend/main.py:243-252`：

```python
# PM 决策 32 选乙（AC-40）：启动重建 quota 缓存（memory/redis 通用）——
# 从 quota_usage 聚合月度累计回填缓存，进程重启不丢额度、不白拿满额。
...
startup_logger.warning("quota 缓存启动重建失败（回退空缓存）: %s", exc)
```

### 这意味着两个线上后果（不是理论推断，是实测日志）

1. **配额缓存回填失败** ⇒ 后端每次重启后 `quota_usage` 的月度累计**无法回填**到缓存，
   按该注释的语义即「进程重启不丢额度、不白拿满额」这一保证**失效**
   ⇒ 重启后存在**白拿满额**（配额被绕过）的风险。
2. **运行时读取配额同样抛 ArgumentError** ⇒ 带配额闸的端点返回 HTTP 500
   （`_get_db_usage` → `_db_query_rows` 是同一条调用链）。

### 对本卡修复的额外要求（基于以上实测）

- 修复后必须确认**启动日志中出现** `quota 缓存启动重建完成（回填 N 个 key）`，
  而不是 `回退空缓存`。请在报告中贴出该行日志原文与 N 的具体值；
  N 为 0 时必须说明原因（测试库确实没有 quota_usage 行 vs 修复失效）。
- 必须验证**重启后端容器**后配额缓存确实被回填（不能只在热状态下测）。
- 该缺陷影响面覆盖 §39.1 的 memory/redis 两条路径，回退空缓存时
  **不得静默**（现有实现已 warning，但需确认修复后不再触发）。

### 取数环境

- 线上测试版：`https://autograph.storyfactory.dpdns.org`（Cloudflare 隧道 → 本机 Docker）
- 容器：`autograph-test-backend`（`ENVIRONMENT=production`，真实 PG）
- 日志命令：
  `docker --context orbstack logs autograph-test-backend | grep 'quota 缓存'`
- 取数时刻：2026-11-22 13:33:22 CST
