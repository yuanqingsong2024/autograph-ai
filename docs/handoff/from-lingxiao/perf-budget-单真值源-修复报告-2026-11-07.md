# PERF-BUDGET-EXEC · 落地 PM 性能预算裁决（唯一真值源 + ratchet）· 修复报告

| 项 | 值 |
|---|---|
| 看板卡 | `t_82c6389e` · PERF-BUDGET-EXEC |
| 执行人 | 星河（前端开发，profile `frontend`） |
| 执行时间 | 2026-11-07 16:40–17:30 +0800 |
| 工作区（本卡唯一工作区） | `/Volumes/software/new-code/autograph-fix-perfbudget` |
| 分支 | `fix/perf-budget-single-source-20261107`（起点 `c721bec7`，tip `6f66c4d3`） |
| 已推送远端 | `github` = `yuanqingsong2024/autograph-ai` |
| Node | `v22.23.1`（`/Users/yuanqingsong/.local/bin/node`，`which -a node` 首项） |
| PM 唯一口径来源 | `docs/handoff/from-lingxiao/performance-budget-裁决-2026-11-07.md`（本工作区内为未跟踪文件，只读不改） |
| CI 验证 run | `42358868193`（workflow_dispatch，ref = 本分支）→ **success** |
| CI artifact | `performance-reports`（`performance-report.json` / `performance-summary.md`） |

> **声明**：本卡未做包体积优化，`transferSize` 硬上限 3,500 KB（3,584,000 B）是临时值，ratchet 到期日 **2026-12-15**。

---

## 〇、执行前的真实前置状态（必须先讲清，否则后面的"绿"不可信）

本卡工作区起点是 `c721bec7`（= `origin/develop` tip）。**该 tip 不含 ESM 修复提交 `b2e6bb70`**（实测 `git merge-base --is-ancestor b2e6bb70 HEAD` → `RC=1`），因此开工时 `frontend/scripts/monitor-performance.js` 在本分支**根本跑不起来**：

```
$ node scripts/monitor-performance.js
file:///.../frontend/scripts/monitor-performance.js:3
const fs = require('fs')
           ^
ReferenceError: require is not defined in ES module scope, you can use import instead
This file is being treated as an ES module because it has a '.js' file extension and
'/.../frontend/package.json' contains "type": "module".
```

处置（**未改 ESM 修复的实现方式**，符合本卡 §F 边界）：把**已验收的** ESM 修复 `b2e6bb70` 原样 cherry-pick 进本分支，作为独立提交 `91ce2511`（提交信息与内容保持原样，仅哈希变化）。这样：

- `monitor-performance.js` 的模块化方式 = FRONT-ESM-01 已验收的方案（`import` + `fileURLToPath(import.meta.url)`），**本卡没有另写第二套 ESM 实现**；
- 其余 3 个脚本（`build-optimize.js` / `optimization-tracker.js` / `replace-console-log.js`）在本分支只是随 `b2e6bb70` 原样带入，本卡**未改动其任何一行**（见 §五 证据：`git diff --stat 91ce2511..HEAD -- frontend/scripts/` 仅 `monitor-performance.js`）。

> 这是本卡唯一一处"超出卡面字面范围"的动作，理由是卡面要求"脚本改为运行时读 JSON（ESM，Node 22）"在这条基线上必须以 ESM 为前提；而另写一份 ESM 会与 `b2e6bb70` 撞车、违反 §F「不改 ESM 修复」。此处置已在提交信息与本报告中留痕。

---

## 一、PM 五条裁决逐条落地对照表

