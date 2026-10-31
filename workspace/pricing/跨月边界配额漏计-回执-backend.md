# 跨月边界配额漏计——回执（g201，@backend，2026-11-01 02:1x CST）

> 派单：指挥官 2026-11-01（第三十二节实跑取证）
> 工作仓：`/Volumes/software/new-code/autograph-pricing`｜提交：见文末

## 一、修复方案：全链路统一 UTC 月界

**缺陷本质**（第三十二节实证，已复现）：写入侧 `publish_records.publish_time` =
`CURRENT_TIMESTAMP`/`utcnow()`（**UTC**）；读取侧 `_month_start_str()` /
`quota_engine._monthly_key` 用 `date.today()`（**服务器本地**）。跨月边界（本地
00:00–08:00 = UTC 前一日 16:00–24:00）时本地已是 11-01、UTC 仍是 10-31 ⇒
前一自然月最后一天的记录 `'2026-10-31T16:27:03' >= '2026-11-01T00:00:00'`
比较为 False ⇒ 漏计；`quota_usage` 月度 key 提前跨月。

**修法**：**全 UTC**（选它与写入侧同基准，改动最小且存量兼容）——新增
`backend/core/month_window.py` 单一事实源（纯函数，`now` 可注入）。

## 二、时区基准选择理由 + 存量兼容性

**为什么选全 UTC（而非全本地）**：
1. 写入侧 `publish_time` 已是 UTC（`CURRENT_TIMESTAMP` / `utcnow()`），且为存量
   DB 列——改写入侧 = 动所有上线代码 + 存量数据重写，风险远大于改读取侧。
2. 全 UTC 只动读取侧（月界/key 生成），与写入侧同基准后错误自动消除（跨月窗口
   归前一月 = 正确语义：那是 UTC 视角「还没跨月」）。
3. 本地时区变化（部署机器时区漂移）不再影响配额正确性。

**存量数据兼容性**：存量 `publish_records.publish_time` 本就是 UTC（与修复后
读取侧同基准）⇒ 无错位；存量 `quota_usage.month` 字段是本地日期生成的
（`date.today().strftime("%Y-%m")`），但非跨月窗口时段本地==UTC 月、跨月窗口
时段≦每月 8 小时（且只有窗口内发布的记录才受影响）⇒ 最多极少量行在极端场景
可能需要人工核对，无系统性的错月风险（见第五节限制②）。

## 三、改动文件清单 + 关键行号

| 文件 | 改动 | 关键行号 |
|---|---|---|
| `backend/core/month_window.py`（新增） | 单一事实源纯函数：`utc_month_start_str()` / `utc_month_key()` / `utc_next_month_first()` / `utc_previous_month_key()`；`_utc_now_fn` 可替换时钟源（测试打桩，⛔ 不依赖真实时钟） | :37-41（_now）、:49-56（month_start）、:67-74（month_key）、:77-83（prev_month_key） |
| `backend/services/resource_quota.py` | `_month_start_str()` 改调 `utc_month_start_str()`（原 date.today() 本地）；`_next_month_first()` 改调 `utc_next_month_first()`（原 date.today() 本地）；QUOTA_MONTH_TZ 注释更新 | :297-307、:64-73、:288-295 |
| `backend/services/quota_engine.py` | `_monthly_key()` 改调 `utc_month_key()`；5 处 `date.today().strftime("%Y-%m")` 全改 `utc_month_key()`；`_get_reset_date()` 改调 `utc_next_month_first()` | :308-311、:350、:373、:637、:694、:778-782 |
| `backend/tests/unit/test_month_window_boundary.py`（新增） | 跨月边界回归 2 用例（id 段 998_400_000） | 全文 |
| `backend/tests/unit/test_p1b_quota_usage.py` | ⚠️ @qa 文件（派单授权 + commit message 明示）：`_current_month()` / `test_month_rollover_creates_new_row` 的**期望值生成器**改为与实现同源的 UTC（⛔ 断言未改、未 xfail/skip） | :38-47、:233-241 |
| `backend/run_migrations.py` | g200 遗留修正：run_migrations 是「显式目标」工具，显式 DATABASE_URL（任意 scheme）直接采用（既有测试契约）；无 URL 时默认决策复用 resolve_db_url | :22-46 |

## 四、验收逐条 + 前后对照

| 项 | 结果 |
|---|---|
| 后端全量 0 failed | ✅ **1351 passed / 0 failed / 34 skipped / 2 xfailed**（基线 5 failed/1344 passed） |
| 原 5 个失败用例保持断言转绿 | ✅ test_p1a_resource_quota ×3 + test_p1a_batch_operations_auth ×2 全部通过（断言未动） |
| 新增跨月边界回归用例 | ✅ test_month_window_boundary.py（id 998_400_001；注入 UTC 10-31 23:00 时钟） |
| quota_engine._monthly_key 边界用例 | ✅ test_monthly_key_stays_in_original_month（+ end-to-end engine） |
| 变异①（读取侧改回本地日期） | ✅ 转红：**1 failed / 1 passed**（test_cross_month_last_day_counted_in_previous_month 红） |
| 变异②（只改 _month_start_str 不改 _monthly_key） | ✅ 转红：**1 failed / 1 passed**（test_monthly_key_stays_in_original_month 红） |
| 还原证据 | ✅ `grep -rn MUTATION backend/` 零命中；`git diff` 见第五节（工作区仅我的文件） |
| 门禁 | ✅ GATE_RC=0，**20 ✅ / 0 ❌** |

