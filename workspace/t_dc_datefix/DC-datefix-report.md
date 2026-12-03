# DC · dashboardConsistency 趋势用例日期硬编码漂移 — 修复报告

- 任务：`t_8cfb392d`
- 分支：`fix/ag-dc-date-drift`
- 工作区：`/Volumes/software/new-code/autograph.ai/.worktrees/t_dc_datefix`
- 起始 commit：`3975f5c1827102d9e924d6b8d11ea428849433f3`
- 结论：**已修复，全量 vitest 由 `1 failed | 564 passed | 3 skipped` 变为 `0 failed | 565 passed | 3 skipped`；`vue-tsc --noEmit` 通过；未改动任何生产代码。**

---

## 1. 根因（复现确认）

`DashboardStatsService.getSnapshot({ period: "7d" })` 的趋势窗口由 `buildTrend` → `utcDateKeys(7, now)` 生成，
是**相对运行当天**回溯 7 个 UTC 日历日：`今天-6 … 今天`（键为 `YYYY-MM-DD`，按 UTC 切日）。
而 `stubAccountWithData()` 的造数时间戳写死为 `2026-11-27 02:00:00`（"今天"）与 `2026-11-26 02:00:00`（"昨天"），
断言也写死 `expect(trend.dates).toContain("2026-11-27" / "2026-11-26")`。

运行当天为 2026-12-03 时，窗口为 `2026-11-27 … 2026-12-03`：
- `2026-11-27` 恰在窗口首日 ⇒ 通过；
- `2026-11-26` 已落在窗口**之外** ⇒ `trend.dates` 不含该日 ⇒ 断言失败。

复现证据（修复前，本 worktree 原样运行）：

```
FAIL src/test/dashboardConsistency.spec.ts > W3 · 有数据时四处取自同一数据源 > 趋势按日聚合来自真实记录，且与列表 total 同口径
AssertionError: expected [ '2026-11-27', '2026-11-28', …(5) ] to include '2026-11-26'
 ❯ src/test/dashboardConsistency.spec.ts:329:25
 Test Files  1 failed (1)
      Tests  1 failed | 13 passed (14)
```

该用例是**测试自身的时间耦合缺陷**，不是产品逻辑缺陷：窗口逻辑（按当前日期回溯）本身正确，
错的是造数/断言绑定了会过期的绝对日期 —— 表现为「随日历推移必然转红」的时间炸弹。

### 加固证据：完整旧实现今天也无法通过
为验证「这不是断言写错而实现正确」，把造数与断言**同时**还原成旧写死实现后重跑：

```
Tests  1 failed | 13 passed (14)
```

即：连完整旧实现也无法在今天跑绿（`2026-11-26` 今天已在窗口外）。说明该用例的红色**只由日期漂移驱动**，
与聚合逻辑好坏无关 —— 这正是必须修掉「日期漂移」而不能只调断言的原因。

---

## 2. 修改文件

仅改 1 个测试文件，**零生产代码改动**：

```
frontend/src/test/dashboardConsistency.spec.ts | 52 ++++++++++++++--------
1 file changed, 36 insertions(+), 16 deletions(-)
```

`git status` 仅此一项 `M`；`frontend/src/services/dashboard-stats-service.js` 与 `useDataCollection.ts` 均无改动，
`package-lock.json` 无改动。

### 2.1 新增推导辅助（UTC 口径，与服务切日一致）

服务的两个时间口径都是 **UTC**：`utcDateKeys` 用 `toISOString().slice(0,10)` 切日，
`utcDayStart` 用 UTC 零点拼 `start_date`。因此造数必须以 UTC 推导，否则 CST（UTC+8）下会跨日错桶。

```ts
/** 按 UTC 取日历日（与服务的桶口径一致：utcDateKeys / utcDayStart 都按 UTC 切日） */
function utcDate(offsetDays: number = 0) {
  const now = new Date();
  return new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + offsetDays));
}

/** 后端统一格式 `YYYY-MM-DD HH:mm:ss`（UTC naive），与服务 toDate 的解析口径一致 */
function utcTimestamp(offsetDays: number, hhmmss: string) {
  const y = utcDate(offsetDays).getUTCFullYear();
  const m = String(utcDate(offsetDays).getUTCMonth() + 1).padStart(2, "0");
  const d = String(utcDate(offsetDays).getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d} ${hhmmss}`;
}