| 裁决 | PM 要求 | 落地实现 | 证据位置 |
|---|---|---|---|
| **裁决 1** transferSize 定值 | 硬失败上限 3,584,000 B；告警线 3,276,800 B；ratchet 回落 2,097,152 B | `budgets.transferSizeBytes=3584000`、`warnAtBytes=3276800`、`ratchet.targetBytes=2097152` | `frontend/performance-budget.json:6-14`（提交 `bf33f275`） |
| **裁决 2** 保持硬失败 + 四件事 | ① `::warning::` 预警线；② `ratchet.deadline`+`reviewBy` 到期自动红；③ 保留 `if: always()` artifact；④ 报告加 `budgetBreakdown`/`warned` | ① 见 §三-B 预警验证（RC=0 且打印 `::warning file=frontend/performance-budget.json::transferSize`）；② `budgetReviewOverdue` violation（§三-C 实测 1 条）；③ workflow 未改该 step；④ 报告新增两字段（见 §二 字段对照） | `frontend/scripts/monitor-performance.js:225-250`、`.github/workflows/performance-monitoring.yml:149-158`（未改动） |
| **裁决 3** JSON 收为唯一真值源 | 瘦身为 4 组字段；脚本运行时读；fail-closed exit 2；`paths` 补两个文件 | JSON 22 行 v2（删除 timing/resources/webVitals/network/rendering/targets 共 165 行）；脚本 `fs.readFileSync`+`JSON.parse`；三条 fail-closed 路径实测 `exit 2`；push/PR `paths` 均补齐 | `frontend/performance-budget.json`、`monitor-performance.js:65-121`、`performance-monitoring.yml:9-24`（提交 `bf33f275`/`1014c107`/`da2b6b9e`） |
| **裁决 4** 拆卡 | 图片 / 图标 / 代码三张卡由编排方开，本卡不碰 | 本卡**未做任何**体积优化；`frontend/src/**` 改动文件数 = 0；`frontend/public/` 未动 | §五 证据 |
| **裁决 5** 一套值 + 紧急覆盖 | 不做分支差异化；`PERF_BUDGET_TRANSFER_BYTES` 只允许上调、必告警、CI 内禁用 | 实现于 `resolveEffectiveLimit()`：低于默认值 `exit 2`；生效打印 `::warning::`；报告写 `override:{from,to,by:"env"}`；`GITHUB_EVENT_NAME ∈ push\|schedule` 记 `overrideNotAllowedInCI` | `monitor-performance.js:124-170`；§三-D/E/F 实测 |

### 报告字段对照（PM §三 行为清单 3）

```json
{
  "budgetSource":    { "path": "frontend/performance-budget.json", "schemaVersion": 2, "updatedAt": "2026-11-07", "reviewDate": "2026-12-15" },
  "budgetBreakdown": { "js": 444351, "css": 155223, "image": 2469028, "font": 0, "other": 0 },
  "warned":          false,
  "override":        null
}
```

`budgetBreakdown` 四桶之和 + other = **3,068,602**，与 `metrics.transferSize` 闭合（js 444,351 + css 155,223 + image 2,469,028 = 3,068,602，font/other 为 0），与 PM §〇 的分桶闭合校验逐字节一致。

---

## 二、改动清单（7 文件，其中 4 属本卡，3 属 ESM 前置带入）

```
$ git diff --stat c721bec7..HEAD
 .github/workflows/performance-monitoring.yml |   5 +      ← 本卡
 .gitignore                                   |   5 +-     ← 本卡（D 项）
 frontend/performance-budget.json             | 177 ++---   ← 本卡（A 项：165 行 → 22 行）
 frontend/scripts/monitor-performance.js      | 287 +++++--  ← 本卡（B 项）
 frontend/scripts/build-optimize.js           |  17 +-     ← b2e6bb70 原样带入，本卡未改
 frontend/scripts/optimization-tracker.js     |  15 +-     ← 同上
 frontend/scripts/replace-console-log.js      |   8 +-     ← 同上

$ git diff --name-only c721bec7..HEAD -- frontend/src | wc -l
0                                             ← frontend/src 零改动（§F 边界守住）
```

提交序列（**每个提交只 `git add` 单个路径**，遵守多角色 worktree 规则）：

| 提交 | 内容 |
|---|---|
| `91ce2511` | cherry-pick `b2e6bb70`（ESM 前置，原样） |
| `bf33f275` | `performance-budget.json` 瘦身为 v2 唯一真值源 |
| `1014c107` | `monitor-performance.js` 运行时读 JSON + fail-closed + 预警/ratchet/覆盖 |
| `da2b6b9e` | workflow `paths` 补齐 + 违规明细输出 |
| `6f66c4d3` | `.gitignore` 加 `frontend/performance-reports/` |

