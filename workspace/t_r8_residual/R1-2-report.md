# 后端交接 - R1-2 权威热搜榜短标题条目被质量校验误剔除（首位缺失 + rank 跳号）

## 改动摘要

- **根因**：`DataValidator._calculate_quality_score` 对「标题过短 / 内容过短」分别扣 0.3 / 0.2，而热搜词条本就短（「北京下雪」4 字、「故宫」2 字、「Lisa」4 字）。`min_quality_score=0.6` 下 `1.0 − 0.3 − 0.2 = 0.5 < 0.6` ⇒ **整条被剔除**。榜单第 1 名「北京下雪」被误杀 ⇒ 列表从 rank=2 起；且 `_fetch_from_hot_band` 已按 idx 预分配 rank，剔除部分条目后中途跳号（2,3,…12,14,15,17,…）。
- **修复**（榜单路径隔离，不动全局规则）：
  - `DataValidator.validate_batch` / `_calculate_quality_score` 新增 `is_trending_list` 开关：**榜单路径跳过「标题/内容过短」扣分**，其余质量项（URL 无效 / 排名异常 / 热度异常）保留。通用内容采集路径（默认 `False`）语义**完全不变**。
  - 新增 `DataTransformer.renumber_trending_ranks`：榜单返回前按最终顺序重编号，保证对外 `rank` 严格 **1..N 连续、唯一、单调递增**；平台原始 rank 降为 `metadata.platform_rank` 参考字段，与对外 `rank` 区分。
  - 三处适配器榜单分支（微博 / 知乎 / 抖音）传 `is_trending_list=True` 并在返回前重编号。
  - 抖音降级占位补 `metadata.is_fallback=True`（此前只标 `degraded`，`classify_outcome` 读不到 ⇒ 占位数据被误判为「成功」）。
- **方案选择理由**：验收单明确「权威榜单条目不应过质量阈值」与 `DataValidator` 的通用内容采集语义存在冲突时，**不得改全局规则**。故采用 `is_trending_list` 路径隔离而非调低全局 `min_quality_score` 或删扣分项——通用采集链路零影响，且榜单仍保留 URL/排名/热度质量校验。**无行为分歧，不阻塞**（三处适配器同一套规则、同一开关，无阈值冲突）。

## 涉及路径

- `backend/services/crawlers/data_transformer.py`（`validate_batch` / `_calculate_quality_score` 加开关；新增 `renumber_trending_ranks`）
- `backend/services/crawlers/weibo_adapter.py`（`_validate_and_transform` 榜单分支）
- `backend/services/crawlers/zhihu_adapter.py`（`_validate_and_transform` 榜单分支）
- `backend/services/crawlers/douyin_adapter.py`（`_validate_and_transform` 榜单分支 + `_fetch_degraded` 占位补 `is_fallback`）
- `backend/tests/unit/test_crawler_truth_r1_2.py`（新增 17 用例）

## API / 行为变化

- 对外 `rank`：从「可能首位缺失 + 中途跳号」变为**严格 1..N 连续唯一单调**（微博/知乎/抖音热榜路径）。
- 短标题条目（<5 字）**不再被榜单质量校验剔除**；通用内容采集路径行为不变。
- 新增/增强字段：`metadata.platform_rank`（平台原始 rank，参考字段）在三处榜单统一保留；抖音降级占位新增 `metadata.is_fallback=True` + `fallback_reason`。
- ⛔ 未回退项：每条仍带 `source` / `fetched_at`；顶层 `data_source` / `fetched_at` / `hot_value_semantics` 仍在（R1-1 契约）；降级占位仍打 `is_fallback=True` 且不计入「成功」。

## 修复前后 rank 序列对照

**输入 fixture**（真实 hot_band 响应片段，2026-12-06 实测口径，含短标题 + 平台 raw rank=5 重复）：

| 平台 raw rank | word | num |
|---|---|---|
| 0 | 北京下雪（4 字） | 1095701 |
| 1 | 尖叫之夜数据 | 798604 |
| 2 | 中国展示月壤全家福 | 626489 |
| 3 | 故宫（2 字） | 555201 |
| 4 | 你敢信这是AI生成的吗 | 439643 |
| 5 | Lisa（4 字） | 402317 |
| 5（重复） | 微博文化交流之夜全阵容 | 370125 |
| 7 | 马斯克表态支持华人的命也是命 | 376162 |

**修复前**（`is_trending_list` 概念不存在，短标题全扣分）：`北京下雪`/`故宫`/`Lisa` 因 score 0.5<0.6 被剔除 ⇒

```
rank=1 尖叫之夜数据          ← 官方第 1 名「北京下雪」缺失（首位缺失）
rank=2 中国展示月壤全家福
rank=3 你敢信这是AI生成的吗
rank=4 微博文化交流之夜全阵容
rank=6 马斯克表态支持华人的命也是命   ← 5 缺失（跳号）
```
线上实测序列（orchestrator 复现）：`2,3,…,12,14,15,17,…` —— 首位缺失 + 中途跳号。

