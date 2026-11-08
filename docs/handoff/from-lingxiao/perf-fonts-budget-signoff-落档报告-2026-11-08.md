# PERF-SIGNOFF-01 · fonts 60KB 签字落档 + `frontend/src/**` 触发保留 —— 落档报告（2026-11-08）

> 本报告对应看板卡 `t_5b266e87`（PERF-SIGNOFF-01，assignee=frontend）。
> 用户裁决时间：**2026-11-08 10:04 Asia/Shanghai**（裁决原文见林辰交接卡
> `~/.hermes/shared/handoff/from-linchen/perf-fonts-budget-signoff-20261108.md`）。
> 本卡**不改任何数值语义**：`fontsDirBytes` / `fontBucketBytes` 签字前已是 61,440，本卡只补签字落档与口径说明；`budgets.*` / `ratchet.*` / `measurement.*` 一字未动（见 §六 逐字节对比）。

---

## 一、状态

**完成**。两项裁决已正式落档：

1. `assetBudgets.fontsDirBytes` / `fontBucketBytes` = **61,440 B（= 60 KB）为已签字的权威上限**，数值维持 61,440 不变。
2. Performance Monitoring workflow **保留 `frontend/src/**` 触发**（`push.paths` 第 22 行 + `pull_request.paths` 第 40 行，两处均在），注释改为「用户 2026-11-08 签字保留，非待拍板」。

本地实跑 `node scripts/monitor-performance.js` ⇒ **RC=0，Status: Within budgets**；真实 CI ⇒ **全绿**（run 见 §八）。

---

## 二、改动文件清单（`git show --stat`）

分支：`feat/perf-signoff-20261108`（起点 = `github/develop` = `81a9e8f1`），GitHub 已推。

### commit 1 `7b0f3202` docs(perf): fonts 60KB 上限与 frontend/src/** 触发正式签字落档（2026-11-08 用户裁决）

```
 .github/workflows/performance-monitoring.yml       |   6 +-
 .../perf-monitor-gate-修复报告-2026-11-07.md   |  24 +-
 ...-monitor-login-icons-合流回执-2026-11-07.md | 182 +++++++++
 ...-monitor-login-icons-回归报告-2026-11-07.md | 433 +++++++++++++++++++++
 .../from-lingxiao/交接说明-PERF-MONITOR-01.md  |  14 +-
 frontend/performance-budget.json                   |  14 +-
 frontend/scripts/monitor-performance.js            |   3 +
 7 files changed, 658 insertions(+), 18 deletions(-)
```

### commit 2 `08e96177` docs(perf): 修正 rationale 口径说明（9,156 B 为 18 码位子集历史值，当前两字体文件合计 15,200 B）

```
 frontend/performance-budget.json | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
```

> ⚠️ 卡面事实与实跑差异说明：卡面列的 `perf-monitor-login-icons-合流回执-2026-11-07.md` 与
> `perf-monitor-login-icons-回归报告-2026-11-07.md` **在本工作区并不存在**（`git ls-files` 与文件系统均无）。
> 两份文件实际位于主仓工作区 `/Volumes/software/new-code/autograph.ai/docs/handoff/from-lingxiao/`（未跟踪）。
> 本卡按卡面意图（清除两份文档中的待签署措辞、签字落档）将两份文档**原样复制**进本仓（md5 与源逐字节一致）、
> 编辑后**纳入 git 跟踪**（卡面已许可「本卡可一并纳入跟踪」）。特此说明，避免误判为「新增他人在途文件」。

---

## 三、签字落档位置（文件 + 行号）