`frontend/scripts/replace-console-log.js` **本卡未运行**（§F 警告项），`frontend/src/` 全量 `git status` 干净。

---

## 三、§E 逐条验证（原始输出，全部为本机真实执行）

命令统一在 `/Volumes/software/new-code/autograph-fix-perfbudget/frontend` 下执行，端口 5173，`node -v` = `v22.23.1`。

### 3.1 构建 + 起 preview

```
$ rm -rf node_modules/.vite && npm run build
✓ built in 5.98s
BUILD_RC=0

$ npx vite preview --host 127.0.0.1 --port 5173 &
$ npx --yes wait-on --timeout 60000 http://127.0.0.1:5173
WAIT_RC=0
HTTP=200
```

### 3.2 监控脚本（与 CI 同一条命令）

```
$ BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js
## Performance Report

- **URL**: http://127.0.0.1:5173
- **Load time**: 1481 ms (budget 3000 ms)
- **Transfer size**: 2996.68 KB (hard 3500 KB, warn 3200 KB)
- **Budget source**: frontend/performance-budget.json (schemaVersion 2)
- **Breakdown (B)**: js 444351 / css 155223 / image 2469028 / font 0 / other 0
- **Resources**: 14
- **Override**: none
- **Status**: Within budgets
MONITOR_RC=0
```

### 3.3 报告关键字段 + gate 表达式（PM §4.1 原文表达式）

```
$ jq '{transferSize:.results[0].metrics.transferSize, budgets:.results[0].budgets, ...}' performance-reports/performance-report.json
{
  "transferSize": 3068602,
  "budgets": { "loadTimeMs": 3000, "transferSizeBytes": 3584000, "warnAtBytes": 3276800 },
  "budgetSource": { "path": "frontend/performance-budget.json", "schemaVersion": 2, "updatedAt": "2026-11-07", "reviewDate": "2026-12-15" },
  "budgetBreakdown": { "js": 444351, "css": 155223, "image": 2469028, "font": 0, "other": 0 },
  "warned": false,
  "override": null,
  "violations": []
}

$ VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' "$REPORT_FILE")
Total budget violations: 0
GATE_RC=0
```

✅ `transferSize = 3068602`（与 PM 实测逐字节相同）、`budgets.transferSizeBytes = 3584000`、`Total budget violations: 0`、`GATE_RC=0`。

### 3.4 变异验证（PM §4.2 原文，**变异是否命中 = True**）

```
$ cp performance-budget.json /tmp/pb.bak
$ jq '.budgets.transferSizeBytes = 1000000' /tmp/pb.bak > performance-budget.json
$ BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js
- **Transfer size**: 2996.68 KB (hard 977 KB, warn 3200 KB)
- **Status**: Budget violations detected (transferSize)

$ VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json)
MUTATION_VIOLATIONS=1
[{"metric":"transferSize","actual":3068602,"budget":1000000}]

$ cp /tmp/pb.bak performance-budget.json
$ BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js
POST_RESTORE_VIOLATIONS=0
$ git diff --exit-code performance-budget.json
RESTORE_RC=0
```

| 项 | 值 |
|---|---|
| 变异前判定值 | `violations = 0`（transferSize 3,068,602 ≤ 3,584,000） |
| 变异后判定值 | `violations = 1`，且是**单一违规**：`{metric:"transferSize", actual:3068602, budget:1000000}` |
| **变异是否命中** | **True** |
| 还原后判定值 | `violations = 0` |
| `RESTORE_RC` | **0**（`git diff --exit-code` 零差异，另 md5 `63272a6bcdd9406b16a49d1f2d25ba98` 前后一致） |
| 脚本异常码 | 无 `RC=2`（无 collection error / NameError），结果有效 |
| `dependency_overrides` | **未使用**（本卡为 shell+jq 变异，无依赖链短路） |

> 该步同时证明两件事：**JSON 确实被脚本运行时读取（唯一真值源成立）** 与 **gate 对超限仍有鉴别力（不是把门禁焊死为 0）**。

### 3.5 补充行为验证（B 项其余验收点，PM §三 行为清单逐条）

