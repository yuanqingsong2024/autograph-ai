# P0-4 · 执行日 tip 重跑统一冒烟（编排者摘要）

- **任务**：t_1b42e17e（P0-4）
- **执行日**：2026-12-09（19:32–20:00 CST）
- **被测 commit**：`f77ef7aa43076e7d087700bb5264f8a09f48d6b1`（本机 develop tip，12 张实现卡全部合入）
- **执行人**：qa

## 1. 测的 tip

| 项 | 值 |
|---|---|
| 实测 tip SHA | `f77ef7aa` |
| 本机 develop tip | `f77ef7aa`（领先 origin/develop `2e0671e6`） |
| 是否已推 origin/develop | **未推**（本卡不要求） |
| 基线变迁 | 卡初稿基线 `c264fbb8` → 编排者提示后 `git fetch` 重切 `f77ef7aa`（过程短暂在 `79b3c037` 跑过一轮，最终以 `f77ef7aa` 重跑为准） |
| 本分支改动 | 仅 docs：`smoke-checklist.md`（S4/S6 状态 + 新增 S21–S26）+ 报告；**backend 零改动、未改功能代码、未新增第二套脚手架** |

## 2. 结论表

| 段 | 结果 |
|---|---|
| `scripts/smoke.sh`（复用，未新建） | **RC=0 全部通过**（后端 ✓ / typecheck ✓ / vitest ✓ / E2E 跳过） |
| 后端 pytest `-m smoke` | **55 passed**（上周 19 → 本周 55） |
| 后端 pytest 全量 | 1808 passed / 16 skipped / 2 xfailed / **9 failed（基线既有 PG 集成）** |
| 前端 vitest 全量 | **701 passed / 3 skipped / 0 failed**（68 files） |
| 前端 typecheck | **0 errors**，RC=0（上周 19 → 本周 0） |
| 冒烟矩阵 | ✅ 通过 19 / ⚠️ 部分 2（S4/S6 端到端被配额阻塞）/ 🚧 阻塞 7 / ❌ 失败 0 |

## 3. 补测 6 项（全部有结论）

| # | 项 | 结论 | 关键证据 |
|---|---|---|---|
| S21 | GEO 审计四块有值 | ✅ | 契约单测 + proxy 标注 spec 全绿；页面四块字段 + 证据页 URL 可点击 |
| S22 | fanout | ✅ | `keywordsFanout.spec.ts` 10 用例；实测未配模型 → 503 `SERVICE_UNAVAILABLE` 不静默不写兜底 |
| S23 | N7 冻结门槛 | ✅ | 后端 409 `GEO_QUESTION_SET_NOT_FROZEN`（19 passed）；前端下拉置灰 + 专项 13 passed |
| S24 | `/reset-password` | ✅ | 浏览器实测可打开、testid 命中、缺 token 有明确提示 |
| S25 | `/data-collection` 不误报 | ✅ | 浏览器实测可打开、空态正常、全页无「格式异常」字样 |
| S26 | Dashboard 无 mock 且数字一致 | ✅ | spec 全绿；无 mock 文件；四处均为 0、无 `[object Promise]` |

## 4. 上周基线既有失败 · 重新实跑定性（未照抄）

| 上周（11-01） | 本轮（12-09） |
|---|---|
| quota refund 4 failed | **4 passed**（已修复） |
| 前端 jsdom PDF failed | **消失**（全量 0 failed） |
| typecheck 19 errors | **0 errors** |

**本轮基线既有 9 failed**：全在 `test_pgwrite_execute_query_commit.py`(3) + `test_pgwrite_retain_tz.py`(6)，文件 docstring 明写「必须在 PG 测试库运行」，当前 `db_type='sqlite'` → 前置不满足的设计性判红。与编排者在 `c264fbb8` 复跑同样 9 failed 一致，**非本轮引入**。
⛔ 未能升级为「PG 实跑全绿」：5434 有 PG 但无 `AG_TEST_DATABASE_URL` 凭据（红线不硬猜），已如实落盘。

## 5. 阻塞项（均写明原因，未标假通过）

- **S4/S6 端到端真实审计**：免费档 `website_audit` 配额 `QUOTA_EXCEEDED` 1/1 已用完 → 端到端评分取证阻塞（配额闸正常生效的旁证，非 bug）。
- **S2/S2b/S5/S12 真实 AI 评分**：backend 未配置 AI Key。
- **S7b Brief 全流程 / S14 Billing**：需登录态全流程 / 真实 Stripe。
- **S18 Realtime**：`snapshot_polling` 断言已从代码移除，无测试可执行。
- **PG 集成 9 用例**：无测试库凭据。

## 6. CI 状态（单独，未绕过）

实查 `gh run list`：定时 Performance Monitoring 自 **2026-12-01 起 success**；最近一次 **push 触发 CI 仍是 2026-11-29 failure**（且 11-25/11-23 同 failure）。⚠️ 不能据此判定账单已恢复；**本地全绿 ≠ CI 通过**，未做任何绕过改动。

## 7. 红线遵守

- ✅ 未合 main、未推 release、未改生产、未推 origin/develop
- ✅ 未新增 `scripts/smoke*.sh`（只复用 `scripts/smoke.sh`）
- ✅ 未写假通过（阻塞项全部如实标注）
- ✅ 未把本地通过写成 CI 通过
- ✅ 临时测试凭据（一次性注册账号 `qa_smoke_tmp`）测试后已删除

## 8. 交付物

- 报告本体：`docs/testing/smoke-runs/2026-12-09.md`（已提交仓库）
- 清单更新：`docs/testing/smoke-checklist.md`（S4/S6 标注本轮结果 + 新增 S21–S26 补测项）