const TODAY = utcTimestamp(0, "02:00:00");
const YESTERDAY = utcTimestamp(-1, "02:00:00");
```

**为什么用「日历日 + 固定时分」而不是 `now - 24h`**：`now - 24h` 在 UTC 零点附近会落到前一天，
导致同一记录跨桶重复计数或错桶；固定时分（02:00/03:00/04:00…UTC）恒落在对应日桶内，**不跨日**。

### 2.2 造数改相对当天

| 数据 | 修复前（写死） | 修复后 |
|---|---|---|
| 采集「今天」 | `2026-11-27 02:00:00` | `TODAY` |
| 采集「昨天」 | `2026-11-26 02:00:00` | `YESTERDAY` |
| 生成「今天 / 昨天」 | `2026-11-27 03:00:00` / `2026-11-26 03:00:00` | `TODAY` / `YESTERDAY` |
| 发布 3 条（微博） | `2026-11-27 04/05/06:00:00` | `utcTimestamp(0, "04:00:00"/"05:00:00"/"06:00:00")` |
| 发布 1 条（微信） | `2026-11-26 04:00:00` | `utcTimestamp(-1, "04:00:00")` |

### 2.3 断言改基于推导日期

```ts
const todayKey = trend.dates[trend.dates.length - 1];
const yesterdayKey = trend.dates[trend.dates.length - 2];
expect(todayKey).toBe(utcDate(0).toISOString().slice(0, 10));
expect(yesterdayKey).toBe(utcDate(-1).toISOString().slice(0, 10));
const idxToday = trend.dates.indexOf(todayKey);
const idxYesterday = trend.dates.indexOf(yesterdayKey);
expect(trend.publishing[idxToday]).toBe(3);
expect(trend.publishing[idxYesterday]).toBe(1);
```

同时把另外两处 `ChartsSection` 渲染夹具里的绝对日期一并推导化（同属「不得残留写死绝对日期」，
且沿用组件「`YYYY-MM-DD → M/D`」真实格式化口径断言 X 轴）：

```ts
dates: [utcDate(0).toISOString().slice(0, 10)]                 // 平台饼图夹具
// 趋势图夹具：昨天 → 今天，X 轴期望由 mmdd() 推导
expect(option.xAxis.data).toEqual([mmdd(yesterdayKey), mmdd(todayKey)]);
```

修改后全文件**已无任何硬编码绝对日期**（`grep -E "20[0-9]{2}-[0-9]{2}-[0-9]{2}"` 无输出）。

---

## 3. 测试输出（修复前后）

| 范围 | 修复前 | 修复后 |
|---|---|---|
| `npx vitest run src/test/dashboardConsistency.spec.ts` | `1 failed \| 13 passed (14)` | **`14 passed (14)`** |
| `npx vitest run`（全量） | `1 failed \| 564 passed \| 3 skipped` | **`565 passed \| 3 skipped (568)`**，`Test Files 50 passed` |
| `npx vue-tsc --noEmit` | — | **exit 0，无输出** |

复跑命令（Node 22，`/Users/yuanqingsong/.local/bin` 下的 v22.23.1；清 `.vite` 缓存避免 dist/转换滞后）：

```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"
cd frontend
rm -rf node_modules/.vite
npx vitest run
npx vue-tsc --noEmit
```

---

## 4. 鉴别力验证（变异防线，不能因修日期而变哑）

对**修复后**的用例做两次反向变异，确认仍能抓住原设计的两类回归（且红线落在聚合/口径断言上，而非日期漂移）：

### 变异 #1 —「平台分布读错数据源」
把 `dashboard-stats-service.js` 的 `activePlatforms: platformDistribution.length` 改成 `activePlatforms: 0`
（模拟读 `/configs/overview` 的 enabled 而非真实发布平台）：

```
Tests  1 failed | 13 passed (14)
  356|     expect(stats.activePlatforms).toBe(2);   ← 红线正是平台口径断言
```

### 变异 #2 —「趋势聚合与列表 total 不同口径」
把按日累加改成「每桶只记首次命中」（同桶后续记录丢失，聚合脱钩 total）：

```
Tests  1 failed | 13 passed (14)
  352|     expect(trend.publishing[idxToday]).toBe(3);   ← 红线正是按日聚合断言
  354|     expect(trend.totals.publishing).toBe(4);      ← 以及 totals 与列表 total 同口径断言