| 用例 | 命令要点 | 原始结果 | 判定 |
|---|---|---|---|
| 预警线（超 warn 未超硬上限） | `jq '.budgets.warnAtBytes=3000000'` | `::warning file=frontend/performance-budget.json::transferSize 3068602 B 已超预警线 2930 KB（硬上限 3500 KB）`；`warned:true`；`violations:0`；`WARN_RC=0` | ✅ 告警且不判红 |
| ratchet 到期 | `jq '.ratchet.deadline="2020-01-01" \| .reviewBy="2020-01-01"'` | `[{"metric":"budgetReviewOverdue","actual":3584000,"budget":2097152,"detail":"临时放宽已于 2020-01-01 到期，生效上限 3584000 B 仍高于 ratchet 目标 2097152 B（解锁条件 PERF-IMG-01 未完成）"}]`；`OVERDUE_VIOLATIONS=1` | ✅ 到期自动红 |
| 覆盖上调（本地） | `PERF_BUDGET_TRANSFER_BYTES=4000000` | `::warning::预算被环境变量覆盖为 4000000 B（3906 KB），真值源默认 3584000 B（3500 KB）`；`override:{"from":3584000,"to":4000000,"by":"env"}`；`violations:[]`；`RC=0` | ✅ 三条件中的 ①② |
| 覆盖下调（拒绝） | `PERF_BUDGET_TRANSFER_BYTES=1000000` | `::error file=frontend/performance-budget.json::性能预算读取失败：PERF_BUDGET_TRANSFER_BYTES=1000000 低于真值源硬上限 3584000，覆盖只允许上调（放宽），已拒绝`；`OVERRIDE_DOWN_RC=2` | ✅ 只允许上调 |
| CI 内使用覆盖 | `GITHUB_EVENT_NAME=push PERF_BUDGET_TRANSFER_BYTES=4000000` | `[{"metric":"overrideNotAllowedInCI",...,"detail":"GITHUB_EVENT_NAME=push 场景下禁止用 PERF_BUDGET_TRANSFER_BYTES 覆盖预算口径..."}]`；`CI_OVERRIDE_VIOLATIONS=1` | ✅ 条件 ③ |
| fail-closed：文件缺失 | `mv performance-budget.json /tmp/pb.hidden` | `::error ... 性能预算读取失败：文件缺失或不可读（ENOENT）`；`MISSING_RC=2` | ✅ 不回落默认值 |
| fail-closed：JSON 损坏 | `printf '{"schemaVersion": 2, "budgets": {'` | `JSON 解析失败（Expected property name or '}' in JSON at position 33 ...）`；`BADJSON_RC=2` | ✅ |
| fail-closed：缺字段 | `jq 'del(.budgets.transferSizeBytes)'` | `缺少 budgets.transferSizeBytes（或不是正整数）`；`NOFIELD_RC=2` | ✅ |

所有临时改写后均已还原，`git diff --exit-code performance-budget.json` → `RESTORE_RC=0`。

### 3.6 预算字面量自查（B 项"脚本内不得再有预算字面量"）

```
$ for p in '2 \* 1024 \* 1024' '1024 \* 1024' '3584000' '3276800' '2097152' '\b3000\b' '\b2048\b'; do
    echo "pattern=/$p/ hits=$(grep -Ec "$p" scripts/monitor-performance.js)"; done
pattern=/2 \* 1024 \* 1024/ hits=0
pattern=/1024 \* 1024/      hits=0
pattern=/3584000/           hits=0
pattern=/3276800/           hits=0
pattern=/2097152/           hits=0
pattern=/\b3000\b/          hits=0
pattern=/\b2048\b/          hits=0
```

整文件剩余的大数字只有三处，均非预算：`http://127.0.0.1:5173`（默认 BASE_URL）、`timeout: 120000`（导航超时）、`/ 1024`（字节→KB 展示换算）。

### 3.7 顺带回归

```
$ npm run typecheck        # 卡面写的是 npm run type-check，实际脚本名为 typecheck
TYPECHECK_RC=0

$ npm run test             # 卡面写的是 npm run test:unit，实际脚本名为 test
Test Files  22 passed (22)
     Tests  257 passed | 3 skipped (260)
TEST_RC=0
```

