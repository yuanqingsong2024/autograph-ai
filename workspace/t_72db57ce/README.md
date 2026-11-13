# QA 验收产出物（AI-VIS P0 独立验收）

> 来源：QA 卡 `t_72db57ce`（AI-VIS-Q01/Q02）｜验收对象：develop @ `0171aa45`（初验）→ `1cb382c8`（复核）
> 取数时刻：2026-11-14 02:42–05:49 +0800
> ⚠️ 本目录内容为 **QA 产出物**，由编排方在 QA 完成后**原样抢救入库**（未改动任何字节）。

## 文件

| 文件 | 大小 | 说明 |
|---|---|---|
| `qa-ai-visibility-p0.md` | 25,562 B | **QA 独立验收报告**：§6 P0 12 条逐条对照（结论 / 实测命令 / 真实输出 / 证据来源）+ Q-02 回归 + 变异鉴别力 + 判据有效性专项 + 缺陷清单 + 复核后最终结论 |
| `probe_aivis_p0.py` | 20,576 B | 核心探针，**23 项断言**，自建夹具（**不 import 后端测试代码**），覆盖第 1–8 / 10 / 12 条 |
| `probe_comparable_repro.py` | 5,608 B | BUG-AIVIS-01 复现探针（`trend` 两期完整必 500 的 `KeyError: 'matched_cells'`） |

## ⚠️ 已知限制：探针内的 `WT_ROOT` 路径已失效

两个探针都含一行：

```python
WT_ROOT = "/tmp/qa-ai-vis-wt-72db57ce"
if WT_ROOT not in sys.path:
    sys.path.insert(0, WT_ROOT)
```

该行**仅用于把仓库根加入 `sys.path`**（好让 `from backend...` 可导入），
**与被测逻辑无关**。但 QA 执行完清理了 `/private/tmp/qa-ai-vis-wt-72db57ce` 副本
⇒ **入库后直接运行会因路径不存在而失效**。

**复现方式**（不改探针本体）：

```bash
# 1) 在任一包含本仓库的目录下，把 WT_ROOT 指向仓库根（父目录含 backend/ 与 frontend/）
#    例如在主仓 /Volumes/software/new-code/autograph.ai 下：
WT_ROOT=/Volumes/software/new-code/autograph.ai   python workspace/t_72db57ce/probe_aivis_p0.py
#    （探针内那行 sys.path.insert 会因该路径已在 sys.path 而被跳过，
#      但插进去的是一个不存在的目录 —— 故更稳妥的做法是：
#      用 sed 把 WT_ROOT 换成实际仓库根后再运行，或直接在仓库根目录下以
#      `python -m` 方式运行并让 PYTHONPATH 含仓库根。）
```

**编排方独立复核记录（2026-11-14 04:21）**：在干净 worktree
`/Volumes/software/new-code/_probe_bug01`（detached @ `3eddf12c`）内，
以主仓 venv（`backend/venv/bin/python`，`env -u PYTHONPATH -u VIRTUAL_ENV`）
执行**修复后**的 `probe_aivis_p0.py` ⇒ **`23/23 PASS`**。
⇒ 探针的**判据本身可靠**（非恒真）。

⚠️ **探针覆盖边界（编排方实测）**：对 BUG-AIVIS-01 做变异（恢复 `matched_cells` 死 key）
后，探针**仍报 23/23 PASS** ⇒ 该探针的 trend 场景走**单期 `no_previous` 分支**，
对 `comparable` / `scope_changed` 两分支**不敏感**。
⇒ 这两分支的判别力由 **pytest** 承担（`test_f06_trend_comparable` /
`test_f06_trend_scope_changed`，编排方双向变异实测 2 failed）。
⇒ **不构成验收失败**（同一判据已被另一形态覆盖），但需记录为探针覆盖边界。

## QA 结论摘要

- **Q-01：§6 P0 全部 12 条最终全通过**（第 9 条初验判「部分通过」，
  经 BUG-AIVIS-02 修复 `3eddf12c` 合入后浏览器回归通过，判定转为通过）。
- **Q-02：全部通过**（后端 1454 → 1456 passed / 0 failed；前端 316 → 320 passed / 3 skipped；
  typecheck 0；alembic 单头 `geo_ai_visibility_p0_v1` + 空库 upgrade EXIT 0）。
- **缺陷闭环**：验收发现 2 个 P1 缺陷，均已修复并合入 develop ——
  - BUG-AIVIS-01（`t_94a29099`，趋势 `comparable` 分支必 500）→ 修 `70bbf8c8`；
  - BUG-AIVIS-02（`t_257a574f`，单 campaign 无法经 UI 建 tracker）→ 修 `3eddf12c`。
- QA 报告明确：**「无假通过；未验项：无」**。
