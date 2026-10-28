#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""⑬a 门禁：双身份（double identity）运行时判据（P0.5 §5.1 / PM 决策 39 决策 3）。

判据（@architect 定稿 c1b1793e，§147）：
    生产 app（backend.main.app）导入上下文内启动后，断言 sys.modules 中
    **无任何 `core` / `core.*` 键** —— 直接测「生产路径无双身份」。

背景：双导入路径（backend.core.* vs core.*）曾经是「生产 500 真根因」的怀疑对象，
2026-10-29 实跑证伪：生产 sys.modules 无任何 core.* 键，settings/db_manager 各单一
实例。残余 7 处 from core.* 全在 try/except ImportError 回退内（fallback 豁免清单，
见 P0.5-路由层改造清单.md §5 第 1 项）—— fallback 在生产路径永不触发，不产生双身份。
本门禁防【未来新增】顶层 core.* 导入。

⛔ 环境约束（触犯 = 假绿）：
    必须以【生产方式】加载 backend.main —— 仓库根在 sys.path，import backend.main。
    ⛔ 绝不在 pytest 夹具里跑：conftest.py:29-33 会把 backend/ 插进 sys.path，
    使 from core.* 可解析 → 双身份可被人为触发 → pytest 下必然假绿。
    本脚本是独立 Python 进程，不经 pytest 收集器，conftest 完全不参与。

退出码：
    0  = 通过（NO_DOUBLE_IDENTITY OK）
    1  = DOUBLE_IDENTITY_VIOLATION（sys.modules 存在 core / core.* 键）
    1  = PRE_IMPORT_FAILED（import backend.main 前置失败 —— @backend 中间态
         会打红本判据属预期，门禁职责 = 阻断不健康提交）
"""

from __future__ import annotations

import sys
from pathlib import Path

# ⭐ 仓库根入 sys.path[0]：生产方式等价定位（uvicorn 也是把仓库根放在导入路径上）。
# 脚本文件执行时 sys.path[0] = scripts/ 目录而非仓库根，⛔ 不显式加入则
# `import backend.main` 必然 ModuleNotFoundError（正向假红于 PRE_IMPORT_FAILED）。
# 注意这是把【仓库根】加入（backend.* 可解析），与 conftest 把 【backend/】加入
# （使裸 core.* 可解析）语义相反 —— 不构成 pytest 假绿环境。
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def main() -> int:
    # ⭐ 必须先清掉当前脚本被当作 `core` 顶层包导入的可能残留。
    # 本脚本不 import 任何 core.*，仅防御性记录基线。
    # （无操作占位：真正判据在下方 import backend.main 之后）

    # ① 生产方式加载 backend.main（仓库根在 sys.path[0] = cwd 语义）
    #    ⛔ 若失败（@backend 中间态 NameError 等）→ PRE_IMPORT_FAILED 单独阻断，
    #       不是 DOUBLE_IDENTITY_VIOLATION（代码健康问题 ≠ 双身份，但同样不放行）。
    try:
        import backend.main  # noqa: F401
    except BaseException as _e:  # noqa: BLE001 —— 任何导入失败都要阻断
        _msg = f"{type(_e).__name__}: {_e}"
        print(f"PRE_IMPORT_FAILED: {_msg}", flush=True)
        return 1

    # ② 断言 sys.modules 无任何 core / core.* 键
    dups = [k for k in sys.modules if k == "core" or k.startswith("core.")]
    if dups:
        print(f"DOUBLE_IDENTITY_VIOLATION: {sorted(dups)}", flush=True)
        return 1
    print("NO_DOUBLE_IDENTITY OK", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())