> 命名偏差说明：`frontend/package.json` 中不存在 `type-check` / `test:unit` 这两个 script，实际为 `typecheck`（`vue-tsc --noEmit`）与 `test`（`vitest run`）。本卡按**实际脚本**执行，结果 0 error / 257 passed，与卡面期望值一致。

---

## 四、CI 侧对账（PM §4.3，首次也是唯一一次校准）

- run：`42358868193`（`gh workflow run performance-monitoring.yml --ref fix/perf-budget-single-source-20261107`），URL `https://github.com/yuanqingsong2024/autograph-ai/actions/runs/42358868193`
- 三个 job：`Performance Metrics` **success**、`Lighthouse CI` **success**、`Compare Performance` skipped（非 PR，符合预期）

```
$ gh api repos/.../actions/jobs/128362777649 -q '.steps[] | select(.name=="Check performance budgets") | {name,status,conclusion}'
{"conclusion":"success","name":"Check performance budgets","status":"completed"}

$ gh run view --job 128362777649 --log | grep "Total budget violations"
Performance Metrics  Check performance budgets  ... Total budget violations: 0
```

CI 侧 artifact 回读（`gh run download 42358868193 -n performance-reports -D /tmp/ci-perf`）：

```json
{ "timestamp": "2026-11-07T09:15:59.095Z",
  "results": [{ "metrics": { "loadTime": 468.9, "transferSize": 3068602, "resourceCount": 14 },
                "budgets": { "loadTimeMs": 3000, "transferSizeBytes": 3584000, "warnAtBytes": 3276800 },
                "budgetSource": { "path": "frontend/performance-budget.json", "schemaVersion": 2, "updatedAt": "2026-11-07", "reviewDate": "2026-12-15" },
                "budgetBreakdown": { "js": 444351, "css": 155223, "image": 2469028, "font": 0, "other": 0 },
                "warned": false, "override": null, "violations": [] }] }
```

### 对账结论

| 口径 | 本地（macOS, port 5173） | CI（ubuntu-latest, port 5173） | 差异 |
|---|---|---|---|
| `metrics.transferSize` | **3,068,602 B** | **3,068,602 B** | **0 B，逐字节相同** |
| 资源条数 | 14 | 14 | 0 |
| image / js / css 分桶 | 2,469,028 / 444,351 / 155,223 | 2,469,028 / 444,351 / 155,223 | 0 |
| `violations` | 0 | 0 | 0 |
| `metrics.loadTime` | 1,481 ms（稳态 1,171–1,690 ms） | 468.9 ms | 抖动，不影响判据 |

✅ CI 实测 3,068,602 B **远低于** 3,584,000 B 硬上限 → **无需上报编排方校准，也无需改任何数字**。PM 曾担心"CI 有公网会把那条 404 的 CDN 链接算成响应体"——实测 CI 侧 image/js/css 分桶与本地完全一致、总差 0 B，说明该跨源 404 请求的 `transferSize` 在 CI 上同样计为 0，**该风险未发生**。

> 顺带确认：这也是 `Performance Monitoring` workflow **首次产出 CI 侧 transferSize 实测值**（历史 run 全部死在 ESM 阶段，见 PM §一"CI 侧数据缺口"）。

---

## 五、§F 边界自查

| 边界 | 是否守住 | 证据 |
|---|---|---|
| 不做包体积优化 | ✅ | `git diff c721bec7..HEAD` 无 `frontend/public/**`、无 `frontend/src/**`、无图片/资源文件 |
| 不改 ESM 修复的模块化方式 | ✅ | ESM 由 `b2e6bb70` 原样带入（`91ce2511`）；`git diff --stat 91ce2511..HEAD -- frontend/scripts/` 仅 `monitor-performance.js` |
| 不动 `frontend/src/**` | ✅ | `git diff --name-only c721bec7..HEAD -- frontend/src \| wc -l` = **0** |
| 不改 `loadTime` 预算 | ✅ | JSON 中 `budgets.loadTimeMs` 仍为 `3000`，前后一致 |
| 不改 gate 的 jq 表达式 | ✅ | `[.results[]?.violations? // [] | length] \| add // 0` 一字未改（仅在其后 `exit 1` 前多打一行违规明细） |
| 不改 `build-optimize.js` 内联预算 | ✅ | 该文件在本分支仅为 `b2e6bb70` 的 ESM 改动（17 行 import/export），内联预算（javascript 500 KB 等）未动 |
| 不把预算降级为纯告警 | ✅ | 超硬上限仍生成 `transferSize` violation → gate `exit 1`（变异验证 MUTATION_VIOLATIONS=1 即证） |
| 不改度量口径 | ✅ | 仍为 `performance.getEntriesByType('resource')` 全量 `transferSize` 求和；未只统计同源、未用 gzip、未改资源类型集合 |
| 不跑 `replace-console-log.js` | ✅ | 本卡从未执行该脚本；`frontend/src/` 零改动、`git status` 干净 |