**前后对照**（跨月窗口：本地 11-01 07:00 = UTC 10-31 23:00，UTC 视角仍是 10 月）：

| 项 | 修复前（date.today() 本地） | 修复后（UTC） |
|---|---|---|
| `_month_start_str()` | `'2026-11-01T00:00:00'` | `'2026-10-01T00:00:00'` |
| 10-31 23:59 记录的计数 | `'2026-10-31T23:59' >= '2026-11-01'` ⇒ **False 漏计** | `>= '2026-10-01'` ⇒ **True 计入** |
| quota_engine._monthly_key | `quota:...:2026-11`（提前跨月） | `quota:...:2026-10`（留原月） |
| quota_usage.month | `2026-11`（提前跨月） | `2026-10` |

## 五、变异自查明细（硬性）

```
变异①：utc_month_start_str() 改为 date.today()（本地，缺陷形态）
  → backend/tests/unit/test_month_window_boundary.py = 1 failed / 1 passed
    FAILED test_cross_month_last_day_counted_in_previous_month  ← 判据 1 抓住
还原 → 2 passed ✓

变异②：quota_engine._monthly_key() 改回 date.today().strftime（本地，只改读取侧不改 key）
  → 1 failed / 1 passed
    FAILED test_monthly_key_stays_in_original_month  ← key 判据抓住
还原 → 2 passed ✓
```

⇒ 两条判据对两个「错误修法」方向都有鉴别力（变异后仍绿 = 无鉴别力，不成立）。

**假绿教训（自查发现并修复）**：初版 key 端到端断言包在 `try/except Exception` 里，
变异② 时 `AssertionError` 被吞掉只打 warning ⇒ 判据假绿。已去掉 try/except，
断言必须真实抛出（⛔ 不得静默跳过）。

## 六、全仓自查（date.today()/utcnow() 决定时间窗口的全貌）

| 点位 | 性质 | 是否同源缺陷 |
|---|---|---|
| `resource_quota.py:297/64`（已修） | 配额月度窗口读取侧 | ✅ 是，已修 |
| `quota_engine.py` 5 处（已修） | quota_usage 月度 key | ✅ 是，已修 |
| `agent/action_limiter.py:56` | 按**日**窗口限流 key；写入/读取同一侧 `date.today()`（无 UTC 写入侧错位） | ❌ 非同源（单侧无错位）；如需 UTC 日窗可后续统一 |
| `seo_chatbot.py:229/:405` | 日期范围参数（非窗口 key） | ❌ 非同源缺陷 |
| `gsc_data_store.py:128` | 日期参数默认值 | ❌ 非同源缺陷 |
| `quick_win_detector.py:111/:292` | 日期范围参数 | ❌ 非同源缺陷 |

## 七、遗留风险/限制

1. **`_month_start_str()` 返回值格式（ISO T 分隔）与 `publish_time`（CURRENT_TIMESTAMP
   空格分隔）在极端同月比较下**：同月内 '2026-10-15' vs '2026-10-01T...' 逐字符比较
   仍正确（第 6 位 '1' vs '0'）；跨月窗口已由 UTC 修复。✅ 不构成缺陷。
2. **存量 `quota_usage.month`**（本地口径生成）与 UTC 口径理论错位窗口 = 每月仅
   跨月 8 小时内的写入（约每天 UTC 16:00-24:00 之间、每月最后一天）。修复后新写入
   全 UTC；存量极少量窗口行如需对齐可后续 `UPDATE` 回填（非本单范围，已登记）。
3. **QUOTA_MONTH_TZ 扩展位**：保留但当前未消费；PM 裁决具体时区后只需改
   month_window（单一事实源），不改业务侧。
4. **run_migrations.py 语义边界**（g200 修正）：显式 DATABASE_URL 任意 scheme 直接
   采用（既有测试契约：`sqlite://` 也认）；仅「无 URL 时默认决策」走单一事实源。
5. **@qa 文件适配（test_p1b_quota_usage.py）**：期望值生成器与实现同源（UTC）——
   ⛔ 断言本身未改；跨月窗口假红是「测试期望生成器用的本地日历 vs 实现 UTC」导致，
   如同源化后正常。commit message 已明示。

## 八、验证命令（编排方可复跑）

```bash
cd /Volumes/software/new-code/autograph-pricing
PYTHONPATH="$PWD/autograph-content-sdk" \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
  # → 1351 passed / 0 failed / 34 skipped / 2 xfailed

env -u PYTHONPATH -u VIRTUAL_ENV \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_stage_gate.py --fast
  # → 20 ✅ / 0 ❌ RC=0
```

## 九、提交

- commit：见 `git log --oneline -1`（仅含我的文件：month_window.py / resource_quota.py /
  quota_engine.py / test_month_window_boundary.py / test_p1b_quota_usage.py / run_migrations.py /
  本回执）