# 编排方实测基线 · 三卡组合真实 PostgreSQL 全量（2026-11-22 19:20）

> 取数时刻：2026-11-22 19:20–19:22 CST
> 验证 worktree：`.worktrees/verify-dialect`（detached HEAD `6ed3dd7c`）
> 命令：`env -u PYTHONPATH PYTHONPATH= AG_TEST_DATABASE_URL=postgresql://[REDACTED]@127.0.0.1:55432/agtest pytest tests -q --tb=line -p no:randomly`

## 结果

```
13 failed, 1474 passed, 8 skipped, 2 xfailed, 55 warnings in 92.29s (0:01:32)
```

## 演进曲线（同口径、真实 PG）

| 时刻 | commit | 结果 | 备注 |
|---|---|---|---|
| 2026-11-22 17:37 | `329d1389`（修复前基线） | `115 failed, 1351 passed` | 根因 `quota_engine.py:54` |
| 2026-11-22 18:03 | quota+collector 组合 | `16 failed, 1470 passed` | collector 新增 3 条 PG 用例红 |
| 2026-11-22 18:30 | +dialect 当时进度 | `15 failed, 1471 passed` | dialect 方向偏，未覆盖剩余文件 |
| 2026-11-22 19:20 | `6ed3dd7c`（dialect 提交） | **`13 failed, 1474 passed`** | publish_consistency 2 条已绿 |

⇒ 115 → 13，**累计消除 102 条失败**。

## `6ed3dd7c` 的独立核验结论

| 核验项 | 结果 |
|---|---|
| 只改测试文件、业务代码零改动 | ✔ `git show --name-only` 仅 6 个 `backend/tests/**` |
| Inspector 惰性物化形态正确 | ✔ `insp.get_table_names()` 在 try 块内立即调用并物化；DROP 在 finally |
| `test_p1a_publish_consistency.py` 2 条变绿 | ✔ 已从失败清单消失 |

## 剩余 13 条归类

### A. dialect 卡范围内、尚未覆盖（10 条）

| 文件 | 条数 | 用例 |
|---|---|---|
| `test_p1a_resource_quota.py` | 6 | `TestSeatQuota::test_seat_agency_eleventh_allowed`、`test_seat_agency_twelfth_rejected`、`test_seat_free_max_zero_owner_only_allowed`、`test_seat_free_two_members_rejected`、`test_seat_concurrency_second_rejected`、`TestPublishQuota::test_publish_at_limit_rejects_next` |
| `test_p1a_batch_operations_auth.py` | 2 | `test_delete_own_record_releases_monthly_quota`、`test_delete_other_record_does_not_change_quota` |
| `test_qa_r4_sql_portability.py` | 1 | `test_tag_relation_insert_is_idempotent` |
| `test_keyword_domain_preexisting_bugs.py` | 1 | `test_geo_score_text_error_path_refunds_quota_exactly_once` |

已把完整清单回帖给 dialect 卡（2026-11-22 19:26），并要求**先定位真实根因**，
不得假设都是方言问题；若是业务缺陷须停止并写阻塞说明。

### B. 不属于 dialect 卡（3 条）

`tests/unit/test_temp_result_repository_tz.py`：
`test_past_expiry_consistent_across_representations`、
`test_create_writes_aware_utc_expiry_and_session_not_expired`、
`test_legacy_naive_compare_breaks_aware_row`

= collector 卡（`t_8aabf6b7`）新增用例在 PG 下的自洽性问题，
已归档 `workspace/t_08eac8c5/collect-tz-regression-findings.md`，
**由独立回归卡正式判定**（用例缺陷 vs 实现缺陷），已在回帖中明确要求 dialect 卡勿动。

## 过程记录：worker 模型端故障与处置

| 时刻 | 事件 |
|---|---|
| 15:12–18:57 | dialect 卡由 `glm-kimi` provider（kimi-k3.1-pro）执行，3h45m 内长时间空转；日志多次 `APIConnectionError` / `502 Upstream request failed` |
| 18:35 | 编排方完成根因定位并 steer + 写入卡 body |
| 18:58 | 编排方 `set-model` → `cc-unlimited:claude-opus-5-5`，`reclaim` 后重新 dispatch；worktree 6 个文件改动**完整保留** |
| 18:59 起 | 新 worker 正常推进：19:09 落 patch、19:14 提交 `6ed3dd7c` |

**教训**：Kanban worker 卡在模型端故障时，`set-model` + `reclaim` + 重新 dispatch
是保留工作区成果、绕过 provider 故障的有效手段（worktree 不删 ⇒ 未提交改动不丢）。