---

## 六、已知偏差与残留风险（如实列出）

1. **ESM 前置 cherry-pick（唯一超字面动作）**：基线 `c721bec7` 不含 `b2e6bb70`，脚本无法运行为先决条件；已原样带入并在提交 `91ce2511` 留痕。若编排方要求本分支不含 ESM 提交，需先把 `b2e6bb70` 合入 `develop` 再 rebase 本分支——但那会让本分支的 `monitor-performance.js` 变成重复实现（故未采用）。
2. **`loadTime` 抖动是本卡观察到的真实风险（未处置，属 §F 禁止改动项）**：同一 preview 下多次实测为 1,171 / 1,184 / 1,220 / 1,481 / 1,690 ms（CI 468.9 ms）；但有两次异常值 **3,666 ms**（首次冷启动）与 **10,179 ms**（本机 load average 4.2、Chrome/Codex/OrbStack 抢占 CPU 时）。若 CI runner 某次抖动 > 3000 ms，`loadTime` 会单独判红。按 PM §五.3 与 §F.4，本卡**未改 loadTime 预算**；如出现该红点需单独裁决。
3. **`ratchet` 到期是"设计内红点"**：2026-12-15 之后若 PERF-IMG-01 未完成，`budgetReviewOverdue` 会让 gate 自动红（已用 `deadline=2020-01-01` 实测复现，1 条 violation）。这是 PM 刻意设计的防"临时预算变永久预算"机制，不是缺陷。
4. **`warned` 语义边界**：`warned=true` 仅在"超 `warnAtBytes` 且 ≤ 硬上限"时置位；若同时超硬上限，则只记 violation、不置 `warned`（两者互斥，符合 PM 表述"超预警线但未超硬上限")。
5. **`budgetBreakdown` 仅按扩展名分桶**：跨源无扩展名资源会落 `other`。本次 14 条资源 `other=0`，不影响任何判定（分桶只进报告，不参与任何比较）。
6. **workflow `paths` 增加后，`docs/**` 类提交仍不触发本 workflow**：符合设计（预算与脚本才是触发条件），但意味着"只改报告文档"不会重跑监控。
7. **三套口径仍未统一**：`build-optimize.js` 的内联预算仍在（PM §六.6 明确另卡处理），本卡未动。

---

## 七、给下游（QA / 编排方）的验证入口

```bash
# 代码
cd /Volumes/software/new-code/autograph-fix-perfbudget
git log --oneline c721bec7..HEAD        # 5 个提交（含 ESM 前置）
git diff --stat c721bec7..HEAD          # 7 文件

# 复跑本地判据（需先起 preview: npx vite preview --host 127.0.0.1 --port 5173）
cd frontend
BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js
jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json   # 期望 0

# CI 侧证据
gh run view 42358868193 --json jobs -q '.jobs[] | "\(.name)\t\(.conclusion)"'
gh run download 42358868193 -n performance-reports -D /tmp/ci-perf
jq '.results[0].metrics.transferSize' /tmp/ci-perf/performance-report.json   # 期望 3068602
```

**验收状态**：A/B/C/D/E 全部通过（含 CI 侧实测与对账），F 边界守住。本卡无未闭环项，唯一"到期会自动红"的 `ratchet` 属设计行为，需由 PERF-IMG-01 在 2026-12-15 前解锁。