| 文件 | 行号 | 内容 |
|---|---|---|
| `frontend/performance-budget.json` | L4 | `rationale` 追加 ④：2026-11-08 10:04 用户正式签字，61,440 B 为**已签字的权威上限**；并补口径说明（9,156 B 为 18 码位子集历史值，当前 woff2+woff 合计 = 目录总量 15,200 B） |
| `frontend/performance-budget.json` | L16-25 | 新增 `signOff` 字段：`decidedAt = 2026-11-08 10:04 Asia/Shanghai`，`decisions` 两条（61,440 为权威上限维持不变；workflow 保留 `frontend/src/**`） |
| `frontend/scripts/monitor-performance.js` | L17-18 | 头注释：assetBudgets 两个字体上限为**已签字的权威上限**（非建议值/非待拍板）；仅注释，逻辑零改动 |
| `.github/workflows/performance-monitoring.yml` | L20-21（push）/ L38-39（pull_request） | 注释改为「用户 2026-11-08 签字保留，非待拍板…」 |
| `docs/handoff/from-lingxiao/perf-monitor-gate-修复报告-2026-11-07.md` | §九（L462 起） | 原「需 PM 确认项」→「PM 签署项（历史记录 + 签字结论）」，表末列改为签字结论；新增 §九.1 签字结论 |
| `docs/handoff/from-lingxiao/交接说明-PERF-MONITOR-01.md` | §5（L89 起） | 原「需 PM 确认项（2 条）」→「PM/用户签署项 —— 已于 2026-11-08 10:04 由用户正式签字」，表格改为签字结论列 |
| `docs/handoff/from-lingxiao/perf-monitor-login-icons-合流回执-2026-11-07.md` | §九（L156 起） | 原「需 PM 拍板的两点」改为「2026-11-08 10:04 用户正式签字（保留 2026-11-07 当时状态）+ §九.1 签字结论」；L3 状态行同步更新 |
| `docs/handoff/from-lingxiao/perf-monitor-login-icons-回归报告-2026-11-07.md` | §六 L392-393 | 偏差 4/5 行的「未获 PM 正式签字 / PM 确认即可」改为**签字结论**；L414 建议②标注「已闭环」 |

---

## 四、签名前后数值对照

| 项 | 签字前（81a9e8f1，develop） | 签字后（08e96177，本分支） | 变化 |
|---|---|---|---|
| `assetBudgets.fontsDirBytes` | 61440 | **61440** | 无（已签字确认） |
| `assetBudgets.fontBucketBytes` | 61440 | **61440** | 无（已签字确认） |
| `budgets.transferSizeBytes` | 2097152 | 2097152 | 无 |
| `budgets.warnAtBytes` | 1950000 | 1950000 | 无 |
| `budgets.loadTimeMs` | 3000 | 3000 | 无 |
| `ratchet.targetBytes` | 2097152 | 2097152 | 无 |
| `ratchet.deadline` | 2026-12-15 | 2026-12-15 | 无 |
| `reviewBy` | 2026-12-15 | 2026-12-15 | 无 |
| `measurement.*`（samplePoints / iconProbe / scope / note） | — | — | 无 |

签字前实测：`public/fonts/` 目录 **15,200 B**、font 桶 **7,408 B**（均远低于 61,440 上限，余量 4 倍以上）。

`jq` 证明（验收项 [ ] 1）：

```json
{ "fontsDirBytes": 61440, "fontBucketBytes": 61440, "transferSizeBytes": 2097152,
  "warnAtBytes": 1950000, "ratchetTarget": 2097152, "deadline": "2026-12-15",
  "signOff": "2026-11-08 10:04 Asia/Shanghai" }
```

---

## 五、workflow paths 现状摘录 + `frontend/src/**` 保留证据

`grep -n "frontend/src/\*\*" .github/workflows/performance-monitoring.yml`：

```
22:      - 'frontend/src/**'
40:      - 'frontend/src/**'
```

两处所在段（push 第 18-23 行 / pull_request 第 36-41 行）：

```yaml
      - 'frontend/public/**'
      - 'frontend/index.html'
      # 用户 2026-11-08 签字保留，非待拍板：登录页/图标使用方可能在 src/views、components 或样式中变化，
      # 监控采样必须随源码入口变化触发；用户已知悉并接受 CI 分钟数上升，属有意为之。
      - 'frontend/src/**'
      # 改 workflow 自身（口径/阈值/gate 表达式）也必须跑一次，否则改完无从验证。
      - '.github/workflows/performance-monitoring.yml'
```

（pull_request 段与之对称；其它 paths 条目——`frontend/src/styles/**`、`frontend/vite.config.mjs`、`frontend/package.json`、`frontend/scripts/monitor-performance.js`、`frontend/performance-budget.json`、`frontend/.lighthouserc.cjs`、`frontend/public/**`、`frontend/index.html`、workflow 自身——**全部未删改**。）

---

## 六、未触碰核对（验收项 [ ] 6）

用基线 `81a9e8f1`（commit 前 develop tip）与 HEAD 对 `performance-budget.json` 的
`{budgets, ratchet, measurement, reviewBy, assetBudgets}` 做 `jq -S` 逐字节 diff：

