# 后端交接 - PERF-LH-FLAKY-01 · Lighthouse 门禁抖动致误红

## 根因复述

Performance Monitoring workflow 的「Check Lighthouse scores」步骤此前是**单次测量 + 硬阈值**：

- `frontend/.lighthouserc.cjs` 的 `collect.numberOfRuns: 1` —— 每次只跑 1 次 Lighthouse
- `performance-monitoring.yml` 判定取 `lighthouse-reports/` 里 **1 份最新 report**：

  ```bash
  reports=(lighthouse-reports/*.report.json)
  LATEST_REPORT=$(printf '%s\n' "${reports[@]}" | xargs -r ls -t | head -1)
  PERF_SCORE=$(jq '.categories.performance.score * 100' "$LATEST_REPORT")
  if (( $(echo "$PERF_SCORE < 50" | bc -l) )); then exit 1; fi
  ```

单次测量对 CI runner 的 CPU 争用高度敏感。编排方已给出可复现证据：同一份 bundle
（FCP 两次完全相同 2.8s）、同一页面，run `43483373310` 因 total-blocking-time 2,490ms
而 score=49（红），相邻 head 的 run `43505076274` TBT 260ms、score=78（绿）——差异
全部落在 TBT 与 speed-index 两个 CPU 争用型指标上，属**测量抖动而非代码回归**。

## 变更前后对比

### `frontend/.lighthouserc.cjs`

| 项 | 前 | 后 |
|---|---|---|
| `collect.numberOfRuns` | `1` | `3`（附 PERF-LH-FLAKY-01 注释） |
| 其余（url/startServerCommand/upload） | 不变 | 不变 |

无 assert 配置写入 rc —— 阈值不进 rc，避免第二处硬编码。

### `.github/workflows/performance-monitoring.yml`（`Check Lighthouse scores` 步骤）

| 口径维度 | 前 | 后 |
|---|---|---|
| 数据来源 | `lighthouse-reports/*.report.json`（filesystem upload 后**只剩 1 份**，多 run 互相覆盖） | `.lighthouseci/lhr-*.json`（lhci collect 产物，numberOfRuns 份齐全） |
| 统计口径 | 单份 | **中位数**（奇数取正中值，偶数取中间两值算术平均） |
| 阈值 | 内联字面量 `50`（表达式与两条 echo 三处出现） | `THRESHOLD=50` **单点变量**，比较与输出均引用变量 —— 唯一真值源 |

判定块核心逻辑（workflow 内显式可见）：

```bash
THRESHOLD=50
shopt -s nullglob
reports=(.lighthouseci/lhr-*.json)
if [ "${#reports[@]}" -eq 0 ]; then
  echo "No Lighthouse report found in .lighthouseci/"
  exit 1
fi
SCORES=$(for f in "${reports[@]}"; do jq -r '.categories.performance.score * 100' "$f"; done | sort -n)
echo "Scores from ${#reports[@]} runs: $(echo "$SCORES" | tr '\n' ' ')"
MEDIAN=$(echo "$SCORES" | awk 'NF{x[NR]=$1} END{ if(NR%2==1) print x[(NR+1)/2]; else print (x[NR/2]+x[NR/2+1])/2 }')
echo "Median performance score: $MEDIAN"
if (( $(echo "$MEDIAN < $THRESHOLD" | bc -l) )); then
  echo "Median performance score below threshold ($THRESHOLD)"
  exit 1
fi
echo "Median performance score OK (threshold $THRESHOLD)"
```

### 为什么判定必须读 `.lighthouseci/`（实跑发现的关键坑）

lhci `upload.target: filesystem` 在 `numberOfRuns=3` 时，**3 份 LHR 全部覆盖进同一个
`lighthouse-reports/lighthouse.report.json`**（本机 0.13.0 实跑验证：`manifest.json` 里 3 个
条目全指向同一文件，仅 `isRepresentativeRun` 标记最后一份）。若判定仍读
`lighthouse-reports/`，则 numberOfRuns 提到 3 也**退化回单次**——本任务目标落空。
完整 run 级数据在 `.lighthouseci/lhr-*.json`（collect 阶段产物，同 job 同 workdir，判定
步骤执行时仍在），故判定改为读它；`lighthouse-reports/` 继续上传 artifact 供事后复核
（manifest.json 含全部 run 的 summary）。

## 自证用例输出（真实执行）

自证方式：`selfcheck/selfcheck-median-gate.sh`（本卡 workspace 内，不进仓库）从
`performance-monitoring.yml` **动态提取** Check Lighthouse scores 判定块原文，对构造的
fake `.lighthouseci/` 目录执行 —— 跑的就是 CI 将执行的同一段逻辑，杜绝复制版漂移。

执行命令：`bash selfcheck/selfcheck-median-gate.sh`

