# PERF-MONITOR-01 · 交接说明

| 项 | 值 |
|---|---|
| 看板卡 | `t_699f597b` · PERF-MONITOR-01 · 监控盲区修补 |
| 状态 | **完成** |
| 分支 | `feat/perf-monitor-gate-20261107` |
| 提交 | `95e0e3c0` |
| 真实 CI | run **`42395810556`** · `workflow_dispatch` · **SUCCESS 全绿** |
| 修复报告 | `docs/handoff/from-lingxiao/perf-monitor-gate-修复报告-2026-11-07.md`（本目录，34 KB，含全部原始输出） |

---

## 1. 做了什么

三处监控盲区全部修补，**改动仅 3 个文件**：

| 文件 | 改动 |
|---|---|
| `frontend/scripts/monitor-performance.js` | 单 URL → 多采样点（每点独立 browser context）；新增图标字形探针强制加载图标字体；新增 `fontBucket` / `fontsDirBytes` / `fontsDirMissing` / `fontBucketEmpty` 四条 violations；新增 5 条 fail-closed 校验 |
| `frontend/performance-budget.json` | `schemaVersion` 2→3；新增 `assetBudgets`（`fontsDirBytes` / `fontBucketBytes` = 61,440 B）与 `measurement.samplePoints` / `measurement.iconProbe`；**`budgets` / `ratchet` / `reviewBy` 数值一字未动** |
| `.github/workflows/performance-monitoring.yml` | push + pull_request 两处 `paths` 同步补 `frontend/public/**`、`frontend/index.html`、`frontend/src/**`、workflow 自身；修正 `vite.config.js` → `vite.config.mjs`（原为死过滤） |

## 2. 核心数字

| 指标 | 修补前 | 修补后 |
|---|---|---|
| `budgetBreakdown.font` | **0 B**（盲区） | **4,572 B**（root 与 login 两个采样点均是） |
| `public/fonts/` 目录体积 | 9,156 B，**无上限** | 9,156 B，**上限 61,440 B** |
| transferSize | 736.30 KB | 758,547 B（+4,572 B = 新增的字体，非回归） |
| gate | — | `Total budget violations: 0` / `GATE_RC=0` |

**上限数字理由**：61,440 B = 60 KB，直接对齐 PM 裁决 `performance-budget-裁决-2026-11-07.md` 裁决 4 的「图标相关新增传输 ≤60 KB」。当前实际 9,156 B（余量 6.7 倍）；全量对照 1,991,312 B（= 上限的 32 倍，误链必然打红）。

## 3. 如何验证（不需要重跑变异的最小验证集）

```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"   # node v22.23.1；用 volta v20 会在 rolldown 报错
cd /Volumes/software/new-code/autograph-fix-monitor/frontend

npm run build                                              # RC=0
npx vite preview --host 127.0.0.1 --port 5173              # 另一个终端
BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js    # RC=0

# 断言 1：font 桶 > 0
jq '[.results[] | {sp:.samplePoint, font:.budgetBreakdown.font, probe:.fontProbeLoaded}]' \
   performance-reports/performance-report.json
# 期望：两个采样点 font=4572、probe=true

# 断言 2：gate 表达式无需改动即可统计（注意：两个采样点求和 = 0）
jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json
# 期望：0

# 断言 3：fonts 目录上限已加载
jq '.assetSizes.fontsDir' performance-reports/performance-report.json
# 期望：{"path":"public/fonts","bytes":9156,"budget":61440,"exists":true,...}
```

**完整变异验证（4 条）与 fail-closed（5 条）的逐条命令在修复报告 §十**，可直接复制重放。

CI 侧对账：

```bash
gh run view 42395810556 --json status,conclusion -q '.status+" "+.conclusion'    # completed success
gh run download 42395810556 -n performance-reports -D /tmp/ci-perf
jq '.results[]|{samplePoint,transferSize:.metrics.transferSize,font:.budgetBreakdown.font}' \
   /tmp/ci-perf/performance-report.json
# 期望：root/login 均 transferSize=758547、font=4572（与本地逐字节一致）
```