```

两次变异均在预期断言处转红，验证完毕后 `dashboard-stats-service.js` 已按备份字节级还原：

```
diff -q frontend/src/services/dashboard-stats-service.js /tmp/dc_service_orig.js
SERVICE BYTE-IDENTICAL ✓
```

### 日期无关性（真实用例，非复刻脚本）
用 `vi.setSystemTime` 把系统时钟分别固定到 4 个差异极大的时点，跑**真实用例**（`-t` 隔离）：

| 伪造当天（UTC） | 结果 |
|---|---|
| `2026-12-03T05:00:00Z` | 1 passed |
| `2026-12-15T00:00:20Z`（UTC 零点后 20 秒） | 1 passed |
| `2027-06-01T23:59:00Z`（跨年 + 一天最后一分钟） | 1 passed |
| `2028-02-29T03:00:00Z`（闰日） | 1 passed |

再以复刻脚本（逐函数照抄服务逻辑）覆盖 UTC 零点边界、月末跨月、年末、闰日、CST 早间共 6 种场景，
「发布(今/昨)=3/1、采集桶命中=true/true」全部 PASS ⇒ 造数与断言在不同时钟下恒定成立。

---

## 5. 与验收标准对照

| 验收项 | 状态 | 证据 |
|---|---|---|
| 造数改为相对当天（`new Date()` 推导，`YYYY-MM-DD HH:mm:ss`） | ✅ | §2.1/§2.2，UTC 推导 |
| 断言基于推导日期变量，不写死 11-26/11-27 | ✅ | §2.3；全文件 grep 绝对日期无输出 |
| 单文件 vitest 全绿 | ✅ | 14 passed |
| 鉴别力保持（平台分布 / 聚合口径两类回归可抓） | ✅ | 变异 #1/#2 均转红于预期断言 |
| 全量 vitest 全绿 | ✅ | 565 passed \| 3 skipped，0 failed |
| `vue-tsc --noEmit` 通过 | ✅ | exit 0 |
| 不改生产代码 | ✅ | 仅 1 个测试文件 `M`；service 字节级一致 |
| 不碰 `useDataCollection.ts` / `package-lock.json` | ✅ | `git status` 无此二者 |

---

## 6. 给下游（QA）的指引

1. **复跑命令**（务必 Node 22 且清 `.vite` 缓存，否则可能读到旧转换产物）：
   ```bash
   export PATH="/Users/yuanqingsong/.local/bin:$PATH"
   cd /Volumes/software/new-code/autograph.ai/.worktrees/t_dc_datefix/frontend
   rm -rf node_modules/.vite
   npx vitest run src/test/dashboardConsistency.spec.ts   # 期望 14 passed
   npx vitest run                                        # 期望 565 passed | 3 skipped
   npx vue-tsc --noEmit                                  # 期望 exit 0
   ```
2. **关键验收点**：该用例日期无关 —— 可用 `vi.setSystemTime` 或改本机时钟到任意日期（含零点/跨月/闰日）复跑，应恒绿。
3. **鉴别力回归**：若把 `dashboard-stats-service.js` 的 `activePlatforms` 或按日累加逻辑改坏，该用例须转红；
   若红线不在 `activePlatforms` / `trend.publishing` / `trend.totals` 上，说明防线下滑，需复核。
4. 本 worktree 的 `frontend/node_modules` 是指向主仓
   `/Volumes/software/new-code/autograph.ai/frontend/node_modules` 的软链接（worktree 自身无依赖，
   两份 `package.json` 依赖树经 diff 完全一致）。该链接被 `.gitignore` 覆盖，**不进入提交、不影响 package-lock.json**。

## 7. 备注 / 未闭环项

- 无未闭环项。
- 说明：任务卡中「改回旧写死实现仍须能跑」的措辞，在**今天**（2026-12-03）实际不可达 —— 完整旧实现同样失败
  （见 §1 加固证据），因为 `2026-11-26` 早已出窗。故鉴别力改用「破坏聚合/口径逻辑须转红」的变异测试证明（§4），
  这才是有意义且今天可执行的防线验证。