**修复后**：

```
rank=1 北京下雪  platform_rank=0
rank=2 尖叫之夜数据  platform_rank=1
rank=3 中国展示月壤全家福  platform_rank=2
rank=4 故宫  platform_rank=3
rank=5 你敢信这是AI生成的吗  platform_rank=4
rank=6 Lisa  platform_rank=5
rank=7 微博文化交流之夜全阵容  platform_rank=5（平台自身重复，对外仍唯一）
rank=8 马斯克表态支持华人的命也是命  platform_rank=7
```
对外 `rank == [1..8]` 连续唯一单调；平台 raw rank 重复（两个 5）不影响对外唯一性。

**中途丢条仍连续**（去重丢弃场景）：榜单返回 6 条含重复 word「故宫」⇒ 去重丢 1 条 ⇒ 5 条，对外 `rank == [1,2,3,4,5]`（无跳号）。

## 变异验证（证明用例有鉴别力）

| 变异 | 操作 | 结果 |
|---|---|---|
| A：恢复「短标题即剔除」 | 微博 `_validate_and_transform` 把 `is_trending_list=True` 改回 `False` | **6 红**：`test_weibo_keeps_4char_title_beijing_snow` / `test_weibo_keeps_2char_title` / `test_weibo_keeps_4char_latin_title` / `test_weibo_rank_is_1_to_n` / `test_weibo_platform_rank_kept_as_reference_not_confused` / `test_weibo_platform_duplicate_raw_rank_still_unique_output` |
| B：去掉重编号逻辑 | `renumber_trending_ranks` 的 `it["rank"] = new_rank` 改为 `pass` | **2 红**：`test_renumber_closes_gap_when_entry_dropped_mid_list`（去重丢条后 rank 跳号 `[3,7]`≠`[1,2]`）、`test_renumber_helper_fills_platform_rank_reference` |

两处变异均还原后复跑：R1-1 + R1-2 共 **29 passed 全绿**。

## 全量回归（干净 detached worktree）

模板执行：`git worktree add --detach .worktrees/verify-r12 develop` → cherry-pick `20b2178f` → `env -u PYTHONPATH .../venv/bin/python -m pytest -q`。

| 版本 | 结果 |
|---|---|
| **修复版**（含 R1-2） | **1678 passed / 9 failed** / 16 skipped / 2 xfailed |
| **基线**（revert R1-2 后） | **1661 passed / 9 failed**（同一批） |

- 修复版 = 基线 1661 + **新增 17 用例** = 1678，`9 failed` **两版完全一致**（`diff` 比对零差异），全部是既有 `tests/integration/test_pgwrite_*` 环境问题（PG 验证凭据缺失），**非本次改动引入**。
- 临时 worktree `verify-r12` 已清理。

## 如何验证

- [x] 单跑新用例：`backend` 目录 `python -m pytest tests/unit/test_crawler_truth_r1_2.py -q` ⇒ **17 passed**
- [x] R1-1 契约不回退：`tests/unit/test_crawler_truth_r1_1.py` 仍全绿（29 passed 含 R1-2）
- [x] 短标题条目保留：「北京下雪」(4 字) / 「故宫」(2 字) / 「Lisa」(4 字) 用真实 hot_band 片段 fixture 端到端断言在结果内
- [x] `rank` 严格 1..N 连续唯一单调，无缺号无跳号（含去重丢条 / 平台 raw rank 重复场景）
- [x] `platform_rank` 作参考字段保留、与对外 `rank` 区分
- [x] 知乎热榜同规则生效；抖音降级占位补 `is_fallback=True`
- [x] 降级兜底语义不回退：占位打 `is_fallback=True`、`classify_outcome=OUTCOME_FALLBACK`、不计入成功
- [x] R1-1 契约不回退：`source` / `fetched_at` / `hot_value_semantics` / 顶层 `data_source` 均在
- [x] 变异验证：改回「短标题即剔除」/ 去掉重编号 ⇒ 对应用例变红
- [x] 全量回归在干净 detached worktree 跑（未在主仓直跑，未改 conftest 守卫）

## 风险 / 未做项

- 抖音 `_fetch_degraded` 占位补 `is_fallback=True` 会让 `classify_outcome` 把抖音降级从「成功」改判为「fallback」——这是**修正误判**（占位本就不是真实数据），符合验收单「降级不得当榜单数据」。若下游有依赖抖音降级被算作成功的统计口径，需一并知悉。
- 本卡按验收单**不需要**部署线上（由 orchestrator 统一合并部署）；本次仅代码 + 测试 + 报告。
- 未改 `data_transformer.py` 的全局质量规则（按验收单走榜单路径隔离），非榜单采集链路零影响。

## 提交

- 分支 `wt/t_5d1ad31d`，commit `20b2178f`：`fix(crawler): 权威热搜榜短标题条目不被质量校验剔除，榜单 rank 严格 1..N 连续唯一单调（R1-2）`