## 4. 给下游的关键指引

### 给 PERF-MERGE-01（合入 develop）

1. 本分支改动**只有 3 个文件**，`git diff --name-only 8384cca3..95e0e3c0` 可核。
2. 与 `feat/perf-login-icons-20261107` 的潜在冲突点：`performance-budget.json`。取舍口径：
   - `budgets` / `ratchet` / `reviewBy` **数值一字不动**（这是 PM 裁决，不是本卡权限）；
   - `assetBudgets` 保留本卡的 61,440 B；
   - `measurement.samplePoints` / `iconProbe` 保留本卡的（登录页图标卡不碰这两个字段）。
3. 合入后 develop 上需复跑一次 `monitor-performance.js`：预期两点 `font > 0` 且 gate=0。

### 给 PERF-VERIFY-01（QA 独立复测）

1. **重点测这条**：把全量字体放进 `public/fonts/` → 重新 build → 监控必须出 3 条违规、gate=1。这是本卡的核心价值，别只测绿灯。
2. **不要改 gate 的 jq 表达式**：`[.results[]?.violations? // [] | length] | add // 0` 已能对多采样点正确求和（正常态 0、变异态 3，两端都验过）。
3. **已知未验证分支**：`fontBucketEmpty`（requireFont=true 但 font=0）这条 backstop 的逻辑存在，但我用 3 种手法都没能构造出 font=0 的场景（原因见修复报告 §八.2）。若要实证，建议直接把 `dist` 里 CSS 的整段 `@font-face` 删掉再跑。
4. **`root` 与 `login` 两点当前数值相同**：因为 `/` 未登录被路由守卫重定向到 `/login`。不是 bug，但要在回归报告里写清「多采样点独立性尚未体现」。

## 5. PM/用户签署项（2 条）——已于 2026-11-08 10:04 由用户正式签字

> 时间线：下表「建议」列是 **2026-11-07 签字前**的原始状态（当时这两项由 PERF-MONITOR-01 提出、尚未获签字）。**2026-11-08 10:04 用户正式签字**，结论写在「签字结论」列；`frontend/performance-budget.json` 的 `signOff` 字段是权威落档。

| # | 项 | 当前值 | 2026-11-07 建议 | 签字结论（2026-11-08 10:04） | 说明 |
|---|---|---|---|---|---|
| 1 | `assetBudgets.fontsDirBytes` | 61,440 B | 提议维持 | **已签字：维持 61,440 B（= 60 KB），已签字的权威上限** | 引自 PM 裁决 4「图标新增传输 ≤60 KB」；签字时实测 `public/fonts/` 15,200 B，余量 4 倍以上 |
| 2 | `assetBudgets.fontBucketBytes` | 61,440 B | 提议维持 | **已签字：维持 61,440 B（= 60 KB），已签字的权威上限** | 与 #1 同源。一个管仓库体积、一个管线上实际下载量，互补 |

> 本卡**未改动** `budgets.transferSizeBytes` / `warnAtBytes` / `ratchet` 的任何数值。

## 6. 已知偏差 / 残留风险（摘要，详见报告 §八）

1. `root` 与 `login` 采样点当前测同一页（重定向）→ 建议登录页图标卡合入后把 `root` 改登录后首页（纯配置改动，不动脚本）。
2. `fontBucketEmpty` backstop 缺实证（3 种构造手法均失败，原因已记录）。
3. `origin`（Gitee）未推 —— 由 PERF-MERGE-01 按「两端一致推送」处理。
4. `paths` 加 `frontend/src/**` 会让该 workflow 在前端改动时频繁跑（有意为之）。**→ 2026-11-08 10:04 用户签字：保留该触发（不删、不收窄），接受 CI 分钟数上升，属有意为之，已无需再征询。**

## 7. 未越界确认

未碰：`vite.config.mjs`、`.lighthouserc.cjs` 阈值、`build-optimize.js` 内联预算、`frontend/public/` 大图、后端、`.env*`、Railway、`release`/`main` 分支。提交只含 3 个文件（`git show --stat` 已核），未用 `git add .` / `commit -a`。