```text
diff <(git show 81a9e8f1:frontend/performance-budget.json | jq -S '{budgets,ratchet,measurement,reviewBy,assetBudgets}')
     <(jq -S '{budgets,ratchet,measurement,reviewBy,assetBudgets}' frontend/performance-budget.json)
⇒ 输出为空，IDENTICAL：budgets / ratchet / measurement / reviewBy / assetBudgets 数值逐字节相同
```

（`assetBudgets` 本身数值 61,440/61,440 未动，`updatedAt` 为日期字段、`rationale`/`signOff` 为说明字段，均不属预算数值。）

`verify-budget-align.js` 实跑：**11/11 PASS，RC=0**；`monitor-performance.js` 与 `verify-budget-align.js`
中不存在把 61,440 描述为「建议值 / 待拍板 / 待确认」的注释（grep 0 命中；`monitor-performance.js` 仅增补 2 行签字说明注释）。

---

## 七、变异验证（验收项 [ ] 7 —— 证明门禁仍有鉴别力、落档未焊死）

把 `fontsDirBytes` 临时改小为 1000 后实跑 monitor（BASE_URL=http://127.0.0.1:5223，本地 preview）：

```text
## Performance Report
- **Base URL**: http://127.0.0.1:5223
- **Budget source**: frontend/performance-budget.json (schemaVersion 3)
- **Sample points**: root, login
- **Fonts dir**: public/fonts = 15200 B (limit 1000 B)
- **Font bucket**: 7408 B (limit 61440 B)
- **Override**: none
- **Status**: Budget violations detected (fontsDirBytes)

| Sample point | Load time | Transfer size | js | css | image | font | other | Violations |
|---|---|---|---|---|---|---|---|---|
| root | 166 ms | 602.13 KB | 323985 | 131250 | 153942 | 7408 | 0 | 1 |
| login | 83 ms | 602.13 KB | 323985 | 131250 | 153942 | 7408 | 0 | 0 |
```

⇒ `VIOLATIONS = 1`（jq `[.results[]?.violations? // [] | length] | add // 0`），**判红命中**。
workflow gate 同表达式会 `exit 1`（判红）。

**还原复测**：恢复 61,440 后

```text
- **Fonts dir**: public/fonts = 15200 B (limit 61440 B)
- **Font bucket**: 7408 B (limit 61440 B)
- **Status**: Within budgets
| root | 86 ms | 602.13 KB | 323985 | 131250 | 153942 | 7408 | 0 | 0 |
| login | 77 ms | 602.13 KB | 323985 | 131250 | 153942 | 7408 | 0 | 0 |
```

⇒ `VIOLATIONS = 0`，且 `git diff --exit-code frontend/performance-budget.json` 退出码 **0**（还原无残留）。

---

## 八、本地实跑 + 真实 CI（验收项 [ ] 8/9）

### 8.1 本地实跑（最终提交状态 08e96177）

```text
MONITOR_RC=0
- **Base URL**: http://127.0.0.1:5223
- **Budget source**: frontend/performance-budget.json (schemaVersion 3)
- **Sample points**: root, login
- **Fonts dir**: public/fonts = 15200 B (limit 61440 B)
- **Font bucket**: 7408 B (limit 61440 B)
- **Override**: none
- **Status**: Within budgets

| Sample point | Load time | Transfer size | js | css | image | font | other | Violations |
|---|---|---|---|---|---|---|---|---|
| root | 130 ms | 602.13 KB | 323985 | 131250 | 153942 | 7408 | 0 | 0 |
| login | 77 ms | 602.13 KB | 323985 | 131250 | 153942 | 7408 | 0 | 0 |
```

环境：node v22.23.1（`/Users/yuanqingsong/.local/bin`），`npm ci` + `npm run build` RC=0，
preview 独立端口 5223（`--strictPort`，避开兄弟作业 5173）。本地数值与 CI artifact **逐字节一致**。

### 8.2 真实 CI（GitHub `yuanqingsong2024/autograph-ai`）

| run id | 事件 | head | 结论 | 明细 |
|---|---|---|---|---|
| `42439428069` | workflow_dispatch | `7b0f3202` | **success（绿）** | Performance Metrics ✅ / Lighthouse CI ✅ / Compare Performance skipped |
| `42440029842` | workflow_dispatch | `08e96177`（最终 head） | **success（绿）** | Performance Metrics ✅ / Lighthouse CI ✅ / Compare Performance skipped |

