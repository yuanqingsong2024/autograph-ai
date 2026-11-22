# 编排方独立验收报告 · BUG-QMARK-LITERAL-01

> 验收方：凌霄（orchestrator）｜独立 worktree：`/Volumes/software/new-code/autograph.ai/.worktrees/verify-qmark`
> 验收对象：worker 提交 `cc1af0fa`（分支 worktree `.worktrees/t_e212520f`）
> 验收时间：2026-11-23 00:00 – 00:25

**验收方式**：把 worker 的 5 个文件**复制**到编排方自建的独立 worktree（不改 worker 工作区），
由编排方**自己**构造真实 PostgreSQL 环境并运行。

---

## 1. 环境（编排方自建，非复用 worker 的库）

- PG 容器：`ag-pgtest`（PostgreSQL 16.15），宿主端口 `55432`
- 验收库：`ag_test_qmark`（**库名含 `test`** —— 触发 `backend/core/quota_reset_guard.py:84`
  的生产库数据保护守卫；库名不含 `test`/`ag_test`/`_test` 时守卫会 `raise RuntimeError`
  ⇒ 用例在 setup 阶段 ERROR，根本跑不到被测逻辑）
- DSN：`postgresql://agtest:[REDACTED]@127.0.0.1:55432/ag_test_qmark`

⚠️ 踩坑记录：首轮用 `ag_verify_qmark` ⇒ 13 errors（setup 阶段 `RuntimeError`，
不是 13 failures）。**ERROR ≠ FAILURE**，若只看计数会误判为「用例坏了」。
守卫本身是对的（防误连生产库），判据要用「是否进入测试体」而非错误计数。

## 2. 基线（修复后，真实 PG）

```
13 passed, 1 warning in 2.29s
```

（13 条 = 7 条纯算法层 + 6 条 PG-only；SQLite 侧 6 条 skip）

## 3. 变异（编排方亲自改坏，判据：必须变红）

把 `backend/core/qmark_params.py` 整体替换为**修复前的旧算法复刻**：

```python
def convert_qmarks(sql, prefix="param_"):
    n = sql.count("?")
    formatted = sql
    for i in range(n):
        formatted = formatted.replace("?", f":{prefix}{i}", 1)   # ← 旧缺陷算法
    return formatted, n
```

（`count_unquoted_qmarks` 同步改为 `sql.count("?")`，保持自检口径一致）

三处调用点确认**全部**走该函数（`compat_db.py:54` / `database_config.py:253,283,316` /
`quota_engine.py:67`）⇒ 变异点覆盖完整，无旁路。

**变异结果**：

```
13 failed, 1 warning in 3.42s
```

⇒ 基线 13 绿 → 变异 13 红，**用例对目标缺陷有鉴别力 ✅**

## 4. 编排方补充观察（worker 已登记，此处确认）

- worker **主动扩大收敛范围**：卡面点名 2 条路径，它发现 `execute_insert` 是**同一算法、同一缺陷**
  ⇒ 一并收敛，并在交接文档 §1.2 显式登记供复核。**判断正确**：
  只改 2 条会让 `execute_insert` 继续保留同一缺陷 ⇒ 口径分裂。
- `compat_db._convert_qmarks` 改为薄封装 `convert_qmarks(sql, prefix="_p")`
  ⇒ 保留原导出名与语义，既有测试 `test_qa_r4_compat_db.py::test_qmark_conversion_skips_literals` 无需改。
- 导入路径：`try: from backend.core.qmark_params import … except ImportError: from core.qmark_params import …`
  ⇒ 与文件既有双路径兼容写法一致，避免 dual-import 风险。worker 实测三条路径拿到**同一个模块对象**。

## 5. 尚未覆盖的边界（不影响本卡验收，但需登记）

1. **PG JSONB 存在操作符 `data ? 'key'`** 在引号之外，与位置占位符同形，词法扫描无法区分
   ⇒ 本转换会把它当占位符。**全仓 grep 无命中 ⇒ 当前无线上触发路径**。
   worker 已在文档 §6.1 登记并给出规避写法（用 dict 参数分支 / `@>` / `jsonb_exists()`）。
2. **dollar-quoted 字符串** `$$…$$` / `$tag$…$tag$`：本实现**未处理**。
   仓库内无此类写法（`grep '\$\$'` 无命中）⇒ 当前无影响，但属于**词法扫描的固有盲区**。
3. **E'' 反斜杠转义串** `E'it\'s?'`：标准 SQL 里 `'` 不转义单引号（仅 `''` 转义），
   故本实现对 `E''` 的处理与 PG 语义**一致**；但若 SQL 源码里出现**未转义**的 `'`，
   扫描会在此提前结束字符串。仓库内无 `E'` 用法 ⇒ 无影响。

## 6. 验收结论

**PASS** —— 修复有效、判据有效（变异自证）、范围收敛合理（且正确地补齐了第四处同算法路径）。

合并前编排方确认：
- [x] 真实 PostgreSQL 下基线 13 passed
- [x] 编排方亲自变异 ⇒ 13 failed（鉴别力成立）
- [x] 三处调用点全部走统一实现（无旁路）
- [x] 未越界改其它卡的测试文件
- [x] 未引入对 `backend/tests/unit/_dialect_compat.py` 的业务依赖
- [x] DSN 与口令全部 `[REDACTED]`