```
==== 2. 场景验证（fake run 目录 + 提取出的 workflow 原文判定块） ====
---- scenario[A] scores=(0.49 0.78 0.80) -> exit=0 ----
Scores from 3 runs: 49 78 80
Median performance score: 78
Median performance score OK (threshold 50)
  => 判 GREEN
  PASS: A 符合期望 (green)

---- scenario[B] scores=(0.45 0.48 0.49) -> exit=1 ----
Scores from 3 runs: 45 48 49
Median performance score: 48
Median performance score below threshold (50)
  => 判 RED (exit 1)
  PASS: B 符合期望 (red)

---- scenario[C] scores=(0.49 0.78 0.80 0.81) -> exit=0 ----
Scores from 4 runs: 49 78 80 81
Median performance score: 79
Median performance score OK (threshold 50)
  => 判 GREEN
  PASS: C 符合期望 (green)

---- scenario[D] scores=(0.49) -> exit=1 ----
Scores from 1 runs: 49
Median performance score: 49
Median performance score below threshold (50)
  => 判 RED (exit 1)
  PASS: D 符合期望 (red)

---- scenario[E] scores=() -> exit=1 ----
No Lighthouse report found in .lighthouseci/
  => 判 RED (exit 1)
  PASS: E 符合期望 (red)

==== 3. 真实 lhci 产物场景（frontend/.lighthouseci，本机 autorun 3 份） ====
---- scenario[R] 真实产物 -> exit=0 ----
Scores from 3 runs: 57.99999999999999 63 63
Median performance score: 63
Median performance score OK (threshold 50)
  => 实际判定: GREEN

==== 自证结论：全部通过 ====
```

场景 R 与本卡事故直接对标：本机 3 次真实测量 58/63/63（本机也有抖动）→ 中位数 63 → 绿；
若旧口径取单次，[0.49, 0.78, 0.80] 这类组合会随机红/绿，新口径稳定判绿。
场景 B 证明真正回归（三次均低）仍会被拦 —— 中位数不是「放行」逻辑。

## 实跑输出（本地 lhci autorun）

命令：`cd frontend && npm run build && npx --yes @lhci/cli@0.13.x autorun`（CI 同款
`@lhci/cli@0.13.x`，本机 0.13.0）

```
✅  .lighthouseci/ directory writable
✅  Configuration file found
✅  Chrome installation found
Healthcheck passed!

Started a web server with "npm run preview -- --host 127.0.0.1 --port 4173"...
Running Lighthouse 3 time(s) on http://127.0.0.1:4173/
Run #1...done.
Run #2...done.
Run #3...done.
Done running Lighthouse!

Dumping 3 reports to disk at /Volumes/software/new-code/autograph.ai/frontend/lighthouse-reports...
Done writing reports to disk.

Done running autorun.
```

3 份 run 的 performance score（`.lighthouseci/lhr-*.json`，实跑留存于
`lhci-real-output/.lighthouseci/`）：

| run | performance score |
|---|---|
| lhr-1794603950398.json | 58 |
| lhr-1794603960990.json | 63 |
| lhr-1794603971635.json | 63 |

判定段对真实产物实跑结果：`Scores from 3 runs: 57.99999999999999 63 63` →
`Median performance score: 63` → `Median performance score OK (threshold 50)` ✓

## 验收标准逐条对照

- [x] `numberOfRuns` = 3（≥ 3），`Check Lighthouse scores` 按**中位数**判定（见上）
- [x] 判定口径在 workflow 内**显式可见**（中位数计算、数据来源、阈值变量都在 run 块里）
- [x] 阈值常量唯一真值源：`THRESHOLD=50` 单点变量；`grep -n '50' frontend/.lighthouserc.cjs`
      零命中；workflow 中 50 只出现在 `THRESHOLD=50` 一处赋值
- [x] `frontend/.lighthouserc.cjs` 在 paths 触发列表内 —— **push 段第 14 行**确认存在
- [x] 自证用例：一次低分+两次高分 → 判绿；三次均低 → 判红（附真实输出）
- [x] 本地实跑 `lhci autorun`（3 runs 全绿）+ 判定段真实输出（非「理论上可行」）
- [x] 变更仅 `frontend/.lighthouserc.cjs` + `.github/workflows/performance-monitoring.yml`
      （+ 本交接文档；自证脚本在任务 workspace 不入库），无顺带格式化
- [x] `git add` 单路径逐文件，无 `git add .` / `-A` / `-a`

## 已知事项 / 建议（未做项）

1. **pull_request 段的 paths 列表没有 `frontend/.lighthouserc.cjs`**（只有 push 段有，
   且 push/pull_request 两段其它条目是对称的）。本次未补：任务单只要求「确认在列表内」，
   且补上属触发面调整，留给编排方裁定是否需要 PR 也覆盖 rc 变更。
2. `filesystem` upload 的多 run 覆盖行为（manifest 3 条目共指 1 文件）是 lhci 0.13.x
   既定行为，判定读 `.lighthouseci` 已绕开；若未来 lhci 升级改变 `.lighthouseci` 布局，
   需同步复核本判定。
3. 本机自证场景 E 曾暴露 macOS bash 3.2 的 `set -u` + 空数组展开问题（自证脚本自身，
   非 workflow 逻辑）；workflow 在 ubuntu runner（bash 5）执行无此问题。已用
   `${arr[@]+"${arr[@]}"}` 兼容写法修自证脚本。
4. 本 commit 未推送（本地 develop）。按惯例如需推送请编排方在合入批次统一处理。

## 涉及路径

- `frontend/.lighthouserc.cjs`（numberOfRuns 1→3）
- `.github/workflows/performance-monitoring.yml`（Check Lighthouse scores 步骤改中位数口径）
- `workspace/t_4b168aad/perf-lighthouse-flaky-fix.md`（本文档）
- 自证脚本与实跑产物：任务 workspace `selfcheck/`、`lhci-real-output/`（不入库）