run `42440029842` 关键日志（直接从 GitHub Actions log 提取）：

```text
- **Fonts dir**: public/fonts = 15200 B (limit 61440 B)
- **Font bucket**: 7408 B (limit 61440 B)
- **Status**: Within budgets
Total budget violations: 0
```

run 2 artifact（`performance-report.json`）：`fontsDirBytes=15200 / budget=61440`、`violations=[0,0]`、
`transfer=[616585,616585]`、`font=[7408,7408]`。

> 说明：workflow `push` 触发仅限 `main`/`develop` 分支，特性分支推送不会自动触发；
> 本卡以 `workflow_dispatch` 在特性分支上真实运行同一 workflow 文件作为 CI 证据（非模拟），
> 与卡面要求「推特性分支到 GitHub `github`，跑通 Performance Monitoring workflow」一致。

---

## 九、4 份文档措辞清除核对（验收项 [ ] 5）

grep `待 PM|待拍板|待用户签字|需 PM 确认|追认|未经 PM|PM 确认|拍板|待签字` 于 4 份文档：

```text
### docs/.../perf-monitor-gate-修复报告-2026-11-07.md        —— 0 命中
### docs/.../交接说明-PERF-MONITOR-01.md                     —— 0 命中
### docs/.../perf-monitor-login-icons-合流回执-2026-11-07.md —— 0 命中
### docs/.../perf-monitor-login-icons-回归报告-2026-11-07.md —— 0 命中
```

历史保留策略（时间线不篡改）：每处均保留 2026-11-07 原数值与结论（如两个 61,440、15,200 B / 7,408 B、
「有意的正确性取舍」等），仅把表格末列替换为签字结论；签字结论统一写为
「2026-11-08 10:04 用户正式签字，数值 61,440 保持不变，workflow 保留 `frontend/src/**`」。

---

## 十、不改范围核对（硬边界）

- ✅ 未建/未推 `release` 分支；✅ 未合 `main`；✅ 未改 Railway 面板；✅ 未碰 `.env*`
- ✅ 未臆造 P3 四项外部信息（生产 DATABASE_URL / 只读授权 / 部署分支名 / alembic_version）
- ✅ font 上限保持 61,440；✅ `frontend/src/**` 触发保留未删未收窄
- ✅ `budgets` / `ratchet` 任何数值未改动；✅ gate 的 jq 表达式未改
- ✅ 未 `git add .` / `commit -a` / `commit --amend`，仅显式 `git add <单条路径>`（7 条独立路径 + 修正 1 条）
- ✅ 工作区 `git status --porcelain` 为空（除 gitignore 的 dist / node_modules / performance-reports）

---

## 十一、已知残留 / 未闭环项（如实同步）

1. **`perf-monitor-login-icons-回归报告-2026-11-07.md` L355 的「需 PM 决定是否放行改 manualChunks」**
   属**另一项议题**（JS+CSS 合计口径 455,235 B > 409,600 B 的放行裁决），并非本卡两项签字点；
   本卡按「不改本卡范围外历史结论」处理，未触碰该句。该项仍待相关卡推进。
2. **Gitee `origin` 端未推**：本卡卡面只要求推送 GitHub `github`（CI 所在远端）；
   如需两端一致，由编排方合流卡统一处理（与 PERF-MERGE-01 惯例一致）。
3. **QA 复跑**：按林辰交接卡，PERF-VERIFY-01 / QA 复跑由林辰转叶知，本卡未派 QA。
4. **`fontBucketEmpty` backstop 缺变异实证**：为上游已知未验证分支，非本卡范围（本卡变异已从
   `fontsDirBytes` 路径证明门禁鉴别力）。

---

## 十二、给下游的指引

- 看板后续卡若引用「61,440 上限」或「`frontend/src/**` 触发」，直接引用
  `frontend/performance-budget.json` 的 `signOff` 字段即可，勿再标「待确认」。
- QA 复测清单：①`node scripts/monitor-performance.js` ⇒ RC=0 / Within budgets；
  ②把 `fontsDirBytes` 临时改 1000 ⇒ 判红（violations=1）⇒ 还原 ⇒ violations=0；
  ③`grep -n "frontend/src" .github/workflows/performance-monitoring.yml` ⇒ 2 处（22/40 行）。
- 分支 `feat/perf-signoff-20261108`（head `08e96177`）已推 GitHub，待编排方合流 develop。